/* test_ui_btn.c — Test PC cho ui_btn: bấm nhanh, giữ 5 s xóa kWh, giữ 2 nút xóa tập học (firmware v1.2). */
#include <stdbool.h>
#include <stdint.h>

#include "app_config.h"
#include "tcheck.h"
#include "ui_btn.h"

#define TICK 50U

typedef struct {
    ui_btn_act_t last;     /* hành động cuối khác NONE */
    uint32_t n_short_sel, n_short_learn, n_erase_kwh, n_erase_learn;
    uint32_t t_erase_kwh;  /* thời điểm ERASE_KWH đầu tiên */
    bool pl, ps;           /* mức Học/Chọn ở lần gọi trước (để sinh cạnh xuống) */
} tally_t;

static void tally(tally_t *c, ui_btn_act_t a, uint32_t t)
{
    if (a == UI_BTN_NONE) {
        return;
    }
    c->last = a;
    if (a == UI_BTN_SHORT_SELECT) { c->n_short_sel++; }
    if (a == UI_BTN_SHORT_LEARN) { c->n_short_learn++; }
    if (a == UI_BTN_ERASE_KWH) {
        if (c->n_erase_kwh == 0U) { c->t_erase_kwh = t; }
        c->n_erase_kwh++;
    }
    if (a == UI_BTN_ERASE_LEARN) { c->n_erase_learn++; }
}

/* Một lần gọi với cạnh e cho trước (UI_BTN_EDGE_*), cộng dồn hành động */
static void one(ui_btn_t *b, tally_t *c, bool learn, bool sel, uint8_t e, uint32_t t)
{
    tally(c, ui_btn_step(b, learn, sel, e, t), t);
    c->pl = learn;
    c->ps = sel;
}

/* Gọi step theo nhịp 50 ms từ t0 tới t1 (gồm cả hai đầu), cộng dồn số hành động. Cạnh xuống sinh tự động khi mức đổi
 * từ nhả sang đè giữa 2 nhịp (như EXTI đánh thức T_UI lúc đè) */
static void run(ui_btn_t *b, tally_t *c, bool learn, bool sel, uint32_t t0, uint32_t t1)
{
    for (uint32_t t = t0; t <= t1; t += TICK) {
        const uint8_t e = (uint8_t)(((learn && !c->pl) ? UI_BTN_EDGE_LEARN : 0U) |
                                    ((sel && !c->ps) ? UI_BTN_EDGE_SELECT : 0U));
        one(b, c, learn, sel, e, t);
    }
}

static void start(ui_btn_t *b, tally_t *c)
{
    *c = (tally_t){0};
    ui_btn_init(b);
    run(b, c, false, false, 0, 100);   /* thấy cả 2 nút nhả */
}

TEST(ui_btn_short_select)
{
    ui_btn_t b; tally_t c; start(&b, &c);
    run(&b, &c, false, true, 1000, 1150);                 /* đè 200 ms (4 nhịp) */
    CHECK_EQ(c.n_short_sel, 0);                           /* chưa sinh khi đang đè */
    run(&b, &c, false, false, 1200, 1300);
    CHECK_EQ(c.n_short_sel, 1);
    CHECK_EQ(c.n_short_learn + c.n_erase_kwh + c.n_erase_learn, 0);
}

TEST(ui_btn_short_learn)
{
    ui_btn_t b; tally_t c; start(&b, &c);
    run(&b, &c, true, false, 1000, 1150);
    run(&b, &c, false, false, 1200, 1300);
    CHECK_EQ(c.n_short_learn, 1);
    CHECK_EQ(c.n_short_sel + c.n_erase_kwh + c.n_erase_learn, 0);
}

TEST(ui_btn_hold_select_erases_kwh_once)
{
    ui_btn_t b; tally_t c; start(&b, &c);
    run(&b, &c, false, true, 1000, 7000);                 /* đè 6000 ms */
    CHECK_EQ(c.n_erase_kwh, 1);
    CHECK(c.t_erase_kwh >= 1000U + UI_BTN_HOLD_MS);
    uint32_t before = c.n_short_sel + c.n_short_learn + c.n_erase_learn;
    run(&b, &c, false, false, 7050, 7300);                /* nhả: không sinh gì thêm */
    CHECK_EQ(c.n_erase_kwh, 1);
    CHECK_EQ(c.n_short_sel + c.n_short_learn + c.n_erase_learn, before);
    CHECK_EQ(before, 0);
}

