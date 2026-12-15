/* svc_ui.c — T_UI: các trang OLED 128×64 theo docs/oled 01–03 (bản vẽ 15/12/2026): TONG (giờ, P, V/I/PF, kWh hôm nay,
 * kWh và tiền tháng), THIET BI (từng lớp đã học rồi "Khac"), CHAN DOAN, HE THONG. Chưa có giờ thì đầu trang ghi thời
 * gian chạy; chưa có giá thì thay tiền bằng "gia?". Nút (ui_btn): bấm nhanh Chọn đổi trang; giữ Chọn 5 s xóa kWh tháng;
 * giữ 2 nút 5 s xóa tập học. Lúc giữ, thanh đảo màu ở y 55 đếm ngược; xong thì báo "DA XOA …" hoặc "LOI …" 2 s. */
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
#include "bsp_rtc.h"
#include "bsp_sys.h"
#include "bsp_wdg.h"
#include "civil.h"
#include "dev_ssd1306.h"
#include "fmt.h"
#include "meas_frame.h"
#include "svc_calib.h"
#include "svc_energy.h"
#include "svc_meas.h"
#include "svc_nilm.h"
#include "svc_pzem.h"
#include "svc_storage.h"
#include "ui_btn.h"

#define PAGE_TONG   0U
#define PAGE_DEV    1U
#define PAGE_DIAG   2U
#define PAGE_SYS    3U
#define PAGE_COUNT  4U

#define BTN_FLAG(b) (1U << (b))
#define LINE_MAX_CH 21U           /* một dòng font 6x8 tối đa 21 ký tự */
#define MEAS_STALE_MS 200U        /* khung đo cũ hơn 10 chu kỳ → coi như ADC không chạy */

static osThreadId_t s_tid;
static svc_ui_stats_t s_stats;
static uint32_t s_retry_at;
static ui_btn_t s_btn;    /* thao tác nút (chỉ T_UI dùng) */
static struct {
    const char *pre;      /* thông báo đang hiện là pre + s (chuỗi hằng) */
    const char *s;        /* NULL = không có */
    uint32_t t;           /* mốc ms lúc bắt đầu hiện */
} s_msg;
static uint8_t s_dev;     /* chỉ số trang thiết bị đang xem (≥ s_n: trang Khac) */
static uint8_t s_n;       /* số lớp đã học thấy lần cuối (giữ số cũ khi khóa quá hạn) */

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

