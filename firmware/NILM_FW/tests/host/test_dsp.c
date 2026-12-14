/* test_dsp.c — Test vật lý cho App/dsp: tín hiệu tổng hợp bằng double (chỉ trên PC), so với giá trị đúng. */
#include <math.h>
#include <string.h>

#include "app_config.h"
#include "dsp_calib.h"
#include "dsp_frame.h"
#include "dsp_freq.h"
#include "dsp_goertzel.h"
#include "dsp_isqrt.h"
#include "dsp_offset.h"
#include "dsp_power.h"
#include "meas_frame.h"
#include "tcheck.h"

#define PI 3.14159265358979323846
#define N  MEAS_N_PER_FRAME

typedef struct {
    double f_hz;
    double v_rms_V, v_mid_lsb, v_ph_deg;           /* áp lưới, offset ADC, pha */
    double i_rms_A, i_mid_lsb, i_ph_deg;           /* dòng tải */
    double h3, h5;                                 /* hài dòng, tỉ lệ so với cơ bản */
    double v_lsb_per_V, i_lsb_per_A;               /* độ lợi mạch đo */
    uint32_t t;                                    /* số mẫu đã tạo */
} synth_t;

static uint16_t clamp_lsb(double x)
{
    long r = lround(x);
    if (r < 0) {
        r = 0;
    }
    if (r > 4095) {
        r = 4095;
    }
    return (uint16_t)r;
}

static void synth_frame(synth_t *s, uint32_t pairs[N])
{
    for (uint32_t k = 0; k < N; k++) {
        double w = 2.0 * PI * s->f_hz * (double)s->t / (double)MEAS_FS_HZ;
        double va = s->v_rms_V * sqrt(2.0) * s->v_lsb_per_V;
        double ia = s->i_rms_A * sqrt(2.0) * s->i_lsb_per_A;
        double v = s->v_mid_lsb + va * sin(w + s->v_ph_deg * PI / 180.0);
        double i = s->i_mid_lsb + ia * (sin(w + s->i_ph_deg * PI / 180.0) + s->h3 * sin(3.0 * w + 0.7) +
                                        s->h5 * sin(5.0 * w - 1.1));
        pairs[k] = (uint32_t)clamp_lsb(v) | ((uint32_t)clamp_lsb(i) << 16);
        s->t++;
    }
}

/* Mạch danh định theo dsp_calib_default: 1 LSB áp = kv µV, 1 LSB dòng = ki µA */
static synth_t synth_default(double v_rms, double i_rms, double i_ph_deg)
{
    dsp_calib_t c;
    dsp_calib_default(&c);
    synth_t s;
    memset(&s, 0, sizeof s);
    s.f_hz = 50.0;
    s.v_rms_V = v_rms;
    s.v_mid_lsb = 1871.0;    /* ADC_V một chiều 1,508 V (docs/00) */
    s.i_rms_A = i_rms;
    s.i_mid_lsb = 2048.0;
    s.i_ph_deg = i_ph_deg;
    s.v_lsb_per_V = 1.0e6 / (double)c.kv_uV;
    s.i_lsb_per_A = 1.0e6 / (double)c.ki_uA;
    return s;
}

/* Chạy nf khung, trả khung cuối (đã đổi đơn vị theo hiệu chuẩn c) */
static void run(synth_t *s, const dsp_calib_t *c, uint32_t nf, dsp_frame_out_t *o, MeasFrame *m)
{
    dsp_frame_state_t st;
    dsp_frame_init(&st);
    uint32_t pairs[N];
    for (uint32_t k = 0; k < nf; k++) {
        synth_frame(s, pairs);
        dsp_frame_process(&st, pairs, N, c->phase_k_q14, o);
        dsp_calib_apply(o, c, k * 20U, (uint16_t)k, m);
    }
}

static double rel(double a, double b)
{
    return fabs(a - b) / fabs(b);
}

/* ----------------------------------------------------------------- khối nhỏ */

TEST(dsp_isqrt_exact)
{
    CHECK_EQ(dsp_isqrt64(0), 0);
    CHECK_EQ(dsp_isqrt64(1), 1);
    CHECK_EQ(dsp_isqrt64(15), 3);
    CHECK_EQ(dsp_isqrt64(16), 4);
    CHECK_EQ(dsp_isqrt64(4294967295ULL), 65535);
    CHECK_EQ(dsp_isqrt64(18446744073709551615ULL), 4294967295U);
    CHECK_EQ(dsp_isqrt64(1000000000000ULL), 1000000);
    CHECK_EQ(dsp_isqrt64(999999999999ULL), 999999);
}

