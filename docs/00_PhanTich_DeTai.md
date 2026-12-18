# Phân tích đề tài NILM theo quy trình top-down B1 → B7

Đề tài: Thiết bị nhận dạng tải điện từ một điểm đo (NILM — Non-Intrusive Load Monitoring) dùng STM32F103C8T6.
Môn: Thiết kế hệ thống nhúng, HCMUTE. GVHD: PGS.TS Phan Văn Ca. Nhóm 3 thành viên.
Phiên bản: 1.0, ngày 4/12/2026. Thời hạn: 2/12/2026 → 22/12/2026.

**Quy ước mức tin cậy**

| Nhãn | Ý nghĩa |
|---|---|
| [Chắc chắn] | Có từ datasheet, tính toán, hoặc đã kiểm tra |
| [Có khả năng cao] | Từ nguồn đáng tin nhưng chưa kiểm trên linh kiện thật |
| [Ước đoán] | Giả định, phải đo lại |

**Dẫn chiếu bài giảng**

| Mã | Bài giảng |
|---|---|
| L01 | Introduction |
| L02 | Hardware |
| L03 | Processors |
| L06 | Peripherals and Interfacing |
| L08 | Design Technology |
| L09 | Specifications and Modeling |
| L10 | Concurrent Process Model |

Tài liệu ngoài đánh số [1], [2]…, danh sách ở **mục 10**.

---

## 0. Tóm tắt

- **Bài toán.** Đặt một thiết bị ở đầu ổ cắm kéo dài. Thiết bị đo điện áp và dòng điện tổng, nhận ra thiết bị
  nào vừa bật hoặc tắt, rồi cộng điện năng (kWh) và tiền điện cho từng thiết bị. Mọi xử lý chạy trên
  STM32, không dùng Wi-Fi.
- **Cách làm.** Theo quy trình top-down B1→B7 của môn học, chia 3 vòng xoắn ốc (L08 slide 51–55):
  - Vòng 1: mô hình trên breadboard và Python.
  - Vòng 2: mạch in và code C.
  - Vòng 3: tích hợp và đo kiểm.
- **Giải pháp chọn.** Biến dòng SCT-013-000 và biến áp đo áp nối vào ADC kép của STM32F103 (điểm 89/100
  trong ma trận quyết định). Phương án dự phòng là module PZEM-004T v3.
- **Chiến lược chắc chắn nhất.**
  - Mua PZEM ngay từ đầu, dùng làm đồng hồ chuẩn để hiệu chuẩn.
  - Dùng 1 mạch in chung cho cả hai phương án.
  - Firmware dùng chung giao diện `MeasFrame`.
  - Chỉ ăn mòn mạch in sau Mốc 1 (8/12).

### 0.1 Thay đổi so với đặc tả gốc (đọc trước)

| Mục | Đặc tả gốc | Bản chốt | Lý do |
|---|---|---|---|
| Biến áp | 1 biến áp 9-0-9 V 5 W. Một nửa cuộn chỉnh lưu nửa chu kỳ, nửa kia dùng để đo | 2 biến áp 9 VAC 200 mA. T1 chỉ đo (không tải), T2 cấp nguồn qua cầu 4 diode | Xem chú thích 1 |
| Burden | 200 Ω | 180 Ω 1 % 1/2 W | Xem chú thích 2 |
| Phân áp | 120 kΩ / 10 kΩ | 180 kΩ / 12 kΩ | Thứ cấp chạy không tải có thể lên ~14 V RMS [Ước đoán]. Giữ tín hiệu ở ADC trong khoảng 0,31–2,79 V |
| Offset 1,65 V | 2 × 10 kΩ + 10 µF, dùng chung 2 kênh | Mỗi kênh một điểm riêng (VMID_V, VMID_I), mỗi điểm 10 kΩ/10 kΩ + 100 µF | Điểm chung có trở kháng ~32 Ω ở 50 Hz, làm dòng kênh áp lọt sang kênh dòng và sinh công suất giả cỡ vài W |
| Lọc chống chồng phổ | RC 1 kΩ + 100 nF ở cả 2 kênh | Kênh áp: Thevenin 11,25 kΩ + 10 nF. Kênh dòng: 10 kΩ + 10 nF | Bộ phân áp đã có sẵn trở kháng. 10 kΩ nối tiếp hạn dòng vào diode kẹp. Hai bộ lọc làm 2 kênh lệch pha 0,34°; tính cả biến áp T1 thì khoảng 3,3°. Bù bằng phần mềm (PHASECAL) |
| Cầu chì sơ cấp | 0,25 A F | 0,2 A F, kèm 0,25 A F để dự phòng | Thegioiic không bán loại chậm (T). Phân tích I²t dòng khởi động của 2 biến áp nhỏ cho thấy 0,2 A F là đủ |
| Cổng PZEM | Không có | USART3 (PB10/PB11 chịu được 5 V), TX cấu hình open-drain | PZEM dùng mức logic 5 V. PA2/PA3 không chịu được 5 V |
| Tụ vào L7805 | Không ghi | 100 nF (không dùng 330 nF) | Tụ 2200 µF đặt ngay cạnh L7805. Datasheet chỉ bắt buộc 0,33 µF khi ổn áp ở xa tụ lọc. Tụ 330 nF phải mua tối thiểu 20 con |

Chú thích:

1. Lý do dùng 2 biến áp:
   - Chỉnh lưu nửa chu kỳ tạo thành phần một chiều trong lõi thép, làm lõi từ hóa lệch.
   - Dòng tải nguồn làm sụt áp và méo cuộn đo, gây sai số tương quan với chính dòng tiêu thụ của mạch.
     OpenEnergyMonitor ghi nhận đúng hiện tượng này: lấy nguồn từ chính adapter đo áp làm xấu tín hiệu áp
     và số đo công suất thực [3].
   - Loại 9 V 200 mA có sẵn hàng.
2. Lý do đổi burden: Thegioiic ghi tỉ số 1:1800. Với 200 Ω, ở 10 A điện áp đỉnh lên 1,57 V, sát mép ADC.
   Với 180 Ω, đỉnh chỉ 1,41 V. Loại 1/2 W chịu được khi kẹp nhầm vào dây trên 30 A.

---

## B1. Danh sách khách hàng và bên liên quan (customer list)

| # | Khách hàng / bên liên quan | Vai trò | Nhu cầu chính | Dẫn tới yêu cầu |
|---|---|---|---|---|
| K1 | Hộ gia đình | Người dùng cuối | Biết thiết bị nào tốn điện và tốn bao nhiêu tiền. Dễ dùng, an toàn, không cần Internet | FR1–FR7, NFR5, NFR7 |
| K2 | Phòng trọ, người ở ghép | Chia tiền điện | Tiền điện theo từng thiết bị | FR5 |
| K3 | GVHD | Đặt ràng buộc và chấm điểm | Theo đúng quy trình B1→B7. Hạn chế module, chi phí thấp. Mạch in 1 mặt làm tay, linh kiện xuyên lỗ | NFR8, NFR9, các lựa chọn ở B4, B5 |
| K4 | Nhóm sinh viên | Phát triển và bảo trì | Làm xong trong 3 tuần với công cụ sẵn có. Chỉ có đồng hồ vạn năng, không có oscilloscope | NFR11, chiến lược 2 phương án, FR8 |
| K5 | Thegioiic, ICDayRoi | Nhà cung cấp | Linh kiện còn hàng, giá hợp lý | BOM |
| K6 | EVN | Quy định giá điện | Biểu giá bậc thang 5 bậc áp dụng từ 1/11/2026 | FR5 |

---

## B2. Yêu cầu

Theo L03 slide 89–90, yêu cầu chia thành hai loại:
- **Yêu cầu chức năng**: hệ thống phải làm gì.
- **Yêu cầu phi chức năng**: ràng buộc lên các chỉ số thiết kế (design metric, L01). Loại này lại chia hai:
  - *Chỉ số bị ràng buộc* (constrained metric): bắt buộc đạt.
  - *Chỉ số tối ưu* (optimization metric): càng tốt càng hay.

### B2.1 Yêu cầu chức năng (FR)

| ID | Yêu cầu | Ưu tiên | Kiểm chứng |
|---|---|---|---|
| FR1 | Đo Vrms, Irms, P, Q, PF, f của tổng tải. Hiển thị cập nhật mỗi 1 s | Bắt buộc | So với PZEM |
| FR2 | Phát hiện sự kiện bật/tắt của thiết bị ≥ 20 W | Bắt buộc | Bật/tắt có ghi chép, đếm tỉ lệ phát hiện |
| FR3 | Nhận dạng thiết bị đã học bằng kNN. Báo "không xác định" khi không khớp | Bắt buộc | Bộ thử 5 thiết bị, ≥ 20 sự kiện |
| FR4 | Chế độ học: bấm Học, bật thiết bị, chọn tên từ danh sách có sẵn bằng nút Chọn, rồi lưu | Bắt buộc | Học thêm 1 thiết bị mới ngay trên máy. Đã làm 15/12/2026 (v1.2): xem bảng nút ở B3.2 |
| FR5 | Cộng kWh cho từng thiết bị và phần "khác". Tính tiền theo biểu giá 5 bậc, chia tiền theo tỉ lệ điện năng | Bắt buộc | So tổng kWh với bộ đếm năng lượng của PZEM |
| FR6 | Màn hình có 3 trang: trang tổng; trang danh sách thiết bị (trạng thái, P, kWh, tiền); trang học | Bắt buộc | Kiểm tra giao diện |
| FR7 | Lưu điện năng và dữ liệu học vào flash, giữ được khi mất điện. RTC giữ giờ bằng pin CR2032 | Bắt buộc | Rút điện, cắm lại, đối chiếu |
| FR8 | Xuất mẫu thô và đặc trưng qua UART cho PC (chế độ thu dữ liệu) | Bắt buộc (để phát triển) | Script Python nhận đủ 640 cặp mẫu |
| FR9 | Đọc PZEM-004T qua UART (Modbus-RTU) | Bắt buộc | Đọc V, I, P, E, PF, f |
| FR10 | Đặc trưng hài ΔI3, ΔI5 và tỉ số dòng khởi động | Nếu kịp | So độ chính xác nhận dạng khi có và không có đặc trưng này |
| FR11 | Nhận dạng tổ hợp 2 thiết bị bật cùng lúc | Nếu kịp | Bộ thử tổ hợp |

### B2.2 Yêu cầu phi chức năng (NFR)

