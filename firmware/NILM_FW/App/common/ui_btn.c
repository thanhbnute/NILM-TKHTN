/* ui_btn.c — Nhận dạng thao tác 2 nút Học/Chọn: bấm nhanh, giữ 5 s, giữ 2 nút
 * Lớp      : common
 * Vào/Ra   : trạng thái 2 nút + mốc ms → hành động; đếm ngược đang hiện
 * Gọi từ   : svc_ui (T_UI)
 * Dùng chung: hàm thuần, không biến static; bên gọi giữ ui_btn_t
 * Lỗi      : không có
 * Hằng số  : UI_BTN_DEBOUNCE_MS, UI_BTN_HOLD_START_MS, UI_BTN_HOLD_MS
 * Cách thử : test_ui_btn.c */
#include "ui_btn.h"

#include "app_config.h"

enum {
    ST_WAIT = 0,   /* chờ thấy cả 2 nút nhả (sau init) */
    ST_IDLE,       /* cả 2 nút nhả, sẵn sàng */
    ST_LEARN,      /* chỉ Học đè */
    ST_SELECT,     /* chỉ Chọn đè */
    ST_BOTH,       /* 2 nút đè, đang đếm ngược xóa tập học */
    ST_DONE        /* đã xong một lần giữ/hủy/bỏ qua: chờ cả 2 nút nhả */
};

void ui_btn_init(ui_btn_t *b)
{
    b->t0 = 0U;
    b->t_short = 0U;
    b->st = ST_WAIT;
    b->has_short = 0U;
}

static uint32_t elapsed(uint32_t now, uint32_t t)
{
    return (uint32_t)(now - t);
}

ui_btn_act_t ui_btn_step(ui_btn_t *b, bool learn_down, bool select_down, uint32_t now_ms)
{
    ui_btn_act_t act = UI_BTN_NONE;
    bool any = learn_down || select_down;
    bool both = learn_down && select_down;

    switch (b->st) {
    case ST_WAIT:
    case ST_DONE:
        if (!any) {
            b->st = ST_IDLE;
        }
        break;

    case ST_IDLE:
        if (!any) {
            break;
        }
        if (b->has_short != 0U && elapsed(now_ms, b->t_short) < UI_BTN_DEBOUNCE_MS) {
            b->st = ST_DONE;   /* dội: bỏ cả lần bấm này, kể cả lúc nhả */
            break;
        }
        b->t0 = now_ms;
        b->st = both ? ST_BOTH : (select_down ? ST_SELECT : ST_LEARN);
        break;

    case ST_LEARN:
    case ST_SELECT:
        if (both) {                       /* thêm nút thứ hai: đếm xóa tập học từ lúc này */
            b->t0 = now_ms;
            b->st = ST_BOTH;
        } else if (b->st == ST_SELECT && select_down) {
            if (elapsed(now_ms, b->t0) >= UI_BTN_HOLD_MS) {
                act = UI_BTN_ERASE_KWH;
                b->st = ST_DONE;
            }
        } else if (b->st == ST_LEARN && learn_down) {
            /* giữ Học một mình: không làm gì, kể cả quá UI_BTN_HOLD_START_MS */
        } else if (any) {                 /* đổi nút (nút này nhả, nút kia đè): bỏ */
            b->st = ST_DONE;
        } else {                          /* nhả */
            if (elapsed(now_ms, b->t0) < UI_BTN_HOLD_START_MS) {
                act = (b->st == ST_SELECT) ? UI_BTN_SHORT_SELECT : UI_BTN_SHORT_LEARN;
                b->t_short = now_ms;
                b->has_short = 1U;
            }
            b->st = ST_IDLE;
        }
        break;

    case ST_BOTH:
        if (!both) {                      /* nhả một nút hoặc cả hai: hủy */
            b->st = ST_DONE;
        } else if (elapsed(now_ms, b->t0) >= UI_BTN_HOLD_MS) {
            act = UI_BTN_ERASE_LEARN;
            b->st = ST_DONE;
        }
        break;

    default:
        b->st = ST_WAIT;
        break;
    }
    return act;
}

ui_hold_t ui_btn_hold(const ui_btn_t *b, uint32_t now_ms, uint8_t *left_s)
{
    uint32_t held = elapsed(now_ms, b->t0);
    ui_hold_t kind;

    if (b->st == ST_BOTH) {
        kind = UI_HOLD_LEARN;
    } else if (b->st == ST_SELECT && held >= UI_BTN_HOLD_START_MS) {
        kind = UI_HOLD_KWH;
    } else {
        return UI_HOLD_NONE;
    }
    if (held >= UI_BTN_HOLD_MS) {
        return UI_HOLD_NONE;              /* đã tới hạn, sắp/đã sinh hành động */
    }
    *left_s = (uint8_t)((UI_BTN_HOLD_MS - held + 999U) / 1000U);
    return kind;
}