TEST(dsp_offset_first_frame_then_iir)
{
    dsp_offset_t o;
    dsp_offset_init(&o, 2048);
    CHECK_EQ(dsp_offset_q4(&o), 2048 * 16);
    dsp_offset_update(&o, 1871U * 64U, 64, 4);           /* khung đầu: gán thẳng */
    CHECK_EQ(dsp_offset_q4(&o), 1871 * 16);
    dsp_offset_update(&o, 1887U * 64U, 64, 4);           /* lệch 16 LSB → đi 1/16 = 1 LSB */
    CHECK_EQ(dsp_offset_q4(&o), 1872 * 16);
}

TEST(dsp_phase_interp_endpoints)
{
    /* k Q14: 0 = trễ 1 mẫu, 16384 = giữ nguyên, > 16384 = ngoại suy (làm sớm áp) */
    CHECK_EQ(dsp_power_phase_interp(100, 300, 0), 100);
    CHECK_EQ(dsp_power_phase_interp(100, 300, 8192), 200);
    CHECK_EQ(dsp_power_phase_interp(100, 300, 16384), 300);
    CHECK_EQ(dsp_power_phase_interp(100, 300, 24576), 400);
    CHECK_EQ(dsp_power_phase_interp(-65520, 65520, 32767), 196552);  /* ngoại suy ~2 ở toàn thang: không tràn */
}

TEST(dsp_goertzel_bin3)
{
    dsp_goertzel_t g;
    dsp_goertzel_init(&g, DSP_GOERTZEL_K3_Q14);
    for (uint32_t k = 0; k < N; k++) {
        double x = 1600.0 * sin(2.0 * PI * 3.0 * (double)k / (double)N + 0.3);   /* biên độ 100 LSB, Q4 */
        dsp_goertzel_push(&g, (int32_t)lround(x));
    }
    /* RMS Q4 = sqrt(2·|X|²)/N = 1600/√2 = 1131 */
    uint32_t rms = dsp_isqrt64(2U * dsp_goertzel_mag2(&g)) / N;
    CHECK_NEAR(rms, 1131.4, 12.0);
}

/* ----------------------------------------------------------------- vật lý */

TEST(dsp_230V_5A_pf08)
{
    dsp_calib_t c;
    dsp_calib_default(&c);
    synth_t s = synth_default(230.0, 5.0, -36.8699);   /* PF 0,8 trễ */
    s.v_ph_deg = 0.0;
    c.phase_k_q14 = 16384;                             /* không có lệch pha mạch: tắt bù */
    dsp_frame_out_t o;
    MeasFrame m;
    run(&s, &c, 20, &o, &m);
    CHECK(rel(m.v_mV, 230000.0) < 0.005);
    CHECK(rel(m.i_mA, 5000.0) < 0.005);
    CHECK(rel(m.p_dW, 9200.0) < 0.01);                 /* 230·5·0,8 = 920 W */
    CHECK(rel(m.q_dvar, 6900.0) < 0.01);               /* 230·5·0,6 = 690 var, trễ → dương */
    CHECK_NEAR(m.pf_x1000, 800, 10);
    CHECK_NEAR(m.f_cHz, 5000, 5);
    CHECK((m.flags & MEAS_FLAG_VALID) != 0U);
    CHECK((m.flags & (MEAS_FLAG_CLIPPED | MEAS_FLAG_VLOSS)) == 0U);
    CHECK_EQ(m.src, MEAS_SRC_ADC);
    CHECK_EQ(m.seq, 19);
    CHECK_NEAR(o.off_v_q4, 1871 * 16, 16);
    CHECK(o.settled);
}

TEST(dsp_harmonics_h3_h5)
{
    dsp_calib_t c;
    dsp_calib_default(&c);
    synth_t s = synth_default(230.0, 5.0, 0.0);
    s.h3 = 0.10;
    s.h5 = 0.05;
    dsp_frame_out_t o;
    MeasFrame m;
    run(&s, &c, 10, &o, &m);
    CHECK(rel(m.h3_mA, 500.0) < 0.05);
    CHECK(rel(m.h5_mA, 250.0) < 0.05);
}

TEST(dsp_freq_49_5_and_50_5)
{
    dsp_calib_t c;
    dsp_calib_default(&c);
    dsp_frame_out_t o;
    MeasFrame m;
    synth_t s = synth_default(230.0, 1.0, 0.0);
    s.f_hz = 49.5;
    run(&s, &c, 30, &o, &m);
    CHECK_NEAR(m.f_cHz, 4950, 5);
    s = synth_default(230.0, 1.0, 0.0);
    s.f_hz = 50.5;
    run(&s, &c, 30, &o, &m);
    CHECK_NEAR(m.f_cHz, 5050, 5);
}

