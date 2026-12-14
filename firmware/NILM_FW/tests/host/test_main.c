/* test_main.c — Chạy mọi test trong build/host/test_list.inc (do host_test.py sinh), in "ALL PASS" nếu đạt. */
#include <stdio.h>
#include <string.h>

#include "tcheck.h"
#include "test_list.inc"

static uint32_t s_fail;
static uint32_t s_checks;
static const char *s_current;

void tcheck_check(bool ok, const char *expr, const char *file, int line)
{
    s_checks++;
    if (!ok) {
        s_fail++;
        printf("  FAIL %s: %s:%d: %s\n", s_current, file, line, expr);
    }
}

void tcheck_eq(int64_t a, int64_t b, const char *ea, const char *eb, const char *file, int line)
{
    s_checks++;
    if (a != b) {
        s_fail++;
        printf("  FAIL %s: %s:%d: %s == %s (%lld != %lld)\n", s_current, file, line, ea, eb, (long long)a,
               (long long)b);
    }
}

void tcheck_near(double a, double b, double tol, const char *ea, const char *eb, const char *file, int line)
{
    s_checks++;
    double d = a - b;
    if (d < 0) {
        d = -d;
    }
    if (!(d <= tol)) {
        s_fail++;
        printf("  FAIL %s: %s:%d: %s ~ %s (%.6g vs %.6g, sai %.3g > %.3g)\n", s_current, file, line, ea, eb, a, b,
               d, tol);
    }
}

void tcheck_str(const char *a, const char *b, const char *ea, const char *file, int line)
{
    s_checks++;
    if (strcmp(a, b) != 0) {
        s_fail++;
        printf("  FAIL %s: %s:%d: %s = \"%s\", cần \"%s\"\n", s_current, file, line, ea, a, b);
    }
}

int main(void)
{
    size_t n = sizeof(TESTS) / sizeof(TESTS[0]);
    for (size_t k = 0; k < n; k++) {
        uint32_t before = s_fail;
        s_current = TESTS[k].name;
        TESTS[k].fn();
        printf("%s %s\n", s_fail == before ? "ok  " : "FAIL", TESTS[k].name);
    }
    printf("%zu test, %u phép kiểm, %u hỏng\n", n, (unsigned)s_checks, (unsigned)s_fail);
    if (s_fail != 0U) {
        printf("FAILED\n");
        return 1;
    }
    printf("ALL PASS\n");
    return 0;
}
