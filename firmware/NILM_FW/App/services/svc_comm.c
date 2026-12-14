/* svc_comm.c — T_Comm. Mỗi lần thức (có byte, có khung luồng, hoặc 20 ms): đọc hết byte mới, đẩy qua bộ tách
 * khung; byte không thuộc khung nào thì vào bộ đệm dòng lệnh; rồi gửi luồng và ảnh chụp nếu có. */
#include "svc_comm.h"

#include <stdbool.h>

#include "alive.h"
#include "app_assert.h"
#include "app_config.h"
#include "app_tasks.h"
#include "bsp_sys.h"
#include "bsp_uart.h"
#include "fmt.h"
#include "meas_frame.h"
#include "proto.h"
#include "svc_capture.h"
#include "svc_cli.h"
#include "svc_meas.h"
#include "svc_nilm.h"

#define FLAG_STREAM   0x08U      /* khác các cờ BSP_UART_EV_* (1, 2, 4) */
#define FLAGS_ERR     0x80000000U
#define WAKE_MS       20U        /* thức tối thiểu mỗi 20 ms để kiểm hạn khung dở dang và báo sống */
#define OUT_CAP       400U       /* "stat" thường ~300 ký tự, tối đa 447 khi mọi bộ đếm 10 chữ số → cắt, đánh "~" */

static osMessageQueueId_t s_q;
static osThreadId_t s_tid;
static uint32_t s_baud = COMM_BAUD_DEFAULT;
static proto_rx_t s_rx;
static uint32_t s_last_rx_ms;
static char s_line[CLI_LINE_MAX + 1U];
static uint8_t s_line_len;
static bool s_line_long;
static char s_out[OUT_CAP];
static uint8_t s_tx[PROTO_HDR_LEN + PROTO_MAX_PAYLOAD + PROTO_CRC_LEN];
static svc_comm_stats_t s_stats;
static uint16_t s_ev_seq;       /* stt của khung NILM_EV kế tiếp */

void svc_comm_bind(osMessageQueueId_t q_stream)
{
    s_q = q_stream;
}

void svc_comm_notify_stream(void)
{
    if (s_tid != NULL) {
        (void)osThreadFlagsSet(s_tid, FLAG_STREAM); /* lỗi chỉ khi s_tid sai: không xảy ra */
    }
}

void svc_comm_stats(svc_comm_stats_t *st)
{
    *st = s_stats;
}

/* Gọi từ ngắt USART1/DMA (qua bsp_uart): đánh thức T_Comm */
static void comm_uart_cb(uint8_t ev)
{
    (void)osThreadFlagsSet(s_tid, ev); /* lỗi chỉ khi s_tid sai: không xảy ra */
}

/* Gửi n byte rồi chờ gửi xong (hạn tính theo baud). d phải còn nguyên tới khi hàm trả về. */
static void comm_send(const uint8_t *d, uint16_t n)
{
    if (n == 0U) {
        return;
    }
    (void)osThreadFlagsClear(BSP_UART_EV_TX_DONE); /* bỏ cờ của lần gửi trước */
    if (bsp_uart_pc_send_start(d, n) != APP_OK) {
        s_stats.tx_err++;
        return;
    }
    uint32_t ms = ((uint32_t)n * 10000U) / s_baud + 20U;   /* 10 bit mỗi byte + dư 20 ms */
    uint32_t fl = osThreadFlagsWait(BSP_UART_EV_TX_DONE, osFlagsWaitAny, ms);
    if ((fl & FLAGS_ERR) != 0U) {
        s_stats.tx_err++;
    }
}