TEST(dsp_no_current_and_channel_order)
{
    dsp_calib_t c;
    dsp_calib_default(&c);
    dsp_frame_out_t o;
    MeasFrame m;
    synth_t s = synth_default(242.0, 0.0, 0.0);        /* áp cao, không tải */
    c.phase_k_q14 = 16384;                             /* không dịch pha: thử riêng chuỗi đo áp (biên độ ×1) */
    run(&s, &c, 10, &o, &m);
    CHECK(m.i_mA < 20);
    CHECK_EQ(m.pf_x1000, 0);
    CHECK(rel(m.v_mV, 242000.0) < 0.005);
    /* đảo kênh: biên độ V (1200 LSB) khác hẳn I (300 LSB) → bit 15:0 phải là V */
    s = synth_default(0.0, 0.0, 0.0);
    s.v_rms_V = 1200.0 / sqrt(2.0);
    s.v_lsb_per_V = 1.0;
    s.i_rms_A = 300.0 / sqrt(2.0);
    s.i_lsb_per_A = 1.0;
    run(&s, &c, 6, &o, &m);
    CHECK_NEAR(o.v_rms_q4, 1200.0 / sqrt(2.0) * 16.0, 16.0);
    CHECK_NEAR(o.i_rms_q4, 300.0 / sqrt(2.0) * 16.0, 16.0);
    CHECK(o.v_max_lsb > 1871 + 1150 && o.i_max_lsb < 2048 + 350);
}

TEST(dsp_voltage_loss_sets_vloss)
{
    dsp_calib_t c;
    dsp_calib_default(&c);
    dsp_frame_state_t st;
    dsp_frame_init(&st);
    synth_t s = synth_default(230.0, 2.0, 0.0);
    uint32_t pairs[N];
    dsp_frame_out_t o;
    MeasFrame m;
    for (uint32_t k = 0; k < 10; k++) {
        synth_frame(&s, pairs);
        dsp_frame_process(&st, pairs, N, c.phase_k_q14, &o);
    }
    CHECK_NEAR(o.f_cHz, 5000, 5);
    s.v_rms_V = 0.0;                                   /* mất áp */
    uint32_t lost_at = 0;
    for (uint32_t k = 1; k <= 8; k++) {
        synth_frame(&s, pairs);
        dsp_frame_process(&st, pairs, N, c.phase_k_q14, &o);
        dsp_calib_apply(&o, &c, 0, 0, &m);
        if (lost_at == 0U && o.f_cHz == 0U) {
            lost_at = k;
            CHECK((m.flags & MEAS_FLAG_VLOSS) != 0U);
        }
    }
    CHECK(lost_at >= 1U && lost_at <= 6U);
    CHECK_EQ(o.f_cHz, 0);                              /* không giữ tần số cũ */
}

TEST(dsp_clipping_both_channels)
{
    dsp_calib_t c;
    dsp_calib_default(&c);
    dsp_frame_out_t o;
    MeasFrame m;
    synth_t s = synth_default(0.0, 0.0, 0.0);
    s.v_rms_V = 3000.0;                                /* đỉnh 4243 LSB: chạm cả 0 và 4095 */
    s.v_lsb_per_V = 1.0;
    s.i_rms_A = 3000.0;
    s.i_lsb_per_A = 1.0;
    run(&s, &c, 6, &o, &m);                            /* UBSan bẫy nếu tràn số có dấu */
    CHECK(o.clipped);
    CHECK((m.flags & MEAS_FLAG_CLIPPED) != 0U);
    CHECK(o.p_q8 > 0);
    CHECK(m.p_dW > 0);
    CHECK_EQ(o.v_min_lsb, 0);
    CHECK_EQ(o.i_max_lsb, 4095);
    s.i_ph_deg = 180.0;                                /* ngược pha → P âm */
    run(&s, &c, 6, &o, &m);
    CHECK(o.p_q8 < 0);
    CHECK(m.p_dW < 0);
}

TEST(dsp_phasecal_3_3_deg)
{
    dsp_calib_t c;
    dsp_calib_default(&c);
    dsp_frame_out_t o;
    MeasFrame m;
    /* tải PF 0,5 trễ; mạch làm V sớm thêm 3,3° (biến áp T1) */
    synth_t s = synth_default(230.0, 5.0, -60.0);
    s.v_ph_deg = 3.3;
    c.phase_k_q14 = 6769;                              /* trễ áp 0,587 mẫu */
    run(&s, &c, 20, &o, &m);
    CHECK(rel(m.p_dW, 5750.0) < 0.005);               /* 230·5·0,5 = 575 W */
    s = synth_default(230.0, 5.0, -60.0);
    s.v_ph_deg = 3.3;
    c.phase_k_q14 = 16384;                             /* không bù: sai hẳn (~10 %) */
    run(&s, &c, 20, &o, &m);
    CHECK(rel(m.p_dW, 5750.0) > 0.05);
}

