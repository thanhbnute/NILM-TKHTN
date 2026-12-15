# Thiết kế: kWh và tiền điện theo từng thiết bị (firmware v1.1)

- Ngày: 15/12/2026. Làm trên nhánh mới `nilm-kwh`, tách từ `nilm-c` (commit 2eb67b2).
- Duyệt hướng: người dùng trả lời "tiếp tục thôi" cho bản tóm tắt thiết kế (15/12/2026). Tài liệu này ghi lại bản tóm
  tắt đó và các chi tiết người dựng cần.
- Cập nhật 15/12/2026: đã làm, xem sổ (docs/superpowers/plans/2026-12-15-kwh-tien-dien-ledger.md).
- Đặc tả gốc: docs/00 FR5, FR6, FR7, NFR12, B4.4 mục 7–8, B5.3; docs/04 quy tắc F3, F6.

## 1. Mục đích

Nhánh `nilm-c` đã nhận dạng được thiết bị đang chạy, ngay trên mạch. Phần này đổi kết quả nhận dạng thành con số
người dùng cần biết:

- mỗi thiết bị tốn bao nhiêu kWh và bao nhiêu tiền trong tháng;
- phần còn lại không nhận ra được ("Khác");
- số liệu còn nguyên sau khi mất điện.

Đích đến là đạt FR5–FR7 cho buổi chấm 22/12/2026, và đối chiếu được tổng kWh với bộ đếm của PZEM.

## 2. Mục tiêu, không làm, không được

**Mục tiêu**

| Mã | Nội dung |
|---|---|
| G1 | Cộng kWh của tháng (tổng), kWh hôm nay, kWh từng thiết bị đã học và phần Khác |
| G2 | Tiền tổng tính theo biểu giá 5 bậc trên tổng kWh tháng; tiền từng thiết bị chia theo tỉ lệ kWh |
| G3 | Giờ thực bằng RTC chạy pin CR2032; tự sang ngày, sang tháng |
| G4 | Giữ số liệu khi mất điện: ghi 10 phút một lần, cộng ghi khẩn lúc mất điện |
| G5 | OLED theo bản vẽ docs/oled 01–03; lệnh UART `time` và `kwh` |
| G6 | Lệnh `pzem` in thêm bộ đếm Wh của PZEM để đối chiếu FR5 |

**Không làm lần này**

- Học bằng 2 nút (FR4): làm ở phần sau.
- Lưu lịch sử nhiều tháng, xem tháng trước.
- Kỳ ghi chỉ số không rơi vào ngày 1; chia giá theo số ngày khi EVN đổi giá giữa kỳ.
- Cửa sổ bật lên khi có sự kiện (bản vẽ 04, 05).
- Ghi khẩn khi chạy PA dự phòng: khung PZEM 1 s mới có một lần, quá chậm để kịp ghi.

**Không được** (chạy được nhưng vẫn tính là hỏng)

- Làm sai phần đo hoặc phần NILM đang dùng cho Mốc 2. Mọi test cũ phải còn xanh.
- Vượt giới hạn C4 (image ≤ 61.440 B, RAM ≤ 19.456 B) hoặc ghi vào trang 60–62.
- Sửa `.ioc`, sửa Core ngoài vùng USER CODE, đổi ưu tiên task lúc đang chạy (D3).
- Để lúc khởi động bị treo chờ thạch anh LSE (D4).
- Mất số liệu cả tháng vì một lỗi hay gặp (mất điện, đổi tập học).
- Hiện số tiền khi chưa có đơn giá thật. Không đoán giá.

## 3. Ràng buộc

- Bộ nhớ (build ngày 14/12/2026): flash còn 5.568 B, RAM còn 560 B. Không thêm task mới vì mỗi ngăn xếp tốn ít nhất
  khoảng 384 B.
- Lưu trữ: chỉ còn trang 63 (0x0800FC00). Bản ghi khẩn ≤ 64 B (CLAUDE.md, mục Lưu dữ liệu).
- Sau khi mất điện lưới, tụ 2200 µF giữ nguồn ít nhất 44 ms (docs/00 B7).
- CubeMX chưa bật RTC/LSE: `HAL_RTC_MODULE_ENABLED` đang tắt, mà `.ioc` không được sửa. Vì vậy RTC phải điều khiển
  bằng thanh ghi, dùng bộ đếm 32 bit làm số giây (quy tắc F6).
- Thanh ghi BKP DR1–DR10 đã dùng hết cho bản ghi lỗi (`bsp_fault`), nên RTC không có chỗ lưu cờ "đã đặt giờ".
- Quy tắc liên quan:
  - D2: mỗi ngoại vi có đúng 1 task làm chủ; chỉ `svc_storage` gọi `bsp_flash`.
  - F3: chỉ T_Storage được xóa trang flash, và phải bù điện năng cho khoảng CPU dừng.
  - G3: phần thuần (lớp nilm) phải khớp từng bit với mô hình Python.
  - G4: đổi bản ghi flash hoặc giao thức UART thì phải sửa docs/00 và `python/` cùng lúc.
- Đơn giá, ngưỡng bậc và VAT 8 %: đã chốt 15/12/2026 (mục 5.5).

## 4. Các phương án đã cân nhắc

