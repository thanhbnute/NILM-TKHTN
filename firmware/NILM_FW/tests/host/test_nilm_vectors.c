/* test_nilm_vectors.c — So từng bit App/nilm (C) với python/nilm_ref.py qua build/host/nilm_vectors.txt
 * (sinh bởi python/nilm_eval.py vectors, host_test.py gọi trước khi biên dịch). Mỗi dòng một bản ghi:
 *   c <tên> <giá trị>                                hằng số Python ↔ hằng số C (bảng VEC_CONSTS dưới)
 *   g <tên>                                          nhóm khung mới: Decimator khởi tạo lại
 *   f <seq> <t_ms> <p_dW> <q_dvar> <h3_mA> <i_mA> <f_cHz> <flags>   một MeasFrame
 *   d <t_ms> <p> <q> <h3> <i>                        mẫu 10 Hz mong đợi, ngay sau dòng f sinh ra nó
 *   k, n, r, b, s, e                                  tập học, kết quả fit, Nilm (test ở các task sau) */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "app_config.h"
#include "app_err.h"
#include "meas_frame.h"
#include "nilm_core.h"
#include "nilm_dec.h"
#include "nilm_knn.h"
#include "nilm_train.h"
#include "tcheck.h"

#define VEC_FILE "nilm_vectors.txt"
#define VEC_MAXF 16U
#define VEC_SHOW 8U   /* in chi tiết tối đa 8 chỗ lệch mỗi test */

typedef struct {
    FILE *fp;
    uint32_t no;      /* số thứ tự dòng (từ 1) */
    char tag;         /* ký tự đầu dòng */
    char line[512];
} vec_t;

typedef struct {
    const char *name;
    int64_t val;
} vec_const_t;

/* Mở file vector; false (kèm lời nhắc) nếu thiếu */
static bool vec_open(vec_t *v)
{
    v->no = 0;
    v->tag = '\0';
    v->fp = fopen(VEC_FILE, "r");
    if (v->fp == NULL) {
        printf("  (thiếu build/host/" VEC_FILE ": python/nilm_eval.py vectors chưa chạy)\n");
        return false;
    }
    return true;
}

/* Dòng dữ liệu kế tiếp (bỏ dòng trống và dòng '#'); false khi hết file */
static bool vec_next(vec_t *v)
{
    while (fgets(v->line, sizeof v->line, v->fp) != NULL) {
        v->no++;
        char c = v->line[0];
        if (c == '#' || c == '\n' || c == '\r' || c == '\0') {
            continue;
        }
        v->tag = c;
        return true;
    }
    return false;
}

/* Đọc các số nguyên sau thẻ (tối đa max); trả số đã đọc */
static uint32_t vec_ints(const vec_t *v, int64_t *out, uint32_t max)
{
    const char *s = v->line + 1;
    char *end;
    uint32_t n = 0;
    while (n < max) {
        long long x = strtoll(s, &end, 10);
        if (end == s) {
            break;
        }
        out[n++] = (int64_t)x;
        s = end;
    }
    return n;
}

TEST(nilm_vec_consts)
{
    const vec_const_t tab[] = {
        {"DEC_N", NILM_DEC_N}, {"WIN_N", NILM_WIN_N}, {"EV_TRIG_DW", NILM_EV_TRIG_DW},
        {"EV_MIN_DW", NILM_EV_MIN_DW}, {"EV_STABLE_RANGE_DW", NILM_EV_STABLE_RANGE_DW},
        {"EV_TIMEOUT_N", NILM_EV_TIMEOUT_N}, {"EV_TRIG_H3", NILM_EV_TRIG_H3}, {"EV_MIN_H3", NILM_EV_MIN_H3},
        {"OFF_RES_H3", NILM_OFF_RES_H3}, {"BASE_DRIFT_DW", NILM_BASE_DRIFT_DW},
        {"BASE_DRIFT_H3", NILM_BASE_DRIFT_H3}, {"KNN_K", NILM_KNN_K}, {"Z_SCALE", NILM_Z_SCALE},
        {"REJECT_MULT", NILM_REJECT_MULT}, {"TRACK_N", NILM_TRACK_N}, {"SMPS_P_PER_H3", NILM_SMPS_P_PER_H3},
        {"Q_FCORR_K", NILM_Q_FCORR_K}, {"F_MIN_CHZ", NILM_F_MIN_CHZ}, {"F_MAX_CHZ", NILM_F_MAX_CHZ},
        {"FLAG_VALID", MEAS_FLAG_VALID}, {"FEAT_MAX", NILM_FEAT_MAX}, {"TRAIN_MAX", NILM_TRAIN_MAX},
        {"CLASS_MAX", NILM_CLASS_MAX}, {"NAME_LEN", NILM_NAME_LEN},
    };
    const size_t n_tab = sizeof tab / sizeof tab[0];
    bool seen[sizeof tab / sizeof tab[0]];
    memset(seen, 0, sizeof seen);
    vec_t v;
    CHECK(vec_open(&v));
    if (v.fp == NULL) {
        return;
    }
    uint32_t n_c = 0, bad = 0;
    while (vec_next(&v)) {
        if (v.tag != 'c') {
            continue;
        }
        char name[32];
        long long val;
        n_c++;
        if (sscanf(v.line, "c %31s %lld", name, &val) != 2) {
            printf("  dòng %u: hằng số sai dạng\n", v.no);
            bad++;
            continue;
        }
        size_t k = 0;
        while (k < n_tab && strcmp(tab[k].name, name) != 0) {
            k++;
        }
        if (k == n_tab) {
            printf("  dòng %u: hằng số %s không có trong bảng C\n", v.no, name);
            bad++;
        } else if (seen[k]) {
            printf("  dòng %u: hằng số %s lặp lại\n", v.no, name);
            bad++;
        } else {
            seen[k] = true;
            if (tab[k].val != (int64_t)val) {
                printf("  %s: C %lld, Python %lld\n", name, (long long)tab[k].val, val);
                bad++;
            }
        }
    }
    fclose(v.fp);
    CHECK_EQ(bad, 0);
    CHECK_EQ(n_c, n_tab);
    CHECK_EQ(n_tab, 24);
}

