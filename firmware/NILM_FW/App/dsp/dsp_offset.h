/* dsp_offset.h — Ước lượng mức một chiều (VMID) của một kênh ADC bằng IIR trên trung bình mỗi khung
 * Lớp      : dsp
 * Vào/Ra   : tổng mẫu thô của khung → offset Q4 (LSB × 16) để trừ khỏi khung sau
 * Gọi từ   : dsp_frame (mỗi kênh một dsp_offset_t)
 * Dùng chung: trạng thái nằm trong dsp_offset_t do bên gọi giữ
 * Lỗi      : n = 0 → bỏ qua
 * Hằng số  : MEAS_OFFSET_SHIFT (app_config.h)
 * Cách thử : test_dsp.c (dsp_offset_first_frame_then_iir); lệnh "stat" in offset hai kênh */
#ifndef DSP_OFFSET_H
#define DSP_OFFSET_H

#include <stdbool.h>
#include <stdint.h>

typedef struct {
    int32_t mid_q16;   /* offset, LSB × 65536 */
    bool primed;       /* đã có khung đầu (khung đầu gán thẳng, không lọc) */
} dsp_offset_t;

/* Đặt offset ban đầu mid_lsb (dùng cho khung đầu, trước khi có số đo) */
void dsp_offset_init(dsp_offset_t *o, int32_t mid_lsb);

/* Cập nhật bằng trung bình sum_raw/n của khung vừa xong: khung đầu gán thẳng, sau đó mid += (tb − mid) >> shift */
void dsp_offset_update(dsp_offset_t *o, uint32_t sum_raw, uint16_t n, uint8_t shift);

/* Offset hiện tại, Q4 (làm tròn) */
int32_t dsp_offset_q4(const dsp_offset_t *o);

#endif
