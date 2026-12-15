/* test_civil.c — Test PC cho civil, fmt_u32_grp, nv_log (firmware v1.1) và bộ đọc vector tvec. */
#include <string.h>

#include "app_err.h"
#include "civil.h"
#include "fmt.h"
#include "nv_log.h"
#include "tcheck.h"
#include "tvec.h"

/* ----------------------------------------------------------------- civil */

TEST(civil_vec)
{
    tvec_t v;
    if (!tvec_open(&v, "energy_vectors.txt")) {
        CHECK(false);
        return;
    }
    uint32_t n_d = 0;
    while (tvec_next(&v)) {
        if (v.tag != 'd') {
            continue;
        }
        int64_t x[7];
        if (tvec_ints(&v, x, 7) != 7U) {
            CHECK(false);
            continue;
        }
        n_d++;
        civil_t c;
        civil_from_sec((uint32_t)x[0], &c);
        bool same = c.y == x[1] && c.mo == x[2] && c.d == x[3] && c.h == x[4] && c.mi == x[5] && c.s == x[6];
        if (!same) {
            printf("  dòng %u: sec %lld\n", (unsigned)v.no, (long long)x[0]);
        }
        CHECK(same);
        uint32_t back = 0;
        CHECK_EQ(civil_to_sec(&c, &back), APP_OK);
        CHECK_EQ(back, x[0]);
    }
    CHECK(n_d >= 1000U);
}

TEST(civil_parse_valid)
{
    uint32_t sec = 0;
    CHECK_EQ(civil_parse("2026-12-15", "08:30:05", &sec), APP_OK);
    CHECK_EQ(sec, 850638605);
    CHECK_EQ(civil_parse("2028-02-29", "23:59:59", &sec), APP_OK);
}

TEST(civil_parse_rejects)
{
    static const char *const BAD[][2] = {
        {"2026-02-29", "00:00:00"}, {"2026-13-01", "00:00:00"}, {"2026-12-15", "24:00:00"},
        {"2026-12-15", "08:60:00"}, {"2026-1-05", "00:00:00"},  {"2100-01-01", "00:00:00"},
        {"1999-12-31", "23:59:59"}, {"2026-12-15", "8:30:05"},  {"2026/12/15", "08:30:05"},
        {"2026-12-1a", "08:30:05"},
    };
    for (uint32_t k = 0; k < sizeof BAD / sizeof BAD[0]; k++) {
        uint32_t sec = 0;
        CHECK_EQ(civil_parse(BAD[k][0], BAD[k][1], &sec), APP_ERR_PARAM);
    }
}

TEST(civil_format_pads)
{
    civil_t c;
    char s[CIVIL_STR_LEN];
    civil_from_sec(850638605U, &c);
    civil_format(&c, s);
    CHECK_STR(s, "2026-12-15 08:30:05");
    CHECK_EQ(civil_yymm(&c), 2612);
    civil_from_sec(0U, &c);
    civil_format(&c, s);
    CHECK_STR(s, "2000-01-01 00:00:00");
}

/* ----------------------------------------------------------------- fmt_u32_grp */

static void grp_case(uint32_t v, const char *want)
{
    char buf[20];
    fmt_t f;
    fmt_init(&f, buf, sizeof buf);
    fmt_u32_grp(&f, v, '.');
    CHECK_STR(buf, want);
}

TEST(fmt_u32_grp_inserts_dots)
{
    grp_case(0U, "0");
    grp_case(999U, "999");
    grp_case(1000U, "1.000");
    grp_case(98500U, "98.500");
    grp_case(1234567U, "1.234.567");
    grp_case(4294967295U, "4.294.967.295");
}

/* ----------------------------------------------------------------- nv_log */

#define N 16U

static void scan(const uint8_t *st, const uint32_t *seq, uint8_t want_best, uint8_t want_next)
{
    uint8_t best = 99, next = 99;
    nv_log_scan(st, seq, (uint8_t)N, &best, &next);
    CHECK_EQ(best, want_best);
    CHECK_EQ(next, want_next);
}

