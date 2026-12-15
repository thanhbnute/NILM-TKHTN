/* test_nilm.c — Test đơn vị của App/nilm (Decimator, Detector, tập học, kNN, Nilm).
 * Phần so từng bit với python/nilm_ref.py nằm ở test_nilm_vectors.c. */
#include <string.h>

#include "app_config.h"
#include "app_err.h"
#include "meas_frame.h"
#include "nilm_core.h"
#include "nilm_dec.h"
#include "nilm_det.h"
#include "nilm_knn.h"
#include "nilm_train.h"
#include "tcheck.h"

TEST(nilm_dec_qfix)
{
    CHECK_EQ(nilm_dec_qfix(13850, -57, 5013), -1);   /* ấm đun 1,4 kW ở 50,13 Hz: Q đo −57 dvar → ≈ 0 */
    CHECK_EQ(nilm_dec_qfix(13850, -57, 0), -57);     /* f = 0 (mất áp): không hiệu chỉnh */
    CHECK_EQ(nilm_dec_qfix(10000, 0, 4990), -31);    /* −31,37 làm tròn về 0 như cdiv, không phải −32 */
    CHECK_EQ(nilm_dec_qfix(48000, 0, 5200), 3012);   /* tích 48000·200·329 = 3,16·10⁹ vượt int32 */
}

/* ---- Detector: mẫu 10 Hz, t tăng 100 ms */
#define DET_EV_MAX 8U

typedef struct {
    nilm_det_t det;
    uint32_t t_ms;                      /* thời điểm mẫu kế tiếp */
    uint32_t n_in;                      /* số mẫu đã đẩy */
    uint32_t n_ev;                      /* số sự kiện */
    uint32_t ev_at[DET_EV_MAX];         /* sự kiện ra khi đẩy mẫu thứ mấy (từ 0) */
    nilm_event_t ev[DET_EV_MAX];
} det_run_t;

static void det_run_init(det_run_t *r)
{
    nilm_det_init(&r->det);
    r->t_ms = 0U;
    r->n_in = 0U;
    r->n_ev = 0U;
}

/* Đẩy một mẫu (i = p/22 nếu i_mA < 0) */
static void det_push1(det_run_t *r, int32_t p, int32_t q, int32_t h3, int32_t i_mA)
{
    nilm_sample_t s = {r->t_ms, p, q, h3, i_mA < 0 ? p / 22 : i_mA};
    nilm_event_t ev;
    if (nilm_det_push(&r->det, &s, &ev)) {
        if (r->n_ev < DET_EV_MAX) {
            r->ev[r->n_ev] = ev;
            r->ev_at[r->n_ev] = r->n_in;
        }
        r->n_ev++;
    }
    r->n_in++;
    r->t_ms += 100U;
}

/* Đẩy cnt mẫu như nhau */
static void det_feed(det_run_t *r, uint32_t cnt, int32_t p, int32_t q, int32_t h3)
{
    for (uint32_t k = 0; k < cnt; k++) {
        det_push1(r, p, q, h3, -1);
    }
}

TEST(nilm_det_step_on_off)
{
    det_run_t r;
    det_run_init(&r);
    det_feed(&r, 20U, 300, 30, 5);
    det_push1(&r, 1300, 130, 5, 3000);          /* mẫu nhảy ở t = 2000 ms, dòng khởi động 3000 mA */
    det_feed(&r, 19U, 1300, 130, 5);
    det_feed(&r, 20U, 300, 30, 5);               /* tắt ở t = 4000 ms */
    CHECK_EQ(r.n_ev, 2);
    CHECK_EQ(r.ev[0].dp_dW, 1000);
    CHECK_EQ(r.ev[0].dq_dvar, 100);
    CHECK_EQ(r.ev[0].dh3_mA, 0);
    CHECK_EQ(r.ev[0].t_ms, 2000);
    CHECK(r.ev[0].settled);
    CHECK_EQ(r.ev[0].peak_i_mA, 3000);           /* đỉnh tính cả mẫu kích */
    CHECK_EQ(r.ev_at[0], 29);                    /* ra ở mẫu QUÁ_ĐỘ thứ 10 */
    CHECK_EQ(r.ev[1].dp_dW, -1000);
    CHECK_EQ(r.ev[1].t_ms, 4000);
    CHECK(r.ev[1].settled);
}

