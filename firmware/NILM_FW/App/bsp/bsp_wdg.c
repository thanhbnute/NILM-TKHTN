/* bsp_wdg.c — IWDG */
#include "bsp_wdg.h"

#include "iwdg.h"
#include "main.h"

static uint32_t s_errors;

void bsp_wdg_init(void)
{
    __HAL_DBGMCU_FREEZE_IWDG();
}

void bsp_wdg_refresh(void)
{
    if (HAL_IWDG_Refresh(&hiwdg) != HAL_OK) {
        s_errors++;
    }
}

uint32_t bsp_wdg_error_count(void)
{
    return s_errors;
}
