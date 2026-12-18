# Kế hoạch thực hiện — Phương án chính (tự thiết kế mạch đo)

Phiên bản 1.0, ngày 4/12/2026. Kế hoạch này đi kèm `00_PhanTich_DeTai.md` (phân tích B1→B7) và
`02_KeHoach_PA_DuPhong.md` (phương án PZEM).

## 1. Mục tiêu và chỉ số đo được

| Chỉ số | Ngưỡng đạt | Mục tiêu | Đo bằng |
|---|---|---|---|
| Sai số P so với PZEM (tải ≥ 100 W) | ≤ 5 % | ≤ 2 % | Ấm đun, quạt, sạc laptop; mỗi tải 10 lần |
| Sai số Vrms; sai số Irms (I ≥ 0,5 A) | ≤ 2 %; ≤ 3 % | ≤ 1 % | PZEM |
| Tỉ lệ phát hiện sự kiện; báo sai | ≥ 95 %; ≤ 1 lần/giờ | | 50 sự kiện có ghi chép, 1 giờ để yên |
| Nhận dạng đúng (5 thiết bị) | ≥ 80 % | ≥ 90 % | ≥ 20 sự kiện ngoài tập học |
| Sai số tổng kWh trong 2 giờ | ≤ 5 % | ≤ 2 % | Bộ đếm năng lượng của PZEM |
| Chi phí vật tư 1 bộ | ≤ 700.000 đ | Thấp hơn | BOM (sheet Tổng hợp) |

## 2. Tóm tắt giải pháp

```
220 VAC ─ F1 0,2 A F ─┬─ T1 (đo áp, không tải) ─ 180k/12k + VMID_V ─────────► PA0  ADC1 ┐ đồng thời,
                      ├─ T2 ─ cầu D1–D4 ─ 2200 µF ─ L7805 ─ 5 V ─► Blue Pill      │ TIM3 3,2 kHz
                      └─ J3 ─► PZEM-004T (đồng hồ chuẩn) ─ TTL ─► PB10/PB11 USART3 │ DMA 2×64
Dây L của tải ─ SCT-013-000 ─ J2 ─ burden 180 Ω + VMID_I ──────────────────► PA1  ADC2 ┘
Blue Pill: T_Measure → MeasFrame → T_NILM (sự kiện, kNN, kWh) → T_UI (OLED, 2 nút) / T_Storage (flash)
           USART1 PA9/PA10 → CP2102 → PC (Python: thu dữ liệu, mô hình, đối chiếu)
```

## 3. Phân công theo khối kỹ thuật

Nhóm điền tên vào bảng.

| Vai trò | Thành viên | Phụ trách chính | Hỗ trợ |
|---|---|---|---|
| TV1 – Phần cứng | (điền tên) | Mua hàng; hộp biến áp vòng 1; breadboard; KiCad (rà soát bản Claude đi dây); ủi, ăn mòn, hàn mạch; an toàn điện; hiệu chuẩn; vỏ hộp | Đo kiểm vòng 3 |
| TV2 – Firmware | (điền tên) | CubeMX; ADC kép, DMA, TIM3; DSP fixed-point; FreeRTOS; OLED và nút; flash, RTC; driver PZEM | Chuyển NILM sang C |
| TV3 – Thuật toán + báo cáo | (điền tên) | Script Python (thu dữ liệu, tính toán, so PZEM); thu dữ liệu thiết bị; phát hiện sự kiện; kNN; biểu giá; báo cáo Word, slide, video | Kiểm thử hệ thống |

Quy tắc chung:
- Mỗi tối họp 15 phút: đã xong gì, mai làm gì, đang vướng gì. Ghi vào `docs/NhatKy.md`.
- Lần cấp điện 220 V đầu tiên cho mỗi mạch phải có ít nhất 2 người.

## 4. Cấu trúc công việc (WBS) theo 3 vòng xoắn ốc (L08)

| Vòng | Thời gian | Mục đích | Sản phẩm |
|---|---|---|---|
| Vòng 1 – Mô hình | 4–8/12 | Chứng minh đo đúng | Breadboard + hộp biến áp; firmware chụp mẫu; Python tính V, I, P, Q, THD; hệ số hiệu chuẩn; **Mốc 1** |
| Vòng 2 – Mạch thật | 9–15/12 | Chạy nhận dạng trên MCU | PCB 1 mặt; FreeRTOS + `MeasFrame`; giao diện; lưu trữ; NILM bằng C khớp với Python; **Mốc 2** |
| Vòng 3 – Hoàn thiện | 16–22/12 | Đo kiểm và nộp | Số liệu thử nghiệm; vỏ hộp; báo cáo, slide, video; dự phòng 2 ngày |

