/* dsp_goertzel.c — s0 = x + c·s1 − s2; |X|² = s1² + s2² − c·s1·s2 */
#include "dsp_goertzel.h"

void dsp_goertzel_init(dsp_goertzel_t *g, int32_t coeff_q14)
{
    g->s1 = 0;
    g->s2 = 0;
    g->coeff_q14 = coeff_q14;
}

void dsp_goertzel_push(dsp_goertzel_t *g, int32_t x_q4)
{
    int64_t s0 = (int64_t)x_q4 + ((g->coeff_q14 * g->s1) >> 14) - g->s2;
    g->s2 = g->s1;
    g->s1 = s0;
}

uint64_t dsp_goertzel_mag2(const dsp_goertzel_t *g)
{
    int64_t m = g->s1 * g->s1 + g->s2 * g->s2 - ((g->coeff_q14 * g->s1) >> 14) * g->s2;
    return (m > 0) ? (uint64_t)m : 0U;
}
