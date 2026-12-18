# Sổ: học và xóa bằng nút (v1.2)

- Task 1: train_learn_add Python (6 lớp × 10 mẫu), 7 test mới, 92 test Python OK. Không có số flash/RAM (chỉ Python). Ruling: bước 3 (FULL lớp mới) đứng trước mọi bước cắt, khác thứ tự trong spec §4.3; FULL ở bước 6 vẫn giữ các bước cắt 4–5.
- Task 2: nilm_train_learn_add C + core_on dùng nó, 7 test C mới (+ sửa nilm_core_learn_full_cancels sang tập 8×8), host_test ALL PASS 102 test, Python 92 + tools 92 OK. Debug flash 60.404 / RAM 19.072 (APP_FW_VERSION_STR 1.2.0). Ruling R6: svc_nilm_learn chỉ báo FULL khi tên mới và đã đủ 6 lớp.
- Task 3: ui_btn (App/common/ui_btn.[ch]) nhận dạng bấm nhanh, giữ Chọn 5 s xóa kWh, giữ 2 nút xóa tập học; 3 hằng UI_BTN_* ở app_config.h, thêm ui_btn.c vào app.cmake; 9 test mới, host_test ALL PASS 111 test, tools 92 OK. Debug flash 60.404 / RAM 19.072 (chưa gọi nên không đổi). Ruling R2: thêm ui_btn.c vào app.cmake. R4: left_s 1…5 theo công thức (HOLD − held + 999)/1000. R5: 2 nút trả UI_HOLD_LEARN ngay, xóa khi ≥ 5 s từ nút thứ hai.
- Task 4: svc_ui dùng ui_btn. Mỗi lần T_UI thức đọc mức 2 nút (còn nút đè thì chờ UI_BTN_POLL_MS, không thì UI_PERIOD_MS; cờ EXTI vẫn đánh thức lúc đè), bỏ osDelay 20 ms và s_last_press. Bấm nhanh Chọn đổi trang; giữ Chọn 5 s gọi svc_energy_reset_month; giữ 2 nút 5 s gọi svc_nilm_clear rồi svc_storage_request_save_nilm. Thanh đảo màu y 55 "GIU <s>s: XOA kWh|HOC" đè mọi trang; ui_msg/ui_result hiện "DA XOA kWh|HOC" hoặc "LOI <lỗi>" ở cùng thanh trong UI_MSG_MS (hằng mới 2000U); gộp 2 chỗ vẽ thanh cuối cũ vào foot_bar. Nút và xóa vẫn chạy khi OLED lỗi. host_test ALL PASS 111, tools 92 OK, python 92 OK, --analyze 0 cảnh báo, check_rules 0 vi phạm. Debug = Release: flash 60.960 / RAM 19.088 (+556 B flash, trong đó 240 B là ui_btn lần đầu được liên kết; +16 B RAM), còn 480 B flash cho Task 5. Ngăn xếp T_UI cộng theo đồ thị gọi 496 B (trước 488; thực tế 472 B vì foot_bar gọi đuôi text_center), ước còn khoảng 272/768 B. Ruling R7: không thêm bộ đếm xóa.
- Task 5: bản đầu vượt flash (61.936 B, Task 5 tốn 976 B mà chỉ còn 480 B) nên dừng hỏi. Người dùng chọn cắt font 7x10. Commit 98dacec: cắt font 7x10 còn 44 ký tự " 0-9 A C H K O U _ a-z" (dev_font7, làm như dev_font11, glyph chép nguyên từ afiskon; Font_7x10 gốc không còn trong map), 3 test mới (khớp từng byte, chữ 7x10 của OLED vẽ y như bản gốc, ký tự ngoài bộ vẽ ô trống), host_test ALL PASS 114; flash 60.960 → 60.032 (−928 B). Sau đó svc_ui: màn CHỌN TÊN (10 tên + tb<n>; Chọn quay vòng 11 mục; Học chốt; UI_PICK_TIMEOUT_MS 30000U không có thao tác thì về màn thường) và LẤY MẪU (Học thêm mẫu; Chọn xong: learned tăng từ lúc chốt tên thì svc_storage_request_save_nilm, báo "DA LUU"). "DA DU 6 TB" lấy từ FULL của svc_nilm_learn. Xóa tập học ở 2 màn thì về màn thường (svc_nilm_clear đã hủy lượt học). Task 5 thêm 976 B flash, 24 B RAM. Debug = Release: flash 61.008 / RAM 19.112 (còn 432 B flash). Ngăn xếp T_UI cộng theo đồ thị gọi 512 B (thực tế 488 B), ước còn 256/768 B. tools 92 OK, python 92 OK, --analyze 0 cảnh báo, check_rules 0 vi phạm. Ruling R3, R9, R10; người dùng chọn cắt font 7x10 (16/12).
- Task 6: tài liệu FR4 xong: docs/00 (FR4 "đã làm 15/12/2026 (v1.2)", bảng thao tác nút, giới hạn 6×10, đường PC giữ 8 lớp/64 mẫu), docs/04 (ui_btn ở cây thư mục, font 7x10 cắt 44 ký tự), CLAUDE.md (giữ nút 5 s, 6×10, font 7x10), spec (dòng Cập nhật), khối đầu svc_ui.h viết lại (chỉ chú thích, flash không đổi). Kiểm tổng: host_test ALL PASS 114, python 92 OK, tools 92 OK, --analyze 0 cảnh báo, check_rules 0 vi phạm. Release = Debug: flash 61.008 / RAM 19.112 (giới hạn 61.440 / 19.456, còn 432 B flash). Ruling R8, R10.

