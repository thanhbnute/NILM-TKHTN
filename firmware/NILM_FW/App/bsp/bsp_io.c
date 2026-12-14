/* bsp_io.c — Nút và LED; định nghĩa HAL_GPIO_EXTI_Callback (duy nhất trong project) */
#include "bsp_io.h"

#include "main.h"

static volatile bsp_io_btn_cb_t s_btn_cb;

void bsp_io_set_btn_callback(bsp_io_btn_cb_t cb)
{
    s_btn_cb = cb;
}

bool bsp_io_btn_down(uint8_t btn)
{
    if (btn == BSP_BTN_LEARN) {
        return HAL_GPIO_ReadPin(BTN_LEARN_GPIO_Port, BTN_LEARN_Pin) == GPIO_PIN_RESET;
    }
    return HAL_GPIO_ReadPin(BTN_SELECT_GPIO_Port, BTN_SELECT_Pin) == GPIO_PIN_RESET;
}

void bsp_io_led(bool on)
{
    HAL_GPIO_WritePin(LED_STATUS_GPIO_Port, LED_STATUS_Pin, on ? GPIO_PIN_RESET : GPIO_PIN_SET);
}

void bsp_io_led_toggle(void)
{
    HAL_GPIO_TogglePin(LED_STATUS_GPIO_Port, LED_STATUS_Pin);
}

void HAL_GPIO_EXTI_Callback(uint16_t GPIO_Pin)
{
    bsp_io_btn_cb_t cb = s_btn_cb;
    if (cb == 0) {
        return;
    }
    if (GPIO_Pin == BTN_LEARN_Pin) {
        cb(BSP_BTN_LEARN);
    } else if (GPIO_Pin == BTN_SELECT_Pin) {
        cb(BSP_BTN_SELECT);
    }
}
