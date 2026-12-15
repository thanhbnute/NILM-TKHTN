/* svc_pzem.c — T_Pzem: hỏi–đáp Modbus với PZEM-004T v3 */
#include "svc_pzem.h"

#include "FreeRTOS.h"
#include "task.h"
#include "cmsis_os2.h"

#include "alive.h"
#include "app_config.h"
#include "app_tasks.h"
#include "bsp_sys.h"
#include "bsp_uart.h"
#include "dev_pzem.h"
#include "dsp_isqrt.h"

#define FLAGS_ERR 0x80000000U   /* bit cao của giá trị trả về osThreadFlagsWait = mã lỗi */

static osThreadId_t s_tid;
static bool s_enabled;
static bool s_have;
static MeasFrame s_latest;
static uint32_t s_t_ms;          /* bsp_sys_ms() lúc đọc được s_latest */
static uint32_t s_ewh;           /* e_Wh của PZEM, chép cùng s_latest */
static uint16_t s_seq;
static svc_pzem_stats_t s_stats;
static uint8_t s_rx[DEV_PZEM_REPLY_LEN + 7U];   /* dư vài byte: trả lời dài hơn vẫn nhận hết để báo lỗi */

/* Gọi từ ngắt USART3 (qua bsp_uart): đánh thức T_Pzem */
static void pzem_uart_cb(uint8_t ev)
{
    (void)osThreadFlagsSet(s_tid, ev); /* lỗi chỉ khi s_tid sai: không xảy ra */
}

/* |Q| = √(S² − P²) với S = V·I, đơn vị 0,1 var. PZEM không cho dấu của Q. */
static int32_t pzem_q_dvar(const dev_pzem_data_t *d)
{
    uint64_t s_dva = ((uint64_t)d->v_dV * d->i_mA) / 1000U;   /* 0,1 V × mA / 1000 = 0,1 VA */
    uint64_t p = d->p_dW;
    if (s_dva <= p) {
        return 0;
    }
    return (int32_t)dsp_isqrt64(s_dva * s_dva - p * p);
}

/* Một lần hỏi–đáp; cập nhật s_latest và bộ đếm */
static void pzem_poll(void)
{
    uint8_t req[DEV_PZEM_REQ_LEN];
    uint16_t n = dev_pzem_build_read(req, (uint16_t)sizeof req, (uint8_t)PZEM_ADDR_DEFAULT);
    (void)osThreadFlagsClear(BSP_UART_EV_RX | BSP_UART_EV_ERR | BSP_UART_EV_TX_DONE); /* bỏ cờ cũ của lần trước */
    if (bsp_uart_pzem_xfer_start(req, n, s_rx, (uint16_t)sizeof s_rx) != APP_OK) {
        s_stats.other_err++;
        return;
    }
    uint32_t fl = osThreadFlagsWait(BSP_UART_EV_RX | BSP_UART_EV_ERR, osFlagsWaitAny, PZEM_REPLY_TIMEOUT_MS);
    if ((fl & FLAGS_ERR) != 0U || (fl & BSP_UART_EV_ERR) != 0U) {
        if ((fl & FLAGS_ERR) != 0U) {
            s_stats.timeouts++;
        } else {
            s_stats.other_err++;
        }
        if (bsp_uart_pzem_abort() != APP_OK) {
            s_stats.other_err++;
        }
        return;
    }
    dev_pzem_data_t d;
    app_err_t e = dev_pzem_parse(s_rx, bsp_uart_pzem_rx_len(), (uint8_t)PZEM_ADDR_DEFAULT, &d);
    if (e != APP_OK) {
        if (e == APP_ERR_CRC) {
            s_stats.crc_err++;
        } else {
            s_stats.other_err++;
        }
        return;
    }
    MeasFrame m;
    uint32_t now = bsp_sys_ms();
    dev_pzem_to_frame(&d, now, s_seq, &m);
    s_seq++;
    m.q_dvar = pzem_q_dvar(&d);
    taskENTER_CRITICAL();
    s_latest = m;
    s_t_ms = now;
    s_ewh = d.e_Wh;
    s_have = true;
    taskEXIT_CRITICAL();
    s_stats.ok++;
}

void svc_pzem_task(void *arg)
{
    (void)arg;
    s_tid = osThreadGetId();
    app_err_t e = bsp_uart_pzem_start(pzem_uart_cb);
    if (e != APP_OK) {
        s_stats.other_err++;
    }
    uint32_t next = osKernelGetTickCount();
    for (;;) {
        alive_beat((uint8_t)APP_TASK_PZEM);
        if (s_enabled && e == APP_OK) {
            pzem_poll();
        }
        next += PZEM_PERIOD_MS;
        if (osDelayUntil(next) != osOK) {
            next = osKernelGetTickCount();   /* đã trễ quá một chu kỳ: lấy mốc mới */
        }
    }
}

void svc_pzem_enable(bool on)
{
    s_enabled = on;
}

bool svc_pzem_enabled(void)
{
    return s_enabled;
}

bool svc_pzem_latest(MeasFrame *m, uint32_t *age_ms)
{
    taskENTER_CRITICAL();
    bool have = s_have;
    *m = s_latest;
    uint32_t t = s_t_ms;
    taskEXIT_CRITICAL();
    *age_ms = bsp_sys_ms() - t;
    return have;
}

bool svc_pzem_energy(uint32_t *wh)
{
    taskENTER_CRITICAL();
    bool have = s_have;
    *wh = s_ewh;
    taskEXIT_CRITICAL();
    return have;
}

void svc_pzem_stats(svc_pzem_stats_t *st)
{
    *st = s_stats;
}
