/* svc_energy.c — xem svc_energy.h. Trạng thái nằm sau mutex NILM của svc_nilm; RTC chỉ đụng ở tick (T_NILM). */
#include "svc_energy.h"

#include "app_config.h"
#include "bsp_rtc.h"
#include "civil.h"
#include "nilm_tariff.h"
#include "svc_nilm.h"
#include "svc_storage.h"

static const nilm_tariff_t s_tariff = {
    {TARIFF_LIMIT_KWH_1, TARIFF_LIMIT_KWH_2, TARIFF_LIMIT_KWH_3, TARIFF_LIMIT_KWH_4},
    {TARIFF_PRICE_VND_1, TARIFF_PRICE_VND_2, TARIFF_PRICE_VND_3, TARIFF_PRICE_VND_4, TARIFF_PRICE_VND_5},
    TARIFF_VAT_PCT,
};

/* ---- Sau mutex NILM (trước RTOS: chỉ svc_energy_init ghi) */
static nilm_energy_t s_e;
static uint32_t s_sec;          /* giờ RTC ở nhịp 1 s gần nhất; 0 = chưa có giờ */
static uint32_t s_set_sec;      /* giờ chờ T_NILM ghi vào RTC */
static uint32_t s_tick_ms;      /* bsp_sys_ms() của nhịp 1 s gần nhất */
static bool s_set_pending;      /* có giờ chờ đặt */
static bool s_ticked;           /* đã có nhịp 1 s đầu tiên */
static bool s_want_save;        /* có thay đổi cần ghi trang 63 (xin lại mỗi nhịp tới khi hàng đợi nhận) */
static uint8_t s_n_cls;         /* số lớp của tập học ở nhịp 1 s gần nhất */
static uint8_t s_rtc;           /* BSP_RTC_* ở nhịp 1 s gần nhất */
static uint8_t s_load;          /* app_err_t: nạp nhật ký lúc khởi động */

/* Kết quả gắn tập học đổi n_bind/bind_crc hoặc xóa kWh từng thiết bị: cần ghi */
static bool bind_changed(uint8_t r)
{
    return r == NILM_BIND_RESET || r == NILM_BIND_EXTEND;
}

void svc_energy_init(void)
{
    nilm_energy_init(&s_e);
    uint8_t p[NILM_ENERGY_REC_LEN];
    app_err_t e = svc_storage_load_kwh(p);
    if (e == APP_OK) {
        e = nilm_energy_unpack(&s_e, p);    /* RANGE thì s_e giữ trạng thái vừa init (load_kwh đã lọc dải) */
    }
    s_load = (uint8_t)e;
    const nilm_train_t *t = svc_nilm_train_locked();   /* trước RTOS: chưa task nào giữ khóa */
    s_n_cls = t->n_cls;
    s_want_save = bind_changed(nilm_energy_bind(&s_e, t));
    s_rtc = bsp_rtc_state();
    s_sec = 0U;
    s_set_pending = false;
    s_ticked = false;
}

void svc_energy_frame_locked(const MeasFrame *m, const nilm_core_t *c)
{
    nilm_energy_frame(&s_e, m, c->run, c->n_run);
}

void svc_energy_event_locked(const nilm_decision_t *d)
{
    nilm_energy_on(&s_e, d->act, d->cls);
}

/* Đọc RTC; có giờ (≥ RTC_SEC_MIN) thì báo ngày cho nilm_energy (sang ngày/tháng), không thì s_sec = 0 */
static void tick_date(void)
{
    uint32_t sec = 0U;
    if (bsp_rtc_get(&sec) != APP_OK || sec < RTC_SEC_MIN) {
        s_sec = 0U;     /* chưa RUN hoặc chưa đặt giờ: vẫn cộng, không sang kỳ */
        return;
    }
    s_sec = sec;
    civil_t c;
    civil_from_sec(sec, &c);
    if (nilm_energy_date(&s_e, civil_yymm(&c), c.d) != NILM_DATE_SAME) {
        s_want_save = true;
    }
}

void svc_energy_tick_locked(uint32_t now_ms, const nilm_train_t *t)
{
    if (s_ticked && now_ms - s_tick_ms < KWH_TICK_MS) {
        return;
    }
    s_ticked = true;
    s_tick_ms = now_ms;
    bsp_rtc_poll(now_ms);
    if (s_set_pending && bsp_rtc_state() == BSP_RTC_RUN) {
        s_set_pending = false;
        if (bsp_rtc_set(s_set_sec) != APP_OK) {
            /* TIMEOUT đã được bsp_rtc đếm (bsp_rtc_error_count); người dùng đặt lại bằng lệnh "time" */
        }
    }
    s_rtc = bsp_rtc_state();
    tick_date();
    s_n_cls = t->n_cls;
    if (bind_changed(nilm_energy_bind(&s_e, t))) {
        s_want_save = true;
    }
    if (s_want_save && svc_storage_request_save_kwh() == APP_OK) {
        s_want_save = false;    /* hàng đợi đầy: xin lại ở nhịp sau */
    }
}

