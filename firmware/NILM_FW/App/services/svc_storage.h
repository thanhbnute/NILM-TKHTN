/* svc_storage.h — Lưu hiệu chuẩn (trang 60/61 A/B), tập học NILM (trang 62), nhật ký kWh (trang 63); T_Storage
 * Lớp      : services
 * Vào/Ra   : vào yêu cầu ghi qua hàng đợi q_storage; ra bản ghi nv_record ở NV_CAL_A_ADDR / NV_CAL_B_ADDR,
 *            3 bản ghi 214 B (đoạn 204 B của nilm_train_t 612 B, cùng seq) ở NV_NILM_ADDR + 0 / 214 / 428, và
 *            nhật ký kWh ở NV_KWH_ADDR: KWH_SLOTS ô × KWH_REC_LEN B (payload 54 B của svc_energy_pack), ghi tuần tự
 * Gọi từ   : app_main_init (load_calib qua svc_calib_init, load_nilm qua svc_nilm_init, load_kwh qua svc_energy_init,
 *            trước RTOS); T_Comm (request_save_calib, request_save_nilm); T_UI (request_save_nilm: xong LẤY MẪU, giữ 2
 *            nút xóa tập học); T_NILM (request_save_kwh, qua svc_energy);
 *            T_Measure (request_urgent_kwh, khi mất điện); T_Storage (svc_storage_task)
 * Dùng chung: q_storage (app_main tạo); s_seq, s_next_slot, s_stats.kwh_* chỉ T_Storage ghi sau khi RTOS chạy;
 *            s_stats đọc không khóa (từng trường ≤ 32 bit); bộ đệm 214 B dùng chung cho đọc/ghi tập học và kWh (trước
 *            RTOS: load_nilm, load_kwh; sau đó chỉ T_Storage). Ghi tập học giữ mutex NILM suốt lúc xóa + ghi (T_NILM bỏ
 *            vài khung); ghi kWh chỉ giữ mutex lúc đóng gói (≤ KWH_LOCK_MS)
 * Lỗi      : hàng đợi đầy → APP_ERR_FULL; xóa/ghi/kiểm lại hỏng → s_stats.errors++, giữ trang cũ còn tốt.
 *            kWh: ghi khẩn khi hết ô trắng, hoặc đóng gói quá hạn khóa → errors++; ô ghi hỏng vẫn tính là đã dùng.
 *            Trang 63 chỉ xóa khi điện lưới ổn định (svc_meas_mains_ok), không xóa lúc vừa khởi động; chưa ổn định thì
 *            hoãn (không đếm lỗi). REQ_KWH và ghi bù khi ô cuối đã dùng (kwh_next = KWH_SLOTS) hoãn hoặc hỏng thì thử
 *            lại mỗi vòng (≤ 500 ms) tới khi xong; ghi 10 phút thì đợi kỳ sau.
 *            Xóa 1 trang dừng CPU 20–40 ms (F3): T_Measure mất 1–2 khung, đếm ở "ovr"; nilm_energy tự bù theo t_ms
 * Hằng số  : NV_CAL_A_ADDR, NV_CAL_B_ADDR, NV_NILM_ADDR, NV_KWH_ADDR, NV_TYPE_CALIB, NV_TYPE_NILM0..2, NV_TYPE_KWH,
 *            NILM_TRAIN_CHUNK, NILM_SAVE_LOCK_MS, KWH_REC_LEN, KWH_SLOTS, KWH_LOCK_MS, STORAGE_PERIOD_MS,
 *            STORAGE_QUEUE_DEPTH
 * Cách thử : "cal set …" → "cal save" → reset → "cal"; "nilm save" → reset → "nilm" (crc, load=OK);
 *            "stat" xem st_save/st_err. Trang 62 chỉ 1 bản: mất điện lúc ghi thì lần khởi động sau load=CRC,
 *            tập học rỗng, nạp lại từ PC (python/nilm_eval.py upload). kWh: "kwh save" → reset → "kwh" (seq, load=OK);
 *            rút phích khi đang có tải → cắm lại, seq tăng ≥ 1 (Task 11); vòng ô trang 63 và quyết định ghi bù thử trên
 *            PC (nv_log_*) */
#ifndef SVC_STORAGE_H
#define SVC_STORAGE_H

#include <stdint.h>

