/* civil.h — Đổi giây tính từ 2000-01-01 00:00:00 giờ Việt Nam (UTC+7) ↔ năm tháng ngày giờ phút giây
 * Lớp      : common
 * Vào/Ra   : u32 giây ↔ civil_t; chuỗi "YYYY-MM-DD" và "HH:MM:SS" → giây; civil_t → "YYYY-MM-DD HH:MM:SS"
 * Gọi từ   : svc_energy (sang ngày, sang tháng), svc_cli (lệnh time)
 * Dùng chung: không có trạng thái; gọi được từ mọi task
 * Lỗi      : civil_to_sec và civil_parse trả APP_ERR_PARAM khi năm ngoài 2000–2099 hoặc ngày giờ sai
 * Hằng số  : CIVIL_STR_LEN
 * Cách thử : test_civil.c (civil_vec khớp python/energy_ref.py, civil_parse_*, civil_format_pads) */
#ifndef CIVIL_H
#define CIVIL_H

#include <stdint.h>

#include "app_err.h"

#define CIVIL_STR_LEN 20U   /* "YYYY-MM-DD HH:MM:SS" + '\0' */

typedef struct {
    uint16_t y;
    uint8_t mo, d, h, mi, s;
} civil_t;

/* Mọi giá trị u32 đều đổi được (tới năm 2136); không có lịch năm nhuận nào bị bỏ sót */
void civil_from_sec(uint32_t sec, civil_t *c);

/* APP_ERR_PARAM: năm ngoài 2000–2099, tháng/ngày/giờ/phút/giây sai (kể cả 29/2 năm không nhuận) */
APP_MUST_CHECK app_err_t civil_to_sec(const civil_t *c, uint32_t *sec);

/* date đúng 10 ký tự "YYYY-MM-DD", time đúng 8 ký tự "HH:MM:SS"; sai khuôn dạng thì APP_ERR_PARAM,
 * rồi gọi civil_to_sec */
APP_MUST_CHECK app_err_t civil_parse(const char *date, const char *time, uint32_t *sec);

/* Ghi "YYYY-MM-DD HH:MM:SS" kèm '\0' (đủ CIVIL_STR_LEN byte) */
void civil_format(const civil_t *c, char out[CIVIL_STR_LEN]);

/* Số kỳ tháng: (y − 2000)·100 + mo, ví dụ 2026-12 → 2612 */
uint16_t civil_yymm(const civil_t *c);

#endif
