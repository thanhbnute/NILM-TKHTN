/* fmt.c — Định dạng số nguyên/fixed-point vào bộ đệm có giới hạn */
#include "fmt.h"

void fmt_init(fmt_t *f, char *buf, uint16_t cap)
{
    f->buf = buf;
    f->cap = cap;
    f->len = 0;
    f->overflow = false;
    if (cap != 0U) {
        buf[0] = '\0';
    } else {
        f->overflow = true;
    }
}

void fmt_char(fmt_t *f, char c)
{
    if (f->overflow || (uint32_t)f->len + 1U >= (uint32_t)f->cap) {
        f->overflow = true;
        return;
    }
    f->buf[f->len] = c;
    f->len++;
    f->buf[f->len] = '\0';
}

void fmt_str(fmt_t *f, const char *s)
{
    while (*s != '\0') {
        fmt_char(f, *s);
        s++;
    }
}

/* Ghi các chữ số của v (ít nhất min_digits chữ số, đệm 0) vào tmp theo thứ tự ngược; trả số chữ số */
static uint8_t digits_rev(uint32_t v, uint8_t min_digits, char tmp[10])
{
    uint8_t n = 0;
    do {
        tmp[n] = (char)('0' + (char)(v % 10U));
        v /= 10U;
        n++;
    } while (v != 0U && n < 10U);
    while (n < min_digits && n < 10U) {
        tmp[n] = '0';
        n++;
    }
    return n;
}

void fmt_u32(fmt_t *f, uint32_t v)
{
    char tmp[10];
    uint8_t n = digits_rev(v, 1U, tmp);
    while (n > 0U) {
        n--;
        fmt_char(f, tmp[n]);
    }
}

void fmt_u32_grp(fmt_t *f, uint32_t v, char sep)
{
    char tmp[10];
    uint8_t n = digits_rev(v, 1U, tmp);
    while (n > 0U) {
        n--;
        fmt_char(f, tmp[n]);
        if (n != 0U && (n % 3U) == 0U) {
            fmt_char(f, sep);
        }
    }
}

/* |v| không tràn cả khi v = INT32_MIN */
static uint32_t abs_u32(int32_t v)
{
    return (v < 0) ? (0U - (uint32_t)v) : (uint32_t)v;
}

void fmt_i32(fmt_t *f, int32_t v)
{
    if (v < 0) {
        fmt_char(f, '-');
    }
    fmt_u32(f, abs_u32(v));
}

/* Độ dài chuỗi mà fmt_fix sẽ ghi */
static uint8_t fix_len(int32_t v, uint8_t dec)
{
    char tmp[10];
    uint8_t n = digits_rev(abs_u32(v), (uint8_t)(dec + 1U), tmp);
    return (uint8_t)(n + ((dec != 0U) ? 1U : 0U) + ((v < 0) ? 1U : 0U));
}

void fmt_fix(fmt_t *f, int32_t v, uint8_t dec)
{
    if (dec > 9U) {
        dec = 9U;
    }
    char tmp[10];
    uint8_t n = digits_rev(abs_u32(v), (uint8_t)(dec + 1U), tmp);   /* ≥ 1 chữ số phần nguyên */
    if (v < 0) {
        fmt_char(f, '-');
    }
    while (n > 0U) {
        n--;
        if (n + 1U == dec) {
            fmt_char(f, '.');
        }
        fmt_char(f, tmp[n]);
    }
}

void fmt_fix_w(fmt_t *f, int32_t v, uint8_t dec, uint8_t width)
{
    if (dec > 9U) {
        dec = 9U;
    }
    for (uint8_t k = fix_len(v, dec); k < width; k++) {
        fmt_char(f, ' ');
    }
    fmt_fix(f, v, dec);
}

void fmt_hex32(fmt_t *f, uint32_t v, uint8_t digits)
{
    static const char HEX[] = "0123456789ABCDEF";
    if (digits == 0U || digits > 8U) {
        digits = 8U;
    }
    for (uint8_t k = digits; k > 0U; k--) {
        fmt_char(f, HEX[(v >> (4U * (uint32_t)(k - 1U))) & 0xFU]);
    }
}

void fmt_line_end(fmt_t *f)
{
    if (f->cap < 4U) {
        f->overflow = true;
        return;
    }
    uint16_t room = (uint16_t)(f->cap - 1U);   /* số ký tự tối đa, chừa '\0' */
    if (f->overflow || (uint32_t)f->len + 2U > (uint32_t)room) {
        f->len = (uint16_t)(room - 3U);
        f->buf[f->len] = '~';
        f->len++;
        f->overflow = true;
    }
    f->buf[f->len] = '\r';
    f->buf[f->len + 1U] = '\n';
    f->len = (uint16_t)(f->len + 2U);
    f->buf[f->len] = '\0';
}
