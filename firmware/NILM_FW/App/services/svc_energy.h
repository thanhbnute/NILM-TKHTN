/* svc_energy.h — kWh tháng, hôm nay, từng thiết bị và tiền điện: giữ nilm_energy_t, giờ RTC, sang kỳ, gắn tập học
 * Lớp      : services
 * Vào/Ra   : vào MeasFrame + thiết bị đang chạy (mỗi khung), quyết định BẬT (mỗi sự kiện), RTC + tập học (mỗi 1 s);
 *            ra svc_energy_sum_t / svc_energy_dev_t (OLED, CLI), payload 54 B cho trang 63 (T_Storage)
 * Gọi từ   : app_main_init (init, trước RTOS); T_NILM (*_locked, đang giữ mutex NILM); T_UI, T_Comm (sum, dev,
 *            set_time, reset_month); T_Storage (pack)
 * Dùng chung: mọi trạng thái nằm sau mutex NILM (svc_nilm_lock), không có mutex riêng. Hàm *_locked chỉ gọi khi
 *            đang giữ khóa (không khóa lại); các hàm còn lại tự khóa có hạn chờ rồi mở. Chỉ T_NILM đụng RTC (D2)
 * Lỗi      : khóa quá hạn → APP_ERR_TIMEOUT; set_time khi RTC chưa RUN → APP_ERR_STATE; lỗi RTC đếm ở
 *            bsp_rtc_error_count; nạp nhật ký lúc khởi động hỏng/trắng → bắt đầu từ 0 (kết quả ở sum.load)
 * Hằng số  : KWH_TICK_MS, KWH_LOCK_MS, NILM_LOCK_MS, RTC_SEC_MIN, TARIFF_* (app_config.h); SVC_ENERGY_OTHER
 * Cách thử : phần thuần thử trên PC (host_test.py: nilm_vec_energy, nilm_vec_tariff, civil_vec); trên mạch (Task 11):
 *            "time", "kwh", "kwh dev", rút phích rồi cắm lại xem seq và wh */
#ifndef SVC_ENERGY_H
#define SVC_ENERGY_H

#include <stdbool.h>
#include <stdint.h>

#include "app_err.h"
#include "meas_frame.h"
#include "nilm_core.h"
#include "nilm_energy.h"
#include "nilm_train.h"

#define SVC_ENERGY_OTHER 0xFFU          /* chỉ số "Khác" cho svc_energy_dev */

typedef struct {
    uint32_t sec;                       /* giờ RTC; 0 = chưa có giờ */
    uint32_t wh_total, wh_day, wh_other;
    uint32_t vnd;                       /* tiền tổng tháng; chỉ đúng khi tariff_ok */
    uint16_t yymm, bind_crc, p_other_dW;
    uint8_t dd, n_bind, n_cls, tier;    /* n_cls: số lớp ở nhịp 1 s gần nhất; tier 0 khi chưa có giá */
    uint8_t rtc, load;                  /* BSP_RTC_*; app_err_t khi nạp nhật ký lúc khởi động */
    bool pending, tariff_ok;
} svc_energy_sum_t;

typedef struct {
    uint32_t wh, vnd;                   /* Wh trong tháng; tiền (0 khi chưa có giá) */
    uint16_t p_dW, permille;            /* phần P hiện tại (0,1 W); tỉ lệ Wh so với tổng (‰) */
    uint8_t n_on;                       /* số lần bật trong tháng (Khác: 0) */
    bool on;                            /* đang chạy (Khác: false) */
} svc_energy_dev_t;

/* Nạp nhật ký trang 63 (hỏng hay trắng thì từ 0) rồi gắn tập học. Gọi 1 lần trước RTOS, sau bsp_rtc_init và
 * svc_nilm_init (tập học đã nạp). Không khóa. */
void svc_energy_init(void);

/* Cộng điện năng của 1 khung theo thiết bị đang chạy trong c. T_NILM gọi, đang giữ khóa. */
void svc_energy_frame_locked(const MeasFrame *m, const nilm_core_t *c);

/* Đếm số lần bật theo quyết định d. T_NILM gọi, đang giữ khóa. */
void svc_energy_event_locked(const nilm_decision_t *d);

/* Nhịp 1 s (tự giới hạn 1 lần / KWH_TICK_MS, lần gọi đầu chạy ngay): RTC, đặt giờ chờ, sang ngày/tháng, gắn tập học t,
 * xin ghi trang 63 khi có thay đổi. T_NILM gọi mỗi vòng, đang giữ khóa. */
void svc_energy_tick_locked(uint32_t now_ms, const nilm_train_t *t);

/* Chép số liệu tổng vào s. APP_ERR_TIMEOUT: khóa quá NILM_LOCK_MS. */
APP_MUST_CHECK app_err_t svc_energy_sum(svc_energy_sum_t *s);

/* Chép số liệu lớp cls (0…7) hoặc SVC_ENERGY_OTHER vào d. APP_ERR_RANGE nếu cls ≥ 8 và ≠ OTHER; TIMEOUT như sum. */
APP_MUST_CHECK app_err_t svc_energy_dev(uint8_t cls, svc_energy_dev_t *d);

/* Gửi giờ cần đặt (giây từ 2000-01-01 giờ VN); T_NILM ghi vào RTC ở nhịp 1 s kế tiếp.
 * APP_ERR_RANGE nếu sec < RTC_SEC_MIN; APP_ERR_STATE nếu RTC chưa RUN; TIMEOUT như sum. */
APP_MUST_CHECK app_err_t svc_energy_set_time(uint32_t sec);

/* Xóa số liệu tháng (tổng, hôm nay, từng thiết bị, số lần bật); có giờ thì nhận kỳ hiện tại, không thì giữ kỳ cũ;
 * rồi xin ghi trang 63 ở nhịp 1 s kế tiếp. TIMEOUT như sum. */
APP_MUST_CHECK app_err_t svc_energy_reset_month(void);

/* Đóng gói 54 B (nilm_energy_pack) cho bản ghi trang 63; chờ khóa tối đa timeout_ms. TIMEOUT khi quá hạn. */
APP_MUST_CHECK app_err_t svc_energy_pack(uint8_t out[NILM_ENERGY_REC_LEN], uint32_t timeout_ms);

#endif