app_err_t svc_energy_sum(svc_energy_sum_t *s)
{
    app_err_t e = svc_nilm_lock(NILM_LOCK_MS);
    if (e != APP_OK) {
        return e;
    }
    s->sec = s_sec;
    s->wh_total = s_e.total.wh;
    s->wh_day = s_e.day.wh;
    s->wh_other = nilm_energy_other_wh(&s_e, s_n_cls);
    s->yymm = s_e.yymm;
    s->bind_crc = s_e.bind_crc;
    s->p_other_dW = s_e.p_other_dW;
    s->dd = s_e.dd;
    s->n_bind = s_e.n_bind;
    s->n_cls = s_n_cls;
    s->rtc = s_rtc;
    s->load = s_load;
    s->pending = s_e.pending;
    svc_nilm_unlock();
    /* tiền tính ngoài khóa: chỉ cần wh_total đã chép */
    s->tariff_ok = nilm_tariff_ok(&s_tariff);
    s->vnd = s->tariff_ok ? nilm_tariff_cost(&s_tariff, s->wh_total) : 0U;
    s->tier = s->tariff_ok ? nilm_tariff_tier(&s_tariff, s->wh_total) : 0U;
    return APP_OK;
}

app_err_t svc_energy_dev(uint8_t cls, svc_energy_dev_t *d)
{
    if (cls >= NILM_CLASS_MAX && cls != SVC_ENERGY_OTHER) {
        return APP_ERR_RANGE;
    }
    app_err_t e = svc_nilm_lock(NILM_LOCK_MS);
    if (e != APP_OK) {
        return e;
    }
    if (cls < NILM_CLASS_MAX) {
        d->wh = s_e.cls[cls].wh;
        d->p_dW = s_e.p_cls_dW[cls];
        d->n_on = s_e.n_on[cls];
        d->on = (((uint32_t)s_e.running >> cls) & 1U) != 0U;    /* bit cls của running */
    } else {    /* SVC_ENERGY_OTHER (giá trị khác đã bị từ chối ở trên) */
        d->wh = nilm_energy_other_wh(&s_e, s_n_cls);
        d->p_dW = s_e.p_other_dW;
        d->n_on = 0U;
        d->on = false;
    }
    const uint32_t total = s_e.total.wh;
    svc_nilm_unlock();
    d->vnd = nilm_tariff_ok(&s_tariff) ? nilm_tariff_share(nilm_tariff_cost(&s_tariff, total), d->wh, total) : 0U;
    d->permille = nilm_tariff_permille(d->wh, total);
    return APP_OK;
}

app_err_t svc_energy_set_time(uint32_t sec)
{
    if (sec < RTC_SEC_MIN) {
        return APP_ERR_RANGE;   /* trước 2026-01-01: tick sẽ coi là chưa có giờ */
    }
    app_err_t e = svc_nilm_lock(NILM_LOCK_MS);
    if (e != APP_OK) {
        return e;
    }
    if (s_rtc != BSP_RTC_RUN) {
        e = APP_ERR_STATE;
    } else {
        s_set_sec = sec;
        s_set_pending = true;
    }
    svc_nilm_unlock();
    return e;
}

app_err_t svc_energy_reset_month(void)
{
    app_err_t e = svc_nilm_lock(NILM_LOCK_MS);
    if (e != APP_OK) {
        return e;
    }
    const bool has_time = s_sec != 0U;
    civil_t c = {0};
    if (has_time) {
        civil_from_sec(s_sec, &c);
    }
    nilm_energy_reset(&s_e, has_time ? civil_yymm(&c) : 0U, c.d, has_time);   /* chưa có giờ: giữ kỳ cũ */
    s_want_save = true;
    svc_nilm_unlock();
    return APP_OK;
}

app_err_t svc_energy_pack(uint8_t out[NILM_ENERGY_REC_LEN], uint32_t timeout_ms)
{
    app_err_t e = svc_nilm_lock(timeout_ms);
    if (e != APP_OK) {
        return e;
    }
    nilm_energy_pack(&s_e, out);
    svc_nilm_unlock();
    return APP_OK;
}