Chi tiết từng vòng:

| Mã | Gói việc | Phụ trách | Vòng |
|---|---|---|---|
| W1.1 | Đặt hàng theo `bom/BOM_NILM.xlsx` (gồm PZEM, 2 tấm phíp) | TV1 | 1 |
| W1.2 | Hộp biến áp vòng 1: T1, T2, cầu chì, domino trong hộp nhựa; chỉ đưa 9 VAC ra ngoài | TV1 | 1 |
| W1.3 | Mạch đo trên breadboard (kênh áp, kênh dòng, 2 điểm VMID, diode kẹp) | TV1 | 1 |
| W1.4 | CubeMX: TIM3 3.200 Hz, ADC1+ADC2 dual simultaneous, DMA vòng, USART1 460800, USART3 9600, I2C1, RTC, EXTI | TV2 | 1 |
| W1.5 | Chụp 640 cặp mẫu → UART; tính mỗi chu kỳ trên MCU | TV2 | 1 |
| W1.6 | Python: nhận UART, vẽ dạng sóng, tính V, I, P, Q, THD; đọc PZEM qua CP2102 | TV3 | 1 |
| W1.7 | Hiệu chuẩn KV, KI, PHASECAL (mục 7); thử Mốc 1 | TV1 + TV3 | 1 |
| W1.8 | In PCB tỉ lệ 1:1, đối chiếu linh kiện thật, cập nhật footprint | TV1 | 1 |
| W2.1 | Ủi, ăn mòn, khoan, hàn PCB; thử khối nguồn trước | TV1 | 2 |
| W2.2 | FreeRTOS: 5 task, hàng đợi, `MeasFrame`, mutex bảng thiết bị | TV2 | 2 |
| W2.3 | Giao diện: FSM 4 trạng thái, OLED, nút (chống dội + nhấn giữ) | TV2 | 2 |
| W2.4 | Lưu trữ: flash 4 trang, ghi khẩn khi mất áp; RTC + VBAT | TV2 | 2 |
| W2.5 | Thu dữ liệu 5–8 thiết bị (mục 8); phát hiện sự kiện + kNN trên Python, kiểm định chéo | TV3 | 2 |
| W2.6 | Chuyển phát hiện sự kiện và kNN sang C; test đối chiếu Python ↔ C trên cùng dữ liệu | TV2 + TV3 | 2 |
| W2.7 | kWh, tiền điện 5 bậc, chế độ học trên máy | TV2 + TV3 | 2 |
| W3.1 | Thử nghiệm hệ thống theo bảng truy vết (docs/00 mục 8) | Cả nhóm | 3 |
| W3.2 | Nhiệt độ: tính, mô phỏng KiTherm (nếu đã cài), đo thực tế | TV1 | 3 |
| W3.3 | Báo cáo Word, slide, video demo | TV3 (cả nhóm góp) | 3 |

## 5. Lịch từng ngày

Ghi chú:
- Ngày 1 là 2/12.
- 4/12 là thứ Sáu.
- **Đậm** là mốc.

