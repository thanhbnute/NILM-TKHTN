/* nilm_core.h — Ghép Detector với kNN: thiết bị đang chạy, mức nền, nguồn xung, học từ sự kiện bật kế tiếp
 * Lớp      : nilm
 * Vào/Ra   : mẫu 10 Hz → quyết định BẬT/TẮT kèm lớp (−1 = không xác định); khi đang học: sự kiện BẬT thành mẫu học
 * Gọi từ   : svc_nilm (T_NILM) và test; bản Python: Nilm trong python/nilm_ref.py (phần học chỉ có ở bản C)
 * Dùng chung: nilm_core_t, nilm_knn_t, nilm_train_t do bên gọi giữ (svc_nilm giữ sau mutex)
 * Lỗi      : học lỗi (tập học đầy) → hủy lượt học, phân lớp như thường
 * Hằng số  : NILM_EV_MIN_DW, NILM_EV_MIN_H3, NILM_SMPS_P_PER_H3, NILM_OFF_RES_H3, NILM_BASE_DRIFT_DW,
 *            NILM_BASE_DRIFT_H3, NILM_TRACK_N (app_config.h)
 * Cách thử : test_nilm.c (nilm_core_*), test_nilm_vectors.c (nilm_vec_core: mọi quyết định khớp từng bit với Python) */
#ifndef NILM_CORE_H
#define NILM_CORE_H

#include <stdbool.h>
#include <stdint.h>

#include "nilm_dec.h"
#include "nilm_det.h"
#include "nilm_knn.h"
#include "nilm_train.h"

#define NILM_ACT_ON  1U
#define NILM_ACT_OFF 2U

typedef struct {
    uint32_t t_ms;      /* thời điểm sự kiện */
    uint8_t act;        /* NILM_ACT_ON / NILM_ACT_OFF */
    int8_t cls;         /* lớp; −1 = không xác định */
    bool learned;       /* sự kiện BẬT vừa được thêm vào tập học */
    int32_t dp_dW;
    int32_t dq_dvar;
    int32_t dh3_mA;
} nilm_decision_t;

typedef struct {
    int32_t p_dW;       /* mức của thiết bị (bám theo 20 s đầu, gộp dao động nếu là nguồn xung) */
    int32_t q_dvar;
    int32_t h3_mA;
    uint32_t t_on_ms;   /* thời điểm bật */
    int8_t cls;
    bool variable;      /* nguồn xung: công suất tự đổi, tắt khi h3 về nền */
} nilm_run_t;

typedef struct {
    nilm_det_t det;
    nilm_run_t run[NILM_CLASS_MAX];     /* thiết bị đang chạy theo thứ tự bật (như dict của Python) */
    uint8_t n_run;
    bool has_base;
    nilm_lvl_t base;                    /* mức khi không thiết bị đã biết nào chạy */
    int8_t track;                       /* lớp vừa bật đang bám mức; −1 = không */
    nilm_lvl_t track_base;              /* mức trước khi nó bật */
    uint16_t track_n;                   /* số mẫu đã bám */
    char learn[NILM_NAME_LEN];          /* tên lớp chờ học ở sự kiện BẬT kế tiếp; "" = không học */
} nilm_core_t;

/* Xóa trạng thái: không thiết bị nào chạy, chưa có nền, không học */
void nilm_core_init(nilm_core_t *c);

/* Học ở sự kiện BẬT kế tiếp với tên name (đã kiểm bằng nilm_train_name_ok); NULL hoặc "" = hủy học */
void nilm_core_learn(nilm_core_t *c, const char *name);

/* Nhận một mẫu 10 Hz; true khi có quyết định (*d hợp lệ). Khi học được, t thêm 1 mẫu và k được fit lại. */
bool nilm_core_push(nilm_core_t *c, nilm_knn_t *k, nilm_train_t *t, const nilm_sample_t *s, nilm_decision_t *d);

#endif