## Đợt sửa sau rà cuối (16/12/2026)

Rà cuối fa48191..2ae64bb: "With fixes", 0 Critical. Sửa trong 1 đợt (Ruling R12, R13, R14):

- **I1 + M1 (bấm nhanh Chọn thành giữ, xóa kWh; tốc độ bấm tối đa ~3,3 Hz).** `ui_btn_step` nhận thêm `edges`, là cờ cạnh
  xuống EXTI do `osThreadFlagsWait` trả về. Lỗi hết giờ (`osFlagsError`) được coi là 0. Một `_Static_assert` buộc
  `BTN_FLAG` trùng `UI_BTN_EDGE_*`.
  - Cạnh xuống ở nút đang coi là đè, quá `UI_BTN_EDGE_MS` 50 sau lúc đè, nghĩa là nút đã nhả rồi đè lại giữa 2 lần
    đọc. Lần đè cũ kết thúc ở đây (bấm nhanh nếu < 1 s; giữ 2 nút thì hủy). Lần đè mới chỉ tính từ lần đọc sau, nếu
    vẫn thấy đè.
  - `UI_BTN_DEBOUNCE_MS` đổi từ 150 thành 20: đè lại < 20 ms sau lúc nhả thì bỏ lần đọc đó; thấy nhả < 20 ms sau lúc đè
    thì đọc lại.
  - Bỏ `has_short`, `t_short` đổi thành `t_up`.
  - Test RED trên code cũ, khớp mô phỏng của reviewer: 7 Hz 140/84 ms → ERASE_KWH 1 lần, đếm ngược 57 nhịp, 0/42
    bấm nhanh; 4–5 Hz → 12/24, 15/30. GREEN: 42/42, không đếm ngược, không xóa (vẽ 25 ms, 35 ms, OLED lỗi); 4–5 Hz đủ.
  - Test `ui_btn_debounce` viết lại: bản cũ "2 lần bấm cách 100 ms ra 1" chính là bấm 5 Hz thật. Bản mới kiểm dội lúc
    đè và lúc nhả.
  - Thêm test `ui_btn_release_bounce_while_held`, `ui_btn_both_edge_cancels`, `ui_btn_bounce_burst_one_short`.
