/* svc_cli.c — Bảng lệnh. Mỗi lệnh là một hàm cmd_x(argc, argv, out, act) trả app_err_t;
 * svc_cli_exec in "ERR <mã> <tên>" thay cho mọi trả lời dở dang khi lệnh trả lỗi. */
#include "svc_cli.h"

#include <string.h>

#include "FreeRTOS.h"

#include "app_config.h"
#include "app_err.h"
#include "app_tasks.h"
#include "bsp_adc.h"
#include "bsp_fault.h"
#include "bsp_i2c.h"
#include "bsp_rtc.h"
#include "bsp_sys.h"
#include "bsp_uart.h"
#include "bsp_wdg.h"
#include "civil.h"
#include "cli_args.h"
#include "svc_calib.h"
#include "svc_capture.h"
#include "svc_comm.h"
#include "svc_energy.h"
#include "svc_meas.h"
#include "svc_nilm.h"
#include "svc_pzem.h"
#include "svc_storage.h"
#include "svc_ui.h"

#define CLI_MAX_ARGS 6U   /* "nilm add <tên> <dp> <dq> <dh3>" có 6 từ */

typedef app_err_t (*svc_cli_fn_t)(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act);

typedef struct {
    const char *name;
    svc_cli_fn_t fn;
} svc_cli_cmd_t;

#define CLI_STACK_WORDS_(id, name, fn, prio, words) (uint16_t)(words),
static const uint16_t s_stack_words[APP_TASK_COUNT] = {APP_TASK_LIST(CLI_STACK_WORDS_)};

static osThreadId_t s_tids[APP_TASK_COUNT];
static uint8_t s_ntids;

void svc_cli_set_threads(const osThreadId_t *tids, uint8_t n)
{
    s_ntids = (n < (uint8_t)APP_TASK_COUNT) ? n : (uint8_t)APP_TASK_COUNT;
    for (uint8_t k = 0; k < s_ntids; k++) {
        s_tids[k] = tids[k];
    }
}

/* ---------------------------------------------------------------- tiện ích in */

/* In " key=" rồi số không dấu */
static void kv_u32(fmt_t *f, const char *key, uint32_t v)
{
    fmt_char(f, ' ');
    fmt_str(f, key);
    fmt_char(f, '=');
    fmt_u32(f, v);
}

/* In " key=" rồi số có dấu */
static void kv_i32(fmt_t *f, const char *key, int32_t v)
{
    fmt_char(f, ' ');
    fmt_str(f, key);
    fmt_char(f, '=');
    fmt_i32(f, v);
}

/* In " key=" rồi số cố định dec chữ số thập phân */
static void kv_fix(fmt_t *f, const char *key, int32_t v, uint8_t dec)
{
    fmt_char(f, ' ');
    fmt_str(f, key);
    fmt_char(f, '=');
    fmt_fix(f, v, dec);
}

/* In " key=0x" rồi 8 chữ số hex */
static void kv_hex(fmt_t *f, const char *key, uint32_t v)
{
    fmt_char(f, ' ');
    fmt_str(f, key);
    fmt_str(f, "=0x");
    fmt_hex32(f, v, 8);
}

/* int64 → int32 bão hòa (in số Q8 lớn) */
static int32_t sat32(int64_t v)
{
    if (v > INT32_MAX) {
        return INT32_MAX;
    }
    if (v < INT32_MIN) {
        return INT32_MIN;
    }
    return (int32_t)v;
}

/* argv[k] là "on" → true, "off" → false; khác → APP_ERR_PARAM */
static app_err_t parse_on_off(const char *s, bool *on)
{
    if (strcmp(s, "on") == 0) {
        *on = true;
        return APP_OK;
    }
    if (strcmp(s, "off") == 0) {
        *on = false;
        return APP_OK;
    }
    return APP_ERR_PARAM;
}

/* In các trường của một MeasFrame */
static void print_frame(fmt_t *f, const MeasFrame *m)
{
    kv_u32(f, "t", m->t_ms);
    kv_u32(f, "seq", m->seq);
    kv_fix(f, "V", m->v_mV, 3);
    kv_fix(f, "I", m->i_mA, 3);
    kv_fix(f, "P", m->p_dW, 1);
    kv_fix(f, "Q", m->q_dvar, 1);
    kv_fix(f, "PF", (int32_t)m->pf_x1000, 3);
    kv_fix(f, "f", (int32_t)m->f_cHz, 2);
    kv_fix(f, "h3", (int32_t)m->h3_mA, 3);
    kv_fix(f, "h5", (int32_t)m->h5_mA, 3);
    kv_u32(f, "src", m->src);
    kv_hex(f, "fl", m->flags);
}

