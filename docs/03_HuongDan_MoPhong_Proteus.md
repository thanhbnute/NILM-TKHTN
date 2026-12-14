# Hướng dẫn mô phỏng mạch NILM trên Proteus 8.15

Cập nhật 6/12/2026. Dành cho cả nhóm khi vẽ lại mạch trong Proteus để kiểm chứng phần analog.

**Đã chạy xong (5–6/12/2026):** cả 21 phép thử đều đạt và khớp ngspice. Mạch vẽ chung trong một file `NILM.pdsprj`
ở thư mục gốc. Bảng kết quả, ảnh chụp và 18 lỗi đã gặp ở `sim/ket_qua/README.md`. Các lỗi đó tóm tắt ở mục 0b.

## Mục đích và phạm vi

- Mô phỏng **phần analog**: kênh đo áp, khối nguồn, kênh đo dòng. Mỗi phần là một file Proteus riêng, không có MCU.
- Không mô phỏng firmware (FreeRTOS, DMA, ADC kép) trong Proteus. Firmware thử trên Blue Pill thật.
  - Lý do: mô hình STM32 của Proteus chạy rất chậm ở 72 MHz [Có khả năng cao].
  - Tài liệu của Proteus không nói ADC kép, DMA vòng hay TIM3 kích ADC có được mô phỏng đúng không [Ước đoán].
- **Bản gốc của mạch là schematic KiCad** (`hardware/NILM_Board/`). Proteus chỉ dùng để kiểm chứng.
  - Giá trị linh kiện, tên net và chiều diode trong file này lấy theo KiCad.
  - Sửa mạch thì sửa trong KiCad trước.
- Kết quả mong đợi ở các bảng dưới đây **chạy bằng ngspice** (bộ mô phỏng có sẵn trong KiCad 10) ngày 5/12/2026, với
  **thông số mẫu ở mục 2**. Nếu đổi thông số biến áp thì con số đổi theo. Cách chạy lại ở mục 9.
- **Muốn chạy ngay, không phải vẽ:** 3 project mô phỏng KiCad đã có sẵn ở `sim/kicad/`, mở bằng KiCad 10 → Inspect →
  Simulator (mục 10). Proteus chỉ cần khi nhóm muốn tự vẽ lại để đối chiếu.