#include "cmsis_os2.h"

#include "app_err.h"
#include "dsp_calib.h"
#include "nilm_energy.h"
#include "nilm_train.h"

#define SVC_STORAGE_REQ_CALIB      1U   /* yêu cầu ghi hiệu chuẩn đang dùng */
#define SVC_STORAGE_REQ_NILM       2U   /* yêu cầu ghi tập học NILM đang dùng */
#define SVC_STORAGE_REQ_KWH        3U   /* ghi bắt buộc: sang kỳ, gắn lại, kwh save/reset; thử lại tới khi xong */
#define SVC_STORAGE_REQ_KWH_URGENT 4U   /* mất điện: ô trắng, không xóa trang */

typedef struct {
    uint32_t saves;      /* số lần ghi thành công */
    uint32_t errors;     /* số lần xóa/ghi/kiểm lại hỏng (kể cả kWh: hết ô khi ghi khẩn, khóa quá hạn) */
    uint32_t seq;        /* số thứ tự bản ghi hiệu chuẩn mới nhất */
    uint32_t kwh_seq;    /* seq bản ghi kWh mới nhất trên trang 63 (0 = chưa có) */
    uint32_t kwh_urgent; /* số lần ghi khẩn thành công (mất khi mất điện: chỉ để xem lúc thử) */
    uint8_t kwh_next;    /* ô trang 63 sẽ ghi kế tiếp; KWH_SLOTS = hết ô trắng */
    uint8_t last_err;    /* app_err_t của lần ghi gần nhất */
} svc_storage_stats_t;

/* Nhận hàng đợi yêu cầu (phần tử 1 B). Gọi 1 lần từ app_main trước khi RTOS chạy. */
void svc_storage_bind(osMessageQueueId_t q_storage);

/* Đọc 2 trang A/B, chọn bản hợp lệ có seq lớn hơn. APP_ERR_EMPTY nếu chưa từng lưu, APP_ERR_CRC nếu hỏng. */
APP_MUST_CHECK app_err_t svc_storage_load_calib(dsp_calib_t *c);

/* Xếp yêu cầu ghi hiệu chuẩn đang dùng; T_Storage ghi sau đó. APP_ERR_FULL nếu hàng đợi đầy. */
APP_MUST_CHECK app_err_t svc_storage_request_save_calib(void);

/* Đọc tập học ở trang 62 (trước RTOS). Hỏng thì t bị xóa rỗng: APP_ERR_EMPTY nếu cả 3 bản ghi trắng,
 * APP_ERR_CRC nếu có bản hỏng, khác seq hoặc nilm_train_valid từ chối. */
APP_MUST_CHECK app_err_t svc_storage_load_nilm(nilm_train_t *t);

/* Xếp yêu cầu ghi tập học NILM; T_Storage ghi sau đó. APP_ERR_FULL nếu hàng đợi đầy. */
APP_MUST_CHECK app_err_t svc_storage_request_save_nilm(void);

/* Đọc KWH_SLOTS ô ở trang 63 (trước RTOS), chép payload của ô hợp lệ có seq lớn nhất. APP_ERR_EMPTY nếu mọi ô trắng,
 * APP_ERR_CRC nếu không có ô hợp lệ (CRC, kiểu hoặc dải sai). Luôn đặt ô ghi kế tiếp. */
APP_MUST_CHECK app_err_t svc_storage_load_kwh(uint8_t payload[NILM_ENERGY_REC_LEN]);

/* Xếp yêu cầu ghi kWh bắt buộc (luôn ghi, kể cả khi giống bản cuối; phải xóa trang mà điện lưới chưa ổn định thì
 * T_Storage hoãn và thử lại mỗi vòng); không chờ. APP_ERR_FULL nếu hàng đợi đầy. */
APP_MUST_CHECK app_err_t svc_storage_request_save_kwh(void);

/* Xếp yêu cầu ghi khẩn kWh (mất điện): ghi vào ô trắng, không xóa trang; không chờ. APP_ERR_FULL nếu hàng đợi đầy. */
APP_MUST_CHECK app_err_t svc_storage_request_urgent_kwh(void);

/* Chép bộ đếm */
void svc_storage_stats(svc_storage_stats_t *st);

/* Thân task T_Storage */
void svc_storage_task(void *arg);

#endif
