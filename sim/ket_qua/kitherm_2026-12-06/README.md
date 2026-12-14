# Mô phỏng nhiệt mạch in bằng KiTherm (6/12/2026)

Mục đích: kiểm tra nhiệt độ của khối nguồn (L7805, cầu diode, tụ, biến áp) và các linh kiện lân cận trước khi làm
mạch. Đây là phần kiểm chứng cho docs/00 mục B7.4.

## 1. Cách chạy lại

Chạy trong `hardware/NILM_Board/`:

```
py scripts/thermal_cases.py --list
py scripts/thermal_cases.py all --run                 # 7 ca, khoảng 10 phút (GPU MX330)
& "$env:APPDATA\uv\tools\kitherm\Scripts\python.exe" scripts/thermal_parts.py dien_hinh xau_nhat xau_nhat_tan_nhom
```

- Công cụ: KiTherm 0.2.0, bộ giải SPARTA trên GPU (script ép `KT_SOLVER=own`, nên không dùng Elmer).
- Lưới: KiTherm tự chọn cỡ theo từng linh kiện (`per_part`), khoảng 110 nghìn nút.
  - Không bật `per_part` thì vùng quanh 2 biến áp bị chia mịn 0,3 mm. Lưới khi đó lên khoảng 600 nghìn nút, cần
    2,34 GiB bộ nhớ GPU, vượt 1,92 GiB của MX330.
- Kết quả đầy đủ (VTU, lưới) nằm ở `hardware/NILM_Board/thermal_sim/<ca>/`, khoảng 500 MB, không đưa vào hồ sơ nộp.
  Ca `thu_cai_dat` là ca thử ngày 5/12 trên board cũ, có thể xóa.

## 2. Giả định

| Mục | Giá trị | Ghi chú |
|---|---|---|
| Mạch in | FR-4 dày 1,6 mm, đồng 35 µm | File board không khai báo stack-up, KiTherm tự lấy 2 lớp đồng × 35 µm. Mạch thật 1 mặt; lớp F.Cu của mô hình chỉ có pad |
| Tản nhiệt ra môi trường | Đối lưu tự nhiên, h tự tính theo nhiệt độ từng mặt; bức xạ ε = 0,9 | Đồng hở lấy ε theo lớp phủ HASL. Mạch đặt nằm ngang |
| Ta | 35 °C (điển hình), 45 °C (xấu nhất) | Là nhiệt độ **không khí bên trong hộp**. KiTherm không tính phần không khí trong hộp nóng lên |
| L7805 (U1) | Khối 10 × 4,8 × 15 mm, k = 20 W/mK, áp sát mạch | TO-220 đứng. Thực tế thân cách mạch vài mm, chỉ nối qua chân |
| 1N4007 (D1–D4) | Khối 12,4 × 2,7 × 2,7 mm, k = 10 W/mK | |
| Biến áp T1, T2 | Khối 32 × 35 × 29 mm, k = 5 W/mK, chạm mạch qua 10 chân (cột 2 mm) | [Ước đoán]. Kết quả ở đây chạy với khối này và footprint cũ (2 hàng chân cách 25 mm). Sau đó, cùng ngày 6/12, ảnh shop cho thân 30 × 35 × 32 mm, 2 hàng cách 21 mm; `thermal_cases.py` đã đổi theo nhưng chưa chạy lại. Biến áp gần như không ảnh hưởng tới U1 nên kết luận giữ nguyên |
| Tản nhôm của U1 | h = 672 W/m²K trên mặt trên thân U1, ứng với θSA 30 + θCS 1 °C/W | [Ước đoán]. Tản thật kẹp vào mặt tab, không phải mặt trên |

### Công suất tỏa nhiệt