| Ngày | TV1 – Phần cứng | TV2 – Firmware | TV3 – Thuật toán + báo cáo | Đầu ra cuối ngày |
|---|---|---|---|---|
| T6 4/12 | Chốt BOM, đặt hàng online (hoặc mua tại cửa hàng sáng 5/12) | Tạo project CubeMX đủ ngoại vi, build được (chưa có board) | Script Python nhận UART (thử bằng dữ liệu giả); khung báo cáo B1–B7 | Đơn hàng; project build sạch |
| T7 5/12 | Nhận hàng. Đo điện trở các cuộn biến áp để xác định chân, đo cách ly, đo Vsec không tải. Lắp hộp biến áp | Nạp Blue Pill: blink, UART, ADC đọc biến trở | Đọc PZEM qua CP2102 bằng Python (Modbus) | Bảng số đo biến áp; PZEM đọc được |
| CN 6/12 | Lắp breadboard mạch đo; nối với hộp biến áp và CT | ADC kép + DMA, chụp 640 cặp → UART | Vẽ dạng sóng; tính V, I, P, Q, THD; so với PZEM | Dạng sóng thật của 3 tải |
| T2 7/12 | Hiệu chuẩn KV, KI, PHASECAL. In PCB 1:1 (`output/fab/NILM_InUi_BCu_1-1.pdf`), đối chiếu chân linh kiện theo mục 4 README mạch, gửi số đo | Tính mỗi chu kỳ bằng fixed-point + PHASECAL; driver PZEM trên USART3 | So Python với MCU; bắt đầu thu dữ liệu sự kiện | Hệ số hiệu chuẩn; danh sách sửa footprint |
| **T3 8/12** | **Thử Mốc 1** (sáng); sửa footprint; xuất PDF để ủi | Hỗ trợ thử Mốc 1; khung FreeRTOS | Tổng hợp số liệu Mốc 1; **họp go/no-go** (chiều) | Biên bản Mốc 1; quyết định PA |
| T4 9/12 | Ủi, ăn mòn, khoan PCB; dò đứt và chạm mạch | FreeRTOS: T_Measure, `MeasFrame`, hàng đợi | Thu dữ liệu 5–8 thiết bị (10 lần bật/tắt mỗi thiết bị) | PCB trần đạt kiểm tra |
| T5 10/12 | Hàn khối nguồn → đo VRAW, 5 V (chưa cắm Blue Pill) → hàn phần còn lại → đo cách ly → cấp điện (2 người) | Giao diện: FSM, OLED, nút | Phát hiện sự kiện bằng Python (FSM) | Mạch có nguồn chuẩn; giao diện chạy |
| T6 11/12 | Gắn Blue Pill lên PCB; hiệu chuẩn lại trên PCB; đo nhiệt L7805 sau 1 giờ | Lưu trữ flash + ghi khẩn; RTC | kNN Python + kiểm định chéo; chọn đặc trưng; xuất header C | PCB đo đúng; file `nilm_model.h` |
| T7 12/12 | Làm dây đo (tách dây L qua CT), vỏ hộp | Chuyển phát hiện sự kiện + kNN sang C | Bộ dữ liệu chuẩn để so; test Python ↔ C | C khớp Python trên dữ liệu ghi sẵn |
| CN 13/12 | Tích hợp: chạy nhận dạng với thiết bị thật | Sửa lỗi tích hợp | Ghi nhật ký thử, đo tỉ lệ đúng | Bản chạy được đầu tiên |
| T2 14/12 | Hỗ trợ thử | kWh, tiền 5 bậc, chế độ học trên máy | Biểu giá; trang thiết bị; chương 1–3 báo cáo | Đủ chức năng FR1–FR9 |
| **T3 15/12** | **Thử Mốc 2** | **Thử Mốc 2** | Tổng hợp; **họp go/no-go** | Biên bản Mốc 2 |
| T4 16/12 | Thử mất điện (FR7), thử cách ly | Sửa lỗi; FR10, FR11 nếu kịp | Thử độ chính xác và phát hiện | Số liệu FR2, FR3, FR7 |
| T5 17/12 | Thử kWh 2 giờ; chạy qua đêm; đo nhiệt | Sửa lỗi | Chương kết quả | Số liệu FR5, độ ổn định |
| T6 18/12 | Ảnh mạch, sơ đồ cho báo cáo | Mô tả firmware cho báo cáo | Hoàn thiện báo cáo Word; slide | Bản báo cáo đầy đủ |
| T7 19/12 | Quay video demo | Quay video demo | Dựng video; rà soát báo cáo | Video, slide |
| CN 20/12 | Dự phòng | Dự phòng | Dự phòng | Xử lý việc tồn đọng |
| T2 21/12 | Tập thuyết trình | Tập thuyết trình | Tập thuyết trình | Bản nộp cuối |
| **T3 22/12** | **Nộp và bảo vệ** | | | |

## 6. Mốc và tiêu chí go/no-go

