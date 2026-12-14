/* alive.c — Mặt nạ nhịp task, cập nhật nguyên tử */
#include "alive.h"

#include "app_assert.h"

static uint32_t s_mask;

void alive_beat(uint8_t task_id)
{
    APP_ASSERT(task_id < 32U);
    (void)__atomic_fetch_or(&s_mask, (uint32_t)1U << task_id, __ATOMIC_RELAXED);   /* giá trị cũ không cần */
}

uint32_t alive_take(void)
{
    return __atomic_exchange_n(&s_mask, 0U, __ATOMIC_RELAXED);
}