| Ca | U1 | D1–D4 (mỗi con) | T1 | T2 | Tổng |
|---|---|---|---|---|---|
| Điển hình: Vsec 10,5 V, 50 mA, Ta 35 °C | 0,402 W | 0,024 W | 0,30 W | 0,45 W | 1,25 W |
| Xấu nhất: Vsec 12,5 V, 100 mA, Ta 45 °C | 1,075 W | 0,049 W | 0,35 W | 0,90 W | 2,52 W |

- U1 và D1–D4: tính bằng `.claude/skills/kitherm-pcb-thermal/scripts/heat_sources.py`.
- T1, T2 [Ước đoán]:
  - tổn hao lõi khoảng 0,30 W ở 220 V và 0,35 W ở 242 V;
  - tổn hao đồng của T2 = I_rms² · 13,5 Ω, trong đó 13,5 Ω ≈ (11,7 − 9) V / 0,2 A là điện trở quy về thứ cấp, và
    I_rms ≈ 1,8–2 lần I_dc, nên ra 0,14 W ở 50 mA và 0,54 W ở 100 mA.
- Đo được tổn hao thật thì sửa `TRANSFORMER` trong `scripts/thermal_cases.py` rồi chạy lại.

## 3. Kết quả

Nhiệt độ tính bằng °C. Với nguồn nhiệt (U1, D, T) là nhiệt độ lớn nhất của thân. Với các linh kiện khác là nhiệt
độ lớn nhất / trung bình của mạch in dưới linh kiện (lấy bằng `thermal_parts.py`).

| Linh kiện | Điển hình, không tản | Xấu nhất, không tản | **Xấu nhất, có tản nhôm** | Mục tiêu |
|---|---|---|---|---|
| U1 L7805 (KiTherm) | 57,1 | 98,0 | **68,7** | ≤ 100 |
| U1 L7805 (tính tay) | 55,1 (θJA 50 °C/W) | 98,8 (θJA 50 °C/W) | 83,7 (θ 36 °C/W) | |
| D1–D4 1N4007 | 39,5–40,0 | 53,4–54,7 | **52,9–53,6** | ≤ 100 |
| C1 2200 µF | 41,1 / 39,6 | 58,3 / 54,4 | **52,5 / 51,0** | ≤ 60 |
| C2 100 µF (ngõ ra 7805) | 41,6 / 39,6 | 59,9 / 55,1 | **52,3 / 50,1** | ≤ 60 |
| C5, C6 100 nF gốm (sát U1) | 43,5 / 42,2 | 64,6 / 61,5 | **54,5 / 53,1** | tụ gốm X7R chịu 125 °C |
| T1 (đo áp) | 38,7 | 49,2 | **49,2** | ≤ 90 [Ước đoán] |
| T2 (nguồn) | 40,5 | 54,9 | **54,9** | ≤ 90 [Ước đoán] |
| Blue Pill (U2) | 38,7 / 35,8 | 53,0 / 46,5 | **49,1 / 45,8** | ≤ 50 |
| Pin CR2032 (BT1) | 36,3 / 35,4 | 46,6 / 45,5 | **46,5 / 45,5** | ≤ 60 |
| Mạch in FR-4, điểm nóng nhất | 55,6 | 94,2 | **68,2** | ≤ 90 |

Đọc kết quả:

1. **Phải có tản nhôm cho L7805.** [Chắc chắn] Ở ca xấu nhất mà không có tản:
   - U1 sát giới hạn 100 °C;
   - mạch in dưới U1 vượt 90 °C;
   - C2 chạm 60 °C;
   - Blue Pill vượt 50 °C.

   Có tản nhôm thì mọi mục đều đạt.
2. **Ca có tản nhôm, KiTherm thấp hơn tính tay 15 °C.** Tính tay coi toàn bộ nhiệt đi qua tản nhôm. Trong mô hình,
   23 % nhiệt của U1 đi xuống mạch in và 16 % thoát qua mặt bên thân. [Có khả năng cao] Nhiệt độ thật của U1
   nằm trong khoảng 69–84 °C.