TEST(ui_btn_hold_4900_cancels)
{
    ui_btn_t b; tally_t c; start(&b, &c);
    run(&b, &c, false, true, 1000, 5850);                 /* đè 4900 ms: 1000..5900 chưa nhả */
    run(&b, &c, false, false, 5900, 6200);
    CHECK(c.last == UI_BTN_NONE);
}

TEST(ui_btn_countdown)
{
    ui_btn_t b; tally_t c; start(&b, &c);
    uint8_t left = 99;
    run(&b, &c, false, true, 1000, 1750);                 /* nhịp cuối 1750 => đã giữ 750 */
    CHECK(ui_btn_hold(&b, 1800, &left) == UI_HOLD_NONE);  /* 800 ms */
    run(&b, &c, false, true, 1800, 2200);
    left = 99;
    CHECK(ui_btn_hold(&b, 2200, &left) == UI_HOLD_KWH);   /* 1200 ms */
    CHECK_EQ(left, 4);
    run(&b, &c, false, true, 2250, 5100);
    CHECK(ui_btn_hold(&b, 5100, &left) == UI_HOLD_KWH);   /* 4100 ms */
    CHECK_EQ(left, 1);
}

TEST(ui_btn_select_then_learn_switches)
{
    ui_btn_t b; tally_t c; start(&b, &c);
    run(&b, &c, false, true, 1000, 3950);                 /* Chọn 3000 ms */
    uint8_t left = 0;
    run(&b, &c, true, true, 4000, 4000);                  /* thêm Học: đếm lại từ đây */
    CHECK(ui_btn_hold(&b, 4000, &left) == UI_HOLD_LEARN); /* ngay, không chờ 1 s */
    CHECK_EQ(left, 5);
    run(&b, &c, true, true, 4050, 9100);                  /* giữ > 5000 ms */
    CHECK_EQ(c.n_erase_kwh, 0);
    CHECK_EQ(c.n_erase_learn, 1);
    run(&b, &c, false, false, 9150, 9400);
    CHECK_EQ(c.n_erase_learn, 1);
    CHECK_EQ(c.n_short_sel + c.n_short_learn, 0);
}

TEST(ui_btn_both_release_early_cancels)
{
    ui_btn_t b; tally_t c; start(&b, &c);
    run(&b, &c, true, true, 1000, 4000);                  /* 2 nút 3000 ms */
    run(&b, &c, false, true, 4050, 4300);                 /* nhả Học, Chọn còn đè */
    run(&b, &c, false, false, 4350, 4600);
    CHECK(c.last == UI_BTN_NONE);
}

TEST(ui_btn_boot_held_ignored)
{
    ui_btn_t b; tally_t c = {0};
    ui_btn_init(&b);
    run(&b, &c, false, true, 0, 10000);                   /* Chọn kẹt 10 s */
    CHECK(c.last == UI_BTN_NONE);
    run(&b, &c, false, false, 10050, 10300);              /* nhả */
    CHECK(c.last == UI_BTN_NONE);
    run(&b, &c, false, true, 11000, 11150);               /* bấm 200 ms */
    run(&b, &c, false, false, 11200, 11300);
    CHECK_EQ(c.n_short_sel, 1);
    CHECK_EQ(c.n_erase_kwh + c.n_erase_learn, 0);
}

/* Dội lúc đè và lúc nhả (đọc ngay sau từng cạnh, như khi OLED lỗi không có 25 ms vẽ): chỉ 1 SHORT_SELECT.
 * (Bản v1.2 đầu: "2 lần bấm cách nhau 100 ms chỉ ra 1" — nay đó là bấm 5 Hz thật, phải ra 2: xem ui_btn_taps_4_5hz) */