/* ---------------------------------------------------------------- lệnh */

static app_err_t cmd_help(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act);

/* ver: phiên bản, ngày build, dung lượng flash của chip */
static app_err_t cmd_ver(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act)
{
    (void)argv;
    (void)act;
    if (argc != 1U) {
        return APP_ERR_PARAM;
    }
    fmt_str(out, " " APP_FW_VERSION_STR " " __DATE__ " " __TIME__);
    kv_u32(out, "flash_kb", bsp_sys_flash_kb());
    return APP_OK;
}

/* stat: bộ đếm lỗi và hiệu năng; "stat stk": ngăn xếp còn trống từng task và heap */
static app_err_t cmd_stat(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act)
{
    (void)act;
    if (argc == 2U && strcmp(argv[1], "stk") == 0) {
        for (uint8_t k = 0; k < s_ntids; k++) {
            const char *name = osThreadGetName(s_tids[k]);
            fmt_char(out, ' ');
            fmt_str(out, (name != NULL) ? name : "?");
            fmt_char(out, '=');
            fmt_u32(out, osThreadGetStackSpace(s_tids[k]));
            fmt_char(out, '/');
            fmt_u32(out, (uint32_t)s_stack_words[k] * 4U);
        }
        kv_u32(out, "heap_free", (uint32_t)xPortGetFreeHeapSize());
        return APP_OK;
    }
    if (argc != 1U) {
        return APP_ERR_PARAM;
    }
    svc_meas_stats_t ms;
    svc_meas_stats(&ms);
    svc_comm_stats_t cs;
    svc_comm_stats(&cs);
    svc_pzem_stats_t ps;
    svc_pzem_stats(&ps);
    svc_storage_stats_t ss;
    svc_storage_stats(&ss);
    svc_ui_stats_t us;
    svc_ui_stats(&us);
    kv_u32(out, "up", bsp_sys_ms() / 1000U);
    kv_u32(out, "fr", ms.frames);
    kv_u32(out, "ovr", ms.overruns);
    kv_u32(out, "to", ms.timeouts);
    kv_u32(out, "cyc", ms.cyc_last);
    kv_u32(out, "cyc_max", ms.cyc_max);
    kv_u32(out, "adc_isr", bsp_adc_isr_count());
    kv_u32(out, "adc_err", bsp_adc_error_count());
    kv_u32(out, "adc_st", ms.start_err);
    kv_u32(out, "drop", ms.stream_drops);
    kv_u32(out, "nl_drop", ms.nilm_drops);
    kv_u32(out, "vlf", ms.vloss_trips);
    kv_u32(out, "vlq", ms.vloss_qfull);
    svc_nilm_status_t ns;
    kv_u32(out, "nl_lock", svc_nilm_status(&ns) == APP_OK ? ns.lock_timeouts : UINT32_MAX);
    kv_u32(out, "uart_err", bsp_uart_pc_errors());
    kv_u32(out, "rx_crc", cs.crc_err);
    kv_u32(out, "rx_len", cs.len_err);
    kv_u32(out, "rx_to", cs.rx_timeouts);
    kv_u32(out, "tx_err", cs.tx_err);
    kv_u32(out, "line_long", cs.line_overflow);
    kv_u32(out, "i2c_err", bsp_i2c_error_count());
    kv_u32(out, "oled_err", us.oled_errors);
    kv_u32(out, "wdg_err", bsp_wdg_error_count());
    kv_u32(out, "pz_ok", ps.ok);
    kv_u32(out, "pz_to", ps.timeouts);
    kv_u32(out, "pz_crc", ps.crc_err);
    kv_u32(out, "pz_err", ps.other_err);
    kv_u32(out, "st_save", ss.saves);
    kv_u32(out, "st_err", ss.errors);
    kv_u32(out, "st_urg", ss.kwh_urgent);
    kv_u32(out, "rtc_err", bsp_rtc_error_count());
    return APP_OK;
}

