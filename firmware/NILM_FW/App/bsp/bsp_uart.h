/* bsp_uart.h — USART1 (PC: PA9/PA10, DMA nhận vòng + DMA gửi) và USART3 (PZEM: PB10/PB11, ngắt, 9600)
 * Lớp      : bsp
 * Vào/Ra   : PC: byte nhận vào đệm vòng 512 B, đọc bằng bsp_uart_pc_read(); gửi một khối bằng DMA.
 *            PZEM: một lần hỏi–đáp: gửi tx rồi nhận tới khi đường truyền rảnh (IDLE) hoặc đầy rx.
 * Gọi từ   : svc_comm (cổng PC), svc_pzem (cổng PZEM), app_main (gửi chặn trước scheduler)
 * Dùng chung: callback sự kiện chạy trong ngắt (USART1/DMA mức 6, USART3 mức 7) → chỉ báo cờ/semaphore
 * Lỗi      : lỗi khung/tràn → đếm bsp_uart_pc_errors(), tự bật nhận lại, báo BSP_UART_EV_ERR
 * Hằng số  : BSP_UART_PC_RX_SIZE
 * Cách thử : lệnh "help"; nilm_uart.py fuzz (rác, khung cắt); lệnh "pzem" */
#ifndef BSP_UART_H
#define BSP_UART_H

#include <stdbool.h>
#include <stdint.h>

#include "app_err.h"

#define BSP_UART_PC_RX_SIZE 512U   /* > 1 khung REPLAY_IN (265 B) */

#define BSP_UART_EV_RX      0x01U   /* có byte mới (PC) / có trả lời (PZEM) */
#define BSP_UART_EV_TX_DONE 0x02U   /* gửi xong */
#define BSP_UART_EV_ERR     0x04U   /* lỗi đường truyền */

typedef void (*bsp_uart_cb_t)(uint8_t ev);

/* ---- cổng PC (USART1) */

/* Bắt đầu nhận DMA vòng; cb nhận BSP_UART_EV_* (trong ngắt) */
APP_MUST_CHECK app_err_t bsp_uart_pc_start(bsp_uart_cb_t cb);

/* Chép tối đa max byte đã nhận chưa đọc vào dst; trả số byte (mất byte nếu chưa đọc quá 512 B) */
uint16_t bsp_uart_pc_read(uint8_t *dst, uint16_t max);

/* Gửi n byte bằng DMA; d phải còn nguyên tới BSP_UART_EV_TX_DONE. APP_ERR_BUSY nếu đang gửi. */
APP_MUST_CHECK app_err_t bsp_uart_pc_send_start(const uint8_t *d, uint16_t n);

/* true nếu đang gửi */
bool bsp_uart_pc_tx_busy(void);

/* Gửi chặn có thời hạn (chỉ dùng trước scheduler hoặc khi báo lỗi nặng) */
APP_MUST_CHECK app_err_t bsp_uart_pc_send_blocking(const uint8_t *d, uint16_t n, uint32_t timeout_ms);

/* Đổi tốc độ baud (dừng, khởi tạo lại, nhận lại; byte đang dở bị bỏ) */
APP_MUST_CHECK app_err_t bsp_uart_pc_set_baud(uint32_t baud);

/* Số lỗi đường truyền cổng PC */
uint32_t bsp_uart_pc_errors(void);

/* ---- cổng PZEM (USART3) */

/* Đặt TX (PB10) open-drain, ghi callback */
APP_MUST_CHECK app_err_t bsp_uart_pzem_start(bsp_uart_cb_t cb);

/* Bắt đầu một lần hỏi–đáp: nhận vào rx (max byte) rồi gửi tx (n byte). tx, rx phải còn nguyên tới khi xong. */
APP_MUST_CHECK app_err_t bsp_uart_pzem_xfer_start(const uint8_t *tx, uint16_t n, uint8_t *rx, uint16_t max);

/* Số byte đã nhận của lần hỏi–đáp gần nhất (hợp lệ sau BSP_UART_EV_RX) */
uint16_t bsp_uart_pzem_rx_len(void);

/* Hủy lần hỏi–đáp đang chạy (quá hạn) */
APP_MUST_CHECK app_err_t bsp_uart_pzem_abort(void);

#endif
