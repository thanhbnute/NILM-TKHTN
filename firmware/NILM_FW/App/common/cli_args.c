/* cli_args.c — Tách từ và đọc số của dòng lệnh */
#include "cli_args.h"

uint8_t cli_args_split(char *line, char **argv, uint8_t max)
{
    uint8_t n = 0;
    char *p = line;
    for (;;) {
        while (*p == ' ') {
            *p = '\0';
            p++;
        }
        if (*p == '\0') {
            return n;
        }
        if (n >= max) {
            return (uint8_t)CLI_ARGS_TOO_MANY;
        }
        argv[n] = p;
        n++;
        while (*p != ' ' && *p != '\0') {
            p++;
        }
    }
}

/* Đọc dãy chữ số thành giá trị ≤ lim; false nếu rỗng, ký tự lạ hoặc vượt lim */
static bool parse_digits(const char *s, uint32_t lim, uint32_t *v)
{
    if (*s == '\0') {
        return false;
    }
    uint32_t acc = 0;
    for (; *s != '\0'; s++) {
        if (*s < '0' || *s > '9') {
            return false;
        }
        uint32_t d = (uint32_t)(*s - '0');
        if (acc > (lim - d) / 10U) {
            return false;
        }
        acc = acc * 10U + d;
    }
    *v = acc;
    return true;
}

bool cli_args_u32(const char *s, uint32_t *v)
{
    return parse_digits(s, UINT32_MAX, v);
}

bool cli_args_i32(const char *s, int32_t *v)
{
    bool neg = false;
    if (*s == '-' || *s == '+') {
        neg = (*s == '-');
        s++;
    }
    uint32_t m;
    if (!parse_digits(s, neg ? 2147483648U : 2147483647U, &m)) {
        return false;
    }
    *v = neg ? (int32_t)(0U - m) : (int32_t)m;
    return true;
}