TEST(nilm_vec_dec)
{
    vec_t v;
    CHECK(vec_open(&v));
    if (v.fp == NULL) {
        return;
    }
    nilm_dec_t d;
    nilm_dec_init(&d);
    nilm_sample_t got = {0};
    bool pending = false;
    uint32_t n_f = 0, n_d = 0, bad = 0;
    int64_t x[VEC_MAXF];
    while (vec_next(&v)) {
        if (v.tag == 'd') {
            uint32_t n = vec_ints(&v, x, VEC_MAXF);
            n_d++;
            if (!pending || n != 5U) {
                if (bad < VEC_SHOW) {
                    printf("  dòng %u: thừa mẫu d (hoặc sai dạng)\n", v.no);
                }
                bad++;
                continue;
            }
            pending = false;
            const int64_t g[5] = {got.t_ms, got.p_dW, got.q_dvar, got.h3_mA, got.i_mA};
            for (uint32_t k = 0; k < 5U; k++) {
                if (g[k] != x[k]) {
                    if (bad < VEC_SHOW) {
                        printf("  dòng %u: d[%u] C %lld, Python %lld\n", v.no, k, (long long)g[k], (long long)x[k]);
                    }
                    bad++;
                }
            }
            continue;
        }
        if (pending) {
            if (bad < VEC_SHOW) {
                printf("  trước dòng %u: C ra mẫu, Python không\n", v.no);
            }
            bad++;
            pending = false;
        }
        if (v.tag == 'g') {
            nilm_dec_init(&d);
        } else if (v.tag == 'f') {
            if (vec_ints(&v, x, VEC_MAXF) != 8U) {
                printf("  dòng %u: khung sai dạng\n", v.no);
                bad++;
                continue;
            }
            MeasFrame m;
            memset(&m, 0, sizeof m);
            m.seq = (uint16_t)x[0];
            m.t_ms = (uint32_t)x[1];
            m.p_dW = (int32_t)x[2];
            m.q_dvar = (int32_t)x[3];
            m.h3_mA = (uint16_t)x[4];
            m.i_mA = (int32_t)x[5];
            m.f_cHz = (uint16_t)x[6];
            m.flags = (uint8_t)x[7];
            n_f++;
            pending = nilm_dec_push(&d, &m, &got);
        } else if (v.tag == 'b') {
            break;                                  /* phần Nilm: test_nilm_vectors của các task sau */
        }
    }
    if (pending) {
        bad++;
    }
    fclose(v.fp);
    printf("  decimator: %u khung, %u mẫu, %u lệch\n", n_f, n_d, bad);
    CHECK_EQ(bad, 0);
    CHECK(n_d > 2600U);
}

/* Dòng "k <dp> <dq> <dh3> <nhãn>" → thêm vào tập học; false (đã in lý do) nếu sai */
static bool vec_train_line(const vec_t *v, nilm_train_t *t)
{
    long long a, b, c;
    char name[16];
    if (sscanf(v->line, "k %lld %lld %lld %15s", &a, &b, &c, name) != 4) {
        printf("  dòng %u: mẫu học sai dạng\n", v->no);
        return false;
    }
    const int32_t f[3] = {(int32_t)a, (int32_t)b, (int32_t)c};
    if (nilm_train_add(t, name, f) != APP_OK) {
        printf("  dòng %u: nilm_train_add(%s) lỗi\n", v->no, name);
        return false;
    }
    return true;
}

