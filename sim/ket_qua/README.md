# Kết quả mô phỏng

Thư mục lưu kết quả mô phỏng phần analog của mạch NILM. Hướng dẫn cách vẽ và số kỳ vọng ở
`docs/03_HuongDan_MoPhong_Proteus.md`.

| Công cụ | Kết quả nằm ở | Trạng thái |
|---|---|---|
| ngspice (KiCad 10) | `sim/ngspice/ket_qua.json`, chạy lại bằng `python sim/ngspice/run_ngspice.py` | 16/16 phép thử, 5/12/2026 |
| KiCad Simulator | 3 project ở `sim/kicad/` (01_KenhAp, 02_KhoiNguon, 03_KenhDong) | ERC 0/0, khớp ngspice, 5/12/2026 |
| Proteus 8.15 | `proteus_2026-12-06/` (ảnh chụp màn hình) | Xem bên dưới |
| KiTherm 0.2.0 (nhiệt mạch in) | `kitherm_2026-12-06/` (README, bản đồ nhiệt, báo cáo PDF) | 7 ca, 6/12/2026. Có tản nhôm thì mọi linh kiện đạt; không tản thì ca xấu nhất không đạt |

---

## Proteus 8.15 (5–6/12/2026)

File mạch: `NILM.pdsprj`. Nhóm lưu ở thư mục gốc dự án; nên Save As vào `sim/proteus/`.
Bản lưu lúc 23:38 ngày 5/12 chưa có kênh dòng. Phải bấm Save trong Proteus thì file mới có phần đó.

### Thư mục con

| Thư mục | Nội dung |
|---|---|
| `dat/` | Ảnh kết quả đã đạt, dùng cho báo cáo |
| `loi_va_cach_sua/` | Các lỗi gặp khi vẽ, theo thứ tự thời gian (L01 → L13) |
| `thiet_lap/` | Hộp thoại thiết lập: biến áp, nguồn sin, Blue Pill, power rail, thêm đường đồ thị |
| `ban_ve_cu/` | Bản vẽ đầu tiên, trước khi sửa |

### Kết quả đạt

Thông số mô hình: lưới VSINE 311 V đỉnh (220 V RMS), 50 Hz.
Biến áp TRAN-2P2S: LP 50 H, LS 0,125 H, M 0,999, RP 1 kΩ, RS 5 Ω.

| Ảnh | Phép thử | Kết quả Proteus | Kỳ vọng (docs/03) | Đạt |
|---|---|---|---|---|
| `dat/01` | Thứ cấp T1 (không tải) | 11,0 V RMS | 10,96 V | ✓ |
| `dat/01` | Thứ cấp T2 (tải 100 mA) | 9,94 V RMS | 9–10 V [Ước đoán] | ✓ |
| `dat/01` | VRAW trung bình | 10,8 V DC | 10,75–11,05 V | ✓ |
| `dat/01` | +5V | 5,00 V | 5,0 V | ✓ |
| `dat/01` | Cầu chì 0,2 A | Không đứt | Không đứt | ✓ |
| `dat/03` | ADC_V | khoảng 0,5–2,55 V | 0,54–2,48 V | ✓ |
| `dat/03b` | ADC_I, 10 A (ISINE `7.07m`, đã bỏ R10) | khoảng 0,38–2,92 V, cùng pha ADC_V | 0,378–2,922 V | ✓ |
| `dat/03` | ADC_I, 10 A (bản còn R10: ISINE `14.14m`, burden 90 Ω) | khoảng 0,37–2,93 V | 0,378–2,922 V | ✓ tương đương |
| `dat/04` | ADC_I, 20 W | gần như phẳng ở 1,65 V | 1,639–1,661 V | ✓ |
| `dat/05` | ADC_I, quá tải 100 A | bị kẹp ở khoảng 3,95 / −0,63 V | 3,91 / −0,61 V | ✓ |
| `dat/05` | VMID_I khi quá tải | dao động khoảng ±30 mV | — | Chấp nhận: dòng qua diode kẹp chạy về qua C8 |
| `dat/06` | ADC_V, lưới 198 V (VSINE 280) | khoảng 0,62–2,40 V | 0,64–2,38 V (tỉ lệ theo 280/311) | ✓ |
| `dat/06` | ADC_I, ISINE `7.07m` trên burden 90 Ω (bản còn R10, tương đương 5 A) | khoảng 1,02–2,28 V, không đổi theo lưới | 1,65 ± 0,64 V | ✓ |

