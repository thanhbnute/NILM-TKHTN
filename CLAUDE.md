# Dự án NILM – Nhận dạng thiết bị điện từ một điểm đo

Môn Thiết kế hệ thống nhúng (HCMUTE, GVHD PGS.TS Phan Văn Ca). Nhóm 3 người.
Hạn: 2/12/2026 → 22/12/2026 (ngày 1 = 2/12). Bản này cập nhật từ file đặc tả gốc
(C:\Users\THANH\Downloads\CLAUDE.md) theo các quyết định ngày 4/12/2026.

## Mục tiêu
Thiết bị đặt ở đầu nguồn ổ cắm kéo dài. Thiết bị đo điện áp V và dòng I, phát hiện thiết bị bật/tắt,
nhận dạng thiết bị bằng kNN trên vector đặc trưng, rồi cộng kWh và tiền điện cho từng thiết bị.
Tiền điện tính theo biểu giá 5 bậc áp dụng từ 1/11/2026. Mọi xử lý chạy trên MCU, không dùng Wi-Fi.
Giao diện gồm OLED và 2 nút.

## Ràng buộc thiết kế (thầy yêu cầu)
- Hạn chế dùng module, tối ưu chi phí và tính đơn dụng.
- Mạch in 1 mặt làm thủ công (ủi), linh kiện xuyên lỗ là chính.
- Quy trình top-down B1→B7: B1 customer list → B2 yêu cầu → B3 phân tích chức năng → B4 giải pháp →
  B5 chọn thiết bị (IO, bộ nhớ trước, MCU sau) → B6 thư viện → B7 khối nguồn (làm cuối).
- Phát triển theo mô hình xoắn ốc 3 vòng (Lecture 08, slide 51–55).

## Chiến lược chắc chắn nhất (đã chốt)
- Làm song song 2 phương án:
  - PA chính: tự thiết kế mạch đo.
  - PA dự phòng: module PZEM-004T v3.
- Mua PZEM ngay từ đầu. PZEM vừa là phương án dự phòng, vừa là đồng hồ chuẩn để hiệu chuẩn PA chính.
- Dùng 1 mạch in chung cho cả hai phương án; mạch có sẵn cổng cắm PZEM.
- Firmware dùng chung một giao diện `MeasFrame`. Đổi nguồn dữ liệu không ảnh hưởng phần NILM.
- Chỉ ăn mòn mạch in sau Mốc 1, khi đã có linh kiện thật để đo footprint.

## Mốc kiểm tra (go/no-go)

| Mốc | Ngày | Tiêu chí | Nếu không đạt |
|---|---|---|---|
| Mốc 1 | 8/12 | P sai lệch ≤ 5 % so với PZEM, với tải điện trở, quạt và sạc laptop | Kích hoạt PA dự phòng (docs/02) |
| Mốc 2 | 15/12 | Nhận dạng chạy trên mạch thật, đúng ≥ 80 % trên bộ thử 5 thiết bị | Thu hẹp phạm vi theo kế hoạch rủi ro |

## Phần cứng đã chốt (PA chính)

**MCU**
- STM32F103C8T6 Blue Pill, cắm trên hàng rào cái, nạp bằng ST-Link V2 qua SWD.
- Cortex-M3 72 MHz, không có FPU, nên tính toán bằng fixed-point.

**Đo dòng**
- Biến dòng SCT-013-000 (100 A : 50 mA). Thegioiic ghi tỉ số 1:1800, chuẩn là 2000.
- Burden 180 Ω 1 % 1/2 W, dải đo đến 10 A RMS. Biến dòng cắm thẳng vào jack 3,5 mm PJ-307 (J2) hàn ở mép trên
  mạch: đầu mũi → CT_P, thân → VMID_I (nhóm đổi 10/12/2026, thay domino KF301 + đầu chuyển jack).

**Đo áp**
- Biến áp T1 "220VAC ra 9VAC 200mA", chạy không tải. Một đầu thứ cấp nối GND.
- Phân áp 180 kΩ / 12 kΩ (k = 0,0625) xuống điểm offset riêng VMID_V.

