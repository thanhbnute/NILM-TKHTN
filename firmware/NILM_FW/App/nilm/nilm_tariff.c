/* nilm_tariff.c — Xem nilm_tariff.h. Dịch từng luật từ python/energy_ref.py (tariff_ok, cost_vnd, share_vnd, permille, tier). */
#include "nilm_tariff.h"

#define U32_MAX_ 0xFFFFFFFFU

bool nilm_tariff_ok(const nilm_tariff_t *t)
{
    for (uint32_t k = 0; k < 5U; k++) {
        if (t->price_vnd[k] == 0U) {
            return false;
        }
    }
    return 0U < t->limit_kwh[0] && t->limit_kwh[0] < t->limit_kwh[1] && t->limit_kwh[1] < t->limit_kwh[2] &&
           t->limit_kwh[2] < t->limit_kwh[3];
}

/* wh ≤ 2^32 − 1, giá ≤ 65.535: m ≤ 2^32 × 65.535 ≈ 2,8e14. m·(100 + vat) ≤ 2,8e14 × 355 ≈ 1,0e17 < 2^64 ≈ 1,8e19.
 * Kết quả kẹp u32. Mốc không tăng (biểu sai, ok = false): phần bậc tính 0, Python có thể ra số âm lạ; không có vector cho ca này. */
uint32_t nilm_tariff_cost(const nilm_tariff_t *t, uint32_t wh)
{
    uint64_t m = 0;
    uint64_t lo = 0;   /* Wh */
    for (uint32_t k = 0; k < 4U; k++) {
        uint64_t hi = (uint64_t)t->limit_kwh[k] * 1000U;
        uint64_t seg = 0;
        if (wh > lo) {
            seg = (uint64_t)wh - lo;
        }
        if (hi > lo) {
            if (seg > hi - lo) {
                seg = hi - lo;
            }
        } else {
            seg = 0;   /* khớp Python: hi − lo ≤ 0 thì kẹp về 0 */
        }
        m += seg * t->price_vnd[k];
        lo = hi;
    }
    if (wh > lo) {
        m += ((uint64_t)wh - lo) * t->price_vnd[4];
    }
    uint64_t c = (m * (100U + (uint64_t)t->vat_pct) + 50000U) / 100000U;
    return (c > U32_MAX_) ? U32_MAX_ : (uint32_t)c;
}

uint8_t nilm_tariff_tier(const nilm_tariff_t *t, uint32_t wh)
{
    for (uint32_t k = 0; k < 4U; k++) {
        if ((uint64_t)wh <= (uint64_t)t->limit_kwh[k] * 1000U) {
            return (uint8_t)(k + 1U);
        }
    }
    return 5U;
}

/* cost, wh_i ≤ 2^32 − 1: cost·wh_i + wh_tot/2 ≤ (2^32 − 1)² + 2^31 < 2^64 */
uint32_t nilm_tariff_share(uint32_t cost, uint32_t wh_i, uint32_t wh_tot)
{
    if (wh_tot == 0U) {
        return 0U;
    }
    uint64_t s = ((uint64_t)cost * wh_i + wh_tot / 2U) / wh_tot;
    return (s > cost) ? cost : (uint32_t)s;
}

/* wh_i·1000 + wh_tot/2 ≤ 2^32 × 1000 + 2^31 < 2^64 */
uint16_t nilm_tariff_permille(uint32_t wh_i, uint32_t wh_tot)
{
    if (wh_tot == 0U) {
        return 0U;
    }
    uint64_t s = ((uint64_t)wh_i * 1000U + wh_tot / 2U) / wh_tot;
    return (s > 1000U) ? 1000U : (uint16_t)s;
}
