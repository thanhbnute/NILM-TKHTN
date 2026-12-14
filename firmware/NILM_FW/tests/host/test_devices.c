/* test_devices.c — Test PC cho dev_pzem (Modbus PZEM-004T) và dev_ssd1306 (với bsp_i2c giả). */
#include <string.h>

#include "crc16.h"
#include "dev_pzem.h"
#include "app_config.h"
#include "dev_ssd1306.h"
#include "meas_frame.h"
#include "tcheck.h"

extern uint32_t fake_i2c_calls, fake_i2c_data_bytes, fake_i2c_cmd_bytes, fake_i2c_recovers;
extern uint8_t fake_i2c_last_addr, fake_i2c_last_reg;
extern uint16_t fake_i2c_last_n;
extern uint8_t fake_i2c_last[1100];
extern app_err_t fake_i2c_result;

/* ----------------------------------------------------------------- PZEM */

TEST(pzem_build_read_request)
{
    uint8_t b[8];
    CHECK_EQ(dev_pzem_build_read(b, sizeof b, 0xF8), 8);
    const uint8_t want[8] = {0xF8, 0x04, 0x00, 0x00, 0x00, 0x0A, 0x64, 0x64};
    CHECK(memcmp(b, want, 8) == 0);
    CHECK_EQ(dev_pzem_build_read(b, 7, 0xF8), 0);      /* thiếu chỗ */
}

/* Gói trả lời mẫu: 230,0 V; 1,234 A; 250,5 W; 100 Wh; 50,0 Hz; PF 0,88 */
static uint16_t sample_reply(uint8_t r[25], uint8_t addr)
{
    const uint8_t body[23] = {addr, 0x04, 0x14,
                              0x08, 0xFC,               /* V 2300 × 0,1 V */
                              0x04, 0xD2, 0x00, 0x00,   /* I thấp, cao: 1234 mA */
                              0x09, 0xC9, 0x00, 0x00,   /* P 2505 × 0,1 W */
                              0x00, 0x64, 0x00, 0x00,   /* E 100 Wh */
                              0x01, 0xF4,               /* f 500 × 0,1 Hz */
                              0x00, 0x58,               /* PF 88 × 0,01 */
                              0x00, 0x00};              /* cảnh báo */
    memcpy(r, body, 23);
    uint16_t crc = crc16_modbus(r, 23);
    r[23] = (uint8_t)(crc & 0xFF);
    r[24] = (uint8_t)(crc >> 8);
    return 25;
}

TEST(pzem_parse_sample)
{
    uint8_t r[25];
    sample_reply(r, 0xF8);
    dev_pzem_data_t d;
    CHECK_EQ(dev_pzem_parse(r, 25, 0xF8, &d), APP_OK);
    CHECK_EQ(d.v_dV, 2300);
    CHECK_EQ(d.i_mA, 1234);
    CHECK_EQ(d.p_dW, 2505);
    CHECK_EQ(d.e_Wh, 100);
    CHECK_EQ(d.f_dHz, 500);
    CHECK_EQ(d.pf_x100, 88);
    CHECK_EQ(d.alarm, 0);
    MeasFrame m;
    dev_pzem_to_frame(&d, 1000, 7, &m);
    CHECK_EQ(m.v_mV, 230000);
    CHECK_EQ(m.i_mA, 1234);
    CHECK_EQ(m.p_dW, 2505);
    CHECK_EQ(m.pf_x1000, 880);
    CHECK_EQ(m.f_cHz, 5000);
    CHECK_EQ(m.src, MEAS_SRC_PZEM);
    CHECK_EQ(m.seq, 7);
    CHECK_EQ(m.t_ms, 1000);
    CHECK_EQ(m.flags, MEAS_FLAG_VALID);
}

TEST(pzem_parse_errors)
{
    uint8_t r[25];
    dev_pzem_data_t d;
    sample_reply(r, 0xF8);
    r[5] ^= 0x01;
    CHECK_EQ(dev_pzem_parse(r, 25, 0xF8, &d), APP_ERR_CRC);
    sample_reply(r, 0xF8);
    CHECK_EQ(dev_pzem_parse(r, 24, 0xF8, &d), APP_ERR_PARAM);    /* gói ngắn */
    CHECK_EQ(dev_pzem_parse(r, 0, 0xF8, &d), APP_ERR_PARAM);
    sample_reply(r, 0x01);
    CHECK_EQ(dev_pzem_parse(r, 25, 0xF8, &d), APP_ERR_STATE);    /* sai địa chỉ (CRC đúng) */
}

TEST(pzem_32bit_current)
{
    uint8_t r[25];
    sample_reply(r, 0xF8);
    r[7] = 0x00;                                               /* I cao = 1 → 65536 + 1234 mA */
    r[8] = 0x01;
    uint16_t crc = crc16_modbus(r, 23);
    r[23] = (uint8_t)(crc & 0xFF);
    r[24] = (uint8_t)(crc >> 8);
    dev_pzem_data_t d;
    CHECK_EQ(dev_pzem_parse(r, 25, 0xF8, &d), APP_OK);
    CHECK_EQ(d.i_mA, 65536 + 1234);
}