TEST(nilm_vec_knn)
{
    vec_t v;
    CHECK(vec_open(&v));
    if (v.fp == NULL) {
        return;
    }
    nilm_train_t t;
    nilm_knn_t k;
    nilm_train_clear(&t);
    nilm_knn_fit(&k, &t);
    bool have_n = false;
    uint32_t n_k = 0, n_r = 0, bad = 0;
    int64_t x[VEC_MAXF];
    while (vec_next(&v)) {
        if (v.tag == 'k') {
            n_k++;
            if (!vec_train_line(&v, &t)) {
                bad++;
            }
        } else if (v.tag == 'n') {
            nilm_knn_fit(&k, &t);
            have_n = true;
            const uint32_t n = vec_ints(&v, x, VEC_MAXF);
            const int64_t g[10] = {k.mean[0], k.mean[1], k.mean[2], k.std[0], k.std[1], k.std[2], 1, 1, 1, k.reject};
            CHECK_EQ(n, 10);
            for (uint32_t i = 0; i < 10U && i < n; i++) {
                if (g[i] != x[i]) {
                    printf("  dòng %u: n[%u] C %lld, Python %lld\n", v.no, i, (long long)g[i], (long long)x[i]);
                    bad++;
                }
            }
        } else if (v.tag == 'r') {
            char name[16];
            long long val;
            n_r++;
            if (sscanf(v.line, "r %15s %lld", name, &val) != 2) {
                bad++;
                continue;
            }
            const int8_t c = nilm_train_find(&t, name);
            if (c < 0 || k.reject_of[c] != (int64_t)val) {
                printf("  dòng %u: reject_of %s: C %lld, Python %lld\n", v.no, name,
                       c < 0 ? -1LL : (long long)k.reject_of[c], val);
                bad++;
            }
        } else if (v.tag == 'g' || v.tag == 'b') {
            break;
        }
    }
    fclose(v.fp);
    printf("  knn: %u mẫu học, %u lớp, %u ngưỡng lớp, %u lệch\n", n_k, t.n_cls, n_r, bad);
    CHECK(have_n);
    CHECK(n_k >= 5U);
    CHECK_EQ(n_r, t.n_cls);
    CHECK_EQ(bad, 0);
}

/* Quyết định → "<t> bat|tat <tên>|- <dp> <dq> <dh3>" như _e_line của python/nilm_eval.py */
static void vec_fmt_decision(const nilm_decision_t *d, const nilm_train_t *t, char *out, size_t cap)
{
    const char *name = (d->cls >= 0 && (uint8_t)d->cls < t->n_cls) ? t->name[d->cls] : "-";
    snprintf(out, cap, "%lu %s %s %ld %ld %ld", (unsigned long)d->t_ms, d->act == NILM_ACT_ON ? "bat" : "tat", name,
             (long)d->dp_dW, (long)d->dq_dvar, (long)d->dh3_mA);
}

TEST(nilm_vec_core)
{
    vec_t v;
    CHECK(vec_open(&v));
    if (v.fp == NULL) {
        return;
    }
    static nilm_train_t t;
    static nilm_knn_t k;
    static nilm_core_t c;
    nilm_train_clear(&t);
    nilm_knn_fit(&k, &t);
    nilm_core_init(&c);
    char got[96] = "";
    bool pending = false, fitted = false;
    uint32_t n_b = 0, n_s = 0, n_e = 0, bad = 0;
    int64_t x[VEC_MAXF];
    while (vec_next(&v)) {
        if (v.tag == 'e') {
            n_e++;
            v.line[strcspn(v.line, "\r\n")] = '\0';
            const char *want = v.line + 2;
            if (!pending) {
                if (bad < 5U) {
                    printf("  dòng %u: Python ra \"%s\", C không ra gì\n", v.no, want);
                }
                bad++;
            } else if (strcmp(got, want) != 0) {
                if (bad < 5U) {
                    printf("  dòng %u: Python \"%s\", C \"%s\"\n", v.no, want, got);
                }
                bad++;
            }
            pending = false;
            continue;
        }
        if (pending) {
            if (bad < 5U) {
                printf("  trước dòng %u: C ra \"%s\", Python không\n", v.no, got);
            }
            bad++;
            pending = false;
        }
        if (v.tag == 'k') {
            if (!vec_train_line(&v, &t)) {
                bad++;
            }
        } else if (v.tag == 'b') {
            if (!fitted) {
                nilm_knn_fit(&k, &t);
                fitted = true;
            }
            nilm_core_init(&c);
            n_b++;
        } else if (v.tag == 's') {
            if (vec_ints(&v, x, VEC_MAXF) != 5U) {
                bad++;
                continue;
            }
            const nilm_sample_t s = {(uint32_t)x[0], (int32_t)x[1], (int32_t)x[2], (int32_t)x[3], (int32_t)x[4]};
            nilm_decision_t d;
            n_s++;
            if (nilm_core_push(&c, &k, &t, &s, &d)) {
                vec_fmt_decision(&d, &t, got, sizeof got);
                pending = true;
            }
        }
    }
    if (pending) {
        bad++;
    }
    fclose(v.fp);
    printf("  nilm: %u phiên, %u mẫu, %u quyết định, %u lệch\n", n_b, n_s, n_e, bad);
    CHECK(n_b >= 1U);
    CHECK(n_e > 100U);
    CHECK_EQ(bad, 0);
}