**Nguồn**
- Biến áp T2 cùng loại → cầu 4 × 1N4007 → tụ 2200 µF/25 V → L7805CV (có tản nhôm kẹp) → chân 5V của
  Blue Pill.
- 220 V vào qua ổ cắm AC hình số 8 (IEC C8) hàn PCB, J1, cắm dây nguồn đầu C7 (10/12/2026, thay domino). Chân cách
  12,2 mm; khoảng cách mặt bích → chân chưa đo.
- Phía sơ cấp có cầu chì 0,2 A tác động nhanh (F) 5×20 và MOV 07D471K (tùy chọn).
- Điện 220 V được đưa lên PCB. Khoảng cách giữa phần cao áp (HV) và hạ áp (LV) ≥ 6 mm, có luật DRC riêng.

**Offset**
- Mỗi kênh có điểm offset riêng: VMID_V và VMID_I, mỗi điểm gồm 10 kΩ / 10 kΩ + tụ 100 µF.
- Không dùng chung điểm offset, vì dùng chung sẽ gây nhiễu xuyên kênh, sinh công suất giả khoảng 6 W.

**Lọc chống chồng phổ và bảo vệ ADC**
- Lọc chống chồng phổ:
  - Kênh áp: RC 11,25 kΩ (Thevenin của bộ phân áp) với 10 nF.
  - Kênh dòng: RC 10 kΩ với 10 nF.
  - Hai bộ lọc làm 2 kênh lệch pha 0,34° (ngspice và Proteus; tính tay 0,19° bỏ sót tụ C3 ở VMID_V). Tính cả biến áp T1
    thì ADC_V sớm hơn ADC_I khoảng 3,3°, chủ yếu do T1. Bù bằng phần mềm (PHASECAL), hiệu chuẩn trên mạch thật với PZEM.
  - Tụ 10 nF (C9, C10) dùng film polyester ±5 % (2A103J), không dùng tụ gốm, để hai kênh lệch pha ít và ít
    trôi theo nhiệt (chốt 5/12/2026).
- Bảo vệ chân ADC:
  - Bảo vệ chính là điện trở nối tiếp: R1 180 kΩ, R4 10 kΩ giữ dòng lỗi ≤ khoảng 2 mA (chân STM32 chịu 5 mA).
  - 1N4148 nối về 3,3 V và GND chỉ là bảo vệ phụ: dẫn ở khoảng 0,6 V, ngang diode trong chip, nên chỉ chia dòng lỗi.

**Giao diện, lưu giờ, giao tiếp**
- OLED SSD1306 0,96" I2C, nối bằng dây dupont vào header 4 chân, vì mỗi module xếp chân một kiểu.
- 2 nút Học và Chọn. Bấm nhanh Chọn đổi trang, bấm nhanh Học vào chế độ học. Giữ Chọn 5 s xóa kWh;
  giữ cả 2 nút 5 s xóa tập học (đếm ngược trên OLED).
- Pin CR2032 trên đế xuyên lỗ hàn thẳng lên mạch (BT1, khoảng chân 20,6 mm, đo đế thật trước khi ủi) nối vào VBAT
  để giữ RTC (chốt 5/12/2026, thay đế có dây).
- Header UART để thu dữ liệu và header PZEM.

## Phân bổ chân (đã chốt)

| Chân | Chức năng | Ghi chú |
|---|---|---|
| PA0 | ADC1 – kênh áp | dual regular simultaneous với ADC2 |
| PA1 | ADC2 – kênh dòng | |
| PB6 / PB7 | I2C1 SCL / SDA (OLED) | |
| PA9 / PA10 | USART1 TX / RX (PC, thu dữ liệu) | |
| PB10 / PB11 | USART3 TX / RX (PZEM) | chân chịu 5 V; TX cấu hình open-drain. Không dùng PA2/PA3 vì không chịu 5 V |
| PB12 / PB13 | Nút Học / Chọn (EXTI, kéo lên) | |
| PC13 | LED trạng thái | LED có sẵn trên Blue Pill |
| PA13 / PA14 | SWD | |
| VBAT | Pin CR2032 | |