TEST(nilm_det_noise_no_event)
{
    det_run_t r;
    det_run_init(&r);
    for (uint32_t k = 0; k < 100U; k++) {
        det_push1(&r, (k & 1U) != 0U ? 340 : 300, 0, 5, -1);
    }
    CHECK_EQ(r.n_ev, 0);
}

TEST(nilm_det_timeout)
{
    det_run_t r;
    det_run_init(&r);
    det_feed(&r, 10U, 0, 0, 0);
    for (int32_t k = 1; k <= 60; k++) {
        det_push1(&r, 200 * k, 0, 0, -1);        /* mẫu QUÁ_ĐỘ thứ k: p = 200·k, không bao giờ ổn định */
    }
    CHECK(r.n_ev >= 1U);
    CHECK_EQ(r.ev_at[0], 59);                    /* mẫu QUÁ_ĐỘ thứ 50 */
    CHECK(!r.ev[0].settled);
    CHECK_EQ(r.ev[0].dp_dW, 9200);               /* trung vị 10 mẫu cuối (k = 41…50) = p của k = 46 */
    CHECK_EQ(r.ev[0].t_ms, 1000);                /* bước lên lớn nhất: mẫu kích (các bước sau bằng, không lớn hơn) */
    CHECK_EQ(r.ev[0].peak_i_mA, 10000 / 22);
}

TEST(nilm_det_h3_only_event)
{
    det_run_t r;
    det_run_init(&r);
    det_feed(&r, 20U, 100, 0, 5);
    det_feed(&r, 20U, 100, 0, 60);               /* sạc laptop: P gần như không đổi, h3 nhảy 55 mA ở t = 2000 */
    CHECK_EQ(r.n_ev, 1);
    CHECK_EQ(r.ev[0].dp_dW, 0);
    CHECK_EQ(r.ev[0].dh3_mA, 55);
    CHECK_EQ(r.ev[0].t_ms, 2000);
    CHECK(r.ev[0].settled);
}

TEST(nilm_det_level)
{
    det_run_t r;
    det_run_init(&r);
    nilm_lvl_t lvl = {0, 0, 0};
    for (int32_t k = 0; k < 9; k++) {
        det_push1(&r, 309 - k, 40 + k, 7, -1);
    }
    CHECK(!nilm_det_level(&r.det, &lvl));        /* chưa đủ 1 s */
    det_push1(&r, 300, 49, 7, -1);
    CHECK(nilm_det_level(&r.det, &lvl));
    CHECK_EQ(lvl.p_dW, 305);                     /* sắp 300…309, lấy phần tử [5] */
    CHECK_EQ(lvl.q_dvar, 45);
    CHECK_EQ(lvl.h3_mA, 7);
    det_push1(&r, 2000, 49, 7, -1);              /* vào QUÁ_ĐỘ */
    CHECK(!nilm_det_level(&r.det, &lvl));
}

/* ---- Tập học */
/* Tập học hợp lệ nhỏ: ("a", 100, 2, 3), ("b", 65535, 0, 7) — giống test_train_bytes_layout của Python */
static void train_make_ab(nilm_train_t *t)
{
    const int32_t a[3] = {100, 2, 3};
    const int32_t b[3] = {65535, 0, 7};
    nilm_train_clear(t);
    CHECK_EQ(nilm_train_add(t, "a", a), APP_OK);
    CHECK_EQ(nilm_train_add(t, "b", b), APP_OK);
}

