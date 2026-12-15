/* dev_font7.h — Bộ con 44 ký tự " 0-9 A C H K O U _ a-z" của font 7x10 (tên lớp [a-z0-9_], "Khac", "CHUA HOC")
 * Lớp      : devices
 * Vào/Ra   : vào 1 ký tự; ra con trỏ tới DEV_FONT7_ROWS hàng uint16_t của ký tự đó, hoặc NULL nếu ngoài bộ
 * Gọi từ   : dev_ssd1306 (vẽ chữ với DEV_FONT_7X10)
 * Dùng chung: bảng hằng trong flash, không trạng thái; gọi được từ mọi task
 * Lỗi      : ký tự ngoài bộ (kể cả '\0') trả NULL; bên gọi vẽ ô trống cùng độ rộng
 * Hằng số  : DEV_FONT7_W, DEV_FONT7_ROWS, DEV_FONT7_SET
 * Cách thử : test_font_sub.c (từng glyph khớp từng byte với Font_7x10 gốc của afiskon; chữ 7x10 của OLED vẽ y như
 *            bảng gốc; ký tự ngoài bộ vẽ ô trống) */
#ifndef DEV_FONT7_H
#define DEV_FONT7_H

#include <stdint.h>

#define DEV_FONT7_W    7U
#define DEV_FONT7_ROWS 10U
#define DEV_FONT7_SET  " 0123456789ACHKOU_abcdefghijklmnopqrstuvwxyz"

/* Glyph của c (mỗi hàng 1 uint16_t, bit 15 = cột trái), hoặc NULL nếu c ngoài DEV_FONT7_SET */
const uint16_t *dev_font7_glyph(char c);

#endif
