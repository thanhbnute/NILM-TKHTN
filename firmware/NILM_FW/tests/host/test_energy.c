/* test_energy.c — Test PC cho nilm_energy: mọi bước khớp từng bit với python/energy_ref.py (energy_vectors.txt). */
#include <string.h>

#include "app_config.h"
#include "app_err.h"
#include "meas_frame.h"
#include "nilm_core.h"
#include "nilm_energy.h"
#include "nilm_tariff.h"
#include "nilm_train.h"
#include "tcheck.h"
#include "tvec.h"

#define X_N 46U
#define MAX_SHOW 8U

static void dump(const nilm_energy_t *e, int64_t out[X_N])
{
    uint32_t k = 0;
    out[k++] = e->total.wh;
    out[k++] = e->total.frac;
    out[k++] = e->day.wh;
    out[k++] = e->day.frac;
    for (uint32_t i = 0; i < NILM_CLASS_MAX; i++) {
        out[k++] = e->cls[i].wh;
        out[k++] = e->cls[i].frac;
    }
    for (uint32_t i = 0; i < NILM_CLASS_MAX; i++) {
        out[k++] = e->n_on[i];
    }
    for (uint32_t i = 0; i < NILM_CLASS_MAX; i++) {
        out[k++] = e->p_cls_dW[i];
    }
    out[k++] = e->p_other_dW;
    out[k++] = e->running;
    out[k++] = e->yymm;
    out[k++] = e->dd;
    out[k++] = e->n_bind;
    out[k++] = e->bind_crc;
    out[k++] = e->pending ? 1 : 0;
    out[k++] = e->pend_s;
    out[k++] = e->has_t ? 1 : 0;
    out[k++] = e->last_t_ms;
}

static uint32_t g_bad;

static void mismatch(const tvec_t *v, const char *what, int64_t got, int64_t want)
{
    if (g_bad < MAX_SHOW) {
        printf("  dòng %u (%c): %s = %lld, mong %lld\n", (unsigned)v->no, v->tag, what, (long long)got,
               (long long)want);
    }
    g_bad++;
}

static void read_bytes(const tvec_t *v, uint8_t *b, uint32_t n, int64_t *extra)
{
    int64_t x[NILM_ENERGY_REC_LEN + 1U] = {0};
    uint32_t got = tvec_ints(v, x, n + (extra != NULL ? 1U : 0U));
    if (got != n + (extra != NULL ? 1U : 0U)) {
        mismatch(v, "so byte", got, n);
    }
    for (uint32_t i = 0; i < n; i++) {
        b[i] = (uint8_t)x[i];
    }
    if (extra != NULL) {
        *extra = x[n];
    }
}

