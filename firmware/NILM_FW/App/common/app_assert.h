/* app_assert.h — APP_ASSERT: kiểm điều kiện "không thể xảy ra", sai thì dừng có ghi lại vị trí
 * Lớp      : common
 * Vào/Ra   : file + dòng của assert hỏng → hàm xử lý do app_main đăng ký (ghi fault record, reset)
 * Gọi từ   : mọi lớp; app_main.c gọi app_assert_set_handler() lúc khởi động
 * Dùng chung: 1 con trỏ hàm, chỉ ghi lúc khởi động (trước khi có task)
 * Lỗi      : chưa đăng ký hàm xử lý → tắt ngắt và đứng yên (IWDG sẽ reset)
 * Hằng số  : không
 * Cách thử : lệnh "test assert" (Task 7) → sau reset, lệnh "fault" in file:dòng */
#ifndef APP_ASSERT_H
#define APP_ASSERT_H

#include <stdint.h>

#include "app_err.h"

typedef void (*app_assert_handler_t)(const char *file, uint32_t line);

/* Đăng ký hàm xử lý khi assert hỏng (gọi 1 lần lúc khởi động). Hàm xử lý không nên trả về. */
void app_assert_set_handler(app_assert_handler_t h);

/* Gọi hàm xử lý đã đăng ký rồi đứng yên; không bao giờ trả về */
APP_NORETURN void app_assert_fail(const char *file, uint32_t line);

#define APP_ASSERT(x)                                     \
    do {                                                  \
        if (!(x)) {                                       \
            app_assert_fail(__FILE__, (uint32_t)__LINE__); \
        }                                                 \
    } while (0)

#endif
