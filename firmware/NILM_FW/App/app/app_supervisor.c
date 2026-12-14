/* app_supervisor.c — T_Super: chỉ nạp watchdog khi mọi task khác đều đã báo sống trong cửa sổ */
#include "app_supervisor.h"

#include "cmsis_os2.h"

#include "alive.h"
#include "app_config.h"
#include "app_tasks.h"
#include "bsp_fault.h"
#include "bsp_io.h"
#include "bsp_sys.h"
#include "bsp_wdg.h"

_Static_assert(SUPER_PERIOD_MS < BSP_WDG_TIMEOUT_MIN_MS, "T_Super phải nạp watchdog nhanh hơn hạn IWDG ngắn nhất");
_Static_assert(APP_TASK_COUNT <= 32U, "alive dùng mặt nạ 32 bit");

#define SUPER_NAME_(id, name, fn, prio, words) name,
static const char *const s_names[APP_TASK_COUNT] = {APP_TASK_LIST(SUPER_NAME_)};

static uint32_t s_seen[APP_TASK_COUNT];   /* bsp_sys_ms() lần cuối thấy từng task báo sống */

void app_supervisor_task(void *arg)
{
    (void)arg;
    uint32_t now = bsp_sys_ms();
    for (uint8_t k = 0; k < APP_TASK_COUNT; k++) {
        s_seen[k] = now;   /* cho mỗi task một cửa sổ đầy đủ kể từ lúc khởi động */
    }
    uint32_t next = osKernelGetTickCount();
    for (;;) {
        uint32_t mask = alive_take();
        now = bsp_sys_ms();
        for (uint8_t k = 0; k < APP_TASK_COUNT; k++) {
            if (k == (uint8_t)APP_TASK_SUPER) {
                continue;
            }
            if ((mask & (1U << k)) != 0U) {
                s_seen[k] = now;
            } else if ((now - s_seen[k]) >= SUPER_WINDOW_MS) {
                bsp_fault_record_and_reset((uint8_t)BSP_FAULT_HANG, 0U, mask, s_names[k], 0U);
            }
        }
        bsp_wdg_refresh();
        bsp_io_led_toggle();
        next += SUPER_PERIOD_MS;
        if (osDelayUntil(next) != osOK) {
            next = osKernelGetTickCount();   /* đã trễ quá một chu kỳ: lấy mốc mới */
        }
    }
}
