/* ui_btn.c — Nhận dạng thao tác 2 nút Học/Chọn: bấm nhanh, giữ 5 s, giữ 2 nút
 * Lớp      : common
 * Vào/Ra   : mức 2 nút + cạnh xuống từ lần gọi trước + mốc ms → hành động; đếm ngược đang hiện
 * Gọi từ   : svc_ui (T_UI)
 * Dùng chung: hàm thuần, không biến static; bên gọi giữ ui_btn_t
 * Lỗi      : không có
 * Hằng số  : UI_BTN_DEBOUNCE_MS, UI_BTN_EDGE_MS, UI_BTN_HOLD_START_MS, UI_BTN_HOLD_MS
 * Cách thử : test_ui_btn.c */
#include "ui_btn.h"

#include "app_config.h"

/* Giá trị ST_LEARN/ST_SELECT/ST_BOTH trùng mặt nạ cạnh của (các) nút đang đè, nên (edges & st) là cạnh ở nút đó */
enum {
    ST_IDLE = 0,                                       /* cả 2 nút nhả, sẵn sàng */
    ST_LEARN = UI_BTN_EDGE_LEARN,                      /* chỉ Học đè */
    ST_SELECT = UI_BTN_EDGE_SELECT,                    /* chỉ Chọn đè */
    ST_BOTH = UI_BTN_EDGE_LEARN | UI_BTN_EDGE_SELECT,  /* 2 nút đè, đang đếm ngược xóa tập học */
    ST_WAIT = 4,   /* chờ thấy cả 2 nút nhả (sau init) */
    ST_DONE = 8    /* đã xong một lần giữ/hủy/bỏ qua: chờ cả 2 nút nhả */
};

void ui_btn_init(ui_btn_t *b)
{
    b->t0 = 0U;
    b->t_up = 0U;
    b->st = ST_WAIT;
}

static uint32_t elapsed(uint32_t now, uint32_t t)
{
    return (uint32_t)(now - t);
}

/* Nhận lần nhả của 1 nút (st = ST_LEARN/ST_SELECT): bấm nhanh nếu đè chưa tới UI_BTN_HOLD_START_MS; về ST_IDLE */
static ui_btn_act_t release(ui_btn_t *b, uint32_t now_ms)
{
    ui_btn_act_t act = UI_BTN_NONE;
    if (elapsed(now_ms, b->t0) < UI_BTN_HOLD_START_MS) {
        act = (b->st == ST_SELECT) ? UI_BTN_SHORT_SELECT : UI_BTN_SHORT_LEARN;
    }
    b->st = ST_IDLE;
    b->t_up = now_ms;
    return act;
}

ui_btn_act_t ui_btn_step(ui_btn_t *b, bool learn_down, bool select_down, uint8_t edges, uint32_t now_ms)
{
    ui_btn_act_t act = UI_BTN_NONE;
    const bool any = learn_down || select_down;
    const bool both = learn_down && select_down;
    const uint32_t held = elapsed(now_ms, b->t0);

    /* Cạnh xuống mới ở nút đang coi là đè, quá UI_BTN_EDGE_MS sau lúc đè: giữa 2 lần gọi đã nhả (không thấy) rồi đè
     * lại. Lần đè cũ kết thúc ở đây (giữ 2 nút thì hủy); lần đè mới chỉ tính từ lần gọi sau nếu vẫn thấy đè, nên dội
     * lúc nhả không thành lần bấm và bấm nhanh liên tục không bao giờ cộng dồn thành giữ */
    if ((edges & b->st & (uint8_t)ST_BOTH) != 0U && held >= UI_BTN_EDGE_MS) {
        if (b->st == ST_BOTH) {
            b->st = ST_DONE;
            return UI_BTN_NONE;
        }
        return release(b, now_ms);
    }

    switch (b->st) {
    case ST_WAIT:
    case ST_DONE:
        if (!any) {
            b->st = ST_IDLE;
            b->t_up = now_ms;
        }
        break;

    case ST_IDLE:
        /* đè lại ngay sau lúc nhả (< UI_BTN_DEBOUNCE_MS): dội lúc nhả, bỏ lần đọc này */
        if (any && elapsed(now_ms, b->t_up) >= UI_BTN_DEBOUNCE_MS) {
            b->t0 = now_ms;
            b->st = both ? ST_BOTH : (select_down ? ST_SELECT : ST_LEARN);
        }
        break;

    case ST_LEARN:
    case ST_SELECT:
        if (both) {                       /* thêm nút thứ hai: đếm xóa tập học từ lúc này */
            b->t0 = now_ms;
            b->st = ST_BOTH;
        } else if ((b->st == ST_SELECT) ? select_down : learn_down) {
            /* giữ Học một mình: không làm gì, kể cả quá UI_BTN_HOLD_START_MS */
            if (b->st == ST_SELECT && held >= UI_BTN_HOLD_MS) {
                act = UI_BTN_ERASE_KWH;
                b->st = ST_DONE;
            }
        } else if (any) {                 /* đổi nút (nút này nhả, nút kia đè): bỏ */
            b->st = ST_DONE;
        } else if (held >= UI_BTN_DEBOUNCE_MS) {   /* nhả; sớm hơn thì có thể đọc giữa lúc dội: đợi lần sau */
            act = release(b, now_ms);
        }
        break;

    case ST_BOTH:
        if (!both) {                      /* nhả một nút hoặc cả hai: hủy */
            b->st = ST_DONE;
        } else if (held >= UI_BTN_HOLD_MS) {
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
