/* svc_ui.c — T_UI: ba trang OLED 128×64. Bố cục theo docs/oled (bản vẽ 11/12/2026); bản v1 chưa có NILM nên
 * dòng kWh/tiền của trang TONG thay bằng tần số và Q; giờ thực (RTC) chưa có nên đầu trang ghi thời gian chạy. */
#include "svc_ui.h"

#include <stdbool.h>

#include "cmsis_os2.h"

#include "alive.h"
#include "app_config.h"
#include "app_err.h"
#include "app_tasks.h"
#include "bsp_adc.h"
#include "bsp_fault.h"
#include "bsp_i2c.h"
#include "bsp_io.h"
#include "bsp_sys.h"
#include "bsp_wdg.h"
#include "dev_ssd1306.h"
#include "fmt.h"
#include "meas_frame.h"
#include "svc_calib.h"
#include "svc_meas.h"
#include "svc_nilm.h"
#include "svc_pzem.h"

#define PAGE_TONG   0U
#define PAGE_DEV    1U
#define PAGE_DIAG   2U
#define PAGE_SYS    3U
#define PAGE_COUNT  4U

#define FLAGS_ERR   0x80000000U
#define BTN_FLAG(b) (1U << (b))
#define BTN_SETTLE_MS 20U         /* chờ hết dội phím rồi mới đọc mức chân */
#define MEAS_STALE_MS 200U        /* khung đo cũ hơn 10 chu kỳ → coi như ADC không chạy */

static osThreadId_t s_tid;
static svc_ui_stats_t s_stats;
static uint32_t s_retry_at;
static uint32_t s_last_press;

/* Gọi từ ngắt EXTI (qua bsp_io): đánh thức T_UI */
static void ui_btn_cb(uint8_t btn)
{
    (void)osThreadFlagsSet(s_tid, BTN_FLAG(btn)); /* lỗi chỉ khi s_tid sai: không xảy ra */
}

void svc_ui_stats(svc_ui_stats_t *st)
{
    *st = s_stats;
}

/* ---------------------------------------------------------------- tiện ích vẽ */

/* Nối 2 chữ số, có 0 đứng đầu */
static void put2(fmt_t *f, uint32_t v)
{
    fmt_char(f, (char)('0' + (v / 10U) % 10U));
    fmt_char(f, (char)('0' + v % 10U));
}

/* Nối thời gian chạy dạng h:mm:ss */
static void put_uptime(fmt_t *f, uint32_t ms)
{
    uint32_t s = ms / 1000U;
    fmt_u32(f, s / 3600U);
    fmt_char(f, ':');
    put2(f, (s / 60U) % 60U);
    fmt_char(f, ':');
    put2(f, s % 60U);
}

/* Chia cho 10 làm tròn (cả số âm) */
static int32_t div10r(int32_t v)
{
    return (v >= 0) ? (v + 5) / 10 : (v - 5) / 10;
}

/* Vẽ s căn giữa theo chiều ngang */
static void text_center(uint8_t y, const char *s, uint8_t font, bool inv)
{
    uint16_t w = dev_ssd1306_text_w(s, font);
    uint8_t x = (w >= DEV_SSD1306_WIDTH) ? 0U : (uint8_t)((DEV_SSD1306_WIDTH - w) / 2U);
    (void)dev_ssd1306_text(x, y, s, font, inv); /* vị trí cuối chữ không cần */
}

/* Vẽ s ở cột col (ô 6 px) của font 6x8 */
static void text_col(uint8_t col, uint8_t y, const char *s)
{
    (void)dev_ssd1306_text((uint8_t)(col * 6U), y, s, (uint8_t)DEV_FONT_6X8, false); /* vị trí cuối chữ không cần */
}

/* Thanh đầu trang đảo màu (font 6x8, cao 9 px) */
static void header_bar(const char *s)
{
    dev_ssd1306_fill(0, 0, (uint8_t)(DEV_SSD1306_WIDTH - 1U), 8, true);
    (void)dev_ssd1306_text(1, 0, s, (uint8_t)DEV_FONT_6X8, true); /* vị trí cuối chữ không cần */
}