| ID | Chỉ số | Loại | Giá trị yêu cầu | Mục tiêu tối ưu |
|---|---|---|---|---|
| NFR1 | Sai số công suất P (tải ≥ 100 W) so với PZEM | Ràng buộc (Mốc 1) | ≤ 5 % | ≤ 2 % |
| NFR2 | Sai số Vrms; sai số Irms khi I ≥ 0,5 A | Ràng buộc | ≤ 2 %; ≤ 3 % | ≤ 1 % |
| NFR3 | Tỉ lệ nhận dạng đúng (5 thiết bị, ≥ 20 sự kiện) | Ràng buộc (Mốc 2) | ≥ 80 % | ≥ 90 % |
| NFR4 | Phát hiện sự kiện; báo sai | Ràng buộc | ≥ 95 %; ≤ 1 lần/giờ | |
| NFR5 | Độ trễ hiển thị sau khi tải ổn định | Ràng buộc | ≤ 3 s | ≤ 1,5 s |
| NFR6 | Dải đo | Ràng buộc | 0–10 A, 180–250 V | |
| NFR7 | An toàn | Ràng buộc | Có cầu chì; cách ly HV–LV ≥ 6 mm trên PCB; có vỏ che, không chạm được phần 220 V | |
| NFR8 | Chi phí vật tư 1 bộ PA chính, không tính dụng cụ | Tối ưu | ≤ 700.000 đ | Càng thấp càng tốt |
| NFR9 | Mạch in | Ràng buộc | 1 mặt, linh kiện xuyên lỗ, làm tay; ≤ 150 × 100 mm | Nhỏ hơn |
| NFR10 | Công suất tự tiêu thụ | Tối ưu | ≤ 2 W [Ước đoán] | |
| NFR11 | Thời gian ra sản phẩm (time-to-market, L01) | Ràng buộc | Xong ngày 22/12/2026 | |
| NFR12 | Điện năng bị mất khi mất điện đột ngột | Ràng buộc | ≤ 10 phút tích lũy. Nếu ghi khẩn chạy được thì 0 | |

**Đặc tả không hình thức → đặc tả tinh chỉnh.** Hai bảng trên là đặc tả không hình thức. Đặc tả tinh
chỉnh, thực thi được (L03 slide 91–92) là **mô hình Python** chạy trên dữ liệu thật thu qua UART. Mô hình
gồm: tính đại lượng điện mỗi chu kỳ, bộ phát hiện sự kiện và kNN. Code C trên MCU phải cho cùng kết quả
với mô hình này trên cùng bộ dữ liệu.

---

## B3. Phân tích chức năng

### B3.1 Phân rã chức năng

```
                         ┌──────────────────────────────────────────────────────────────┐
 220 VAC ──► F9 Nguồn &  │  F1 Thu tín hiệu ─► F2 Tính đại lượng ─► F3 Phát hiện sự kiện │
            bảo vệ ──────┤  (cảm biến, điều     mỗi chu kỳ 20 ms      (trung vị trước/sau) │
                         │   hòa, ADC, DMA)     V,I,P,Q,PF,f,H3,H5          │            │
                         │                            │                     ▼            │
                         │                            │          F4 Trích đặc trưng +    │
                         │                            │             nhận dạng kNN        │
                         │                            ▼                     │            │
                         │        F8 Xuất dữ liệu ◄── MeasFrame ──► F5 Trạng thái thiết  │
                         │        qua UART (PC)                    bị, kWh, tiền điện  │
                         │                                                  │            │
                         │        F7 Giao diện (OLED, 2 nút, học) ◄─────────┤            │
                         │                                                  ▼            │
                         │                                   F6 Lưu trữ (flash, RTC)     │
                         └──────────────────────────────────────────────────────────────┘
```

| Chức năng | Đầu vào → đầu ra | Tốc độ, thời hạn | Phân về |
|---|---|---|---|
| F1 Thu tín hiệu | Điện áp, dòng điện → cặp mẫu 12 bit | 3.200 cặp/s (12,8 KB/s) | Phần cứng (analog) + ngoại vi (TIM3, ADC, DMA) |
| F2 Tính đại lượng | 64 cặp mẫu → 1 khung đo | 50 khung/s. Phải xong trong < 20 ms | Phần mềm (T_Measure) |
| F3 Phát hiện sự kiện | Chuỗi P, Q → sự kiện ±ΔP | Xử lý 10 lần/s. Phát hiện chậm nhất 3 s | Phần mềm (T_NILM) |
| F4 Nhận dạng | Đặc trưng → nhãn thiết bị | Theo sự kiện (< 1 lần/phút) | Phần mềm (T_NILM) |
| F5 Điện năng, tiền | Trạng thái thiết bị, P → kWh, đồng | 1 lần/s | Phần mềm (T_NILM) |
| F6 Lưu trữ | Bộ đếm, dữ liệu học → flash | 10 phút/lần và khi mất điện | Phần mềm (T_Storage) + flash, RTC |
| F7 Giao diện | Nút → màn hình | Vẽ 5 lần/s. Phản hồi nút ≤ 200 ms | Phần cứng (OLED, nút) + phần mềm (T_UI) |
| F8 Xuất dữ liệu | Mẫu, khung đo → UART | Từng đợt 640 cặp (2,5 KB) | USART1 + phần mềm |
| F9 Nguồn và bảo vệ | 220 VAC → 5 V, 3,3 V | Liên tục, giữ được ≥ 44 ms khi mất điện | Phần cứng |

**Chia phần cứng và phần mềm** (đồng thiết kế, L08):
- Phần cứng chỉ làm những việc phần mềm không làm được: cách ly, điều hòa tín hiệu, lọc chống chồng phổ,
  bảo vệ, cấp nguồn.
- Mọi thứ còn lại làm bằng phần mềm để dễ sửa trong 3 tuần.

### B3.2 Mô hình hành vi (L09, L03: FSM)

**FSM của bộ phát hiện sự kiện (F3)**

| Trạng thái | Điều kiện chuyển | Hành động |
|---|---|---|
| ỔN_ĐỊNH | Mỗi mẫu 10 Hz: \|P − trung vị 1 s trước\| > 15 W, hoặc \|h3 − trung vị\| > 20 mA → sang QUÁ_ĐỘ | Lưu trung vị 1 s trước sự kiện. Lưu đỉnh Irms để tính dòng khởi động |
| QUÁ_ĐỘ | max − min của P trong 1 s gần nhất ≤ 10 W → sang XÁC_NHẬN. Quá 5 s → sang XÁC_NHẬN, đánh dấu "chưa ổn định" | Cập nhật đỉnh Irms và bước nhảy lớn nhất mỗi hướng (làm thời điểm sự kiện) |
| XÁC_NHẬN | \|ΔP\| ≥ 20 W, hoặc \|Δh3\| ≥ 25 mA → phát sự kiện. Ngược lại bỏ qua | Tính ΔP, ΔQ, Δh3 (trung vị 1 s sau − trước); quay về ỔN_ĐỊNH |

Cập nhật 14/12/2026 theo dữ liệu thật: thêm điều kiện h3 vì sạc laptop chỉ 12–53 W, nhiều lúc dưới 20 W, nhưng h3 luôn
≥ 36 mA khi cắm. "Ổn định" đổi từ độ lệch chuẩn sang max − min để chỉ dùng số nguyên (cài đặt: `python/nilm_ref.py`).

**FSM giao diện (F7)**

| Trạng thái | Nút Chọn | Nút Học | Ghi chú |
|---|---|---|---|
| TỔNG (V, I, P, kWh, tiền) | Nhấn ngắn: sang trang THIẾT BỊ | Nhấn ngắn: vào HỌC | |
| THIẾT BỊ (danh sách) | Nhấn ngắn: thiết bị kế. ~~Nhấn giữ: về TỔNG~~ (v1.2: giữ Chọn 5 s là xóa kWh) | Nhấn ngắn: vào HỌC | |
| HỌC: chờ sự kiện | | Nhấn giữ: hủy | Bật thiết bị, chờ hiện ΔP và ΔQ |
| HỌC: chọn tên | Nhấn ngắn: tên kế. Nhấn giữ: lưu | Nhấn giữ: hủy | Thiết kế đầu: ~12 tên sẵn. v1.2: 10 tên sẵn (`quat`, `sac_laptop`, `am_dun`, …) và `tb<n>` |

Thao tác nút đã làm ở firmware v1.2 (15/12/2026; bảng dưới thay cả bảng trên, bảng trên chỉ còn là thiết kế ban đầu):

| Thao tác | Kết quả |
|---|---|
| Bấm nhanh Chọn | Đổi trang |
| Bấm nhanh Học | Vào học: màn CHỌN TÊN (10 tên có sẵn và `tb<n>`; Chọn = tên kế, Học = chốt; 30 s không bấm thì về màn thường), rồi màn LẤY MẪU (Học = thêm 1 mẫu, Chọn = xong, lưu) |
| Giữ Chọn 5 s | Xóa kWh, bắt đầu kỳ mới. OLED hiện thanh đếm ngược "GIU <s>s: XOA kWh" |
| Giữ cả Học và Chọn 5 s | Xóa tập học và lưu. OLED hiện "GIU <s>s: XOA HOC" |

Giới hạn khi học trên máy: tối đa 6 thiết bị × 10 mẫu. Đã đủ 6 thiết bị thì tên mới bị từ chối ("DA DU 6 TB"), tên đã có
vẫn học thêm được. Đường nạp từ PC (`nilm add`, `nilm_eval.py upload`) giữ giới hạn cũ 8 lớp, 64 mẫu.

### B3.3 Mô hình tiến trình đồng thời (L10)

| Task | Ưu tiên | Kích hoạt | Ngăn xếp | Giao tiếp |
|---|---|---|---|---|
| T_Super | Cao (osPriorityHigh) | 500 ms | 384 B | Đọc nhịp sống của mọi task (`alive`); nạp IWDG, nháy LED; task nào im quá 2 s thì ghi tên vào thanh ghi backup rồi reset |
| T_Measure | Trên trung bình | Ngắt nửa và đầy bộ đệm DMA (20 ms) | 768 B | Ghi `MeasFrame` mới nhất; khi bật luồng thì gửi vào hàng đợi qStream (50/s); gửi mọi khung vào qMeas cho T_NILM |
| T_Comm | Trung bình | Byte UART đến, có khung luồng, hoặc 20 ms | 896 B | Dòng lệnh (svc_cli), khung nhị phân MEAS/CAPTURE/REPLAY với PC qua USART1 |
| T_Pzem | Dưới trung bình | 1 s (chỉ hỏi PZEM khi bật bằng lệnh `pzem on`: PA dự phòng hoặc hiệu chuẩn) | 512 B | Ghi `MeasFrame` (src = PZEM) mới nhất |
| T_NILM | Trung bình | Nhận từ qMeas (20 ms), báo sống mỗi 100 ms | 768 B | Gom 5 khung thành mẫu 10 Hz, phát hiện sự kiện, phân lớp kNN, cập nhật bảng thiết bị đang chạy (sau mutex NILM); vòng sự kiện trong svc_nilm thay cho qEvent |
| T_UI | Thấp | 200 ms + cờ sự kiện của nút; 50 ms khi có nút đè | 768 B | Đọc `MeasFrame` và bộ đếm; đọc bảng thiết bị và sự kiện gần nhất qua `svc_nilm_view()`. Từ v1.2: học bằng nút (`svc_nilm_learn`), giữ nút để xóa kWh (`svc_energy_reset_month`) hoặc xóa tập học (`svc_nilm_clear`), xin T_Storage lưu tập học (`svc_storage_request_save_nilm`) |
| T_Storage | Thấp | Yêu cầu ghi (hàng đợi); v2 thêm 10 phút hoặc cờ mất điện | 512 B | Ghi flash (hiệu chuẩn ở 2 trang A/B ghi luân phiên) |

Cập nhật 12/12/2026 (firmware v1, xem `docs/superpowers/specs/2026-12-12-firmware-rules-design.md`): thêm T_Comm
(tách truyền nhận UART khỏi T_Measure) và T_Super (giám sát, chó canh). Ưu tiên và ngăn xếp lấy từ
`firmware/NILM_FW/App/config/app_tasks.h`; T_Super cao nhất để vẫn ghi được tên task bị treo khi một task khác
chiếm CPU. Bảng đầy đủ sinh tự động trong `firmware/NILM_FW/BAN_GIAO.md`.

