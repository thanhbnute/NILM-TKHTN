/* fmt.h — Ghi số và chuỗi vào bộ đệm có giới hạn, thay cho printf (không float, không cấp phát)
 * Lớp      : common
 * Vào/Ra   : số nguyên / fixed-point → ký tự ASCII, luôn kết thúc bằng '\0'
 * Gọi từ   : svc_cli (trả lời lệnh), svc_ui (chuỗi cho OLED)
 * Dùng chung: không có trạng thái tĩnh; mỗi bên gọi giữ fmt_t của mình
 * Lỗi      : hết chỗ → cắt bớt, đặt overflow = true (không bao giờ ghi quá cap)
 * Hằng số  : không
 * Cách thử : test_common.c (fmt_fix_values, fmt_overflow_truncates, fmt_ints_hex_width,
 *            fmt_line_end_always_terminates, fmt_u32_grp_inserts_dots in test_civil.c) */
#ifndef FMT_H
#define FMT_H

#include <stdbool.h>
#include <stdint.h>

typedef struct {
    char *buf;       /* bộ đệm của bên gọi */
    uint16_t cap;    /* kích thước bộ đệm, tính cả '\0' */
    uint16_t len;    /* số ký tự đã ghi (không kể '\0') */
    bool overflow;   /* đã có ký tự bị cắt */
} fmt_t;

/* Gắn bộ đệm buf (cap byte, cap ≥ 1) và xóa về chuỗi rỗng */
void fmt_init(fmt_t *f, char *buf, uint16_t cap);

/* Nối chuỗi kết thúc bằng '\0' */
void fmt_str(fmt_t *f, const char *s);

/* Nối 1 ký tự */
void fmt_char(fmt_t *f, char c);

/* Nối số không dấu hệ 10 */
void fmt_u32(fmt_t *f, uint32_t v);

/* Nối số có dấu hệ 10 */
void fmt_i32(fmt_t *f, int32_t v);

/* Nối số không dấu có ký tự phân cách hàng nghìn, ví dụ (98500, '.') → "98.500" */
void fmt_u32_grp(fmt_t *f, uint32_t v, char sep);

/* Nối v / 10^dec với đúng dec chữ số lẻ, ví dụ (-1234, 2) → "-12.34", (5, 3) → "0.005"; dec ≤ 9 */
void fmt_fix(fmt_t *f, int32_t v, uint8_t dec);

/* Như fmt_fix nhưng căn phải trong width ký tự (đệm khoảng trắng bên trái; dài hơn thì không cắt) */
void fmt_fix_w(fmt_t *f, int32_t v, uint8_t dec, uint8_t width);

/* Nối v dạng hex chữ hoa, đúng digits chữ số (1..8), không có "0x" */
void fmt_hex32(fmt_t *f, uint32_t v, uint8_t digits);

/* Kết thúc dòng bằng CR LF, luôn có dù bộ đệm đầy: không đủ chỗ thì cắt bớt cuối, thay bằng '~' rồi
 * CR LF và đặt overflow = true. Cần cap ≥ 4; nhỏ hơn thì chỉ đặt overflow. */
void fmt_line_end(fmt_t *f);

#endif
