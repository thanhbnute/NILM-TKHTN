/* bsp_uart.c — USART1 (PC) và USART3 (PZEM); định nghĩa các HAL_UART_*Callback (duy nhất trong project) */
#include "bsp_uart.h"

#include "app_config.h"

#include <stdint.h>

#include "main.h"
#include "usart.h"

static uint8_t s_pc_rx[BSP_UART_PC_RX_SIZE];
static uint16_t s_pc_tail;                     /* chỉ T_Comm đọc/ghi */
static volatile bsp_uart_cb_t s_pc_cb;
static volatile uint32_t s_pc_errors;

static volatile bsp_uart_cb_t s_pz_cb;
static volatile uint16_t s_pz_len;

/* ------------------------------------------------------------------ PC */

static app_err_t pc_rx_restart(void)
{
    s_pc_tail = 0;
    if (HAL_UARTEx_ReceiveToIdle_DMA(&huart1, s_pc_rx, BSP_UART_PC_RX_SIZE) != HAL_OK) {
        return APP_ERR_HAL;
    }
    return APP_OK;
}

app_err_t bsp_uart_pc_start(bsp_uart_cb_t cb)
{
    s_pc_cb = cb;
    return pc_rx_restart();
}

uint16_t bsp_uart_pc_read(uint8_t *dst, uint16_t max)
{
    uint16_t head = (uint16_t)((BSP_UART_PC_RX_SIZE - __HAL_DMA_GET_COUNTER(huart1.hdmarx)) % BSP_UART_PC_RX_SIZE);
    uint16_t n = 0;
    while (s_pc_tail != head && n < max) {
        dst[n] = s_pc_rx[s_pc_tail];
        n++;
        s_pc_tail = (uint16_t)((s_pc_tail + 1U) % BSP_UART_PC_RX_SIZE);
    }
    return n;
}

app_err_t bsp_uart_pc_send_start(const uint8_t *d, uint16_t n)
{
    if (huart1.gState != HAL_UART_STATE_READY) {
        return APP_ERR_BUSY;
    }
    if (HAL_UART_Transmit_DMA(&huart1, (uint8_t *)(uintptr_t)d, n) != HAL_OK) {
        return APP_ERR_HAL;
    }
    return APP_OK;
}

bool bsp_uart_pc_tx_busy(void)
{
    return huart1.gState != HAL_UART_STATE_READY;
}

app_err_t bsp_uart_pc_send_blocking(const uint8_t *d, uint16_t n, uint32_t timeout_ms)
{
    if (huart1.gState != HAL_UART_STATE_READY) {
        return APP_ERR_BUSY;
    }
    HAL_StatusTypeDef st = HAL_UART_Transmit(&huart1, (uint8_t *)(uintptr_t)d, n, timeout_ms);
    if (st == HAL_TIMEOUT) {
        return APP_ERR_TIMEOUT;
    }
    return (st == HAL_OK) ? APP_OK : APP_ERR_HAL;
}

app_err_t bsp_uart_pc_set_baud(uint32_t baud)
{
    if (baud < COMM_BAUD_MIN || baud > COMM_BAUD_MAX) {
        return APP_ERR_RANGE;
    }
    if (HAL_UART_Abort(&huart1) != HAL_OK) {
        return APP_ERR_HAL;
    }
    huart1.Init.BaudRate = baud;
    if (HAL_UART_Init(&huart1) != HAL_OK) {
        return APP_ERR_HAL;
    }
    return pc_rx_restart();
}

uint32_t bsp_uart_pc_errors(void)
{
    return s_pc_errors;
}

/* ------------------------------------------------------------------ PZEM */

app_err_t bsp_uart_pzem_start(bsp_uart_cb_t cb)
{
    s_pz_cb = cb;
    /* PZEM kéo lên 5 V qua opto của nó; PB10 chịu 5 V khi ở open-drain (CLAUDE.md, bảng chân) */
    GPIO_InitTypeDef g = {0};
    g.Pin = GPIO_PIN_10;
    g.Mode = GPIO_MODE_AF_OD;
    g.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOB, &g);
    return APP_OK;
}

app_err_t bsp_uart_pzem_xfer_start(const uint8_t *tx, uint16_t n, uint8_t *rx, uint16_t max)
{
    if (huart3.gState != HAL_UART_STATE_READY || huart3.RxState != HAL_UART_STATE_READY) {
        return APP_ERR_BUSY;
    }
    s_pz_len = 0;
    if (HAL_UARTEx_ReceiveToIdle_IT(&huart3, rx, max) != HAL_OK) {
        return APP_ERR_HAL;
    }
    if (HAL_UART_Transmit_IT(&huart3, (uint8_t *)(uintptr_t)tx, n) != HAL_OK) {
        if (HAL_UART_AbortReceive(&huart3) != HAL_OK) {
            return APP_ERR_HAL;
        }
        return APP_ERR_HAL;
    }
    return APP_OK;
}

uint16_t bsp_uart_pzem_rx_len(void)
{
    return s_pz_len;
}

app_err_t bsp_uart_pzem_abort(void)
{
    if (HAL_UART_Abort(&huart3) != HAL_OK) {
        return APP_ERR_HAL;
    }
    return APP_OK;
}

/* ------------------------------------------------------------------ callback HAL (trong ngắt) */

static void emit(volatile bsp_uart_cb_t *slot, uint8_t ev)
{
    bsp_uart_cb_t cb = *slot;
    if (cb != 0) {
        cb(ev);
    }
}

void HAL_UARTEx_RxEventCallback(UART_HandleTypeDef *huart, uint16_t Size)
{
    if (huart->Instance == USART1) {
        emit(&s_pc_cb, BSP_UART_EV_RX);
    } else if (huart->Instance == USART3) {
        s_pz_len = Size;
        emit(&s_pz_cb, BSP_UART_EV_RX);
    }
}

void HAL_UART_TxCpltCallback(UART_HandleTypeDef *huart)
{
    if (huart->Instance == USART1) {
        emit(&s_pc_cb, BSP_UART_EV_TX_DONE);
    } else if (huart->Instance == USART3) {
        emit(&s_pz_cb, BSP_UART_EV_TX_DONE);
    }
}

void HAL_UART_ErrorCallback(UART_HandleTypeDef *huart)
{
    if (huart->Instance == USART1) {
        s_pc_errors++;
        if (huart1.RxState == HAL_UART_STATE_READY) {   /* lỗi chặn (tràn, DMA): HAL đã dừng nhận */
            if (pc_rx_restart() != APP_OK) {
                s_pc_errors++;
            }
        }
        emit(&s_pc_cb, BSP_UART_EV_ERR);
    } else if (huart->Instance == USART3) {
        emit(&s_pz_cb, BSP_UART_EV_ERR);
    }
}