/* reg: thanh ghi ADC/DMA/TIM3 (xem cấu hình thật trên chip) */
static app_err_t cmd_reg(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act)
{
    (void)argv;
    (void)act;
    if (argc != 1U) {
        return APP_ERR_PARAM;
    }
    bsp_adc_regs_t r;
    bsp_adc_read_regs(&r);
    kv_hex(out, "adc1_sr", r.adc1_sr);
    kv_hex(out, "adc1_cr1", r.adc1_cr1);
    kv_hex(out, "adc1_cr2", r.adc1_cr2);
    kv_hex(out, "adc1_smpr2", r.adc1_smpr2);
    kv_hex(out, "adc2_cr2", r.adc2_cr2);
    kv_hex(out, "dma_ccr", r.dma_ccr);
    kv_u32(out, "dma_cndtr", r.dma_cndtr);
    kv_hex(out, "tim3_cr1", r.tim3_cr1);
    kv_hex(out, "tim3_cr2", r.tim3_cr2);
    kv_u32(out, "tim3_psc", r.tim3_psc);
    kv_u32(out, "tim3_arr", r.tim3_arr);
    return APP_OK;
}

/* meas: MeasFrame mới nhất (V, A, W, var có 3/3/1/1 chữ số thập phân) */
static app_err_t cmd_meas(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act)
{
    (void)argv;
    (void)act;
    if (argc != 1U) {
        return APP_ERR_PARAM;
    }
    MeasFrame m;
    svc_meas_latest(&m);
    print_frame(out, &m);
    return APP_OK;
}

/* raw: kết quả DSP chưa hiệu chuẩn (đơn vị LSB, Q4 = ×16, Q8 in đã chia 256) */
static app_err_t cmd_raw(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act)
{
    (void)argv;
    (void)act;
    if (argc != 1U) {
        return APP_ERR_PARAM;
    }
    dsp_frame_out_t o;
    svc_meas_latest_raw(&o);
    kv_u32(out, "vrms_q4", o.v_rms_q4);
    kv_u32(out, "irms_q4", o.i_rms_q4);
    kv_i32(out, "p", sat32(o.p_q8 / 256));
    kv_i32(out, "q", sat32(o.q_q8 / 256));
    kv_u32(out, "h3_q4", o.h3_q4);
    kv_u32(out, "h5_q4", o.h5_q4);
    kv_u32(out, "f_cHz", o.f_cHz);
    kv_u32(out, "vmin", o.v_min_lsb);
    kv_u32(out, "vmax", o.v_max_lsb);
    kv_u32(out, "imin", o.i_min_lsb);
    kv_u32(out, "imax", o.i_max_lsb);
    kv_i32(out, "offv_q4", o.off_v_q4);
    kv_i32(out, "offi_q4", o.off_i_q4);
    kv_u32(out, "clip", o.clipped ? 1U : 0U);
    kv_u32(out, "settled", o.settled ? 1U : 0U);
    return APP_OK;
}

/* cap: chụp CAPTURE_FRAMES khung mẫu thô; T_Comm gửi các khung CAPTURE khi chụp xong */
static app_err_t cmd_cap(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act)
{
    (void)argv;
    (void)act;
    if (argc != 1U) {
        return APP_ERR_PARAM;
    }
    app_err_t e = svc_capture_arm();
    if (e == APP_OK) {
        kv_u32(out, "frames", CAPTURE_FRAMES);
        kv_u32(out, "pairs", CAPTURE_FRAMES * MEAS_N_PER_FRAME);
    }
    return e;
}

/* stream on|off: gửi từng MeasFrame dạng khung nhị phân MEAS */
static app_err_t cmd_stream(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act)
{
    (void)act;
    bool on = false;
    if (argc != 2U || parse_on_off(argv[1], &on) != APP_OK) {
        return APP_ERR_PARAM;
    }
    if (on) {
        svc_nilm_drop_events();     /* chỉ gửi sự kiện NILM từ lúc bật luồng */
    }
    svc_meas_set_stream(on);
    fmt_str(out, on ? " on" : " off");
    return APP_OK;
}

/* baud <n>: đổi tốc độ UART PC sau khi gửi xong trả lời */
static app_err_t cmd_baud(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act)
{
    uint32_t b = 0;
    if (argc != 2U || !cli_args_u32(argv[1], &b)) {
        return APP_ERR_PARAM;
    }
    if (b < COMM_BAUD_MIN || b > COMM_BAUD_MAX) {
        return APP_ERR_RANGE;
    }
    act->kind = (uint8_t)SVC_CLI_ACT_BAUD;
    act->arg = b;
    kv_u32(out, "baud", b);
    return APP_OK;
}