/* Cảnh báo cần hiện (NULL nếu không có), theo thứ tự ưu tiên */
static const char *warning_text(const MeasFrame *m)
{
    svc_meas_stats_t ms;
    svc_meas_stats(&ms);
    if (ms.start_err != 0U || (bsp_sys_ms() - m->t_ms) > MEAS_STALE_MS) {
        return "LOI ADC";
    }
    if ((m->flags & MEAS_FLAG_VLOSS) != 0U) {
        return "MAT AP";
    }
    if ((m->flags & MEAS_FLAG_CLIPPED) != 0U) {
        return "CHAM BIEN ADC";
    }
    if (svc_calib_is_default()) {
        return "CAL MAC DINH";
    }
    if (svc_pzem_enabled()) {
        MeasFrame pz;
        uint32_t age = 0;
        if (!svc_pzem_latest(&pz, &age) || age > PZEM_STALE_MS) {
            return "MAT PZEM";
        }
    }
    return NULL;
}

/* ---------------------------------------------------------------- các trang */

/* Trang TONG: thời gian chạy, P chữ lớn, V/I, PF/f, Q hoặc cảnh báo */
APP_NOINLINE static void draw_tong(void)
{
    MeasFrame m;
    svc_meas_latest(&m);
    char b[24];
    fmt_t f;

    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_str(&f, "UP ");
    put_uptime(&f, bsp_sys_ms());
    text_col(0, 0, b);
    text_col(19, 0, "PA");
    dev_ssd1306_fill(0, 9, (uint8_t)(DEV_SSD1306_WIDTH - 1U), 9, true);

    fmt_init(&f, b, (uint16_t)sizeof b);
    if (m.p_dW > -1000 && m.p_dW < 1000) {
        fmt_fix(&f, m.p_dW, 1);
    } else {
        fmt_i32(&f, div10r(m.p_dW));
    }
    fmt_str(&f, " W");
    text_center(12, b, (uint8_t)DEV_FONT_11X18, false);

    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_fix(&f, div10r(m.v_mV / 10), 1);
    fmt_str(&f, "V ");
    fmt_fix_w(&f, div10r(m.i_mA), 2, 6);
    fmt_char(&f, 'A');
    (void)dev_ssd1306_text(0, 32, b, (uint8_t)DEV_FONT_7X10, false); /* vị trí cuối chữ không cần */

    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_str(&f, "PF");
    fmt_fix(&f, div10r((int32_t)m.pf_x1000), 2);
    fmt_char(&f, ' ');
    fmt_fix_w(&f, (int32_t)m.f_cHz, 2, 6);
    fmt_str(&f, "Hz");
    (void)dev_ssd1306_text(0, 43, b, (uint8_t)DEV_FONT_7X10, false); /* vị trí cuối chữ không cần */

    const char *w = warning_text(&m);
    if (w != NULL) {
        dev_ssd1306_fill(0, 54, (uint8_t)(DEV_SSD1306_WIDTH - 1U), (uint8_t)(DEV_SSD1306_HEIGHT - 1U), true);
        text_center(55, w, (uint8_t)DEV_FONT_6X8, true);
    } else {
        fmt_init(&f, b, (uint16_t)sizeof b);
        fmt_str(&f, "Q");
        fmt_fix_w(&f, m.q_dvar, 1, 8);
        fmt_str(&f, " var");
        (void)dev_ssd1306_text(0, 54, b, (uint8_t)DEV_FONT_7X10, false); /* vị trí cuối chữ không cần */
    }
}

/* Dòng cuối trang THIET BI: đang học → thanh đảo màu "HOC <tên> <s>s"; không thì sự kiện gần nhất
 * "+<tên> <P>W" / "-<tên>" ("?" khi không xác định) */
static void dev_last_line(const svc_nilm_view_t *v)
{
    char b[24];
    fmt_t f;
    fmt_init(&f, b, (uint16_t)sizeof b);
    if (v->learn[0] != '\0') {
        fmt_str(&f, "HOC ");
        fmt_str(&f, v->learn);
        fmt_char(&f, ' ');
        fmt_u32(&f, (v->learn_left_ms + 999U) / 1000U);
        fmt_char(&f, 's');
        dev_ssd1306_fill(0, 54, (uint8_t)(DEV_SSD1306_WIDTH - 1U), (uint8_t)(DEV_SSD1306_HEIGHT - 1U), true);
        text_center(55, b, (uint8_t)DEV_FONT_6X8, true);
        return;
    }
    if (!v->has_ev) {
        return;
    }
    const bool on = v->last.act == (uint8_t)PROTO_NILM_ACT_ON;
    fmt_char(&f, on ? '+' : '-');
    fmt_str(&f, v->last.name[0] != '\0' ? v->last.name : "?");
    if (on) {
        fmt_char(&f, ' ');
        fmt_i32(&f, div10r(v->last.dp_dW));
        fmt_char(&f, 'W');
    }
    text_col(0, 55, b);
}

