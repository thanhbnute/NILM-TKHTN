/* dsp_frame.c — Một vòng lặp qua các mẫu của khung; thứ tự phép tính phải giống python/dsp_ref.py */
#include "dsp_frame.h"

#include "app_assert.h"
#include "dsp_goertzel.h"
#include "dsp_isqrt.h"
#include "dsp_power.h"

void dsp_frame_init(dsp_frame_state_t *s)
{
    dsp_offset_init(&s->off_v, MEAS_ADC_MID_LSB);
    dsp_offset_init(&s->off_i, MEAS_ADC_MID_LSB);
    dsp_freq_init(&s->freq);
    s->v_prev_q4 = 0;
    for (uint32_t k = 0; k < MEAS_Q_DELAY_SAMPLES; k++) {
        s->dly[k] = 0;
    }
    s->dly_pos = 0;
    s->frames = 0;
}

/* RMS Q4 của hài từ |X|² của Goertzel: √(2·|X|²) / n */
static uint32_t harmonic_rms_q4(const dsp_goertzel_t *g, uint16_t n)
{
    return dsp_isqrt64(2U * dsp_goertzel_mag2(g)) / n;
}

void dsp_frame_process(dsp_frame_state_t *s, const uint32_t *pairs, uint16_t n, int16_t phase_k_q14,
                       dsp_frame_out_t *o)
{
    APP_ASSERT(n > 0U && n <= MEAS_N_PER_FRAME);
    const int32_t off_v = dsp_offset_q4(&s->off_v);
    const int32_t off_i = dsp_offset_q4(&s->off_i);
    dsp_power_acc_t acc;
    dsp_goertzel_t g3;
    dsp_goertzel_t g5;
    dsp_power_reset(&acc);
    dsp_goertzel_init(&g3, DSP_GOERTZEL_K3_Q14);
    dsp_goertzel_init(&g5, DSP_GOERTZEL_K5_Q14);
    uint32_t sum_v = 0;
    uint32_t sum_i = 0;
    uint16_t v_min = UINT16_MAX;
    uint16_t v_max = 0;
    uint16_t i_min = UINT16_MAX;
    uint16_t i_max = 0;

    for (uint16_t k = 0; k < n; k++) {
        uint16_t v_raw = (uint16_t)(pairs[k] & 0x0FFFU);
        uint16_t i_raw = (uint16_t)((pairs[k] >> 16) & 0x0FFFU);
        sum_v += v_raw;
        sum_i += i_raw;
        v_min = (v_raw < v_min) ? v_raw : v_min;
        v_max = (v_raw > v_max) ? v_raw : v_max;
        i_min = (i_raw < i_min) ? i_raw : i_min;
        i_max = (i_raw > i_max) ? i_raw : i_max;

        int32_t v = (int32_t)v_raw * 16 - off_v;
        int32_t i = (int32_t)i_raw * 16 - off_i;
        int32_t v_c = dsp_power_phase_interp(s->v_prev_q4, v, phase_k_q14);
        s->v_prev_q4 = v;
        int32_t v_q = s->dly[s->dly_pos];          /* áp đã bù pha của 16 mẫu trước = trễ 90° ở 50 Hz */
        s->dly[s->dly_pos] = v_c;
        s->dly_pos = (uint8_t)((s->dly_pos + 1U) % MEAS_Q_DELAY_SAMPLES);

        dsp_power_push(&acc, v_c, i, v_q);
        if (s->off_v.primed) {
            /* khung đầu dùng offset danh định (lệch tới ~180 LSB): điểm cắt lệch → chu kỳ đầu sai */
            dsp_freq_push(&s->freq, v, MEAS_FREQ_HYST_Q4);
        }
        dsp_goertzel_push(&g3, i);
        dsp_goertzel_push(&g5, i);
    }

    dsp_power_res_t r;
    dsp_power_result(&acc, &r);
    o->v_rms_q4 = r.v_rms_q4;
    o->i_rms_q4 = r.i_rms_q4;
    o->p_q8 = r.p_q8;
    o->q_q8 = r.q_q8;
    o->h3_q4 = harmonic_rms_q4(&g3, n);
    o->h5_q4 = harmonic_rms_q4(&g5, n);
    o->f_cHz = dsp_freq_cHz(&s->freq, MEAS_FS_HZ);
    o->v_min_lsb = v_min;
    o->v_max_lsb = v_max;
    o->i_min_lsb = i_min;
    o->i_max_lsb = i_max;
    o->off_v_q4 = off_v;
    o->off_i_q4 = off_i;
    const uint16_t lo = (uint16_t)MEAS_CLIP_MARGIN_LSB;
    const uint16_t hi = (uint16_t)(MEAS_ADC_MAX_LSB - MEAS_CLIP_MARGIN_LSB);
    o->clipped = (v_min <= lo) || (i_min <= lo) || (v_max >= hi) || (i_max >= hi);

    dsp_offset_update(&s->off_v, sum_v, n, MEAS_OFFSET_SHIFT);
    dsp_offset_update(&s->off_i, sum_i, n, MEAS_OFFSET_SHIFT);
    if (s->frames < UINT32_MAX) {
        s->frames++;
    }
    o->settled = s->frames > MEAS_SETTLE_FRAMES;
}

void dsp_frame_pack_replay(const dsp_frame_out_t *o, const MeasFrame *m, uint8_t out[PROTO_REPLAY_OUT_LEN])
{
    uint8_t *p = out;
    p = proto_put_le(p, o->v_rms_q4, 4);
    p = proto_put_le(p, o->i_rms_q4, 4);
    p = proto_put_le(p, (uint64_t)o->p_q8, 8);
    p = proto_put_le(p, (uint64_t)o->q_q8, 8);
    p = proto_put_le(p, o->h3_q4, 4);
    p = proto_put_le(p, o->h5_q4, 4);
    p = proto_put_le(p, o->f_cHz, 2);
    p = proto_put_le(p, o->v_min_lsb, 2);
    p = proto_put_le(p, o->v_max_lsb, 2);
    p = proto_put_le(p, o->i_min_lsb, 2);
    p = proto_put_le(p, o->i_max_lsb, 2);
    p = proto_put_le(p, (uint32_t)o->off_v_q4, 4);
    p = proto_put_le(p, (uint32_t)o->off_i_q4, 4);
    p = proto_put_le(p, (o->clipped ? 1U : 0U) | (o->settled ? 2U : 0U), 1);
    p = proto_put_le(p, 0U, 1);
    p = proto_put_le(p, m->t_ms, 4);
    p = proto_put_le(p, (uint32_t)m->v_mV, 4);
    p = proto_put_le(p, (uint32_t)m->i_mA, 4);
    p = proto_put_le(p, (uint32_t)m->p_dW, 4);
    p = proto_put_le(p, (uint32_t)m->q_dvar, 4);
    p = proto_put_le(p, m->pf_x1000, 2);
    p = proto_put_le(p, m->f_cHz, 2);
    p = proto_put_le(p, m->h3_mA, 2);
    p = proto_put_le(p, m->h5_mA, 2);
    p = proto_put_le(p, m->seq, 2);
    p = proto_put_le(p, m->src, 1);
    p = proto_put_le(p, m->flags, 1);
    APP_ASSERT(p == &out[PROTO_REPLAY_OUT_LEN]);
}