| Quyết định | Chọn | Bỏ, và lý do |
|---|---|---|
| Nơi cộng kWh | T_NILM, mỗi khung 20 ms, dùng danh sách thiết bị đang chạy của Nilm | T_Measure: task ưu tiên cao nhất sẽ phải lấy trạng thái NILM qua mutex. Task riêng T_Energy: không đủ RAM cho ngăn xếp |
| RTC | Driver thanh ghi trong `App/bsp` | Bật RTC trong CubeMX: phải sửa `.ioc`, và HAL F1 giữ ngày trong RAM (F6). Không dùng RTC, sang kỳ bằng tay: trái FR7, chỉ giữ làm đường lùi khi LSE hỏng |
| Lưu khi mất điện | Phát hiện nhanh (Vrms < 50 % trong 1 khung) rồi ghi vào ô đã xóa sẵn | Dùng cờ VLOSS: cờ này bật sau 100 ms, chậm hơn 44 ms giữ nguồn. Chỉ ghi 10 phút: giữ lại làm lớp nền |
| Nhập đơn giá | Hằng số trong `app_config.h` (đúng docs/00 mục 8) | Đặt giá qua UART rồi lưu flash: không còn trang trống, thêm code |
| Gắn kWh với tập học | Lưu số lớp đã gắn và CRC16 tên của chúng | Băm tên từng lớp: bản ghi vượt 64 B. Xóa kWh mỗi khi tập học đổi: học thêm 1 thiết bị là mất hết |

## 5. Thiết kế

### 5.1 Luồng dữ liệu

```
T_Measure ──MeasFrame qua q_meas (50/s)──▶ T_NILM, đang giữ mutex NILM:
    │                                         step(): Nilm cập nhật run[] → cộng điện năng (svc_energy)
    │                                         mỗi 1 s: RTC, sang ngày/tháng, gắn tập học
    └─ Vrms < 50 % (đã canh) ─REQ_KWH_URGENT qua q_storage─▶ T_Storage:
                                              đóng gói (mutex NILM, ≤ 20 ms) → ghi ô trống ở trang 63
T_Storage: ghi bản ghi kế tiếp mỗi 10 phút (nếu số liệu đổi), khi sang ngày/tháng, khi gắn lại, `kwh save`, `kwh reset`
T_UI, T_Comm (CLI) ──svc_energy_view(), dưới mutex NILM──▶ OLED, `kwh`, `time`
```

### 5.2 Cộng điện năng (`App/nilm/nilm_energy.c`, phần thuần)

**Đơn vị**
- Đơn vị cộng dồn là P (0,1 W) × Δt (ms) = 10⁻⁴ J, nên 1 Wh = 36.000.000 đơn vị.
- Mỗi bộ cộng gồm `wh` (u32) và phần lẻ (u32, luôn < 36.000.000).

**Δt của mỗi khung**
- Δt = `t_ms` của khung này − `t_ms` của khung trước. Trừ trên u32 nên đúng cả khi bộ đếm quay vòng.
- Kẹp Δt ≤ `KWH_DT_MAX_MS` = 2000 ms. Khung đầu tiên sau khởi động có Δt = 0.
- Lấy Δt theo thời điểm khung, không cố định 20 ms. Nhờ vậy:
  - tự bù khung bị mất (hàng đợi đầy, CPU dừng lúc xóa flash theo F3, T_NILM chờ mutex);
  - dùng được cho khung PZEM, 1 s một khung.

**P dùng để cộng**
- Dùng `p_dW` khi khung có cờ VALID và không có cờ STALE, kẹp trong 0…`KWH_P_MAX_DW` (65.535).
- Các trường hợp khác: P = 0, nhưng vẫn cập nhật `t_ms` của khung trước.

**Mức từng thiết bị**
- Mức = `run[i].p_dW` của Nilm: ΔP lúc bật, bám theo trong 20 s đầu; với nguồn xung thì gộp các dao động (docs/00 B4.4
  mục 7).
- Kẹp mức trong 0…65.535. Bỏ qua mục có `cls` < 0 hoặc ≥ 8.

**Chia P cho các thiết bị**
- S = tổng mức của các thiết bị đang chạy.
- Nếu S ≤ P: phần_i = mức_i.
- Nếu S > P: phần_i = ⌊mức_i · P / S⌋. Tính trên u32 không tràn, vì cả mức và P đều ≤ 65.535.
- Khác (tức thời) = P − Σ phần_i, luôn ≥ 0.
- Chỗ này khác docs/00 mục 7 (công thức E_i += P_i·Δt): phần của thiết bị bị thu nhỏ theo P đo, để Khác không âm khi mức
  bám đã cũ.

**Cộng dồn**
- tổng += P·Δt; hôm nay += P·Δt.
- thiết bị i += phần_i·Δt, chỉ khi không ở trạng thái "chờ gắn" và `cls < n_bind` (mục 5.4).

**Số lần bật**
- Mỗi quyết định BẬT có lớp 0…7, kể cả sự kiện vừa học, làm `n_on[lớp]` tăng 1 (u8, dừng ở 255). Không đếm khi đang
  "chờ gắn" (mục 5.4).

**Phần Khác (kWh)**
- Khác = max(0, tổng − Σ wh_i), lấy tổng theo i < min(số lớp hiện có, n_bind).
- Không có bộ cộng riêng cho Khác.

**Giữ cho màn hình:** phần_i hiện tại (u16) và Khác hiện tại.

### 5.3 Ngày giờ, sang ngày, sang tháng