TEST(nilm_train_add_limits)
{
    CHECK(nilm_train_name_ok("am_dun"));
    CHECK(nilm_train_name_ok("abcdefghij1"));            /* 11 ký tự */
    CHECK(!nilm_train_name_ok(""));
    CHECK(!nilm_train_name_ok("Am"));
    CHECK(!nilm_train_name_ok("abcdefghijkl"));          /* 12 ký tự */
    CHECK(!nilm_train_name_ok("a-b"));
    CHECK(!nilm_train_name_ok("a b"));
    nilm_train_t t;
    nilm_train_clear(&t);
    const int32_t x[3] = {100, 2, 3};
    const int32_t big[3] = {65536, 0, 0};
    const int32_t neg[3] = {0, -1, 0};
    CHECK_EQ(nilm_train_add(&t, "Am", x), APP_ERR_PARAM);
    CHECK_EQ(nilm_train_add(&t, "a b", x), APP_ERR_PARAM);
    CHECK_EQ(nilm_train_add(&t, "am_dun", big), APP_ERR_RANGE);
    CHECK_EQ(nilm_train_add(&t, "am_dun", neg), APP_ERR_RANGE);
    CHECK_EQ(t.n, 0);                                    /* lỗi không đổi trạng thái, không để lại lớp rỗng */
    CHECK_EQ(t.n_cls, 0);
    CHECK_EQ(nilm_train_add(&t, "am_dun", x), APP_OK);
    CHECK_EQ(nilm_train_find(&t, "am_dun"), 0);
    CHECK_EQ(nilm_train_find(&t, "quat"), -1);
    char nm[3] = "c0";
    for (uint32_t c = 1U; c < NILM_CLASS_MAX; c++) {
        nm[1] = (char)('0' + (char)c);
        CHECK_EQ(nilm_train_add(&t, nm, x), APP_OK);
    }
    CHECK_EQ(t.n_cls, 8);
    CHECK_EQ(nilm_train_add(&t, "lop9", x), APP_ERR_FULL);   /* lớp thứ 9 */
    CHECK_EQ(t.n_cls, 8);
    CHECK_EQ(t.n, 8);
    CHECK(nilm_train_valid(&t));

    nilm_train_clear(&t);
    for (uint32_t k = 0; k < NILM_TRAIN_MAX; k++) {
        CHECK_EQ(nilm_train_add(&t, "am_dun", x), APP_OK);
    }
    CHECK_EQ(nilm_train_add(&t, "quat", x), APP_ERR_FULL);   /* mẫu thứ 65, tên lớp mới */
    CHECK_EQ(nilm_train_add(&t, "am_dun", x), APP_ERR_FULL);
    CHECK_EQ(t.n_cls, 1);
    CHECK_EQ(t.n, 64);
    CHECK_EQ(nilm_train_count(&t, 0), 64);
    CHECK(nilm_train_valid(&t));
}

/* ---- Tập học: giới hạn 6 lớp x 10 mẫu (khớp TestLearnAdd của python/tests/test_nilm_ref.py) */
/* Dựng tập bằng nilm_train_add: lớp c (theo thứ tự names) có cnt[c] mẫu, mẫu thứ i có x = {c*100+i, 0, 0} */
static void learn_mk(nilm_train_t *t, const char *const *names, const uint8_t *cnt, uint32_t ncls)
{
    nilm_train_clear(t);
    for (uint32_t c = 0; c < ncls; c++) {
        for (uint32_t i = 0; i < cnt[c]; i++) {
            const int32_t x[3] = {(int32_t)(c * 100U + i), 0, 0};
            CHECK_EQ(nilm_train_add(t, names[c], x), APP_OK);
        }
    }
}

/* dp_dW của các mẫu lớp cls theo thứ tự trong smp[], ghi vào out; trả số mẫu */
static uint32_t learn_dp_of(const nilm_train_t *t, uint8_t cls, uint16_t *out)
{
    uint32_t k = 0;
    for (uint32_t i = 0; i < t->n; i++) {
        if (t->smp[i].cls == cls) {
            out[k++] = t->smp[i].dp_dW;
        }
    }
    return k;
}

