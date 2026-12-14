/* crc16.c — CRC-16/MODBUS tính từng bit (không bảng, tiết kiệm 512 B flash) */
#include "crc16.h"

uint16_t crc16_modbus_update(uint16_t crc, const uint8_t *d, uint16_t n)
{
    for (uint16_t k = 0; k < n; k++) {
        crc ^= d[k];
        for (uint8_t b = 0; b < 8U; b++) {
            if ((crc & 1U) != 0U) {
                crc = (uint16_t)((crc >> 1) ^ 0xA001U);
            } else {
                crc = (uint16_t)(crc >> 1);
            }
        }
    }
    return crc;
}

uint16_t crc16_modbus(const uint8_t *d, uint16_t n)
{
    return crc16_modbus_update(CRC16_INIT, d, n);
}
