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
} tally_t;

/* Gọi step theo nhịp 50 ms từ t0 tới t1 (gồm cả hai đầu), cộng dồn số hành động. */
static void run(ui_btn_t *b, tally_t *c, bool learn, bool sel, uint32_t t0, uint32_t t1)
{
    for (uint32_t t = t0; t <= t1; t += TICK) {
        ui_btn_act_t a = ui_btn_step(b, learn, sel, t);
        if (a == UI_BTN_NONE) {
            continue;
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

TEST(ui_btn_debounce)
{
    ui_btn_t b; tally_t c; start(&b, &c);
    run(&b, &c, false, true, 1000, 1050);                 /* đè 50 ms */
    run(&b, &c, false, false, 1100, 1150);                /* nhả ở 1100: sinh SHORT */
    run(&b, &c, false, true, 1200, 1250);                 /* đè lại sau 100 ms nhả */
    run(&b, &c, false, false, 1300, 1600);
    CHECK_EQ(c.n_short_sel, 1);
}
