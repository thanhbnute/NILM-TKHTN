/* nv_log.h — Chọn ô trong trang flash nhật ký gồm n ô ghi tuần tự (chỉ tính toán, không đụng flash)
 * Lớp      : common
 * Vào/Ra   : trạng thái và seq của n ô → ô mới nhất (best), ô trắng kế tiếp (next); kế hoạch ghi/xóa
 * Gọi từ   : svc_storage (trang 63: kWh, tiền)
 * Dùng chung: không có trạng thái; chỉ T_Storage dùng
 * Lỗi      : nv_log_plan trả APP_ERR_FULL khi ghi khẩn mà trang đã hết ô (khẩn không được xóa)
 * Hằng số  : NV_LOG_BLANK, NV_LOG_BAD, NV_LOG_OK
 * Cách thử : test_civil.c (nv_log_scan_*, nv_log_plan_*); rút phích thật khi chạy trên mạch */
#ifndef NV_LOG_H
#define NV_LOG_H

#include <stdbool.h>
#include <stdint.h>

#include "app_err.h"

#define NV_LOG_BLANK 0U   /* ô trắng (toàn 0xFF) */
#define NV_LOG_BAD   1U   /* có dữ liệu nhưng hỏng: CRC, kiểu, dải */
#define NV_LOG_OK    2U

/* st[k] ∈ {NV_LOG_*}, seq[k] chỉ có nghĩa khi st[k] == NV_LOG_OK.
 * best = ô OK có seq lớn nhất (seq bằng nhau lấy ô đứng sau); không có ô OK thì n.
 * next = ô ngay sau ô không BLANK cuối cùng (ô hỏng cũng tính là đã dùng, không ghi đè); cả trang BLANK thì 0. */
void nv_log_scan(const uint8_t *st, const uint32_t *seq, uint8_t n, uint8_t *best, uint8_t *next);

/* Kế hoạch ghi một bản ghi. Khẩn: next < n thì ghi ô next, không xóa; ngược lại APP_ERR_FULL.
 * Thường: next ≥ n − 1 thì xóa trang rồi ghi ô 0 (chừa ô cuối cho ghi khẩn); ngược lại ghi ô next. */
APP_MUST_CHECK app_err_t nv_log_plan(uint8_t next, uint8_t n, bool urgent, bool *erase, uint8_t *slot);

#endif
