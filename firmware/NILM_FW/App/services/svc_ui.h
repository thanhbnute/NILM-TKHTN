/* svc_ui.h — Vòng lặp T_UI: đọc 2 nút, vẽ OLED, đổi trang, học và xóa bằng nút
 * Lớp      : services
 * Vào/Ra   : Chọn đổi trang (TONG → THIET BI 1…n → Khac → CHAN DOAN → HE THONG → TONG), Học vào chế độ học (CHỌN TÊN → LẤY MẪU),
 *            giữ nút 5 s xóa kWh hoặc tập học. Vào MeasFrame (svc_meas, svc_pzem), ảnh chụp sự kiện gần nhất và lượt học (svc_nilm_view), tên lớp
 *            (svc_nilm_class), kWh và tiền (svc_energy_sum, svc_energy_dev), bộ đếm các service, mức 2 nút (bsp_io;
 *            cờ ngắt EXTI đánh thức T_UI và báo cạnh xuống cho ui_btn), thao tác nút đã nhận dạng (ui_btn);
 *            ra khung hình 1 KB gửi qua dev_ssd1306, và các lệnh ghi: svc_energy_reset_month (giữ Chọn 5 s),
 *            svc_nilm_clear + svc_storage_request_save_nilm (giữ 2 nút 5 s), svc_nilm_learn (chọn tên, lấy mẫu) và
 *            svc_storage_request_save_nilm (xong LẤY MẪU khi đã học được mẫu). Chữ trên màn không dấu (font ASCII)
 * Gọi từ   : T_UI (task); ngắt EXTI15_10 (qua bsp_io, chỉ đặt cờ); T_Comm (stats)
 * Dùng chung: T_UI không chỉ đọc: ngoài các hàm đọc …_latest, …_stats, svc_nilm_view/class, svc_energy_sum/dev (khóa mutex
 *            NILM ≤ 50 ms) còn gọi các hàm ghi nêu ở Vào/Ra (mỗi hàm tự khóa mutex của service đó, T_UI không xóa flash: F3);
 *            nhịp thức mỗi UI_PERIOD_MS, còn nút đè thì mỗi UI_BTN_POLL_MS; s_stats từng trường 32 bit đọc không khóa
 * Lỗi      : OLED không trả lời → oled_errors++, máy vẫn đo, bấm nhanh vẫn chạy; giữ nút KHÔNG xóa (chỉ xóa khi OLED chạy
 *            và thanh đếm ngược đã gửi được, Ruling R12); thử gỡ kẹt bus và khởi tạo lại mỗi UI_OLED_RETRY_MS.
 *            Dòng cuối trang TONG đổi thành thanh cảnh báo đảo màu: LOI ADC, MAT AP, CHAM BIEN ADC,
 *            CAL MAC DINH, MAT PZEM (theo thứ tự ưu tiên). Thanh đếm ngược "GIU <s>s: XOA kWh|HOC" và thông báo
 *            "DA XOA kWh|HOC", "LOI <lỗi>" đè lên dòng cuối mọi trang trong UI_MSG_MS. Học: "DA DU 6 TB" khi đã đủ 6 lớp
 *            mà tên mới; "KHONG HOC DUOC" khi học lỗi. Trang THIET BI không lấy được khóa NILM → "THIET BI  BAN"
 *            (lớp vừa xóa bằng "nilm clr" → vẽ như Khac); trang TONG khi đó coi như chưa có giờ, chưa có giá.
 *            Khởi động mà nút đang bị đè (kẹt, chạm mass) không tính là giữ: phải thấy cả 2 nút nhả một lần.
 *            Bấm nhanh liên tục (tới khoảng 7 Hz) mỗi lần là 1 bấm nhanh, không bao giờ thành giữ. LẤY MẪU không bấm
 *            NILM_LEARN_TIMEOUT_MS + UI_PICK_TIMEOUT_MS thì tự xong như bấm Chọn (Ruling R13)
 * Hằng số  : UI_PERIOD_MS, UI_BTN_HOLD_START_MS, UI_BTN_HOLD_MS, UI_BTN_POLL_MS, UI_MSG_MS, UI_PICK_TIMEOUT_MS,
 *            NILM_LEARN_TIMEOUT_MS (UI_BTN_DEBOUNCE_MS, UI_BTN_EDGE_MS do ui_btn dùng; UI_OLED_RETRY_MS, PZEM_STALE_MS)
 * Cách thử : nhìn OLED; rút dây OLED khi đang chạy rồi cắm lại (≤ 5 s phải hiện lại); bấm Chọn đổi trang;
 *            giữ Chọn 5 s (thanh đếm ngược rồi "DA XOA kWh"); giữ Học+Chọn 5 s ("DA XOA HOC"); bấm Học, chọn tên bằng Chọn,
 *            chốt bằng Học, bật thiết bị rồi bấm Học thêm mẫu, Chọn để xong; để yên 30 s ở CHỌN TÊN thì tự về màn thường;
 *            để yên 90 s ở LẤY MẪU thì tự xong (có mẫu mới thì lưu); rút OLED rồi giữ Chọn 5 s: kWh không bị xóa */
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