Đọc số bằng mắt trên đồ thị, sai số khoảng ±0,03 V.

Ảnh `dat/01` cho thấy lý do dùng 2 biến áp. Cùng loại, cùng lưới, nhưng T1 chạy không tải vẫn ra 11,0 V,
còn T2 nuôi mạch thì tụt xuống 9,94 V và sóng bị méo.

### Ghi chú: R10 trong kênh dòng (đã xử lý 6/12/2026)

Một thời gian bản vẽ Proteus có thêm **R10 180 Ω song song với I1 và R6**, làm burden chỉ còn 90 Ω.
Mạch thật chỉ có R3 180 Ω.
- Đó là lý do ADC_I chỉ bằng nửa biên độ. Lúc đầu đã đoán nhầm là do ISINE hiểu Amplitude là đỉnh-đỉnh.
- Đã bỏ R10, đặt ISINE `7.07m`: ADC_I ra 0,38–2,92 V (`dat/03b`). **ISINE hiểu Amplitude là giá trị đỉnh**, giống VSINE.
- Các ảnh chụp lúc còn R10 (`dat/03`, `04`, `05`, `06`, `09`, `11`) có ISINE nhân đôi. Điện áp ở ADC_I vẫn đúng như mạch
  thật (dòng gấp đôi, burden còn một nửa), nên kết quả vẫn dùng được. Chỉ dòng qua R6 là khác.
- Từ nay dùng giá trị gốc: 10 A = `7.07m`, 20 W = `61.5u`, 100 A = `70.7m`, CT tỉ số 1800 ở 10 A = `7.86m`.

### Danh sách kiểm tra

Thiết lập mặc định (khi bảng không ghi khác):
- SIM_AC = `311` (220 V).
- ISINE = `7.07m` (10 A, giá trị đỉnh). Bản vẽ không có R10.
- Tải 7805 (R5) = 50 Ω (100 mA).
- Biến áp như trên.
- Thử xong một dòng thì trả thiết lập về mặc định.

Cửa sổ đọc số:
- Kênh đo: đồ thị Start 2.9, Stop 3 (chờ tụ VMID nạp đầy).
- Khối nguồn: đồ thị Start 0.5, Stop 0.6.

Mức ưu tiên: **Cao** = cần trước Mốc 1 (8/12); TB = nên làm; Thấp = minh họa cho báo cáo.

**Kênh áp (ADC_V)**

| # | Ưu tiên | Thiết lập | Đo | Kỳ vọng | Đạt | Ảnh lưu |
|---|---|---|---|---|---|---|
| V1 | Cao | Mặc định | ADC_V, VMID_V | 0,54–2,48 V; VMID_V 1,608 V | ✓ | `dat/03` |
| V2 | Cao | SIM_AC `280` (198 V) | ADC_V | 0,64–2,38 V | ✓ | `dat/06` |
| V3 | Cao | SIM_AC `342` (242 V) | ADC_V | 0,44–2,57 V, không chạm 0 hay 3,3 V | ✓ khoảng 0,43–2,59 V | `dat/07` |
| V4 | TB | TR1 LS `0.2025H` (thứ cấp 14 V không tải) | ADC_V | 0,275–2,74 V | ✓ khoảng 0,27–2,75 V | `dat/08` |
| V5 | Thấp | Đổi các ký hiệu +3V3 thành `+0V` (lúc vừa cấp điện) | ADC_V, dòng qua D5/D6 | Bị kẹp trong ±0,46 V; dòng diode khoảng 46 µA | ✓ kẹp khoảng ±0,52 V (mô hình 1N4148 của Proteus sụt áp khác ngspice) | `dat/09` |

