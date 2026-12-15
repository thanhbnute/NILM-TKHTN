/* nilm_tariff.h — Tiền điện 5 bậc có VAT, chia tiền theo thiết bị, tỉ lệ phần nghìn
 * Lớp      : nilm
 * Vào/Ra   : biểu giá + Wh → đồng (đã gồm VAT), bậc 1..5; (tiền, Wh từng thiết bị, Wh tổng) → phần tiền, ‰
 * Gọi từ   : svc_energy (OLED, CLI) và test; bản Python: python/energy_ref.py (Tariff, cost_vnd, share_vnd, permille, tier)
 * Dùng chung: biểu giá do bên gọi giữ (const nilm_tariff_t *); mô-đun không giữ trạng thái, không biến tĩnh
 * Lỗi      : nilm_tariff_ok = false khi có giá = 0 hoặc mốc không tăng; khi đó bên gọi không hiện tiền
 * Hằng số  : TARIFF_LIMIT_KWH_1..4, TARIFF_PRICE_VND_1..5, TARIFF_VAT_PCT (app_config.h)
 * Cách thử : test_energy.c (nilm_vec_tariff: dòng t, s, h của energy_vectors.txt; nilm_tariff_config_values: giá thật) */
#ifndef NILM_TARIFF_H
#define NILM_TARIFF_H

#include <stdbool.h>
#include <stdint.h>

#include "app_config.h"

typedef struct {
    uint16_t limit_kwh[4];   /* mốc trên của bậc 1..4 (kWh) */
    uint16_t price_vnd[5];   /* đồng/kWh chưa VAT, bậc 1..5 */
    uint8_t vat_pct;
} nilm_tariff_t;

/* Mọi giá > 0 và 0 < L1 < L2 < L3 < L4 */
bool nilm_tariff_ok(const nilm_tariff_t *t);

/* Tiền (đồng, làm tròn, đã gồm VAT) cho wh Wh trong tháng; kẹp ở 2^32 − 1 */
uint32_t nilm_tariff_cost(const nilm_tariff_t *t, uint32_t wh);

/* Bậc 1..5 của wh: bậc k nhỏ nhất có wh ≤ L_k·1000, không có thì 5 */
uint8_t nilm_tariff_tier(const nilm_tariff_t *t, uint32_t wh);

/* Phần tiền của một thiết bị = cost·wh_i/wh_tot làm tròn, ≤ cost; wh_tot = 0 thì 0 */
uint32_t nilm_tariff_share(uint32_t cost, uint32_t wh_i, uint32_t wh_tot);

/* Tỉ lệ ‰ làm tròn, ≤ 1000; wh_tot = 0 thì 0 */
uint16_t nilm_tariff_permille(uint32_t wh_i, uint32_t wh_tot);

#endif
