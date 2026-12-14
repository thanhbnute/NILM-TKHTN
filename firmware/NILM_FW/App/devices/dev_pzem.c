/* dev_pzem.c — Gói Modbus-RTU PZEM-004T v3 (thanh ghi 16 bit big-endian; giá trị 32 bit = thấp rồi cao) */
#include "dev_pzem.h"

#include "crc16.h"

#define FN_READ_INPUT 0x04U
#define REG_COUNT     10U

uint16_t dev_pzem_build_read(uint8_t *out, uint16_t cap, uint8_t addr)
{
    if (cap < DEV_PZEM_REQ_LEN) {
        return 0;
    }
    out[0] = addr;
    out[1] = FN_READ_INPUT;
    out[2] = 0x00;   /* thanh ghi đầu 0x0000 */
    out[3] = 0x00;
    out[4] = 0x00;   /* số thanh ghi 10 */
    out[5] = REG_COUNT;
    uint16_t crc = crc16_modbus(out, 6);
    out[6] = (uint8_t)(crc & 0xFFU);
    out[7] = (uint8_t)(crc >> 8);
    return DEV_PZEM_REQ_LEN;
}

/* Thanh ghi thứ k (big-endian) trong phần dữ liệu bắt đầu ở in[3] */
static uint16_t reg16(const uint8_t *in, uint32_t k)
{
    return (uint16_t)(((uint16_t)in[3U + 2U * k] << 8) | in[4U + 2U * k]);
}

static uint32_t reg32(const uint8_t *in, uint32_t k_low)
{
    return (uint32_t)reg16(in, k_low) | ((uint32_t)reg16(in, k_low + 1U) << 16);
}

app_err_t dev_pzem_parse(const uint8_t *in, uint16_t n, uint8_t addr, dev_pzem_data_t *d)
{
    if (n != DEV_PZEM_REPLY_LEN) {
        return APP_ERR_PARAM;
    }
    uint16_t crc = (uint16_t)(in[23] | ((uint16_t)in[24] << 8));
    if (crc16_modbus(in, 23) != crc) {
        return APP_ERR_CRC;
    }
    if (in[0] != addr || in[1] != FN_READ_INPUT || in[2] != 2U * REG_COUNT) {
        return APP_ERR_STATE;
    }
    d->v_dV = reg16(in, 0);
    d->i_mA = reg32(in, 1);
    d->p_dW = reg32(in, 3);
    d->e_Wh = reg32(in, 5);
    d->f_dHz = reg16(in, 7);
    d->pf_x100 = reg16(in, 8);
    d->alarm = reg16(in, 9);
    return APP_OK;
}

void dev_pzem_to_frame(const dev_pzem_data_t *d, uint32_t t_ms, uint16_t seq, MeasFrame *m)
{
    m->t_ms = t_ms;
    m->v_mV = (int32_t)d->v_dV * 100;
    m->i_mA = (d->i_mA > (uint32_t)INT32_MAX) ? INT32_MAX : (int32_t)d->i_mA;
    m->p_dW = (d->p_dW > (uint32_t)INT32_MAX) ? INT32_MAX : (int32_t)d->p_dW;
    m->q_dvar = 0;
    m->pf_x1000 = (uint16_t)(d->pf_x100 * 10U);
    m->f_cHz = (uint16_t)(d->f_dHz * 10U);
    m->h3_mA = 0;
    m->h5_mA = 0;
    m->seq = seq;
    m->src = (uint8_t)MEAS_SRC_PZEM;
    m->flags = (uint8_t)MEAS_FLAG_VALID;
    if (d->v_dV == 0U) {
        m->flags |= (uint8_t)MEAS_FLAG_VLOSS;
    }
}