**bsp_rtc (điều khiển bằng thanh ghi, theo F6)**

Bộ đếm RTC là số giây tính từ 2000-01-01 00:00:00 giờ Việt Nam (UTC+7, không có giờ mùa hè). Nguồn LSE 32,768 kHz,
bộ chia 32.768.

1. `bsp_rtc_init`, gọi lúc khởi động, không chờ:
   - Nếu miền backup vẫn đang chạy RTC bằng LSE (có pin): chỉ xóa cờ RSF.
   - Nếu chưa chạy: bật LSEON.
   - Nếu RTCSEL đang chọn nguồn khác LSE: reset miền backup. Việc này xóa bản ghi lỗi của bsp_fault, và chỉ xảy ra
     khi chip từng chạy firmware khác.
2. `bsp_rtc_poll`, gọi từ T_NILM mỗi 1 s:
   - Khi có LSERDY: chọn LSE, bật RTC, chờ RSF, đặt PRL = 32767 và CNT = 0, rồi chuyển sang trạng thái RUN.
   - Quá `RTC_LSE_TIMEOUT_MS` (30 s; sửa từ 5 s ngày 15/12/2026 sau rà cuối: tSU(LSE) điển hình khoảng 3 s, thạch anh
     Blue Pill có thể lâu hơn) mà chưa có LSERDY: chuyển sang FAIL, đếm 1 lỗi, không thử lại cho tới lần khởi động sau.
     Chờ không chặn (T_NILM hỏi mỗi 1 s), nên hạn dài không làm chậm khởi động hay chạm chó canh. Lần bật đầu sau khi
     lắp pin: đợi hết 30 s rồi mới kết luận về LSE.
3. Đọc CNT: đọc CNTH, rồi CNTL, rồi CNTH lần nữa để không lệch khi phần 16 bit thấp tràn.
4. Mọi vòng chờ RSF/RTOFF đều có giới hạn số lần (D4).
5. "Đã đặt giờ" nghĩa là RTC đang RUN và CNT ≥ `RTC_SEC_MIN` = 820.540.800 (2026-01-01 00:00:00). Không cần thanh
   ghi BKP.

**Chủ RTC (D2):** T_NILM. Lệnh `time …` chạy trong T_Comm chỉ gửi giờ cần đặt; T_NILM đặt vào RTC ở nhịp 1 s kế
tiếp.

**`common/civil.c` (thuần)**
- Đổi qua lại giữa số giây và (năm, tháng, ngày, giờ, phút, giây), năm 2000–2099.
- Kiểm ngày hợp lệ, có tính năm nhuận.
- Đọc chuỗi dạng "YYYY-MM-DD" và "HH:MM:SS".
- Kiểm thử bằng `datetime` của Python.

**Mã kỳ:** `yymm` = (năm − 2000)·100 + tháng (ví dụ 2612), `dd` = ngày. Giá trị 0 nghĩa là chưa biết.

**Mỗi 1 s, khi đã có giờ**

| Trường hợp | Xử lý |
|---|---|
| Kỳ đang lưu chưa biết (`yymm` = 0) | Nhận `yymm`, `dd` hiện tại. Giữ tổng tháng (điện năng cộng trước lúc đặt giờ tính vào tháng hiện tại), xóa "hôm nay" (không biết nó bắt đầu từ ngày nào) |
| `yymm` khác tháng hiện tại | Sang tháng: xóa tổng, hôm nay, kWh từng thiết bị, số lần bật |
| Cùng tháng nhưng `dd` khác | Sang ngày: xóa hôm nay |

- Mỗi lần có thay đổi thì xin ghi bản ghi.
- Đặt giờ sang một tháng khác cũng tính là sang kỳ mới. Hướng dẫn dùng phải ghi rõ điều này.

**Khi chưa có giờ** (chưa đặt, LSE hỏng, hoặc không có pin)
- Vẫn cộng điện năng, nhưng không sang kỳ.
- Đầu trang OLED hiện thời gian chạy.
- Muốn sang kỳ thì dùng `kwh reset`.

**`kwh reset`:** xóa tổng, hôm nay, kWh từng thiết bị và số lần bật. Nếu đã có giờ thì kỳ = ngày hiện tại; nếu chưa thì
giữ nguyên `yymm`, `dd`. Gắn tập học giữ nguyên. Xong thì ghi bản ghi.

### 5.4 Gắn kWh với tập học

**Vì sao giữ được số thứ tự lớp**
- Lớp được đánh số theo thứ tự xuất hiện trong tập học.
- Học thêm mẫu, hoặc học thêm một lớp mới, không làm đổi số của các lớp cũ.
- `nilm clr` rồi `upload` lại đúng file cũ thì thứ tự lớp vẫn như trước.

**Dữ liệu gắn**
- `n_bind`: số lớp đã gắn.
- `bind_crc`: CRC16-MODBUS của tên các lớp 0…n_bind−1, mỗi tên 12 B có đệm 0. Khi n_bind = 0 thì CRC = 0xFFFF.

**Kiểm lúc khởi động và mỗi 1 s** (n = số lớp hiện có)