Giao diện chung cho 2 phương án:

```c
typedef struct {
    uint32_t t_ms;        /* thời điểm (tick)                               */
    int32_t  v_mV;        /* Vrms, mV                                       */
    int32_t  i_mA;        /* Irms, mA                                       */
    int32_t  p_dW;        /* công suất tác dụng, 0,1 W                      */
    int32_t  q_dvar;      /* công suất phản kháng, 0,1 var (PZEM: không dấu) */
    uint16_t pf_x1000;    /* hệ số công suất × 1000                         */
    uint16_t f_cHz;       /* tần số, 0,01 Hz                                */
    uint16_t h3_mA, h5_mA;/* hài bậc 3, 5 của I (PA chính; PZEM = 0)        */
    uint16_t seq;         /* số thứ tự khung, +1 mỗi khung, quay vòng 16 bit */
    uint8_t  src;         /* MEAS_SRC_ADC hoặc MEAS_SRC_PZEM                */
    uint8_t  flags;       /* VALID, CLIPPED, VLOSS, STALE                    */
} MeasFrame;              /* đúng 32 B (_Static_assert), gửi nguyên khối qua UART */
```

`seq` thêm ngày 12/12/2026: PC nhận luồng biết ngay khung nào bị mất (đếm khoảng trống của seq).

### B3.4 Giao thức UART với PC (firmware v1)

USART1 115200 8N1 (đổi được bằng lệnh `baud`, 9600–921600). Trên cùng một đường có hai loại dữ liệu:

- **Dòng lệnh** (ASCII, ≤ 64 ký tự, kết thúc CR hoặc LF). Mạch trả đúng 1 dòng `OK <lệnh> …` hoặc
  `ERR <mã> <tên>`. Lệnh: `help ver stat [stk] reg meas raw cap stream on|off baud <n>
  cal [set kv ki k | save | default] pzem [on|off] replay fault reset test assert|hard|hang
  nilm [cls | run | add <tên> <dp> <dq> <dh3> | clr | reset | save] learn [<tên>]` (2 lệnh cuối thêm 14/12/2026).
  Thêm 15/12/2026 (kWh và tiền điện): `time [<YYYY-MM-DD> <HH:MM:SS>]` (đọc hoặc đặt giờ RTC; `nilm_uart.py time` đặt theo
  đồng hồ PC rồi đọc lại), `kwh [dev | save | reset]` (tổng tháng, từng thiết bị `tên:Wh:lần:đồng`, ghi trang 63, xóa số
  liệu tháng), `pzem` có thêm `ewh=<Wh>`; `stat` có thêm `st_urg`, `vlf`, `vlq`, `rtc_err`.
  Dòng trả lời dài quá 399 ký tự (chỉ `stat` khi mọi bộ đếm rất lớn) bị cắt và kết thúc bằng `~` trước CR LF.
- **Khung nhị phân**: `A5 5A | loại u8 | dài u16 LE | stt u16 LE | dữ liệu ≤ 256 B | CRC16-MODBUS LE`, CRC tính
  từ byte loại. Dòng lệnh chỉ có ASCII nên byte A5 luôn là đầu khung.

| Loại | Hướng | Dữ liệu |
|---|---|---|
| 01 MEAS | mạch → PC | `MeasFrame` 32 B (khi bật `stream on`) |
| 02 CAPTURE | mạch → PC | 64 cặp mẫu thô u32 (áp bit 11:0, dòng bit 27:16); lệnh `cap` gửi 8 khung, stt 0..7 |
| 03 REPLAY_IN | PC → mạch | 64 cặp {u16 áp, u16 dòng}; stt = 0 khởi tạo lại bộ DSP replay |
| 04 REPLAY_OUT | mạch → PC | 84 B: kết quả DSP 52 B (đơn vị LSB) + `MeasFrame` 32 B; PC so từng bit với `python/dsp_ref.py` |
| 05 NILM_EV | mạch → PC | proto_nilm_ev_t 32 B (khi bật `stream on`, stt = số thứ tự sự kiện): `t_ms u32 | act u8 (1 bật, 2 tắt) | flags u8 (1 vừa học, 2 không xác định) | n_run u8 | dự trữ u8 | ΔP i32 (0,1 W) | ΔQ i32 (0,1 var) | Δh3 i32 (mA) | tên char[12]` |

Công cụ PC: `python/nilm_uart.py` (lệnh con `ports cmd stream capture replay fuzz`), định dạng ở
`python/nilm_proto.py` và `firmware/NILM_FW/App/common/proto.h`.

---

## B4. Giải pháp

### B4.1 Cảm biến đo (ma trận quyết định K1)

Tiêu chí và trọng số (tổng 100):

| Mã | Tiêu chí | Trọng số |
|---|---|---|
| TC1 | Dữ liệu cho NILM (dạng sóng, P, Q, hài) | 25 |
| TC2 | Độ chính xác | 15 |
| TC3 | An toàn, cách ly | 20 |
| TC4 | Chi phí | 10 |
| TC5 | Hợp ràng buộc của thầy (ít module, tự thiết kế, xuyên lỗ) | 15 |
| TC6 | Khả thi trong 3 tuần | 15 |

Điểm chấm từ 1 đến 5. Tổng điểm = Σ(trọng số × điểm), tối đa 500.

| Phương án | TC1 | TC2 | TC3 | TC4 | TC5 | TC6 | Tổng | % |
|---|---|---|---|---|---|---|---|---|
| **CT SCT-013 + biến áp + ADC STM32** | 5 | 4 | 5 | 4 | 5 | 3 | **445** | **89 %** |
| Module PZEM-004T v3 | 1 | 5 | 4 | 3 | 1 | 5 | 300 | 60 % |
| ACS712 + phân áp điện trở trực tiếp | 4 | 2 | 1 | 5 | 3 | 3 | 290 | 58 % |
| IC đo điện năng HLW8032 | 2 | 4 | 2 | 4 | 3 | 2 | 265 | 53 % |

**Nhận xét**
- ACS712 kèm phân áp trực tiếp làm MCU nằm ở điện thế lưới. Phương án này không an toàn, bị loại.
- PZEM có độ chính xác tốt nhất (0,5 % [Có khả năng cao]) và rủi ro thấp nhất. Nhưng PZEM chỉ trả về
  số đo khoảng 1 lần/giây, không có dạng sóng, Q không có dấu và không có hài. Vì vậy PZEM phù hợp làm
  **dự phòng và đồng hồ chuẩn**, không phù hợp làm phương án chính.

### B4.2 Các lựa chọn khác

| Chức năng | Phương án xét | Chọn | Lý do |
|---|---|---|---|
| Đo áp | Biến áp, ZMPT101B (module), phân áp trực tiếp | Biến áp T1 9 VAC chạy không tải | Có cách ly, xuyên lỗ, không phải module, giá 58 nghìn |
| Nguồn | Biến áp + 7805; HLK-PM01 (module); nguồn tụ | Biến áp T2 + cầu diode + L7805 | Nguồn tụ không cách ly nên bị loại. HLK là module. Biến áp + 7805 sửa được và minh họa được B7 |
| Hiển thị | OLED SSD1306 I2C; LCD1602; LED 7 đoạn | OLED 0,96" | Chỉ 2 dây, vẽ được đồ họa, 3,3 V, 57 nghìn |
| Lưu trữ | Flash nội; EEPROM AT24C; thẻ SD | Flash nội, 4 trang cuối: 60/61 hiệu chuẩn A/B, 62 tập học, 63 nhật ký kWh ghi tuần tự | Không tốn tiền. Ghi 10 phút/lần thì tuổi thọ khoảng 2,85 năm (tính ở B5.3, nhật ký chỉ còn trang 63) |
| Đồng hồ | RTC nội + VBAT; DS3231 | RTC nội + CR2032 | Blue Pill đã có thạch anh 32,768 kHz |
| Phần mềm | FreeRTOS; vòng lặp chính + ngắt | FreeRTOS (CMSIS-RTOS v2) | Các task có chu kỳ khác nhau. Áp dụng đúng L10 |
| Thuật toán | kNN; cây quyết định; mạng nơ-ron | kNN + ngưỡng loại bỏ | Học thêm thiết bị ngay trên máy. Không cần FPU |
| Kênh ra PC | USART1 + CP2102; USB CDC của Blue Pill | USART1 | Đơn giản. Một số Blue Pill hàn sai điện trở kéo D+ |

### B4.3 Thiết kế mạch đo (PA chính)

Cả 2 kênh theo mẫu của OpenEnergyMonitor: CT + burden + điểm offset [1], biến áp đo áp + phân áp + điểm offset [2].
Giá trị linh kiện được tính lại cho ADC 3,3 V của STM32 và cho dải 10 A.

**Kênh áp**

```
T1 thứ cấp S1 ──R1 180k 1%──┬── ADC_V (PA0) ──┬── C_V 10 nF ── GND
                            │                 ├── D5 1N4148 → 3V3 (kẹp trên)
T1 thứ cấp S2 ── GND        R2 12k 1%         └── D6 1N4148 ← GND (kẹp dưới)
                            │
                          VMID_V ≈ 1,61 V (R5 10k lên 3V3, R6 10k xuống GND, C3 100 µF)
```

- Tỉ số phân áp k = R2 / (R1 + R2) = 12 / 192 = 0,0625 [Chắc chắn].
- Mức một chiều:
  - VMID_V không đúng 1,65 V. Nguồn 1,65 V có trở kháng 5 kΩ, bị nhánh R1 + R2 = 192 kΩ (đi về GND qua thứ cấp T1)
    kéo xuống: VMID_V = 1,65 × 192 / 197 = 1,608 V [Chắc chắn].
  - Tại ADC_V = VMID_V × R1 / (R1 + R2) = 1,608 × 0,9375 = **1,508 V** [Chắc chắn]. Bản trước ghi 1,547 V là sai,
    vì đã bỏ qua việc VMID_V bị kéo xuống.
  - Ngspice và Proteus (5–6/12/2026) đều cho VMID_V 1,608 V và ADC_V 1,5075 V.
- Trường hợp xấu nhất:
  - Lưới 242 V, thứ cấp không tải ~14 V RMS [Ước đoán], tức đỉnh 19,8 V.
  - Biên độ tại ADC = 19,8 × 0,0625 = 1,24 V, nên ADC_V dao động trong 0,27–2,75 V (mô phỏng: 0,275–2,74 V).
  - Còn ≥ 0,27 V tới mỗi biên [Chắc chắn, với giả định 14 V].
- Lưới 220 V, thứ cấp ~11 V RMS:
  - Biên độ 0,97 V, nên ADC_V dao động trong 0,54–2,48 V. Ngspice và Proteus đều ra số này.
  - Biên độ tương đương khoảng 1.200 LSB (1 LSB = 0,806 mV). Độ phân giải đủ dùng.
- Lọc: Thevenin R1‖R2 = 11,25 kΩ, kết hợp 10 nF.
  - τ = 0,1125 ms, tần số cắt fc = 1,41 kHz.
  - Pha ở 50 Hz = atan(ωτ) = 2,02°.

**Kênh dòng**

```
SCT-013-000 ── J2 ──┬── R3 180 Ω 1/2 W ──┬──R4 10k──┬── ADC_I (PA1) ── C_I 10 nF ── GND
                    │                    │          ├── D7 → 3V3, D8 ← GND
                    └────────────────────┴── VMID_I = 1,65 V (R7, R8 10k, C4 100 µF)
```