TEST(nilm_train_learn_new_class_into_empty)
{
    nilm_train_t t;
    nilm_train_clear(&t);
    const int32_t x[3] = {100, 10, 5};
    CHECK_EQ(nilm_train_learn_add(&t, "den", x), APP_OK);
    CHECK_EQ(t.n, 1);
    CHECK_EQ(t.n_cls, 1);
    CHECK_EQ(t.smp[0].dp_dW, 100);
    CHECK_EQ(t.smp[0].dq_dvar, 10);
    CHECK_EQ(t.smp[0].dh3_mA, 5);
    CHECK(nilm_train_valid(&t));
}

TEST(nilm_train_learn_trims_old_set_and_adds_sixth)     /* tập 14/12: 13/11/11/15/13 */
{
    static const char *const nm[5] = {"am_dun", "ban_ui", "sac_laptop", "quat_so3", "quat_so1"};
    static const uint8_t cnt[5] = {13, 11, 11, 15, 13};
    nilm_train_t t;
    learn_mk(&t, nm, cnt, 5);
    CHECK_EQ(t.n, 63);
    const int32_t x[3] = {7, 7, 7};
    CHECK_EQ(nilm_train_learn_add(&t, "quat", x), APP_OK);
    CHECK_EQ(t.n, 51);
    CHECK_EQ(t.n_cls, 6);
    uint16_t dp[NILM_TRAIN_MAX];
    CHECK_EQ(learn_dp_of(&t, 0, dp), 10);                /* am_dun còn 10 mẫu mới nhất: 3..12 */
    for (uint32_t i = 0; i < 10U; i++) {
        CHECK_EQ(dp[i], 3U + i);
    }
    CHECK_EQ(t.smp[t.n - 1U].dp_dW, 7);
    CHECK_EQ(t.smp[t.n - 1U].cls, 5);
    CHECK(nilm_train_valid(&t));
}

TEST(nilm_train_learn_full_class_drops_its_oldest)
{
    static const char *const nm[2] = {"den", "tivi"};
    static const uint8_t cnt[2] = {10, 3};
    nilm_train_t t;
    learn_mk(&t, nm, cnt, 2);
    const int32_t x[3] = {9, 9, 9};
    CHECK_EQ(nilm_train_learn_add(&t, "den", x), APP_OK);
    uint16_t dp[NILM_TRAIN_MAX];
    CHECK_EQ(learn_dp_of(&t, 0, dp), 10);                /* den giữ 1..9 rồi 9 */
    for (uint32_t i = 0; i < 9U; i++) {
        CHECK_EQ(dp[i], 1U + i);
    }
    CHECK_EQ(dp[9], 9);
    CHECK_EQ(t.n, 13);
    CHECK(nilm_train_valid(&t));
}

TEST(nilm_train_learn_seventh_class_refused_unchanged)
{
    static const char *const nm[6] = {"c0", "c1", "c2", "c3", "c4", "c5"};
    static const uint8_t cnt[6] = {11, 11, 10, 10, 10, 10};     /* 62 <= 64 */
    nilm_train_t t;
    nilm_train_t before;
    learn_mk(&t, nm, cnt, 6);
    before = t;
    const int32_t x[3] = {1, 1, 1};
    CHECK_EQ(nilm_train_learn_add(&t, "tivi", x), APP_ERR_FULL);
    CHECK(memcmp(&t, &before, sizeof t) == 0);          /* không cắt khi FULL ở bước 3 */
}

TEST(nilm_train_learn_existing_name_ok_when_six_classes)
{
    static const char *const nm[6] = {"c0", "c1", "c2", "c3", "c4", "c5"};
    static const uint8_t cnt[6] = {2, 2, 2, 2, 2, 2};
    nilm_train_t t;
    learn_mk(&t, nm, cnt, 6);
    const int32_t x[3] = {5, 5, 5};
    CHECK_EQ(nilm_train_learn_add(&t, "c0", x), APP_OK);
    CHECK_EQ(nilm_train_count(&t, 0), 3);
    CHECK_EQ(t.n_cls, 6);
    CHECK(nilm_train_valid(&t));
}