Proteus 8.15 đã cài ở `E:\Program Files (x86)\Labcenter Electronics\Proteus 8 Professional\`.
Lưu các file mô phỏng vào thư mục `sim/proteus/` của dự án:

| File | Nội dung |
|---|---|
| `01_KenhAp.pdsprj` | T1, phân áp, VMID_V, lọc, diode kẹp |
| `02_KhoiNguon.pdsprj` | Cầu chì, T2, cầu diode, tụ lọc, 7805, tải |
| `03_KenhDong.pdsprj` | Nguồn dòng thay CT, burden, lọc, VMID_I, diode kẹp |
| `04_MCU_OLED.pdsprj` | (tùy chọn) Blue Pill, OLED, 2 nút |

## 0. Thao tác Proteus cần dùng

- **Tạo project:** File → New Project. Chọn tạo schematic theo mẫu DEFAULT, không tạo PCB, không tạo firmware.
- **Lấy linh kiện:** Component Mode, bấm `P` (Pick Devices), gõ từ khóa ở bảng mục 1.
- **GND:** Terminal Mode → GROUND.
- **Đặt tên net:** dùng nhãn dây (Wire Label). Đặt **đúng tên net của KiCad**: `V_SEC`, `ADC_V`, `VMID_V`, `AC1`,
  `AC2`, `VRAW`, `+5V`, `CT_P`, `ADC_I`, `VMID_I`. Nhờ vậy dễ so với KiCad và tài liệu.
- **Đầu đo:** Probe Mode → Voltage probe, Current probe (mũi tên chỉ chiều dòng).
- **Đồ thị chính xác:** Graph Mode → ANALOGUE.
  - Kéo một khung, rồi Graph → Add Traces để thêm đầu đo.
  - Graph → Edit Graph để đặt thời gian bắt đầu và kết thúc.
  - Bấm phím `Space` để chạy mô phỏng đồ thị. Dùng con trỏ trên đồ thị để đọc giá trị và khoảng thời gian.
- **Chạy tương tác** (nút Play góc dưới trái): dùng cùng Virtual Instruments (OSCILLOSCOPE, AC/DC VOLTMETER,
  AC/DC AMMETER). Cách này nhanh để nhìn, nhưng kém chính xác hơn đồ thị.
- Nếu đường cong bị gãy khúc, giảm bước thời gian tối đa. Proteus 8.15 **không có ô `TMAX`**: vào chuột phải đồ thị →
  Edit Properties → SPICE Option → tab Transient, tăng `NUMSTEPS` (mặc định 50). Bước lớn nhất xấp xỉ độ dài cửa sổ
  đồ thị chia `NUMSTEPS` [Có khả năng cao]. Dùng xong trả về 50, vì thiết lập này áp dụng cho cả project.
- Đại lượng nhỏ (mV, mA) vẽ trên **đồ thị riêng**, hoặc đặt trace đó sang trục phải (Axis = Right). Vẽ chung với tín
  hiệu vài vôn thì nó bị dẹt thành đường thẳng.
- **Đồ thị chỉ chạy bằng phím Space** (hoặc chuột phải → Simulate Graph). Nút Play chỉ chạy tương tác; khi đó đồ thị
  vẫn giữ kết quả cũ. Dấu hiệu: đồng hồ hiện số là đang chạy tương tác, hiện "-88.8" là vừa chạy đồ thị.
- Trace kiểu **Expression** dùng tên P1…P4 cho các đầu đo đã gán, ví dụ `P1-P2` hay `(P1-P2)/10000`.

**Linh kiện chỉ có trong mô phỏng** đặt tên bắt đầu bằng `SIM_`, để không lẫn với linh kiện thật:

| Tên | Linh kiện Proteus | Thay cho | Ghi chú |
|---|---|---|---|
| `SIM_AC` | `VSINE` (hoặc `ALTERNATOR`) | Lưới 220 V | Biên độ là **giá trị đỉnh**: 311 V (220 V), 280 V (198 V), 342 V (242 V). Tần số 50 Hz |
| `SIM_RN` | `RES` 100 MΩ | — | Nối N xuống GND. Chỉ để phần mềm tính được, vì SPICE cần mọi nút có đường về GND. **Ngoài đời không có** |
| `SIM_3V3` | Generator Mode → DC, 3,3 V | LDO 3,3 V của Blue Pill | |
| `SIM_CT` | `ISINE` | Biến dòng SCT-013-000 | Nguồn dòng hình sin, biên độ là giá trị đỉnh |
| `SIM_LOAD` | `RES` | Blue Pill + OLED + PZEM | 100 Ω ≈ 50 mA, 50 Ω ≈ 100 mA trên +5 V |
| `SIM_SW` | `VSWITCH` + nguồn `VPULSE` | — | Cắt nguồn nạp tụ C1 để đo thời gian giữ nguồn (mục 4, phép thử 2). `SW-SPST` không dùng được: nó chỉ bấm được khi chạy tương tác, đồ thị không đo được |

## 0b. Lỗi đã gặp khi chạy Proteus 8.15 (5–6/12/2026)

Bảng đầy đủ kèm ảnh ở `sim/ket_qua/README.md` (L01–L18). Dưới đây gom theo chỗ dễ sai.

**Nguồn lưới và biến áp**

| Hiện tượng | Nguyên nhân | Cách sửa |
|---|---|---|
| "Timestep too small" ở nút của đồng hồ AC | Phía 220 V thả nổi, SPICE không có đường về GND | Thêm `SIM_RN` 100 MΩ từ N xuống GND |
| Cầu chì đứt ngay | `TRAN-2P2S` để mặc định LP = LS = 1 H, RP = RS = 1 mΩ, nên dòng từ hóa khoảng 1 A. Hoặc lưới đưa nhầm vào cuộn thứ cấp | Nhập thông số mục 2 (LP 50H, LS 0.125H, M 0.999, RP 1k, RS 5). Lưới vào cuộn LP, bên trái ký hiệu |
| Hai đầu thứ cấp T1 dao động ngược nhau | Thứ cấp T1 thả nổi | Nối một đầu thứ cấp T1 xuống GND, đúng thiết kế |
| T2 chỉ ra 6,45 V | AC2 chạm GND | Hai chân thứ cấp T2 không được chạm GND (xem phép thử 3, mục 4) |
| T2 ra 11 V như T1 | 7805 chưa có tải | Thêm `SIM_LOAD` 50 Ω ở +5V |

**Mô hình Blue Pill (nếu đặt trên bản vẽ)**

| Hiện tượng | Nguyên nhân | Cách sửa |
|---|---|---|
| "No power supply specified for net VDDA / VSSA" | Mô hình STM32 có chân nguồn ADC ẩn | Design → Configure Power Rails: VDDA vào +3V3, VSSA vào GND |
| "Program file is not specified" | Mô hình STM32 cần firmware | Tick **Exclude from Simulation** cho tới khi có file `.elf` |

**Đầu đo và đồ thị**

| Hiện tượng | Nguyên nhân | Cách sửa |
|---|---|---|
| Tên đầu đo không hiện trong Add Trace dưới dạng điện áp | Đặt nhầm đầu đo CURRENT (nhãn `I=`) | Đo điện áp dùng đầu đo VOLTAGE (nhãn `V=`) |
| Dòng đo được gần 0, hoặc làm nút lân cận tụt về 0 V (VMID_I còn 1,1 V) | Đầu đo CURRENT đặt trên **dây cụt** (một đầu để hở), hoặc trên dây không có dòng cần đo | Đầu đo dòng phải nằm trên đoạn dây nối tiếp giữa 2 chấm nối. Dòng nhỏ qua điện trở thì đo bằng 2 đầu đo áp: `(P1-P2)/R` |
| ADC_I ngược pha 180° với ADC_V | `ISINE` mắc ngược chiều (ngoài đời là kẹp CT ngược hoặc đảo dây J2) | Xoay `ISINE` 180° |
| ADC_I chỉ bằng nửa biên độ | Có thêm một điện trở 180 Ω song song burden | Xóa. `ISINE` hiểu Amplitude là **giá trị đỉnh** |
| Ở phép đo lệch pha, ADC_V qua 0 muộn hơn kỳ vọng khoảng 300 µs | Trace `ADC_V − VMID_V` sai mức một chiều: thứ cấp T1 nối GND nên ADC_V một chiều = VMID_V × 180/192 = 1,508 V | Dùng `P1-0.9375*P2` (P1 = ADC_V, P2 = VMID_V). Kênh dòng không bị, vì ADC_I một chiều đúng bằng VMID_I |

**Công tắc cắt nguồn (phép thử 2, mục 4)**

| Hiện tượng | Nguyên nhân | Cách sửa |
|---|---|---|
| Proteus treo ở 0,5 s | `VSWITCH` đặt trên dây L, cắt đúng lúc dòng từ hóa 2 cuộn 50 H lớn nhất; MOV phải kẹp xung | Tắt `PROSPICE.EXE` trong Task Manager (không tắt `PDS.EXE`), rồi dời công tắc xuống giữa cầu diode và C1 |
| "Timestep too small" lúc 3,5 ms | Dòng nạp C1 rỗng lúc khởi động đi qua `VSWITCH` | RON 1, ROFF 1M; thêm 1 Ω nối tiếp trước công tắc. 10 Ω thì VRAW tụt còn 8,6 V, sai kết quả |
| Công tắc không bao giờ đóng | Hai chân điều khiển cùng một nhãn, hoặc nguồn `VPULSE` bị xóa mất | Chân "+" nối `VPULSE`, chân còn lại nối GND |

## 1. Bảng linh kiện thật

| Ký hiệu KiCad | Giá trị | Linh kiện Proteus | Ghi chú |
|---|---|---|---|
| T1, T2 | 220 V → 9 V 200 mA | `TRAN-2P2S` | Thông số ở mục 2 |
| F1 | 0,2 A | `FUSE` | Đặt dòng định mức 0,2 A. Cầu chì trong Proteus có hiệu ứng đứt khi chạy tương tác [Có khả năng cao] |
| D1–D4 | 1N4007 | `1N4007` | |
| D5–D8 | 1N4148 | `1N4148` | |
| U1 | L7805CV | `7805` | Mô hình Proteus có sụt áp tối thiểu (dropout) khoảng 1,6 V ở 100 mA và 1,2 V ở 50 mA, nhỏ hơn L7805 thật (khoảng 2 V). Thời gian giữ nguồn trong Proteus vì vậy dài hơn thật vài ms |
| C1 | 2200 µF | `CAP-ELEC` | |
| C2, C3, C4 | 100 µF | `CAP-ELEC` | |
| C5–C8 | 100 nF | `CAP` | |
| C9, C10 | 10 nF | `CAP` | Ngoài đời là tụ film 2A103J |
| R1 | 180 kΩ | `RES` | |
| R2 | 12 kΩ | `RES` | |
| R3 | 180 Ω | `RES` | |
| R4–R8 | 10 kΩ | `RES` | |
| RV1 | 07D471K | không dùng | MOV chỉ có tác dụng khi có xung sét, không ảnh hưởng các phép thử ở đây |

**Chiều diode (theo KiCad):**

| Diode | Anode (A) | Cathode (K) |
|---|---|---|
| D1 | AC1 | VRAW |
| D2 | AC2 | VRAW |
| D3 | GND | AC1 |
| D4 | GND | AC2 |
| D5 | ADC_V | 3V3 |
| D6 | GND | ADC_V |
| D7 | ADC_I | 3V3 |
| D8 | GND | ADC_I |

## 2. Mô hình biến áp TRAN-2P2S

Mở Edit Properties của biến áp và nhập:

| Thông số | Giá trị mẫu | Cách tính |
|---|---|---|
| Điện cảm sơ cấp | 50 H | Dòng từ hóa ≈ 220 / (2π·50·50) ≈ 14 mA [Ước đoán, biến áp nhỏ thường 5–15 mA] |
| Điện cảm thứ cấp | 0,125 H | = 50 × (11 / 220)². Ra 11 V RMS khi không tải ở lưới 220 V |
| Hệ số ghép | 0,999 | Đã dùng 0,999 khi chạy thật ngày 5–6/12 |
| Điện trở cuộn sơ cấp | 1 kΩ | [Ước đoán] Đo lại trên biến áp thật |
| Điện trở cuộn thứ cấp | 5 Ω | [Ước đoán] Đo lại trên biến áp thật |

- Nếu không thấy ô điện trở cuộn dây, đặt điện trở nối tiếp bên ngoài: 1 kΩ ở sơ cấp, 5 Ω ở thứ cấp.
- Cách chỉnh cho giống biến áp thật:
  1. Rút điện, đo điện trở 2 cuộn bằng đồng hồ. Cuộn 220 V khoảng vài trăm Ω tới hơn 1 kΩ, cuộn 9 V vài Ω.
  2. Ở vòng 1 (biến áp trong hộp riêng), đo điện áp thứ cấp **không tải** và điện áp lưới cùng lúc.
  3. Điện cảm thứ cấp = 50 H × (V thứ cấp / V lưới)².
- Để thử trường hợp xấu mà `docs/00` giả định (thứ cấp 14 V khi không tải), đặt điện cảm thứ cấp 0,2025 H.
- Nếu file 2 (khối nguồn) dừng giữa chừng vì lỗi hội tụ ("timestep too small"), thêm 2 linh kiện chỉ để mô phỏng:
  - tụ 1 nF song song cuộn thứ cấp T2 (điện dung vòng dây, ở 50 Hz là 3,2 MΩ nên không đổi số đo);
  - điện trở 0,05 Ω nối tiếp C1 và 0,3 Ω nối tiếp C2 (ESR của tụ hóa).

  Ngspice cũng cần đúng 2 thứ này mới chạy ổn (mục 10). [Ước đoán] Proteus có thể cần hoặc không.

## 3. File 1: kênh đo áp

```
 SIM_AC (VSINE 311 V đỉnh, 50 Hz)
   L ─────────────── T1 P1        T1 S1 ── V_SEC ── R1 180k ──┬── ADC_V ──┬── C9 10n ── GND
   N ──┬──────────── T1 P2        T1 S2 ── GND                │           ├── D5 (A: ADC_V, K: 3V3)
       │                                                      R2 12k      └── D6 (A: GND,   K: ADC_V)
     SIM_RN 100 MΩ                                            │
       │                                                    VMID_V ──┬── R5 10k ── 3V3 (SIM_3V3)
      GND                                                            ├── R6 10k ── GND
                                                                     └── C3 100µ (+ ở VMID_V) ── GND
