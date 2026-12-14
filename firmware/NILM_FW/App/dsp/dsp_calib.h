/* dsp_calib.h — Hệ số hiệu chuẩn và đổi kết quả khung (LSB) sang MeasFrame (mV, mA, 0,1 W…)
 * Lớp      : dsp
 * Vào/Ra   : dsp_frame_out_t + dsp_calib_t → MeasFrame
 * Gọi từ   : svc_meas (mỗi khung), svc_calib (kiểm hệ số trước khi dùng/lưu)
 * Dùng chung: không có trạng thái; dsp_calib_t do svc_calib giữ, lưu flash qua nv_record (12 B)
 * Lỗi      : hệ số ngoài dải → APP_ERR_RANGE (bên gọi dùng mặc định, OLED báo "CAL MAC DINH")
 * Hằng số  : DSP_CALIB_*_DEFAULT, DSP_CALIB_*_MIN/MAX
 * Cách thử : test_dsp.c (dsp_calib_check_ranges, dsp_calib_negative_ki_flips_p), test_vectors.c (khớp từng bit) */
#ifndef DSP_CALIB_H
#define DSP_CALIB_H

#include <stdint.h>

#include "app_err.h"
#include "dsp_frame.h"
#include "meas_frame.h"

/* Mặc định từ thiết kế (docs/00 B5): LSB = 3,3 V/4096 = 805,66 µV.
 * Áp: phân áp 1/16 × biến áp 220 V → 11 V (tỉ số 20) → 805,66 × 16 × 20 = 257.813 µV lưới mỗi LSB.
 * Dòng: burden 180 Ω, CT 2000:1 → 805,66 / 180 × 2000 = 8.952 µA mỗi LSB.
 * Pha: thiết kế dự đoán V sớm 3,3° (do T1), nhưng đo trên mạch thật (bình đun thuần trở 6,3 A, 14/12/2026)
 *   thì V TRỄ 3,73° so với I ở đầu vào ADC (SCT + burden 180 Ω làm I sớm pha nhiều hơn).
 *   Làm sớm V 3,73° (0,66 mẫu) → k = 1,664 → 27264 (Q14). Lệch pha SCT đổi theo mức dòng: chỉ đúng quanh vài A. */
#define DSP_CALIB_KV_DEFAULT 257813
#define DSP_CALIB_KI_DEFAULT 8952
#define DSP_CALIB_K_DEFAULT  27264
#define DSP_CALIB_KV_MIN     150000
#define DSP_CALIB_KV_MAX     400000
#define DSP_CALIB_KI_MIN     5000      /* so với |ki|; ki âm = CT lắp ngược */
#define DSP_CALIB_KI_MAX     15000

typedef struct {
    int32_t kv_uV;        /* µV lưới mỗi LSB áp */
    int32_t ki_uA;        /* µA tải mỗi LSB dòng (âm nếu CT lắp ngược) */
    int16_t phase_k_q14;  /* hệ số PHASECAL Q14, 0..32767 (k 0..2; 16384 = không dịch pha) */
    int16_t reserved;     /* = 0 */
} dsp_calib_t;

/* Ghi hệ số mặc định của thiết kế */
void dsp_calib_default(dsp_calib_t *c);

/* APP_OK nếu mọi hệ số trong dải, APP_ERR_RANGE nếu không */
APP_MUST_CHECK app_err_t dsp_calib_check(const dsp_calib_t *c);

/* Đổi kết quả khung o sang MeasFrame m (src = ADC), gắn t_ms, seq và cờ VALID/CLIPPED/VLOSS */
void dsp_calib_apply(const dsp_frame_out_t *o, const dsp_calib_t *c, uint32_t t_ms, uint16_t seq, MeasFrame *m);

#endif
