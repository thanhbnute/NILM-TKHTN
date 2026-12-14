/* nilm_dec.c — Decimator: 5 MeasFrame VALID liên tiếp → 1 mẫu 10 Hz (dịch từ Decimator của python/nilm_ref.py) */
#include "nilm_dec.h"

#include "app_config.h"

/* Bỏ phần đang gom */
static void dec_clear(nilm_dec_t *d)
{
    d->sum_p_dW = 0;
    d->sum_q_dvar = 0;
    d->sum_h3_mA = 0;
    d->sum_i_mA = 0;
    d->n = 0U;
}

void nilm_dec_init(nilm_dec_t *d)
{
    dec_clear(d);
    d->last_seq = 0U;
    d->has_seq = false;
}

int32_t nilm_dec_qfix(int32_t p_dW, int32_t q_dvar, uint16_t f_cHz)
{
    if (f_cHz < NILM_F_MIN_CHZ || f_cHz > NILM_F_MAX_CHZ) {
        return q_dvar;
    }
    /* |p| ≤ 2^31, |f − 5000| ≤ 200, × 329: tích ≤ 1,5·10^14 — int64 (dữ liệu thật 48000·200·329 = 3,2·10^9 đã vượt int32).
     * Chia int64 của C làm tròn về 0, đúng như cdiv. */
    int64_t corr = (int64_t)p_dW * ((int64_t)f_cHz - NILM_F_NOM_CHZ) * NILM_Q_FCORR_K / ((int64_t)1 << 20);
    int64_t q = (int64_t)q_dvar + corr;
    if (q > INT32_MAX) {
        q = INT32_MAX;                              /* chỉ khi |Q| ≈ 2^31 dvar: ngoài vật lý, tránh tràn khi ép kiểu */
    } else if (q < INT32_MIN) {
        q = INT32_MIN;
    }
    return (int32_t)q;
}

bool nilm_dec_push(nilm_dec_t *d, const MeasFrame *m, nilm_sample_t *out)
{
    const bool contiguous = d->has_seq && m->seq == (uint16_t)(d->last_seq + 1U);
    d->last_seq = m->seq;
    d->has_seq = true;
    if ((m->flags & MEAS_FLAG_VALID) == 0U) {
        dec_clear(d);
        return false;
    }
    if (!contiguous) {
        dec_clear(d);
    }
    d->sum_p_dW += m->p_dW;
    d->sum_q_dvar += nilm_dec_qfix(m->p_dW, m->q_dvar, m->f_cHz);
    d->sum_h3_mA += m->h3_mA;
    d->sum_i_mA += m->i_mA;
    d->n++;
    if (d->n < NILM_DEC_N) {
        return false;
    }
    /* trung bình của 5 giá trị int32 nằm trong dải int32 */
    out->t_ms = m->t_ms;
    out->p_dW = (int32_t)(d->sum_p_dW / (int64_t)NILM_DEC_N);
    out->q_dvar = (int32_t)(d->sum_q_dvar / (int64_t)NILM_DEC_N);
    out->h3_mA = (int32_t)(d->sum_h3_mA / (int64_t)NILM_DEC_N);
    out->i_mA = (int32_t)(d->sum_i_mA / (int64_t)NILM_DEC_N);
    dec_clear(d);
    return true;
}