TEST(nilm_train_learn_uploaded_eight_classes)           /* tập tải từ PC: 8 lớp x 8 = 64 */
{
    static const char *const nm[8] = {"c0", "c1", "c2", "c3", "c4", "c5", "c6", "c7"};
    static const uint8_t cnt[8] = {8, 8, 8, 8, 8, 8, 8, 8};
    nilm_train_t t;
    learn_mk(&t, nm, cnt, 8);
    const int32_t x[3] = {1, 1, 1};
    CHECK_EQ(nilm_train_learn_add(&t, "den", x), APP_ERR_FULL);
    CHECK_EQ(nilm_train_learn_add(&t, "c3", x), APP_ERR_FULL);   /* bước 6: 64 mẫu, không lớp nào > 10 */
    CHECK_EQ(t.n, 64);
    CHECK(nilm_train_valid(&t));
}

TEST(nilm_train_learn_bad_input_unchanged)
{
    static const char *const nm[1] = {"den"};
    static const uint8_t cnt[1] = {2};
    nilm_train_t t;
    nilm_train_t before;
    learn_mk(&t, nm, cnt, 1);
    before = t;
    const int32_t ok[3] = {1, 1, 1};
    const int32_t big[3] = {NILM_FEAT_MAX + 1, 0, 0};
    CHECK_EQ(nilm_train_learn_add(&t, "Quat", ok), APP_ERR_PARAM);
    CHECK_EQ(nilm_train_learn_add(&t, "den", big), APP_ERR_RANGE);
    CHECK(memcmp(&t, &before, sizeof t) == 0);
}

TEST(nilm_train_valid_rejects_corrupt)
{
    nilm_train_t t;
    nilm_train_clear(&t);
    CHECK(nilm_train_valid(&t));                         /* rỗng (đã lưu sau lệnh clr) là hợp lệ */
    train_make_ab(&t);
    CHECK(nilm_train_valid(&t));
    train_make_ab(&t);
    t.n = 65;
    CHECK(!nilm_train_valid(&t));
    train_make_ab(&t);
    t.n_cls = 9;
    CHECK(!nilm_train_valid(&t));
    train_make_ab(&t);
    t.rsv = 1;
    CHECK(!nilm_train_valid(&t));
    train_make_ab(&t);
    t.smp[1].cls = 2;                                    /* cls ≥ n_cls */
    CHECK(!nilm_train_valid(&t));
    train_make_ab(&t);
    t.smp[0].rsv = 1;
    CHECK(!nilm_train_valid(&t));
    train_make_ab(&t);
    t.name[0][0] = 'A';                                  /* chữ hoa */
    CHECK(!nilm_train_valid(&t));
    train_make_ab(&t);
    t.name[1][0] = 'a';                                  /* trùng tên "a" */
    CHECK(!nilm_train_valid(&t));
    train_make_ab(&t);
    t.smp[1].cls = 0;                                    /* lớp "b" không còn mẫu */
    CHECK(!nilm_train_valid(&t));
    train_make_ab(&t);
    t.smp[5].dq_dvar = 1;                                /* byte khác 0 ở mẫu chưa dùng */
    CHECK(!nilm_train_valid(&t));
    train_make_ab(&t);
    t.name[3][0] = 'x';                                  /* tên ở lớp chưa dùng */
    CHECK(!nilm_train_valid(&t));
    train_make_ab(&t);
    t.name[0][5] = 'x';                                  /* rác sau '\0' */
    CHECK(!nilm_train_valid(&t));
    train_make_ab(&t);
    memset(t.name[0], 'a', NILM_NAME_LEN);               /* không có '\0' */
    CHECK(!nilm_train_valid(&t));
    memset(&t, 0xFF, sizeof t);                          /* trang flash trắng */
    CHECK(!nilm_train_valid(&t));
}

TEST(nilm_train_crc_matches_python)
{
    nilm_train_t t;
    train_make_ab(&t);
    CHECK_EQ(sizeof t, 612);
    CHECK_EQ(nilm_train_crc(&t), 0xEF97);                /* CRC_AB của python/tests/test_nilm_eval.py */
}

