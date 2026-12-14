/* dsp_offset.c — IIR offset trên trung bình khung */
#include "dsp_offset.h"

void dsp_offset_init(dsp_offset_t *o, int32_t mid_lsb)
{
    o->mid_q16 = mid_lsb * 65536;
    o->primed = false;
}

void dsp_offset_update(dsp_offset_t *o, uint32_t sum_raw, uint16_t n, uint8_t shift)
{
    if (n == 0U) {
        return;
    }
    int32_t mean_q16 = (int32_t)(((uint64_t)sum_raw << 16) / n);
    if (!o->primed) {
        o->mid_q16 = mean_q16;
        o->primed = true;
    } else {
        o->mid_q16 += (mean_q16 - o->mid_q16) >> shift;
    }
}

int32_t dsp_offset_q4(const dsp_offset_t *o)
{
    return (o->mid_q16 + 2048) >> 12;
}