/* Đóng khung type/seq quanh payload p (len byte) trong s_tx rồi gửi */
static void send_frame(uint8_t type, uint16_t seq, const uint8_t *p, uint16_t len)
{
    APP_ASSERT(len <= PROTO_MAX_PAYLOAD);
    proto_make_header(s_tx, type, len, seq);
    for (uint16_t k = 0; k < len; k++) {
        s_tx[PROTO_HDR_LEN + k] = p[k];
    }
    uint16_t crc = proto_crc(s_tx, &s_tx[PROTO_HDR_LEN], len);
    s_tx[PROTO_HDR_LEN + len] = (uint8_t)(crc & 0xFFU);
    s_tx[PROTO_HDR_LEN + len + 1U] = (uint8_t)(crc >> 8);
    comm_send(s_tx, (uint16_t)(PROTO_HDR_LEN + len + PROTO_CRC_LEN));
}

/* Gửi chuỗi trả lời kèm CR LF (luôn có CR LF; bị cắt thì cuối dòng là "~") */
static void send_text(fmt_t *f)
{
    fmt_line_end(f);
    comm_send((const uint8_t *)f->buf, f->len);
}

/* Làm hành động của lệnh sau khi trả lời đã gửi xong */
static void do_action(const svc_cli_action_t *act)
{
    switch (act->kind) {
    case SVC_CLI_ACT_RESET:
        bsp_sys_reset();
    case SVC_CLI_ACT_BAUD:
        if (bsp_uart_pc_set_baud(act->arg) == APP_OK) {
            s_baud = act->arg;
        } else {
            s_stats.tx_err++;
        }
        break;
    case SVC_CLI_ACT_TEST_ASSERT:
        APP_ASSERT(act->kind != SVC_CLI_ACT_TEST_ASSERT);
        break;
    case SVC_CLI_ACT_TEST_HARD:
        __builtin_trap();   /* lệnh UDF → UsageFault (chưa bật) → HardFault */
    case SVC_CLI_ACT_TEST_HANG:
        for (;;) {
            osDelay(1000U);   /* không báo sống nữa: T_Super ghi HANG rồi reset sau ≤ SUPER_WINDOW_MS */
        }
    default:
        break;
    }
}

/* Chạy dòng lệnh đang có trong s_line */
static void run_line(void)
{
    fmt_t f;
    fmt_init(&f, s_out, (uint16_t)sizeof s_out);
    svc_cli_action_t act;
    if (s_line_long) {
        s_stats.line_overflow++;
        fmt_str(&f, "ERR ");
        fmt_u32(&f, (uint32_t)APP_ERR_PARAM);
        fmt_char(&f, ' ');
        fmt_str(&f, app_err_str(APP_ERR_PARAM));
        act.kind = (uint8_t)SVC_CLI_ACT_NONE;
        act.arg = 0;
    } else {
        s_line[s_line_len] = '\0';
        svc_cli_exec(s_line, &f, &act);
    }
    send_text(&f);
    do_action(&act);
}

/* Một byte không thuộc khung nhị phân: gom vào dòng lệnh, CR hoặc LF thì chạy */
static void line_byte(uint8_t b)
{
    if (b == (uint8_t)'\r' || b == (uint8_t)'\n') {
        if (s_line_len != 0U || s_line_long) {
            run_line();
        }
        s_line_len = 0;
        s_line_long = false;
        return;
    }
    if (b < 0x20U || b > 0x7EU) {
        return;   /* bỏ ký tự điều khiển và byte ngoài ASCII in được */
    }
    if (s_line_len < CLI_LINE_MAX) {
        s_line[s_line_len] = (char)b;
        s_line_len++;
    } else {
        s_line_long = true;
    }
}

/* Một khung nhị phân đúng CRC vừa nhận xong */
static void frame_done(void)
{
    if (s_rx.type != PROTO_T_REPLAY_IN) {
        s_stats.bad_frames++;
        return;
    }
    uint8_t out[PROTO_REPLAY_OUT_LEN];
    if (svc_meas_replay(s_rx.payload, s_rx.len, s_rx.seq, out, (uint16_t)sizeof out) != APP_OK) {
        s_stats.bad_frames++;
        return;
    }
    send_frame((uint8_t)PROTO_T_REPLAY_OUT, s_rx.seq, out, (uint16_t)PROTO_REPLAY_OUT_LEN);
}

