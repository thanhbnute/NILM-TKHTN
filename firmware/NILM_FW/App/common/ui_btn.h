/* ui_btn.h — Nhận dạng thao tác 2 nút Học/Chọn: bấm nhanh, giữ 5 s, giữ 2 nút
 * Lớp      : common
 * Vào/Ra   : mức 2 nút + cạnh xuống (EXTI) từ lần gọi trước + mốc ms → hành động (ui_btn_act_t); đếm ngược đang hiện
 *            (ui_hold_t, số giây còn lại). Cạnh xuống ở nút đang coi là đè = đã nhả rồi đè lại: bấm nhanh liên tục
 *            không bao giờ cộng dồn thành giữ
 * Gọi từ   : svc_ui (T_UI), gọi mỗi UI_BTN_POLL_MS khi có nút đè, mỗi UI_PERIOD_MS khi không
 * Dùng chung: hàm thuần, không RTOS/HAL/biến static; bên gọi giữ ui_btn_t và chỉ một task dùng nó
 * Lỗi      : không có (không trả lỗi)
 * Hằng số  : UI_BTN_DEBOUNCE_MS, UI_BTN_EDGE_MS, UI_BTN_HOLD_START_MS, UI_BTN_HOLD_MS, UI_BTN_POLL_MS
 * Cách thử : test_ui_btn.c (bấm nhanh, giữ 5 s, 2 nút, khởi động kẹt nút, chống dội; mô phỏng vòng T_UI bấm 7 Hz và
 *            4–5 Hz: đếm đủ, không bao giờ đếm ngược hay xóa) */
#ifndef UI_BTN_H
#define UI_BTN_H

#include <stdbool.h>
#include <stdint.h>

#define UI_BTN_EDGE_LEARN  1U   /* bit cạnh xuống nút Học (= cờ BTN_FLAG(BSP_BTN_LEARN) của svc_ui) */
#define UI_BTN_EDGE_SELECT 2U   /* bit cạnh xuống nút Chọn */

typedef enum {
    UI_BTN_NONE = 0,
    UI_BTN_SHORT_LEARN,    /* nhả Học trước UI_BTN_HOLD_START_MS */
    UI_BTN_SHORT_SELECT,   /* nhả Chọn trước UI_BTN_HOLD_START_MS */
    UI_BTN_ERASE_KWH,      /* giữ Chọn một mình đủ UI_BTN_HOLD_MS (đúng 1 lần mỗi lần giữ) */
    UI_BTN_ERASE_LEARN     /* giữ cả 2 nút đủ UI_BTN_HOLD_MS tính từ nút thứ hai (đúng 1 lần) */
} ui_btn_act_t;

typedef enum {
    UI_HOLD_NONE = 0,      /* không có đếm ngược */
    UI_HOLD_KWH,           /* đang đếm ngược xóa kWh (Chọn một mình, từ UI_BTN_HOLD_START_MS) */
    UI_HOLD_LEARN          /* đang đếm ngược xóa tập học (2 nút, từ lúc nút thứ hai đè) */
} ui_hold_t;

typedef struct {
    uint32_t t0;           /* mốc ms: lúc đè (1 nút) hoặc lúc nút thứ hai đè (2 nút) */
    uint32_t t_up;         /* mốc ms lần cuối nhận là cả 2 nút nhả (chống dội lúc nhả) */
    uint8_t  st;           /* trạng thái nội bộ */
} ui_btn_t;

/* Trạng thái "chờ nhả hết": mọi nút bị bỏ qua cho tới khi thấy cả 2 nút cùng nhả
 * (khởi động lúc nút kẹt thì không bao giờ xóa) */
void ui_btn_init(ui_btn_t *b);

/* Gọi theo nhịp; down = nút đang đè; edges = các bit UI_BTN_EDGE_* của cạnh xuống từ lần gọi trước (0 nếu không biết).
 * Trả hành động xảy ra ở lần gọi này (thường NONE). Mốc now_ms 32 bit được phép tràn (trừ không dấu) */
ui_btn_act_t ui_btn_step(ui_btn_t *b, bool learn_down, bool select_down, uint8_t edges, uint32_t now_ms);

/* Đếm ngược đang hiện ở mốc now_ms. left_s PHẢI khác NULL; chỉ được ghi khi kết quả khác UI_HOLD_NONE.
 * left_s = (UI_BTN_HOLD_MS − đã giữ + 999) / 1000, tức 1…4 khi Chọn một mình, 1…5 khi 2 nút */
ui_hold_t ui_btn_hold(const ui_btn_t *b, uint32_t now_ms, uint8_t *left_s);

#endif