/* Thanh dòng cuối đảo màu (y 54–63), chữ 6x8 căn giữa ở y 55: cảnh báo, đang học, đếm ngược giữ nút, thông báo */
static void foot_bar(const char *s)
{
    dev_ssd1306_fill(0, 54, (uint8_t)(DEV_SSD1306_WIDTH - 1U), (uint8_t)(DEV_SSD1306_HEIGHT - 1U), true);
    text_center(55, s, (uint8_t)DEV_FONT_6X8, true);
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

/* Đọc số liệu tổng; khóa quá hạn → false, s về 0 (không giờ, không giá), giữ s_n cũ */
static bool ui_sum(svc_energy_sum_t *s)
{
    if (svc_energy_sum(s) == APP_OK) {
        s_n = s->n_cls;
        return true;
    }
    *s = (svc_energy_sum_t){0};
    s->rtc = 0xFFU;
    return false;
}

/* Wh → kWh làm tròn: 2 số lẻ (đơn vị 0,01 kWh) hoặc 1 số lẻ (0,1 kWh); không tràn u32 */
static int32_t wh_to_c(uint32_t wh)
{
    return (int32_t)(wh / 10U + ((wh % 10U) >= 5U ? 1U : 0U));
}

static int32_t wh_to_d(uint32_t wh)
{
    return (int32_t)(wh / 100U + ((wh % 100U) >= 50U ? 1U : 0U));
}

/* Đang học → thanh đảo màu "HOC <tên> <s>s" ở y 55, trả true */
static bool learn_bar(const svc_nilm_view_t *v)
{
    if (v->learn[0] == '\0') {
        return false;
    }
    char b[24];
    fmt_t f;
    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_str(&f, "HOC ");
    fmt_str(&f, v->learn);
    fmt_char(&f, ' ');
    fmt_u32(&f, (v->learn_left_ms + 999U) / 1000U);
    fmt_char(&f, 's');
    foot_bar(b);
    return true;
}

/* Dòng đầu trang TONG: "DD/MM hh:mm" khi có giờ, không thì "UP h:mm:ss"; PA ở cột 15, B<bậc> ở cột 19 */
static void tong_head(const svc_energy_sum_t *s)
{
    char b[24];
    fmt_t f;
    fmt_init(&f, b, (uint16_t)sizeof b);
    if (s->sec != 0U) {
        civil_t c;
        civil_from_sec(s->sec, &c);
        put2(&f, c.d);
        fmt_char(&f, '/');
        put2(&f, c.mo);
        fmt_char(&f, ' ');
        put2(&f, c.h);
        fmt_char(&f, ':');
        put2(&f, c.mi);
    } else {
        fmt_str(&f, "UP ");
        put_uptime(&f, bsp_sys_ms());
    }
    text_col(0, 0, b);
    text_col(15, 0, "PA");
    if (s->tier != 0U) {
        fmt_init(&f, b, (uint16_t)sizeof b);
        fmt_char(&f, 'B');
        fmt_u32(&f, s->tier);
        text_col(19, 0, b);
    }
}

/* Dòng cuối trang TONG (y 55): thanh cảnh báo, hoặc thanh đang học, hoặc "T<tháng> <kWh>kWh <tiền>d".
 * Tách hàm riêng vì svc_nilm_view_t cục bộ khá lớn (C2) */
APP_NOINLINE static void tong_foot(const MeasFrame *m, const svc_energy_sum_t *s)
{
    const char *w = warning_text(m);
    if (w != NULL) {
        foot_bar(w);
        return;
    }
    svc_nilm_view_t v;
    if (svc_nilm_view(&v) == APP_OK && learn_bar(&v)) {
        return;
    }
    char b[32];   /* dài nhất 4 + 7 + 4 + 13 = 28 ký tự (u32 Wh, u32 đồng), nên f.len luôn đúng độ dài thật */
    fmt_t f;
    for (uint8_t lv = 0; lv < 3U; lv++) {   /* mức 0: đủ; 1: kWh bỏ số lẻ; 2: thêm bỏ chữ d. Dừng khi ≤ 21 ký tự */
        fmt_init(&f, b, (uint16_t)sizeof b);
        if (s->yymm != 0U) {
            fmt_char(&f, 'T');
            put2(&f, s->yymm % 100U);
        } else {
            fmt_str(&f, "T--");
        }
        fmt_char(&f, ' ');
        if (lv > 0U || s->wh_total >= 1000000U) {   /* từ 1000 kWh cũng bỏ số lẻ */
            fmt_u32(&f, s->wh_total / 1000U + ((s->wh_total % 1000U) >= 500U ? 1U : 0U));
        } else {
            fmt_fix(&f, wh_to_d(s->wh_total), 1);
        }
        fmt_str(&f, "kWh ");
        if (s->tariff_ok) {
            fmt_u32_grp(&f, s->vnd, '.');
            if (lv < 2U) {
                fmt_char(&f, 'd');
            }
        } else {
            fmt_str(&f, "gia?");
        }
        if (f.len <= LINE_MAX_CH) {
            break;
        }
    }
    if (f.len > LINE_MAX_CH) {   /* chỉ khi quá ~10.000 kWh: cắt còn 21 ký tự, dấu ~ báo đã cắt */
        b[LINE_MAX_CH - 1U] = '~';
        b[LINE_MAX_CH] = '\0';
    }
    text_col(0, 55, b);
}

/* Trang TONG: giờ, P chữ lớn, V/I/PF, kWh hôm nay, kWh và tiền tháng (hoặc cảnh báo / đang học) */
APP_NOINLINE static void draw_tong(void)
{
    MeasFrame m;
    svc_meas_latest(&m);
    svc_energy_sum_t s;
    (void)ui_sum(&s);   /* khóa quá hạn: s đã về 0, vẽ như chưa có giờ/giá */
    char b[24];
    fmt_t f;

    tong_head(&s);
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
    fmt_fix(&f, div10r(m.i_mA), 2);
    fmt_str(&f, "A PF");
    fmt_fix(&f, div10r((int32_t)m.pf_x1000), 2);
    text_col(0, 32, b);

    if (s.sec != 0U) {
        fmt_init(&f, b, (uint16_t)sizeof b);
        fmt_str(&f, "Hom nay ");
        fmt_fix_w(&f, wh_to_c(s.wh_day), 2, 6);
        fmt_str(&f, " kWh");
        text_col(0, 42, b);
    } else {
        text_col(0, 42, "Hom nay --");
    }
    tong_foot(&m, &s);
}

/* Dòng cuối trang THIET BI (y 55): đang học → thanh đảo màu; không thì sự kiện gần nhất "+<tên> <P>W" / "-<tên>"
 * ("?" khi không xác định). Tách hàm riêng vì svc_nilm_view_t cục bộ khá lớn (C2) */
APP_NOINLINE static void dev_last_line(void)
{
    svc_nilm_view_t v;
    if (svc_nilm_view(&v) != APP_OK || learn_bar(&v) || !v.has_ev) {
        return;
    }
    char b[24];
    fmt_t f;
    fmt_init(&f, b, (uint16_t)sizeof b);
    const bool on = v.last.act == (uint8_t)PROTO_NILM_ACT_ON;
    fmt_char(&f, on ? '+' : '-');
    fmt_str(&f, v.last.name[0] != '\0' ? v.last.name : "?");
    if (on) {
        fmt_char(&f, ' ');
        fmt_i32(&f, div10r(v.last.dp_dW));
        fmt_char(&f, 'W');
    }
    text_col(0, 55, b);
}

/* Dòng tiền của trang thiết bị: "Tien <đồng>d (<‰>%)", chưa có giá "Tien gia? (<‰>%)"; hết chỗ thì bỏ khoảng trắng trước "(", rồi bỏ phần % */
static void dev_money(const svc_energy_sum_t *s, const svc_energy_dev_t *d)
{
    char b[LINE_MAX_CH + 1U];
    fmt_t f;
    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_str(&f, "Tien ");
    if (s->tariff_ok) {
        fmt_u32_grp(&f, d->vnd, '.');
        fmt_char(&f, 'd');
    } else {
        fmt_str(&f, "gia?");
    }
    if (f.len + 8U <= LINE_MAX_CH) {   /* "(100.0%)" dài nhất 8 ký tự; còn chỗ thì thêm khoảng trắng trước */
        if (f.len + 9U <= LINE_MAX_CH) {
            fmt_char(&f, ' ');
        }
        fmt_char(&f, '(');
        fmt_fix(&f, (int32_t)d->permille, 1);
        fmt_str(&f, "%)");
    }
    text_col(0, 43, b);
}

/* Trang một thiết bị (idx < n_cls) hoặc trang Khac (idx ≥ n_cls): tên, trạng thái, P, kWh, tiền.
 * svc_nilm_class báo RANGE (tập học vừa xóa bằng "nilm clr", n_cls của nhịp 1 s chưa kịp đổi) thì vẽ như Khac */
APP_NOINLINE static void dev_page(uint8_t idx, const svc_energy_sum_t *s)
{
    char nm[NILM_NAME_LEN] = "Khac";
    uint8_t cnt = 0;
    app_err_t e = APP_ERR_RANGE;
    if (idx < s->n_cls) {
        e = svc_nilm_class(idx, nm, &cnt);
    }
    const bool other = e == APP_ERR_RANGE;
    svc_energy_dev_t d;
    if ((e != APP_OK && !other) || svc_energy_dev(other ? (uint8_t)SVC_ENERGY_OTHER : idx, &d) != APP_OK) {
        header_bar("THIET BI  BAN");
        return;
    }
    char b[24];
    fmt_t f;
    header_bar("THIET BI");
    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_u32(&f, other ? (uint32_t)s->n_cls + 1U : (uint32_t)idx + 1U);
    fmt_char(&f, '/');
    fmt_u32(&f, (uint32_t)s->n_cls + 1U);
    (void)dev_ssd1306_text(17U * 6U, 0, b, (uint8_t)DEV_FONT_6X8, true); /* vị trí cuối chữ không cần */

    (void)dev_ssd1306_text(0, 11, nm, (uint8_t)DEV_FONT_7X10, false); /* vị trí cuối chữ không cần */
    if (other) {
        text_col(12, 12, "chua nhan");
    } else if (d.on) {
        dev_ssd1306_fill(96, 11, (uint8_t)(DEV_SSD1306_WIDTH - 1U), 20, true);
        (void)dev_ssd1306_text(96, 12, " BAT ", (uint8_t)DEV_FONT_6X8, true); /* vị trí cuối chữ không cần */
    } else {
        text_col(17, 12, "TAT");
    }

    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_str(&f, "P");
    fmt_fix_w(&f, div10r((int32_t)d.p_dW), 0, 7);
    fmt_str(&f, " W");
    if (!other) {
        fmt_fix_w(&f, (int32_t)d.n_on, 0, 4);
        fmt_str(&f, " lan");
    }
    text_col(0, 23, b);

    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_str(&f, "Thang");
    fmt_fix_w(&f, wh_to_c(d.wh), 2, 8);
    fmt_str(&f, " kWh");
    text_col(0, 33, b);
    dev_money(s, &d);
}

/* Trang THIET BI: thiết bị s_dev, hoặc Khac khi s_dev ≥ n; n = 0 → nhắc học; dòng cuối: sự kiện hoặc đang học */
APP_NOINLINE static void draw_dev(void)
{
    svc_energy_sum_t s;
    if (!ui_sum(&s)) {
        header_bar("THIET BI  BAN");
        return;
    }
    if (s.n_cls == 0U) {
        header_bar("THIET BI");
        text_center(16, "CHUA HOC", (uint8_t)DEV_FONT_7X10, false);
        text_center(32, "lenh learn <ten>", (uint8_t)DEV_FONT_6X8, false);
    } else {
        dev_page(s_dev, &s);
    }
    dev_last_line();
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
    diag_row(10, "P", div10r(m.p_dW), div10r(pz.p_dW), have, 0);
    diag_row(19, "V", div10r(m.v_mV / 10), div10r(pz.v_mV / 10), have, 1);
    diag_row(28, "I", div10r(m.i_mA), div10r(pz.i_mA), have, 2);
    diag_row(37, "PF", div10r((int32_t)m.pf_x1000), div10r((int32_t)pz.pf_x1000), have, 2);

    dsp_frame_out_t o;
    svc_meas_latest_raw(&o);
    dsp_calib_t c;
    svc_calib_get(&c);
    char b[24];
    fmt_t f;
    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_char(&f, 'f');
    fmt_fix(&f, (int32_t)m.f_cHz, 2);
    fmt_str(&f, " Q");
    fmt_fix(&f, m.q_dvar, 1);
    text_col(0, 46, b);

    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_str(&f, "k");
    fmt_i32(&f, c.phase_k_q14);
    fmt_str(&f, " Off ");
    fmt_i32(&f, (o.off_v_q4 + 8) / 16);
    fmt_char(&f, '/');
    fmt_i32(&f, (o.off_i_q4 + 8) / 16);
    text_col(0, 55, b);
}

/* Hàng "RTC <trạng thái>/<rtc_err> Fl <st_err> vlq<vlq>" của trang HE THONG (E2: cùng bộ đếm với "stat"; dài nhất
 * "RTC START/0 Fl 0 vlq0" = 21 ký tự khi các số 1 chữ số). Tách hàm cho C2 */
APP_NOINLINE static void sys_rtc_row(uint8_t y, uint32_t vlq)
{
    svc_energy_sum_t s;
    (void)ui_sum(&s);   /* khóa quá hạn → rtc = 0xFF → "?" */
    svc_storage_stats_t ss;
    svc_storage_stats(&ss);
    char b[24];         /* số lớn làm dòng dài hơn 21: fmt cắt ở 23, màn chỉ hiện 21 ký tự */
    fmt_t f;
    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_str(&f, "RTC ");
    fmt_str(&f, bsp_rtc_state_name(s.rtc));
    fmt_char(&f, '/');
    fmt_u32(&f, bsp_rtc_error_count());
    fmt_str(&f, " Fl ");
    fmt_u32(&f, ss.errors);
    fmt_str(&f, " vlq");
    fmt_u32(&f, vlq);
    text_col(0, y, b);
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
    text_col(0, 10, b);

    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_str(&f, "Khung ");
    fmt_u32(&f, ms.frames);
    fmt_str(&f, " mat ");
    fmt_u32(&f, ms.overruns + ms.timeouts);
    text_col(0, 19, b);

    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_str(&f, "ADC ");
    fmt_u32(&f, bsp_adc_error_count());
    fmt_str(&f, " I2C ");
    fmt_u32(&f, bsp_i2c_error_count());
    fmt_str(&f, " WDG ");
    fmt_u32(&f, bsp_wdg_error_count());
    text_col(0, 28, b);

    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_str(&f, "OLED ");
    fmt_u32(&f, s_stats.oled_errors);
    fmt_str(&f, " CPU ");
    fmt_fix(&f, (int32_t)(ms.cyc_max / (BSP_SYS_HZ / 1000U * MEAS_FRAME_MS / 1000U)), 1);   /* 0,1 % của 20 ms */
    fmt_str(&f, "%");
    text_col(0, 37, b);
    sys_rtc_row(46, ms.vloss_qfull);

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
    text_col(0, 55, b);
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

/* Hiện thông báo s ở thanh dòng cuối trong UI_MSG_MS, đè lên mọi trang. s là chuỗi hằng (chỉ giữ con trỏ),
 * ≤ 21 ký tự (dài hơn thì cắt) */
static void ui_msg(const char *s)
{
    s_msg.pre = "";
    s_msg.s = s;
    s_msg.t = bsp_sys_ms();
}

/* Báo kết quả thao tác what (chuỗi hằng): APP_OK → "DA <what>", lỗi → "LOI <tên lỗi>" (dài nhất "LOI TIMEOUT") */
static void ui_result(app_err_t e, const char *what)
{
    ui_msg((e == APP_OK) ? what : app_err_str(e));
    s_msg.pre = (e == APP_OK) ? "DA " : "LOI ";
}

/* Một nhịp nút, gọi mỗi lần T_UI thức kể cả khi OLED lỗi (learn/sel: mức chân, true = đang đè). ui_btn nhận thao
 * tác (chống dội, bỏ lúc nhả sau khi giữ, bỏ nút kẹt lúc khởi động). Bấm nhanh Chọn đổi trang; giữ Chọn 5 s xóa kWh
 * tháng (như "kwh reset"); giữ 2 nút 5 s xóa tập học rồi xin T_Storage ghi trang 62 (như "nilm clr" + "nilm save").
 * Trả hành động; bấm nhanh Học chưa dùng (màn học dùng sau) */
static ui_btn_act_t handle_buttons(bool learn, bool sel, uint32_t now)
{
    ui_btn_act_t a = ui_btn_step(&s_btn, learn, sel, now);
    if (a == UI_BTN_SHORT_LEARN || a == UI_BTN_SHORT_SELECT) {
        s_stats.presses++;
    }
    if (a == UI_BTN_SHORT_SELECT) {
        if (s_stats.page == PAGE_DEV && s_dev < s_n) {
            s_dev++;   /* thiết bị kế; sau thiết bị cuối là Khac (s_dev = s_n) */
        } else {
            s_stats.page = (uint8_t)((s_stats.page + 1U) % PAGE_COUNT);
            s_dev = 0U;
        }
    } else if (a == UI_BTN_ERASE_KWH) {
        ui_result(svc_energy_reset_month(), "XOA kWh");   /* "DA XOA kWh" */
    } else if (a == UI_BTN_ERASE_LEARN) {
        app_err_t e = svc_nilm_clear();
        if (e == APP_OK) {
            e = svc_storage_request_save_nilm();
        }
        ui_result(e, "XOA HOC");   /* "DA XOA HOC" */
    }
    return a;
}

/* Đè lên dòng cuối của mọi trang: đang giữ nút → "GIU <s>s: XOA kWh|HOC"; không thì thông báo còn hạn.
 * Đọc giờ mới (không dùng mốc đầu vòng): thông báo vừa đặt trong vòng này có s_msg.t muộn hơn mốc đó */
APP_NOINLINE static void draw_overlay(void)
{
    const uint32_t now = bsp_sys_ms();
    char b[LINE_MAX_CH + 1U];
    fmt_t f;
    fmt_init(&f, b, (uint16_t)sizeof b);
    uint8_t left = 0;
    ui_hold_t h = ui_btn_hold(&s_btn, now, &left);
    if (h != UI_HOLD_NONE) {
        fmt_str(&f, "GIU ");
        fmt_u32(&f, left);
        fmt_str(&f, "s: ");
        fmt_str(&f, (h == UI_HOLD_KWH) ? "XOA kWh" : "XOA HOC");   /* cùng chuỗi với "DA XOA …" */
    } else if (s_msg.s != NULL && (uint32_t)(now - s_msg.t) < UI_MSG_MS) {
        fmt_str(&f, s_msg.pre);
        fmt_str(&f, s_msg.s);
    } else {
        s_msg.s = NULL;   /* hết hạn: bỏ hẳn, để mốc ms quay vòng (49 ngày) không làm hiện lại */
        return;
    }
    foot_bar(b);
}

void svc_ui_task(void *arg)
{
    (void)arg;
    s_tid = osThreadGetId();
    ui_btn_init(&s_btn);   /* chờ thấy 2 nút cùng nhả: nút kẹt lúc khởi động không bao giờ xóa */
    bsp_io_set_btn_callback(ui_btn_cb);
    if (dev_ssd1306_init() == APP_OK) {
        s_stats.oled_ok = 1U;
    } else {
        s_stats.oled_errors++;
        s_retry_at = bsp_sys_ms() + UI_OLED_RETRY_MS;
    }
    uint32_t wait = UI_PERIOD_MS;
    for (;;) {
        alive_beat((uint8_t)APP_TASK_UI);
        /* Cờ EXTI (cạnh xuống) chỉ để thức ngay lúc đè; còn nút đè thì đọc mức mỗi UI_BTN_POLL_MS để thấy lúc nhả */
        (void)osThreadFlagsWait(BTN_FLAG(BSP_BTN_LEARN) | BTN_FLAG(BSP_BTN_SELECT), osFlagsWaitAny, wait); /* hết giờ là bình thường */
        uint32_t now = bsp_sys_ms();
        const bool learn = bsp_io_btn_down((uint8_t)BSP_BTN_LEARN);
        const bool sel = bsp_io_btn_down((uint8_t)BSP_BTN_SELECT);
        (void)handle_buttons(learn, sel, now); /* hành động đã làm xong bên trong; bấm nhanh Học chưa dùng */
        wait = (learn || sel) ? UI_BTN_POLL_MS : UI_PERIOD_MS;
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
        draw_overlay();
        if (dev_ssd1306_flush() != APP_OK) {
            s_stats.oled_ok = 0U;
            s_stats.oled_errors++;
            s_retry_at = now + UI_OLED_RETRY_MS;
        }
    }
}
