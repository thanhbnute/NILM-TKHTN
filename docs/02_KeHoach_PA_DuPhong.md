# Kế hoạch thực hiện — Phương án dự phòng (module PZEM-004T v3)

Phiên bản 1.0, ngày 4/12/2026. Đọc kèm `00_PhanTich_DeTai.md` và `01_KeHoach_PA_Chinh.md`. Kế hoạch
này chỉ ghi **những gì khác** so với phương án chính. Phân công, lịch vòng 3, báo cáo và quy tắc an toàn
giữ nguyên.

## 1. Vai trò của PZEM trong chiến lược chung

- PZEM được mua ngay từ đầu, đơn hàng 4–5/12, giá 340.860 đ. Khi phương án chính chạy tốt, PZEM là
  **đồng hồ chuẩn** để hiệu chuẩn và nghiệm thu: V, I, P, PF, f, cùng bộ đếm năng lượng (Wh).
- Mạch in chung đã có sẵn:
  - Header J5 cho phía TTL của PZEM: 5 V, RX, TX, GND, nối vào USART3 (PB10/PB11, chịu được 5 V).
  - Domino J3 cấp 220 V (sau cầu chì) cho PZEM.
- Phần NILM chỉ đọc `MeasFrame`. Vì vậy đổi nguồn dữ liệu chỉ cần đổi task sinh khung đo; bộ phát hiện
  sự kiện, kNN, kWh, giao diện và lưu trữ giữ nguyên.

## 2. Điều kiện kích hoạt

| Mã | Điều kiện | Thời điểm kiểm | Mức kích hoạt |
|---|---|---|---|
| K1 | Mốc 1 không đạt: P sai > 5 % với tải điện trở sau khi hiệu chuẩn | 8/12 | Mức 2 |
| K2 | Mốc 1 đạt một phần: tải điện trở đạt; tải phi tuyến hoặc tải cảm vẫn sai > 5 % sau ngày hiệu chuẩn thêm 9/12 | 9/12 | Mức 1 |
| K3 | Mạch đo trên PCB không hiệu chuẩn lại được trong 1 ngày | 11/12 | Mức 1 hoặc 2 |
| K4 | Firmware ADC kép + DMA chưa ổn định (mất mẫu, treo) | 9/12 | Mức 2 |
| K5 | CT hoặc biến áp T1 hỏng, thay thế mất > 2 ngày | Bất kỳ lúc nào | Mức 2 |

Mức 1 và mức 2 khác nhau như sau:

| Mức | Tên | Nguồn P, kWh | Nguồn đặc trưng NILM | Khi nào dùng |
|---|---|---|---|---|
| 0 | Phương án chính | ADC | ADC (ΔP, ΔQ có dấu, H3, H5, dòng khởi động) | Mốc 1 đạt |
| 1 | **Lai** | PZEM (chính xác 0,5 % [Có khả năng cao]) | ADC: dạng sóng vẫn dùng được dù hệ số chưa thật đúng | Kênh ADC có hình dạng tốt nhưng hệ số không ổn định |
| 2 | **Chỉ PZEM** | PZEM | PZEM: ΔP, Δ\|Q\|, ΔPF, khoảng 1 lần/giây | Kênh ADC không dùng được |

Quyết định kích hoạt được đưa ra ở buổi họp go/no-go và ghi biên bản. Thay đổi phải ghi vào
`docs/NhatKy.md` và vào mục "Thay đổi phương án" của báo cáo.

## 3. Phần cứng thay đổi

**Mức 1:** không đổi gì. PZEM cắm vào J3 và J5. CT của PZEM và CT SCT-013 cùng kẹp quanh dây L.

**Mức 2:**