/* ----------------------------------------------------------------- SSD1306 */

static bool px(const uint8_t *fb, uint32_t x, uint32_t y)
{
    return ((uint32_t)fb[(y / 8U) * 128U + x] >> (y % 8U) & 1U) != 0U;
}

TEST(ssd1306_font_A_pixels)
{
    dev_ssd1306_clear();
    uint8_t xe = dev_ssd1306_text(0, 0, "A", DEV_FONT_6X8, false);
    CHECK_EQ(xe, 6);
    const uint16_t rows[8] = {0x2000, 0x5000, 0x8800, 0x8800, 0xF800, 0x8800, 0x8800, 0x0000};  /* bảng font 6x8 */
    const uint8_t *fb = dev_ssd1306_fb();
    uint32_t bad = 0;
    for (uint32_t y = 0; y < 8; y++) {
        for (uint32_t x = 0; x < 6; x++) {
            bool want = ((rows[y] << x) & 0x8000U) != 0U;
            if (px(fb, x, y) != want) {
                bad++;
            }
        }
    }
    CHECK_EQ(bad, 0);
    CHECK(!px(fb, 6, 0) && !px(fb, 0, 8));
}

TEST(ssd1306_inverse_and_width)
{
    dev_ssd1306_clear();
    CHECK_EQ(dev_ssd1306_text_w("123", DEV_FONT_11X18), 33);
    uint8_t xe = dev_ssd1306_text(10, 20, " ", DEV_FONT_7X10, true);   /* khoảng trắng đảo = khối sáng */
    CHECK_EQ(xe, 17);
    const uint8_t *fb = dev_ssd1306_fb();
    CHECK(px(fb, 10, 20) && px(fb, 16, 29));
    CHECK(!px(fb, 17, 20) && !px(fb, 10, 30));
    /* chữ ra ngoài màn hình bị cắt, không ghi tràn bộ đệm */
    xe = dev_ssd1306_text(124, 60, "WW", DEV_FONT_11X18, false);
    CHECK_EQ(xe, 127);
    dev_ssd1306_fill(0, 0, 200, 200, true);
    CHECK(px(fb, 127, 63));
}

/* Tìm byte lệnh v trong n byte lệnh khởi tạo vừa gửi */
static bool init_has(uint8_t v)
{
    for (uint16_t k = 0; k < fake_i2c_last_n; k++) {
        if (fake_i2c_last[k] == v) {
            return true;
        }
    }
    return false;
}

TEST(ssd1306_orientation_follows_config)
{
    fake_i2c_result = APP_OK;
    CHECK_EQ(dev_ssd1306_init(), APP_OK);
    CHECK_EQ(fake_i2c_last_reg, 0x00);
    CHECK(init_has(UI_OLED_FLIP_X != 0U ? 0xA1U : 0xA0U));
    CHECK(!init_has(UI_OLED_FLIP_X != 0U ? 0xA0U : 0xA1U));
    CHECK(init_has(UI_OLED_FLIP_Y != 0U ? 0xC8U : 0xC0U));
    CHECK(!init_has(UI_OLED_FLIP_Y != 0U ? 0xC0U : 0xC8U));
}

TEST(ssd1306_init_and_flush)
{
    fake_i2c_result = APP_OK;
    fake_i2c_calls = fake_i2c_data_bytes = fake_i2c_cmd_bytes = 0;
    CHECK_EQ(dev_ssd1306_init(), APP_OK);
    CHECK_EQ(fake_i2c_last_addr, 0x3C);
    CHECK(fake_i2c_cmd_bytes >= 20U);
    CHECK_EQ(fake_i2c_data_bytes, 0);
    dev_ssd1306_clear();
    dev_ssd1306_fill(0, 0, 7, 0, true);                /* 8 điểm hàng 0 → byte 0..7 = 0x01 */
    CHECK_EQ(dev_ssd1306_flush(), APP_OK);
    CHECK_EQ(fake_i2c_data_bytes, 1024);
    CHECK_EQ(fake_i2c_last_reg, 0x40);
    CHECK_EQ(fake_i2c_last_n, 1024);
    CHECK_EQ(fake_i2c_last[0], 0x01);
    CHECK_EQ(fake_i2c_last[8], 0x00);
    /* lỗi I2C → flush báo lỗi; recover gọi bsp_i2c_recover rồi init lại */
    fake_i2c_result = APP_ERR_NODEV;
    CHECK_EQ(dev_ssd1306_flush(), APP_ERR_NODEV);
    fake_i2c_result = APP_OK;
    uint32_t before = fake_i2c_recovers;
    CHECK_EQ(dev_ssd1306_recover(), APP_OK);
    CHECK_EQ(fake_i2c_recovers, before + 1U);
}