## Firmware
- Công cụ: STM32CubeIDE for VS Code, STM32CubeMX 6.19, toolchain CMake.
- Thư viện:
  - HAL/LL của ST, FreeRTOS (CMSIS-RTOS v2), driver SSD1306 nhẹ (stm32-ssd1306).
  - Font 11x18 đã cắt còn 14 ký tự `" -.0123456789W"` (15/12/2026, hết flash), chỉ dùng cho dòng công suất OLED.
    Chữ khác vẽ bằng 11x18 sẽ hiện ô trống: dùng 6x8.
  - Font 7x10 cũng đã cắt còn 44 ký tự (16/12/2026, hết flash), chỉ dùng cho tên thiết bị, "Khac" và "CHUA HOC".
    Chữ khác phải dùng 6x8.
  - Driver Modbus-RTU cho PZEM tự viết. DSP và NILM tự viết.
- Lấy mẫu:
  - TIM3 TRGO 3.200 Hz kích ADC1+ADC2 ở chế độ dual simultaneous.
  - DMA1 kênh 1 chạy vòng, word 32 bit, bộ đệm 2 × 64 cặp. Ngắt nửa và đầy bộ đệm, mỗi lần 20 ms.
  - Thời gian lấy mẫu 71,5 chu kỳ.
- Mỗi chu kỳ 20 ms:
  - Cộng dồn ΣV², ΣI², ΣV·I.
  - Q tính bằng V trễ 1/4 chu kỳ (16 mẫu).
  - Goertzel hài bậc 3 và 5 của I (nếu kịp).
- Task (theo Lecture 10):

  | Task | Ưu tiên | Chu kỳ |
  |---|---|---|
  | T_Measure | cao | 20 ms |
  | T_Pzem | trung bình | khoảng 1 s, chỉ chạy khi dùng PA dự phòng hoặc khi hiệu chuẩn |
  | T_NILM | trung bình | |
  | T_UI | thấp | 200 ms |
  | T_Storage | thấp | 10 phút, hoặc khi mất điện |

- Lưu dữ liệu:
  - Dùng flash nội, 4 trang cuối × 1 KB: trang 60/61 hiệu chuẩn bản A/B (ghi luân phiên), trang 62 tập học (1 bản),
    trang 63 nhật ký kWh ghi tuần tự từng ô.
  - kWh theo thiết bị ở trang 63 (0x0800FC00): 16 ô × 64 B (8 B đầu + 54 B dữ liệu + 2 B CRC), ô cuối dành cho ghi khẩn.
    Ghi 10 phút một lần, tuổi thọ khoảng 2,85 năm. Giá điện là các hằng số `TARIFF_*` trong `App/config/app_config.h`
    (5 bậc, VAT 8 %).
  - Đặt giờ RTC từ PC: `py -3.11 -I python/nilm_uart.py -p COMx time` (đọc lại để kiểm, thoát 0 hoặc 1).
  - Khi phát hiện mất sóng áp, ghi khẩn vào ô đã xóa sẵn (bản ghi ≤ 64 byte, khoảng 2 ms).
  - Tụ 2200 µF giữ nguồn được ≥ 44 ms trong trường hợp xấu nhất.

## Thuật toán NILM
- Phát hiện sự kiện: so trung vị của đoạn ổn định trước và sau, không so 2 mẫu kề nhau.
  Chỉ xét thiết bị ≥ 20 W.
- Đặc trưng:
  - Bắt buộc: ΔP, ΔQ.
  - Nếu kịp: ΔI3, ΔI5, tỉ số dòng khởi động.
  - Chuẩn hóa trước khi đưa vào kNN.
- kNN:
  - Có ngưỡng loại bỏ: quá ngưỡng thì báo "không xác định".
  - Thử tổ hợp 2 thiết bị (nếu kịp).
  - Học trên máy: tối đa 6 thiết bị × 10 mẫu. Đường nạp từ PC vẫn cho 8 lớp, 64 mẫu.
  - Ghép cặp sự kiện bật–tắt để cộng kWh.