/* Trang THIET BI: thiết bị đang chạy (tối đa NILM_VIEW_RUN) với công suất, rồi sự kiện gần nhất hoặc lượt học */
APP_NOINLINE static void draw_dev(void)
{
    svc_nilm_view_t v;
    if (svc_nilm_view(&v) != APP_OK) {
        header_bar("THIET BI  BAN");
        return;
    }
    char b[24];
    fmt_t f;
    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_str(&f, "THIET BI  n");
    fmt_u32(&f, v.n_smp);
    header_bar(b);
    if (v.n_smp == 0U) {
        text_center(16, "CHUA HOC", (uint8_t)DEV_FONT_7X10, false);
        text_center(32, "lenh learn <ten>", (uint8_t)DEV_FONT_6X8, false);
    } else if (v.n_run == 0U) {
        text_col(0, 11, "khong co");
    } else {
        for (uint32_t i = 0; i < v.n_run && i < NILM_VIEW_RUN; i++) {
            const uint8_t y = (uint8_t)(11U + 10U * i);
            text_col(0, y, v.run_name[i]);
            fmt_init(&f, b, (uint16_t)sizeof b);
            fmt_fix_w(&f, div10r(v.run_p_dW[i]), 0, 6);
            fmt_char(&f, 'W');
            text_col(13, y, b);
        }
    }
    dev_last_line(&v);
}

/* Một hàng so sánh PA | PZEM: nhãn, hai giá trị (dec chữ số thập phân), sai lệch % (1 chữ số) */
static void diag_row(uint8_t y, const char *label, int32_t pa, int32_t pz, bool have_pz, uint8_t dec)
{
    char b[12];
    fmt_t f;
    text_col(0, y, label);
    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_fix_w(&f, pa, dec, 6);
    text_col(2, y, b);
    fmt_init(&f, b, (uint16_t)sizeof b);
    if (have_pz) {
        fmt_fix_w(&f, pz, dec, 6);
    } else {
        fmt_str(&f, "    --");
    }
    text_col(9, y, b);
    if (have_pz && pz != 0) {
        int64_t d = ((int64_t)pa - pz) * 1000 / (pz < 0 ? -(int64_t)pz : (int64_t)pz);
        if (d > 9999) {
            d = 9999;
        } else if (d < -9999) {
            d = -9999;
        }
        fmt_init(&f, b, (uint16_t)sizeof b);
        if (d >= 0) {
            fmt_char(&f, '+');
        }
        fmt_fix(&f, (int32_t)d, 1);
        fmt_char(&f, '%');
        text_col(15, y, b);
    }
}

/* Trang CHAN DOAN: so PA (mạch đo) với PZEM để hiệu chuẩn */
APP_NOINLINE static void draw_diag(void)
{
    MeasFrame m;
    svc_meas_latest(&m);
    MeasFrame pz;
    uint32_t age = 0;
    bool have = svc_pzem_enabled() && svc_pzem_latest(&pz, &age) && age <= PZEM_STALE_MS;
    if (!have) {
        pz = m;   /* chỉ để có giá trị; không in */
    }
    header_bar("CHAN DOAN  PA | PZEM");
    diag_row(11, "P", div10r(m.p_dW), div10r(pz.p_dW), have, 0);
    diag_row(21, "V", div10r(m.v_mV / 10), div10r(pz.v_mV / 10), have, 1);
    diag_row(31, "I", div10r(m.i_mA), div10r(pz.i_mA), have, 2);
    diag_row(41, "PF", div10r((int32_t)m.pf_x1000), div10r((int32_t)pz.pf_x1000), have, 2);

    dsp_frame_out_t o;
    svc_meas_latest_raw(&o);
    dsp_calib_t c;
    svc_calib_get(&c);
    char b[24];
    fmt_t f;
    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_str(&f, "k");
    fmt_i32(&f, c.phase_k_q14);
    fmt_str(&f, " Off ");
    fmt_i32(&f, (o.off_v_q4 + 8) / 16);
    fmt_char(&f, '/');
    fmt_i32(&f, (o.off_i_q4 + 8) / 16);
    text_col(0, 53, b);
}