- Ở 10 A RMS:
  - Dòng thứ cấp 5 mA (tỉ số 2000 [1] [6]) hoặc 5,56 mA (tỉ số 1800, theo Thegioiic).
  - Điện áp trên R3 là 0,90 V hoặc 1,00 V RMS, tức đỉnh 1,27 V hoặc 1,41 V.
  - ADC_I dao động trong 0,24–3,06 V [Chắc chắn].
- Lọc: (R4 + R3) × C_I = 10,18 kΩ × 10 nF.
  - τ = 0,1018 ms, fc = 1,56 kHz.
  - Pha ở 50 Hz = 1,83°.
- **Lệch pha do 2 bộ lọc:**
  - Tính tay: 2,02° − 1,83° = 0,19°.
  - Ngspice và Proteus: **khoảng 0,34°** (18 µs) [Có khả năng cao]. Tính tay bỏ sót 0,14° do tụ C3 ở VMID_V nằm
    nối tiếp R2, cộng thêm vào kênh áp. Proteus đọc được 0,25° ± 0,1°, khớp trong sai số đọc ảnh.
  - Sai số P khi PF = 0,5 nếu không bù: tan 60° × 0,0059 rad ≈ 1,0 %.
- **Lệch pha cả chuỗi, tính từ lưới:** biến áp T1 làm áp thứ cấp sớm pha. Với mô hình mẫu (điện trở cuộn sơ cấp
  1 kΩ, điện cảm 50 H) là 3,64°. Vì vậy ADC_V sớm hơn ADC_I khoảng **3,3°** (ngspice 3,31°, Proteus khoảng 3,4°).
  - Phần lớn độ lệch nằm ở biến áp, không ở bộ lọc. Biến áp thật cho số khác mô hình [Ước đoán].
  - Bù bằng PHASECAL (cách làm của EmonLib [4]): `V' = V[n−1] + k·(V[n] − V[n−1])`. PHASECAL bù luôn cả sai pha của
    CT và T1. Hệ số k phải **hiệu chuẩn trên mạch thật** với tải điện trở và PZEM (Mốc 1), không lấy số mô phỏng.
  - Lấy mẫu 3.200 Hz là 64 mẫu mỗi chu kỳ, tức 5,625° mỗi mẫu. Mức lệch 3,3° ứng với khoảng 0,6 mẫu, nằm trong tầm
    nội suy giữa 2 mẫu kề nhau của PHASECAL [Chắc chắn].
  - **Đo trên mạch thật (14/12/2026) cho kết quả ngược dấu với dự đoán.** Tải là bình đun thuần trở, R = 33,7 Ω, chạy
    6,3 A. Trên mẫu thô (lệnh `cap`), **ADC_V trễ sau ADC_I 3,73°** [Chắc chắn]. Hai lần chụp cho −3,70° và −3,76°.
    - [Có khả năng cao] Nguyên nhân: SCT-013-000 với burden 180 Ω làm dòng thứ cấp sớm pha nhiều hơn phần T1 làm áp sớm pha.
    - Bản firmware v1 làm trễ áp thêm 3,3°, nên tổng độ lệch thành 7,0°. Mạch đo ra Q = −176 var, PF = 0,992 với tải
      thuần trở. Mô hình `python/dsp_ref.py` chạy trên mẫu thô cũng tính ra −7,02°.
    - Cách sửa: cho k ∈ [0; 2), lưu dạng Q14. k = 1 là giữ nguyên; k > 1 là ngoại suy, làm áp **sớm** tối đa gần
      1 mẫu.
      - Pha thêm vào áp: φ(k) = atan2(−(1−k)·sin ω, k + (1−k)·cos ω), với ω = 2π·f/3.200.
      - Biên độ: |k + (1−k)·e^(−jω)|.
    - Ở f = 50,24 Hz, φ = +3,73° cho **k = 1,664 (27264 Q14)**. Biên độ áp khi đó ×1,0054; kv hiệu chuẩn lại sẽ bù
      phần này.
    - Kiểm lại trên chính mẫu thô: độ lệch còn −0,04°.
  - [Có khả năng cao] Lệch pha của SCT **đổi theo mức dòng**. Mẫu thô của quạt (0,2 A) cho −11,4°, của bình đun
    (6,3 A) cho −3,7°. Một hệ số k chỉ đúng quanh mức dòng đã dùng để hiệu chuẩn. Với tải vài chục W, Q còn sai đáng kể.
  - Con số 0,34° chỉ đúng khi C_V và C_I gần bằng nhau. Vì vậy C9, C10 dùng **tụ film polyester ±5 %**
    (2A103J), không dùng tụ gốm (chốt ngày 5/12/2026).
    - Với tụ gốm X7R (±10 %), hai bộ lọc có thể lệch tới khoảng **0,72°** (ngspice; Proteus khoảng 0,56°),
      sai số P khoảng 2,2 % ở PF = 0,5 nếu không bù [Có khả năng cao].
    - Với tụ gốm Y5V (−20/+80 %), lệch còn lớn hơn và trôi theo nhiệt độ.
    - PHASECAL bù được phần lệch cố định lúc hiệu chuẩn, không bù được phần trôi theo nhiệt.
- Tải nhỏ 20 W (0,09 A):
  - Điện áp trên burden ~8 mV RMS, tức ~10 LSB RMS.
  - Lấy trung vị qua nhiều chu kỳ thì đủ để thấy ΔP = 20 W [Có khả năng cao].
  - Nếu cần nhạy hơn: quấn 2 vòng dây L qua CT. Độ nhạy tăng gấp đôi, dải đo giảm còn 5 A.
- Bảo vệ (áp dụng cho cả 2 kênh):
  - **Bảo vệ chính là điện trở nối tiếp**, giữ dòng lỗi vào chân dưới mức chip chịu được: ±5 mA mỗi chân không chịu 5 V như PA0, PA1
    [Chắc chắn, bảng Absolute maximum ratings của DS5319 [7]]:
    - Kênh dòng: R4 10 kΩ. Khi kẹp nhầm CT vào dây 100 A, dòng vào chân chỉ khoảng 1 mA.
    - Kênh áp: R1 180 kΩ. Kể cả khi T1 chập sơ cấp sang thứ cấp (đỉnh 311 V), dòng chỉ khoảng 1,7 mA.
  - **1N4148 (D5–D8) là bảo vệ phụ** [Có khả năng cao] [13]:
    - 1N4148 bắt đầu dẫn ở khoảng 0,6 V, ngang với diode bảo vệ có sẵn trong STM32. Vì vậy nó không kẹp sớm hơn chip.
    - Vai trò thật: chia bớt dòng lỗi với diode trong chip, và giữ cho chip ít phải chịu dòng khi lỗi kéo dài,
      ví dụ lúc vừa cấp điện, VMID còn 0 V mà tín hiệu đã xuống dưới 0.
    - Diode Schottky (BAT85, khoảng 0,3 V) kẹp được trước chip, nhưng dòng rò ngược lớn hơn nhiều,
      làm méo nhẹ tín hiệu qua trở kháng 11 kΩ. Vì điện trở nối tiếp đã đủ bảo vệ, giữ 1N4148.
  - R3 1/2 W chịu được 0,45 W lúc kẹp nhầm vào dây 100 A.

**Offset riêng từng kênh**
- VMID = 1,65 V, trở kháng nguồn 5 kΩ. Tụ 100 µF cho tần số cắt 0,32 Hz và trở kháng 31,8 Ω ở 50 Hz.
- Dòng xoay chiều từ R2 chảy vào VMID_V tối đa ~0,1 mA, gây gợn ~3,3 mV.
  - Nếu dùng chung VMID, gợn này lọt sang kênh dòng thành dòng giả khoảng 26 mA (quy về sơ cấp), lệch pha
    90°, sinh Q giả và một phần P giả.
  - Tách riêng hai điểm VMID thì loại bỏ được hiện tượng này.

**Lấy mẫu (L02: định lý Nyquist, sample-and-hold)**

| Thông số | Giá trị | Tính toán |
|---|---|---|
| Tần số lấy mẫu | 3.200 Hz/kênh, tức 64 mẫu mỗi chu kỳ 50 Hz | TIM3: 72 MHz / (PSC 0 + 1) / (ARR 22499 + 1) = 3.200 Hz [Chắc chắn] |
| Tần số Nyquist | 1.600 Hz | Đủ cho hài tới bậc 31. Ta chỉ dùng H3 (150 Hz) và H5 (250 Hz) |
| Thời gian chuyển đổi | 84 chu kỳ = 7 µs | ADC clock 72/6 = 12 MHz; lấy mẫu 71,5 + chuyển đổi 12,5 chu kỳ. Thời gian lấy mẫu dài vì trở kháng nguồn ~11 kΩ [10] |
| Lệch thời điểm giữa 2 kênh | 0 | Chế độ dual regular simultaneous [8] [9] lấy mẫu V và I cùng lúc. Nếu một ADC quét lần lượt 2 kênh thì lệch 7 µs = 0,13° |
| DMA | Word 32 bit, bộ đệm 2 × 64 cặp | Ngắt nửa và đầy bộ đệm mỗi 20 ms |

- RC bậc 1 chỉ suy giảm ~3 dB ở 1,6 kHz. Thành phần trên 1,6 kHz của dòng tải dân dụng nhỏ, nên chấp
  nhận được [Có khả năng cao]. Nếu phổ đo cho thấy chồng phổ thì tăng C lên 22 nF.
- VDDA trôi theo LDO 3,3 V của Blue Pill. Đọc VREFINT (ADC1 kênh 17, kênh injected) định kỳ để bù.

**Tính toán mỗi chu kỳ (fixed-point)**
- Kiểu dữ liệu:
  - Mẫu đã trừ offset có kiểu int16 (±2048).
  - Tích có kiểu int32. Tổng 64 tích ≤ 2,7·10⁸ < 2³¹ [Chắc chắn].
- Công thức:
  - Vrms = KV·√(ΣV²/64)
  - Irms = KI·√(ΣI²/64)
  - P = KV·KI·ΣV·I/64
  - Q = KV·KI·Σ V[n−16]·I[n] / 64
  - S = Vrms·Irms
  - PF = P / S
  - f: đếm điểm qua 0 của V
- Offset trừ bằng bộ lọc IIR chậm trên trung bình mỗi chu kỳ.
- H3, H5: dùng thuật toán Goertzel trên 64 mẫu I. Mỗi bậc hài cần ~3 phép nhân mỗi mẫu.

### B4.4 Thuật toán NILM

Theo hướng phát hiện sự kiện và đặc trưng ΔP, ΔQ của Hart [20]. Dự án [5] dùng cùng phần cứng đo (emonPi) nhưng
nhận dạng bằng mạng nơ-ron trên máy tính; đề tài này chọn kNN để chạy được trên MCU.

Mô hình tham chiếu chạy được là `python/nilm_ref.py` (chỉ số nguyên, bản C ở App/nilm chép theo nó). Đánh giá bằng
`python/nilm_eval.py`. Cập nhật 14/12/2026 theo dữ liệu thật `data/raw/2026-12-14/`.

