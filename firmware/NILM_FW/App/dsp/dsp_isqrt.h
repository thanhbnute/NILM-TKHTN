/* dsp_isqrt.h — Căn bậc hai nguyên của số 64 bit (lấy phần nguyên, không dùng float)
 * Lớp      : dsp
 * Vào/Ra   : x (uint64) → floor(√x) (uint32)
 * Gọi từ   : dsp_power (RMS), dsp_frame (biên độ hài)
 * Dùng chung: không có trạng thái
 * Lỗi      : không
 * Hằng số  : không
 * Cách thử : test_dsp.c (dsp_isqrt_exact); python/dsp_ref.py dùng math.isqrt cho cùng kết quả */
#ifndef DSP_ISQRT_H
#define DSP_ISQRT_H

#include <stdint.h>

/* floor(√x), đúng trên toàn dải uint64 (32 vòng lặp, không phép chia) */
uint32_t dsp_isqrt64(uint64_t x);

#endif
