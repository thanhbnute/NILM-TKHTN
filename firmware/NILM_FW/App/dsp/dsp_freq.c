/* dsp_freq.c — Dò điểm cắt 0 đi lên có trễ, nội suy tuyến tính thời điểm cắt */
#include "dsp_freq.h"

#include "app_config.h"

#define PER_MIN_Q8 ((uint32_t)(MEAS_FS_HZ * 256U / MEAS_FREQ_MAX_HZ))   /* 70 Hz */
#define PER_MAX_Q8 ((uint32_t)(MEAS_FS_HZ * 256U / MEAS_FREQ_MIN_HZ))   /* 40 Hz */

void dsp_freq_init(dsp_freq_t *f)
{
    f->n = 0;
    f->last_q8 = 0;
    f->per_q8 = 0;
    f->prev = 0;
    f->since = UINT16_MAX;
    f->armed = false;
    f->have_last = false;
}

void dsp_freq_push(dsp_freq_t *f, int32_t x_q4, int32_t hyst_q4)
{
    if (x_q4 < -hyst_q4) {
        f->armed = true;
    } else if (f->armed && x_q4 >= 0 && f->prev < 0) {
        /* điểm cắt nằm giữa mẫu n−1 và n: phần lẻ = −prev / (x − prev), Q8 trong [0, 256] */
        uint32_t num = (uint32_t)(-f->prev);
        uint32_t den = (uint32_t)(x_q4 - f->prev);
        uint32_t frac_q8 = (uint32_t)(((uint64_t)num << 8) / den);
        uint32_t t_q8 = ((f->n - 1U) << 8) + frac_q8;
        if (f->have_last) {
            uint32_t per = t_q8 - f->last_q8;
            if (per >= PER_MIN_Q8 && per <= PER_MAX_Q8) {
                if (f->per_q8 == 0) {
                    f->per_q8 = (int32_t)per;
                } else {
                    f->per_q8 += ((int32_t)per - f->per_q8 + 4) >> 3;   /* +4: làm tròn, không lệch về một phía */
                }
                f->since = 0;
            }
        }
        f->last_q8 = t_q8;
        f->have_last = true;
        f->armed = false;
    }
    f->prev = x_q4;
    f->n++;
    if (f->since < UINT16_MAX) {
        f->since++;
    }
    if (f->since > MEAS_FREQ_TIMEOUT) {
        f->per_q8 = 0;   /* mất áp: không giữ tần số cũ; lần có lại gán thẳng */
    }
}

uint16_t dsp_freq_cHz(const dsp_freq_t *f, uint32_t fs_hz)
{
    if (f->per_q8 <= 0 || f->since > MEAS_FREQ_TIMEOUT) {
        return 0;
    }
    uint32_t per = (uint32_t)f->per_q8;
    return (uint16_t)((fs_hz * 25600U + per / 2U) / per);
}
