/* tcheck.h — Khung test tối giản cho test chạy trên PC (tools/host_test.py).
 * Mỗi test viết: TEST(ten) { CHECK(...); CHECK_EQ(a, b); ... }
 * host_test.py quét các dòng TEST(...) để sinh danh sách chạy; không cần đăng ký tay. */
#ifndef TCHECK_H
#define TCHECK_H

#include <stdbool.h>
#include <stdint.h>

typedef struct {
    const char *name;
    void (*fn)(void);
} test_entry_t;

#define TEST(name) void test_##name(void)

void tcheck_check(bool ok, const char *expr, const char *file, int line);
void tcheck_eq(int64_t a, int64_t b, const char *ea, const char *eb, const char *file, int line);
void tcheck_near(double a, double b, double tol, const char *ea, const char *eb, const char *file, int line);
void tcheck_str(const char *a, const char *b, const char *ea, const char *file, int line);

#define CHECK(c) tcheck_check((c) != 0, #c, __FILE__, __LINE__)
#define CHECK_EQ(a, b) tcheck_eq((int64_t)(a), (int64_t)(b), #a, #b, __FILE__, __LINE__)
#define CHECK_NEAR(a, b, tol) tcheck_near((double)(a), (double)(b), (double)(tol), #a, #b, __FILE__, __LINE__)
#define CHECK_STR(a, b) tcheck_str((a), (b), #a, __FILE__, __LINE__)

#endif