/* Trang HE THONG: thời gian chạy, nguyên nhân reset, bộ đếm lỗi (E2), lỗi nặng lần trước */
APP_NOINLINE static void draw_sys(void)
{
    svc_meas_stats_t ms;
    svc_meas_stats(&ms);
    char b[24];
    fmt_t f;
    header_bar("HE THONG  v" APP_FW_VERSION_STR);

    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_str(&f, "Up ");
    put_uptime(&f, bsp_sys_ms());
    fmt_str(&f, " R:");
    fmt_str(&f, bsp_fault_reset_name(bsp_fault_reset_cause()));
    text_col(0, 11, b);

    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_str(&f, "Khung ");
    fmt_u32(&f, ms.frames);
    fmt_str(&f, " mat ");
    fmt_u32(&f, ms.overruns + ms.timeouts);
    text_col(0, 21, b);

    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_str(&f, "ADC ");
    fmt_u32(&f, bsp_adc_error_count());
    fmt_str(&f, " I2C ");
    fmt_u32(&f, bsp_i2c_error_count());
    fmt_str(&f, " WDG ");
    fmt_u32(&f, bsp_wdg_error_count());
    text_col(0, 31, b);

    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_str(&f, "OLED ");
    fmt_u32(&f, s_stats.oled_errors);
    fmt_str(&f, " CPU ");
    fmt_fix(&f, (int32_t)(ms.cyc_max / (BSP_SYS_HZ / 1000U * MEAS_FRAME_MS / 1000U)), 1);   /* 0,1 % của 20 ms */
    fmt_str(&f, "%");
    text_col(0, 41, b);

    fmt_init(&f, b, (uint16_t)sizeof b);
    bsp_fault_rec_t r;
    fmt_str(&f, "Loi: ");
    if (bsp_fault_last(&r)) {
        fmt_str(&f, bsp_fault_cause_name(r.cause));
        fmt_char(&f, ' ');
        fmt_str(&f, r.name);
    } else {
        fmt_str(&f, "khong");
    }
    text_col(0, 53, b);
}

/* ---------------------------------------------------------------- vòng lặp */

/* OLED đang lỗi và đã tới hạn: gỡ kẹt bus rồi khởi tạo lại */
static void oled_retry(uint32_t now)
{
    if (s_stats.oled_ok != 0U || (int32_t)(now - s_retry_at) < 0) {
        return;
    }
    if (dev_ssd1306_recover() == APP_OK) {
        s_stats.oled_ok = 1U;
    } else {
        s_stats.oled_errors++;
        s_retry_at = now + UI_OLED_RETRY_MS;
    }
}

/* Xử lý cờ nút: chờ hết dội rồi đọc lại mức chân, bỏ lần bấm quá gần lần trước */
static void handle_buttons(uint32_t fl)
{
    if ((fl & FLAGS_ERR) != 0U || (fl & BTN_FLAG(BSP_BTN_SELECT)) == 0U) {
        return;   /* nút Học: bản v1 chưa có NILM, chưa dùng */
    }
    osDelay(BTN_SETTLE_MS);
    uint32_t now = bsp_sys_ms();
    if (bsp_io_btn_down((uint8_t)BSP_BTN_SELECT) && (now - s_last_press) >= UI_BTN_DEBOUNCE_MS) {
        s_last_press = now;
        s_stats.presses++;
        s_stats.page = (uint8_t)((s_stats.page + 1U) % PAGE_COUNT);
    }
}

void svc_ui_task(void *arg)
{
    (void)arg;
    s_tid = osThreadGetId();
    bsp_io_set_btn_callback(ui_btn_cb);
    if (dev_ssd1306_init() == APP_OK) {
        s_stats.oled_ok = 1U;
    } else {
        s_stats.oled_errors++;
        s_retry_at = bsp_sys_ms() + UI_OLED_RETRY_MS;
    }
    for (;;) {
        alive_beat((uint8_t)APP_TASK_UI);
        uint32_t fl = osThreadFlagsWait(BTN_FLAG(BSP_BTN_LEARN) | BTN_FLAG(BSP_BTN_SELECT), osFlagsWaitAny,
                                        UI_PERIOD_MS);
        handle_buttons(fl);
        uint32_t now = bsp_sys_ms();
        oled_retry(now);
        if (s_stats.oled_ok == 0U) {
            continue;
        }
        dev_ssd1306_clear();
        if (s_stats.page == PAGE_TONG) {
            draw_tong();
        } else if (s_stats.page == PAGE_DEV) {
            draw_dev();
        } else if (s_stats.page == PAGE_DIAG) {
            draw_diag();
        } else {
            draw_sys();
        }
        if (dev_ssd1306_flush() != APP_OK) {
            s_stats.oled_ok = 0U;
            s_stats.oled_errors++;
            s_retry_at = now + UI_OLED_RETRY_MS;
        }
    }
}
