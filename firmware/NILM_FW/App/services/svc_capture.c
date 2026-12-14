/* svc_capture.c — Bộ đệm chụp mẫu thô */
#include "svc_capture.h"

#include <string.h>

#include "app_config.h"

#define CAP_PAIRS (CAPTURE_FRAMES * MEAS_N_PER_FRAME)

#define ST_IDLE  0U
#define ST_ARMED 1U
#define ST_FULL  2U

static uint32_t s_buf[CAP_PAIRS];
static uint16_t s_n;          /* chỉ T_Measure ghi khi ARMED */
static uint8_t s_state;       /* ST_*, đọc/ghi bằng __atomic */

app_err_t svc_capture_arm(void)
{
    if (__atomic_load_n(&s_state, __ATOMIC_ACQUIRE) == ST_ARMED) {
        return APP_ERR_BUSY;
    }
    s_n = 0;
    __atomic_store_n(&s_state, (uint8_t)ST_ARMED, __ATOMIC_RELEASE);
    return APP_OK;
}

void svc_capture_feed(const uint32_t *pairs, uint16_t n)
{
    if (__atomic_load_n(&s_state, __ATOMIC_ACQUIRE) != ST_ARMED) {
        return;
    }
    uint16_t room = (uint16_t)(CAP_PAIRS - s_n);
    uint16_t k = (n < room) ? n : room;
    memcpy(&s_buf[s_n], pairs, (size_t)k * sizeof(uint32_t));
    s_n = (uint16_t)(s_n + k);
    if (s_n >= CAP_PAIRS) {
        __atomic_store_n(&s_state, (uint8_t)ST_FULL, __ATOMIC_RELEASE);
    }
}

bool svc_capture_ready(const uint32_t **pairs, uint16_t *n)
{
    if (__atomic_load_n(&s_state, __ATOMIC_ACQUIRE) != ST_FULL) {
        return false;
    }
    *pairs = s_buf;
    *n = s_n;
    return true;
}

void svc_capture_release(void)
{
    __atomic_store_n(&s_state, (uint8_t)ST_IDLE, __ATOMIC_RELEASE);
}