- **I2 + M5 (OLED lỗi vẫn xóa, không đếm ngược).** Ruling R12: spec §2 thắng plan Task 4.
  - ERASE_KWH/ERASE_LEARN chỉ chạy khi `oled_ok` và thanh đếm ngược cùng loại của lần giữ này đã `flush` OK (`s_cd`).
    Không thì bỏ lặng lẽ; UART `kwh reset` / `nilm clr` vẫn dùng được.
  - `s_cd` về NONE ở mọi lần thức không còn đếm ngược.
  - M5 đóng nhờ `t_up` của ui_btn: dội lúc nhả sau khi giữ không thành bấm nhanh, kể cả khi OLED lỗi.
- **I3 (LẤY MẪU không tự thoát).** Ruling R13: `NILM_LEARN_TIMEOUT_MS + UI_PICK_TIMEOUT_MS` (90 s) không có thao tác
  thì gọi `learn_done`. Hàm này hủy lượt, lưu nếu `learned` tăng từ lúc chốt tên, rồi về màn thường. Nó chạy trong
  `handle_buttons`, trước bước kiểm OLED, nên vẫn chạy khi OLED lỗi.
- **M3.** Dòng 2 LẤY MẪU khi hết lượt:
  - "Da hoc, tat thiet bi" (20 ký tự) nếu `learned` tăng từ đầu lượt này (`s_learn.turn`, đọc ở mỗi `learn_go`);
    không thì "Het gio" (7).
  - "Mau" hiện min(cnt, 10). Giây còn lại làm tròn lên (+999).
  - R3 giữ nguyên: quyết định lưu vẫn theo `learned` lúc chốt tên.
- **M4.** Trang THIET BI khi chưa học: "bam Hoc de hoc" (14 ký tự, 6x8).
- **M8.** `_Static_assert(NILM_LEARN_CLS_MAX == 6U)` cạnh "DA DU 6 TB".
- **M6 + T6 (chỉ tài liệu, 0 B).**
  - Khối đầu: svc_storage.h (T_UI gọi request_save_nilm), svc_nilm.h (T_UI gọi view/status/class/learn/clear),
    nilm_train.h, svc_ui.h, ui_btn.h/.c. Chú thích nilm_ref.py: FULL ở bước 6 chỉ xảy ra khi không cắt gì.
  - docs/00: bảng FSM cũ ghi đã thay; bỏ "Nhấn giữ: về TỔNG"; 10 tên; hàng T_UI ở B3.3; dòng trạng thái (số flash
    cũ ghi rõ ngày 14/12, thêm số hiện tại; kWh làm ở v1.1).
  - docs/04 §6: kênh T_UI → q_storage.
- **Kiểm:**
  - host_test ALL PASS 119 (thêm 5 test); python 92 OK, tools 92 OK.
  - --analyze 0 cảnh báo; check_rules 0 vi phạm, C2 0 vi phạm.
- **Bộ nhớ:** Release = Debug: flash 61.244 / RAM 19.120 (giới hạn 61.440 / 19.456; +236 B flash, +8 B RAM; còn 196 B
  flash). Theo bảng symbol:
  - ui_btn_step +54;
  - svc_ui_task +60 (cạnh, cổng R12, hết giờ LẤY MẪU, lượt học);
  - learn_done tách khỏi chỗ inline +60, vì có 2 chỗ gọi;
  - draw_learn +32, sample_line +20, draw_overlay +4;
  - chuỗi khoảng +11.
- **Ngăn xếp T_UI** (cộng theo đồ thị gọi .ci, Release và Debug): 528 B. Còn 240/768 B (31 %), đạt C4 ≥ 25 %. Đường dài
  nhất: svc_ui_task → draw_tong → tong_foot → learn_bar → foot_bar → text_center → dev_ssd1306_text.
- Ruling R12, R13, R14.
