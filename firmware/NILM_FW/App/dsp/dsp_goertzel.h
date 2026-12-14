/* dsp_goertzel.h — Goertzel một bin (hài bậc 3, 5 của dòng) trên một khung, số nguyên
 * Lớp      : dsp
 * Vào/Ra   : mẫu Q4 → |X|² (Q4²); RMS hài Q4 = √(2·|X|²) / N
 * Gọi từ   : dsp_frame
 * Dùng chung: trạng thái nằm trong dsp_goertzel_t do bên gọi giữ (khởi tạo lại mỗi khung)
 * Lỗi      : kết quả âm do làm tròn → 0
 * Hằng số  : DSP_GOERTZEL_K3_Q14 = 2cos(2π·3/64)·2^14, DSP_GOERTZEL_K5_Q14 = 2cos(2π·5/64)·2^14
 * Cách thử : test_dsp.c (dsp_goertzel_bin3, dsp_harmonics_h3_h5) */
#ifndef DSP_GOERTZEL_H
#define DSP_GOERTZEL_H

#include <stdint.h>

#define DSP_GOERTZEL_K3_Q14 31357   /* bin 3 của 64 mẫu = 150 Hz ở 50 Hz */
#define DSP_GOERTZEL_K5_Q14 28898   /* bin 5 = 250 Hz */

typedef struct {
    int64_t s1;
    int64_t s2;
    int32_t coeff_q14;
} dsp_goertzel_t;

/* Xóa trạng thái, đặt hệ số 2cos(ω) dạng Q14 */
void dsp_goertzel_init(dsp_goertzel_t *g, int32_t coeff_q14);

/* Nhận một mẫu */
void dsp_goertzel_push(dsp_goertzel_t *g, int32_t x_q4);

/* |X|² sau các mẫu đã nhận */
uint64_t dsp_goertzel_mag2(const dsp_goertzel_t *g);

#endif
