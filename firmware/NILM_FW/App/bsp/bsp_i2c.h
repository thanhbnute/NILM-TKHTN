/* bsp_i2c.h — I2C1 (PB6 SCL, PB7 SDA, 400 kHz) chế độ hỏi vòng có thời hạn, cho OLED SSD1306
 * Lớp      : bsp
 * Vào/Ra   : ghi khối vào thanh ghi (byte điều khiển) của thiết bị 7 bit; dò thiết bị
 * Gọi từ   : dev_ssd1306 (chủ duy nhất, quy tắc D2) trong T_UI
 * Dùng chung: chỉ T_UI dùng; không có ngắt I2C
 * Lỗi      : không ACK → APP_ERR_NODEV; quá hạn → APP_ERR_TIMEOUT (bên gọi nên gọi bsp_i2c_recover); đếm lỗi
 * Hằng số  : không
 * Cách thử : rút dây OLED khi đang chạy → đếm lỗi tăng, cắm lại → màn hình tự lên (lệnh "stat") */
#ifndef BSP_I2C_H
#define BSP_I2C_H

#include <stdint.h>

#include "app_err.h"

/* Ghi n byte d vào thanh ghi reg của thiết bị addr7, chờ tối đa timeout_ms */
APP_MUST_CHECK app_err_t bsp_i2c_mem_write(uint8_t addr7, uint8_t reg, const uint8_t *d, uint16_t n,
                                           uint32_t timeout_ms);

/* APP_OK nếu thiết bị addr7 trả ACK */
APP_MUST_CHECK app_err_t bsp_i2c_probe(uint8_t addr7, uint32_t timeout_ms);

/* Gỡ kẹt bus (ES096 §2.13.7 và slave giữ SDA): 9 xung SCL, STOP, reset ngoại vi, khởi tạo lại */
APP_MUST_CHECK app_err_t bsp_i2c_recover(void);

/* Số lỗi I2C từ lúc khởi động */
uint32_t bsp_i2c_error_count(void);

#endif