/* cal | cal set <kv_uV> <ki_uA> <phase_k> | cal save | cal default */
static app_err_t cmd_cal(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act)
{
    (void)act;
    if (argc == 5U && strcmp(argv[1], "set") == 0) {
        int32_t kv = 0;
        int32_t ki = 0;
        int32_t k = 0;
        if (!cli_args_i32(argv[2], &kv) || !cli_args_i32(argv[3], &ki) || !cli_args_i32(argv[4], &k)) {
            return APP_ERR_PARAM;
        }
        if (k < 0 || k > INT16_MAX) {
            return APP_ERR_RANGE;
        }
        dsp_calib_t c = {kv, ki, (int16_t)k, 0};
        app_err_t e = svc_calib_set(&c);
        if (e != APP_OK) {
            return e;
        }
    } else if (argc == 2U && strcmp(argv[1], "save") == 0) {
        app_err_t e = svc_storage_request_save_calib();
        if (e != APP_OK) {
            return e;
        }
    } else if (argc == 2U && strcmp(argv[1], "default") == 0) {
        svc_calib_set_default();
    } else if (argc != 1U) {
        return APP_ERR_PARAM;
    }
    dsp_calib_t c;
    svc_calib_get(&c);
    svc_storage_stats_t ss;
    svc_storage_stats(&ss);
    kv_i32(out, "kv", c.kv_uV);
    kv_i32(out, "ki", c.ki_uA);
    kv_i32(out, "k", c.phase_k_q14);
    kv_u32(out, "default", svc_calib_is_default() ? 1U : 0U);
    fmt_str(out, " load=");
    fmt_str(out, app_err_str(svc_calib_load_result()));
    kv_u32(out, "seq", ss.seq);
    return APP_OK;
}

/* In tình trạng NILM: số mẫu, lớp, CRC tập học, số đếm, tên đang học, kết quả nạp flash */
static app_err_t nilm_print_status(fmt_t *out)
{
    svc_nilm_status_t st;
    app_err_t e = svc_nilm_status(&st);
    if (e != APP_OK) {
        return e;
    }
    kv_u32(out, "n", st.n_smp);
    kv_u32(out, "cls", st.n_cls);
    kv_hex(out, "crc", st.crc);
    kv_u32(out, "fit", st.fitted ? 1U : 0U);
    kv_u32(out, "run", st.n_run);
    kv_u32(out, "ev", st.events);
    kv_u32(out, "unk", st.unknown);
    kv_u32(out, "lock", st.lock_timeouts);
    kv_u32(out, "lost", st.ev_lost);
    fmt_str(out, " learn=");
    fmt_str(out, st.learn[0] != '\0' ? st.learn : "-");
    fmt_str(out, " load=");
    fmt_str(out, app_err_str(st.load));
    return APP_OK;
}

/* In " tên:số_mẫu" cho từng lớp */
static app_err_t nilm_print_cls(fmt_t *out)
{
    for (uint8_t c = 0; c < NILM_CLASS_MAX; c++) {
        char name[NILM_NAME_LEN];
        uint8_t n = 0;
        app_err_t e = svc_nilm_class(c, name, &n);
        if (e == APP_ERR_RANGE) {
            break;
        }
        if (e != APP_OK) {
            return e;
        }
        fmt_char(out, ' ');
        fmt_str(out, name);
        fmt_char(out, ':');
        fmt_u32(out, n);
    }
    return APP_OK;
}

/* In " tên:P" (0,1 W) cho từng thiết bị đang chạy (tối đa NILM_VIEW_RUN) */
static app_err_t nilm_print_run(fmt_t *out)
{
    svc_nilm_view_t v;
    app_err_t e = svc_nilm_view(&v);
    if (e != APP_OK) {
        return e;
    }
    for (uint32_t i = 0; i < v.n_run && i < NILM_VIEW_RUN; i++) {
        fmt_char(out, ' ');
        fmt_str(out, v.run_name[i]);
        fmt_char(out, ':');
        fmt_i32(out, v.run_p_dW[i]);
    }
    return APP_OK;
}

