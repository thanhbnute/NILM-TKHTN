/* bsp_i2c.c — I2C1 hỏi vòng; gỡ kẹt theo ES096 §2.13.7 */
#include "bsp_i2c.h"

#include <stdint.h>

#include "bsp_sys.h"
#include "i2c.h"
#include "main.h"

#define SCL_PIN GPIO_PIN_6   /* PB6 */
#define SDA_PIN GPIO_PIN_7   /* PB7 */

static uint32_t s_errors;

static app_err_t map_err(HAL_StatusTypeDef st)
{
    if (st == HAL_OK) {
        return APP_OK;
    }
    s_errors++;
    if (st == HAL_TIMEOUT) {
        return APP_ERR_TIMEOUT;
    }
    if (st == HAL_BUSY) {
        return APP_ERR_BUSY;
    }
    if ((HAL_I2C_GetError(&hi2c1) & HAL_I2C_ERROR_AF) != 0U) {
        return APP_ERR_NODEV;
    }
    return APP_ERR_HAL;
}

app_err_t bsp_i2c_mem_write(uint8_t addr7, uint8_t reg, const uint8_t *d, uint16_t n, uint32_t timeout_ms)
{
    HAL_StatusTypeDef st = HAL_I2C_Mem_Write(&hi2c1, (uint16_t)((uint16_t)addr7 << 1), reg, I2C_MEMADD_SIZE_8BIT,
                                             (uint8_t *)(uintptr_t)d, n, timeout_ms);
    return map_err(st);
}

app_err_t bsp_i2c_probe(uint8_t addr7, uint32_t timeout_ms)
{
    return map_err(HAL_I2C_IsDeviceReady(&hi2c1, (uint16_t)((uint16_t)addr7 << 1), 2U, timeout_ms));
}

static void pins_mode(uint32_t mode)
{
    GPIO_InitTypeDef g = {0};
    g.Pin = SCL_PIN | SDA_PIN;
    g.Mode = mode;
    g.Pull = GPIO_NOPULL;
    g.Speed = GPIO_SPEED_FREQ_HIGH;
    HAL_GPIO_Init(GPIOB, &g);
}

app_err_t bsp_i2c_recover(void)
{
    s_errors++;
    __HAL_I2C_DISABLE(&hi2c1);
    /* 1. SCL, SDA thành GPIO open-drain mức cao */
    HAL_GPIO_WritePin(GPIOB, SCL_PIN | SDA_PIN, GPIO_PIN_SET);
    pins_mode(GPIO_MODE_OUTPUT_OD);
    /* 2. Tối đa 9 xung SCL để slave đang giữ SDA nhả ra (bus 100 kHz: 5 µs mỗi nửa chu kỳ) */
    for (uint8_t k = 0; k < 9U && HAL_GPIO_ReadPin(GPIOB, SDA_PIN) == GPIO_PIN_RESET; k++) {
        HAL_GPIO_WritePin(GPIOB, SCL_PIN, GPIO_PIN_RESET);
        bsp_sys_delay_us(5U);
        HAL_GPIO_WritePin(GPIOB, SCL_PIN, GPIO_PIN_SET);
        bsp_sys_delay_us(5U);
    }
    /* 3. STOP: SDA xuống rồi lên khi SCL cao (ES096: kéo cả hai xuống rồi lên để xóa cờ BUSY của bộ lọc) */
    HAL_GPIO_WritePin(GPIOB, SDA_PIN, GPIO_PIN_RESET);
    bsp_sys_delay_us(5U);
    HAL_GPIO_WritePin(GPIOB, SCL_PIN, GPIO_PIN_RESET);
    bsp_sys_delay_us(5U);
    HAL_GPIO_WritePin(GPIOB, SCL_PIN, GPIO_PIN_SET);
    bsp_sys_delay_us(5U);
    HAL_GPIO_WritePin(GPIOB, SDA_PIN, GPIO_PIN_SET);
    bsp_sys_delay_us(5U);
    /* 4. Trả chân về I2C, reset mềm ngoại vi, khởi tạo lại */
    pins_mode(GPIO_MODE_AF_OD);
    hi2c1.Instance->CR1 |= I2C_CR1_SWRST;
    hi2c1.Instance->CR1 &= ~I2C_CR1_SWRST;
    if (HAL_I2C_DeInit(&hi2c1) != HAL_OK) {
        return APP_ERR_HAL;
    }
    if (HAL_I2C_Init(&hi2c1) != HAL_OK) {
        return APP_ERR_HAL;
    }
    if (HAL_GPIO_ReadPin(GPIOB, SDA_PIN) == GPIO_PIN_RESET) {
        return APP_ERR_BUSY;   /* vẫn bị giữ: hỏng phần cứng */
    }
    return APP_OK;
}

uint32_t bsp_i2c_error_count(void)
{
    return s_errors;
}