```

**Đầu đo:** điện áp ở `V_SEC`, `ADC_V`, `VMID_V` và ở chân S2 của T1. Đặt current probe trên **dây nối S2 xuống GND**
và trên `SIM_RN`.

**Chạy:** đồ thị ANALOGUE từ 0 tới 3 s. Tụ C3 cần khoảng 2,5 s để VMID_V lên tới mức ổn định. Đọc số trong khoảng 2,9–3 s.

**Kết quả mong đợi** (lưới 220 V, thông số mẫu):

| Đại lượng | Mong đợi | Giải thích |
|---|---|---|
| Chân S2 của T1 | 0 V, đường thẳng | Nối thẳng GND nên cùng điện áp với GND |
| `V_SEC` | Hình sin ±15,5 V (10,96 V RMS) | Đó là "9 VAC" của biến áp khi không tải |
| Dòng trên dây S2 → GND | 57 µA RMS và 8,4 µA DC | Vòng kín duy nhất qua R1, R2, VMID. Không có chập |
| Dòng qua `SIM_RN` | 0 (dưới 1 pA) | Phía 220 V không có dòng chạy xuống GND |
| `VMID_V` | 1,608 V DC, gợn khoảng 5 mV đỉnh-đỉnh | 8,4 µA DC qua R2, R1 kéo VMID xuống từ 1,65 V |
| `ADC_V` | DC 1,508 V, biên độ 0,968 V, tức dao động 0,54–2,48 V | Nằm trong 0–3,3 V của ADC |
| Độ trễ `ADC_V` so với `V_SEC` | 2,17°, tức 120 µs | Lọc RC 11,25 kΩ × 10 nF cho 2,02°. Tụ C3 ở VMID_V (31,8 Ω ở 50 Hz) nối tiếp R2 cộng thêm 0,14° |
| `V_SEC` so với lưới | Sớm pha 3,6° | Do điện trở cuộn sơ cấp (1 kΩ) và điện cảm từ hóa (50 H) của mô hình mẫu. Biến áp thật cho số khác; PHASECAL bù phần này |

**Thử thêm:**

1. **Lưới 242 V** (`SIM_AC` 342 V đỉnh): `V_SEC` 12,06 V RMS, `ADC_V` dao động 0,44–2,57 V.
2. **Biến áp ra 14 V khi không tải** (điện cảm thứ cấp 0,2025 H, lưới 220 V): `ADC_V` dao động 0,275–2,74 V.
   Đây là trường hợp xấu nhất trong `docs/00`.
3. **Mất 3,3 V** (`SIM_3V3` = 0 V, như lúc vừa cấp điện):
   - `ADC_V` bị D5 và D6 giữ trong khoảng ±0,46 V.
   - Dòng đỉnh qua mỗi diode chỉ 46 µA, vì R1 hạn dòng.

## 4. File 2: khối nguồn

```
 SIM_AC ── L ── F1 (FUSE 0,2 A) ── SIM_SW ── T2 P1          T2 S2 ── AC2 ──┬── D2 (A: AC2, K: VRAW)
           N ───────────────────────────── T2 P2                           └── D4 (A: GND, K: AC2)
           N ── SIM_RN 100 MΩ ── GND                         T2 S1 ── AC1 ──┬── D1 (A: AC1, K: VRAW)
                                                                            └── D3 (A: GND, K: AC1)
 VRAW ──┬── C1 2200µ (+) ── GND
        ├── C5 100n ── GND
        └── U1 7805 IN     U1 GND ── GND     U1 OUT ── +5V ──┬── C6 100n ── GND
                                                             ├── C2 100µ (+) ── GND
                                                             └── SIM_LOAD ── GND