3. **Hai ca không tản, KiTherm khớp tính tay:** lệch +10 % và −1,5 % độ tăng nhiệt. Rth của U1 tính được là
   49–55 °C/W, gần θJA 50 °C/W trong datasheet ST.
4. **Biến áp nóng ít và gần như không ảnh hưởng khối nguồn.** T2 chỉ tăng khoảng 10 °C ở ca xấu nhất. Hai biến áp
   nằm ở vùng 220 V bên trái, xa U1, và vùng đó không đổ đồng. Khi thêm biến áp vào mô hình, U1 không đổi, D1–D4
   tăng 0,3–0,5 °C. Nếu tổn hao thật gấp đôi số ước tính thì T2 cũng chỉ lên khoảng 65 °C [Ước đoán].

## 4. Kiểm tra độ tin cậy của mô hình

| Kiểm tra | So sánh | Kết quả |
|---|---|---|
| Lưới | Lưới cũ (fine 0,3 mm quanh mọi nguồn, 122 nghìn nút) và lưới `per_part` (104 nghìn nút), cùng ca chưa có biến áp | U1 lệch 0,2–0,6 °C, D1–D4 lệch dưới 0,3 °C |
| Bức xạ | Ca điển hình chưa có biến áp, có và không có ε = 0,9 | U1 64,8 → 57,1 °C. Bức xạ mang 54–55 % nhiệt khi không có tản, nên không được bỏ |
| Biến áp | Ca xấu nhất có tản nhôm, có và không có T1, T2 | U1 68,7 → 68,7 °C, D1–D4 +0,3–0,5 °C |
| Cân bằng năng lượng | Công suất vào so với nhiệt thoát ra, mọi ca | Lệch dưới 0,001 % |

Bài học: cấu hình thử ngày 5/12 thiếu `emissivity`, nên U1 ra 65 °C thay vì 57 °C. Từ nay mọi biên đối lưu tự
nhiên phải có `"emissivity": 0.9`. Script `thermal_cases.py` đã đặt sẵn giá trị này.

## 5. Giới hạn

- KiTherm chỉ giải trạng thái xác lập. Không có quá độ, không mô phỏng được dòng khởi động.
- Công suất của T1, T2 và θSA của tản nhôm là ước tính.
- Không khí trong hộp được coi như giữ nguyên nhiệt độ Ta. Với hộp nhựa kín, cần đo nhiệt độ trong hộp khi chạy
  thật để chọn lại Ta.
- Mô hình có pad F.Cu và lỗ mạ, mạch ủi 1 mặt thì không có. U1 áp sát mạch. [Có khả năng cao] Hai chỗ này ảnh hưởng
  nhỏ: nhiệt trở chân TO-220 chỉ khoảng 6–10 °C/W, trong khi đường tản qua mạch in khoảng 90 °C/W.
- Board mô phỏng là file đã lưu lúc 21:30 ngày 5/12/2026.

## 6. Việc còn lại: đo thật để kiểm chứng

- Cho mạch chạy 30–60 phút ở tải lớn nhất, có đóng hộp.
- Đo bằng nhiệt kế đầu dò: vỏ L7805 (sát tab), C1, thân T2, và không khí trong hộp.
- Đưa Ta đo được vào `thermal_cases.py`, chạy lại, rồi so.
- Tổn hao biến áp có thể đo bằng PZEM-004T: đặt PZEM ở phía sơ cấp T2, đọc P lúc không tải và lúc có tải. Độ phân
  giải 0,1 W nên số đọc chỉ gần đúng [Có khả năng cao].

## 7. File trong thư mục này

| File | Nội dung |
|---|---|
| `01_dien_hinh_*.png` | Ca điển hình: bảng tóm tắt, bản đồ nhiệt mặt trên, mặt dưới |
| `02_xau_nhat_*.png` | Ca xấu nhất, không tản |
| `03_xau_nhat_tan_nhom_*.png`, `03_xau_nhat_tan_nhom_report.pdf` | Ca xấu nhất có tản nhôm (ca dùng để thiết kế) |
