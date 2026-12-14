/* nilm_det.h — Phát hiện sự kiện bật/tắt: so trung vị 1 s trước QUÁ_ĐỘ với trung vị 1 s khi đã ổn định
 * Lớp      : nilm
 * Vào/Ra   : mẫu 10 Hz (nilm_sample_t) → sự kiện (ΔP, ΔQ, Δh3, thời điểm bước nhảy, dòng đỉnh, đã ổn định hay hết giờ)
 * Gọi từ   : nilm_core (và test); bản Python: Detector trong python/nilm_ref.py (FSM docs/00 B3.2)
 * Dùng chung: trạng thái nằm trong nilm_det_t do bên gọi giữ
 * Lỗi      : không có (QUÁ_ĐỘ quá NILM_EV_TIMEOUT_N mẫu thì xác nhận với settled = false)
 * Hằng số  : NILM_WIN_N, NILM_EV_TRIG_DW, NILM_EV_TRIG_H3, NILM_EV_STABLE_RANGE_DW, NILM_EV_TIMEOUT_N,
 *            NILM_EV_MIN_DW, NILM_EV_MIN_H3 (app_config.h)
 * Cách thử : test_nilm.c (nilm_det_*); khớp từng bit với Python qua vector b/s/e (nilm_vec_nilm) */
#ifndef NILM_DET_H
#define NILM_DET_H

#include <stdbool.h>
#include <stdint.h>

#include "app_config.h"
#include "nilm_dec.h"

typedef struct {
    int32_t p_dW;
    int32_t q_dvar;
    int32_t h3_mA;
} nilm_lvl_t;

typedef struct {
    uint32_t t_ms;      /* thời điểm bước nhảy lớn nhất theo hướng sự kiện (P; theo h3 nếu |ΔP| < 20 W) */
    int32_t dp_dW;      /* mức sau − mức trước (trung vị 1 s) */
    int32_t dq_dvar;
    int32_t dh3_mA;
    int32_t peak_i_mA;  /* I lớn nhất trong QUÁ_ĐỘ (kể cả mẫu kích) */
    bool settled;       /* true: ổn định; false: hết giờ QUÁ_ĐỘ */
} nilm_event_t;

typedef struct {
    nilm_lvl_t ring[NILM_WIN_N];    /* ỔN_ĐỊNH: 10 mẫu ổn định gần nhất; QUÁ_ĐỘ: 10 mẫu cuối kể từ mẫu kích */
    uint8_t ring_n;                 /* số mẫu trong vòng, 0…NILM_WIN_N */
    uint8_t ring_head;              /* chỗ ghi kế tiếp */
    uint8_t buf_n;                  /* số mẫu QUÁ_ĐỘ (kể cả mẫu kích), ≤ NILM_EV_TIMEOUT_N */
    bool in_transient;
    nilm_lvl_t before;              /* trung vị lúc vào QUÁ_ĐỘ */
    nilm_lvl_t after;               /* trung vị lúc ra QUÁ_ĐỘ gần nhất (cập nhật cả khi Δ nhỏ) */
    int32_t prev_p_dW;              /* mẫu trước trong QUÁ_ĐỘ */
    int32_t prev_h3_mA;
    int32_t peak_i_mA;
    int32_t step_v[4];              /* bước lớn nhất: lên P, xuống P, lên h3, xuống h3 */
    uint32_t step_t_ms[4];          /* … và thời điểm của nó */
} nilm_det_t;

/* Xóa trạng thái: ỔN_ĐỊNH, chưa có lịch sử, before = after = 0 */
void nilm_det_init(nilm_det_t *d);

/* Nhận một mẫu 10 Hz; true khi vừa xác nhận một sự kiện (|ΔP| ≥ NILM_EV_MIN_DW hoặc |Δh3| ≥ NILM_EV_MIN_H3), lúc đó *ev hợp lệ */
bool nilm_det_push(nilm_det_t *d, const nilm_sample_t *s, nilm_event_t *ev);

/* Trung vị (P, Q, h3) hiện tại; false khi đang QUÁ_ĐỘ hoặc chưa đủ 1 s lịch sử */
bool nilm_det_level(const nilm_det_t *d, nilm_lvl_t *lvl);

#endif