```

Hai chân thứ cấp của T2 **không nối GND**. Chỉ cầu diode nối chúng với GND.

**Đầu đo:** điện áp ở `AC1`, `AC2`, `VRAW`, `+5V`. Current probe ở dây vào D3 và ở cuộn sơ cấp T2.

**Phép thử 1: gợn và Vin thấp nhất.** Chạy đồ thị 0–0,6 s, đọc ở 0,5–0,6 s.

| Lưới | Tải | VRAW lớn nhất | VRAW nhỏ nhất | Gợn | Dòng đỉnh qua D3 | Dòng sơ cấp |
|---|---|---|---|---|---|---|
| 198 V | 100 mA (50 Ω) | 9,61 V | 9,32 V | 0,29 V | 0,37 A | 15 mA RMS |
| 220 V | 50 mA (100 Ω) | 12,07 V | 11,90 V | 0,17 V | 0,25 A | 15 mA RMS |
| 220 V | 100 mA (50 Ω) | 11,05 V | 10,75 V | 0,30 V | 0,39 A | 16 mA RMS |
| 242 V | 100 mA (50 Ω) | 12,50 V | 12,19 V | 0,30 V | 0,40 A | 17 mA RMS |

- `+5V` phải đứng ở 4,8–5,2 V (dung sai L7805) trong mọi trường hợp. Mô hình ngspice cho đúng 5,00 V.
- Gợn mô phỏng nhỏ hơn công thức I / (2f·C) = 0,45 V trong `docs/00`. Công thức đó giả định tụ được nạp tức thì,
  nên cho số lớn hơn thực tế.
- Dòng sơ cấp chủ yếu là dòng từ hóa của mô hình mẫu (khoảng 14 mA).
- Dòng thứ cấp T2 khoảng 0,10 A RMS (tải 50 mA) và 0,18 A RMS (tải 100 mA), vẫn dưới định mức 200 mA.

Tại `AC1` và `AC2` (lưới 220 V, tải 100 mA), mỗi chân dao động từ −0,85 V (khi D3 hoặc D4 dẫn) lên tới 11,86 V,
tức VRAW + 0,8 V. Không chân nào đứng yên ở 0 V. Đây là lý do thứ cấp T2 có 2 tên AC1, AC2 còn T1 có V_SEC và GND.

**Phép thử 2: thời gian giữ nguồn khi mất điện.**

Cách đã chạy được ngày 6/12 (bản mạch lưu ở `sim/proteus/NILM_N6_giu-nguon_tu-autosave-0311.pdsprj`):

1. Xóa đoạn dây từ đỉnh cầu diode (D1/D2) sang C1. Nối vào đó, theo thứ tự: điện trở 1 Ω → `VSWITCH` → C1.
   Nhãn và đầu đo `VRAW` đặt ở phía C1.
   - Không đặt công tắc trên dây L: cắt dòng qua 2 cuộn sơ cấp 50 H làm Proteus treo.
   - Cắt ở phía một chiều cho cùng kết quả, vì thời gian giữ nguồn chỉ phụ thuộc C1 xả vào 7805.
2. `VSWITCH`: Threshold `2.5`, Hysteresis `0.5`, On Resistance `1`, Off Resistance `1M`.
   Chân "+" nối `VPULSE` qua nhãn dây, chân điều khiển còn lại nối GND.
3. `VPULSE`: Initial `5`, Pulsed `0`, Start `0.5`, Rise và Fall `100u`, Pulse Width `10`, Period `20`.
   Chân "−" nối GND. Công tắc đóng từ 0 tới 0,5 s rồi cắt.
4. Đồ thị 0,45–0,65 s (tải 50 mA thì tới 0,8 s), vẽ `VRAW` và `+5V`.
   Đọc thời gian từ 0,5 s tới lúc `+5V` tụt dưới 4,75 V.

| Lưới | Tải | Mong đợi (tụ đúng 2200 µF) | Tụ thiếu 20 % | Proteus 6/12 |
|---|---|---|---|---|
| 220 V | 50 mA | 207–213 ms | khoảng 166 ms | khoảng 215–220 ms |
| 220 V | 100 mA | 85–90 ms | khoảng 68 ms | khoảng 88–90 ms |
| 198 V | 100 mA | 54–60 ms | khoảng 44 ms | khoảng 56–58 ms |

Proteus dài hơn ngspice ở tải 50 mA vì mô hình 7805 của Proteus chỉ cần chênh khoảng 1,2 V (mục 1).

- Khoảng thời gian trong bảng là do cắt lưới ở các thời điểm khác nhau trong chu kỳ. Ngspice thử 8 thời điểm.
  Số nhỏ là lúc cắt ngay đáy gợn.
- Mô hình 7805 trong ngspice sụt áp 2 V, nên `+5V` tụt dưới 4,75 V khi VRAW còn 6,75 V.
  Nếu mô hình 7805 của Proteus sụt áp ít hơn thì thời gian đo được sẽ dài hơn bảng.
- Đây là số ước tính. Nhóm đã chốt đo thật khi hệ thống chạy rồi mới hiệu chỉnh con số trong tài liệu.

**Phép thử 3: lỗi nối một chân T2 xuống GND (chỉ làm trong mô phỏng).**

1. Nối thêm một dây từ `AC2` xuống GND.
2. Chạy đồ thị 0–0,3 s, xem dòng qua D3 và dòng sơ cấp T2.

| Đại lượng | Mong đợi |
|---|---|
| Dòng đỉnh qua D3 | 2,13 A, mỗi nửa chu kỳ âm (bình thường chỉ 0,39 A đỉnh) |
| Dòng thứ cấp T2 | 1,10 A RMS, gấp 5,5 lần định mức 200 mA. Ngoài đời biến áp sẽ nóng dần rồi hỏng |
| Dòng sơ cấp | 48 mA RMS, nên **cầu chì 0,2 A không đứt** |
| VRAW và `+5V` | VRAW tụt còn 8,1–8,8 V (chỉ còn chỉnh lưu nửa sóng), nhưng `+5V` vẫn đủ 5,00 V |

- Bài học 1: cầu chì 0,2 A ở sơ cấp không cứu được lỗi này, vì dòng sơ cấp chỉ bằng khoảng 1/20 dòng thứ cấp.
  Phải đi dây đúng.
- Bài học 2: mạch vẫn chạy bình thường trong lúc biến áp quá tải, nên **nhìn bên ngoài không thấy lỗi**.
  Phải đo bằng đồng hồ trước khi cắm điện (README, bước kiểm tra lắp ráp).
- [Ước đoán] Ngoài đời, dòng nửa sóng có thành phần một chiều làm lõi biến áp bão hòa, nên dòng sơ cấp có thể
  lớn hơn mô phỏng. Mô hình TRAN-2P2S không có bão hòa lõi.
- **Không làm thử nghiệm này trên mạch thật.**

## 5. File 3: kênh đo dòng

```
 SIM_CT (ISINE) nối giữa CT_P và VMID_I, song song với R3

 CT_P ──┬── R4 10k ── ADC_I ──┬── C10 10n ── GND
        │                     ├── D7 (A: ADC_I, K: 3V3)
       R3 180 Ω               └── D8 (A: GND,   K: ADC_I)
        │
      VMID_I ──┬── R7 10k ── 3V3 (SIM_3V3)
               ├── R8 10k ── GND
               └── C4 100µ (+ ở VMID_I) ── GND
