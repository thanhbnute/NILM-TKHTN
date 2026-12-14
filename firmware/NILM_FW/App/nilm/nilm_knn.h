/* nilm_knn.h — kNN (k = 3) trên z-score × 256 của (|ΔP|, |ΔQ|, |Δh3|), ngưỡng loại bỏ chung và theo lớp
 * Lớp      : nilm
 * Vào/Ra   : tập học (nilm_train_t) → mean, std, ngưỡng; đặc trưng → chỉ số lớp hoặc -1 (không xác định) + khoảng cách
 * Gọi từ   : nilm_core (và test); bản Python: Knn trong python/nilm_ref.py
 * Dùng chung: nilm_knn_t do bên gọi giữ; phải fit lại mỗi khi tập học đổi (classify trả -1 nếu n lệch)
 * Lỗi      : tập rỗng hoặc fit cũ → -1, best = 0; không tràn số với mọi đặc trưng 0…65535 (int64, xem nilm_knn.c)
 * Hằng số  : NILM_KNN_K, NILM_Z_SCALE, NILM_REJECT_MULT, NILM_FEAT_MAX, NILM_CLASS_MAX (app_config.h)
 * Cách thử : test_nilm.c (nilm_knn_*), test_nilm_vectors.c (nilm_vec_knn: mean/std/ngưỡng khớp Python) */
#ifndef NILM_KNN_H
#define NILM_KNN_H

#include <stdbool.h>
#include <stdint.h>

#include "nilm_train.h"

/* = I32_MAX của Python: chưa có cặp mẫu cùng lớp nên chưa có ngưỡng loại bỏ */
#define NILM_REJECT_NONE ((int64_t)INT32_MAX)

typedef struct {
    int32_t mean[3];                    /* trung bình từng chiều (chia làm tròn về 0) */
    int32_t std[3];                     /* độ lệch chuẩn từng chiều, ≥ 1 */
    int64_t reject;                     /* ngưỡng chung = 3 × khoảng cách TB mọi cặp cùng lớp */
    int64_t reject_of[NILM_CLASS_MAX];  /* ngưỡng từng lớp = max(chung, 3 × TB trong lớp) */
    uint8_t n;                          /* số mẫu lúc fit; 0 = chưa học */
} nilm_knn_t;

/* Đặc trưng (|dp|, |dq|, |dh3|) kẹp trong 0…NILM_FEAT_MAX (như feat3 của Python) */
void nilm_knn_feat(int32_t dp, int32_t dq, int32_t dh3, int32_t x[3]);

/* Học từ tập t: mean, std, ngưỡng; tập rỗng → n = 0, ngưỡng NILM_REJECT_NONE */
void nilm_knn_fit(nilm_knn_t *k, const nilm_train_t *t);

/* z-score × 256 của x (x trong 0…NILM_FEAT_MAX) */
void nilm_knn_z(const nilm_knn_t *k, const int32_t x[3], int32_t z[3]);

/* Bình phương khoảng cách giữa hai z (trọng số 1) */
int64_t nilm_knn_dist(const int32_t za[3], const int32_t zb[3]);

/* Lớp của x: chỉ số lớp hoặc -1 (không xác định); *best = khoảng cách tới láng giềng gần nhất.
 * Tập rỗng hoặc k->n != t->n (chưa fit lại) → -1, *best = 0. */
int8_t nilm_knn_classify(const nilm_knn_t *k, const nilm_train_t *t, const int32_t x[3], int64_t *best);

#endif
