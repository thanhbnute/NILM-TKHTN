# Thiết kế: mô hình NILM (Python làm đặc tả, rồi chuyển sang C trong mạch)

Ngày 14/12/2026. Người dùng duyệt hướng B rút gọn ("ổn làm đi").

## Mục đích

Mốc 2 (15/12/2026) yêu cầu nhận dạng chạy **trong mạch thật**, đúng ≥ 80 % trên bộ thử 5 thiết bị. Người dùng muốn sản phẩm
"cắm là dùng", không phải mang theo laptop. Bản Python là đặc tả thực thi được (CLAUDE.md, docs/00 B2). Bản C phải cho
cùng kết quả với bản Python trên cùng dữ liệu.

## Phạm vi

**Mốc 2:**
- Phát hiện sự kiện bật/tắt (≥ 20 W).
- Tính đặc trưng, nhận dạng bằng kNN có ngưỡng loại bỏ, ghép cặp bật–tắt.
- Học thiết bị qua lệnh UART, làm một lần lúc cài đặt.
- OLED hiện sự kiện vừa xảy ra và danh sách thiết bị đang bật.

**Không làm trước Mốc 2** (làm trước 22/12):
- học thiết bị bằng nút bấm và OLED;
- tính kWh và tiền điện;
- nhận dạng tổ hợp 2 thiết bị bật cùng lúc;
- lưu kWh khi mất điện.

**Không làm:** tải biến tần và tải thay đổi liên tục (docs/00 B2).

## Cách đã chọn và lý do

- **A. Laptop nhận dạng, mạch chỉ đo:** bị loại. Người dùng không muốn sản phẩm phải đi kèm laptop.
- **B. Nhận dạng trong mạch, bản đầy đủ** (học bằng nút, kWh, tiền điện…): không kịp ngày 15/12.
- **Đã chọn: B rút gọn.** Python hôm nay, C ngày mai. Nếu bản C chưa chạy ổn thì dùng A để dự phòng cho buổi demo.

## Bản Python: `python/nilm_ref.py`

- **Chỉ dùng số nguyên**, chia nguyên làm tròn về 0 (`cdiv` như `dsp_ref.py`). Mục đích: dịch sang C từng dòng và so
  khớp từng bit qua file vector, giống `dsp_vectors.txt`.
- Đầu vào là chuỗi MeasFrame 50 khung/s, đọc từ CSV trong `data/raw/` hoặc trực tiếp từ UART.
  - Cứ 5 khung lấy trung bình 1 lần → 10 Hz: P (0,1 W), Q (0,1 var), h3 (mA).
  - Bỏ các khung không có cờ VALID.
- **Bộ phát hiện sự kiện:** máy trạng thái ỔN_ĐỊNH → QUÁ_ĐỘ → XÁC_NHẬN (docs/00 B3.2), cộng 2 điểm bổ sung lấy từ dữ
  liệu thật:
  1. **Cập nhật mức công suất của thiết bị vừa bật** khi nền trôi chậm trong khoảng 20 s sau sự kiện bật. Quạt cũ
     khởi động 33 W trong khoảng 12 s rồi xuống 26 W. Thiếu bước này thì sự kiện tắt không ghép được với sự kiện bật.
  2. **Chặn sự kiện giả của tải dao động** (sạc laptop đổi dòng sạc 12–36 W). Điều kiện chặn chọn theo dữ liệu (ΔP nhỏ
     kèm Δh3, ΔQ…). Người làm chọn, và ghi lý do vào sổ Ruling.
- **Đặc trưng của sự kiện bật:** ΔP, ΔQ, Δh3 (int16). Tỉ số khởi động thêm vào nếu đánh giá cho thấy cần.
  - Chuẩn hóa z-score bằng hệ số tính từ tập học, lưu dạng số nguyên.
  - Nếu z-score làm nhầm quạt số 1 với số 3 hoặc với sạc, người làm được đổi cách co giãn từng đặc trưng, nhưng phải
    ghi Ruling.
- **kNN:** k = 3, khoảng cách Euclid bình phương (int32).
  - Ngưỡng loại bỏ = 3 lần khoảng cách trung bình trong cùng lớp, tính trên tập học. Quá ngưỡng thì báo "không xác
    định".
- **Sự kiện tắt:** chỉ so với các thiết bị đang bật, theo mức công suất và Q hiện tại của chúng, rồi ghép cặp với sự
  kiện bật tương ứng.