/* ---- kNN (số mong đợi tính bằng python/nilm_ref.py) */
static void train_add3(nilm_train_t *t, const char *name, int32_t a, int32_t b, int32_t c)
{
    const int32_t x[3] = {a, b, c};
    CHECK_EQ(nilm_train_add(t, name, x), APP_OK);
}

TEST(nilm_knn_feat_clamps)
{
    int32_t x[3];
    nilm_knn_feat(-70000, 70000, -5, x);
    CHECK_EQ(x[0], 65535);
    CHECK_EQ(x[1], 65535);
    CHECK_EQ(x[2], 5);
    nilm_knn_feat(INT32_MIN, INT32_MAX, 0, x);           /* |INT32_MIN| không tràn */
    CHECK_EQ(x[0], 65535);
    CHECK_EQ(x[1], 65535);
    CHECK_EQ(x[2], 0);
}

TEST(nilm_knn_basic)
{
    nilm_train_t t;
    nilm_knn_t k;
    int64_t best = -1;
    const int32_t near[3] = {1050, 11, 5};
    const int32_t far[3] = {5000, 500, 100};
    nilm_train_clear(&t);
    nilm_knn_fit(&k, &t);
    CHECK_EQ(k.n, 0);
    CHECK_EQ(k.reject, NILM_REJECT_NONE);
    CHECK_EQ(nilm_knn_classify(&k, &t, near, &best), -1);
    CHECK_EQ(best, 0);
    train_add3(&t, "a", 1000, 10, 5);
    train_add3(&t, "a", 1100, 12, 5);
    nilm_knn_fit(&k, &t);
    CHECK_EQ(k.mean[0], 1050);
    CHECK_EQ(k.mean[1], 11);
    CHECK_EQ(k.mean[2], 5);
    CHECK_EQ(k.std[0], 50);
    CHECK_EQ(k.std[1], 1);
    CHECK_EQ(k.std[2], 1);                               /* phương sai 0 → std tối thiểu 1 */
    CHECK_EQ(k.reject, 1572864);
    CHECK_EQ(nilm_knn_classify(&k, &t, near, &best), 0);
    CHECK_EQ(best, 131072);
    CHECK_EQ(nilm_knn_classify(&k, &t, far, &best), -1);
    CHECK_EQ(best, 16597188608LL);                       /* > INT32_MAX: khoảng cách int64 */
    train_add3(&t, "a", 1200, 14, 5);                    /* tập học đổi mà chưa fit lại */
    CHECK_EQ(nilm_knn_classify(&k, &t, near, &best), -1);
    CHECK_EQ(best, 0);
}

TEST(nilm_knn_single_example_class_wins_when_close)
{
    /* cluster() của test Python (seed 1 và 3, lấy trị tuyệt đối) + quạt vừa học 1 lần */
    const int32_t am[5][3] = {{13828, 8, 203}, {13871, 8, 199}, {13827, 5, 203}, {13848, 5, 202}, {13844, 4, 197}};
    const int32_t sac[5][3] = {{265, 8, 61}, {258, 1, 61}, {280, 10, 61}, {254, 9, 57}, {308, 5, 59}};
    nilm_train_t t;
    nilm_knn_t k;
    int64_t best = 0;
    nilm_train_clear(&t);
    for (uint32_t i = 0; i < 5U; i++) {
        train_add3(&t, "am_dun", am[i][0], am[i][1], am[i][2]);
    }
    for (uint32_t i = 0; i < 5U; i++) {
        train_add3(&t, "sac_laptop", sac[i][0], sac[i][1], sac[i][2]);
    }
    train_add3(&t, "quat_so3", 330, 207, 5);
    nilm_knn_fit(&k, &t);
    CHECK_EQ(k.reject, 1389);
    CHECK_EQ(k.reject_of[0], 1389);
    CHECK_EQ(k.reject_of[1], 1851);                      /* lớp nhiễu hơn: ngưỡng rộng hơn */
    CHECK_EQ(k.reject_of[2], 1389);                      /* lớp 1 mẫu: ngưỡng chung */
    const int32_t q[3] = {326, 204, 4};
    CHECK_EQ(nilm_knn_classify(&k, &t, q, &best), 2);
    CHECK_EQ(best, 186);
}

