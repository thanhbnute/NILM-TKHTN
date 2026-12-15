/* bsp_rtc.h — Đồng hồ thời gian thực RTC (LSE 32,768 kHz, giữ bằng pin VBAT), điều khiển thẳng bằng thanh ghi
 * Lớp      : bsp
 * Vào/Ra   : RCC->BDCR, RTC->CRL/PRL/CNT (RM0008 mục 7.3.9 và 18) ↔ số giây u32 tính từ 2000-01-01 00:00:00 giờ VN
 * Gọi từ   : app_main (bsp_rtc_init, trước RTOS); T_NILM qua svc_energy (poll, get, set mỗi 1 s)
 * Dùng chung: sau khởi động chỉ T_NILM gọi poll/get/set (D2); state, state_name, error_count ai cũng đọc được
 * Lỗi      : LSE không lên trong RTC_LSE_TIMEOUT_MS, hoặc chờ RSF/RTOFF quá RTC_SPIN_MAX lần → đếm (bsp_rtc_error_count)
 * Hằng số  : RTC_LSE_TIMEOUT_MS, RTC_SPIN_MAX (app_config.h); BSP_RTC_PRL
 * Cách thử : chỉ thử trên mạch (Task 11): lệnh "time" đặt/đọc giờ, "stat" xem rtc_err; rút nguồn (có pin) rồi cắm lại,
 *            giờ vẫn chạy. Lần bật đầu (LSE chưa chạy) rtc=START tới RTC_LSE_TIMEOUT_MS (30 s): đợi hết rồi mới kết
 *            luận về thạch anh LSE */
#ifndef BSP_RTC_H
#define BSP_RTC_H

#include <stdint.h>

#include "app_err.h"

/* Trạng thái (bsp_rtc_state) */
#define BSP_RTC_OFF   0U   /* chưa init */
#define BSP_RTC_START 1U   /* đang chờ LSE */
#define BSP_RTC_RUN   2U
#define BSP_RTC_FAIL  3U   /* LSE không lên trong RTC_LSE_TIMEOUT_MS, hoặc chờ RSF/RTOFF quá hạn */

/* Bộ chia RTC: 32.768 Hz / (PRL + 1) = 1 Hz (RM0008 mục 18.4.3) */
#define BSP_RTC_PRL 32767U

/* Khởi động RTC, không chờ LSE. Gọi trước RTOS, sau bsp_fault_init (cần xung PWR/BKP và bit DBP đã bật).
 * RTC đang chạy bằng LSE (có pin) → chờ RSF rồi RUN, giữ nguyên bộ đếm. Chưa chạy → bật LSEON, sang START
 * (RTCSEL đang chọn LSI/HSE thì reset miền backup trước). */
void bsp_rtc_init(void);

/* Ở START: có LSERDY thì chọn LSE, bật RTC, đặt PRL và CNT = 0, sang RUN; quá RTC_LSE_TIMEOUT_MS kể từ init thì
 * sang FAIL (không thử lại tới lần khởi động sau). Trạng thái khác: không làm gì. now_ms = bsp_sys_ms(); T_NILM gọi mỗi 1 s */
void bsp_rtc_poll(uint32_t now_ms);

/* Trạng thái hiện tại: BSP_RTC_OFF / START / RUN / FAIL */
uint8_t bsp_rtc_state(void);

/* Tên trạng thái "OFF" "START" "RUN" "FAIL"; mã lạ → "?" */
const char *bsp_rtc_state_name(uint8_t st);

/* Đọc bộ đếm giây (CNTH, CNTL, CNTH; hai lần CNTH khác nhau thì đọc lại CNTL). STATE nếu chưa RUN; PARAM nếu sec NULL */
APP_MUST_CHECK app_err_t bsp_rtc_get(uint32_t *sec);

/* Ghi bộ đếm giây (kèm ghi lại PRL) trong chế độ cấu hình. STATE nếu chưa RUN; TIMEOUT (đếm lỗi) nếu RTOFF không lên */
APP_MUST_CHECK app_err_t bsp_rtc_set(uint32_t sec);

/* Số lần lỗi: LSE không lên, chờ RSF/RTOFF quá hạn */
uint32_t bsp_rtc_error_count(void);

#endif