| Trường hợp | Trạng thái | Xử lý |
|---|---|---|
| n < n_bind | Chờ gắn | Không cộng cho thiết bị nào (mọi thứ vào Khác), không xóa gì. Thường xảy ra khi đang upload hoặc vừa `clr` |
| CRC tên 0…n_bind−1 khác `bind_crc` | Tập học đã thay | Xóa kWh và số lần bật của mọi thiết bị (số đó dồn vào Khác), gắn lại theo n lớp |
| CRC khớp và n > n_bind | Có lớp mới | Gắn thêm: n_bind = n |
| CRC khớp và n = n_bind | Bình thường | Không làm gì |
| Chờ gắn kéo dài `KWH_BIND_WAIT_S` = 30 lần kiểm liên tiếp (30 s) | Tập học đã thay (bỏ chờ) | Như dòng "Tập học đã thay": xóa kWh và số lần bật của mọi thiết bị, gắn theo n lớp hiện có (n có thể là 0) |

- Mỗi lần gắn lại hoặc gắn thêm thì xin ghi bản ghi.
- Vì sao cần dòng cuối (thêm khi lập kế hoạch 15/12/2026): upload chỉ mất vài giây. Sau `nilm clr` mà nhóm học lại
  ít lớp hơn trước, nếu chờ mãi thì kWh từng thiết bị không bao giờ được cộng nữa.

### 5.5 Tiền điện (`App/nilm/nilm_tariff.c`, phần thuần)

**Tham số** (hằng số `TARIFF_*` trong `app_config.h`)
- 4 ngưỡng kWh L1 < L2 < L3 < L4: bậc k kết thúc ở L_k.
- 5 đơn giá (đ/kWh, chưa VAT) và VAT (%).

**Giá đã chốt** (người dùng chốt 15/12/2026). Nguồn: biểu giá sinh hoạt áp dụng từ 1/11/2026, theo báo SGGP 5/11/2026 và
An ninh Thủ đô 4/11/2026. SGGP ghi Quyết định 2892/QĐ-BCT; số quyết định cần đối chiếu văn bản gốc trước khi đưa vào báo
cáo.

| Bậc | kWh trong tháng | Đơn giá (đ/kWh, chưa VAT) |
|---|---|---|
| 1 | 0–100 | 1.901 |
| 2 | 101–200 | 2.289 |
| 3 | 201–400 | 2.894 |
| 4 | 401–700 | 3.456 |
| 5 | từ 701 | 3.844 |

- VAT 8 % (người dùng chốt). Mức giảm 2 % VAT kéo dài tới hết 31/12/2026; nếu sau đó VAT về 10 % thì sửa hằng số và nạp lại.
- Kiểm tay: 100 kWh → 205.308 đ; 150 kWh → 328.914 đ; 700 kWh → 2.197.368 đ; 800 kWh → 2.612.520 đ.

**Khi nào coi là có giá:** mọi đơn giá > 0 và các ngưỡng tăng dần. Nếu không, OLED và CLI báo "chưa có giá" và không in
số tiền.

**Công thức** (L0 = 0, bậc 5 không có trần)
- Wh_trong_bậc_k = kẹp(wh − L_{k−1}·1000, 0, (L_k − L_{k−1})·1000).
- Tiền tổng (đồng):
  - m = Σ_k Wh_trong_bậc_k × đơn_giá_k, tính trên u64. Đơn vị là mili-đồng, vì 1 đ/kWh = 1 mđ/Wh.
  - tiền = ⌊(m × (100 + VAT) + 50.000) / 100.000⌋.
- Tiền thiết bị i = ⌊(tiền_tổng × wh_i + wh_tổng/2) / wh_tổng⌋. Nếu wh_tổng = 0 thì bằng 0.
  - Khác tính theo đúng công thức này với wh của Khác.
  - Cộng các phần lại có thể lệch tiền tổng vài đồng do làm tròn.
- Tỉ lệ (‰) = ⌊(wh_i × 1000 + wh_tổng/2) / wh_tổng⌋.
- Bậc hiện tại = k nhỏ nhất (1…4) mà wh ≤ L_k·1000; vượt L4 thì là bậc 5.

**Khác với hóa đơn EVN** [Có khả năng cao]: EVN tính trên số kWh nguyên đọc từ công tơ, theo kỳ ghi chỉ số. Ở đây
tính trên Wh, theo tháng dương lịch, nên lệch vài đồng là bình thường.

### 5.6 Nhật ký ở trang 63

**Bản ghi**
- `nv_record` kiểu `NV_TYPE_KWH` = 6. Payload 54 B; cả bản ghi 64 B = 8 B đầu + 54 B + 2 B CRC.
- Trang có 16 ô 64 B, ô k ở địa chỉ 0x0800FC00 + 64·k.

**Payload** (little-endian, đóng gói từng trường, không chép nguyên struct)

| Offset | Kiểu | Trường |
|---|---|---|
| 0 | u32 | wh_total |
| 4 | u32 | wh_day |
| 8 | u32 × 8 | wh_cls |
| 40 | u16 | yymm (0 = chưa biết) |
| 42 | u16 | bind_crc |
| 44 | u8 | dd (0 = chưa biết) |
| 45 | u8 | n_bind |
| 46 | u8 × 8 | n_on |

**Kiểm khi đọc (E5)**
- CRC đúng.
- Kỳ: hoặc `yymm` = 0 và `dd` = 0 (chưa biết), hoặc YY trong 26…99, MM trong 1…12 và `dd` trong 1…31.
- `n_bind` ≤ 8.

Sai điều nào thì bỏ ô đó. Phần lẻ dưới 1 Wh không lưu: mỗi bộ cộng mất < 1 Wh mỗi lần khởi động.

