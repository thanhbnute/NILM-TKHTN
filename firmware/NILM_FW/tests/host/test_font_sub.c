/* test_font_sub.c — Bộ con 14 ký tự của font 11x18 (dev_font11) phải khớp từng byte với bảng gốc của afiskon. */
#include <string.h>

#include "dev_font11.h"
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