1. Lấy trung bình 5 khung 20 ms liên tiếp hợp lệ (10 Hz). Khung mất (seq nhảy cóc) hoặc khung lỗi thì bỏ phần đang gom.
   - Q được hiệu chỉnh theo tần số: q += p·(f_cHz − 5000)·329 / 2²⁰.
   - Lý do: firmware tính Q bằng V trễ 16 mẫu, chỉ đúng 90° khi f = 50 Hz. Tải thuần trở vì thế đo ra
     Q = −P·sin(90°·(f − 50)/50).
   - Đo 14/12: Q/P của ấm đun và bàn ủi dốc −0,029…−0,031 /Hz theo f (r = −0,89), lý thuyết −0,0314 /Hz. Sai số là
     ±9 var ở 1,4 kW khi lưới 49,86–50,16 Hz. Nên sửa tận gốc ở DSP firmware.
2. Phát hiện sự kiện bằng FSM ở B3.2. So trung vị của đoạn ổn định trước và sau, không so 2 mẫu kề nhau.
3. Vector đặc trưng x = [|ΔP|, |ΔQ|, |Δh3|], dùng cùng dạng cho bật và tắt. Chuẩn hóa z-score (×256, số nguyên) bằng
   trung bình và độ lệch chuẩn của tập học. ΔI5 và tỉ số khởi động chưa cần: 3 đặc trưng đã tách được 5 thiết bị.
4. kNN với k = 3, khoảng cách Euclid bình phương (tổng dùng int64).
   - Ngưỡng loại bỏ theo lớp = max(3 × khoảng cách trung bình trong lớp, 3 × khoảng cách trung bình mọi cặp cùng
     lớp). Lớp nhiễu (sạc) có vùng rộng hơn, và không lớp nào chặt hơn ngưỡng chung.
   - Láng giềng gần nhất vượt ngưỡng của lớp nó → "không xác định". Chỉ láng giềng nằm trong ngưỡng mới được bỏ
     phiếu, để thiết bị vừa học 1–2 lần không bị 2 láng giềng xa của lớp khác thắng phiếu.
5. Theo dõi thiết bị đang chạy:
   - Trong 20 s sau khi bật, cập nhật mức của thiết bị theo trung vị hiện tại. Ví dụ quạt cũ khởi động 33 W rồi
     tụt về 26 W.
   - Sự kiện tắt chọn thiết bị đang chạy gần nhất. Thiết bị thường: khoảng cách vượt ngưỡng của lớp → "không xác
     định". Không có thiết bị nào đang chạy → "không xác định" (ví dụ thiết bị đã chạy trước khi cắm mạch).
   - Tải nguồn xung (|Δh3| ≥ 25 mA và |ΔP| ≤ 16·|Δh3|; sạc ≤ 9,2, ấm đun 69, bàn ủi 72) tự đổi công suất.
     - Sự kiện bật mà kNN ra chính nó: là dao động, cộng vào, không báo.
     - Sự kiện tắt gần nó: nếu h3 sau vẫn cao hơn nền + các thiết bị khác quá 20 mA thì nó còn chạy (dao động),
       ngược lại là tắt.
     - Mức nền chỉ được trôi chậm (≤ 5 W, ≤ 10 mA), để nấc khởi động của sạc không lẫn vào nền.
   - Mỗi lần tắt được ghép cặp với một lần bật.
6. Kết quả trên dữ liệu 14/12 (128 nhãn: ấm đun, bàn ủi, quạt số 1, quạt số 3, sạc laptop; mỗi thiết bị có ở ≥ 2 phiên):

   | Chỉ số | Kết quả |
   |---|---|
   | Phát hiện sự kiện (lệch ≤ 2 s) | 128/128 |
   | Sự kiện giả (kể cả dao động của sạc) | 0 |
   | Nhận dạng sự kiện bật, bỏ một sự kiện ra | 63/63 |
   | Đầu-cuối, học trên các phiên khác rồi chạy phiên này (sót tính là sai) | 128/128 |
   | Chạy trực tiếp trên mạch 40 s | bàn ủi bật/tắt nhận đúng, không tải thì không có sự kiện |

   [Có khả năng cao] Các ngưỡng h3, nguồn xung và nền được chọn khi nhìn chính bộ dữ liệu này, nên con số trên là
   lạc quan. Phải kiểm lại trên phiên mới và thiết bị mới. Trước khi bổ sung các luật trên, kết quả là: phát hiện
   104/118, nhận dạng bật 95,9 %, ghép tắt 89,1 %.
7. Điện năng:
   - Thiết bị i đang bật thì E_i += P_i·Δt. P_i là mức đang theo dõi: ΔP khi bật, bám theo trong 20 s đầu; với nguồn
     xung thì cộng dồn các dao động.
   - Phần "khác" = E_tổng − ΣE_i.
   - Trạng thái 15/12/2026 (nhánh `nilm-kwh`, `App/nilm/nilm_energy`, `App/services/svc_energy`):
     - Tổng E đo bằng P của mạch. Phần của các thiết bị đang chạy được thu nhỏ theo P đo: nếu ΣP_i vượt P đo thì chia
       lại tỉ lệ, không để "khác" âm.
     - Khi số lớp hiện có ít hơn số lớp đã gắn (đang upload hoặc vừa `nilm clr`), mạch chờ gắn tối đa 30 s (30 nhịp
       1 s): mọi thứ vào "khác", chưa xóa gì. Quá hạn thì coi là tập học đã thay: xóa kWh từng thiết bị, giữ tổng.
     - Điện năng vẫn cộng khi chưa có giờ RTC; chỉ không sang ngày, sang tháng.
8. Tiền điện:
   - Áp biểu giá 5 bậc lên **tổng** kWh trong tháng.
   - Chia tiền cho từng thiết bị theo tỉ lệ E_i / E_tổng. Biểu giá bậc thang tính trên tổng, nên chia theo
     tỉ lệ là cách công bằng.
   - Đơn giá 5 bậc là hằng số cấu hình. Nhóm điền từ văn bản giá điện EVN áp dụng từ 1/11/2026, vì tài
     liệu này chưa có số liệu.
   - Trạng thái 15/12/2026: giá nằm ở `TARIFF_*` trong `App/config/app_config.h` (5 bậc 100/200/400/700 kWh,
     1901/2289/2894/3456/3844 đ/kWh chưa VAT, VAT 8 %). Mọi chỗ khác chỉ đọc từ đây. Tiền tính trên u64, kẹp về u32.
9. Trạng thái bản C (14/12/2026, nhánh `nilm-c`, kế hoạch `docs/superpowers/plans/2026-12-14-nilm-c.md`):
   - Đã có mục 1–5 trong `App/nilm/`. Mỗi quyết định khớp từng bit với `python/nilm_ref.py`: 8 phiên, 31.587 mẫu
     10 Hz, 128 quyết định, 0 lệch (test `nilm_vec_*` của `tools/host_test.py`).
   - Đã nối vào firmware:
     - task T_NILM;
     - lưu tập học ở trang flash 62;
     - lệnh `nilm`, `learn <tên>`;
     - trang OLED THIET BI;
     - khung UART loại 5 NILM_EV.
   - Công cụ PC:
     - `python/nilm_eval.py upload` nạp tập học vào mạch và so CRC;
     - `board` ghi phiên thử, mạch và Python chạy song song;
     - `score` chấm theo kịch bản.
   - Dung lượng lúc port xong (14/12/2026): flash 55.872 / 61.440 B, RAM 18.896 / 19.456 B. Giới hạn C4 đã nâng
     ngày 14/12/2026; Debug dịch bằng `-Os -g3`. Hiện tại (v1.2 sau đợt sửa rà cuối, 16/12/2026): flash 61.244 B,
     RAM 19.120 B.
   - Học bằng nút và xóa bằng nút: đã làm 15/12/2026 (v1.2), xem B3.2 và `docs/superpowers/specs/2026-12-15-hoc-bang-nut-design.md`.
   - Mục 7–8 (kWh, tiền điện theo thiết bị): không nằm trong bản port C này, đã làm riêng ở v1.1 (15/12/2026).
     Phiên thử Mốc 2 trên mạch thật chưa làm.

---

## B5. Chọn thiết bị (IO và bộ nhớ trước, MCU sau)

### B5.1 Nhu cầu IO

| Nhu cầu | Loại ngoại vi | Số chân | Yêu cầu đặc biệt |
|---|---|---|---|
| Điện áp | ADC | 1 | Lấy mẫu đồng thời với kênh dòng |
| Dòng điện | ADC | 1 | |
| OLED | I2C | 2 | |
| PC | UART | 2 | |
| PZEM | UART | 2 | Chịu được mức 5 V |
| 2 nút | GPIO + ngắt ngoài | 2 | Có điện trở kéo lên |
| LED trạng thái | GPIO | 1 | |
| Nạp và gỡ lỗi | SWD | 2 | |
| Giữ RTC | VBAT | 1 | |
| **Tổng** | | **14** | 2 ADC lấy mẫu đồng thời, 2 UART, I2C, RTC có VBAT, timer kích ADC, DMA |

### B5.2 Bộ nhớ và tải CPU

| RAM | Byte | Ghi chú |
|---|---|---|
| Bộ đệm DMA | 512 | 2 × 64 × 4 |
| Heap FreeRTOS (5 task, hàng đợi, mutex) | 7.168 | Ngăn xếp các task theo bảng B3.3, cộng task idle và task timer |
| Bộ đệm khung hình OLED | 1.024 | 128 × 64 / 8 |
| Bộ đệm chụp mẫu cho UART | 2.560 | 640 cặp. Chỉ có trong chế độ thu dữ liệu |
| Lịch sử P, Q cho bộ phát hiện sự kiện | 800 | 3 s × 10 Hz × 2 đại lượng × 4 B, cộng biến phụ |
| Tập học kNN | 640 | Tối đa 64 mẫu × (4 × int16 + nhãn) |
| Bảng thiết bị | 512 | 16 thiết bị × 32 B |
| HAL, thư viện, biến toàn cục | 1.024 | |
| Ngăn xếp chính (MSP) | 1.024 | |
| **Tổng** | **≈ 14,5 KB** | Trên 20 KB có sẵn, dư 28 % |

| Flash | KB | Ghi chú |
|---|---|---|
| HAL F1 (ADC, DMA, TIM, I2C, UART, RTC, FLASH, GPIO, RCC), biên dịch -Os | 15–20 | |
| FreeRTOS | 6–8 | |
| Driver SSD1306 và 1–2 font | 4–5 | Dùng stm32-ssd1306 thay u8g2 cho nhẹ |
| DSP, NILM, giao diện, lưu trữ, Modbus PZEM | 10–15 | |
| newlib-nano (printf không hỗ trợ số thực) | 3–5 | |
| **Tổng** | **40–54** | Còn 60 KB sau khi để riêng 4 KB cho lưu trữ |

Ghi chú về flash:
- Nhiều chip C8 thực tế có 128 KB flash, nhưng không được bảo đảm, nên không dựa vào [Có khả năng cao].
- Tải CPU:
  - Mỗi cặp mẫu tốn ~50 chu kỳ, tức 0,16 triệu chu kỳ/s.
  - Goertzel H3 và H5 tốn ~0,06 triệu chu kỳ/s.
  - kNN chỉ chạy khi có sự kiện.
  - Tổng < 1 % của 72 MHz. Gửi khung hình OLED qua I2C 400 kHz mất ~25 ms, nhưng chạy ở task ưu tiên
    thấp nhất.
  - **Tải CPU < 5 %** [Có khả năng cao].

