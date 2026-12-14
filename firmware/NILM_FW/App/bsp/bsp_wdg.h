/* bsp_wdg.h — Watchdog độc lập IWDG (LSI, chia 32, nạp 2500 → 2,0 s danh định, 1,33 s xấu nhất ở LSI 60 kHz)
 * Lớp      : bsp
 * Vào/Ra   : cho ăn watchdog
 * Gọi từ   : app_supervisor (T_Super, chỉ khi mọi task báo sống), app_main (trước scheduler)
 * Dùng chung: chỉ T_Super gọi sau khi scheduler chạy (quy tắc D2)
 * Lỗi      : HAL trả lỗi → đếm (bsp_wdg_error_count)
 * Hằng số  : BSP_WDG_TIMEOUT_MIN_MS
 * Cách thử : lệnh "test hang" → không cho ăn → chip reset, lệnh "fault" báo IWDG */
#ifndef BSP_WDG_H
#define BSP_WDG_H

#include <stdint.h>

#define BSP_WDG_TIMEOUT_MIN_MS 1333U   /* LSI 60 kHz: 32 × 2500 / 60000 */

/* Dừng IWDG khi CPU dừng ở breakpoint (IWDG đã chạy từ MX_IWDG_Init) */
void bsp_wdg_init(void);

/* Cho ăn watchdog */
void bsp_wdg_refresh(void);

/* Số lần HAL báo lỗi khi cho ăn */
uint32_t bsp_wdg_error_count(void);

#endif
