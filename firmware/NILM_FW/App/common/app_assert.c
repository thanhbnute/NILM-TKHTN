/* app_assert.c — Chuyển assert hỏng sang hàm xử lý của app_main */
#include "app_assert.h"

static app_assert_handler_t s_handler;
static volatile uint32_t s_spins;

void app_assert_set_handler(app_assert_handler_t h)
{
    s_handler = h;
}

void app_assert_fail(const char *file, uint32_t line)
{
    if (s_handler != 0) {
        s_handler(file, line);
    }
    for (;;) {
        s_spins++;   /* hàm xử lý không reset được: đứng đây, IWDG sẽ reset */
    }
}