**Lúc khởi động (trước khi RTOS chạy)**
- Đọc 16 ô, lấy ô hợp lệ có seq lớn nhất. Bản ghi kWh có bộ đếm seq riêng.
- Ô ghi kế tiếp = ô ngay sau ô không trắng cuối cùng. Ghi tuần tự, không ghi đè lên ô hỏng.
- Không có ô hợp lệ nào: bắt đầu từ 0, kỳ chưa biết. Kết quả nạp (OK, EMPTY, CRC) in ở lệnh `kwh`.
- `svc_energy_init` gọi thẳng các hàm, không cần khóa (RTOS chưa chạy). Kiểm gắn tập học ngay sau khi nạp.

**Ghi thường (T_Storage)**
1. Đóng gói dưới mutex NILM, chờ tối đa `KWH_LOCK_MS` = 20 ms.
2. Nếu ô kế tiếp ≥ 15 (chỉ còn ô 15, hoặc hết ô): xóa trang rồi quay về ô 0. Ô cuối luôn được chừa trắng cho ghi khẩn.
   Chỉ xóa khi điện lưới ổn định: `svc_meas_mains_ok()` = dsp_vloss đang canh (áp ≥ `KWH_VARM_MV` liên tục
   `KWH_ARM_FRAMES` khung, chưa mất lại, mục 5.7). Chưa ổn định thì hoãn, không đụng flash, không tính lỗi.
3. Ghi, rồi đọc lại so sánh.

Ghi thường xảy ra khi:
- định kỳ mỗi `STORAGE_PERIOD_MS` (10 phút); bỏ qua nếu payload giống bản ghi cuối (so CRC16 của payload, giữ 2 B
  trong RAM), nên máy không tải không làm mòn flash. Bị hoãn hoặc hỏng thì đợi kỳ sau;
- ghi bắt buộc (REQ_KWH): sang ngày/tháng, gắn lại hoặc gắn thêm tập học, `kwh save`, `kwh reset`. Ghi ở vòng T_Storage
  nhận yêu cầu; bị hoãn (phải xóa trang mà điện lưới chưa ổn định) hoặc hỏng thì thử lại mỗi vòng (≤ 500 ms) tới khi
  xong. Nhiều yêu cầu chờ gộp thành 1 lần ghi;
- ghi bù khi ô cuối đã dùng (ô kế tiếp = 16, ví dụ sau một lần ghi khẩn vào ô 15, kể cả khi sụt áp mà MCU không reset;
  hoặc xóa trang hỏng): ghi bù khi điện lưới ổn định, thử lại mỗi vòng T_Storage, để có lại ô cho ghi khẩn. Không ghi
  bù ngay lúc khởi động (sửa 15/12/2026 sau rà cuối): lúc vừa có điện lại là lúc nguồn dễ mất tiếp nhất (phích dội,
  recloser đóng lại không thành), xóa trang khi đó dễ mất số liệu cả tháng. Hệ quả: lúc vừa khởi động (≥ 1 s chờ canh,
  cộng ≤ 500 ms tới vòng T_Storage kế), ghi khẩn chưa có ô; mất điện lúc này chỉ mất điện năng từ lúc khởi động.

**Ghi khẩn (REQ_KWH_URGENT):** như ghi thường nhưng không bao giờ xóa trang. Không còn ô trống thì bỏ qua và đếm 1 lỗi.
Payload giống bản ghi cuối thì cũng bỏ qua, như ghi định kỳ.

**Chi tiết chốt khi lập kế hoạch**
- Hai ô hợp lệ cùng seq: lấy ô đứng sau.
- Ô ghi hỏng vẫn tính là đã dùng: ô kế tiếp vẫn tăng.
- Xóa trang hỏng: coi như trang đầy (ô kế tiếp = 16), vòng T_Storage sau ghi bù (xóa lại) khi điện lưới ổn định.
- Phần quyết định là hàm thuần `nv_log_plan` (xóa chỉ khi điện ổn định) và `nv_log_redo` (còn ghi bắt buộc chờ, hoặc ô
  cuối đã dùng), thử trên PC (`test_civil.c`).
- Chạy không có điện lưới (USB/ST-Link), hoặc áp chưa ≥ 176 V liên tục 1 s kể từ lúc khởi động hay lần mất điện nhanh
  gần nhất: không xóa trang 63, nên sau khi dùng hết 15 ô thì ghi thường và REQ_KWH chờ tới khi điện lưới ổn định.

**Tuổi thọ** [Chắc chắn, tính theo số lần ghi]
- Mỗi lần xóa trang có 15 lần ghi thường.
- Ghi liên tục mỗi 10 phút: 1 lần xóa / 150 phút, nên 10⁴ lần xóa ≈ 2,85 năm. Máy rảnh (số không đổi) mòn ít hơn
  nhiều.
- docs/00 B5.3 đang ghi 9,5 năm (tính cho 2 trang, bản ghi 40 B), phải sửa.

**Rủi ro** [Chắc chắn]
- Mất điện đúng lúc đang xóa trang (20–40 ms, khoảng 1 lần mỗi 150 phút) thì trang trắng và mất số liệu cả tháng.
- Xác suất cho mỗi lần mất điện ≈ 40 ms / 150 phút ≈ 4,4·10⁻⁶. Chấp nhận, và ghi vào báo cáo.
- Con số này cần thời điểm xóa không gắn với sự kiện điện. Vì vậy trang chỉ xóa khi điện lưới đã ổn định ≥ 1 s (xem
  "Ghi thường" ở trên), không xóa ngay lúc khởi động.