| Hạng mục | Thay đổi |
|---|---|
| Mạch in | Vẫn dùng mạch chung. Có thể không hàn: T1, R1, R2, C_V, D5, D6, R5, R6, C3 (kênh áp), J2, R3, R4, C_I, D7, D8, R7, R8, C4 (kênh dòng) |
| Đo | CT đi kèm PZEM (loại 100 A) kẹp quanh dây L của tải. Dây áp của PZEM nối vào J3 |
| Nguồn | Giữ nguyên T2 → cầu diode → L7805. Phía TTL của PZEM lấy 5 V từ J5 |
| Nối TTL | Dây dupont J5 → PZEM, nối theo nhãn trên module: 5V–5V, GND–GND, PB10 (TX của MCU) → RX của PZEM, TX của PZEM → PB11 (RX của MCU) |
| Chi phí | Không tăng, vì PZEM đã mua. Nếu bỏ hẳn kênh ADC thì tiết kiệm khoảng 200.000 đ (SCT-013 và T1) |

**Điểm cần kiểm tra:**
- [Có khả năng cao] PZEM v3 chỉ trả lời Modbus khi phía 220 V của nó có điện. Phải cấp điện qua J3 mới
  thử giao tiếp được.
- [Có khả năng cao] Ngõ RX của PZEM là LED của opto, kéo lên 5 V. Cấu hình PB10 là open-drain: mức thấp
  bật LED, nhả ra thì LED tắt. Không cần điện trở kéo lên ngoài.
- [Ước đoán] Có module PZEM nhái. Ngay khi nhận hàng, so V và I của PZEM với đồng hồ vạn năng và với tải
  điện trở đã biết công suất.

## 4. Firmware thay đổi

| Phần | Mức 1 (lai) | Mức 2 (chỉ PZEM) |
|---|---|---|
| T_Measure (ADC) | Giữ; chỉ dùng để tính đặc trưng dạng sóng | Tắt (không tạo task); TIM3, ADC, DMA không khởi động |
| T_Pzem | Bật; chu kỳ 1 s; gửi `MeasFrame` (src = PZEM) cho kWh và hiển thị | Bật; là nguồn duy nhất của `MeasFrame` |
| Ghép dữ liệu | T_NILM lấy P và E từ PZEM; ΔQ có dấu, H3, H5, dòng khởi động từ ADC | T_NILM chỉ có P, \|Q\| = √(S² − P²) với S = V·I, PF |
| Phát hiện sự kiện | Như phương án chính (10 Hz từ ADC) | Chạy ở 1 Hz: trung vị cửa sổ 3 s; trễ phát hiện 3–5 s (vẫn đạt NFR5 nếu ≤ 5 s; ghi rõ trong báo cáo) |
| Hiệu chuẩn | Không cần cho P (PZEM); giữ KV, KI để chuẩn hóa đặc trưng | Không cần |

**Driver Modbus-RTU cho PZEM** [Có khả năng cao, theo tài liệu PZEM-004T v3]:
- Khung truyền:
  - UART 9600 baud, 8N1.
  - Địa chỉ slave mặc định 0x01. Địa chỉ chung 0xF8 dùng khi chỉ có 1 PZEM.
- Đọc số đo: gửi `01 04 00 00 00 0A CRC_L CRC_H` (hàm 0x04, đọc 10 thanh ghi input từ 0x0000).

  | Thanh ghi | Đại lượng | Đơn vị |
  |---|---|---|
  | 0 | V | 0,1 V |
  | 1–2 | I | 0,001 A; 32 bit, word thấp trước |
  | 3–4 | P | 0,1 W |
  | 5–6 | E | 1 Wh |
  | 7 | f | 0,1 Hz |
  | 8 | PF | 0,01 |
  | 9 | Cờ báo động | |

- CRC16 Modbus: đa thức 0xA001, giá trị khởi đầu 0xFFFF.
- Xóa bộ đếm năng lượng: hàm 0x42.
- Tiếp nhận: chờ tối đa 200 ms. Nếu sai CRC hoặc quá thời gian thì thử lại 2 lần rồi đặt cờ `!VALID`.
  Giao diện hiện "Mất PZEM".
- Kiểm thử driver trước trên PC: Python + CP2102 gửi đúng khung trên. Đã có trong lịch 5/12 của phương án
  chính.

## 5. Thuật toán thay đổi (mức 2)

