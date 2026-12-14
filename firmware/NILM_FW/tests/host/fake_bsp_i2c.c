/* fake_bsp_i2c.c — bsp_i2c giả cho test PC: ghi lại mọi lần ghi để test kiểm dev_ssd1306. */
#include <string.h>

#include "bsp_i2c.h"

uint32_t fake_i2c_calls;          /* số lần bsp_i2c_mem_write */
uint32_t fake_i2c_data_bytes;     /* tổng byte dữ liệu ghi vào thanh ghi 0x40 */
uint32_t fake_i2c_cmd_bytes;      /* tổng byte lệnh ghi vào thanh ghi 0x00 */
uint8_t fake_i2c_last_addr;
uint8_t fake_i2c_last_reg;
uint16_t fake_i2c_last_n;
uint8_t fake_i2c_last[1100];
app_err_t fake_i2c_result = APP_OK;
uint32_t fake_i2c_recovers;

app_err_t bsp_i2c_mem_write(uint8_t addr7, uint8_t reg, const uint8_t *d, uint16_t n, uint32_t timeout_ms)
{
    (void)timeout_ms;
    fake_i2c_calls++;
    fake_i2c_last_addr = addr7;
    fake_i2c_last_reg = reg;
    fake_i2c_last_n = n;
    memcpy(fake_i2c_last, d, n < sizeof fake_i2c_last ? n : sizeof fake_i2c_last);
    if (reg == 0x40U) {
        fake_i2c_data_bytes += n;
    } else if (reg == 0x00U) {
        fake_i2c_cmd_bytes += n;
    }
    return fake_i2c_result;
}

app_err_t bsp_i2c_probe(uint8_t addr7, uint32_t timeout_ms)
{
    (void)addr7;
    (void)timeout_ms;
    return fake_i2c_result;
}

app_err_t bsp_i2c_recover(void)
{
    fake_i2c_recovers++;
    return APP_OK;
}

uint32_t bsp_i2c_error_count(void)
{
    return 0;
}