/* nilm add <tên> <dp_dW> <dq_dvar> <dh3_mA>: thêm 1 mẫu học (giá trị tuyệt đối 0…65535) */
static app_err_t nilm_add(char **argv, fmt_t *out)
{
    int32_t x[3];
    for (uint32_t j = 0; j < 3U; j++) {
        if (!cli_args_i32(argv[3U + j], &x[j])) {
            return APP_ERR_PARAM;
        }
    }
    app_err_t e = svc_nilm_add(argv[2], x);
    if (e != APP_OK) {
        return e;
    }
    svc_nilm_status_t st;
    e = svc_nilm_status(&st);
    if (e == APP_OK) {
        kv_u32(out, "n", st.n_smp);
        kv_u32(out, "cls", st.n_cls);
    }
    return e;
}

/* nilm | nilm cls | nilm run | nilm add <tên> <dp> <dq> <dh3> | nilm clr | nilm reset | nilm save */
static app_err_t cmd_nilm(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act)
{
    (void)act;
    if (argc == 1U) {
        return nilm_print_status(out);
    }
    fmt_char(out, ' ');
    fmt_str(out, argv[1]);
    if (argc == 6U && strcmp(argv[1], "add") == 0) {
        return nilm_add(argv, out);
    }
    if (argc != 2U) {
        return APP_ERR_PARAM;
    }
    if (strcmp(argv[1], "cls") == 0) {
        return nilm_print_cls(out);
    }
    if (strcmp(argv[1], "run") == 0) {
        return nilm_print_run(out);
    }
    if (strcmp(argv[1], "clr") == 0) {
        return svc_nilm_clear();
    }
    if (strcmp(argv[1], "reset") == 0) {
        return svc_nilm_reset();
    }
    if (strcmp(argv[1], "save") == 0) {
        return svc_storage_request_save_nilm();
    }
    return APP_ERR_PARAM;
}

/* learn <tên>: học ở sự kiện BẬT kế tiếp (hủy nếu quá NILM_LEARN_TIMEOUT_MS); learn: hủy lượt học */
static app_err_t cmd_learn(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act)
{
    (void)act;
    if (argc > 2U) {
        return APP_ERR_PARAM;
    }
    const char *name = (argc == 2U) ? argv[1] : NULL;
    app_err_t e = svc_nilm_learn(name);
    if (e != APP_OK) {
        return e;
    }
    fmt_char(out, ' ');
    if (name == NULL) {
        fmt_char(out, '-');
    } else {
        fmt_str(out, name);
        fmt_char(out, ' ');
        fmt_u32(out, NILM_LEARN_TIMEOUT_MS / 1000U);
    }
    return APP_OK;
}

/* pzem | pzem on|off */
static app_err_t cmd_pzem(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act)
{
    (void)act;
    if (argc == 2U) {
        bool on = false;
        if (parse_on_off(argv[1], &on) != APP_OK) {
            return APP_ERR_PARAM;
        }
        svc_pzem_enable(on);
    } else if (argc != 1U) {
        return APP_ERR_PARAM;
    }
    kv_u32(out, "on", svc_pzem_enabled() ? 1U : 0U);
    MeasFrame m;
    uint32_t age = 0;
    if (svc_pzem_latest(&m, &age)) {
        kv_u32(out, "age", age);
        print_frame(out, &m);
        uint32_t wh = 0;
        if (svc_pzem_energy(&wh)) {
            kv_u32(out, "ewh", wh);
        }
    } else {
        fmt_str(out, " none");
    }
    svc_pzem_stats_t ps;
    svc_pzem_stats(&ps);
    kv_u32(out, "ok", ps.ok);
    kv_u32(out, "to", ps.timeouts);
    kv_u32(out, "crc", ps.crc_err);
    kv_u32(out, "err", ps.other_err);
    return APP_OK;
}

/* In ":" rồi số, hoặc "-" khi chưa có (chưa có giá, hoặc Khác không đếm số lần bật) */
static void fmt_opt(fmt_t *f, uint32_t v, bool have)
{
    if (have) {
        fmt_u32(f, v);
    } else {
        fmt_char(f, '-');
    }
}

