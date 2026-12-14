/* dsp_power.c — Tổng bình phương/tích và kết quả RMS, P, Q */
#include "dsp_power.h"

#include "dsp_isqrt.h"

void dsp_power_reset(dsp_power_acc_t *a)
{
    a->vv = 0;
    a->ii = 0;
    a->vi = 0;
    a->vq = 0;
    a->n = 0;
}

void dsp_power_push(dsp_power_acc_t *a, int32_t v, int32_t i, int32_t v_q)
{
    a->vv += (int64_t)v * v;
    a->ii += (int64_t)i * i;
    a->vi += (int64_t)v * i;
    a->vq += (int64_t)v_q * i;
    a->n++;
}

void dsp_power_result(const dsp_power_acc_t *a, dsp_power_res_t *r)
{
    if (a->n == 0U) {
        r->v_rms_q4 = 0;
        r->i_rms_q4 = 0;
        r->p_q8 = 0;
        r->q_q8 = 0;
        return;
    }
    int64_t n = (int64_t)a->n;
    r->v_rms_q4 = dsp_isqrt64((uint64_t)(a->vv / n));
    r->i_rms_q4 = dsp_isqrt64((uint64_t)(a->ii / n));
    r->p_q8 = a->vi / n;   /* chia nguyên làm tròn về 0, giống python/dsp_ref.py cdiv() */
    r->q_q8 = a->vq / n;
}

int32_t dsp_power_phase_interp(int32_t v_prev, int32_t v_now, int16_t k_q14)
{
    int64_t d = (int64_t)v_now - (int64_t)v_prev;
    return (int32_t)((int64_t)v_prev + (((int64_t)k_q14 * d) >> 14));
}