### 5.7 Phát hiện mất điện nhanh (`svc_meas`, trong T_Measure)

**Luật**
- Chỉ áp dụng cho khung ADC.
- Canh: Vrms ≥ `KWH_VARM_MV` (176 V) liên tục `KWH_ARM_FRAMES` = 50 khung (1 s) thì chuyển sang "đã canh".
- Khi đã canh mà Vrms của 1 khung < `KWH_VLOSS_MV` (110 V):
  - gửi REQ_KWH_URGENT, không chờ;
  - bỏ trạng thái canh;
  - đếm 1 lần mất điện nhanh.
- Có áp lại liên tục ≥ 1 s thì canh lại.
- Chạy bằng USB, không có điện lưới: không bao giờ vào trạng thái canh, nên không ghi bậy.
- Phần logic canh/ngắt viết thuần ở `App/dsp/dsp_vloss.c`, để thử được trên PC; `svc_meas` chỉ gọi hàm này và gửi yêu
  cầu.

**Thời gian** [Ước đoán]
- Gọi a (0…1) là vị trí trong khung lúc điện bị cắt. Vrms của khung đó = √a·V.
  - a < 0,25: khung đó đã < 50 %, phát hiện ngay ở cuối khung.
  - a ≥ 0,25: phát hiện ở cuối khung sau.
- Chậm nhất khoảng 38 ms, nhỏ hơn 44 ms giữ nguồn:
  - 35 ms chờ phát hiện;
  - ~0,5 ms xử lý khung;
  - ≤ 1 ms để T_Storage được chạy (cùng mức Low với T_UI, FreeRTOS chia lượt 1 ms);
  - 32 nửa word × ~52 µs ≈ 1,7 ms để ghi.
- Phải kiểm bằng cách rút phích thật (mục 6).

### 5.8 svc_energy (lớp services)

- Giữ:
  - trạng thái `nilm_energy_t`;
  - giờ hiện tại và giờ đang chờ đặt;
  - trạng thái RTC.
- Mọi truy cập đều qua mutex NILM. Dùng chung mutex với svc_nilm, không tạo mutex mới.
- T_NILM gọi trong lúc đang giữ khóa:
  - mỗi khung: cộng điện năng;
  - mỗi quyết định: đếm số lần bật;
  - mỗi vòng, kể cả khi hết hạn chờ khung: tick, tự giới hạn 1 s một lần.
- Sửa vòng lặp T_NILM: hết hạn chờ khung vẫn lấy khóa để tick, nhờ vậy đồng hồ và việc sang ngày vẫn chạy khi ADC dừng.
- Các task khác tự lấy khóa, có hạn chờ:
  - xem số liệu (T_UI, CLI), theo cùng cách với `svc_nilm_view`; quá hạn thì OLED hiện "BAN";
  - gửi giờ cần đặt, xóa tháng;
  - đóng gói bản ghi (T_Storage).
- `svc_nilm_reset` chỉ xóa trạng thái chạy, không đụng điện năng.
- Khởi động: `bsp_rtc_init` chạy sau `bsp_fault_init`; `svc_energy_init` chạy sau `svc_nilm_init` (khi đó tập học đã
  được nạp).

### 5.9 OLED

- Dùng các font đã có: 6x8, 7x10, 11x18 (afiskon). Không thêm font.
- Nút Chọn, bấm ngắn, đi theo vòng: TỔNG → thiết bị 1 … n → Khác → CHẨN ĐOÁN → HỆ THỐNG → TỔNG.
- Chưa có tập học: một màn "CHUA HOC" thay cho các màn thiết bị.
- Bỏ thao tác "Giữ: về TỔNG" trong bản vẽ, để tiết kiệm flash.

**TỔNG** (theo 01_tong.png)

```
15/12 14:35   PA  B3      ← chưa có giờ: "UP 1:02:33"; "B<bậc>" chỉ hiện khi có giá
───────────────────────
       1234 W             ← 11x18, như hiện nay
228.4V 5.42A PF0.95       ← 6x8
Hom nay   3.21 kWh        ← chưa có giờ: "Hom nay   --"
T12 45.6kWh  98.500d      ← chưa có giá: "T12 45.6kWh  gia?"; kỳ chưa biết: "T--"
```

- Dòng cuối được thay bằng thanh đảo màu khi có cảnh báo (như hiện nay) hoặc khi đang học ("HOC <tên> <s>s"). Cảnh
  báo được ưu tiên hơn.
- f và Q chuyển sang CHẨN ĐOÁN, thêm hàng "f50.00 Q-12.3"; các hàng ở đó cách nhau 9 px.

**THIẾT BỊ** (theo 02_thiet_bi.png)

```
THIET BI          2/6     ← thanh đảo màu; 2/6 = màn thiết bị thứ 2 trên 6 (5 thiết bị + Khác)
quat_so1         [BAT]    ← tên font 7x10; BAT đảo màu khi đang chạy, không chạy thì TAT
P      45 W    3 lan      ← không chạy: 0 W
Thang  1.25 kWh
Tien   2.700d (2.7%)      ← chưa có giá: "Tien   gia? (2.7%)"
+quat_so1 45W             ← sự kiện gần nhất, hoặc thanh HOC khi đang học
```

