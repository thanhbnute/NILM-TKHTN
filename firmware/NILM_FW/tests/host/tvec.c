/* tvec.c — Bộ đọc file vector (xem tvec.h) */
#include "tvec.h"

#include <stdlib.h>

bool tvec_open(tvec_t *v, const char *file)
{
    v->no = 0;
    v->tag = '\0';
    v->line[0] = '\0';
    v->fp = fopen(file, "r");
    if (v->fp == NULL) {
        printf("  (thiếu build/host/%s: chạy tools/host_test.py để sinh vector)\n", file);
        return false;
    }
    return true;
}

bool tvec_next(tvec_t *v)
{
    if (v->fp == NULL) {
        return false;
    }
    while (fgets(v->line, (int)sizeof v->line, v->fp) != NULL) {
        v->no++;
        char c = v->line[0];
        if (c == '#' || c == '\n' || c == '\r' || c == '\0') {
            continue;
        }
        v->tag = c;
        return true;
    }
    fclose(v->fp);
    v->fp = NULL;
    return false;
}

uint32_t tvec_ints(const tvec_t *v, int64_t *out, uint32_t max)
{
    const char *s = v->line + 1;
    char *end;
    uint32_t n = 0;
    while (n < max) {
        long long x = strtoll(s, &end, 10);
        if (end == s) {
            break;
        }
        out[n++] = (int64_t)x;
        s = end;
    }
    return n;
}

static bool is_sep(char c)
{
    return c == ' ' || c == '\t' || c == '\r' || c == '\n' || c == '\0';
}

bool tvec_word(const tvec_t *v, uint32_t k, char *out, size_t cap)
{
    const char *s = v->line + 1;
    for (;;) {
        while (*s == ' ' || *s == '\t') {
            s++;
        }
        if (is_sep(*s)) {
            return false;
        }
        const char *e = s;
        while (!is_sep(*e)) {
            e++;
        }
        if (k == 0U) {
            size_t n = (size_t)(e - s);
            if (n + 1U > cap) {
                return false;
            }
            for (size_t i = 0; i < n; i++) {
                out[i] = s[i];
            }
            out[n] = '\0';
            return true;
        }
        k--;
        s = e;
    }
}
