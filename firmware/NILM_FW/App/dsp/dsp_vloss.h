/* dsp_vloss.h — Phát hiện mất điện lưới nhanh (≤ 1 khung 20 ms) để ghi khẩn kWh
 * Lớp      : dsp
 * Vào/Ra   : MeasFrame mỗi 20 ms → true đúng 1 lần khi áp lưới biến mất sau khi đã "canh"
 * Gọi từ   : svc_meas (process_half, ngay sau dsp_calib_apply)
 * Dùng chung: dsp_vloss_t do svc_meas giữ, chỉ T_Measure ghi; T_Storage đọc armed qua svc_meas_mains_ok (điện lưới
 *            ổn định thì mới xóa trang 63)
 * Lỗi      : không có (hàm thuần)
 * Hằng số  : KWH_VLOSS_MV, KWH_VARM_MV, KWH_ARM_FRAMES
 * Cách thử : test_vloss.c (5 test) */
#ifndef DSP_VLOSS_H
#define DSP_VLOSS_H

#include <stdbool.h>
#include <stdint.h>

#include "meas_frame.h"

/* Canh chỉ sau KWH_ARM_FRAMES khung liền có VALID và áp ≥ KWH_VARM_MV: cấp nguồn bằng USB (áp 0 V) không bao giờ báo. */
typedef struct {
    uint8_t n_ok;   /* số khung tốt liên tiếp (dừng ở KWH_ARM_FRAMES) */
    bool armed;     /* đang canh */
} dsp_vloss_t;

/* Xóa trạng thái: chưa canh */
void dsp_vloss_init(dsp_vloss_t *v);

/* true đúng 1 lần cho mỗi lần mất điện sau khi đã canh (v_mV < KWH_VLOSS_MV); báo xong thì bỏ canh */
bool dsp_vloss_push(dsp_vloss_t *v, const MeasFrame *m);

#endif