- Viết và tinh chỉnh bằng Python trên dữ liệu thu qua UART TRƯỚC, rồi mới chuyển sang C.
  Mô hình Python là đặc tả thực thi được (Lecture 03, slide 89–92).

## Cấu trúc thư mục
```
CLAUDE.md                       file này
docs/00_PhanTich_DeTai.md       phân tích B1→B7, tính toán, ma trận quyết định
docs/01_KeHoach_PA_Chinh.md     kế hoạch PA tự thiết kế (3 vòng xoắn ốc, lịch từng ngày, phân công)
docs/02_KeHoach_PA_DuPhong.md   kế hoạch PA PZEM (điều kiện kích hoạt, phần thay đổi)
docs/03_HuongDan_MoPhong_Proteus.md  hướng dẫn mô phỏng phần analog trên Proteus 8.15 (file lưu ở sim/proteus/)
docs/04_QuyTac_Firmware.md      34 quy tắc firmware, các lớp, đặt tên, bàn giao. ĐỌC TRƯỚC KHI SỬA FIRMWARE
docs/superpowers/               spec + kế hoạch firmware v1 (12/12/2026)
firmware/NILM_FW/               project CubeMX (CMake). Code nhóm chỉ ở App/; build: py -3.11 -I firmware/NILM_FW/tools/build.py
                                (chạy check_rules → biên dịch → size_report → sinh BAN_GIAO.md)
python/                         công cụ PC: nilm_uart.py (lệnh, thu dữ liệu), dsp_ref.py (mô hình tham chiếu khớp từng bit)
sim/ngspice/run_ngspice.py      chạy ngspice của KiCad ra số kỳ vọng cho docs/03 (ket_qua.json, cir/*.cir)
sim/ket_qua/                    kết quả mô phỏng: README (bảng kết quả, lỗi đã gặp) + ảnh Proteus theo ngày,
                                mô phỏng nhiệt KiTherm ở kitherm_2026-12-06/
sim/kicad/gen_sim_sch.py        tạo 3 project KiCad mô phỏng (01_KenhAp, 02_KhoiNguon, 03_KenhDong), mở bằng
                                Inspect → Simulator; tự chạy ERC + ngspice và so với ket_qua.json (docs/03 mục 10)
bom/BOM_NILM.xlsx               BOM có link Thegioiic, giá tra ngày 4/12/2026, shop dự phòng ICDayRoi.
                                Tạo bằng bom/build_bom.py: sửa trong script rồi chạy lại, không sửa thẳng file xlsx
hardware/NILM_Board/            dự án KiCad 10 (xem README.md): tạo lại bằng scripts/build_all.py,
                                file chế tạo ở output/fab/. Mạch 145×98 mm, 1 mặt, không dây nối.
                                Từ 10/12/2026 có chỉnh tay trong KiCad chưa chép vào script: KHÔNG chạy build_all.py
.claude/skills/kitherm-pcb-thermal/   skill mô phỏng nhiệt PCB bằng KiTherm
```

## Công cụ trên máy
- KiCad 10.0.6 ở `E:\Kicad`:
  - `bin\kicad-cli.exe` dùng cho ERC/DRC và xuất file.
  - `bin\python.exe` có module pcbnew.
