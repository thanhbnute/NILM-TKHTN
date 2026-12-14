/* proto.c — Đóng khung và bộ đọc khung nhị phân UART theo từng byte */
#include "proto.h"

#include "crc16.h"

void proto_make_header(uint8_t hdr[PROTO_HDR_LEN], uint8_t type, uint16_t len, uint16_t seq)
{
    hdr[0] = (uint8_t)PROTO_SYNC0;
    hdr[1] = (uint8_t)PROTO_SYNC1;
    hdr[2] = type;
    hdr[3] = (uint8_t)(len & 0xFFU);
    hdr[4] = (uint8_t)(len >> 8);
    hdr[5] = (uint8_t)(seq & 0xFFU);
    hdr[6] = (uint8_t)(seq >> 8);
}

uint16_t proto_crc(const uint8_t hdr[PROTO_HDR_LEN], const uint8_t *p, uint16_t len)
{
    uint16_t crc = crc16_modbus(&hdr[2], (uint16_t)(PROTO_HDR_LEN - 2U));
    if (len != 0U) {
        crc = crc16_modbus_update(crc, p, len);
    }
    return crc;
}

uint8_t *proto_put_le(uint8_t *p, uint64_t v, uint8_t n)
{
    for (uint8_t k = 0; k < n; k++) {
        p[k] = (uint8_t)(v >> (8U * k));
    }
    return p + n;
}

void proto_rx_reset(proto_rx_t *rx)
{
    rx->pos = 0;
}

bool proto_rx_active(const proto_rx_t *rx)
{
    return rx->pos != 0U;
}

proto_rx_result_t proto_rx_push(proto_rx_t *rx, uint8_t b)
{
    uint16_t pos = rx->pos;
    if (pos == 0U) {
        if (b != PROTO_SYNC0) {
            return PROTO_RX_IDLE;
        }
        rx->hdr[0] = b;
        rx->pos = 1;
        return PROTO_RX_MORE;
    }
    if (pos == 1U) {
        if (b == PROTO_SYNC1) {
            rx->hdr[1] = b;
            rx->pos = 2;
            return PROTO_RX_MORE;
        }
        if (b == PROTO_SYNC0) {
            return PROTO_RX_MORE;          /* A5 A5 …: byte A5 sau có thể là đầu khung thật */
        }
        rx->pos = 0;
        return PROTO_RX_IDLE;
    }
    if (pos < PROTO_HDR_LEN) {
        rx->hdr[pos] = b;
        rx->pos = (uint16_t)(pos + 1U);
        if (rx->pos == 5U) {               /* đủ 2 byte len: kiểm ngay, không chờ hết khung */
            rx->len = (uint16_t)((uint16_t)rx->hdr[3] | (uint16_t)((uint16_t)rx->hdr[4] << 8));
            if (rx->len > PROTO_MAX_PAYLOAD) {
                rx->pos = 0;
                return PROTO_RX_ERR_LEN;
            }
        }
        return PROTO_RX_MORE;
    }
    uint16_t k = (uint16_t)(pos - PROTO_HDR_LEN);
    if (k < rx->len) {
        rx->payload[k] = b;
        rx->pos = (uint16_t)(pos + 1U);
        return PROTO_RX_MORE;
    }
    if (k == rx->len) {
        rx->crc_rx = b;
        rx->pos = (uint16_t)(pos + 1U);
        return PROTO_RX_MORE;
    }
    rx->crc_rx = (uint16_t)(rx->crc_rx | (uint16_t)((uint16_t)b << 8));
    rx->pos = 0;
    if (proto_crc(rx->hdr, rx->payload, rx->len) != rx->crc_rx) {
        return PROTO_RX_ERR_CRC;
    }
    rx->type = rx->hdr[2];
    rx->seq = (uint16_t)((uint16_t)rx->hdr[5] | (uint16_t)((uint16_t)rx->hdr[6] << 8));
    return PROTO_RX_FRAME;
}
