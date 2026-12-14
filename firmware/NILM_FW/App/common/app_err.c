/* app_err.c — Bảng tên mã lỗi */
#include "app_err.h"

#include <stdint.h>

static const char *const NAMES[APP_ERR_COUNT_] = {
    "OK", "PARAM", "TIMEOUT", "BUSY", "HAL", "CRC", "RANGE", "EMPTY", "FULL", "STATE", "NODEV",
};

const char *app_err_str(app_err_t e)
{
    if ((uint32_t)e >= (uint32_t)APP_ERR_COUNT_) {
        return "?";
    }
    return NAMES[e];
}