**Kênh dòng (ADC_I)**

| # | Ưu tiên | Thiết lập | Đo | Kỳ vọng | Đạt | Ảnh lưu |
|---|---|---|---|---|---|---|
| I1 | Cao | ISINE `7.07m` (10 A) | ADC_I, VMID_I | 0,378–2,922 V, cùng pha ADC_V; VMID_I 1,65 V | ✓ khoảng 0,38–2,92 V | `dat/03b` |
| I2 | TB | ISINE `61.5u` (20 W) | Đường `ADC_I − VMID_I` (Expression `P1-P2`) | ±11 mV | ✓ sin ±11 mV (đọc khoảng ±11,0 mV). Trace mang tên VMID_I và ngược dấu, nhiều khả năng do gán P1 = VMID_I, P2 = ADC_I; không ảnh hưởng biên độ | `dat/04b_20W-phong-to` |
| I3 | Cao | ISINE `70.7m` (100 A) | ADC_I | Bị kẹp ở 3,91 / −0,61 V | ✓ khoảng 3,95 / −0,63 V (chụp lúc còn R10, ISINE `141.4m`); chụp lại 6/12 sau khi bỏ R10, ISINE `70.7m`: khoảng 3,97 / −0,65 V, VMID_I giữ 1,65 V | `dat/05`, `dat/10a` |
| I4 | Cao | ISINE `70.7m`; đầu đo áp BURDEN ở nút trên (ISINE–R6–R9), trace Expression `(BURDEN-ADC_I)/10000` | Dòng đỉnh qua diode | Khoảng 1,03 mA, phải < 5 mA | ✓ đỉnh khoảng +1,02 / −1,02 mA (dương là D7, âm là D8), khớp 1,04 mA tính tay; đoạn phẳng ngắn quanh 0 là lúc ADC_I chưa bị kẹp. Lần đặt nhầm đầu đo lên dây VMID_I ra sóng vuông ±230 µA | `dat/10a` (mức kẹp), `dat/10b_dong-diode-D7-D8_100A_1.03mA` |
| I5 | Thấp | ISINE `7.86m` (10 A, CT tỉ số 1800 như Thegioiic ghi) | ADC_I | 0,237–3,063 V, vẫn trong 0–3,3 V | ✓ khoảng 0,24–3,06 V (chụp lúc còn R10, ISINE `15.72m`) | `dat/11` |

**Khối nguồn**

