/* tvec.h — Bộ đọc file vector dùng chung cho test mới (dòng ≤ 1023 ký tự).
 * Mỗi dòng: một ký tự thẻ rồi các số nguyên cách nhau bằng khoảng trắng; dòng trống và dòng '#' bị bỏ.
 * Dòng chữ (c, n) đọc từng từ bằng tvec_word. Các file test_nilm_vectors.c, test_vectors.c giữ bộ đọc riêng. */
#ifndef TVEC_H
#define TVEC_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

typedef struct {
    FILE *fp;
    uint32_t no;      /* số thứ tự dòng (từ 1) */
    char tag;         /* ký tự đầu dòng */
    char line[1024];
} tvec_t;

/* Mở file (đường dẫn tính từ build/host); false kèm lời nhắc nếu thiếu */
bool tvec_open(tvec_t *v, const char *file);

/* Dòng dữ liệu kế tiếp; false khi hết file. Đóng file khi hết. */
bool tvec_next(tvec_t *v);

/* Đọc các số nguyên sau thẻ (tối đa max); dừng ở từ không phải số. Trả số đã đọc. */
uint32_t tvec_ints(const tvec_t *v, int64_t *out, uint32_t max);

/* Từ thứ k (từ 0) sau thẻ, chép vào out (cap byte, cả '\0'); false nếu không có hoặc không vừa */
bool tvec_word(const tvec_t *v, uint32_t k, char *out, size_t cap);

#endif