| Hạng mục | Phương án chính | Mức 2 |
|---|---|---|
| Đặc trưng | ΔP, ΔQ có dấu (+ ΔI3, ΔI5, dòng khởi động) | ΔP, Δ\|Q\|, ΔPF |
| Tần số dữ liệu | 50 khung/s | Khoảng 1 khung/s |
| Thiết bị phân biệt được | Cả thiết bị có P gần nhau nhưng khác tính chất (cảm, phi tuyến) | Chủ yếu dựa vào P. Chọn bộ thiết bị có P khác nhau rõ (chênh ≥ 30 %) |
| Kỳ vọng nhận dạng | ≥ 80 % (5 thiết bị) | ≥ 80 % với bộ thiết bị chọn lại [Ước đoán] |
| Tổ hợp 2 thiết bị | Nếu kịp | Bỏ |

- Mô hình Python được huấn luyện lại trên dữ liệu PZEM: thu mới bằng T_Pzem hoặc từ log của PC.
- Giữ nguyên quy trình 5 lần học + phần còn lại để thử.

## 6. Lịch khi kích hoạt

| Thời điểm kích hoạt | Điều chỉnh |
|---|---|
| 8/12 (K1) | 9/12: TV2 viết T_Pzem + chuyển `MeasFrame` sang PZEM, TV3 thu lại dữ liệu ở 1 Hz. 10/12 trở đi theo lịch phương án chính (giao diện, lưu trữ, NILM bằng C). Mốc 2 giữ 15/12 |
| 9/12 (K2, K4) | Như trên, trễ 1 ngày. Lấy bớt 1 ngày dự phòng (20/12) |
| 11/12 (K3) | Mức 1: thêm phần ghép dữ liệu trong ngày 11/12. Mức 2: như K1, lấy 2 ngày dự phòng |
| Sau 13/12 | Chỉ dùng mức 1 (lai). Không chuyển sang mức 2 nếu không thật cần, vì không còn thời gian thu lại dữ liệu |

## 7. Nghiệm thu khi chạy phương án dự phòng

| Chỉ số | Mức 1 | Mức 2 |
|---|---|---|
| Sai số P, kWh | Theo PZEM (đạt sẵn) | Theo PZEM (đạt sẵn) |
| Giao tiếp PZEM | ≥ 99 % khung hợp lệ trong 1 giờ | ≥ 99 % khung hợp lệ trong 1 giờ |
| Phát hiện sự kiện | ≥ 95 % | ≥ 90 % (1 Hz) |
| Nhận dạng | ≥ 80 % | ≥ 80 % với bộ thiết bị chọn lại |
| Độ trễ hiển thị | ≤ 3 s | ≤ 5 s |

## 8. Viết vào báo cáo thế nào

- Phần phân tích B1→B7 giữ nguyên. Ma trận K1 đã cho thấy vì sao PZEM chỉ là dự phòng: ít dữ liệu cho
  NILM, trái tinh thần "hạn chế module".
- Ghi rõ:
  - Phương án nào đã thử và kết quả thử (biên bản Mốc 1).
  - Lý do kích hoạt.
  - Phần nào của mạch chính vẫn dùng được.
  - Kết quả cuối.
- Phần mạch đo tự thiết kế vẫn có trong báo cáo, gồm thiết kế, tính toán và số đo vòng 1, như một kết quả
  kỹ thuật có giá trị.

## 9. Rủi ro riêng của phương án dự phòng

| # | Rủi ro | Phòng ngừa | Ứng phó |
|---|---|---|---|
| D1 | PZEM nhái, đo sai | Kiểm ngay khi nhận bằng tải đã biết công suất | Đổi hàng; mua ở ICDayRoi |
| D2 | Không giao tiếp được (mức logic, đảo TX/RX) | PB10 open-drain, PB11 chịu được 5 V; thử trước bằng CP2102 | Đảo dây; kiểm tra lại cấu hình USART3 |
| D3 | 1 Hz quá chậm cho thiết bị có thời gian quá độ ngắn | Dùng trung vị 3 s | Mức 1 (lai) nếu kênh ADC còn dùng được |
| D4 | Dây 220 V nối vào PZEM lỏng | Domino siết chặt, có vỏ | Kiểm tra trước mỗi buổi thử |