| # | Ưu tiên | Thiết lập | Đo | Kỳ vọng | Đạt | Ảnh lưu |
|---|---|---|---|---|---|---|
| N1 | Cao | Mặc định | VRAW lớn nhất / nhỏ nhất, gợn, +5V | 11,05 / 10,75 V; gợn 0,30 V; +5V 5,00 V | ✓ khoảng 11,0 / 10,7 V; gợn khoảng 0,3 V, chu kỳ 10 ms; +5V phẳng 5,00 V | `dat/12_nguon-220V-100mA` |
| N2 | TB | R5 = 100 Ω (50 mA) | Như N1 | 12,07 / 11,90 V; gợn 0,17 V | ✓ khoảng 12,0 / 11,85 V, gợn khoảng 0,15 V; +5V 5,00 V | `dat/13_nguon-220V-50mA` |
| N3 | Cao | SIM_AC `280` (198 V) | Như N1 | 9,61 / 9,32 V (≥ 9,3 V); gợn 0,29 V; +5V 5,00 V | ✓ VRAW khoảng 9,58 / 9,32 V, gợn khoảng 0,27 V; +5V trùng vạch lưới 5,00 trên ảnh, chưa đọc tách riêng | `dat/14_nguon-198V` |
| N4 | TB | SIM_AC `342` (242 V) | Như N1 | 12,50 / 12,19 V; gợn 0,30 V | ✓ khoảng 12,5 / 12,2 V, gợn khoảng 0,3 V; +5V 5,00 V | `dat/15_nguon-242V` |
| N5 | TB | Mặc định, đầu đo CURRENT trên dây vào D3 | Dòng đỉnh qua D3 | Khoảng 0,39 A (1N4007 chịu 1 A) | ✓ xung dương đỉnh khoảng 0,39 A (ảnh 16a: cùng kết quả nhưng mũi tên ngược nên xung âm), mỗi 20 ms, rộng khoảng 4 ms tính ở chân xung. Lần đầu đặt đầu đo trên dây cụt và bấm Play thay vì Space nên đồ thị trống | `dat/16_dong-diode-cau` |
| N6 | Cao | VSWITCH S1 (VT 2.5, VH 0.5) đặt giữa ngõ ra (+) cầu diode và C1, điều khiển bằng VPULSE V1 (5 V → 0 V lúc 0,5 s, qua nhãn CRTL); vẽ đồ thị 0,45–0,65 s | Thời gian từ lúc cắt tới lúc +5V < 4,75 V | 85–90 ms | ✓ Lần 2 (R 1 Ω nối tiếp): VRAW trước khi cắt khoảng 10,3–10,6 V, xả khoảng 46 V/s; +5V bắt đầu tụt ở khoảng 0,583 s (VRAW khoảng 6,6 V), xuống dưới 4,75 V ở khoảng 0,588–0,59 s, tức giữ nguồn khoảng **88–90 ms**. Lần 1 (R 10 Ω, 17a) chỉ khoảng 48 ms vì VRAW thấp | `dat/17_giu-nguon-220V-100mA`, `dat/17a`; mạch Proteus: `sim/proteus/NILM_N6_giu-nguon_tu-autosave-0311.pdsprj` |
| N7 | TB | Như N6, SIM_AC `280` | Như N6 | 54–60 ms (≥ 44 ms ghi trong docs/00) | ✓ VRAW trước khi cắt khoảng 9,0–9,3 V; +5V bắt đầu tụt khoảng 0,551 s, dưới 4,75 V khoảng 0,556–0,558 s, tức khoảng **56–58 ms** | `dat/18_giu-nguon-198V` |
| N8 | Thấp | Như N6, R5 = 100 Ω | Như N6 | 207–213 ms | ✓ (lệch nhẹ) VRAW trước khi cắt khoảng 11,8–12,0 V, xả khoảng 27 V/s; +5V bắt đầu tụt khoảng 0,71 s (VRAW khoảng 6,2 V; mô hình 7805 ở 50 mA chỉ cần chênh khoảng 1,2 V), dưới 4,75 V khoảng 0,715–0,72 s, tức khoảng **215–220 ms**, cao hơn kỳ vọng vài % | `dat/19_giu-nguon-50mA` |
| N9 | Thấp | **Chỉ trong mô phỏng:** thêm dây AC2 xuống GND | Dòng đỉnh D3, dòng thứ cấp và sơ cấp T2, +5V | D3 2,13 A; thứ cấp 1,10 A RMS; sơ cấp 48 mA (cầu chì không đứt); +5V vẫn 5 V | ✓ D3 nửa sin đỉnh khoảng 2,13 A suốt nửa chu kỳ (D3 nối tắt thứ cấp); SEC −2,13 A nửa chu kỳ âm + xung khoảng 0,6 A nạp C1 qua D1 (chỉnh lưu nửa sóng), quy ra khoảng 1,08–1,10 A RMS, gấp khoảng 5,5 lần định mức 200 mA của biến áp; +5V nằm ở mép trên trục phải (5,00 V). PRI (ảnh 20b): đỉnh −80 / +62 mA, quy ra khoảng 47 mA RMS, khớp 48 mA; cầu chì 0,2 A không đứt. Kết luận: lỗi này làm biến áp quá tải 5,5 lần mà cầu chì không bảo vệ được, +5V vẫn bình thường | `dat/20_loi-AC2-GND`, `dat/20b_loi-AC2-GND_dong-so-cap` |