TEST(nilm_vec_energy)
{
    tvec_t v;
    if (!tvec_open(&v, "energy_vectors.txt")) {
        CHECK(false);
        return;
    }
    nilm_energy_t e;
    nilm_energy_init(&e);
    nilm_train_t t;
    memset(&t, 0, sizeof t);
    g_bad = 0;
    uint32_t n_x = 0;
    while (tvec_next(&v)) {
        int64_t x[3U + 2U * 32U];
        switch (v.tag) {
        case 'b':
            nilm_energy_init(&e);
            memset(&t, 0, sizeof t);
            break;
        case 'n': {
            memset(&t, 0, sizeof t);
            uint32_t k = 0;
            while (k < NILM_CLASS_MAX && tvec_word(&v, k, t.name[k], NILM_NAME_LEN)) {
                k++;
            }
            t.n_cls = (uint8_t)k;
            break;
        }
        case 'f': {
            uint32_t n = tvec_ints(&v, x, 3U + 2U * 32U);
            if (n < 3U || ((n - 3U) % 2U) != 0U) {
                mismatch(&v, "so truong f", n, 3);
                break;
            }
            nilm_run_t run[32];
            memset(run, 0, sizeof run);
            uint8_t nr = (uint8_t)((n - 3U) / 2U);
            for (uint8_t i = 0; i < nr; i++) {
                run[i].cls = (int8_t)x[3U + 2U * i];
                run[i].p_dW = (int32_t)x[4U + 2U * i];
            }
            MeasFrame m;
            memset(&m, 0, sizeof m);
            m.t_ms = (uint32_t)x[0];
            m.flags = (uint8_t)x[1];
            m.p_dW = (int32_t)x[2];
            nilm_energy_frame(&e, &m, run, nr);
            break;
        }
        case 'o':
            if (tvec_ints(&v, x, 2) == 2U) {
                nilm_energy_on(&e, (uint8_t)x[0], (int8_t)x[1]);
            } else {
                mismatch(&v, "so truong o", 0, 2);
            }
            break;
        case 'y':
            if (tvec_ints(&v, x, 3) == 3U) {
                uint8_t r = nilm_energy_date(&e, (uint16_t)x[0], (uint8_t)x[1]);
                if (r != x[2]) {
                    mismatch(&v, "date", r, x[2]);
                }
            } else {
                mismatch(&v, "so truong y", 0, 3);
            }
            break;
        case 'k':
            if (tvec_ints(&v, x, 1) == 1U) {
                uint8_t r = nilm_energy_bind(&e, &t);
                if (r != x[0]) {
                    mismatch(&v, "bind", r, x[0]);
                }
            } else {
                mismatch(&v, "so truong k", 0, 1);
            }
            break;
        case 'r':
            if (tvec_ints(&v, x, 3) == 3U) {
                nilm_energy_reset(&e, (uint16_t)x[0], (uint8_t)x[1], x[2] != 0);
            } else {
                mismatch(&v, "so truong r", 0, 3);
            }
            break;
        case 'x': {
            if (tvec_ints(&v, x, 3U + 2U * 32U) != X_N) {
                mismatch(&v, "so truong x", 0, X_N);
                break;
            }
            n_x++;
            int64_t got[X_N];
            dump(&e, got);
            for (uint32_t i = 0; i < X_N; i++) {
                if (got[i] != x[i]) {
                    char w[24];
                    (void)snprintf(w, sizeof w, "x[%u]", (unsigned)i);
                    mismatch(&v, w, got[i], x[i]);
                }
            }
            break;
        }
        case 'w':
            if (tvec_ints(&v, x, 2) == 2U) {
                uint32_t r = nilm_energy_other_wh(&e, (uint8_t)x[0]);
                if (r != x[1]) {
                    mismatch(&v, "other_wh", r, x[1]);
                }
            } else {
                mismatch(&v, "so truong w", 0, 2);
            }
            break;
        case 'p': {
            uint8_t want[NILM_ENERGY_REC_LEN];
            uint8_t got[NILM_ENERGY_REC_LEN];
            read_bytes(&v, want, NILM_ENERGY_REC_LEN, NULL);
            nilm_energy_pack(&e, got);
            if (memcmp(got, want, sizeof got) != 0) {
                mismatch(&v, "pack", 0, 1);
            }
            /* khứ hồi: unpack rồi pack lại ra đúng bản cũ */
            nilm_energy_t e2;
            nilm_energy_init(&e2);
            uint8_t again[NILM_ENERGY_REC_LEN];
            if (nilm_energy_unpack(&e2, want) != APP_OK) {
                mismatch(&v, "unpack", 1, 0);
                break;
            }
            nilm_energy_pack(&e2, again);
            if (memcmp(again, want, sizeof again) != 0) {
                mismatch(&v, "khu hoi", 0, 1);
            }
            break;
        }
        case 'v': {
            uint8_t b[NILM_ENERGY_REC_LEN];
            int64_t want = 0;
            read_bytes(&v, b, NILM_ENERGY_REC_LEN, &want);
            nilm_energy_t e3;
            nilm_energy_init(&e3);
            bool ok = nilm_energy_valid(b);
            if ((int64_t)ok != want) {
                mismatch(&v, "valid", ok, want);
            }
            app_err_t r = nilm_energy_unpack(&e3, b);
            if ((r == APP_OK) != ok) {
                mismatch(&v, "unpack/valid", r, ok);
            }
            break;
        }
        default:
            break; /* c, t, s, h, d: bài khác đọc */
        }
    }
    CHECK_EQ(g_bad, 0);
    CHECK(n_x >= 400U);
}

TEST(nilm_vec_energy_consts)
{
    tvec_t v;
    if (!tvec_open(&v, "energy_vectors.txt")) {
        CHECK(false);
        return;
    }
    static const struct {
        const char *name;
        int64_t val;
    } K[] = {
        {"WH_UNITS", NILM_WH_UNITS},         {"DT_MAX_MS", KWH_DT_MAX_MS},   {"P_MAX_DW", KWH_P_MAX_DW},
        {"BIND_WAIT_S", KWH_BIND_WAIT_S},    {"REC_LEN", NILM_ENERGY_REC_LEN}, {"CLASS_MAX", NILM_CLASS_MAX},
        {"NAME_LEN", NILM_NAME_LEN},
    };
    uint32_t seen = 0;
    while (tvec_next(&v)) {
        if (v.tag != 'c') {
            continue;
        }
        char w[24];
        int64_t val[2] = {-1, -1};
        /* "c NAME 123": tên là từ 0; số đọc từ từ 1 */
        char num[16];
        if (!tvec_word(&v, 0, w, sizeof w) || !tvec_word(&v, 1, num, sizeof num)) {
            CHECK(false);
            continue;
        }
        val[0] = 0;
        for (const char *p = num; *p >= '0' && *p <= '9'; p++) {
            val[0] = val[0] * 10 + (*p - '0');
        }
        for (uint32_t i = 0; i < sizeof K / sizeof K[0]; i++) {
            if (strcmp(w, K[i].name) == 0) {
                seen++;
                if (val[0] != K[i].val) {
                    printf("  hang %s: C = %lld, Python = %lld\n", w, (long long)K[i].val, (long long)val[0]);
                }
                CHECK_EQ(val[0], K[i].val);
            }
        }
    }
    CHECK_EQ(seen, sizeof K / sizeof K[0]);
}

