/* bsp_sys.c — DWT, tick HAL, reset */
#include "bsp_sys.h"

#include "main.h"

#define FLASH_SIZE_REG_ADDR 0x1FFFF7E0U   /* F_SIZE: dung lượng flash (KB), RM0008 §30.1 */

void bsp_sys_init(void)
{
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    DWT->CYCCNT = 0;
    DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;
}

uint32_t bsp_sys_cycles(void)
{
    return DWT->CYCCNT;
}

uint32_t bsp_sys_ms(void)
{
    return HAL_GetTick();
}

void bsp_sys_delay_us(uint32_t us)
{
    const uint32_t start = DWT->CYCCNT;
    const uint32_t wait = us * (BSP_SYS_HZ / 1000000U);
    while ((DWT->CYCCNT - start) < wait) {
    }
}

uint16_t bsp_sys_flash_kb(void)
{
    return *(const volatile uint16_t *)FLASH_SIZE_REG_ADDR;
}

void bsp_sys_reset(void)
{
    NVIC_SystemReset();   /* CMSIS, đã khai báo __NO_RETURN */
}