Ý của N9: cầu chì không cứu được lỗi đi dây này, và nhìn bên ngoài không thấy lỗi. Phải đo bằng đồng hồ trước khi cắm điện.

**Lệch pha giữa 2 kênh (minh họa PHASECAL)**

| # | Ưu tiên | Thiết lập | Đo | Kỳ vọng | Đạt | Ảnh lưu |
|---|---|---|---|---|---|---|
| P1 | Thấp | NUMSTEPS `1000` (bản 8.15 không có ô TMAX), đồ thị 0,21975–0,22015 s; 4 trace: lưới `(L-N)/311`, thứ cấp T1 `SEC/15.5`, `ADC_V-0.9375*VMID_V`, `ADC_I-VMID_I` | Khoảng cách 2 lần cắt mức giữa của ADC_V và ADC_I | **Sửa 6/12:** 18 µs (0,34°) chỉ là phần do 2 bộ lọc RC, ngspice đo kênh áp so với thứ cấp T1. Đo cả chuỗi so với lưới thì T1 (mô hình RP 1k, LP 50H) làm áp thứ cấp sớm pha 3,64°, nên ADC_V qua 0 **sớm hơn** ADC_I khoảng 3,31° (khoảng 184 µs): ADC_V khoảng 0,219918 s, ADC_I khoảng 0,220102 s. Phần lệch do biến áp này là thứ PHASECAL phải bù | ✓ Ảnh 21 (đọc từ ảnh, sai số khoảng ±5 µs): thứ cấp T1 0,219798 (sớm 202 µs = 3,6°), lưới 0,220000, ADC_V 0,219912, ADC_I 0,220100. Phần do bộ lọc: (ADC_V − T1) 114 µs, (ADC_I − lưới) 100 µs, chênh khoảng 14 µs ≈ 0,25° (ngspice 18,6 µs = 0,34°). Cả chuỗi: ADC_V sớm hơn ADC_I 188 µs ≈ 3,4° (ngspice 184 µs = 3,31°) | `dat/21_lech-pha`, `dat/21a`, `dat/21b` |
| P2 | Thấp | Như P1, C5 (tụ lọc kênh áp) = `11nF`, C7 = `9nF` | Như P1 | Phần do bộ lọc khoảng 0,72° (gấp đôi P1). Đo cả chuỗi thì ADC_V sớm hơn ADC_I khoảng 2,92° (khoảng 162 µs), tức P2 lệch khác P1 khoảng 22 µs. Đây là lý do chọn tụ film ±5 % | ✓ Ảnh 22 (sai số khoảng ±5 µs): ADC_V 0,219924 (trễ hơn P1 10 µs), ADC_I 0,220093 (sớm hơn P1 7 µs). Phần do bộ lọc khoảng 31 µs ≈ 0,56° (ngspice 0,72°, lý thuyết RC 0,61°), tăng khoảng 17 µs so với P1. Cả chuỗi 169 µs (ngspice 162) | `dat/22_lech-pha-tu-lech` |

### Lỗi đã gặp và cách sửa