**Trạng thái thực tế (18/12/2026):**
- Mốc 1: đã qua, tiếp tục PA chính (mạch tự làm). Mạch đã lắp và chạy với 220 V; hiệu chuẩn với PZEM ngày 14/12.
  Đo lại 18/12 (firmware 1.2.0): P lệch −0,35 % (ấm), −1,67 % (quạt), −2,96 % (sạc laptop, đo 120 s);
  bảng ở `data/raw/2026-12-18/moc1_tong_hop.md`. kWh lệch −0,7 % so với PZEM (FR5, 16/12).
- Mốc 2: nhận dạng đã chạy trên MCU (firmware v1.1, v1.2), nhưng phiên thử chính thức 5 thiết bị (≥ 80 %) chưa làm
  (kế hoạch `docs/superpowers/plans/2026-12-14-nilm-c.md`, Task 11 bước 3–4).

### Mốc 1 – 8/12: đo đúng

| Kết quả | Điều kiện | Hành động |
|---|---|---|
| Đạt | P sai ≤ 5 % với cả 3 tải (ấm, quạt, sạc laptop); Vrms ≤ 2 %; Irms ≤ 3 %; ADC không chạm biên; hộp biến áp an toàn | Tiếp tục PA chính; ủi mạch 9/12 |
| Đạt một phần | Đạt với tải điện trở, chưa đạt với tải phi tuyến hoặc tải cảm | Tiếp tục PA chính; thêm 1 ngày hiệu chuẩn (9/12); chạy PZEM song song; vẫn ủi mạch vì mạch in dùng chung |
| Không đạt | Sai > 5 % với tải điện trở sau khi hiệu chuẩn, hoặc mạch đo không ổn định | **Kích hoạt PA dự phòng** theo `02_KeHoach_PA_DuPhong.md`; vẫn ủi mạch chung |

### Mốc 2 – 15/12: nhận dạng chạy trên mạch thật

| Kết quả | Điều kiện | Hành động |
|---|---|---|
| Đạt | ≥ 80 % đúng trên bộ thử 5 thiết bị; phát hiện ≥ 95 % sự kiện; chạy trên MCU | Vòng 3 theo lịch |
| Đạt một phần | 60–80 % | Giảm còn 3–4 thiết bị khác biệt rõ; thêm đặc trưng hài nếu có; ghi rõ giới hạn trong báo cáo |
| Không đạt | < 60 %, hoặc chưa chạy được trên MCU | Demo bằng Python trên PC, nhận khung đo từ mạch qua UART; MCU vẫn đo, hiển thị và tính kWh tổng |

## 7. Quy trình hiệu chuẩn

1. **Offset.**
   - Chưa kẹp CT. Ghi trung bình ADC_V và ADC_I trong 10 s.
   - Firmware tự bám offset bằng IIR; giá trị này chỉ để kiểm tra (gần 1.920 LSB và 2.048 LSB).
2. **KV.**
   - Đọc V của PZEM và Vrms_thô cùng lúc, lấy trung bình 10 s.
   - Tính KV = V_PZEM / Vrms_thô.
3. **KI.**
   - Dùng ấm đun (PF ≈ 1). Tính KI = I_PZEM / Irms_thô.
   - Thử lại với tải 0,3–0,5 A (đèn hoặc sạc) để xem độ tuyến tính.
   - Nếu P âm với ấm đun, đảo dấu KI trong firmware, hoặc lật chiều kẹp CT, hoặc đảo 2 dây CT ở J2. Đây là do
     pha của biến áp và chiều kẹp CT, không phải lỗi mạch.
4. **PHASECAL.**
   - Với ấm đun, quét hệ số k trong `V' = V[n−1] + k·(V[n] − V[n−1])` sao cho PF đo = PF của PZEM (≈ 1,00).
   - Kiểm lại bằng quạt (PF khoảng 0,6–0,9).
5. Ghi KV, KI, k vào flash trang 60. Python dùng cùng hệ số này.
6. **Thử nghiệm thu:** mỗi tải 10 lần × 10 s. Ghi sai số trung bình và lớn nhất vào biên bản.

## 8. Quy trình thu dữ liệu cho NILM

- **Thiết bị:** ≥ 20 W và khác nhau về tính chất. Đề xuất: ấm siêu tốc, quạt điện, đèn (LED hoặc compact
  ≥ 20 W), sạc laptop, nồi cơm điện, máy sấy tóc (2 mức), bàn ủi.