TEST(ui_btn_debounce)
{
    ui_btn_t b; tally_t c; start(&b, &c);
    one(&b, &c, false, true, UI_BTN_EDGE_SELECT, 1000);  /* đè */
    one(&b, &c, false, false, 0, 1002);                   /* đọc giữa lúc dội thấy nhả: chờ đọc lại */
    one(&b, &c, false, true, UI_BTN_EDGE_SELECT, 1004);   /* cạnh dội < UI_BTN_EDGE_MS: bỏ */
    run(&b, &c, false, true, 1050, 1100);
    CHECK_EQ(c.n_short_sel, 0);
    one(&b, &c, false, false, 0, 1150);                   /* nhả: SHORT */
    one(&b, &c, false, true, UI_BTN_EDGE_SELECT, 1152);   /* dội lúc nhả đọc thấy đè: bỏ */
    one(&b, &c, false, false, 0, 1154);
    run(&b, &c, false, false, 1200, 1600);
    CHECK_EQ(c.n_short_sel, 1);
    CHECK_EQ(c.n_short_learn + c.n_erase_kwh + c.n_erase_learn, 0);
}

/* Dội lúc nhả tới trước khi kịp thấy nhả (đọc thấy đè, có cạnh): kết thúc lần đè (1 SHORT), không mở lần đè mới */
TEST(ui_btn_release_bounce_while_held)
{
    ui_btn_t b; tally_t c; start(&b, &c);
    one(&b, &c, false, true, UI_BTN_EDGE_SELECT, 1000);
    one(&b, &c, false, true, 0, 1075);
    one(&b, &c, false, true, UI_BTN_EDGE_SELECT, 1110);   /* nhả ở ~1108, dội: cạnh xuống, đọc thấy đè */
    CHECK_EQ(c.n_short_sel, 1);
    one(&b, &c, false, false, UI_BTN_EDGE_SELECT, 1135);  /* sau 25 ms vẽ: đã nhả hẳn */
    run(&b, &c, false, false, 1335, 1600);
    CHECK_EQ(c.n_short_sel, 1);
    CHECK_EQ(c.n_erase_kwh, 0);
}

/* Đang giữ 2 nút mà một nút có cạnh xuống mới (đã nhả rồi đè lại giữa 2 lần đọc): hủy, không xóa tập học */
TEST(ui_btn_both_edge_cancels)
{
    ui_btn_t b; tally_t c; start(&b, &c);
    run(&b, &c, true, true, 1000, 3000);
    one(&b, &c, true, true, UI_BTN_EDGE_SELECT, 3020);
    run(&b, &c, true, true, 3050, 9000);
    CHECK(c.last == UI_BTN_NONE);
    uint8_t left = 0;
    CHECK(ui_btn_hold(&b, 9000, &left) == UI_HOLD_NONE);
}

/* ------------------------------------------------ mô phỏng vòng lặp T_UI (rà cuối I1, M1) */

/* Nút Chọn bấm n lần từ 1000 ms, chu kỳ period, đè down ms mỗi lần; bounce: dội 3 cạnh xuống trong 4 ms đầu */
typedef struct {
    uint32_t period, down, n, draw;   /* draw: ms vẽ + gửi OLED sau mỗi lần gọi (0 = OLED lỗi) */
    bool bounce;
} tap_t;

static bool tap_level(const tap_t *p, uint32_t t)
{
    if (t < 1000U || (t - 1000U) / p->period >= p->n) {
        return false;
    }
    const uint32_t ph = (t - 1000U) % p->period;
    if (ph >= p->down) {
        return false;
    }
    return !(p->bounce && (ph == 1U || ph == 3U));   /* dội: hở ở 1 ms và 3 ms → cạnh xuống ở 0, 2, 4 ms */
}

/* Một lần gọi ui_btn_step, e = cạnh xuống từ lần gọi trước */
static ui_btn_act_t stepx(ui_btn_t *b, bool l, bool s, uint8_t e, uint32_t t)
{
    return ui_btn_step(b, l, s, e, t);
}