TEST(nilm_knn_extremes_no_overflow)
{
    nilm_train_t t;
    nilm_knn_t k;
    int64_t best = 0;
    nilm_train_clear(&t);
    for (uint32_t i = 0; i < NILM_TRAIN_MAX; i++) {
        const int32_t v = (i & 1U) != 0U ? 65535 : 0;
        train_add3(&t, "x", v, v, v);
    }
    nilm_knn_fit(&k, &t);                                /* 2016 cặp cùng lớp: tổng khoảng cách int64 */
    CHECK_EQ(k.mean[0], 32767);
    CHECK_EQ(k.std[0], 32767);
    CHECK_EQ(k.reject, 1198371);
    const int32_t q[3] = {65535, 0, 65535};
    CHECK_EQ(nilm_knn_classify(&k, &t, q, &best), 0);
    CHECK_EQ(best, 262144);
    nilm_train_clear(&t);
    train_add3(&t, "x", 0, 0, 0);                        /* 1 mẫu: std = 1, không có cặp → không có ngưỡng */
    nilm_knn_fit(&k, &t);
    CHECK_EQ(k.reject, NILM_REJECT_NONE);
    const int32_t q2[3] = {65535, 65535, 65535};
    CHECK_EQ(nilm_knn_classify(&k, &t, q2, &best), -1);
    CHECK_EQ(best, 844399160524800LL);                   /* 3 × (65535·256)² */
}

/* ---- Nilm: thiết bị đang chạy, học */
typedef struct {
    nilm_core_t core;
    nilm_knn_t knn;
    nilm_train_t train;
    uint32_t t_ms;
    uint32_t n_dec;                     /* số quyết định */
    nilm_decision_t last;               /* quyết định cuối */
} core_run_t;

static void core_run_init(core_run_t *r)
{
    nilm_core_init(&r->core);
    nilm_train_clear(&r->train);
    nilm_knn_fit(&r->knn, &r->train);
    r->t_ms = 0U;
    r->n_dec = 0U;
    memset(&r->last, 0, sizeof r->last);
}

/* Đẩy cnt mẫu 10 Hz như nhau (q = p/100 nếu q < 0) */
static void core_feed(core_run_t *r, uint32_t cnt, int32_t p, int32_t q, int32_t h3)
{
    for (uint32_t k = 0; k < cnt; k++) {
        const nilm_sample_t s = {r->t_ms, p, q < 0 ? p / 100 : q, h3, p / 22};
        nilm_decision_t d;
        if (nilm_core_push(&r->core, &r->knn, &r->train, &s, &d)) {
            r->last = d;
            r->n_dec++;
        }
        r->t_ms += 100U;
    }
}

TEST(nilm_core_learn_on_event)
{
    static core_run_t r;
    core_run_init(&r);
    nilm_core_learn(&r.core, "quat");
    core_feed(&r, 20U, 0, 0, 0);
    core_feed(&r, 30U, 2620, 1650, 5);                  /* quạt 262 W bật */
    CHECK_EQ(r.n_dec, 1);
    CHECK_EQ(r.last.act, NILM_ACT_ON);
    CHECK_EQ(r.last.cls, 0);
    CHECK(r.last.learned);
    CHECK_EQ(r.last.dp_dW, 2620);
    CHECK_EQ(r.train.n, 1);
    CHECK_EQ(r.knn.n, 1);                               /* đã fit lại */
    CHECK_EQ(r.core.learn[0], '\0');
    CHECK_EQ(r.core.n_run, 1);
    core_feed(&r, 30U, 0, 0, 0);                         /* tắt */
    CHECK_EQ(r.n_dec, 2);
    CHECK_EQ(r.last.act, NILM_ACT_OFF);
    CHECK_EQ(r.last.cls, 0);
    CHECK(!r.last.learned);
    CHECK_EQ(r.core.n_run, 0);
}

