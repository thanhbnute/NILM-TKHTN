/* svc_capture.h — Chụp CAPTURE_FRAMES khung mẫu thô liền nhau vào RAM để gửi về PC (thay oscilloscope)
 * Lớp      : services
 * Vào/Ra   : vào các cặp mẫu từ T_Measure; ra bộ đệm CAPTURE_FRAMES × 64 cặp (u32: V bit 11:0, I bit 27:16)
 * Gọi từ   : T_Comm (arm, ready, release); T_Measure (feed)
 * Dùng chung: s_state đổi theo một chiều IDLE →(T_Comm) ARMED →(T_Measure) FULL →(T_Comm) IDLE, ghi bằng
 *            __atomic có thứ tự release/acquire; s_buf chỉ T_Measure ghi khi ARMED, chỉ T_Comm đọc khi FULL
 * Lỗi      : arm khi đang chụp → APP_ERR_BUSY
 * Hằng số  : CAPTURE_FRAMES (app_config.h)
 * Cách thử : lệnh "cap" rồi nilm_uart.py capture vẽ dạng sóng */
#ifndef SVC_CAPTURE_H
#define SVC_CAPTURE_H

#include <stdbool.h>
#include <stdint.h>

#include "app_err.h"

/* Bắt đầu chụp từ khung kế tiếp. APP_ERR_BUSY nếu đang chụp dở. */
APP_MUST_CHECK app_err_t svc_capture_arm(void);

/* T_Measure đưa n cặp mẫu của khung vừa xong; không làm gì nếu chưa arm hoặc đã đầy */
void svc_capture_feed(const uint32_t *pairs, uint16_t n);

/* true nếu đã chụp đủ: *pairs trỏ bộ đệm, *n = số cặp. Dữ liệu giữ nguyên tới khi release. */
bool svc_capture_ready(const uint32_t **pairs, uint16_t *n);

/* Trả bộ đệm sau khi gửi xong */
void svc_capture_release(void);

#endif