| Ảnh | Hiện tượng | Nguyên nhân | Cách sửa |
|---|---|---|---|
| L01 | "Timestep too small", lỗi ở nút của AC VOLTMETER | Đồng hồ AC mắc vào phần mạch thả nổi | Bỏ đồng hồ, dùng đầu đo + đồ thị; thêm SIM_RN 100M từ N xuống GND |
| L02 | Đứt cầu chì | Lưới đưa vào nhầm cuộn LS của TR1 | Lưới vào cuộn LP (bên trái ký hiệu) |
| L03 | Đứt cầu chì dù đã lật | TRAN-2P2S để thông số mặc định LP = LS = 1 H, RP = RS = 1 mΩ: dòng từ hóa khoảng 1 A | Đặt LP 50H, LS 0.125H, M 0.999, RP 1k, RS 5 |
| L04 | Hai đầu thứ cấp T1 dao động ngược nhau | Thứ cấp T1 thả nổi, không có điểm mốc | Nối một đầu thứ cấp T1 xuống GND (đúng thiết kế) |
| L05 | TR2 chỉ ra 6,45 V | Điểm giữa D2–D4 (AC2) nối xuống GND: cầu chỉ còn chỉnh lưu nửa chu kỳ | Thứ cấp T2 không chạm GND |
| L06 | TR2 ra 11 V như T1 | 7805 chưa có tải | Thêm điện trở 50 Ω ở +5V (100 mA) |
| L07 | "No power supply specified for net VDDA / VSSA" | Mô hình STM32 có chân nguồn ADC ẩn | Design → Configure Power Rails: VDDA vào +3V3, VSSA vào GND |
| L08 | "Program file is not specified" | Mô hình STM32 cần firmware | Tick "Exclude from Simulation" cho tới khi có file .elf |
| L09 | ADC_I, VMID_I không hiện trên đồ thị | Đặt nhầm đầu đo CURRENT (nhãn `I=`) | Dùng đầu đo VOLTAGE (nhãn `V=`) |
| L10, L11 | ADC_I ngược pha 180° với ADC_V | ISINE mắc ngược chiều (ngoài đời: kẹp CT ngược hoặc đảo dây J2) | Xoay I1 180° |
| L10, L12, L13 | ADC_I chỉ bằng nửa biên độ | Có thêm **R10 180 Ω song song R6**, burden còn 90 Ω. Lúc đầu đoán nhầm là ISINE hiểu Amplitude là đỉnh-đỉnh | Xoá R10. ISINE hiểu Amplitude là giá trị đỉnh (`dat/03b`) |
| L14 | Dòng "qua D7" chỉ 1 nA | Đầu đo CURRENT đặt trên dây ADC_I (đi vào chân ADC), không phải nhánh D7; ISINE đang ở mức bình thường | Đặt đầu đo trên đoạn dây dọc giữa D7 và nút ADC_I; chạy với dòng quá tải 100 A |
| L15 | ADC_I phẳng 0 V, VMID_I tụt còn khoảng 1,1 V và gợn 50 Hz | Đầu đo CURRENT đặt trên một đoạn dây cụt (một đầu để hở) nối vào nút ADC_I; bỏ đầu đo và đoạn dây đó thì mạch chạy đúng ngay. 1,1 V khớp với tính toán khi nút ADC_I bị kéo về GND: 1,65 × 10,18k / 15,18k = 1,107 V | Không đặt đầu đo dòng trên dây cụt; đo dòng diode bằng 2 đầu đo áp: `(P1-P2)/10000` trên trục phải |
| L16 | Proteus treo khi chạy N6 | VSWITCH đặt trên dây L (phía 220 V), cắt lúc 0,5 s đúng lúc dòng từ hóa của 2 cuộn sơ cấp 50 H lớn nhất; MOV phải kẹp xung, bộ giải chia bước cực nhỏ | Tắt PROSPICE.EXE trong Task Manager; dời S1 xuống giữa cầu diode và C1 |
| L17 | Timestep too small lúc 3,5 ms, trouble with node #00000 | Dòng nạp C1 rỗng lúc khởi động đi qua VSWITCH (RON 0.1 / ROFF 100M) | Thêm R nối tiếp trước S1; dùng 1 Ω (10 Ω làm VRAW tụt còn 8,6 V) |
| L18 | Ở P1, ADC_V qua 0 muộn hơn kỳ vọng khoảng 300 µs | Trace `ADC_V − VMID_V` sai mức một chiều: thứ cấp T1 nối GND nên ADC_V một chiều = VMID_V × 180k/192k = 1,5075 V, thấp hơn VMID_V (1,608 V) khoảng 100 mV; chia cho độ dốc 0,307 mV/µs thì lệch khoảng 327 µs. Lỗi do Claude hướng dẫn | Dùng Expression `P1-0.9375*P2` (P1 = ADC_V, P2 = VMID_V). Kênh dòng không bị vì ADC_I một chiều đúng bằng VMID_I |

Lưu ý khi nhập giá trị trong Proteus: `m` là mili, `M` là mega.
