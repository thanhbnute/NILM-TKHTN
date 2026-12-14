/* nilm_det.c — Phát hiện sự kiện bật/tắt (dịch từ Detector của python/nilm_ref.py)
 *
 * P, Q, h3 của mẫu đều nằm trong toàn thang đo (|P| ≲ 1,2·10^5 dW, h3 ≤ 65535 mA) nên hiệu hai mức và số đối của
 * nó không tràn int32. */
#include "nilm_det.h"

#define DET_F_P  0U
#define DET_F_Q  1U
#define DET_F_H3 2U

static int32_t det_abs(int32_t x)
{
    return x < 0 ? -x : x;
}

/* Một trường của mức: P, Q hoặc h3 */
static int32_t det_field(const nilm_lvl_t *l, uint32_t f)
{
    if (f == DET_F_P) {
        return l->p_dW;
    }
    return f == DET_F_Q ? l->q_dvar : l->h3_mA;
}

/* Trung vị một trường của các mẫu trong vòng: chép, sắp chèn, lấy phần tử [n/2] như sorted(x)[len // 2] của Python.
 * Chỉ gọi khi vòng đủ NILM_WIN_N mẫu. */
static int32_t det_med(const nilm_det_t *d, uint32_t f)
{
    int32_t a[NILM_WIN_N];
    const uint8_t n = d->ring_n;
    for (uint8_t i = 0; i < n; i++) {
        const int32_t v = det_field(&d->ring[i], f);
        uint8_t j = i;
        while (j > 0U && a[j - 1U] > v) {
            a[j] = a[j - 1U];
            j--;
        }
        a[j] = v;
    }
    return a[n / 2U];
}

/* Trung vị (P, Q, h3) của vòng */
static nilm_lvl_t det_ring_level(const nilm_det_t *d)
{
    nilm_lvl_t l;
    l.p_dW = det_med(d, DET_F_P);
    l.q_dvar = det_med(d, DET_F_Q);
    l.h3_mA = det_med(d, DET_F_H3);
    return l;
}

static void det_ring_clear(nilm_det_t *d)
{
    d->ring_n = 0U;
    d->ring_head = 0U;
}

/* Thêm mẫu vào vòng; đầy thì đè mẫu cũ nhất (thứ tự không quan trọng: chỉ lấy trung vị và max − min) */
static void det_ring_push(nilm_det_t *d, const nilm_sample_t *s)
{
    nilm_lvl_t *l = &d->ring[d->ring_head];
    l->p_dW = s->p_dW;
    l->q_dvar = s->q_dvar;
    l->h3_mA = s->h3_mA;
    d->ring_head = (uint8_t)((d->ring_head + 1U) % NILM_WIN_N);
    if (d->ring_n < NILM_WIN_N) {
        d->ring_n++;
    }
}

/* Ghi bước nhảy lớn nhất mỗi hướng (lên P, xuống P, lên h3, xuống h3) trong QUÁ_ĐỘ, kèm thời điểm */
static void det_step(nilm_det_t *d, int32_t dp, int32_t dh3, uint32_t t_ms)
{
    const int32_t v[4] = {dp, -dp, dh3, -dh3};
    for (uint32_t k = 0; k < 4U; k++) {
        if (v[k] > d->step_v[k]) {
            d->step_v[k] = v[k];
            d->step_t_ms[k] = t_ms;
        }
    }
}

void nilm_det_init(nilm_det_t *d)
{
    const nilm_lvl_t zero = {0, 0, 0};
    for (uint32_t k = 0; k < NILM_WIN_N; k++) {
        d->ring[k] = zero;
    }
    det_ring_clear(d);
    d->buf_n = 0U;
    d->in_transient = false;
    d->before = zero;
    d->after = zero;
    d->prev_p_dW = 0;
    d->prev_h3_mA = 0;
    d->peak_i_mA = 0;
    for (uint32_t k = 0; k < 4U; k++) {
        d->step_v[k] = 0;
        d->step_t_ms[k] = 0U;
    }
}