TEST(nilm_core_learn_off_does_not_consume)
{
    static core_run_t r;
    core_run_init(&r);
    core_feed(&r, 20U, 0, 0, 0);
    core_feed(&r, 30U, 2620, 1650, 5);                  /* bật khi chưa học: không xác định */
    CHECK_EQ(r.n_dec, 1);
    CHECK_EQ(r.last.cls, -1);
    nilm_core_learn(&r.core, "quat");
    core_feed(&r, 30U, 0, 0, 0);                         /* TẮT tới trước */
    CHECK_EQ(r.n_dec, 2);
    CHECK_EQ(r.last.act, NILM_ACT_OFF);
    CHECK_EQ(r.last.cls, -1);
    CHECK_STR(r.core.learn, "quat");                     /* lượt học vẫn còn */
    CHECK_EQ(r.train.n, 0);
    core_feed(&r, 30U, 2620, 1650, 5);                  /* BẬT sau đó được học */
    CHECK_EQ(r.n_dec, 3);
    CHECK_EQ(r.last.act, NILM_ACT_ON);
    CHECK(r.last.learned);
    CHECK_EQ(r.last.cls, 0);
    CHECK_EQ(r.train.n, 1);
}

TEST(nilm_core_learn_full_cancels)
{
    static core_run_t r;
    core_run_init(&r);
    static const char *const nm[8] = {"c0", "c1", "c2", "c3", "c4", "c5", "c6", "c7"};
    for (uint32_t i = 0; i < NILM_TRAIN_MAX; i++) {      /* tập tải từ PC: 8 lớp x 8 mẫu; học bằng nút giới hạn 6 lớp */
        train_add3(&r.train, nm[i / 8U], 10000, 100, 0);
    }
    nilm_knn_fit(&r.knn, &r.train);
    nilm_core_learn(&r.core, "x");
    core_feed(&r, 20U, 0, 0, 0);
    core_feed(&r, 30U, 2620, 1650, 5);
    CHECK_EQ(r.n_dec, 1);
    CHECK_EQ(r.last.act, NILM_ACT_ON);
    CHECK(!r.last.learned);                              /* tên mới khi đã ≥ 6 lớp: hủy học, phân lớp như thường */
    CHECK_EQ(r.last.cls, -1);
    CHECK_EQ(r.core.learn[0], '\0');
    CHECK_EQ(r.train.n, 64);
    CHECK_EQ(r.train.n_cls, 8);
}

TEST(nilm_core_reon_keeps_order)
{
    static core_run_t r;
    core_run_init(&r);
    train_add3(&r.train, "a", 10000, 100, 0);
    train_add3(&r.train, "a", 10100, 110, 0);
    train_add3(&r.train, "a", 9900, 90, 0);
    train_add3(&r.train, "b", 3000, 30, 0);
    train_add3(&r.train, "b", 3050, 35, 0);
    train_add3(&r.train, "b", 2950, 25, 0);
    nilm_knn_fit(&r.knn, &r.train);
    core_feed(&r, 20U, 0, -1, 0);
    core_feed(&r, 30U, 10000, -1, 0);                    /* BẬT A */
    CHECK_EQ(r.last.cls, 0);
    core_feed(&r, 30U, 13000, -1, 0);                    /* BẬT B */
    CHECK_EQ(r.last.cls, 1);
    core_feed(&r, 30U, 23000, -1, 0);                    /* BẬT A lần nữa: ghi đè tại chỗ */
    CHECK_EQ(r.n_dec, 3);
    CHECK_EQ(r.last.act, NILM_ACT_ON);
    CHECK_EQ(r.last.cls, 0);
    CHECK_EQ(r.core.n_run, 2);
    CHECK_EQ(r.core.run[0].cls, 0);
    CHECK_EQ(r.core.run[1].cls, 1);
}
