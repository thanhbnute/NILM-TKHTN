/* dsp_frame.h — Xử lý một khung 64 cặp mẫu: offset, bù pha, công suất, tần số, hài 3/5 trong một vòng lặp
 * Lớp      : dsp
 * Vào/Ra   : từ DMA 32 bit (bit 15:0 = ADC1 = áp, bit 31:16 = ADC2 = dòng) → dsp_frame_out_t (đơn vị LSB, Q4/Q8)
 * Gọi từ   : svc_meas (T_Measure, mỗi 20 ms) và svc_meas replay (khung REPLAY_IN từ PC)
 * Dùng chung: trạng thái giữa các khung nằm trong dsp_frame_state_t do bên gọi giữ (replay dùng bản riêng)
 * Lỗi      : n = 0 hoặc n > MEAS_N_PER_FRAME → APP_ASSERT; chạm biên ADC → clipped; chưa đủ khung → settled = false
 * Hằng số  : MEAS_N_PER_FRAME, MEAS_Q_DELAY_SAMPLES, MEAS_OFFSET_SHIFT, MEAS_FREQ_HYST_Q4, MEAS_SETTLE_FRAMES,
 *            PROTO_REPLAY_OUT_LEN (bố cục khung REPLAY_OUT, xem proto.h)
 * Cách thử : test_dsp.c (vật lý, vị trí byte REPLAY_OUT), test_vectors.c (khớp từng bit với python/dsp_ref.py),
 *            lệnh "replay" */
#ifndef DSP_FRAME_H
#define DSP_FRAME_H

#include <stdbool.h>
#include <stdint.h>

#include "app_config.h"
#include "dsp_freq.h"
#include "dsp_offset.h"
#include "meas_frame.h"
#include "proto.h"

typedef struct {
    dsp_offset_t off_v;
    dsp_offset_t off_i;
    dsp_freq_t freq;
    int32_t v_prev_q4;                    /* mẫu áp trước (cho PHASECAL), nối qua ranh giới khung */
    int32_t dly[MEAS_Q_DELAY_SAMPLES];    /* 16 mẫu áp đã bù pha gần nhất (tính Q) */
    uint8_t dly_pos;
    uint32_t frames;                      /* số khung đã xử lý (bão hòa) */
} dsp_frame_state_t;

typedef struct {
    uint32_t v_rms_q4;
    uint32_t i_rms_q4;
    int64_t p_q8;
    int64_t q_q8;
    uint32_t h3_q4;       /* RMS hài bậc 3 của dòng */
    uint32_t h5_q4;       /* RMS hài bậc 5 của dòng */
    uint16_t f_cHz;       /* 0 = không đo được tần số */
    uint16_t v_min_lsb;   /* mẫu thô nhỏ/lớn nhất của khung (lệnh "raw", "stat") */
    uint16_t v_max_lsb;
    uint16_t i_min_lsb;
    uint16_t i_max_lsb;
    int32_t off_v_q4;     /* offset đã dùng cho khung này */
    int32_t off_i_q4;
    bool clipped;         /* có mẫu ≤ MEAS_CLIP_MARGIN_LSB hoặc ≥ 4095 − MEAS_CLIP_MARGIN_LSB */
    bool settled;         /* đã qua MEAS_SETTLE_FRAMES khung đầu */
} dsp_frame_out_t;

/* Đưa trạng thái về lúc khởi động (offset danh định MEAS_ADC_MID_LSB, chưa có tần số) */
void dsp_frame_init(dsp_frame_state_t *s);

/* Xử lý n cặp mẫu (1..MEAS_N_PER_FRAME) với hệ số bù pha phase_k_q14, ghi kết quả vào o */
void dsp_frame_process(dsp_frame_state_t *s, const uint32_t *pairs, uint16_t n, int16_t phase_k_q14,
                       dsp_frame_out_t *o);

/* Đóng gói kết quả o và MeasFrame m thành payload REPLAY_OUT (PROTO_REPLAY_OUT_LEN byte, little-endian) */
void dsp_frame_pack_replay(const dsp_frame_out_t *o, const MeasFrame *m, uint8_t out[PROTO_REPLAY_OUT_LEN]);

#endif
