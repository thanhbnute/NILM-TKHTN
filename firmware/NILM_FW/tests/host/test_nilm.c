/* test_nilm.c — Test đơn vị của App/nilm (Decimator, Detector, tập học, kNN, Nilm).
 * Phần so từng bit với python/nilm_ref.py nằm ở test_nilm_vectors.c. */
#include "app_config.h"
#include "meas_frame.h"
#include "nilm_dec.h"
#include "nilm_det.h"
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