/* time | time <YYYY-MM-DD> <HH:MM:SS>: đọc hoặc đặt giờ RTC (chỉ T_NILM đụng RTC; đặt qua svc_energy) */
static app_err_t cmd_time(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act)
{
    (void)act;
    if (argc == 3U) {
        uint32_t sec = 0;
        app_err_t e = civil_parse(argv[1], argv[2], &sec);
        if (e == APP_OK) {
            e = svc_energy_set_time(sec);
        }
        fmt_str(out, " set");
        return e;
    }
    svc_energy_sum_t s;
    if (argc != 1U) {
        return APP_ERR_PARAM;
    }
    app_err_t e = svc_energy_sum(&s);
    if (e != APP_OK) {
        return e;
    }
    fmt_char(out, ' ');
    if (s.sec == 0U) {
        fmt_char(out, '-');
    } else {
        civil_t c;
        char buf[CIVIL_STR_LEN];
        civil_from_sec(s.sec, &c);
        civil_format(&c, buf);
        fmt_str(out, buf);
    }
    fmt_str(out, " rtc=");
    fmt_str(out, bsp_rtc_state_name(s.rtc));
    return APP_OK;
}

/* kwh dev: " tên:Wh:lần:đồng" cho từng lớp đã gắn, rồi khac (lần = "-"), rồi " pend" nếu đang chờ gắn */
static app_err_t kwh_print_dev(fmt_t *out, const svc_energy_sum_t *s)
{
    for (uint8_t c = 0; c <= s->n_cls && c <= NILM_CLASS_MAX; c++) {
        char name[NILM_NAME_LEN] = "khac";
        uint8_t n = 0;
        uint8_t id = SVC_ENERGY_OTHER;
        if (c < s->n_cls && c < NILM_CLASS_MAX) {
            id = c;
            app_err_t e = svc_nilm_class(c, name, &n);
            if (e == APP_ERR_RANGE) {
                continue;
            }
            if (e != APP_OK) {
                return e;
            }
        }
        svc_energy_dev_t d;
        app_err_t e = svc_energy_dev(id, &d);
        if (e != APP_OK) {
            return e;
        }
        fmt_char(out, ' ');
        fmt_str(out, name);
        fmt_char(out, ':');
        fmt_u32(out, d.wh);
        fmt_char(out, ':');
        fmt_opt(out, d.n_on, id != SVC_ENERGY_OTHER);
        fmt_char(out, ':');
        fmt_opt(out, d.vnd, s->tariff_ok);
        if (id == SVC_ENERGY_OTHER) {
            break;
        }
    }
    if (s->pending) {
        fmt_str(out, " pend");
    }
    return APP_OK;
}

/* kwh | kwh dev | kwh save | kwh reset */
static app_err_t cmd_kwh(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act)
{
    (void)act;
    if (argc == 2U) {
        fmt_char(out, ' ');
        fmt_str(out, argv[1]);
        if (strcmp(argv[1], "save") == 0) {
            return svc_storage_request_save_kwh();
        }
        if (strcmp(argv[1], "reset") == 0) {
            return svc_energy_reset_month();
        }
    } else if (argc != 1U) {
        return APP_ERR_PARAM;
    }
    svc_energy_sum_t s;
    app_err_t e = svc_energy_sum(&s);
    if (e != APP_OK) {
        return e;
    }
    if (argc == 2U) {
        return (strcmp(argv[1], "dev") == 0) ? kwh_print_dev(out, &s) : APP_ERR_PARAM;
    }
    svc_storage_stats_t ss;
    svc_storage_stats(&ss);
    kv_u32(out, "ky", s.yymm);
    kv_u32(out, "dd", s.dd);
    kv_u32(out, "wh", s.wh_total);
    kv_u32(out, "day", s.wh_day);
    kv_u32(out, "khac", s.wh_other);
    fmt_str(out, " vnd=");
    fmt_opt(out, s.vnd, s.tariff_ok);
    fmt_str(out, " bac=");
    fmt_opt(out, s.tier, s.tariff_ok);
    kv_u32(out, "n", s.n_bind);
    kv_hex(out, "bind", s.bind_crc);
    kv_u32(out, "pend", s.pending ? 1U : 0U);
    kv_u32(out, "seq", ss.kwh_seq);
    kv_u32(out, "next", ss.kwh_next);
    fmt_str(out, " load=");
    fmt_str(out, app_err_str(s.load));
    return APP_OK;
}

/* replay: số khung REPLAY_IN đã xử lý (dữ liệu replay đi bằng khung nhị phân, không bằng dòng lệnh) */
static app_err_t cmd_replay(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act)
{
    (void)argv;
    (void)act;
    if (argc != 1U) {
        return APP_ERR_PARAM;
    }
    svc_meas_stats_t ms;
    svc_meas_stats(&ms);
    kv_u32(out, "n", ms.replays);
    return APP_OK;
}

