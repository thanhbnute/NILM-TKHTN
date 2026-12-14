/* app_supervisor.h — Vòng lặp T_Super: kiểm nhịp sống các task, nạp watchdog, nháy LED
 * Lớp      : app
 * Vào/Ra   : vào mặt nạ nhịp sống (alive_take); ra nạp IWDG, LED PC13 nháy 1 Hz, hoặc ghi lỗi HANG rồi reset
 * Gọi từ   : T_Super (task, ưu tiên cao nhất trong các task App/)
 * Dùng chung: alive (bit theo mã task, ghi nguyên tử); s_seen chỉ T_Super dùng
 * Lỗi      : task nào không báo sống trong SUPER_WINDOW_MS → bsp_fault_record_and_reset(HANG, tên task):
 *            ghi tên task vào BKP rồi reset ngay (không chờ IWDG); lệnh "fault" xem lại sau khi khởi động
 * Hằng số  : SUPER_PERIOD_MS, SUPER_WINDOW_MS, BSP_WDG_TIMEOUT_MIN_MS
 * Cách thử : lệnh "test hang" → sau ≤ 2 s máy reset; "fault" in last=HANG name=T_Comm */
#ifndef APP_SUPERVISOR_H
#define APP_SUPERVISOR_H

/* Thân task T_Super */
void app_supervisor_task(void *arg);

#endif
