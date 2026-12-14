/* test_vectors.c — So từng bit dsp_frame + dsp_calib (C) với python/dsp_ref.py qua build/host/dsp_vectors.txt.
 * Định dạng (mỗi dòng một bản ghi, số thập phân, trừ khung mẫu là hex):
 *   case <tên> <kv_uV> <ki_uA> <phase_k_q14>      → khởi tạo lại trạng thái
 *   f <64 từ DMA hex>                              → một khung mẫu
 *   o <v_rms_q4> <i_rms_q4> <p_q8> <q_q8> <h3_q4> <h5_q4> <f_cHz> <vmin> <vmax> <imin> <imax> <off_v_q4> <off_i_q4> <clipped> <settled>
 *   m <v_mV> <i_mA> <p_dW> <q_dvar> <pf_x1000> <f_cHz> <h3_mA> <h5_mA> <flags> */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "app_config.h"
#include "dsp_calib.h"
#include "dsp_frame.h"
#include "meas_frame.h"
#include "tcheck.h"

#define MAXF 32

static uint32_t parse_i64s(char *s, int64_t *out, uint32_t max)
{
    uint32_t n = 0;
    char *end;
    while (n < max) {
        long long v = strtoll(s, &end, 10);
        if (end == s) {
            break;
        }
        out[n++] = (int64_t)v;
        s = end;
    }
    return n;
}

TEST(dsp_vectors_bit_exact)
{
    FILE *fp = fopen("dsp_vectors.txt", "r");
    CHECK(fp != NULL);
    if (fp == NULL) {
        printf("  (thiếu build/host/dsp_vectors.txt: python/dsp_ref.py --vectors chưa chạy)\n");
        return;
    }
    static char line[2048];
    dsp_frame_state_t st;
    dsp_calib_t c;
    dsp_frame_out_t o;
    MeasFrame m;
    uint32_t pairs[MEAS_N_PER_FRAME];
    uint32_t frames = 0, cases = 0, bad = 0, lineno = 0;
    char name[64] = "";
    while (fgets(line, sizeof line, fp) != NULL) {
        lineno++;
        int64_t x[MAXF];
        if (line[0] == 'c') {
            long kv, ki, k;
            if (sscanf(line, "case %63s %ld %ld %ld", name, &kv, &ki, &k) != 4) {
                CHECK(0);
                break;
            }
            c.kv_uV = (int32_t)kv;
            c.ki_uA = (int32_t)ki;
            c.phase_k_q14 = (int16_t)k;
            c.reserved = 0;
            dsp_frame_init(&st);
            cases++;
        } else if (line[0] == 'f') {
            char *s = line + 1;
            for (uint32_t k = 0; k < MEAS_N_PER_FRAME; k++) {
                pairs[k] = (uint32_t)strtoul(s, &s, 16);
            }
            dsp_frame_process(&st, pairs, MEAS_N_PER_FRAME, c.phase_k_q14, &o);
            dsp_calib_apply(&o, &c, frames * 20U, (uint16_t)frames, &m);
            frames++;
        } else if (line[0] == 'o') {
            uint32_t n = parse_i64s(line + 1, x, MAXF);
            int64_t got[15] = {o.v_rms_q4, o.i_rms_q4, o.p_q8, o.q_q8, o.h3_q4, o.h5_q4, o.f_cHz,
                               o.v_min_lsb, o.v_max_lsb, o.i_min_lsb, o.i_max_lsb, o.off_v_q4, o.off_i_q4,
                               o.clipped ? 1 : 0, o.settled ? 1 : 0};
            CHECK_EQ(n, 15);
            for (uint32_t k = 0; k < 15U && k < n; k++) {
                if (got[k] != x[k]) {
                    if (bad < 8U) {
                        printf("  lệch: case %s dòng %u, trường o[%u]: C %lld, Python %lld\n", name, lineno, k,
                               (long long)got[k], (long long)x[k]);
                    }
                    bad++;
                }
            }
        } else if (line[0] == 'm') {
            uint32_t n = parse_i64s(line + 1, x, MAXF);
            int64_t got[9] = {m.v_mV, m.i_mA, m.p_dW, m.q_dvar, m.pf_x1000, m.f_cHz, m.h3_mA, m.h5_mA, m.flags};
            CHECK_EQ(n, 9);
            for (uint32_t k = 0; k < 9U && k < n; k++) {
                if (got[k] != x[k]) {
                    if (bad < 8U) {
                        printf("  lệch: case %s dòng %u, trường m[%u]: C %lld, Python %lld\n", name, lineno, k,
                               (long long)got[k], (long long)x[k]);
                    }
                    bad++;
                }
            }
        }
    }
    fclose(fp);
    printf("  vector: %u case, %u khung, %u trường lệch\n", cases, frames, bad);
    CHECK(cases >= 6U);
    CHECK(frames >= 60U);
    CHECK_EQ(bad, 0);
}
