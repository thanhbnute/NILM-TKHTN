/* dev_font11.h — Bộ con 14 ký tự " -.0123456789W" của font 11x18 (chỉ dòng công suất P dùng font này)
 * Lớp      : devices
 * Vào/Ra   : vào 1 ký tự; ra con trỏ tới DEV_FONT11_ROWS hàng uint16_t của ký tự đó, hoặc NULL nếu ngoài bộ
 * Gọi từ   : dev_ssd1306 (vẽ chữ với DEV_FONT_11X18)
 * Dùng chung: bảng hằng trong flash, không trạng thái; gọi được từ mọi task
 * Lỗi      : ký tự ngoài bộ (kể cả '\0') trả NULL; bên gọi vẽ ô trống cùng độ rộng
 * Hằng số  : DEV_FONT11_W, DEV_FONT11_ROWS, DEV_FONT11_SET
 * Cách thử : test_font_sub.c (từng glyph khớp từng byte với Font_11x18 gốc của afiskon) */
#ifndef DEV_FONT11_H
#define DEV_FONT11_H

#include <stdint.h>

#define DEV_FONT11_W    11U
#define DEV_FONT11_ROWS 18U
#define DEV_FONT11_SET  " -.0123456789W"

/* Glyph của c (mỗi hàng 1 uint16_t, bit 15 = cột trái), hoặc NULL nếu c ngoài DEV_FONT11_SET */
const uint16_t *dev_font11_glyph(char c);

#endif
