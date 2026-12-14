/* nilm_dec.h — Decimator: 5 MeasFrame VALID liên tiếp → 1 mẫu 10 Hz (Q đã hiệu chỉnh theo tần số)
 * Lớp      : nilm
 * Vào/Ra   : MeasFrame 50/s → nilm_sample_t 10/s (trung bình 5 khung, chia làm tròn về 0 như cdiv của Python)
 * Gọi từ   : nilm_core (và test); bản Python: Decimator trong python/nilm_ref.py
 * Dùng chung: trạng thái nằm trong nilm_dec_t do bên gọi giữ
 * Lỗi      : khung không VALID hoặc seq nhảy cóc → bỏ phần đang gom, gom lại từ đầu (không ra mẫu sai)
 * Hằng số  : NILM_DEC_N, NILM_Q_FCORR_K, NILM_F_NOM_CHZ, NILM_F_MIN_CHZ, NILM_F_MAX_CHZ (app_config.h)
 * Cách thử : test_nilm.c (nilm_dec_qfix), test_nilm_vectors.c (nilm_vec_dec: khớp từng bit với Python) */
#ifndef NILM_DEC_H
#define NILM_DEC_H

#include <stdbool.h>
#include <stdint.h>

#include "meas_frame.h"

typedef struct {
    uint32_t t_ms;      /* thời điểm khung cuối trong 5 khung */
    int32_t p_dW;       /* công suất tác dụng trung bình, 0,1 W */
    int32_t q_dvar;     /* công suất phản kháng trung bình (đã hiệu chỉnh theo f), 0,1 var */
    int32_t h3_mA;      /* hài bậc 3 của dòng, mA */
    int32_t i_mA;       /* dòng RMS, mA */
} nilm_sample_t;

typedef struct {
    int64_t sum_p_dW;   /* tổng của các khung đang gom (int64: 5 × int32 không tràn) */
    int64_t sum_q_dvar;
    int64_t sum_h3_mA;
    int64_t sum_i_mA;
    uint16_t last_seq;  /* seq của khung trước (kể cả khung lỗi) */
    uint8_t n;          /* số khung đang gom, 0…NILM_DEC_N−1 */
    bool has_seq;       /* đã có khung trước */
} nilm_dec_t;

/* Xóa trạng thái: chưa có khung nào */
void nilm_dec_init(nilm_dec_t *d);

/* Nhận một khung; true khi vừa đủ NILM_DEC_N khung VALID liên tiếp, lúc đó *out là mẫu 10 Hz */
bool nilm_dec_push(nilm_dec_t *d, const MeasFrame *m, nilm_sample_t *out);

/* Q bỏ sai số do trễ 16 mẫu khác 90° khi f ≠ 50 Hz: q + p·(f − 5000)·329 / 2^20 (làm tròn về 0);
 * f ngoài NILM_F_MIN_CHZ…NILM_F_MAX_CHZ thì trả nguyên q. Kết quả bão hòa trong dải int32. */
int32_t nilm_dec_qfix(int32_t p_dW, int32_t q_dvar, uint16_t f_cHz);

#endif