- **Khác** (theo 03_khac.png): tên "Khac", nhãn "chua nhan", P là phần Khác hiện tại, không có số lần.
- **HỆ THỐNG**: thêm trạng thái RTC và các bộ đếm lỗi mới (E2), một hàng font 6x8 ≤ 21 ký tự:
  `RTC <trạng thái>/<rtc_err> Fl <st_err> vlq<vlq>`, ví dụ `RTC RUN/0 Fl 0 vlq0`. Tên bộ đếm giống lệnh `stat`.

### 5.10 UART

| Lệnh | Kết quả |
|---|---|
| `time` | `OK time 2026-12-15 08:30:05 rtc=RUN`. Chưa đặt giờ: `OK time - rtc=RUN`. `rtc=` là một trong OFF, START, RUN, FAIL |
| `time 2026-12-15 08:30:05` | Kiểm ngày giờ (năm 2026–2099, ngày hợp lệ) rồi gửi vào giờ chờ đặt; có hiệu lực trong ≤ 1 s. Sai định dạng: `ERR PARAM`. RTC chưa RUN: `ERR STATE` |
| `kwh` | Một dòng tổng: thời điểm, kỳ, tổng, hôm nay, tiền tổng, bậc, có giá hay không, gắn (n_bind/CRC), seq bản ghi |
| `kwh dev` | Một dòng gồm từng thiết bị `tên:Wh:lần:đồng`, rồi `khac:Wh:-:đồng` |
| `kwh save` | Xin ghi bản ghi ngay |
| `kwh reset` | Xóa số liệu tháng, rồi ghi |
| `pzem` | In thêm `ewh=`: bộ đếm Wh của PZEM, để đối chiếu FR5 |

- Mỗi dòng trả lời ≤ 400 ký tự (bộ đệm `OUT_CAP`). Định dạng chính xác chốt trong kế hoạch.
- `stat` thêm vài trường ngắn, tổng ≤ 40 ký tự: số lần ghi khẩn, số lần mất điện nhanh, số lần không gửi được yêu cầu
  ghi khẩn (hàng đợi đầy), lỗi RTC. Lỗi ghi kWh tính vào
  `st_err` sẵn có.
- `python/nilm_uart.py` thêm lệnh `time`: gửi giờ của máy tính dạng `time YYYY-MM-DD HH:MM:SS`, chờ 1,5 s, rồi đọc lại
  `time` để xác nhận.

### 5.11 Hằng số mới (`app_config.h`)

| Tên | Giá trị | Ý nghĩa |
|---|---|---|
| `NV_KWH_ADDR` | 0x0800FC00 | Trang 63: nhật ký kWh |
| `KWH_REC_LEN` / `KWH_SLOTS` | 64 / 16 | Kích thước bản ghi / số ô |
| `KWH_TICK_MS` | 1000 | Nhịp RTC, sang kỳ, gắn tập học |
| `KWH_DT_MAX_MS` | 2000 | Δt lớn nhất tính cho một khung |
| `KWH_P_MAX_DW` | 65535 | Kẹp P và mức thiết bị (6,5 kW), để nhân u32 không tràn |
| `KWH_LOCK_MS` | 20 | T_Storage chờ mutex khi đóng gói |
| `KWH_BIND_WAIT_S` | 30 | Số lần kiểm (1 s) ở trạng thái chờ gắn trước khi gắn lại theo tập học hiện có |
| `KWH_VLOSS_MV` / `KWH_VARM_MV` / `KWH_ARM_FRAMES` | 110000 / 176000 / 50 | Phát hiện mất điện nhanh |
| `RTC_SEC_MIN` | 820540800 | 2026-01-01 00:00:00; nhỏ hơn thì coi là chưa đặt giờ |
| `RTC_LSE_TIMEOUT_MS` | 30000 | Thời gian chờ LSE khởi động tối đa (không chặn; 5000 trước rà cuối 15/12) |
| `TARIFF_LIMIT_KWH_1..4`, `TARIFF_PRICE_VND_1..5`, `TARIFF_VAT_PCT` | 100/200/400/700; 1901/2289/2894/3456/3844; 8 | Biểu giá sinh hoạt từ 1/11/2026 (mục 5.5) |
| `APP_FW_VERSION_STR` | "1.1.0" | Đổi vì bố cục flash thay đổi (dùng trang 63) |

## 6. Kiểm thử

**Trên PC**
- Viết mô hình Python `python/energy_ref.py` trước (G3): chia, cộng, sang kỳ, gắn, đóng gói, tiền.
  - Test `python/tests/test_energy_ref.py` dùng ví dụ tính tay. Giá dùng trong test là giá giả và phải ghi rõ là giả.
- Test C trên PC (`tools/host_test.py`) cho `nilm_energy`, `nilm_tariff`, `civil`, và hàm in số có dấu chấm nhóm
  nghìn.
  - Vector do `energy_ref.py` sinh, hạt giống cố định. Dãy khung gồm: khung mất, khung không VALID, Δt lớn, danh sách
    đang chạy thay đổi. C phải khớp từng bit.
  - `civil` so với `datetime` trên ít nhất 1000 mốc, cộng các ngày biên: 29/02/2028, cuối tháng, cuối năm.
- Build Debug, Release và `--analyze` đều sạch; flash ≤ 61.440 B, RAM ≤ 19.456 B.
- Test cũ vẫn xanh: host (ALL PASS), Python, tools.