TEST(nv_log_scan_picks_highest_seq)
{
    uint8_t st[N] = {NV_LOG_OK, NV_LOG_OK, NV_LOG_OK};
    uint32_t seq[N] = {5, 7, 6};
    scan(st, seq, 1, 3);
}

TEST(nv_log_scan_tie_takes_later)
{
    uint8_t st[N] = {NV_LOG_OK, NV_LOG_BAD, NV_LOG_OK};
    uint32_t seq[N] = {5, 0, 5};
    scan(st, seq, 2, 3);
}

TEST(nv_log_scan_blank_hole_and_full)
{
    uint8_t st[N] = {NV_LOG_OK, NV_LOG_BLANK, NV_LOG_OK};
    uint32_t seq[N] = {1, 0, 2};
    scan(st, seq, 2, 3);

    uint8_t blank[N] = {0};
    scan(blank, seq, (uint8_t)N, 0);

    uint8_t ok[N];
    uint32_t sq[N];
    for (uint32_t k = 0; k < N; k++) {
        ok[k] = NV_LOG_OK;
        sq[k] = k + 1U;
    }
    scan(ok, sq, 15, 16);

    uint8_t bad[N];
    for (uint32_t k = 0; k < N; k++) {
        bad[k] = NV_LOG_BAD;
    }
    scan(bad, seq, (uint8_t)N, (uint8_t)N);
}

static void plan_case(uint8_t next, bool urgent, bool mains_ok, app_err_t want_err, bool want_erase,
                      uint8_t want_slot)
{
    bool erase = !want_erase;
    uint8_t slot = 99;
    CHECK_EQ(nv_log_plan(next, (uint8_t)N, urgent, mains_ok, &erase, &slot), want_err);
    if (want_err == APP_OK) {
        CHECK_EQ(erase, want_erase);
        CHECK_EQ(slot, want_slot);
    }
}

TEST(nv_log_plan_normal_erases_at_last_slot)
{
    plan_case(0, false, true, APP_OK, false, 0);
    plan_case(14, false, true, APP_OK, false, 14);
    plan_case(15, false, true, APP_OK, true, 0);
    plan_case(16, false, true, APP_OK, true, 0);
}

TEST(nv_log_plan_urgent_never_erases)
{
    plan_case(15, true, true, APP_OK, false, 15);
    plan_case(16, true, true, APP_ERR_FULL, false, 0);
    plan_case(15, true, false, APP_OK, false, 15);      /* khẩn không xét điện lưới (vừa mất điện) */
    plan_case(16, true, false, APP_ERR_FULL, false, 0);
}

TEST(nv_log_plan_erase_waits_for_mains)
{
    plan_case(15, false, false, APP_ERR_BUSY, false, 0);   /* phải xóa mà điện chưa ổn định: hoãn */
    plan_case(16, false, false, APP_ERR_BUSY, false, 0);
    plan_case(0, false, false, APP_OK, false, 0);          /* không phải xóa: ghi luôn */
    plan_case(14, false, false, APP_OK, false, 14);
}

TEST(nv_log_redo_last_slot_used_or_pending)
{
    CHECK(!nv_log_redo(0, (uint8_t)N, false));
    CHECK(!nv_log_redo(14, (uint8_t)N, false));
    CHECK(!nv_log_redo(15, (uint8_t)N, false));   /* ô cuối còn trắng: ghi định kỳ sẽ xóa, không cần ghi bù */
    CHECK(nv_log_redo(16, (uint8_t)N, false));    /* ô cuối đã dùng (ghi khẩn hoặc xóa hỏng): ghi bù */
    CHECK(nv_log_redo(0, (uint8_t)N, true));      /* còn REQ_KWH chưa ghi được */
    CHECK(nv_log_redo(16, (uint8_t)N, true));
}

