/* dev_ssd1306.h — OLED SSD1306 128×64 qua I2C (địa chỉ 0x3C): bộ đệm khung 1 KB trong RAM, vẽ chữ, gửi cả khung
 * Lớp      : devices (chủ duy nhất của bsp_i2c, quy tắc D2)
 * Vào/Ra   : vẽ vào bộ đệm (không I2C) → dev_ssd1306_flush() gửi 1024 B (byte điều khiển 0x40)
 * Gọi từ   : svc_ui (T_UI, mỗi UI_PERIOD_MS)
 * Dùng chung: bộ đệm khung của riêng T_UI; không gọi từ task khác
 * Lỗi      : I2C lỗi → trả mã lỗi; bên gọi gọi dev_ssd1306_recover() (gỡ kẹt bus + khởi tạo lại)
 * Hằng số  : DEV_SSD1306_WIDTH, DEV_SSD1306_HEIGHT, DEV_SSD1306_ADDR, DEV_FONT_*; chiều màn hình UI_OLED_FLIP_X/Y
 *            (app_config.h)
 * Cách thử : test_devices.c (ssd1306_*, với bsp_i2c giả); rút/cắm OLED khi đang chạy */
#ifndef DEV_SSD1306_H
#define DEV_SSD1306_H

#include <stdbool.h>
#include <stdint.h>

#include "app_err.h"

#define DEV_SSD1306_WIDTH  128U
#define DEV_SSD1306_HEIGHT 64U
#define DEV_SSD1306_ADDR 0x3CU   /* SA0 = 0; module ghi "0x78" là địa chỉ 8 bit */

#define DEV_FONT_6X8   0U
#define DEV_FONT_7X10  1U
#define DEV_FONT_11X18 2U

/* Gửi chuỗi lệnh khởi tạo (bơm điện tích, quét, độ tương phản) và bật màn hình */
APP_MUST_CHECK app_err_t dev_ssd1306_init(void);

/* Gỡ kẹt I2C rồi khởi tạo lại màn hình */
APP_MUST_CHECK app_err_t dev_ssd1306_recover(void);

/* Xóa bộ đệm (tối) */
void dev_ssd1306_clear(void);

/* Tô hình chữ nhật [x0..x1] × [y0..y1] (gồm biên, tự cắt theo màn hình) sáng/tối */
void dev_ssd1306_fill(uint8_t x0, uint8_t y0, uint8_t x1, uint8_t y1, bool on);

/* Vẽ chuỗi ASCII tại (x, y) góc trên trái; inv = chữ tối trên nền sáng. Trả x sau ký tự cuối (≤ 127 khi bị cắt). */
uint8_t dev_ssd1306_text(uint8_t x, uint8_t y, const char *s, uint8_t font, bool inv);

/* Độ rộng (điểm) của chuỗi s với font (để căn giữa/căn phải) */
uint16_t dev_ssd1306_text_w(const char *s, uint8_t font);

/* Chiều cao font (điểm) */
uint8_t dev_ssd1306_font_h(uint8_t font);

/* Gửi cả bộ đệm ra màn hình */
APP_MUST_CHECK app_err_t dev_ssd1306_flush(void);

/* Bộ đệm khung 1024 B (trang × 128 cột; bit 0 = hàng trên của trang) — cho test và lệnh chụp màn hình */
const uint8_t *dev_ssd1306_fb(void);

#endif