**Trên mạch** (người dùng chạy; chỉ nạp khi người dùng bảo, đọc chip ID trước)
1. Đặt giờ bằng `nilm_uart.py time`. Nhấn reset, rồi tắt nguồn 1 phút và bật lại: `time` vẫn đúng. Cần có pin CR2032
   và thạch anh LSE.
2. FR5: `pzem on`, chạy tải cố định ít nhất 2 giờ. Đạt nếu |ΔE mạch − ΔE PZEM| ≤ 5 % ΔE PZEM (đề xuất, cùng mức với
   Mốc 1).
3. FR7/NFR12:
   - Chạy tải ≥ 500 W ít nhất 5 phút sau lần ghi gần nhất, để ghi khẩn và ghi 10 phút cho ra số khác nhau rõ.
   - Ngay trước khi rút phích, đọc `kwh` (ghi lại `wh=` và `seq=`). Rút phích 10 s, cắm lại, đọc `kwh`.
   - Đạt nếu `seq` tăng ≥ 1 và `wh` không nhỏ hơn giá trị đọc trước khi rút trừ vài Wh. (`seq` có thể tăng 2: ghi
     khẩn rơi vào ô 15 rồi ghi bù, hoặc có lần ghi 10 phút chen giữa lúc đọc `kwh` và lúc rút phích.)
   - Không dùng bộ đếm ghi khẩn trong `stat`: bộ đếm nằm trong RAM nên mất khi mất điện (sửa khi lập kế hoạch).
   - Nếu ghi khẩn hỏng thì mất tối đa 10 phút điện năng.
4. OLED: bấm qua hết vòng màn hình, so với bản vẽ.
5. `stat stk`: mọi task còn dư ngăn xếp.
6. (Tùy chọn, làm cuối cùng) Sang tháng: đặt giờ 23:59:50 ngày cuối tháng, chờ, rồi xem tổng về 0.

## 7. Tài liệu phải sửa cùng (G4)

- docs/00:
  - B4.4 mục 7–8: trạng thái, luật thu nhỏ phần thiết bị.
  - B5.3: trang 63, bản ghi 64 B, tuổi thọ 2,85 năm, rủi ro khi xóa trang.
  - Bảng giao thức: lệnh `time`, `kwh`, `pzem ewh=`.
  - Cách thử FR5, FR7.
- docs/04:
  - Mục 6, kênh dữ liệu: svc_energy dưới mutex NILM; yêu cầu KWH và KWH_URGENT.
  - Ghi F3, F6 là đã làm.
- `BAN_GIAO.md`: build tự sinh.
- CLAUDE.md:
  - Mục Lưu dữ liệu: trang 63.
  - Chỗ đặt hằng số giá điện.

## 8. Rủi ro

| Rủi ro | Mức tin cậy | Cách xử lý |
|---|---|---|
| Thiếu flash: ước dùng 3–4 KB, còn 5,5 KB | [Ước đoán] | Đo kích thước sau mỗi task. Vượt thì dừng và hỏi người dùng (ví dụ giảm `CAPTURE_FRAMES` hoặc bỏ lệnh `cap`, phải được đồng ý) |
| LSE không chạy trên Blue Pill của nhóm | [Ước đoán] | Dùng đường lùi ở mục 5.3: vẫn cộng, sang kỳ bằng `kwh reset` |
| Ghi khẩn không kịp | [Ước đoán] | Đo ở mục 6 bước 3; ghi 10 phút vẫn là lớp nền |
| Không có pin CR2032 | [Chắc chắn] | Mất giờ mỗi khi mất điện; phải đặt lại giờ |
| Mức bám sai (nguồn xung) | [Có khả năng cao] | Phần chia giữa thiết bị và Khác bị lệch, nhưng tổng vẫn đúng |

## 9. Còn mở

- Đơn giá, ngưỡng bậc và VAT: đã chốt 15/12/2026 (mục 5.5). Còn đối chiếu số quyết định với văn bản gốc.
- Nhóm kiểm trên mạch:
  - Pin CR2032: đã lắp (15/12/2026); còn đo điện áp chân VBAT.
  - Thạch anh 32,768 kHz (ống trụ nhỏ gần PC14/PC15, khác thạch anh 8 MHz ghi "8000"): chưa xác nhận. Firmware tự báo
    qua `time` (`rtc=RUN` hoặc `rtc=FAIL`).
- Để người dựng quyết:
  - chuỗi hiển thị chính xác, trong giới hạn 21 ký tự của font 6x8;
  - định dạng dòng `kwh`;
  - tên hàm cụ thể.

## 10. Ngân sách bộ nhớ (ước lượng)

| Phần | Flash | RAM |
|---|---|---|
| nilm_energy + nilm_tariff + civil | ~1,1 KB | 0 (trạng thái nằm trong svc_energy) |
| bsp_rtc | ~0,3 KB | ~4 B |
| svc_energy | ~0,6 KB | ~150 B |
| svc_storage (trang 63) | ~0,5 KB | ~12 B (dùng chung bộ đệm 214 B sẵn có) |
| svc_meas, svc_pzem, svc_cli | ~0,7 KB | ~10 B |
| svc_ui | ~0,8 KB | ~2 B |
| **Cộng** | **~4 KB / còn 5,5 KB** | **~180 B / còn 560 B** |
