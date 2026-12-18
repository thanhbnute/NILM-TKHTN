/* nilm_train.h — Tập học NILM: ≤ 64 mẫu (|ΔP|, |ΔQ|, |Δh3| kiểu u16) của ≤ 8 lớp có tên; ảnh 612 B để lưu flash
 * Lớp      : nilm
 * Vào/Ra   : tên lớp + đặc trưng → mẫu; bố cục byte khớp train_bytes của python/nilm_eval.py (little-endian, không đệm)
 * Gọi từ   : nilm_knn, nilm_core; svc_nilm (lệnh CLI, nạp/lưu trang flash 62)
 * Dùng chung: struct do bên gọi giữ (svc_nilm giữ sau mutex)
 * Lỗi      : nilm_train_add trả PARAM/RANGE/FULL và không đổi gì khi lỗi (nilm_train_learn_add cũng vậy: FULL vì đủ mẫu chỉ xảy ra khi không cắt gì); nilm_train_valid kiểm bản đọc từ flash (E5)
 * Hằng số  : NILM_TRAIN_MAX, NILM_CLASS_MAX, NILM_LEARN_CLS_MAX, NILM_LEARN_PER_CLS, NILM_NAME_LEN, NILM_FEAT_MAX (app_config.h)
 * Cách thử : test_nilm.c (nilm_train_*), test_nilm_vectors.c (nilm_vec_knn); CRC so với python/tests/test_nilm_eval.py */
#ifndef NILM_TRAIN_H
#define NILM_TRAIN_H

#include <stdbool.h>
#include <stdint.h>

#include "app_config.h"
#include "app_err.h"

typedef struct {
    uint16_t dp_dW;     /* |ΔP|, 0,1 W */
    uint16_t dq_dvar;   /* |ΔQ|, 0,1 var */
    uint16_t dh3_mA;    /* |Δh3|, mA */
    uint8_t cls;        /* chỉ số lớp, < n_cls */
    uint8_t rsv;        /* luôn 0 */
} nilm_smp_t;

typedef struct {
    uint8_t n;                                  /* số mẫu, ≤ NILM_TRAIN_MAX */
    uint8_t n_cls;                              /* số lớp, ≤ NILM_CLASS_MAX (theo thứ tự xuất hiện) */
    uint16_t rsv;                               /* luôn 0 */
    char name[NILM_CLASS_MAX][NILM_NAME_LEN];   /* tên lớp, đệm '\0'; lớp chưa dùng toàn 0 */
    nilm_smp_t smp[NILM_TRAIN_MAX];             /* mẫu chưa dùng toàn 0 */
} nilm_train_t;

_Static_assert(sizeof(nilm_smp_t) == 8U, "nilm_smp_t phải đúng 8 B");
_Static_assert(sizeof(nilm_train_t) == 612U, "nilm_train_t phải đúng 612 B (train_bytes của Python)");

/* Xóa tập học: toàn 0 (0 mẫu, 0 lớp) */
void nilm_train_clear(nilm_train_t *t);

/* Tên lớp hợp lệ: 1–11 ký tự [a-z0-9_] */
bool nilm_train_name_ok(const char *name);

/* Chỉ số lớp có tên name; -1 nếu không có */
int8_t nilm_train_find(const nilm_train_t *t, const char *name);

/* Thêm một mẫu x = (|ΔP|, |ΔQ|, |Δh3|) cho lớp name (lớp mới nếu chưa có).
 * APP_ERR_PARAM: tên sai luật; APP_ERR_RANGE: x ngoài 0…NILM_FEAT_MAX; APP_ERR_FULL: đã đủ 64 mẫu hoặc cần lớp thứ 9.
 * Lỗi thì tập học giữ nguyên (không để lại lớp rỗng). */
APP_MUST_CHECK app_err_t nilm_train_add(nilm_train_t *t, const char *name, const int32_t x[3]);

/* Thêm một mẫu từ đường học bằng nút, theo giới hạn NILM_LEARN_CLS_MAX lớp × NILM_LEARN_PER_CLS mẫu. Thứ tự luật:
 * PARAM (tên) → RANGE (x) → tên mới mà đã đủ NILM_LEARN_CLS_MAX lớp: FULL, tập không đổi → mỗi lớp bỏ mẫu cũ nhất
 * (chỉ số nhỏ trong smp[]) tới khi còn ≤ NILM_LEARN_PER_CLS → lớp của name đã đủ thì bỏ mẫu cũ nhất của nó →
 * còn ≥ NILM_TRAIN_MAX mẫu thì FULL (chỉ khi không bước nào cắt: cắt dù 1 mẫu thì còn ≤ 63) → thêm. Tên lớp, n_cls, chỉ số lớp không đổi. Khớp train_learn_add
 * của python/nilm_ref.py. Bỏ mẫu bằng cách dồn smp[] lên và điền 0 phần đuôi nên vẫn qua nilm_train_valid. */
APP_MUST_CHECK app_err_t nilm_train_learn_add(nilm_train_t *t, const char *name, const int32_t x[3]);

/* Kiểm bản đọc từ flash: dải n, n_cls, byte dự trữ = 0, tên hợp lệ và không trùng, mỗi lớp ≥ 1 mẫu, cls < n_cls,
 * phần chưa dùng toàn 0. Trang trắng (0xFF) hay ghi dở đều trả false. */
bool nilm_train_valid(const nilm_train_t *t);

/* Số mẫu của lớp cls */
uint8_t nilm_train_count(const nilm_train_t *t, uint8_t cls);

/* CRC16-MODBUS của cả 612 B (so với crc của python/nilm_eval.py train_crc) */
uint16_t nilm_train_crc(const nilm_train_t *t);

#endif
