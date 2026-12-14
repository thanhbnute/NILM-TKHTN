/* dsp_isqrt.c — Căn nguyên theo từng cặp bit (phương pháp "digit-by-digit") */
#include "dsp_isqrt.h"

uint32_t dsp_isqrt64(uint64_t x)
{
    uint64_t res = 0;
    uint64_t bit = (uint64_t)1U << 62;
    while (bit > x) {
        bit >>= 2;
    }
    while (bit != 0U) {
        if (x >= res + bit) {
            x -= res + bit;
            res = (res >> 1) + bit;
        } else {
            res >>= 1;
        }
        bit >>= 2;
    }
    return (uint32_t)res;
}