### B5.3 Lưu trữ flash

| Vùng | Địa chỉ | Nội dung |
|---|---|---|
| Trang 60 | 0x0800F000 | Hệ số hiệu chuẩn (KV, KI, PHASECAL), bản A |
| Trang 61 | 0x0800F400 | Hệ số hiệu chuẩn, bản B (ghi luân phiên với bản A, bản có seq lớn hơn thắng) |
| Trang 62 | 0x0800F800 | Tập học NILM: 3 bản ghi `nv_record` kiểu 3/4/5, mỗi bản 214 B (8 B đầu + 204 B + CRC), cùng seq, ghép thành `nilm_train_t` 612 B (≤ 64 mẫu, ≤ 8 lớp có tên) |
| Trang 63 | 0x0800FC00 | Nhật ký điện năng (firmware 1.1): 16 ô × 64 B, bản ghi `nv_record` kiểu 6 (8 B đầu + 54 B + CRC), ghi tuần tự, ô cuối (ô 15) dành cho ghi khẩn |

Cập nhật 14/12/2026 (NILM bản C): tên thiết bị và tập học chuyển sang trang 62, nên nhật ký điện năng chỉ còn
trang 63. Tập học chỉ có 1 bản: mất điện lúc ghi thì lần khởi động sau báo `load=CRC` và tập học rỗng; khi đó nạp
lại từ PC bằng `python/nilm_eval.py upload`. Ghi tập học chỉ khi có lệnh `nilm save`, nên trang 62 gần như không mòn.

**Nhật ký điện năng ở trang 63** (cập nhật 15/12/2026, firmware 1.1; chi tiết ở
`docs/superpowers/specs/2026-12-15-kwh-tien-dien-design.md` mục 5.6)

- Ô k nằm ở 0x0800FC00 + 64·k. Bản ghi kWh có bộ đếm seq riêng.
- Payload 54 B, little-endian, đóng gói từng trường (không chép nguyên struct):

  | Offset | Kiểu | Trường |
  |---|---|---|
  | 0 | u32 | wh_total (Wh tháng) |
  | 4 | u32 | wh_day (Wh hôm nay) |
  | 8 | u32 × 8 | wh_cls (Wh từng lớp đã học) |
  | 40 | u16 | yymm (0 = chưa biết) |
  | 42 | u16 | bind_crc (CRC16 tên các lớp đã gắn) |
  | 44 | u8 | dd (0 = chưa biết) |
  | 45 | u8 | n_bind |
  | 46 | u8 × 8 | n_on (số lần bật từng lớp) |

- Kiểm khi đọc (E5): CRC đúng; kỳ là (yymm = 0, dd = 0) hoặc YY 26…99, MM 1…12, dd 1…31; n_bind ≤ 8. Sai thì bỏ ô đó.
  Phần lẻ dưới 1 Wh không lưu: mỗi bộ cộng mất < 1 Wh mỗi lần khởi động.
- Lúc khởi động (trước RTOS): đọc 16 ô, lấy ô hợp lệ có seq lớn nhất (bằng nhau thì lấy ô đứng sau). Ô ghi kế tiếp là
  ô ngay sau ô không trắng cuối cùng; ô hỏng vẫn tính là đã dùng, không ghi đè. Không có ô hợp lệ: bắt đầu từ 0, kỳ
  chưa biết (`kwh` báo `load=EMPTY` hoặc `load=CRC`).
- Ghi thường (T_Storage): đóng gói dưới mutex NILM (≤ 20 ms), ghi vào ô kế tiếp rồi đọc lại so sánh. Ô kế tiếp ≥ 15 thì
  xóa trang rồi ghi ô 0, nên ô cuối luôn trắng cho ghi khẩn. Chỉ xóa trang khi điện lưới ổn định (áp ≥ 176 V liên tục
  1 s, chưa mất lại); chưa ổn định thì hoãn, không tính lỗi. Ghi khi:
  - định kỳ 10 phút, bỏ qua nếu payload giống bản cuối (so CRC16), nên máy không tải không làm mòn flash; bị hoãn hoặc
    hỏng thì đợi kỳ sau;
  - sang ngày/tháng, gắn lại hoặc gắn thêm tập học, lệnh `kwh save`, `kwh reset` (ghi bắt buộc): bị hoãn hoặc hỏng thì
    thử lại mỗi vòng T_Storage (≤ 500 ms) tới khi xong;
  - ghi bù khi ô cuối đã dùng (ví dụ sau một lần ghi khẩn vào ô 15, kể cả khi sụt áp mà MCU không reset): khi điện lưới
    ổn định, thử lại mỗi vòng. Không ghi bù ngay lúc khởi động, vì lúc vừa có điện lại nguồn dễ mất tiếp (phích dội,
    recloser), xóa trang khi đó dễ mất số liệu cả tháng (sửa 15/12/2026 sau rà cuối).
- Ghi khẩn khi mất điện:
  - Phát hiện Vrms kênh áp < 50 % trong 1 chu kỳ.
  - Ghi bản ghi 64 B (32 half-word × ~52 µs ≈ 1,7 ms) vào ô trắng kế tiếp, không bao giờ xóa trang. Hết ô trắng thì bỏ
    qua và đếm 1 lỗi.
- Tuổi thọ [Chắc chắn, tính theo số lần ghi]: mỗi lần xóa trang có 15 lần ghi thường. Ghi liên tục mỗi 10 phút thì
  1 lần xóa / 150 phút, nên 10⁴ lần xóa ≈ 2,85 năm (thay cho 9,5 năm tính cho 2 trang, bản ghi 40 B trước đây). Máy
  rảnh (số không đổi) mòn ít hơn nhiều.
- Rủi ro [Chắc chắn]: mất điện đúng lúc đang xóa trang (20–40 ms, khoảng 1 lần mỗi 150 phút) thì trang trắng và mất số
  liệu cả tháng. Xác suất cho mỗi lần mất điện ≈ 40 ms / 150 phút ≈ 4,4·10⁻⁶. Chấp nhận, và ghi vào báo cáo.

### B5.4 Chọn MCU

Tiêu chí:

| Mã | Tiêu chí | Trọng số |
|---|---|---|
| A | ADC lấy mẫu đồng thời 2 kênh | 25 |
| B | RAM và flash đủ | 15 |
| C | RTC có VBAT | 10 |
| D | Chân chịu 5 V, đủ 2 UART | 10 |
| E | Giá và tình trạng hàng | 15 |
| F | Công cụ và kinh nghiệm (bài giảng ARM L05, CubeIDE đã cài) | 15 |
| G | Cộng đồng và thư viện | 10 |

| MCU | A | B | C | D | E | F | G | Tổng (/500) |
|---|---|---|---|---|---|---|---|---|
| **STM32F103C8T6 (Blue Pill, 60 nghìn)** | 5 | 4 | 5 | 5 | 5 | 5 | 5 | **485 (97 %)** |
| STM32F401 (Black Pill) | 3 | 5 | 5 | 5 | 3 | 5 | 4 | 410 (82 %) |
| ESP32 | 2 | 5 | 3 | 1 | 4 | 3 | 5 | 320 (64 %) |
| RP2040 (Pico) | 2 | 5 | 2 | 1 | 4 | 3 | 4 | 300 (60 %) |
| ATmega328P (Nano) | 2 | 1 | 1 | 5 | 4 | 4 | 5 | 295 (59 %) |

Vì sao các MCU khác thua:
- F401 chỉ có 1 ADC, không lấy mẫu đồng thời được.
- ESP32 có ADC phi tuyến, chân không chịu 5 V; Wi-Fi thì đề bài không cần.
- RP2040 có 1 ADC quét lần lượt, RTC không có VBAT.
- ATmega328P chỉ có 2 KB RAM và ADC 10 bit.

**Kết luận: chọn STM32F103C8T6** [Chắc chắn]. Điểm chấm là đánh giá của nhóm.

### B5.5 Phân bổ chân và tài nguyên

| Tài nguyên | Dùng cho | Chân Blue Pill (từ đầu USB) |
|---|---|---|
| ADC1 IN0 / ADC2 IN1 | Kênh áp / kênh dòng | PA0 (hàng B, vị trí 5) / PA1 (hàng B, vị trí 6) |
| TIM3 TRGO | Kích ADC 3.200 Hz | (bên trong) |
| DMA1 kênh 1 | ADC1 + ADC2 → RAM | (bên trong) |
| I2C1 | OLED | PB6 / PB7 (hàng A, vị trí 14 / 15) |
| USART1 | PC | PA9 / PA10 (hàng A, vị trí 6 / 7) |
| USART3 | PZEM, TX open-drain | PB10 / PB11 (hàng B, vị trí 15 / 16) |
| EXTI12, EXTI13 | Nút Học / Chọn | PB12 / PB13 (hàng A, vị trí 1 / 2) |
| GPIO | LED | PC13 (LED có sẵn trên Blue Pill) |
| SWD | ST-Link | Header 4 chân ở đầu đối diện cổng USB |
| RTC + LSE | Giờ, chốt kỳ tháng | VB (hàng B, vị trí 1) nối CR2032 |
| Flash trang 60–63 | Lưu trữ | |

Ghi chú về chân Blue Pill:
- Hai hàng chân cách nhau 15,24 mm, bước 2,54 mm [Có khả năng cao].
- Thứ tự chân hàng A tính từ đầu USB: B12, B13, B14, B15, A8, A9, A10, A11, A12, A15, B3, B4, B5, B6,
  B7, B8, B9, 5V, G, 3.3.
- Thứ tự chân hàng B tính từ đầu USB: VB, C13, C14, C15, A0, A1, A2, A3, A4, A5, A6, A7, B0, B1, B10,
  B11, R, 3.3, G, G.
- **Phải đối chiếu với module thật** trước khi ăn mòn mạch in.

---

## B6. Thư viện và phần mềm

| Thư viện | Vai trò | Giấy phép | Ghi chú |
|---|---|---|---|
| STM32CubeF1 HAL/LL | Driver ngoại vi | BSD-3 | Sinh bằng CubeMX 6.19. Code tự viết đặt trong vùng USER CODE |
| FreeRTOS (CMSIS-RTOS v2) [19] | Đa nhiệm | MIT | Cấp phát tĩnh nếu được, heap_4 |
| stm32-ssd1306 (afiskon) [18] | OLED (SSD1306 [15]) | MIT [Chắc chắn] | Nhẹ hơn u8g2 |
| Modbus-RTU (tự viết) | Đọc PZEM | | 9600 8N1, hàm 0x04, CRC16 [16]. Đối chiếu thư viện [17] |
| DSP và NILM (tự viết) | Đo, phát hiện, kNN | | Fixed-point, có test đối chiếu với Python |
| Python 3.11: pyserial, numpy, scipy, matplotlib, scikit-learn | Thu dữ liệu, mô hình, kiểm định chéo | BSD/PSF | Cài đầu vòng 1, **hỏi trước khi cài** |
| KiCad 10.0.6 | Schematic, PCB | GPL | Đã cài ở E:\Kicad |
| KiTherm | Mô phỏng nhiệt PCB | GPL-3.0 | Đã cài 5/12/2026 (bản 0.2.0). Dùng skill `kitherm-pcb-thermal`. Kết quả ở B7.4 |

---

## B7. Khối nguồn (làm cuối, sau khi biết hết tải)

### B7.1 Ngân sách dòng