- STM32CubeIDE 2.3.0, CubeMX 6.19.
  - arm-none-eabi-gcc 14.3 nằm trong `plugins\...gnu-tools-for-stm32.14.3...\tools\bin` của CubeIDE.
  - CMake 4.4 và Ninja có sẵn trong `plugins\` của CubeIDE (build.py dùng các bản này, tìm qua
    `firmware/NILM_FW/tools/toolchain.py`); bản dự phòng ở `E:\PlatformIO\core\packages\tool-cmake` và `tool-ninja`.
  - CubeMX CLI: chỉ chạy qua `firmware/NILM_FW/tools/cubemx_regen.py` (sao lưu, script 3 lệnh, kiểm A1).
    `STM32CubeMX.exe -q <script>` trả về ngay; javaw sinh code xong sau ~40 s.
- MSYS2 GCC 15.2 ở `C:\msys64\ucrt64\bin` (không có trong PATH): dùng cho test C chạy trên PC.
- Python 3.11 có openpyxl, python-docx, python-pptx, pyserial, numpy, matplotlib. Không có pytest, scipy, sklearn.
- uv và git đã có.
- KiTherm 0.2.0 đã cài ngày 5/12/2026 (người dùng đồng ý): `uv tool install "kitherm[all] @ git+https://github.com/samerps/KiTherm"`,
  lệnh `kitherm` ở `C:\Users\THANH\.local\bin`. Có NumPy, SciPy, Gmsh 4.15, SPARTA (GPU MX330); kicad-cli trỏ tới
  `E:\Kicad\bin\kicad-cli.exe` trong `~/.config/kicad_thermal/settings.json`. Cấu hình mô phỏng: `hardware/NILM_Board/NILM_Board.thermal.json`,
  do `hardware/NILM_Board/scripts/thermal_cases.py` ghi (7 ca, `--run` để chạy). Kết quả 6/12 ở `sim/ket_qua/kitherm_2026-12-06/`.
  GPU MX330 chỉ 1,92 GiB nên lưới phải để thô (fine 0.3 / copper 1 / max 5, bật `per_part`, khoảng 110 nghìn nút, giải khoảng 1 phút).
  Biên đối lưu tự nhiên phải có `emissivity` 0,9. Thiếu bức xạ thì U1 nóng hơn thực tế khoảng 8 °C.
  Bổ sung 6/12/2026 (người dùng yêu cầu "cài đầy đủ"):
  - Thư viện mô hình 3D có sẵn của KiCad: `model_dirs` → `E:\Kicad\share\kicad\3dmodels`.
    Từ 10/12/2026, 41/45 footprint trên mạch có mô hình 3D, chỉ thiếu lỗ vít H1–H4 (bảng `MODELS` trong
    `scripts/gen_lib.py`, cộng các mô hình nhóm gắn trong KiCad; xem README mạch mục 12). Mô hình tự vẽ hoặc tự tải lưu ở
    `hardware/NILM_Board/lib/NILM.3dshapes/` (J1 ổ C8 do `scripts/gen_3d.py` tạo, J2 `pj-307.step`).
    Nguồn nhiệt trong KiTherm vẫn dùng khối thân khai báo trong `thermal_cases.py`, không dùng mô hình 3D.
  - Elmer 26.1 (bản zip, không GUI, không MPI, tải từ mirror funet của CSC) giải nén ở `E:\Elmer\Elmer-26.1`,
    khai báo `elmer_bin`. Chỉ dùng khi chọn Solver = Elmer; mặc định vẫn là SPARTA.
    Gỡ: xóa thư mục `E:\Elmer` và khóa `elmer_bin` trong settings.json. Bản cấu hình cũ: `settings.json.bak_0612`.

## Quy ước làm việc
- Dụng cụ đo chỉ có đồng hồ vạn năng. Dùng ADC + Python thay cho oscilloscope.
- UART 115200 không đủ để gửi liên tục (cần khoảng 12,8 KB/s). Chụp từng đợt vào RAM rồi gửi, hoặc
  nâng tốc độ lên 460800.
- 220 V KHÔNG được đưa lên breadboard. Ở vòng 1, biến áp và cầu chì nằm trong hộp riêng, chỉ đưa 9 VAC ra
  breadboard.
- Code người dùng đặt trong vùng USER CODE BEGIN/END để CubeMX sinh lại code không bị mất.
- Hỏi người dùng trước khi tải hoặc cài bất cứ thứ gì.
- Khi trả lời: viết tiếng Việt, nêu sai sót trước, gắn mức tin cậy [Chắc chắn] / [Có khả năng cao] /
  [Ước đoán].
- Trao đổi cho tới khi người dùng nói "làm" thì mới làm.
