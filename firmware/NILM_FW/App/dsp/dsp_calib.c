/* dsp_calib.c — Hệ số hiệu chuẩn, đổi đơn vị; phép chia nguyên làm tròn về 0 (giống cdiv() trong dsp_ref.py) */
#include "dsp_calib.h"

void dsp_calib_default(dsp_calib_t *c)
{
    c->kv_uV = DSP_CALIB_KV_DEFAULT;
    c->ki_uA = DSP_CALIB_KI_DEFAULT;
    c->phase_k_q14 = DSP_CALIB_K_DEFAULT;
    c->reserved = 0;
}

app_err_t dsp_calib_check(const dsp_calib_t *c)
{
    int32_t ki_abs = (c->ki_uA < 0) ? -c->ki_uA : c->ki_uA;
    if (c->kv_uV < DSP_CALIB_KV_MIN || c->kv_uV > DSP_CALIB_KV_MAX) {
        return APP_ERR_RANGE;
    }
    if (ki_abs < DSP_CALIB_KI_MIN || ki_abs > DSP_CALIB_KI_MAX) {
        return APP_ERR_RANGE;
    }
    if (c->phase_k_q14 < 0) {
        return APP_ERR_RANGE;
    }
    return APP_OK;
}

/* Giới hạn về dải int32 / uint16 (số đo vượt dải chỉ xảy ra khi hệ số sai) */
static int32_t sat_i32(int64_t x)
{
    if (x > INT32_MAX) {
        return INT32_MAX;
    }
    if (x < INT32_MIN) {
        return INT32_MIN;
    }
    return (int32_t)x;
}

static uint16_t sat_u16(int64_t x)
{
    if (x > (int64_t)UINT16_MAX) {
        return UINT16_MAX;
    }
    if (x < 0) {
        return 0;
    }
    return (uint16_t)x;
}

void dsp_calib_apply(const dsp_frame_out_t *o, const dsp_calib_t *c, uint32_t t_ms, uint16_t seq, MeasFrame *m)
{
    const int64_t ki_abs = (c->ki_uA < 0) ? -(int64_t)c->ki_uA : (int64_t)c->ki_uA;
    /* rms_q4 × k µV / 16 → µV; / 1000 → mV */
    m->v_mV = sat_i32((int64_t)o->v_rms_q4 * c->kv_uV / 16000);
    m->i_mA = sat_i32((int64_t)o->i_rms_q4 * ki_abs / 16000);
    /* p_q8 = LSB²·256; W = LSB²·kv·ki·1e-12; 0,1 W = p_q8·(kv·ki/1000) / 25.600.000.000 */
    const int64_t kvki = (int64_t)c->kv_uV * c->ki_uA / 1000;
    m->p_dW = sat_i32(o->p_q8 * kvki / 25600000000LL);
    m->q_dvar = sat_i32(o->q_q8 * kvki / 25600000000LL);
    /* PF = |P| / (Vrms·Irms) tính trên LSB (không phụ thuộc hệ số) */
    uint16_t pf = 0;
    if (o->i_rms_q4 >= (uint32_t)MEAS_I_MIN_Q4 && o->v_rms_q4 != 0U) {
        int64_t s_q8 = (int64_t)o->v_rms_q4 * (int64_t)o->i_rms_q4;
        int64_t p_abs = (o->p_q8 < 0) ? -o->p_q8 : o->p_q8;
        int64_t x = p_abs * 1000 / s_q8;
        pf = (uint16_t)((x > 1000) ? 1000 : x);
    }
    m->pf_x1000 = pf;
    m->f_cHz = o->f_cHz;
    m->h3_mA = sat_u16((int64_t)o->h3_q4 * ki_abs / 16000);
    m->h5_mA = sat_u16((int64_t)o->h5_q4 * ki_abs / 16000);
    m->t_ms = t_ms;
    m->seq = seq;
    m->src = (uint8_t)MEAS_SRC_ADC;
    uint8_t fl = 0;
    if (o->settled) {
        fl |= (uint8_t)MEAS_FLAG_VALID;
    }
    if (o->clipped) {
        fl |= (uint8_t)MEAS_FLAG_CLIPPED;
    }
    if (o->f_cHz == 0U) {
        fl |= (uint8_t)MEAS_FLAG_VLOSS;
    }
    m->flags = fl;
}
