/* nilm_energy.c — Xem nilm_energy.h. Dịch từng luật từ python/energy_ref.py (Acc, split, Energy). */
#include "nilm_energy.h"

#include <string.h>

#include "crc16.h"

#define U32_MAX_ 0xFFFFFFFFU

/* Cộng x đơn vị dW·ms. x ≤ 65.535 × 2.000 = 131.070.000; frac < 36.000.000 nên frac + x < 2^32 (vừa u32).
 * wh bão hòa ở 2^32 − 1. */
static void acc_add(nilm_acc_t *a, uint32_t x)
{
    uint32_t f = a->frac + x;
    uint32_t q = f / NILM_WH_UNITS;
    a->wh = (a->wh > U32_MAX_ - q) ? U32_MAX_ : a->wh + q;
    a->frac = f % NILM_WH_UNITS;
}

static void acc_clear(nilm_acc_t *a)
{
    a->wh = 0U;
    a->frac = 0U;
}

static void clear_cls(nilm_energy_t *e)
{
    for (uint32_t i = 0; i < NILM_CLASS_MAX; i++) {
        acc_clear(&e->cls[i]);
        e->n_on[i] = 0U;
    }
}

void nilm_energy_init(nilm_energy_t *e)
{
    memset(e, 0, sizeof *e);
    e->bind_crc = 0xFFFFU;
}

void nilm_energy_frame(nilm_energy_t *e, const MeasFrame *m, const nilm_run_t *run, uint8_t n_run)
{
    bool ok = ((m->flags & MEAS_FLAG_VALID) != 0U) && ((m->flags & MEAS_FLAG_STALE) == 0U);
    uint32_t p = 0U;
    if (ok && m->p_dW > 0) {
        p = (m->p_dW > KWH_P_MAX_DW) ? (uint32_t)KWH_P_MAX_DW : (uint32_t)m->p_dW;
    }
    uint32_t dt = 0U;
    if (e->has_t) {
        dt = m->t_ms - e->last_t_ms;   /* mod 2^32: quay vòng bộ đếm ms vẫn đúng */
        if (dt > KWH_DT_MAX_MS) {
            dt = KWH_DT_MAX_MS;
        }
    }
    e->last_t_ms = m->t_ms;
    e->has_t = true;

    if (n_run > NILM_CLASS_MAX) {
        n_run = (uint8_t)NILM_CLASS_MAX;
    }
    uint8_t cls[NILM_CLASS_MAX];
    uint32_t lv[NILM_CLASS_MAX];
    uint32_t part[NILM_CLASS_MAX];
    uint32_t n = 0U;
    uint32_t s = 0U;   /* tổng mức ≤ 8 × 65.535 */
    for (uint8_t i = 0U; i < n_run; i++) {
        if (run[i].cls < 0 || (uint32_t)run[i].cls >= NILM_CLASS_MAX) {
            continue;
        }
        int32_t x = run[i].p_dW;
        x = (x < 0) ? 0 : (x > KWH_P_MAX_DW) ? KWH_P_MAX_DW : x;
        cls[n] = (uint8_t)run[i].cls;
        lv[n] = (uint32_t)x;
        s += lv[n];
        n++;
    }
    /* S ≤ P giữ nguyên; ngược lại co tỉ lệ mức·P / S (mức·P ≤ 65.535² vừa u32) */
    uint32_t sum = 0U;
    for (uint32_t k = 0U; k < n; k++) {
        part[k] = (s <= p) ? lv[k] : (lv[k] * p) / s;
        sum += part[k];
    }
    memset(e->p_cls_dW, 0, sizeof e->p_cls_dW);
    e->running = 0U;
    for (uint32_t k = 0U; k < n; k++) {
        e->p_cls_dW[cls[k]] = (uint16_t)(e->p_cls_dW[cls[k]] + part[k]);   /* tổng phần ≤ p ≤ 65.535 */
        e->running = (uint8_t)(e->running | (1U << cls[k]));
    }
    e->p_other_dW = (uint16_t)(p - sum);

    acc_add(&e->total, p * dt);   /* ≤ 65.535 × 2.000 */
    acc_add(&e->day, p * dt);
    if (!e->pending) {
        for (uint32_t k = 0U; k < n; k++) {
            if (cls[k] < e->n_bind) {
                acc_add(&e->cls[cls[k]], part[k] * dt);
            }
        }
    }
}

void nilm_energy_on(nilm_energy_t *e, uint8_t act, int8_t cls)
{
    if (act == NILM_ACT_ON && cls >= 0 && (uint32_t)cls < NILM_CLASS_MAX && !e->pending) {
        if (e->n_on[cls] < 255U) {
            e->n_on[cls]++;
        }
    }
}

uint8_t nilm_energy_date(nilm_energy_t *e, uint16_t yymm, uint8_t dd)
{
    if (e->yymm == 0U) {
        e->yymm = yymm;
        e->dd = dd;
        acc_clear(&e->day);
        return NILM_DATE_ADOPT;
    }
    if (yymm != e->yymm) {
        acc_clear(&e->total);
        acc_clear(&e->day);
        clear_cls(e);
        e->yymm = yymm;
        e->dd = dd;
        return NILM_DATE_MONTH;
    }
    if (dd != e->dd) {
        acc_clear(&e->day);
        e->dd = dd;
        return NILM_DATE_DAY;
    }
    return NILM_DATE_SAME;
}