```

**Biên độ đỉnh của `SIM_CT`** (dòng thứ cấp CT = dòng dây tải / tỉ số):

| Trường hợp | Tỉ số 2000 (chuẩn) | Tỉ số 1800 (Thegioiic ghi) |
|---|---|---|
| Tải 10 A | 7,07 mA | 7,86 mA |
| Tải 20 W (0,087 A) | 61,5 µA | 68,3 µA |
| Quá tải 100 A | 70,7 mA | 78,6 mA |

**Chạy:** đồ thị 0–3 s như file 1, đọc ở 2,9–3 s.

**Kết quả mong đợi:**

| Đại lượng | Tỉ số 2000 | Tỉ số 1800 |
|---|---|---|
| Điện áp trên R3, tải 10 A | 0,90 V RMS (đỉnh 1,27 V) | 1,00 V RMS (đỉnh 1,41 V) |
| `ADC_I`, tải 10 A | DC 1,65 V, dao động 0,378–2,922 V | dao động 0,237–3,063 V |
| `ADC_I`, tải 20 W | 7,8 mV RMS (khoảng 10 LSB), dao động 1,639–1,661 V | 8,7 mV RMS |
| Độ trễ `ADC_I` so với dòng `SIM_CT` | 1,83°, tức 102 µs | như cột trái |
| Độ trễ `ADC_I` so với điện áp trên R3 | 1,80°, tức 100 µs | như cột trái |
| Quá tải 100 A | `ADC_I` bị D7, D8 giữ trong −0,61 … 3,91 V. Dòng đỉnh qua diode 1,03 mA. R3 tỏa 0,44 W | Dòng diode 1,17 mA. R3 tỏa 0,54 W, vượt nhẹ định mức 1/2 W |

- Đo độ trễ so với **dòng của `SIM_CT`** mới đúng, vì dòng này tỉ lệ với dòng dây tải.
- Đo so với điện áp trên R3 thì ra nhỏ hơn 0,03°, vì R3 lúc đó nằm phía nguồn của bộ lọc.
- Ổ cắm kéo dài thực tế chịu tối đa khoảng 16 A, nên phép thử 100 A chỉ để xem diode kẹp làm việc.

**Lệch pha giữa hai kênh:**
- Kênh áp trễ 120 µs (2,17°) so với `V_SEC`, kênh dòng trễ 102 µs (1,83°) so với dòng CT. Riêng **2 bộ lọc** làm
  hai kênh lệch nhau **khoảng 18 µs (0,34°)**.
  - Con số 0,19° tính tay chỉ tính 2 bộ lọc RC và bỏ sót 0,14° do tụ C3 ở VMID_V.
- **Cả chuỗi tính từ lưới:** T1 làm `V_SEC` sớm pha 3,64° (mục 3), nên `ADC_V` qua 0 **sớm hơn** `ADC_I` khoảng
  184 µs (3,31°). Phần lớn độ lệch nằm ở biến áp, không ở bộ lọc. PHASECAL bù cả hai khi hiệu chuẩn với PZEM.
- Cách đo trong Proteus:
  - `NUMSTEPS` 1000, đồ thị 0,21975–0,22015 s.
  - Vẽ 4 trace Expression: lưới `(L-N)/311`, thứ cấp T1 `V_SEC/15.5`, `ADC_V-0.9375*VMID_V`, `ADC_I-VMID_I`.
  - Đọc thời điểm từng đường đi lên qua 0.
- Nếu C9 và C10 lệch nhau 10 % theo hai chiều (C9 = 11 nF, C10 = 9 nF), phần lệch do bộ lọc tăng lên 0,72°.
  Thử phép này để thấy vì sao dùng tụ film ±5 %.
- Kết quả Proteus 6/12 (đọc từ ảnh, sai số khoảng ±5 µs):

  | | Lưới | V_SEC | ADC_V | ADC_I | Phần do bộ lọc | Cả chuỗi |
  |---|---|---|---|---|---|---|
  | C9 = C10 = 10 nF | 0,220000 | 0,219798 | 0,219912 | 0,220100 | 14 µs ≈ 0,25° | 188 µs ≈ 3,4° |
  | C9 = 11 nF, C10 = 9 nF | 0,220000 | 0,219800 | 0,219924 | 0,220093 | 31 µs ≈ 0,56° | 169 µs |

## 6. File 4 (tùy chọn): Blue Pill, OLED, 2 nút

- Linh kiện: `BLUEPILL` (hoặc `STM32F103C8`), `OLED12864I2C`, 2 nút `BUTTON`.
- Nối dây:
  - OLED: SCL vào PB6, SDA vào PB7.
  - Nút Học vào PB12, nút Chọn vào PB13, đầu kia của nút xuống GND. Dùng điện trở kéo lên bên trong chip.
  - LED có sẵn ở PC13.
- Nạp file `.elf` hoặc `.hex` từ STM32CubeIDE vào thuộc tính Program File của MCU.
- Chỉ dùng để thử giao diện: hiển thị OLED và đọc nút. [Ước đoán] Phần này đơn giản nên có khả năng chạy được.
  Không thử ADC, DMA hay FreeRTOS trong Proteus.
- Làm sau khi đã có firmware giao diện.

## 7. Bảng ghi kết quả

Điền cột Proteus khi mô phỏng. Điền cột đo thật khi có mạch. Lệch quá 10 % thì ghi lý do vào cột ghi chú.

| Phép thử | Đại lượng | Mong đợi | Proteus | Đo thật | Ghi chú |
|---|---|---|---|---|---|
| File 1, 220 V | `ADC_V` thấp nhất / cao nhất | 0,54 / 2,48 V | đạt | | |
| File 1, 220 V | Dòng trên dây S2 → GND | 57 µA RMS | (chưa đo) | | |
| File 1, 220 V | Trễ `ADC_V` so với `V_SEC` | 120 µs | 114 µs | | Đọc từ ảnh, ±5 µs |
| File 2, 220 V, 100 mA | VRAW nhỏ nhất | 10,75 V | khoảng 10,7 V | | |
| File 2, 198 V, 100 mA | VRAW nhỏ nhất | 9,32 V | khoảng 9,32 V | | |
| File 2, 220 V, 100 mA | Thời gian giữ nguồn | 85–90 ms | khoảng 88–90 ms | | Có 1 Ω nối tiếp công tắc |
| File 2, lỗi AC2-GND | Dòng đỉnh D3 / dòng sơ cấp | 2,1 A / 48 mA | 2,13 A / khoảng 47 mA RMS | (không thử) | |
| File 3, 10 A, tỉ số 2000 | `ADC_I` thấp nhất / cao nhất | 0,378 / 2,922 V | 0,38 / 2,92 V | | |
| File 3, 10 A | Trễ `ADC_I` so với dòng `SIM_CT` | 102 µs | 100 µs | | Đọc từ ảnh, ±5 µs |
| File 3, 100 A | Dòng đỉnh qua D7 / D8 | 1,03 mA | khoảng 1,02 mA | | |

## 8. Giới hạn của mô phỏng

- Biến áp là mô hình cuộn dây ghép lý tưởng: không có bão hòa lõi, không có tổn hao sắt. Điện áp thật phụ thuộc
  từng con biến áp.
- Không có mô hình biến dòng thật: sai số pha và sai số tỉ số của SCT-013 ở dòng nhỏ không được mô phỏng.
  PHASECAL sẽ bù phần này khi hiệu chuẩn với PZEM.
- Không mô phỏng nhiệt. Phần nhiệt dùng KiTherm (`hardware/NILM_Board/NILM_Board.thermal.json`).
- Mô phỏng không thay cho đo thật. Mốc 1 (8/12) vẫn so P với PZEM trên tải thật.

## 9. Chạy lại số kỳ vọng bằng ngspice

Các số mong đợi trong file này chạy bằng script `sim/ngspice/run_ngspice.py`. Script dùng ngspice có sẵn trong KiCad
(`E:\Kicad\bin\ngspice.dll`), không cần cài thêm.

```
python sim/ngspice/run_ngspice.py
```

- Chạy mất khoảng 70 giây: 5 trường hợp kênh áp, 5 trường hợp khối nguồn, 24 lần cắt lưới để đo thời gian giữ,
  7 trường hợp kênh dòng.
- Kết quả:
  - `sim/ngspice/ket_qua.json`: toàn bộ số đo.
  - `sim/ngspice/cir/*.cir`: netlist từng trường hợp, mở được bằng ngspice hoặc LTspice.
- Khi đã đo được biến áp thật (mục 2), sửa thông số trong `MODELS` ở đầu script rồi chạy lại:
  - `RP`: điện trở cuộn sơ cấp.
  - `RS`: điện trở cuộn thứ cấp.
  - `ls`: điện cảm thứ cấp.
- Mô hình biến áp có thêm `CW` 1 nF song song thứ cấp (điện dung vòng dây). Thêm ngày 5/12 sau khi thấy ngspice có lúc
  dừng giữa chừng vì "Timestep too small". Mọi số trong file này đổi dưới 0,2 % sau khi thêm, nên các bảng giữ nguyên.
- Từ 5/12, script dừng và báo lỗi nếu ngspice dừng giữa chừng. Bản cũ chỉ dò chữ "error" nên không bắt được lỗi này.
  Mọi số của lần chạy 5/12 đều chạy hết thời gian mô phỏng.
- Mô hình L7805 trong script là mô hình hành vi: ra min(5 V, Vin − 2 V), lấy thêm 5 mA dòng tĩnh.
  Sụt áp 2 V là số datasheet ST ghi ở dòng 1 A; ở 100 mA sụt áp thật nhỏ hơn, nên thời gian giữ nguồn thật dài hơn.
  [Có khả năng cao]

## 10. Mô phỏng bằng KiCad 10 (file có sẵn)

Ba project mô phỏng có sẵn trong `sim/kicad/`. Giá trị linh kiện và tên net lấy theo schematic chính, mô hình giống
`run_ngspice.py`, nên số đo khớp các bảng ở mục 3–5. Không phải vẽ lại.

| Thư mục | Nội dung | Thời gian mô phỏng | Đọc số trong khoảng |
|---|---|---|---|
| `01_KenhAp/` | T1, phân áp 180k/12k, VMID_V, C9, D5, D6 | 0,6 s | 0,5–0,6 s |
| `02_KhoiNguon/` | F1, T2, cầu D1–D4, C1, C5, L7805, C6, C2, tải | 0,6 s | 0,5–0,6 s |
| `03_KenhDong/` | Nguồn dòng thay CT, R3, R4, C10, D7, D8, VMID_I | 0,2 s | 0,1–0,2 s |

**Cách chạy:**

1. Mở file `.kicad_pro` trong thư mục bằng KiCad 10, rồi mở schematic.
2. Inspect → Simulator, bấm Run. Lệnh `.tran` đã ghi sẵn trên bản vẽ.
3. Bấm Probe rồi bấm vào dây để vẽ điện áp, hoặc bấm vào chân linh kiện để vẽ dòng qua chân đó.
4. Đọc số ở cuối khoảng thời gian (bảng trên). KiCad tính điểm làm việc DC trước khi chạy, nên tụ ở VMID đã nạp sẵn;
   không phải chờ 2,5 s như Proteus.
5. Đổi thông số: double-click linh kiện, sửa trường `Sim.Params` (hoặc nút Simulation Model…).

**Linh kiện chỉ có trong mô phỏng** (ký hiệu số 9x để không trùng mạch thật):

| Ký hiệu | Có ở file | Vai trò |
|---|---|---|
| G1 | 1, 2 | Lưới điện. `vpk` = biên độ đỉnh (311 V ứng với 220 V), `tcut` = lúc mất điện (100 = không mất) |
| R91 | 1, 2 | 100 MΩ từ N xuống GND, để SPICE có đường DC. Ngoài đời không có |
| V91 | 1, 2 | Nguồn 0 V để đo dòng: dây T1 → GND (file 1), dòng thứ cấp T2 (file 2) |
| V92 | 1, 3 | 3,3 V thay LDO của Blue Pill |
| I1 | 3 | Thay biến dòng SCT-013. `ampl` = biên độ đỉnh dòng thứ cấp |
| R92 | 2 | 1 mΩ nối AC2 xuống GND, đang loại khỏi mô phỏng. Bật lên để thử lỗi đi dây |
| R93 | 2 | Tải 50 Ω (100 mA) hoặc 100 Ω (50 mA) |
| R94, R95 | 2 | ESR của C1 (0,05 Ω) và C2 (0,3 Ω). Không xóa (xem lưu ý) |

**Các phép thử và chỗ sửa:**

| Phép thử | Sửa | Mong đợi |
|---|---|---|
| File 1, lưới 242 V | G1: `vpk=342` | `ADC_V` 0,44–2,57 V |
| File 1, biến áp 14 V | T1: `ls=0.2025` | `ADC_V` 0,275–2,74 V |
| File 1, mất 3,3 V | V92: `dc=0` | `ADC_V` bị kẹp trong ±0,46 V |
| File 2, tải 50 mA | R93: giá trị `100` | VRAW 11,90–12,07 V |
| File 2, lưới 198 V | G1: `vpk=280` | VRAW 9,32–9,61 V |
| File 2, giữ nguồn | G1: `tcut=0.6`, sửa `.tran 10u 1.0 0 10u` | `+5V` tụt dưới 4,75 V sau 87 ms (bảng mục 4: 85–90 ms, tùy lúc cắt) |
| File 2, lỗi AC2–GND | R92: bỏ dấu "Exclude from simulation" | Dòng đỉnh D3 2,13 A, `+5V` vẫn 5,00 V |
| File 3, tải 20 W | I1: `ampl=61.49u` | `ADC_I` 1,639–1,661 V |
| File 3, quá tải 100 A | I1: `ampl=70.71m` | `ADC_I` bị kẹp trong −0,61…3,91 V, dòng D7 1,03 mA |

**Lưu ý:**

- Mô hình nằm trong `nilm_sim.lib` của mỗi thư mục: diode 1N4148, 1N4007; biến áp `TRAN` (thông số mục 2);
  L7805 hành vi; nguồn lưới `MAINS`.
- **R94, R95 và tụ `CW` 1 nF trong mô hình biến áp là để ngspice chạy được.** Đã thử khối nguồn với các thứ tự
  dòng netlist khác nhau (KiCad xếp thứ tự theo cách riêng của nó):
  - Thiếu cả hai: ngspice dừng giữa chừng vì "Timestep too small" 2/3 lần thử.
  - Có ESR (kèm `reltol=1e-4`) mà thiếu CW: hỏng 10/40.
  - Có CW mà thiếu ESR: hỏng 7/40.
  - Có cả hai: 40/40 lần chạy hết (5 phép thử × 8 thứ tự).

  [Có khả năng cao] Nguyên nhân: khi diode cầu ngắt, điện cảm rò của biến áp dao động với điện dung diode ở tần số MHz.
  Biến áp và tụ thật đều có hai thứ này, nên thêm vào không làm sai mô hình.
- **Nguồn lưới phải tên G1, không đặt tên bắt đầu bằng V.** KiCad 10 thấy chữ V thì coi là nguồn áp, báo
  "Unknown simulation model parameter 'dc'" rồi bỏ hết `vpk`, `tcut`: mô phỏng luôn chạy 311 V dù đã sửa.
- Thiếu file `.kicad_pro` cạnh schematic thì KiCad không tìm thấy `nilm_sim.lib`. Chép thì chép cả thư mục.
- File `.cir` trong mỗi thư mục là netlist SPICE do KiCad xuất ra, chỉ để xem.
- Bản vẽ (A4) nối dây thật giữa các chân, tên net ghi trên dây. Chấm xanh là chỗ rẽ nhánh. Chỉ GND, +3V3, +5V dùng
  ký hiệu nguồn. Bản nối dây (5/12/2026) cho netlist giống hệt bản cũ chỉ đặt tên net, nên mọi số đo không đổi.
- T1 ở file 1 vẽ chân 4 (V_SEC) ở trên, chân 3 (S2, xuống GND qua V91) ở dưới, nên `Sim.Pins` của T1 là
  `3=S2 4=S1`, ngược với T2. Không sửa trường này: sửa thì thứ cấp đảo cực, V_SEC lệch 180° so với lưới.
- Ba project được tạo bằng script. Sửa trong KiCad rồi lưu thì được, nhưng chạy lại script sẽ ghi đè. Muốn giữ thay đổi
  thì sửa trong `sim/kicad/gen_sim_sch.py` (bảng `CIRCUITS`, mô hình `SIMLIB`).
  - Mỗi mạch khai báo linh kiện kèm net của từng chân, các đường dây gấp khúc, nhãn và ký hiệu nguồn.
  - Script tự dò dây và dừng nếu có chân sai net, chân chưa nối, dây cắt chéo hoặc chồng lên nhau.

**Tạo lại và tự kiểm:**

```
python sim/kicad/gen_sim_sch.py
```

- Script tạo lại 3 project, chạy ERC (0 lỗi, 0 cảnh báo), xuất netlist bằng `kicad-cli`.
- Sau đó script chạy 16 trường hợp ở bảng trên bằng ngspice và so với `sim/ngspice/ket_qua.json`, mất khoảng 1 phút.
  Mỗi trường hợp sửa đúng trường mà người dùng sửa trong KiCad rồi mới xuất netlist.
- Kết quả ngày 5/12/2026: 16/16 trường hợp khớp.
  - Đại lượng khác 0: lệch dưới 0,2 %.
  - Đại lượng gần bằng 0 (VMID_V khi mất 3,3 V, dòng D7 khi chưa kẹp): lệch dưới 0,1 mV và dưới 0,01 µA.
- Thêm `--khong-kiem` để bỏ bước chạy ngspice.
- Script không ghi đè khi KiCad đang mở project (có file `~*.lck`). Đóng KiCad, không lưu, rồi chạy lại.
- Muốn xem thử mà không đụng tới bản đang dùng: `--ra <thư mục khác>`. Cách này bỏ qua bước chạy ngspice.
