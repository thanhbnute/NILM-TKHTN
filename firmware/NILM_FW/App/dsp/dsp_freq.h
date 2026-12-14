/* dsp_freq.h — Tần số lưới từ điểm cắt 0 đi lên của kênh áp (nội suy Q8, trung bình IIR)
 * Lớp      : dsp
 * Vào/Ra   : từng mẫu áp đã trừ offset (Q4) → tần số 0,01 Hz; 0 = không đo được
 * Gọi từ   : dsp_frame
 * Dùng chung: trạng thái nằm trong dsp_freq_t do bên gọi giữ
 * Lỗi      : chu kỳ ngoài 40–70 Hz bị bỏ; quá MEAS_FREQ_TIMEOUT mẫu không có điểm cắt hợp lệ → 0
 * Hằng số  : MEAS_FREQ_MIN_HZ, MEAS_FREQ_MAX_HZ, MEAS_FREQ_TIMEOUT, MEAS_FS_HZ (app_config.h)
 * Cách thử : test_dsp.c (dsp_freq_49_5_and_50_5, dsp_voltage_loss_sets_vloss) */
#ifndef DSP_FREQ_H
#define DSP_FREQ_H

#include <stdbool.h>
#include <stdint.h>

typedef struct {
    uint32_t n;         /* số mẫu đã nhận (quay vòng 2^32) */
    uint32_t last_q8;   /* thời điểm điểm cắt trước, mẫu × 256 (quay vòng) */
    int32_t per_q8;     /* chu kỳ trung bình, mẫu × 256; 0 = chưa có */
    int32_t prev;       /* mẫu trước */
    uint16_t since;     /* số mẫu từ chu kỳ hợp lệ gần nhất (bão hòa ở 65535) */
    bool armed;         /* đã xuống dưới −hyst, chờ cắt 0 đi lên */
    bool have_last;     /* last_q8 hợp lệ */
} dsp_freq_t;

/* Xóa trạng thái (chưa có tần số) */
void dsp_freq_init(dsp_freq_t *f);

/* Nhận một mẫu x (Q4) với ngưỡng trễ hyst (Q4, > 0) */
void dsp_freq_push(dsp_freq_t *f, int32_t x_q4, int32_t hyst_q4);

/* Tần số trung bình, 0,01 Hz; 0 nếu chưa có hoặc quá hạn không thấy điểm cắt */
uint16_t dsp_freq_cHz(const dsp_freq_t *f, uint32_t fs_hz);

#endif