| Tải | Điện áp | Điển hình | Lớn nhất | Nguồn số liệu |
|---|---|---|---|---|
| STM32F103 72 MHz, bật ngoại vi | 3,3 V | 30 mA | 50 mA | Datasheet [Có khả năng cao] |
| LED nguồn + LED PC13 | 3,3 V | 3 mA | 5 mA | [Ước đoán] |
| OLED SSD1306 | 3,3 V | 10 mA | 25 mA | Phụ thuộc số điểm sáng [Có khả năng cao] |
| Phía TTL của PZEM (opto) | 5 V | 3 mA | 5 mA | [Ước đoán] |
| Phân áp VMID × 2 | 3,3 V | 0,3 mA | 0,3 mA | [Chắc chắn] |
| **Tổng** | | **≈ 50 mA** | **≈ 83 mA** | Thiết kế cho **100 mA** |

LDO 3,3 V trên Blue Pill chịu ≥ 150 mA [Có khả năng cao], đủ cho tải trên.

### B7.2 Biến áp, cầu chỉnh lưu, tụ lọc, ổn áp

| Bước | Tính toán | Kết quả |
|---|---|---|
| Vsec của T2 khi có tải | 9 V định mức ở 200 mA. Với 50–100 mA thực tế khoảng 10–12,5 V [Ước đoán] | |
| Đỉnh sau cầu | √2 · Vsec − 2 · 0,85 V (1N4007 [12]) | 13,1–16,0 V |
| Gợn ở 100 Hz | ΔV = I / (2f·C) = 0,1 / (100 · 2200 µF) [21] | 0,45 V |
| Vin nhỏ nhất của 7805 khi lưới thấp (−10 %, Vsec ≈ 8,1 V) | 11,45 − 1,7 − 0,45 | ≈ 9,3 V ≥ 7 V (5 V + 2 V dropout) [Có khả năng cao] |
| Điện áp tụ lúc không tải, lưới cao | 14 V · √2 − 1,7 | ≈ 18,1 V < 25 V định mức |
| Dòng RMS thứ cấp | (1,6–1,8) · I_dc | 160–180 mA < 200 mA định mức |
| Công suất L7805 | (Vin_tb − 5) · I | 0,40 W (điển hình) đến 1,08 W (xấu nhất) |
| Tj của L7805 | Ta + P · (θJC 5 + θCS 1 + θSA ~30) °C/W | 50 °C (điển hình, Ta 35 °C), 84 °C (xấu nhất, Ta 45 °C). Đạt mục tiêu ≤ 100 °C |
| Thời gian giữ nguồn khi mất điện | C · ΔV / I, lấy C = 0,8 · 2200 µF, ΔV = 2,5 V, I = 0,1 A | ≥ 44 ms trong trường hợp xấu nhất. Đủ để ghi khẩn (~2 ms). Mô phỏng với tụ đủ 2200 µF (ngspice và Proteus, 5–6/12/2026): 54–60 ms ở lưới 198 V, 85–90 ms ở 220 V, tải 100 mA |
| Tụ quanh L7805 | Vào 100 nF; ra 100 nF + 100 µF | Theo datasheet ST [11] |

Hai mục cuối của bảng được kiểm bằng script
`.claude/skills/kitherm-pcb-thermal/scripts/heat_sources.py`. Mô phỏng nhiệt cả mạch in bằng KiTherm ngày 6/12/2026
được ghi ở B7.4. Vẫn còn phải đo thực tế.

### B7.3 Bảo vệ và an toàn

- **Cầu chì F1 0,2 A F 5×20** đặt trên dây L, trước mọi linh kiện khác.
  - Dòng sơ cấp bình thường < 0,1 A, gồm dòng từ hóa của 2 biến áp [Ước đoán].
  - Nếu cầu chì đứt ngay khi cắm điện mà mạch không có lỗi: thay loại 0,25 A F (đã có trong BOM) hoặc
    0,25 A T (mua ở ICDayRoi).
- **MOV 07D471K** [14] đặt sau cầu chì, giữa L và N, để chống xung. Không bắt buộc.
- **Cách ly:**
  - Biến áp T1, T2 và CT cách ly mạch MCU khỏi lưới. Phía TTL của PZEM cách ly bằng opto.
    T1 chạy gần như không tải, đúng nguyên lý biến điện áp đo lường: tải nhỏ thì sai số tỉ số và góc pha nhỏ [23].
  - Một đầu thứ cấp T1 nối GND là an toàn, vì thứ cấp đã cách ly khỏi lưới. emonTx V3 làm đúng như vậy [24].
    Ngược lại, **thứ cấp T2 tuyệt đối không được chạm GND**. Mô phỏng (5–6/12/2026) cho thấy nếu AC2 chạm GND:
    - biến áp T2 chịu 1,1 A RMS, gấp 5,5 lần định mức;
    - dòng sơ cấp chỉ khoảng 47 mA, nên cầu chì 0,2 A không đứt;
    - +5V vẫn đủ 5 V, nên nhìn bên ngoài không thấy lỗi.
    Phải đo thông mạch giữa thứ cấp T2 và GND trước khi cắm điện.
  - Trên PCB, đồng phần 220 V cách mọi đồng hạ áp ≥ 6 mm (luật DRC riêng). Giữa L và N ≥ 2 mm.
    6 mm là mức nhóm chọn để có dư an toàn; chưa đối chiếu với bảng khoảng cách cách điện của chuẩn [22] [Ước đoán].
  - Hai hàng chân sơ cấp và thứ cấp của biến áp cách nhau ~21 mm (theo ảnh của shop; trước 6/12/2026 footprint
    đoán 25 mm). Chân giữa hàng 220 V phải đo: nếu nối vào cuộn dây thì nó mang điện lưới và đang ở rất gần dây N
    của T1 (xem README mạch, mục 10).
- **Kiểm tra cách ly trước khi cắm điện:** đo điện trở giữa sơ cấp và thứ cấp bằng thang lớn nhất của đồng
  hồ, phải chỉ quá thang.
- **Khi làm việc:**
  - Mạch có điện thì không chạm vào mạch.
  - Lắp mạch trong hộp nhựa.
  - Khi nạp code lúc đang cắm điện: chỉ nối SWDIO, SWCLK, GND của ST-Link, không nối chân 3,3 V.
  - Không cắm USB của Blue Pill khi mạch đang chạy từ 7805, vì chân 5V nối thẳng với VBUS.
- **Vòng 1:** 220 V không được lên breadboard. Biến áp và cầu chì đặt trong hộp riêng, chỉ đưa 9 VAC ra.

### B7.4 Kiểm chứng nhiệt bằng mô phỏng (KiTherm, 6/12/2026)

Mô phỏng FEM 3D ở trạng thái xác lập trên chính file mạch in. Giả định, ảnh bản đồ nhiệt và cách chạy lại có ở
`sim/ket_qua/kitherm_2026-12-06/README.md`. Các ca được tạo bằng `hardware/NILM_Board/scripts/thermal_cases.py`.

**Giả định chính:**
- Đối lưu tự nhiên, bức xạ ε = 0,9, mạch đặt nằm ngang.
- Ta là nhiệt độ không khí bên trong hộp.
- Tản nhôm của L7805 có θSA 30 °C/W [Ước đoán].
- Công suất tỏa nhiệt:

| Ca | U1 L7805 | D1–D4 (mỗi con) | T1 | T2 |
|---|---|---|---|---|
| Điển hình (Vsec 10,5 V, 50 mA, Ta 35 °C) | 0,40 W | 0,024 W | 0,30 W | 0,45 W |
| Xấu nhất (Vsec 12,5 V, 100 mA, Ta 45 °C) | 1,08 W | 0,049 W | 0,35 W | 0,90 W |

Tổn hao biến áp là [Ước đoán]: lõi khoảng 0,30–0,35 W; dây đồng của T2 tính bằng I_rms² · 13,5 Ω, với I_rms ≈ 1,8–2 · I_dc.

**Kết quả (°C).** Với các linh kiện không tỏa nhiệt là nhiệt độ lớn nhất của mạch in ngay dưới linh kiện.

| Linh kiện | Điển hình, không tản | Xấu nhất, không tản | Xấu nhất, có tản nhôm | Mục tiêu |
|---|---|---|---|---|
| U1 L7805 | 57,1 (tính tay 55,1) | 98,0 (tính tay 98,8) | 68,7 (tính tay 83,7) | ≤ 100 |
| D1–D4 | ≤ 40,0 | ≤ 54,7 | ≤ 53,6 | ≤ 100 |
| C1 2200 µF / C2 100 µF | 41,1 / 41,6 | 58,3 / 59,9 | 52,5 / 52,3 | ≤ 60 |
| T1 / T2 | 38,7 / 40,5 | 49,2 / 54,9 | 49,2 / 54,9 | ≤ 90 [Ước đoán] |
| Blue Pill | 38,7 | 53,0 | 49,1 | ≤ 50 |
| Mạch in FR-4, điểm nóng nhất | 55,6 | 94,2 | 68,2 | ≤ 90 |

**Kết luận:**
- [Chắc chắn] **Tản nhôm cho L7805 là bắt buộc.** Ở ca xấu nhất mà không có tản, U1 sát 100 °C, mạch in dưới U1
  vượt 90 °C, C2 chạm 60 °C và Blue Pill vượt 50 °C. Có tản thì mọi mục đều đạt.
- [Có khả năng cao] **Nhiệt độ thật của U1 khi có tản nằm trong khoảng 69–84 °C.**
  - Con số 83,7 °C tính tay là cận trên, vì coi toàn bộ nhiệt đi qua tản.
  - Con số 68,7 °C của KiTherm là cận dưới: 23 % nhiệt đi xuống mạch in, 16 % thoát qua mặt bên thân.
- **Hai ca không tản, KiTherm khớp tính tay**, lệch +10 % và −1,5 % độ tăng nhiệt.
- **Mô hình ít phụ thuộc lưới.** Đổi lưới chỉ làm U1 lệch ≤ 0,6 °C.
- **Không được bỏ bức xạ.** Bỏ bức xạ thì U1 nóng thêm 7,7 °C, vì khi không có tản, bức xạ mang khoảng 55 % nhiệt.
- **Biến áp gần như không làm khối nguồn nóng thêm** (U1 không đổi, D1–D4 +0,5 °C), vì chúng nằm ở vùng 220 V,
  xa U1.
- **Còn phải đo thật**, theo bảng mục 8, để chốt các giả định: nhiệt độ không khí trong hộp kín, θSA của tản,
  tổn hao biến áp.

---

## 8. Kiểm chứng (truy vết yêu cầu → phép thử)

