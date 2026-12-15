/* test_font_sub.c — Bộ con 14 ký tự của font 11x18 (dev_font11) và 44 ký tự của font 7x10 (dev_font7) phải khớp
 * từng byte với bảng gốc của afiskon; chữ 7x10 trên OLED (tên lớp, "Khac", "CHUA HOC") vẽ y như bảng gốc. */
#include <stdbool.h>
#include <string.h>

#include "dev_font11.h"
#include "dev_font7.h"
#include "dev_ssd1306.h"
#include "nilm_train.h"
#include "ssd1306_fonts.h"
#include "tcheck.h"

#define SET " -.0123456789W"

TEST(font11_subset_matches_original)
{
    for (const char *p = SET; *p != '\0'; p++) {
        const uint16_t *g = dev_font11_glyph(*p);
        CHECK(g != NULL);
        if (g != NULL) {
            const uint16_t *want = &Font_11x18.data[(uint32_t)((uint8_t)*p - 32U) * Font_11x18.height];
            CHECK(memcmp(g, want, DEV_FONT11_ROWS * sizeof(uint16_t)) == 0);
        }
    }
    CHECK_EQ(Font_11x18.height, DEV_FONT11_ROWS);
    CHECK_EQ(Font_11x18.width, DEV_FONT11_W);
}

TEST(font11_char_outside_set_is_blank)
{
    CHECK(dev_font11_glyph('A') == NULL);
    CHECK(dev_font11_glyph('?') == NULL);
    CHECK(dev_font11_glyph('w') == NULL);
    CHECK(dev_font11_glyph('\0') == NULL);
    CHECK(dev_font11_glyph((char)0xC3) == NULL);
}

/* ----------------------------------------------------------------- font 7x10 (dev_font7) */

/* Glyph gốc của c trong Font_7x10 (afiskon) */
static const uint16_t *font7_orig(char c)
{
    return &Font_7x10.data[(uint32_t)((uint8_t)c - 32U) * Font_7x10.height];
}

static bool fb_px(const uint8_t *fb, uint32_t x, uint32_t y)
{
    return ((uint32_t)fb[(y / 8U) * 128U + x] >> (y % 8U) & 1U) != 0U;
}

/* Vẽ s bằng DEV_FONT_7X10 ở (0, 0); trả số điểm khác với khi vẽ bằng bảng gốc (blank = true: so với ô trống) */
static uint32_t font7_render_diff(const char *s, bool blank)
{
    dev_ssd1306_clear();
    (void)dev_ssd1306_text(0, 0, s, DEV_FONT_7X10, false);
    const uint8_t *fb = dev_ssd1306_fb();
    uint32_t bad = 0;
    uint32_t i = 0;
    for (const char *p = s; *p != '\0'; p++, i++) {
        const uint16_t *rows = font7_orig(*p);
        for (uint32_t y = 0; y < DEV_FONT7_ROWS; y++) {
            for (uint32_t x = 0; x < DEV_FONT7_W; x++) {
                bool want = !blank && (((uint32_t)rows[y] << x) & 0x8000U) != 0U;
                if (fb_px(fb, i * DEV_FONT7_W + x, y) != want) {
                    bad++;
                }
            }
        }
    }
    return bad;
}

TEST(font7_subset_matches_original)
{
    CHECK_EQ(strlen(DEV_FONT7_SET), 44);
    for (const char *p = DEV_FONT7_SET; *p != '\0'; p++) {
        const uint16_t *g = dev_font7_glyph(*p);
        CHECK(g != NULL);
        if (g != NULL) {
            CHECK(memcmp(g, font7_orig(*p), DEV_FONT7_ROWS * sizeof(uint16_t)) == 0);
        }
    }
    CHECK_EQ(Font_7x10.height, DEV_FONT7_ROWS);
    CHECK_EQ(Font_7x10.width, DEV_FONT7_W);
}

/* Mọi chữ svc_ui vẽ bằng 7x10: tên lớp (mọi ký tự nilm_train_name_ok nhận), "Khac", "CHUA HOC" */
TEST(font7_oled_strings_render_like_original)
{
    CHECK_EQ(font7_render_diff("Khac", false), 0);
    CHECK_EQ(font7_render_diff("CHUA HOC", false), 0);
    CHECK_EQ(font7_render_diff("may_say_toc", false), 0);
    uint32_t n_ok = 0;
    for (uint32_t c = 1; c < 256U; c++) {
        const char s[2] = {(char)c, '\0'};
        if (nilm_train_name_ok(s)) {
            n_ok++;
            CHECK(dev_font7_glyph(s[0]) != NULL);
            CHECK_EQ(font7_render_diff(s, false), 0);
        }
    }
    CHECK_EQ(n_ok, 37);   /* a-z, 0-9, _ */
}

TEST(font7_char_outside_set_draws_blank)
{
    CHECK(dev_font7_glyph('B') == NULL);
    CHECK(dev_font7_glyph('Z') == NULL);
    CHECK(dev_font7_glyph('?') == NULL);
    CHECK(dev_font7_glyph('\0') == NULL);
    CHECK(dev_font7_glyph((char)0xC3) == NULL);
    CHECK(font7_render_diff("B", false) != 0);   /* bảng gốc có nét ... */
    CHECK_EQ(font7_render_diff("B?", true), 0);  /* ... bộ con vẽ ô trống */
    CHECK_EQ(font7_render_diff(" ", true), 0);   /* khoảng trắng: ô trống, không phải khung */
}
