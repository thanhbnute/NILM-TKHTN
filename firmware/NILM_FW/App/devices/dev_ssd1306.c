/* dev_ssd1306.c — Driver SSD1306 của nhóm; font lấy từ third_party/ssd1306_fonts (afiskon, MIT) */
#include "dev_ssd1306.h"

#include <stddef.h>
#include <string.h>

#include "app_config.h"
#include "bsp_i2c.h"
#include "dev_font11.h"
#include "dev_font7.h"
#include "ssd1306_fonts.h"

#define CTRL_CMD     0x00U   /* byte điều khiển: tiếp theo là lệnh */
#define CTRL_DATA    0x40U   /* tiếp theo là dữ liệu RAM màn hình */
#define I2C_TIMEOUT_MS 50U   /* 1025 B ở 400 kHz ≈ 23 ms */
#define FB_SIZE      (DEV_SSD1306_WIDTH * DEV_SSD1306_HEIGHT / 8U)

static uint8_t s_fb[FB_SIZE];

/* Font 11x18 chỉ còn bộ con 14 ký tự (dev_font11); data = NULL, glyph lấy qua dev_font11_glyph */
static const SSD1306_Font_t s_font11 = {DEV_FONT11_W, DEV_FONT11_ROWS, NULL, NULL};
/* Font 7x10 chỉ còn bộ con 44 ký tự (dev_font7: tên lớp, "Khac", "CHUA HOC"); glyph lấy qua dev_font7_glyph */
static const SSD1306_Font_t s_font7 = {DEV_FONT7_W, DEV_FONT7_ROWS, NULL, NULL};

static const SSD1306_Font_t *font_of(uint8_t font)
{
    if (font == DEV_FONT_11X18) {
        return &s_font11;
    }
    if (font == DEV_FONT_7X10) {
        return &s_font7;
    }
    return &Font_6x8;
}

static app_err_t cmds(const uint8_t *c, uint16_t n)
{
    return bsp_i2c_mem_write((uint8_t)DEV_SSD1306_ADDR, (uint8_t)CTRL_CMD, c, n, I2C_TIMEOUT_MS);
}

app_err_t dev_ssd1306_init(void)
{
    static const uint8_t INIT[] = {
        0xAE,             /* tắt màn hình */
        0xD5, 0x80,       /* xung nhịp */
        0xA8, 0x3F,       /* 64 hàng */
        0xD3, 0x00,       /* không dời dọc */
        0x40,             /* hàng bắt đầu 0 */
        0x8D, 0x14,       /* bật bơm điện tích (module 3,3 V) */
        0x20, 0x00,       /* địa chỉ ngang: gửi 1024 B liền */
        (UI_OLED_FLIP_X != 0U) ? 0xA1U : 0xA0U,   /* chiều cột, theo cách lắp module */
        (UI_OLED_FLIP_Y != 0U) ? 0xC8U : 0xC0U,   /* chiều quét hàng */
        0xDA, 0x12,       /* cấu hình chân COM cho 128×64 */
        0x81, 0xCF,       /* độ tương phản */
        0xD9, 0xF1,       /* nạp trước */
        0xDB, 0x40,       /* VCOMH */
        0xA4,             /* hiện theo RAM */
        0xA6,             /* không đảo màu */
        0x2E,             /* tắt cuộn */
        0xAF,             /* bật màn hình */
    };
    return cmds(INIT, (uint16_t)sizeof INIT);
}

app_err_t dev_ssd1306_recover(void)
{
    app_err_t e = bsp_i2c_recover();
    if (e != APP_OK) {
        return e;
    }
    return dev_ssd1306_init();
}

void dev_ssd1306_clear(void)
{
    memset(s_fb, 0, sizeof s_fb);
}

static void pixel(uint32_t x, uint32_t y, bool on)
{
    if (x >= DEV_SSD1306_WIDTH || y >= DEV_SSD1306_HEIGHT) {
        return;
    }
    uint8_t *b = &s_fb[(y / 8U) * DEV_SSD1306_WIDTH + x];
    uint8_t m = (uint8_t)(1U << (y % 8U));
    *b = on ? (uint8_t)(*b | m) : (uint8_t)(*b & (uint8_t)~m);
}

void dev_ssd1306_fill(uint8_t x0, uint8_t y0, uint8_t x1, uint8_t y1, bool on)
{
    for (uint32_t y = y0; y <= y1 && y < DEV_SSD1306_HEIGHT; y++) {
        for (uint32_t x = x0; x <= x1 && x < DEV_SSD1306_WIDTH; x++) {
            pixel(x, y, on);
        }
    }
}

uint8_t dev_ssd1306_text(uint8_t x, uint8_t y, const char *s, uint8_t font, bool inv)
{
    const SSD1306_Font_t *f = font_of(font);
    uint32_t cx = x;
    for (; *s != '\0' && cx < DEV_SSD1306_WIDTH; s++) {
        uint8_t ch = (uint8_t)*s;
        if (ch < 32U || ch > 126U) {
            ch = (uint8_t)'?';
        }
        const uint16_t *rows = (f == &s_font11) ? dev_font11_glyph((char)ch)
                             : (f == &s_font7) ? dev_font7_glyph((char)ch)
                             : &f->data[(uint32_t)(ch - 32U) * f->height];
        for (uint32_t r = 0; r < f->height; r++) {
            for (uint32_t c = 0; c < f->width; c++) {
                bool on = (rows != NULL) && (((uint32_t)(rows[r] << c) & 0x8000U) != 0U);   /* ngoài bộ: ô trống */
                pixel(cx + c, (uint32_t)y + r, on != inv);
            }
        }
        cx += f->width;
    }
    return (uint8_t)((cx > DEV_SSD1306_WIDTH - 1U) ? DEV_SSD1306_WIDTH - 1U : cx);
}

uint16_t dev_ssd1306_text_w(const char *s, uint8_t font)
{
    return (uint16_t)(strlen(s) * font_of(font)->width);
}

uint8_t dev_ssd1306_font_h(uint8_t font)
{
    return font_of(font)->height;
}

app_err_t dev_ssd1306_flush(void)
{
    static const uint8_t WINDOW[] = {0x21, 0x00, 0x7F, 0x22, 0x00, 0x07};   /* cột 0..127, trang 0..7 */
    app_err_t e = cmds(WINDOW, (uint16_t)sizeof WINDOW);
    if (e != APP_OK) {
        return e;
    }
    return bsp_i2c_mem_write((uint8_t)DEV_SSD1306_ADDR, (uint8_t)CTRL_DATA, s_fb, (uint16_t)FB_SIZE, I2C_TIMEOUT_MS);
}

const uint8_t *dev_ssd1306_fb(void)
{
    return s_fb;
}