| Yêu cầu | Phép thử | Dụng cụ | Khi nào |
|---|---|---|---|
| NFR1, NFR2 | Ấm đun (~1,5–2 kW, PF ≈ 1), quạt (cảm), sạc laptop (phi tuyến). So mỗi tải 10 lần, mỗi lần 10 s | PZEM | Mốc 1 (8/12) và sau khi chuyển lên PCB |
| FR2, NFR4 | 50 lần bật/tắt có ghi tay, và 1 giờ không thao tác để đếm báo sai | Nhật ký UART | 13–16/12 |
| FR3, NFR3 | Tập học 5 lần × 5 thiết bị; tập thử ≥ 20 sự kiện khác | Python và mạch thật | Mốc 2 (15/12) |
| FR5 | Chạy 2 giờ, so tổng kWh với bộ đếm năng lượng của PZEM. Cách làm: `pzem on`, tải cố định ≥ 2 giờ, so ΔE mạch (`kwh`) với ΔE PZEM (`pzem`, trường `ewh=`). Đạt nếu sai lệch ≤ 5 % ΔE PZEM (đề xuất, cùng mức Mốc 1) | PZEM | 16–17/12 |
| FR7, NFR12 | Rút điện giữa chừng, cắm lại, so số kWh. Cách làm: đặt giờ bằng `nilm_uart.py time`; chạy tải ≥ 500 W ít nhất 5 phút sau lần ghi gần nhất; ngay trước khi rút phích ghi `wh=` và `seq=` của `kwh`; rút phích 10 s, cắm lại, đọc `kwh`. Đạt nếu `seq` tăng ≥ 1 và `wh` không nhỏ hơn giá trị đọc trước khi rút trừ vài Wh (`seq` có thể tăng 2: ghi khẩn vào ô 15 rồi ghi bù, hoặc có lần ghi 10 phút chen giữa). `time` vẫn đúng sau khi tắt nguồn 1 phút (cần pin CR2032 và thạch anh LSE) | | 16/12 |
| NFR7 | Đo cách ly, kiểm khoảng cách trên mạch in, thử cầu chì | Đồng hồ vạn năng | Trước lần cấp điện đầu tiên |
| B7 | Đo Vin, 5 V, gợn (bằng ADC). Sau 1 giờ ở tải lớn nhất, hộp đóng: đo nhiệt độ vỏ L7805, C1, T2 và không khí trong hộp, so với B7.4 | Đồng hồ, nhiệt kế | 10/12 |

## 9. Rủi ro chính

Chi tiết xem 2 file kế hoạch.

| # | Rủi ro | Khả năng | Ảnh hưởng | Biện pháp |
|---|---|---|---|---|
| R1 | P không đạt 5 % ở Mốc 1 | Trung bình | Cao | Hiệu chuẩn KV, KI, PHASECAL. Nếu vẫn không đạt thì chuyển sang PA dự phòng PZEM |
| R2 | Footprint biến áp hoặc đế cầu chì không khớp hàng thật | Cao | Trung bình | In tỉ lệ 1:1, đặt linh kiện thật lên đối chiếu trước khi ủi mạch; pad oval |
| R3 | Biến áp không tải cho điện áp cao hơn dự kiến | Trung bình | Thấp | Đo trước; đổi R1 (ví dụ 220 kΩ) |
| R4 | Nhận dạng < 80 % | Trung bình | Cao | Thêm đặc trưng hài, giảm số thiết bị, chọn thiết bị khác biệt rõ |
| R5 | Thạch anh LSE trên Blue Pill nhái không dao động | Thấp | Thấp | Dùng LSI, chấp nhận sai giờ |
| R6 | Ăn mòn hỏng mạch in | Trung bình | Trung bình | Mua 2 tấm phíp; vẫn chạy trên breadboard và hộp biến áp |
| R7 | Điện giật hoặc chập khi thử | Thấp | Rất cao | Các quy tắc ở B7.3; luôn có 2 người khi cấp điện lần đầu |

---

## 10. Tài liệu tham khảo

Cột "Kiểm ngày 5/12/2026" ghi những gì đã mở link ra xem được:
- "Đã đọc": mở được, đã đối chiếu đúng nội dung trích trong bài.
- "Mở được": link sống, nhưng chưa trích tự động được nội dung, phải đọc tay.
- "Chưa mở": chỉ thấy qua kết quả tìm kiếm.

Các con số tự tính (burden, phân áp, lọc RC, lệch pha, thời gian giữ nguồn, cầu chì) không lấy từ tài liệu nào.
Bằng chứng cho chúng là tính tay ở bài này, mô phỏng `sim/ngspice` và số đo ở Mốc 1.

**Mẫu thiết kế đo năng lượng**

| # | Tài liệu | Dùng ở | Kiểm ngày 5/12/2026 |
|---|---|---|---|
| [1] | OpenEnergyMonitor, *CT Sensors – Interfacing with an Arduino*. https://docs.openenergymonitor.org/electricity-monitoring/ct-sensors/interface-with-arduino.html | Kênh dòng: burden, điểm offset 2 điện trở + tụ | Đã đọc |
| [2] | OpenEnergyMonitor, *Measuring AC Voltage with an AC to AC power adapter*. https://docs.openenergymonitor.org/electricity-monitoring/voltage-sensing/measuring-voltage-with-an-acac-power-adapter.html | Kênh áp: biến áp 9 VAC, phân áp, điểm offset | Đã đọc |
| [3] | OpenEnergyMonitor blog, *emonTx single AC power supply – Part 1 Simulation*, 27/5/2012. https://blog.openenergymonitor.org/2012/05/emontx-single-ac-power-supply/ | Lý do dùng 2 biến áp (mục 0.1, chú thích 1) | Đã đọc |
| [4] | OpenEnergyMonitor, *EmonLib* (thư viện Arduino). https://github.com/openenergymonitor/EmonLib | Tính P theo ΣV·I, PHASECAL | Mở được (chưa đọc mã nguồn) |
| [5] | will-iamalpine, *EnergyMeter*: emonPi nhận dạng thiết bị bằng mạng nơ-ron, đồ án đại học, MIT. https://github.com/will-iamalpine/EnergyMeter | Dự án tương tự để so sánh | Đã đọc |
| [24] | OpenEnergyMonitor, *emonTx V3 – Technical*. https://docs.openenergymonitor.org/emontx3/technical.html | Mạch thương mại nối một đầu biến áp đo xuống GND: "The transformer is ground referenced, the other side referenced to 1.65 V". Lấy nguồn từ chính biến áp AC-AC (chỉnh lưu nửa sóng) | Đã đọc (5/12) |
| [25] | OpenEnergyMonitor, *emonTx V3 hardware* (schematic, thư mục mã nguồn phần cứng). https://github.com/openenergymonitor/emontx3/tree/master/hardware | Đối chiếu giá trị linh kiện kênh áp | Chưa mở |

**Datasheet và application note**

| # | Tài liệu | Dùng ở | Kiểm ngày 5/12/2026 |
|---|---|---|---|
| [6] | YHDC, *SCT-013-000 split-core current transformer* (bản do Elecrow lưu). https://www.elecrow.com/download/SCT013-000_datasheet.pdf | 100 A : 50 mA, ngõ ra dòng | Mở được. Thông số 100 A / 2000 vòng đối chiếu qua [1] |
| [7] | ST, *STM32F103x8, STM32F103xB datasheet*, DS5319 Rev 20. https://www.st.com/resource/en/datasheet/stm32f103c8.pdf | Dòng bơm vào chân ±5 mA (chân thường), −5/+0 mA (chân FT) | Đã đọc |
| [8] | ST, *RM0008 Reference manual STM32F101xx…STM32F107xx*. https://www.st.com/resource/en/reference_manual/rm0008-stm32f101xx-stm32f102xx-stm32f103xx-stm32f105xx-and-stm32f107xx-advanced-armbased-32bit-mcus-stmicroelectronics.pdf | ADC kép, DMA, TIM3 TRGO | Chưa mở (file > 10 MB) |
| [9] | ST, *AN3116 STM32's ADC modes and their applications*, Doc ID 16840 Rev 1. https://www.st.com/resource/en/application_note/an3116-stm32s-adc-modes-and-their-applications-stmicroelectronics.pdf | Chế độ dual regular simultaneous (mục 2.1) | Đã đọc |
| [10] | ST, *AN2834 How to get the best ADC accuracy in STM32 microcontrollers*, Rev 10. https://www.st.com/resource/en/application_note/an2834-how-to-get-the-best-adc-accuracy-in-stm32-microcontrollers-stmicroelectronics.pdf | Trở kháng nguồn và thời gian lấy mẫu; ảnh hưởng của dòng bơm vào chân | Đã đọc (mục lục) |
| [11] | ST, *L78 Positive voltage regulator ICs* datasheet. https://www.st.com/resource/en/datasheet/l78.pdf | Tụ vào/ra, sụt áp, θJC | Mở được |
| [12] | onsemi, *1N4001–1N4007 Axial-Lead Glass Passivated Standard Recovery Rectifiers*, 1N4001/D. https://www.onsemi.com/pdf/datasheet/1n4001-d.pdf | Cầu D1–D4 | Đã đọc |
| [13] | Vishay, *1N4148 Small Signal Fast Switching Diode*, doc 81857. https://www.vishay.com/docs/81857/1n4148.pdf | Diode kẹp D5–D8 | Mở được |
| [14] | Bourns, *MOV-07D471K* (470 V ±10 %, 300 VAC). https://www.digikey.com/en/products/detail/bourns-inc/MOV-07D471K/2407542 | RV1. Hàng mua có thể khác hãng, thông số năng lượng khác nhau | Chưa mở |
| [15] | Solomon Systech, *SSD1306 128 × 64 Dot Matrix OLED/PLED Segment/Common Driver with Controller*, Rev 1.1, 4/2008. https://cdn-shop.adafruit.com/datasheets/SSD1306.pdf | OLED | Đã đọc |
| [16] | Peacefair, *PZEM-004T V3.0 User Manual*. https://narodmon.com/img/sens/PZEM-004Tv3.pdf | UART 9600 8N1, Modbus-RTU, hàm 0x04 | Đã đọc |

**Thư viện phần mềm**

| # | Tài liệu | Dùng ở | Kiểm ngày 5/12/2026 |
|---|---|---|---|
| [17] | J. Mandula, *PZEM-004T-v30* (thư viện Arduino). https://github.com/mandulaj/PZEM-004T-v30 | Đối chiếu driver Modbus; địa chỉ mặc định 0xF8 chỉ dùng khi có 1 PZEM | Đã đọc |
| [18] | afiskon, *stm32-ssd1306*, giấy phép MIT. https://github.com/afiskon/stm32-ssd1306 | Driver OLED | Đã đọc |
| [19] | FreeRTOS. https://www.freertos.org/ | RTOS | Mở được |

**Sách, bài báo, tiêu chuẩn**

| # | Tài liệu | Dùng ở | Kiểm ngày 5/12/2026 |
|---|---|---|---|
| [20] | G. W. Hart, "Nonintrusive appliance load monitoring", *Proceedings of the IEEE*, vol. 80, no. 12, pp. 1870–1891, 12/1992. doi:10.1109/5.192069 | Thuật toán NILM: sự kiện, ΔP/ΔQ, ghép cặp bật–tắt | Thông tin trích dẫn đã kiểm; bài báo chưa mở |
| [21] | P. Horowitz, W. Hill, *The Art of Electronics*, 3rd ed., Cambridge University Press, 2015, chương 9 (nguồn và ổn áp) | Chỉnh lưu cầu, tụ lọc, gợn sóng | Sách, không có link |
| [22] | IEC 62368-1, *Audio/video, information and communication technology equipment – Safety requirements* | Khoảng cách cách điện HV–LV | Chưa tra bảng |
| [23] | IEC 61869-3, *Instrument transformers – Additional requirements for inductive voltage transformers* | Biến áp đo chạy tải nhỏ | Chưa tra bảng |

**Còn thiếu:** văn bản biểu giá điện sinh hoạt áp dụng từ 1/11/2026 (B4.4 mục 8). Nhóm bổ sung số hiệu văn bản
và ngày ban hành khi điền đơn giá.