/* Mô phỏng svc_ui_task từng ms: cạnh xuống ở chân (EXTI) đặt cờ và đánh thức ngay; thức thì đọc mức, gọi step với
 * các cờ đã gom, rồi vẽ p->draw ms (cạnh lúc vẽ để lại cờ); chờ UI_BTN_POLL_MS khi nút đè, UI_PERIOD_MS khi không.
 * *n_hold = số lần thức mà ui_btn_hold báo đang đếm ngược */
static void tap_sim(const tap_t *p, tally_t *c, uint32_t *n_hold)
{
    ui_btn_t b;
    *c = (tally_t){0};
    *n_hold = 0;
    ui_btn_init(&b);
    uint8_t flags = 0;
    uint32_t wait = UI_PERIOD_MS, t_wait = 0;
    bool prev = false;
    const uint32_t end = 1000U + p->n * p->period + 2000U;
    for (uint32_t t = 0; t < end; t++) {
        bool lv = tap_level(p, t);
        if (lv && !prev) { flags |= UI_BTN_EDGE_SELECT; }
        prev = lv;
        if (flags == 0U && t - t_wait < wait) {
            continue;                                    /* osThreadFlagsWait chưa trả */
        }
        tally(c, stepx(&b, false, lv, flags, t), t);
        flags = 0;
        uint8_t left;
        if (ui_btn_hold(&b, t, &left) != UI_HOLD_NONE) { (*n_hold)++; }
        wait = lv ? UI_BTN_POLL_MS : UI_PERIOD_MS;
        for (uint32_t k = 0; k < p->draw && t + 1U < end; k++) {
            t++;
            lv = tap_level(p, t);
            if (lv && !prev) { flags |= UI_BTN_EDGE_SELECT; }
            prev = lv;
        }
        t_wait = t;
    }
}

/* Rà cuối I1: Chọn 7 Hz (140 ms, đè 84 ms = 60 %) trong 6 s, OLED vẽ 25 ms, 35 ms hoặc lỗi (0 ms).
 * Mọi lần bấm phải ra đúng 1 SHORT_SELECT (so bằng, không "gần bằng": mô phỏng tất định, thiếu 1 lần là lỗi M1),
 * không bao giờ hiện đếm ngược, không bao giờ xóa kWh */
TEST(ui_btn_fast_taps_7hz_never_hold)
{
    const uint32_t draws[] = {25U, 35U, 0U};
    for (uint32_t i = 0; i < 3U; i++) {
        tap_t p = {140U, 84U, 42U, draws[i], false};
        tally_t c; uint32_t n_hold;
        tap_sim(&p, &c, &n_hold);
        CHECK_EQ(c.n_erase_kwh, 0);
        CHECK_EQ(n_hold, 0);
        CHECK_EQ(c.n_short_sel, p.n);
    }
}

/* Rà cuối M1: 4–5 Hz (các ca reviewer: 250/100, 200/80; thêm đè 60 %) trong 6 s: đếm đủ mọi lần bấm */
TEST(ui_btn_taps_4_5hz_all_counted)
{
    const uint32_t pd[][2] = {{250U, 100U}, {250U, 150U}, {200U, 80U}, {200U, 120U}, {222U, 111U}};
    for (uint32_t i = 0; i < 5U; i++) {
        tap_t p = {pd[i][0], pd[i][1], 6000U / pd[i][0], 25U, false};
        tally_t c; uint32_t n_hold;
        tap_sim(&p, &c, &n_hold);
        CHECK_EQ(c.n_short_sel, p.n);
        CHECK_EQ(c.n_erase_kwh + n_hold, 0);
    }
}

/* Dội lúc đè (3 cạnh xuống trong 4 ms), đè 120 ms, OLED vẽ 25 ms hoặc lỗi: đúng 1 SHORT_SELECT */
TEST(ui_btn_bounce_burst_one_short)
{
    for (uint32_t draw = 0; draw <= 25U; draw += 25U) {
        tap_t p = {1000U, 120U, 1U, draw, true};
        tally_t c; uint32_t n_hold;
        tap_sim(&p, &c, &n_hold);
        CHECK_EQ(c.n_short_sel, 1);
        CHECK_EQ(c.n_short_learn + c.n_erase_kwh + c.n_erase_learn, 0);
    }
}