/* Đọc hết byte mới từ bộ đệm DMA và xử lý từng byte */
static void rx_drain(void)
{
    uint8_t chunk[32];
    uint16_t n;
    while ((n = bsp_uart_pc_read(chunk, (uint16_t)sizeof chunk)) != 0U) {
        alive_beat((uint8_t)APP_TASK_COMM);   /* PC gửi dồn dập thì vòng này kéo dài: vẫn đang chạy, báo sống */
        s_stats.rx_bytes += n;
        s_last_rx_ms = bsp_sys_ms();
        for (uint16_t k = 0; k < n; k++) {
            switch (proto_rx_push(&s_rx, chunk[k])) {
            case PROTO_RX_IDLE:
                line_byte(chunk[k]);
                break;
            case PROTO_RX_FRAME:
                frame_done();
                break;
            case PROTO_RX_ERR_LEN:
                s_stats.len_err++;
                break;
            case PROTO_RX_ERR_CRC:
                s_stats.crc_err++;
                break;
            default:
                break;
            }
        }
    }
    if (proto_rx_active(&s_rx) && (bsp_sys_ms() - s_last_rx_ms) > COMM_RX_TIMEOUT_MS) {
        proto_rx_reset(&s_rx);
        s_stats.rx_timeouts++;
    }
}

/* Gửi mọi MeasFrame đang chờ trong hàng đợi luồng */
static void stream_drain(void)
{
    MeasFrame m;
    while (s_q != NULL && osMessageQueueGet(s_q, &m, NULL, 0U) == osOK) {
        send_frame((uint8_t)PROTO_T_MEAS, m.seq, (const uint8_t *)&m, (uint16_t)sizeof m);
    }
}

/* Đang bật luồng: gửi mọi sự kiện NILM đang chờ thành khung NILM_EV. Tắt luồng thì để yên (vòng sự kiện giữ
 * 4 sự kiện mới nhất; "stream on" bỏ chúng trước khi gửi) */
static void nilm_drain(void)
{
    proto_nilm_ev_t ev;
    while (svc_meas_streaming() && svc_nilm_pop_event(&ev)) {
        send_frame((uint8_t)PROTO_T_NILM_EV, s_ev_seq, (const uint8_t *)&ev, (uint16_t)sizeof ev);
        s_ev_seq++;
    }
}

/* Ảnh chụp đủ thì gửi thành các khung CAPTURE 64 cặp (seq = số thứ tự khung con) rồi trả bộ đệm */
static void capture_drain(void)
{
    const uint32_t *pairs = NULL;
    uint16_t n = 0;
    if (!svc_capture_ready(&pairs, &n)) {
        return;
    }
    uint16_t idx = 0;
    for (uint16_t off = 0; off < n; off = (uint16_t)(off + MEAS_N_PER_FRAME)) {
        uint16_t left = (uint16_t)(n - off);
        uint16_t cnt = (left < MEAS_N_PER_FRAME) ? left : (uint16_t)MEAS_N_PER_FRAME;
        send_frame((uint8_t)PROTO_T_CAPTURE, idx, (const uint8_t *)&pairs[off], (uint16_t)(cnt * 4U));
        idx++;
        alive_beat((uint8_t)APP_TASK_COMM);   /* 8 khung ở 9600 baud mất ≈ 2,2 s: báo sống giữa chừng */
    }
    svc_capture_release();
}

void svc_comm_task(void *arg)
{
    (void)arg;
    s_tid = osThreadGetId();
    proto_rx_reset(&s_rx);
    app_err_t e = bsp_uart_pc_start(comm_uart_cb);
    s_stats.start_err = (uint32_t)e;
    for (;;) {
        alive_beat((uint8_t)APP_TASK_COMM);
        (void)osThreadFlagsWait(BSP_UART_EV_RX | BSP_UART_EV_ERR | FLAG_STREAM, osFlagsWaitAny, WAKE_MS); /* chỉ để thức; mọi nguồn được quét bên dưới */
        rx_drain();
        stream_drain();
        nilm_drain();
        capture_drain();
    }
}
