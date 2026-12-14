/* crc16.h — CRC-16/MODBUS (đa thức 0xA001 đảo, giá trị đầu 0xFFFF)
 * Lớp      : common
 * Vào/Ra   : dãy byte → CRC 16 bit (gửi đi byte thấp trước)
 * Gọi từ   : proto (khung UART), nv_record (bản ghi flash), dev_pzem (Modbus-RTU)
 * Dùng chung: không có trạng thái; gọi được từ mọi task
 * Lỗi      : không
 * Hằng số  : CRC16_INIT
 * Cách thử : test_common.c: "123456789" → 0x4B37 */
#ifndef CRC16_H
#define CRC16_H

#include <stdint.h>

#define CRC16_INIT 0xFFFFU

/* CRC của n byte, bắt đầu từ CRC16_INIT */
uint16_t crc16_modbus(const uint8_t *d, uint16_t n);

/* Cộng tiếp n byte vào CRC đang tính (dùng khi dữ liệu nằm ở nhiều chỗ) */
uint16_t crc16_modbus_update(uint16_t crc, const uint8_t *d, uint16_t n);

#endif
