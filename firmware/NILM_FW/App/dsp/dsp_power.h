/* dsp_power.h — Cộng dồn ΣV², ΣI², ΣV·I, ΣV(trễ 90°)·I trên một khung và bù pha PHASECAL
 * Lớp      : dsp
 * Vào/Ra   : mẫu đã trừ offset (Q4, |x| ≤ 65520) → RMS Q4, P và Q Q8 (đơn vị LSB²·256)
 * Gọi từ   : dsp_frame
 * Dùng chung: trạng thái nằm trong dsp_power_acc_t do bên gọi giữ
 * Lỗi      : n = 0 → mọi kết quả = 0; tổng int64 không tràn với ≤ 65535 mẫu ở toàn thang
 * Hằng số  : không
 * Cách thử : test_dsp.c (dsp_230V_5A_pf08, dsp_phasecal_3_3_deg, dsp_clipping_both_channels) */
#ifndef DSP_POWER_H
#define DSP_POWER_H

#include <stdint.h>

typedef struct {
    int64_t vv;   /* Σ v² */
    int64_t ii;   /* Σ i² */
    int64_t vi;   /* Σ v·i (P) */
    int64_t vq;   /* Σ v_trễ90°·i (Q) */
    uint16_t n;   /* số mẫu đã cộng */
} dsp_power_acc_t;

typedef struct {
    uint32_t v_rms_q4;
    uint32_t i_rms_q4;
    int64_t p_q8;   /* trung bình v·i, Q8 (vì v, i đều Q4) */
    int64_t q_q8;   /* trung bình v_trễ·i, Q8; dương khi dòng trễ pha (tải cảm) */
} dsp_power_res_t;

/* Xóa tổng về 0 (đầu mỗi khung) */
void dsp_power_reset(dsp_power_acc_t *a);

/* Cộng một mẫu: v (đã bù pha), i, v_q = v đã bù pha của 1/4 chu kỳ trước */
void dsp_power_push(dsp_power_acc_t *a, int32_t v, int32_t i, int32_t v_q);

/* Tính RMS, P, Q của các mẫu đã cộng */
void dsp_power_result(const dsp_power_acc_t *a, dsp_power_res_t *r);

/* PHASECAL kiểu EmonLib: v' = v_prev + k·(v_now − v_prev), k Q14 trong [0; 2):
 * 0 = trễ 1 mẫu, 16384 = giữ nguyên, > 16384 = ngoại suy, làm sớm áp tới gần 1 mẫu (5,6° ở 50 Hz).
 * Pha thêm vào áp: atan2(−(1−k)·sin ω, k + (1−k)·cos ω), ω = 2π·50/3200; biên độ |k + (1−k)·e^(−jω)|. */
int32_t dsp_power_phase_interp(int32_t v_prev, int32_t v_now, int16_t k_q14);

#endif