uint16_t nilm_energy_name_crc(const nilm_train_t *t, uint8_t n)
{
    uint16_t crc = CRC16_INIT;
    if (n > NILM_CLASS_MAX) {
        n = (uint8_t)NILM_CLASS_MAX;
    }
    for (uint8_t i = 0U; i < n; i++) {
        uint8_t buf[NILM_NAME_LEN];
        memset(buf, 0, sizeof buf);
        for (uint32_t k = 0U; k < NILM_NAME_LEN && t->name[i][k] != '\0'; k++) {
            buf[k] = (uint8_t)t->name[i][k];
        }
        crc = crc16_modbus_update(crc, buf, (uint16_t)NILM_NAME_LEN);
    }
    return crc;
}

static void rebind(nilm_energy_t *e, const nilm_train_t *t, uint8_t n)
{
    clear_cls(e);
    e->n_bind = n;
    e->bind_crc = nilm_energy_name_crc(t, n);
    e->pending = false;
    e->pend_s = 0U;
}

uint8_t nilm_energy_bind(nilm_energy_t *e, const nilm_train_t *t)
{
    uint8_t n = (t->n_cls > NILM_CLASS_MAX) ? (uint8_t)NILM_CLASS_MAX : t->n_cls;
    if (n < e->n_bind) {
        if (e->pend_s < 255U) {
            e->pend_s++;
        }
        if (e->pend_s >= KWH_BIND_WAIT_S) {
            rebind(e, t, n);
            return NILM_BIND_RESET;
        }
        e->pending = true;
        return NILM_BIND_PENDING;
    }
    e->pend_s = 0U;
    if (nilm_energy_name_crc(t, e->n_bind) != e->bind_crc) {
        rebind(e, t, n);
        return NILM_BIND_RESET;
    }
    e->pending = false;
    if (n > e->n_bind) {
        e->n_bind = n;
        e->bind_crc = nilm_energy_name_crc(t, n);
        return NILM_BIND_EXTEND;
    }
    return NILM_BIND_SAME;
}

uint32_t nilm_energy_other_wh(const nilm_energy_t *e, uint8_t n_cls)
{
    uint32_t lim = n_cls;
    if (lim > e->n_bind) {
        lim = e->n_bind;
    }
    if (lim > NILM_CLASS_MAX) {
        lim = NILM_CLASS_MAX;
    }
    uint64_t s = 0U;   /* ≤ 8 × 2^32 */
    for (uint32_t i = 0U; i < lim; i++) {
        s += e->cls[i].wh;
    }
    return (s >= e->total.wh) ? 0U : (uint32_t)(e->total.wh - s);
}

void nilm_energy_reset(nilm_energy_t *e, uint16_t yymm, uint8_t dd, bool has_time)
{
    acc_clear(&e->total);
    acc_clear(&e->day);
    clear_cls(e);
    if (has_time) {
        e->yymm = yymm;
        e->dd = dd;
    }
}

/* ---- đóng gói 54 B: u32 ×10 (0…39), yymm (40), bind_crc (42), dd (44), n_bind (45), n_on ×8 (46…53) */
static void put32(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
    p[2] = (uint8_t)(v >> 16);
    p[3] = (uint8_t)(v >> 24);
}

static uint32_t get32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static uint16_t get16(const uint8_t *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

void nilm_energy_pack(const nilm_energy_t *e, uint8_t out[NILM_ENERGY_REC_LEN])
{
    put32(&out[0], e->total.wh);
    put32(&out[4], e->day.wh);
    for (uint32_t i = 0U; i < NILM_CLASS_MAX; i++) {
        put32(&out[8U + 4U * i], e->cls[i].wh);
    }
    out[40] = (uint8_t)e->yymm;
    out[41] = (uint8_t)(e->yymm >> 8);
    out[42] = (uint8_t)e->bind_crc;
    out[43] = (uint8_t)(e->bind_crc >> 8);
    out[44] = e->dd;
    out[45] = e->n_bind;
    memcpy(&out[46], e->n_on, NILM_CLASS_MAX);
}

bool nilm_energy_valid(const uint8_t in[NILM_ENERGY_REC_LEN])
{
    uint32_t yymm = get16(&in[40]);
    uint32_t dd = in[44];
    uint32_t n_bind = in[45];
    uint32_t yy = yymm / 100U;
    uint32_t mm = yymm % 100U;
    bool period = (yymm == 0U && dd == 0U) || (yy >= 26U && yy <= 99U && mm >= 1U && mm <= 12U && dd >= 1U && dd <= 31U);
    return period && n_bind <= NILM_CLASS_MAX;
}

app_err_t nilm_energy_unpack(nilm_energy_t *e, const uint8_t in[NILM_ENERGY_REC_LEN])
{
    if (!nilm_energy_valid(in)) {
        return APP_ERR_RANGE;
    }
    nilm_energy_init(e);
    e->total.wh = get32(&in[0]);
    e->day.wh = get32(&in[4]);
    for (uint32_t i = 0U; i < NILM_CLASS_MAX; i++) {
        e->cls[i].wh = get32(&in[8U + 4U * i]);
    }
    e->yymm = get16(&in[40]);
    e->bind_crc = get16(&in[42]);
    e->dd = in[44];
    e->n_bind = in[45];
    memcpy(e->n_on, &in[46], NILM_CLASS_MAX);
    return APP_OK;
}
