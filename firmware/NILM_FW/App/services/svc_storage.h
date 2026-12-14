/* svc_storage.h — Lưu hiệu chuẩn vào flash nội (2 trang A/B ghi luân phiên), vòng lặp T_Storage
 * Lớp      : services
 * Vào/Ra   : vào yêu cầu ghi qua hàng đợi q_storage; ra bản ghi nv_record ở NV_CAL_A_ADDR / NV_CAL_B_ADDR
 * Gọi từ   : app_main_init (load_calib qua svc_calib_init, trước RTOS); T_Comm (request_save_calib);
 *            T_Storage (svc_storage_task)
 * Dùng chung: q_storage (app_main tạo); s_seq, s_next_slot chỉ T_Storage ghi sau khi RTOS chạy;
 *            s_stats đọc không khóa (từng trường 32 bit)
 * Lỗi      : hàng đợi đầy → APP_ERR_FULL; xóa/ghi/kiểm lại hỏng → s_stats.errors++, giữ trang cũ còn tốt.
 *            Xóa 1 trang dừng CPU 20–40 ms (F3): T_Measure mất 1–2 khung, đếm ở "ovr"
 * Hằng số  : NV_CAL_A_ADDR, NV_CAL_B_ADDR, NV_TYPE_CALIB, STORAGE_QUEUE_DEPTH
 * Cách thử : "cal set …" → "cal save" → reset → "cal"; "stat" xem st_save/st_err */
#ifndef SVC_STORAGE_H
#define SVC_STORAGE_H

#include <stdint.h>

#include "cmsis_os2.h"

#include "app_err.h"
#include "dsp_calib.h"

#define SVC_STORAGE_REQ_CALIB 1U   /* yêu cầu ghi hiệu chuẩn đang dùng */

typedef struct {
    uint32_t saves;      /* số lần ghi thành công */
    uint32_t errors;     /* số lần xóa/ghi/kiểm lại hỏng */
    uint32_t seq;        /* số thứ tự bản ghi mới nhất */
    uint8_t last_err;    /* app_err_t của lần ghi gần nhất */
} svc_storage_stats_t;

/* Nhận hàng đợi yêu cầu (phần tử 1 B). Gọi 1 lần từ app_main trước khi RTOS chạy. */
void svc_storage_bind(osMessageQueueId_t q_storage);

/* Đọc 2 trang A/B, chọn bản hợp lệ có seq lớn hơn. APP_ERR_EMPTY nếu chưa từng lưu, APP_ERR_CRC nếu hỏng. */
APP_MUST_CHECK app_err_t svc_storage_load_calib(dsp_calib_t *c);

/* Xếp yêu cầu ghi hiệu chuẩn đang dùng; T_Storage ghi sau đó. APP_ERR_FULL nếu hàng đợi đầy. */
APP_MUST_CHECK app_err_t svc_storage_request_save_calib(void);

/* Chép bộ đếm */
void svc_storage_stats(svc_storage_stats_t *st);

/* Thân task T_Storage */
void svc_storage_task(void *arg);

#endif
