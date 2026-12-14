# Thiết kế: bộ quy tắc và cấu trúc firmware NILM (bản v1)

Ngày 12/12/2026. Người dùng duyệt "Cách 2" và nói "làm" trong phiên trao đổi cùng ngày.
Quy tắc chi tiết nằm ở `docs/04_QuyTac_Firmware.md`. File này ghi lý do và các quyết định.

## 1. Mục đích

Người dùng nói: "tôi cần các quy tắc để tránh lỗi, và code phải có cấu trúc rõ ràng dựa theo bộ quy tắc",
và "chủ yếu mình viết, nhưng cũng cần có quy tắc chung để nhóm hiểu từng phần để có thể bàn giao".
Claude viết phần lớn code. Nhóm 3 người phải đọc hiểu từng phần, sửa được, và trình bày được khi bảo vệ (22/12).

- Mục tiêu:
  - Bắt lỗi sớm, càng nhiều bằng máy càng tốt.
  - Phân lớp rõ ràng.
  - Tài liệu bàn giao giúp nhóm hiểu từng phần.
- Không làm: tuân thủ MISRA đầy đủ.
- Thất bại dù chạy được:
  - Quy tắc làm trễ Mốc 2 (15/12).
  - Tài liệu lệch với code.
  - Quy tắc chỉ nằm trên giấy, không ai kiểm.

## 2. Các cách đã cân nhắc

| Cách | Nội dung | Được | Mất |
|---|---|---|---|
| 1 | Chỉ viết tài liệu quy tắc + cấu trúc thư mục | Nhanh | Không ai kiểm, tài liệu sẽ lệch code |
| **2 (chọn)** | Cấu trúc phân lớp + quy tắc máy kiểm (chặn build) + tài liệu bàn giao sinh từ code | Lỗi bị chặn sớm; bàn giao luôn khớp code | Tốn khoảng nửa ngày viết công cụ |
| 3 | Cách 2 + MISRA checker / unit test đầy đủ cho mọi lớp | Chặt nhất | Không kịp Mốc 2; cần cài thêm công cụ |

## 3. Quyết định của người dùng

- Cách 2.
- Bản thiết kế chi tiết đã trình bày trong phiên được duyệt nguyên vẹn, gồm: cây thư mục, 7 lớp và luật phụ
  thuộc, 34 quy tắc (A1–A7, B1–B3, C1–C4, D1–D5, E1–E5, F1–F6, G1–G4), khối đầu file 7 trường, quy ước đặt tên,
  bảng task và kênh dữ liệu, thứ tự làm việc.
- Được phép tải font của stm32-ssd1306 (afiskon, MIT). Chỉ lấy font, không lấy driver.

## 4. Quyết định Claude đề xuất (người dùng đã duyệt cùng bản thiết kế)

- Chú thích trong `App/` viết tiếng Việt có dấu (UTF-8). File sinh tự động chỉ chứa ASCII.
- Thêm 2 task: T_Comm (giao tiếp UART với PC) và T_Super (giám sát, cho chó canh ăn). Cập nhật bảng B3.3 của docs/00.
- Tự viết driver SSD1306 (khoảng 200 dòng). Driver gốc của afiskon chờ vô hạn (`HAL_MAX_DELAY`) và bỏ qua kết
  quả HAL, nên vi phạm D4 và E1.
- Bộ kiểm quy tắc chặn build: vi phạm thì không build.
- Dự án không dùng git, nên `tools/cubemx_regen.py` sao lưu `Core/` trước mỗi lần sinh lại code.
- Tạo file `.ioc` bằng dòng lệnh CubeMX. Người dùng mở CubeMX GUI để xem lại sơ đồ chân.
- Thêm 3–4 dòng vào CLAUDE.md, trỏ tới docs/04.

## 5. Điều chỉnh sau khi duyệt (đã báo người dùng)

- **Máy có sẵn GCC cho PC.** Đó là MSYS2 UCRT64 GCC 15.2 ở `C:\msys64\ucrt64\bin`, không nằm trong PATH.
  Lần trước kiểm sót, nên đã báo nhầm là máy không có trình biên dịch C cho PC.
  - Hệ quả: các phần C thuần được thử ngay trên PC, không cần mạch: `common/`, `dsp/`, phần đóng/mở khung của
    `dev_pzem`, và `dev_ssd1306` (với `bsp_i2c` giả).
  - Công cụ: `tools/host_test.py` và `firmware/NILM_FW/tests/host/`.
  - `dsp/` còn được so khớp từng bit với `python/dsp_ref.py`, qua file vector sinh từ Python.
- **Thêm `svc_comm`** (lớp services): vòng lặp của T_Comm, gồm truyền nhận UART, tách khung nhị phân và dòng
  lệnh, gửi luồng dữ liệu. `svc_cli` chỉ còn bảng lệnh. Lý do: tách phần truyền nhận khỏi phần lệnh để dễ đọc.
- **Thêm `dsp_frame`** (lớp dsp): ghép offset, công suất, tần số và Goertzel trong một vòng lặp qua 64 mẫu.
  Dùng chung cho đo thật và lệnh `replay`.
- **`dsp_calib`** (lớp dsp): đổi kết quả từ đơn vị LSB sang `MeasFrame` theo hằng số hiệu chuẩn.
- **`common/proto`, `common/nv_record`**: đóng/mở khung UART và bản ghi flash. Là C thuần nên thử được trên PC.
- **Bản Debug dùng `-Og -g3`**, không dùng `-O0` như mặc định của CubeMX, để image không vượt 56 KB.
  `app.cmake` đặt lại cờ này.

## 6. Phần để lại cho lúc làm

Các phần sau do người làm tự quyết khi viết code, và ghi kết quả vào docs/04 và BAN_GIAO.md:

- Định dạng khung UART và tên lệnh.
- Giá trị hằng số.
- Kích thước ngăn xếp đo thật.
- Bố cục bản ghi flash.
- Cách vẽ trang OLED (theo `docs/oled`).
