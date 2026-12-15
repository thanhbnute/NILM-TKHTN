/* nilm_energy.h — Cộng điện năng theo từng thiết bị đã học: chia P, sang ngày/tháng, gắn tập học, đóng gói 54 B
 * Lớp      : nilm
 * Vào/Ra   : khung đo (P) + danh sách thiết bị đang chạy (lớp, mức) → Wh tháng, hôm nay, từng lớp; "Khác" = tổng − các lớp
 * Gọi từ   : svc_energy (T_NILM, dưới mutex NILM) và test; bản Python: python/energy_ref.py (khớp từng bit)
 * Dùng chung: nilm_energy_t do bên gọi giữ; hàm thuần, không biến tĩnh, không HAL/RTOS
 * Lỗi      : nilm_energy_unpack trả APP_ERR_RANGE nếu bản đọc từ flash sai dải (E5), khi đó e giữ nguyên
 * Hằng số  : KWH_DT_MAX_MS, KWH_P_MAX_DW, KWH_BIND_WAIT_S (app_config.h); NILM_WH_UNITS, NILM_ENERGY_REC_LEN
 * Cách thử : test_energy.c (nilm_vec_energy: mọi bước khớp energy_vectors.txt do energy_ref.py sinh) */
#ifndef NILM_ENERGY_H
#define NILM_ENERGY_H

#include <stdbool.h>
#include <stdint.h>

#include "app_config.h"
#include "app_err.h"
#include "meas_frame.h"
#include "nilm_core.h"
#include "nilm_train.h"

#define NILM_WH_UNITS       36000000U   /* 0,1 W × 1 ms = 1 đơn vị; 1 Wh = 36.000.000 đơn vị */
#define NILM_ENERGY_REC_LEN 54U         /* payload bản ghi NV_TYPE_KWH */

#define NILM_DATE_SAME  0U
#define NILM_DATE_ADOPT 1U   /* lần đầu có giờ: nhận kỳ, giữ tổng, xóa "hôm nay" */
#define NILM_DATE_DAY   2U
#define NILM_DATE_MONTH 3U

#define NILM_BIND_SAME    0U
#define NILM_BIND_PENDING 1U   /* tập học ít lớp hơn lúc gắn: chờ, chưa cộng cho từng lớp */
#define NILM_BIND_RESET   2U   /* tập học khác: xóa kWh từng thiết bị, giữ tổng */
#define NILM_BIND_EXTEND  3U   /* thêm lớp ở cuối, giữ kWh cũ */

typedef struct {
    uint32_t wh;
    uint32_t frac;   /* < NILM_WH_UNITS */
} nilm_acc_t;

typedef struct {
    nilm_acc_t total, day, cls[NILM_CLASS_MAX];
    uint32_t last_t_ms;
    uint16_t p_cls_dW[NILM_CLASS_MAX];   /* phần P hiện tại của từng lớp */
    uint16_t p_other_dW;
    uint16_t yymm, bind_crc;             /* yymm 0 = kỳ chưa biết */
    uint8_t n_on[NILM_CLASS_MAX];
    uint8_t dd, n_bind, running, pend_s; /* running: bit lớp đang chạy */
    bool pending, has_t;
} nilm_energy_t;

_Static_assert(sizeof(nilm_energy_t) == 120U, "nilm_energy_t phải đúng 120 B");

/* Xóa hết về 0 (kỳ chưa biết, chưa gắn tập học) */
void nilm_energy_init(nilm_energy_t *e);

/* Một khung đo. Khung không VALID hoặc STALE tính P = 0; Δt kẹp ≤ KWH_DT_MAX_MS (khung đầu: 0).
 * run/n_run: thiết bị đang chạy (cls, mức = p_dW); mục có cls ngoài 0…7 bị bỏ; n_run kẹp ≤ NILM_CLASS_MAX. */
void nilm_energy_frame(nilm_energy_t *e, const MeasFrame *m, const nilm_run_t *run, uint8_t n_run);

/* Đếm số lần bật của lớp cls khi act = NILM_ACT_ON (bỏ qua khi đang chờ gắn tập học) */
void nilm_energy_on(nilm_energy_t *e, uint8_t act, int8_t cls);

/* Báo ngày giờ hiện tại (yymm = năm%100·100 + tháng). Trả NILM_DATE_* */
uint8_t nilm_energy_date(nilm_energy_t *e, uint16_t yymm, uint8_t dd);

/* Gắn tập học (gọi mỗi giây): tên lớp đổi → xóa kWh từng thiết bị; n_cls kẹp ≤ 8. Trả NILM_BIND_* */
uint8_t nilm_energy_bind(nilm_energy_t *e, const nilm_train_t *t);

/* CRC16-MODBUS của n tên, mỗi tên đệm 0 đủ NILM_NAME_LEN byte; n = 0 → 0xFFFF */
uint16_t nilm_energy_name_crc(const nilm_train_t *t, uint8_t n);

/* "Khác" (Wh) = tổng − các lớp trong min(n_cls, n_bind, 8) lớp đầu; không âm */
uint32_t nilm_energy_other_wh(const nilm_energy_t *e, uint8_t n_cls);

/* Xóa kWh (tổng, hôm nay, từng lớp, số lần bật); có giờ thì nhận kỳ mới, không thì giữ kỳ cũ */
void nilm_energy_reset(nilm_energy_t *e, uint16_t yymm, uint8_t dd, bool has_time);

/* Đóng gói 54 B little-endian: total, day, cls[8] (u32), yymm, bind_crc (u16), dd, n_bind, n_on[8] */
void nilm_energy_pack(const nilm_energy_t *e, uint8_t out[NILM_ENERGY_REC_LEN]);

/* Bản đọc từ flash hợp lệ: kỳ (0,0) hoặc năm 26…99, tháng 1…12, ngày 1…31; n_bind ≤ 8 */
bool nilm_energy_valid(const uint8_t in[NILM_ENERGY_REC_LEN]);

/* Nạp từ bản đã lưu (phần còn lại về 0). APP_ERR_RANGE nếu !valid, khi đó e giữ nguyên */
APP_MUST_CHECK app_err_t nilm_energy_unpack(nilm_energy_t *e, const uint8_t in[NILM_ENERGY_REC_LEN]);

#endif