/* fault: nguyên nhân reset và bản ghi lỗi nặng của lần chạy trước */
static app_err_t cmd_fault(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act)
{
    (void)argv;
    (void)act;
    if (argc != 1U) {
        return APP_ERR_PARAM;
    }
    fmt_str(out, " rst=");
    fmt_str(out, bsp_fault_reset_name(bsp_fault_reset_cause()));
    bsp_fault_rec_t r;
    if (!bsp_fault_last(&r)) {
        fmt_str(out, " last=NONE");
        return APP_OK;
    }
    fmt_str(out, " last=");
    fmt_str(out, bsp_fault_cause_name(r.cause));
    fmt_str(out, " name=");
    fmt_str(out, r.name);
    kv_u32(out, "line", r.line);
    kv_hex(out, "pc", r.pc);
    kv_hex(out, "lr", r.lr);
    return APP_OK;
}

/* reset: reset mềm sau khi gửi xong trả lời */
static app_err_t cmd_reset(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act)
{
    (void)argv;
    (void)out;
    if (argc != 1U) {
        return APP_ERR_PARAM;
    }
    act->kind = (uint8_t)SVC_CLI_ACT_RESET;
    return APP_OK;
}

/* test assert|hard|hang: cố ý gây lỗi để thử đường ghi lỗi (E3) */
static app_err_t cmd_test(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act)
{
    if (argc != 2U) {
        return APP_ERR_PARAM;
    }
    if (strcmp(argv[1], "assert") == 0) {
        act->kind = (uint8_t)SVC_CLI_ACT_TEST_ASSERT;
    } else if (strcmp(argv[1], "hard") == 0) {
        act->kind = (uint8_t)SVC_CLI_ACT_TEST_HARD;
    } else if (strcmp(argv[1], "hang") == 0) {
        act->kind = (uint8_t)SVC_CLI_ACT_TEST_HANG;
    } else {
        return APP_ERR_PARAM;
    }
    fmt_char(out, ' ');
    fmt_str(out, argv[1]);
    return APP_OK;
}

static const svc_cli_cmd_t s_cmds[] = {
    {"help", cmd_help},     {"ver", cmd_ver},       {"stat", cmd_stat},   {"reg", cmd_reg},
    {"meas", cmd_meas},     {"raw", cmd_raw},       {"cap", cmd_cap},     {"stream", cmd_stream},
    {"baud", cmd_baud},     {"cal", cmd_cal},       {"pzem", cmd_pzem},   {"replay", cmd_replay},
    {"fault", cmd_fault},   {"reset", cmd_reset},   {"test", cmd_test},   {"nilm", cmd_nilm},
    {"learn", cmd_learn},   {"time", cmd_time},     {"kwh", cmd_kwh},
};
#define CLI_NCMDS ((uint8_t)(sizeof s_cmds / sizeof s_cmds[0]))

/* help: danh sách lệnh */
static app_err_t cmd_help(uint8_t argc, char **argv, fmt_t *out, svc_cli_action_t *act)
{
    (void)argc;
    (void)argv;
    (void)act;
    for (uint8_t k = 0; k < CLI_NCMDS; k++) {
        fmt_char(out, ' ');
        fmt_str(out, s_cmds[k].name);
    }
    return APP_OK;
}

void svc_cli_exec(char *line, fmt_t *out, svc_cli_action_t *act)
{
    act->kind = (uint8_t)SVC_CLI_ACT_NONE;
    act->arg = 0;
    char *argv[CLI_MAX_ARGS];
    uint8_t argc = cli_args_split(line, argv, (uint8_t)CLI_MAX_ARGS);
    app_err_t e = APP_ERR_PARAM;
    uint16_t start = out->len;
    if (argc != 0U && argc != CLI_ARGS_TOO_MANY) {
        for (uint8_t k = 0; k < CLI_NCMDS; k++) {
            if (strcmp(argv[0], s_cmds[k].name) == 0) {
                fmt_str(out, "OK ");
                fmt_str(out, argv[0]);
                e = s_cmds[k].fn(argc, argv, out, act);
                break;
            }
        }
    }
    if (e != APP_OK) {
        out->len = start;            /* bỏ phần trả lời dở dang */
        out->buf[start] = '\0';
        out->overflow = false;
        act->kind = (uint8_t)SVC_CLI_ACT_NONE;
        fmt_str(out, "ERR ");
        fmt_u32(out, (uint32_t)e);
        fmt_char(out, ' ');
        fmt_str(out, app_err_str(e));
    }
}