- **Mỗi thiết bị:**
  - 10 lần bật và 10 lần tắt, cách nhau ≥ 30 s.
  - Ghi tay thời điểm, thiết bị, hành động vào `data/log_<ngày>.csv`.
- **Tổ hợp:** 2 thiết bị bật chồng nhau, 5 lần cho mỗi cặp (phục vụ FR11).
- **Định dạng dữ liệu:**
  - `data/cycles_<ngày>.csv` mỗi chu kỳ một dòng: t, V, I, P, Q, H3, H5.
  - Kèm các đợt mẫu thô 640 cặp quanh mỗi sự kiện.
- **Chia tập:**
  - Học: 5 lần bật mỗi thiết bị.
  - Thử: các lần còn lại.
  - Thêm 1 phiên ghi ở ngày khác để kiểm tra độ ổn định.

## 9. Sổ rủi ro

| # | Rủi ro | Dấu hiệu sớm | Phụ trách | Phòng ngừa | Ứng phó |
|---|---|---|---|---|---|
| R1 | P sai > 5 % | Sai số khác nhau rõ giữa các tải | TV1 | PHASECAL; offset riêng từng kênh; VREFINT | PA dự phòng |
| R2 | Hàng giao trễ | Chưa có hàng trưa 5/12 | TV1 | Đặt ngay 4/12; mua tại cửa hàng | Mua ở ICDayRoi; trong lúc chờ, làm firmware và Python bằng dữ liệu giả |
| R3 | Footprint sai | Linh kiện không lọt lỗ khi đối chiếu 1:1 | TV1 | Đo thật ở W1.8; pad oval | Sửa KiCad (script tạo lại footprint) |
| R4 | Ăn mòn hỏng | Đứt hoặc chạm sau khi ăn mòn | TV1 | 2 tấm phíp; kiểm tra bản in mực trước khi ngâm | Ủi lại tấm 2; tạm dùng breadboard |
| R5 | Nhận dạng < 80 % | Kiểm định chéo trên Python < 85 % | TV3 | Chọn thiết bị khác biệt; thêm đặc trưng; chuẩn hóa | Thu hẹp phạm vi (mục 6) |
| R6 | Thiếu RAM hoặc flash | Build > 56 KB; heap báo hết | TV2 | Driver OLED nhẹ; không dùng printf số thực; tắt bộ đệm chụp ở bản cuối | Bỏ FR10, FR11; giảm font |
| R7 | Điện giật, chập | | Cả nhóm | Quy tắc an toàn (docs/00, B7.3); hộp kín; 2 người | Ngắt cầu dao; sơ cứu |
| R8 | Thành viên vắng | | Cả nhóm | Cập nhật nhật ký hằng ngày; code và tài liệu trong một thư mục chung | Người hỗ trợ của khối đó làm thay |

## 10. Quản lý cấu hình

- Mọi sản phẩm nằm trong `E:\TK-HTN\Project-TKHTN`:
  - `docs/`, `bom/`, `hardware/` (đã có).
  - `firmware/`, `python/`, `data/` (tạo khi bắt đầu).
- Nên dùng git: `git init` trong thư mục dự án, commit sau mỗi buổi. Nếu không dùng git thì nén thư mục
  mỗi tối vào ổ khác.
- KiCad được tạo lại bằng 1 lệnh: `E:\Kicad\bin\python.exe scripts\build_all.py`, chạy trong
  `hardware/NILM_Board/`. Lệnh này chạy cả ERC, DRC và xuất file chế tạo ra `output/fab/`.
- Lệnh này ghi đè schematic và PCB. Thay đổi thì sửa script theo bảng ở `hardware/NILM_Board/README.md`
  (mục 3). Nếu sửa tay trong KiCad, ghi lại vào mục 11 của README đó.

## 11. Định nghĩa "xong"

- Firmware build sạch, không cảnh báo mới. Chạy 12 giờ liên tục không treo.
- Mạch qua ERC và DRC không lỗi. Đã kiểm cách ly. Có ảnh 2 mặt mạch.
- Báo cáo có đủ B1→B7, số liệu thử nghiệm, so sánh với PZEM, giới hạn và hướng phát triển.
- Video demo 3–5 phút: học 1 thiết bị mới, nhận dạng 3 thiết bị, xem kWh và tiền, rút điện rồi cắm lại
  vẫn giữ số liệu.