- **Nhãn:** file `data/raw/2026-12-14/nhan.csv` gồm file, thời điểm, thiết bị, bật/tắt. Lập từ README dữ liệu và kiểm
  bằng mắt. Không lấy kết quả của chính bộ phát hiện làm nhãn.
- **Đánh giá:** lệnh `eval` in ra:
  - tỉ lệ phát hiện so với nhãn (khớp trong ±2 s) và số sự kiện giả;
  - độ đúng của kNN theo cách bỏ một ra: học trên các sự kiện bật còn lại;
  - độ đúng khi ghép sự kiện tắt;
  - ma trận nhầm lẫn của 5 thiết bị: bình đun, bàn ủi, quạt số 3, quạt số 1, sạc laptop.
  - Tiêu chí: **≥ 80 %**.
- **Vector cho C:** lệnh `--vectors` ghi đầu vào 10 Hz và các sự kiện, đặc trưng, nhãn kNN mong đợi.

## Bản C (ngày mai, kế hoạch riêng sau khi Python đạt)

Cập nhật 14/12/2026: bản C xong trên PC, nhánh `nilm-c`, kế hoạch `docs/superpowers/plans/2026-12-14-nilm-c.md`,
sổ `…-nilm-c-ledger.md`.
- Khớp từng bit với Python: 128 quyết định, 0 lệch.
- RAM 18.896 / 19.456 B, flash 55.872 / 61.440 B. Người dùng đã duyệt nâng giới hạn C4 và cho Debug dịch bằng `-Os`.
- Bộ đệm chụp mẫu vẫn giữ.
- Chưa thử trên mạch thật.

- Thêm lớp `App/nilm/` và task T_NILM (có sẵn trong docs/00 B3.3).
- Test so khớp từng bit với vector của Python.
- Tập học lưu ở trang flash riêng, không dùng chung trang với hiệu chuẩn.
- Lệnh CLI `learn <tên>`, `nilm`.
- OLED: dòng sự kiện, danh sách thiết bị đang bật.
- **RAM:** hiện 16.112/16.384 B theo giới hạn C4. Nếu phải nâng giới hạn C4 hoặc bỏ bộ đệm chụp mẫu thì **hỏi người
  dùng trước**.

## Giao cho người làm quyết định

- Các ngưỡng của máy trạng thái, độ dài cửa sổ, điều kiện chặn sự kiện giả: chỉnh theo kết quả `eval`, ghi Ruling.
- Cách co giãn đặc trưng nếu z-score không đủ tách các thiết bị.

## Cập nhật sau khi chạy dữ liệu thật (14/12/2026)

Bản Python đạt trên 128 nhãn (chi tiết, số liệu trước/sau: `docs/superpowers/plans/2026-12-14-nilm-ref-ledger.md`,
docs/00 B4.4 mục 6). Bản C phải có đủ các cơ chế đã thêm, vector `python/nilm_eval.py vectors` kiểm từng bit cả 5:

1. **Hiệu chỉnh Q theo tần số** trong bộ hạ mẫu: q += p·(f_cHz − 5000)·329 / 2²⁰ (f ngoài 48–52 Hz: bỏ qua). Lý do:
   Q của firmware lấy V trễ 16 mẫu, chỉ đúng 90° ở 50 Hz. Nếu sau này sửa ở DSP firmware thì bỏ bước này.
2. **Sự kiện theo P hoặc h3**: vào QUÁ_ĐỘ khi |Δh3| > 20 mA, thành sự kiện khi |Δh3| ≥ 25 mA (sạc laptop < 20 W).
   Thời điểm sự kiện = bước nhảy lớn nhất theo hướng sự kiện.
3. **kNN**: ngưỡng loại bỏ theo lớp = max(3 × TB trong lớp, ngưỡng chung). Chỉ láng giềng trong ngưỡng của lớp nó
   mới được bỏ phiếu.
4. **Tải nguồn xung** (Running.variable): dao động được gộp vào thiết bị đó. Sự kiện tắt chỉ nhận khi h3 về gần
   nền + các thiết bị còn lại.
5. **Mức nền** chỉ trôi chậm (≤ 5 W, ≤ 10 mA). Khi không còn thiết bị đã biết nào chạy, đặt lại bằng mức sau sự
   kiện.

Số nguyên trong C: tổng phương sai, tổng khoảng cách, tích hiệu chỉnh Q và khoảng cách z (khi độ lệch chuẩn nhỏ) phải
dùng int64. Ví dụ: (13850 − 4665)² × 63 ≈ 5,3·10⁹ đã vượt int32.
