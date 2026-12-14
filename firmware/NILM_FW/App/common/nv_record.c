/* nv_record.c — Đóng gói và kiểm tra bản ghi flash */
#include "nv_record.h"

#include <stdbool.h>
#include <string.h>

#include "crc16.h"

uint16_t nv_record_size(uint8_t len)
{
    uint16_t padded = (uint16_t)(((uint16_t)len + 1U) & (uint16_t)~1U);
    return (uint16_t)(NV_RECORD_HDR_LEN + padded + NV_RECORD_CRC_LEN);
}

app_err_t nv_record_pack(uint8_t *out, uint16_t cap, uint8_t type, uint32_t seq, const void *payload, uint8_t len)
{
    uint16_t size = nv_record_size(len);
    if (cap < size) {
        return APP_ERR_PARAM;
    }
    out[0] = (uint8_t)(NV_RECORD_MAGIC & 0xFFU);
    out[1] = (uint8_t)(NV_RECORD_MAGIC >> 8);
    out[2] = type;
    out[3] = len;
    for (uint8_t k = 0; k < 4U; k++) {
        out[4U + k] = (uint8_t)(seq >> (8U * k));
    }
    uint16_t body_end = (uint16_t)(size - NV_RECORD_CRC_LEN);
    memcpy(&out[NV_RECORD_HDR_LEN], payload, len);
    for (uint16_t k = (uint16_t)(NV_RECORD_HDR_LEN + len); k < body_end; k++) {
        out[k] = NV_RECORD_PAD;
    }
    uint16_t crc = crc16_modbus(out, body_end);
    out[body_end] = (uint8_t)(crc & 0xFFU);
    out[body_end + 1U] = (uint8_t)(crc >> 8);
    return APP_OK;
}

static bool all_erased(const uint8_t *in, uint16_t n)
{
    for (uint16_t k = 0; k < n; k++) {
        if (in[k] != 0xFFU) {
            return false;
        }
    }
    return true;
}

app_err_t nv_record_unpack(const uint8_t *in, uint16_t avail, uint8_t type, void *payload, uint8_t len,
                           uint32_t *seq)
{
    uint16_t size = nv_record_size(len);
    if (avail < size) {
        return APP_ERR_PARAM;
    }
    if (all_erased(in, size)) {
        return APP_ERR_EMPTY;
    }
    uint16_t magic = (uint16_t)((uint16_t)in[0] | (uint16_t)((uint16_t)in[1] << 8));
    if (magic != NV_RECORD_MAGIC) {
        return APP_ERR_CRC;
    }
    if (in[2] != type || in[3] != len) {
        return APP_ERR_PARAM;
    }
    uint16_t body_end = (uint16_t)(size - NV_RECORD_CRC_LEN);
    uint16_t crc = (uint16_t)((uint16_t)in[body_end] | (uint16_t)((uint16_t)in[body_end + 1U] << 8));
    if (crc16_modbus(in, body_end) != crc) {
        return APP_ERR_CRC;
    }
    uint32_t s = 0;
    for (uint8_t k = 0; k < 4U; k++) {
        s |= (uint32_t)in[4U + k] << (8U * k);
    }
    *seq = s;
    memcpy(payload, &in[NV_RECORD_HDR_LEN], len);
    return APP_OK;
}