TEST(nilm_energy_unpack_rejects_bad)
{
    nilm_energy_t e;
    nilm_energy_init(&e);
    e.total.wh = 1234U;
    e.yymm = 2612U;
    e.dd = 15U;
    e.n_bind = 2U;
    uint8_t b[NILM_ENERGY_REC_LEN];
    nilm_energy_pack(&e, b);
    CHECK(nilm_energy_valid(b));
    b[40] = (uint8_t)(2513U & 0xFFU); /* yymm: tháng 13 */
    b[41] = (uint8_t)(2513U >> 8);
    CHECK(!nilm_energy_valid(b));
    nilm_energy_t keep = e;
    CHECK_EQ(nilm_energy_unpack(&e, b), APP_ERR_RANGE);
    CHECK_EQ(memcmp(&e, &keep, sizeof e), 0);
}

TEST(nilm_energy_name_crc_empty)
{
    nilm_train_t t;
    memset(&t, 0, sizeof t);
    CHECK_EQ(nilm_energy_name_crc(&t, 0), 0xFFFF);
}

/* ---- nilm_tariff: biểu giá trong vector là GIÁ GIẢ (chỉ để thử), giá thật kiểm ở nilm_tariff_config_values */
TEST(nilm_vec_tariff)
{
    tvec_t v;
    if (!tvec_open(&v, "energy_vectors.txt")) {
        CHECK(false);
        return;
    }
    nilm_tariff_t t;
    memset(&t, 0, sizeof t);
    uint32_t bad = 0, n_t = 0, n_s = 0, n_h = 0;
    while (tvec_next(&v)) {
        int64_t x[11];
        if (v.tag == 't') {
            CHECK_EQ(tvec_ints(&v, x, 11), 11U);
            for (uint32_t i = 0; i < 4U; i++) {
                t.limit_kwh[i] = (uint16_t)x[i];
            }
            for (uint32_t i = 0; i < 5U; i++) {
                t.price_vnd[i] = (uint16_t)x[4U + i];
            }
            t.vat_pct = (uint8_t)x[9];
            n_t++;
            if ((int64_t)nilm_tariff_ok(&t) != x[10]) {
                bad++;
            }
        } else if (v.tag == 's') {
            CHECK_EQ(tvec_ints(&v, x, 3), 3U);
            n_s++;
            if ((int64_t)nilm_tariff_cost(&t, (uint32_t)x[0]) != x[1] ||
                (int64_t)nilm_tariff_tier(&t, (uint32_t)x[0]) != x[2]) {
                bad++;
            }
        } else if (v.tag == 'h') {
            CHECK_EQ(tvec_ints(&v, x, 5), 5U);
            n_h++;
            if ((int64_t)nilm_tariff_share((uint32_t)x[0], (uint32_t)x[1], (uint32_t)x[2]) != x[3] ||
                (int64_t)nilm_tariff_permille((uint32_t)x[1], (uint32_t)x[2]) != x[4]) {
                bad++;
            }
        }
    }
    CHECK_EQ(bad, 0U);
    CHECK(n_t == 3U);
    CHECK(n_s >= 300U && n_h >= 200U);
}

TEST(nilm_tariff_zero_not_ok)
{
    nilm_tariff_t t;
    memset(&t, 0, sizeof t);
    CHECK(!nilm_tariff_ok(&t));
}

TEST(nilm_tariff_config_values)
{
    const nilm_tariff_t t = {
        .limit_kwh = {TARIFF_LIMIT_KWH_1, TARIFF_LIMIT_KWH_2, TARIFF_LIMIT_KWH_3, TARIFF_LIMIT_KWH_4},
        .price_vnd = {TARIFF_PRICE_VND_1, TARIFF_PRICE_VND_2, TARIFF_PRICE_VND_3, TARIFF_PRICE_VND_4,
                      TARIFF_PRICE_VND_5},
        .vat_pct = TARIFF_VAT_PCT,
    };
    CHECK(nilm_tariff_ok(&t));
    CHECK_EQ(nilm_tariff_cost(&t, 100000U), 205308U);
    CHECK_EQ(nilm_tariff_cost(&t, 150000U), 328914U);
    CHECK_EQ(nilm_tariff_cost(&t, 700000U), 2197368U);
    CHECK_EQ(nilm_tariff_cost(&t, 800000U), 2612520U);
    CHECK_EQ(nilm_tariff_tier(&t, 700000U), 4U);
    CHECK_EQ(nilm_tariff_tier(&t, 700001U), 5U);
}
