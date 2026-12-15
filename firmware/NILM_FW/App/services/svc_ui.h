/* svc_ui.h — Vòng lặp T_UI: vẽ OLED mỗi UI_PERIOD_MS, nút Chọn đổi trang (TONG → THIET BI 1…n → Khac → CHAN DOAN → HE THONG → TONG)
 * Lớp      : services
 * Vào/Ra   : vào MeasFrame (svc_meas, svc_pzem), ảnh chụp sự kiện gần nhất và lượt học (svc_nilm_view), tên lớp
 *            (svc_nilm_class), kWh và tiền (svc_energy_sum, svc_energy_dev), bộ đếm các service, cờ nút Chọn (ngắt
 *            EXTI qua bsp_io; Chọn đi hết vòng TONG → thiết bị 0…n−1 → Khac → CHAN DOAN → HE THONG, n = 0 thì chỉ
 *            "CHUA HOC"; không còn thao tác giữ nút để về TONG);
 *            ra khung hình 1 KB gửi qua dev_ssd1306. Chữ trên màn không dấu (font ASCII)
 * Gọi từ   : T_UI (task); ngắt EXTI15_10 (qua bsp_io, chỉ đặt cờ); T_Comm (stats)
 * Dùng chung: chỉ đọc số liệu service qua các hàm …_latest, …_stats, svc_nilm_view/class, svc_energy_sum/dev (khóa mutex NILM ≤ 50 ms);
 *            s_stats từng trường 32 bit đọc không khóa
 * Lỗi      : OLED không trả lời → oled_errors++, máy vẫn đo; thử gỡ kẹt bus và khởi tạo lại mỗi UI_OLED_RETRY_MS.
 *            Dòng cuối trang TONG đổi thành thanh cảnh báo đảo màu: LOI ADC, MAT AP, CHAM BIEN ADC,
 *            CAL MAC DINH, MAT PZEM (theo thứ tự ưu tiên). Trang THIET BI không lấy được khóa NILM → "THIET BI  BAN" (lớp vừa xóa bằng "nilm clr" → vẽ như Khac); trang TONG khi đó coi như chưa có giờ, chưa có giá
 * Hằng số  : UI_PERIOD_MS, UI_OLED_RETRY_MS, UI_BTN_DEBOUNCE_MS, PZEM_STALE_MS
 * Cách thử : nhìn OLED; rút dây OLED khi đang chạy rồi cắm lại (≤ 5 s phải hiện lại); bấm Chọn đổi trang */
#ifndef SVC_UI_H
#define SVC_UI_H

#include <stdint.h>

typedef struct {
    uint32_t oled_errors;   /* số lần khởi tạo/gửi khung hình lỗi */
    uint32_t presses;       /* số lần bấm nút đã nhận */
    uint8_t oled_ok;        /* 1 = OLED đang chạy */
    uint8_t page;           /* trang đang hiện */
} svc_ui_stats_t;

/* Chép bộ đếm */
void svc_ui_stats(svc_ui_stats_t *st);

/* Thân task T_UI */
void svc_ui_task(void *arg);

#endif