/* Mạch thật (bình đun 6,3 A, 14/12/2026): áp trễ sau dòng 3,73° ở đầu vào ADC.
 * Ngoại suy k = 1,664 (27264 Q14) làm sớm áp 3,73° → tải thuần trở cho Q ≈ 0, P = V·I. */
TEST(dsp_phasecal_v_lags_3_7_deg)
{
    dsp_calib_t c;
    dsp_calib_default(&c);
    dsp_frame_out_t o;
    MeasFrame m;
    synth_t s = synth_default(230.0, 5.0, 0.0);        /* tải thuần trở */
    s.v_ph_deg = -3.73;
    c.phase_k_q14 = 27264;
    run(&s, &c, 20, &o, &m);
    /* 230·5 = 1150 W × 1,0054: ngoại suy k = 1,664 tăng biên độ áp |k + (1−k)·e^(−jω)| = 1,0054 (kv hiệu chuẩn bù) */
    CHECK(rel(m.p_dW, 11562.0) < 0.003);
    CHECK(m.pf_x1000 >= 999);
    CHECK(m.q_dvar > -25 && m.q_dvar < 25);            /* |Q| < 2,5 var (< 0,13°) */
    s = synth_default(230.0, 5.0, 0.0);
    s.v_ph_deg = -3.73;
    c.phase_k_q14 = 16384;                             /* không bù: Q ≈ −P·tan 3,73° ≈ −75 var */
    run(&s, &c, 20, &o, &m);
    CHECK(m.q_dvar < -600);
    CHECK_EQ(DSP_CALIB_K_DEFAULT, 27264);              /* mặc định = giá trị đo trên mạch thật */
}

TEST(dsp_calib_check_ranges)
{
    dsp_calib_t c;
    dsp_calib_default(&c);
    CHECK_EQ(dsp_calib_check(&c), APP_OK);
    c.kv_uV = 0;
    CHECK_EQ(dsp_calib_check(&c), APP_ERR_RANGE);
    dsp_calib_default(&c);
    c.ki_uA = -8952;                                   /* CT lắp ngược: hợp lệ */
    CHECK_EQ(dsp_calib_check(&c), APP_OK);
    c.ki_uA = 15001;
    CHECK_EQ(dsp_calib_check(&c), APP_ERR_RANGE);
    dsp_calib_default(&c);
    c.phase_k_q14 = -1;
    CHECK_EQ(dsp_calib_check(&c), APP_ERR_RANGE);
}

TEST(dsp_calib_negative_ki_flips_p)
{
    dsp_calib_t c;
    dsp_calib_default(&c);
    synth_t s = synth_default(230.0, 5.0, 180.0);      /* CT lắp ngược */
    dsp_frame_out_t o;
    MeasFrame m;
    c.ki_uA = -c.ki_uA;
    run(&s, &c, 10, &o, &m);
    CHECK(rel(m.p_dW, 11500.0) < 0.01);
    CHECK(rel(m.i_mA, 5000.0) < 0.005);
}

TEST(dsp_pack_replay_offsets)
{
    dsp_frame_out_t o;
    memset(&o, 0, sizeof o);
    o.v_rms_q4 = 0x11223344U;
    o.p_q8 = (int64_t)0x0102030405060708LL;
    o.q_q8 = -2;
    o.f_cHz = 0xABCDU;
    o.off_i_q4 = -3;
    o.clipped = true;
    o.settled = true;
    MeasFrame m;
    memset(&m, 0, sizeof m);
    m.t_ms = 0xA1A2A3A4U;
    m.seq = 0x1234U;
    m.flags = 0x05U;
    uint8_t b[PROTO_REPLAY_OUT_LEN + 1U];
    memset(b, 0xEE, sizeof b);
    dsp_frame_pack_replay(&o, &m, b);
    CHECK_EQ(b[0], 0x44);                 /* v_rms_q4 @0 */
    CHECK_EQ(b[8], 0x08);                 /* p_q8 @8 */
    CHECK_EQ(b[15], 0x01);
    CHECK_EQ(b[16], 0xFE);                /* q_q8 @16 = -2 */
    CHECK_EQ(b[23], 0xFF);
    CHECK_EQ(b[32], 0xCD);                /* f_cHz @32 */
    CHECK_EQ(b[46], 0xFD);                /* off_i_q4 @46 = -3 */
    CHECK_EQ(b[50], 0x03);                /* cờ @50: clipped | settled << 1 */
    CHECK_EQ(b[51], 0x00);                /* đệm */
    CHECK_EQ(b[52], 0xA4);                /* MeasFrame.t_ms @52 */
    CHECK_EQ(b[80], 0x34);                /* MeasFrame.seq @52+28 */
    CHECK_EQ(b[83], 0x05);                /* MeasFrame.flags @52+31 */
    CHECK_EQ(b[84], 0xEE);                /* không ghi quá 84 B */
}