/* Vòng T_Storage (svc_storage_task) qua hai hàm thuần: mỗi vòng, nv_log_redo → ghi bắt buộc theo nv_log_plan; không xong
 * (APP_ERR_BUSY hoặc lỗi) thì còn chờ, vòng sau thử lại. Trả next sau vòng; *pending cập nhật như svc_storage. */
static uint8_t loop_step(uint8_t next, bool *pending, bool mains_ok, bool write_ok)
{
    if (!nv_log_redo(next, (uint8_t)N, *pending)) {
        return next;
    }
    bool erase = false;
    uint8_t slot = 99;
    const app_err_t e = nv_log_plan(next, (uint8_t)N, false, mains_ok, &erase, &slot);
    if (e != APP_OK) {
        *pending = true;
        return next;
    }
    *pending = !write_ok;
    return (uint8_t)(slot + 1U);   /* ô ghi hỏng vẫn tính là đã dùng */
}

TEST(nv_log_reclaim_after_urgent_last_slot)
{
    /* Khởi động sau ghi khẩn vào ô 15: không xóa khi chưa có điện ổn định (I1), xóa ở vòng đầu có điện ổn định */
    bool pending = false;
    uint8_t next = 16;
    next = loop_step(next, &pending, false, true);
    next = loop_step(next, &pending, false, true);
    CHECK_EQ(next, 16);
    CHECK(pending);
    next = loop_step(next, &pending, true, true);
    CHECK_EQ(next, 1);
    CHECK(!pending);
    next = loop_step(next, &pending, true, true);
    CHECK_EQ(next, 1);   /* xong: không ghi thêm */

    /* Sụt áp không reset (M4): ghi khẩn vào ô 15 → ô cuối đã dùng → ghi bù khi điện ổn định lại */
    bool erase = true;
    uint8_t slot = 99;
    CHECK_EQ(nv_log_plan(15, (uint8_t)N, true, false, &erase, &slot), APP_OK);
    CHECK_EQ(slot, 15);
    next = 16;
    pending = false;
    next = loop_step(next, &pending, false, true);
    CHECK_EQ(next, 16);
    next = loop_step(next, &pending, true, true);
    CHECK_EQ(next, 1);
}

TEST(nv_log_forced_retries_until_written)
{
    /* REQ_KWH khi ô kế tiếp 15 và điện chưa ổn định (M5): không xóa, giữ yêu cầu */
    bool pending = true;
    uint8_t next = 15;
    next = loop_step(next, &pending, false, true);
    CHECK_EQ(next, 15);
    CHECK(pending);
    /* Điện ổn định nhưng ghi hỏng: ô 0 đã dùng, còn chờ, vòng sau ghi ô 1 */
    next = loop_step(next, &pending, true, false);
    CHECK_EQ(next, 1);
    CHECK(pending);
    next = loop_step(next, &pending, false, true);   /* không phải xóa: ghi luôn, không cần điện ổn định */
    CHECK_EQ(next, 2);
    CHECK(!pending);
}

/* ----------------------------------------------------------------- tvec_word */

TEST(tvec_word_reads_words)
{
    tvec_t v = {0};
    strcpy(v.line, "n  quat  den_ban\r\n");
    char w[12];
    CHECK(tvec_word(&v, 0, w, sizeof w));
    CHECK_STR(w, "quat");
    CHECK(tvec_word(&v, 1, w, sizeof w));
    CHECK_STR(w, "den_ban");
    CHECK(!tvec_word(&v, 2, w, sizeof w));
    CHECK(!tvec_word(&v, 1, w, 5));
    strcpy(v.line, "n\n");
    CHECK(!tvec_word(&v, 0, w, sizeof w));
    int64_t x[3];
    strcpy(v.line, "c TEN 7\n");
    CHECK_EQ(tvec_ints(&v, x, 3), 0);
}
