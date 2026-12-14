/* svc_calib.h — Hằng số hiệu chuẩn đang dùng (bản trong RAM), nạp từ flash lúc khởi động
 * Lớp      : services
 * Vào/Ra   : vào bản ghi flash (qua svc_storage) hoặc lệnh "cal set"; ra dsp_calib_t cho svc_meas, svc_cli
 * Gọi từ   : app_main_init (init, trước RTOS); T_Measure (get mỗi khung); T_Comm (get/set); T_Storage (get khi ghi)
 * Dùng chung: s_cal (12 B) đọc/ghi trong vùng găng taskENTER_CRITICAL (sau khi RTOS chạy)
 * Lỗi      : set ngoài dải → APP_ERR_RANGE, giữ giá trị cũ; flash không có bản hợp lệ → dùng mặc định
 * Hằng số  : DSP_CALIB_* (dsp_calib.h)
 * Cách thử : lệnh "cal", "cal set", "cal save", "cal default"; reset rồi "cal" phải ra giá trị đã save */
#ifndef SVC_CALIB_H
#define SVC_CALIB_H

#include <stdbool.h>

#include "app_err.h"
#include "dsp_calib.h"

/* Nạp hiệu chuẩn từ flash; không có bản hợp lệ thì dùng mặc định. Gọi 1 lần trước khi RTOS chạy. */
void svc_calib_init(void);

/* Chép hiệu chuẩn đang dùng vào c */
void svc_calib_get(dsp_calib_t *c);

/* Thay hiệu chuẩn đang dùng (chưa ghi flash: dùng lệnh "cal save"). APP_ERR_RANGE nếu ngoài dải. */
APP_MUST_CHECK app_err_t svc_calib_set(const dsp_calib_t *c);

/* Về giá trị mặc định (chưa ghi flash) */
void svc_calib_set_default(void);

/* true nếu đang dùng giá trị mặc định (chưa hiệu chuẩn hoặc flash hỏng) */
bool svc_calib_is_default(void);

/* Kết quả nạp flash lúc khởi động: APP_OK, APP_ERR_EMPTY (chưa từng lưu) hoặc APP_ERR_CRC */
APP_MUST_CHECK app_err_t svc_calib_load_result(void);

#endif
