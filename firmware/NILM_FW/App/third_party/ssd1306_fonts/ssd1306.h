/* ssd1306.h — Shim thay cho ssd1306.h của thư viện afiskon/stm32-ssd1306 (KHÔNG dùng driver gốc).
 * Chỉ khai báo kiểu SSD1306_Font_t (giống bản gốc ở commit 25bd2e9) và chọn font được biên dịch (chỉ còn 6x8).
 * ssd1306_fonts.c / .h giữ nguyên bản; xem NGUON.md. Driver màn hình của nhóm: App/devices/dev_ssd1306.c. */
#ifndef NILM_SSD1306_SHIM_H
#define NILM_SSD1306_SHIM_H

#include <stddef.h>
#include <stdint.h>

#define SSD1306_INCLUDE_FONT_6x8
/* Font 7x10 không biên dịch nữa: dev_ssd1306 dùng bộ con 44 ký tự ở App/devices/dev_font7.c */
/* Font 11x18 không biên dịch nữa: dev_ssd1306 dùng bộ con 14 ký tự ở App/devices/dev_font11.c */

typedef struct {
    const uint8_t width;              /* độ rộng ký tự (điểm) */
    const uint8_t height;             /* chiều cao ký tự (điểm) = số uint16_t mỗi ký tự */
    const uint16_t *const data;       /* mỗi hàng 1 uint16_t, bit 15 = cột trái; ký tự 32..126 */
    const uint8_t *const char_width;  /* NULL = font đơn cách */
} SSD1306_Font_t;

#endif