bool nilm_det_level(const nilm_det_t *d, nilm_lvl_t *lvl)
{
    if (d->in_transient || d->ring_n < NILM_WIN_N) {
        return false;
    }
    *lvl = det_ring_level(d);
    return true;
}

/* ỔN_ĐỊNH: mẫu lệch trung vị 1 s quá ngưỡng (P hoặc h3) → vào QUÁ_ĐỘ; true nếu đã vào */
static bool det_try_trigger(nilm_det_t *d, const nilm_sample_t *s)
{
    if (d->ring_n < NILM_WIN_N) {
        return false;
    }
    const nilm_lvl_t med = det_ring_level(d);
    if (det_abs(s->p_dW - med.p_dW) <= NILM_EV_TRIG_DW && det_abs(s->h3_mA - med.h3_mA) <= NILM_EV_TRIG_H3) {
        return false;
    }
    d->before = med;
    det_ring_clear(d);                              /* vòng từ đây là "10 mẫu cuối của QUÁ_ĐỘ" */
    det_ring_push(d, s);
    d->buf_n = 1U;
    d->in_transient = true;
    d->peak_i_mA = s->i_mA;
    for (uint32_t k = 0; k < 4U; k++) {
        d->step_v[k] = 0;
        d->step_t_ms[k] = s->t_ms;
    }
    det_step(d, s->p_dW - med.p_dW, s->h3_mA - med.h3_mA, s->t_ms);
    d->prev_p_dW = s->p_dW;
    d->prev_h3_mA = s->h3_mA;
    return true;
}

bool nilm_det_push(nilm_det_t *d, const nilm_sample_t *s, nilm_event_t *ev)
{
    if (!d->in_transient) {
        if (!det_try_trigger(d, s)) {
            det_ring_push(d, s);
        }
        return false;
    }
    det_ring_push(d, s);
    d->buf_n++;
    if (s->i_mA > d->peak_i_mA) {
        d->peak_i_mA = s->i_mA;
    }
    det_step(d, s->p_dW - d->prev_p_dW, s->h3_mA - d->prev_h3_mA, s->t_ms);
    d->prev_p_dW = s->p_dW;
    d->prev_h3_mA = s->h3_mA;
    bool stable = false;
    if (d->buf_n >= NILM_WIN_N) {
        int32_t lo = d->ring[0].p_dW;
        int32_t hi = lo;
        for (uint32_t k = 1U; k < d->ring_n; k++) {
            const int32_t p = d->ring[k].p_dW;
            lo = p < lo ? p : lo;
            hi = p > hi ? p : hi;
        }
        stable = hi - lo <= NILM_EV_STABLE_RANGE_DW;
    }
    const bool timeout = d->buf_n >= NILM_EV_TIMEOUT_N;
    if (!stable && !timeout) {
        return false;
    }
    /* Ra QUÁ_ĐỘ: vòng (10 mẫu cuối) thành lịch sử ổn định, như hist = last của Python */
    const nilm_lvl_t after = det_ring_level(d);
    d->in_transient = false;
    d->buf_n = 0U;
    d->after = after;
    const int32_t dp = after.p_dW - d->before.p_dW;
    const int32_t dh3 = after.h3_mA - d->before.h3_mA;
    if (det_abs(dp) < NILM_EV_MIN_DW && det_abs(dh3) < NILM_EV_MIN_H3) {
        return false;
    }
    uint32_t k;
    if (det_abs(dp) >= NILM_EV_MIN_DW) {
        k = dp > 0 ? 0U : 1U;
    } else {
        k = dh3 > 0 ? 2U : 3U;
    }
    ev->t_ms = d->step_t_ms[k];
    ev->dp_dW = dp;
    ev->dq_dvar = after.q_dvar - d->before.q_dvar;
    ev->dh3_mA = dh3;
    ev->peak_i_mA = d->peak_i_mA;
    ev->settled = stable;
    return true;
}
