# Mạch in NILM_Board (KiCad 10)

Mạch chung cho PA chính (tự đo) và PA dự phòng (PZEM-004T). Mọi file KiCad được **tạo bằng script**
trong `scripts/`, không vẽ tay.

> **Cảnh báo (10/12/2026):** schematic và mạch in hiện có chỉnh tay trong KiCad **chưa chép vào script**: dây 220 V
> vẽ lại rộng 2,5 mm, J2 đổi sang jack PJ-307, J7 dời chỗ và đổi thứ tự chân (11/12), mục 11. **Không chạy `build_all.py` / `gen_pcb.py` /
> `gen_sch.py`** cho tới khi chép xong, nếu không các chỉnh tay đó sẽ mất. Ổ C8 của J1 (10/12) đã sửa thẳng trên
> mạch in và đồng thời đưa vào script. Thư mục `output/fab/` vẫn là bản ngày 6/12, chưa có J1 ổ C8 và J2 jack.

## 1. Trạng thái (6/12/2026)

| Mục | Kết quả |
|---|---|
| Kích thước | 145 × 98 mm, 1 mặt đồng (B.Cu), linh kiện xuyên lỗ, 48 ký hiệu (kể cả 4 lỗ vít M3) |
| ERC | 0 lỗi (`output/erc.rpt`) |
| DRC | 6/12: 0 vi phạm, 0 chân chưa nối, 0 lệch schematic–PCB (`output/drc.rpt`). 10/12: 5 vi phạm `drill_out_of_range`, đều ở 5 lỗ chốt nhựa Ø0,762 mm của J2 (footprint PJ-307 của KiCad, nhỏ hơn luật khoan 0,8 mm); 0 chân chưa nối, 0 lệch schematic |
| Dây nối (jumper) | Không có. GND liền bằng vùng đồng, không dựa vào GND bên trong Blue Pill (đã thử bỏ khai báo nối sẵn của module: chỉ còn +3V3 chân 20–38, vốn là ngõ ra 3V3 của module) |
| Cách ly 220 V | Đồng 220 V (net L, N, L_F) cách mọi đồng hạ áp ≥ 6 mm, giữa L và N ≥ 2 mm. Luật DRC riêng trong `NILM_Board.kicad_dru`. Đã thử âm: đặt cố ý 1 vết GND cách N 3 mm thì DRC báo lỗi đúng luật 6 mm |
| Đổ đồng | GND phủ toàn vùng hạ áp (bên phải đường chấm lụa x = 43 mm). Vùng 220 V không đổ đồng |
| Vết đồng | 220 V: 2,5 mm (nhóm vẽ lại; 3 đoạn L_F còn 2,0 mm). Nguồn (AC1, AC2, VRAW, +5V): 1,5 mm. Tín hiệu: 1,0 mm. Khe hở tối thiểu 0,6 mm |

**Bố trí (nhìn từ mặt linh kiện), chia khối theo schematic, tín hiệu chạy trái → phải:**
- Bên trái là vùng 220 V, giữ nguyên như nhóm vẽ tay ngày 4/12/2026: J1 (vào, từ 10/12 là ổ cắm AC hình số 8
  C8, mặt bích chìa ra ngoài mép trái), F1, RV1, J3 (ra PZEM), sơ cấp T1 và T2.
- Bên phải là vùng hạ áp, có nhãn khối A–E và vạch đứt phân khối trên lụa:
  - **B. Đo áp** (dải trên): T1 → R1 → C9, D6 → R2 → D5 → TP1 → PA0; cụm VMID_V (R6, R5, C3) ở cột sát Blue Pill.
  - **J2 (CT)** ở mép trên: từ 10/12 là jack 3,5 mm PJ-307 hàn mạch (nhóm sửa trong KiCad), cắm thẳng phích của
    CT; 2 dây CT chui dưới thân R1 xuống khối C, không cần dây nối.
  - **BT1** (đế pin CR2032 hàn mạch) ở dải trên, giữa J2 và cụm VMID_V.
  - **C. Đo dòng** (dải giữa): R3 → R4 → C10 → D8, D7 → TP2 → PA1; cụm VMID_I (R8, C4, R7) bên dưới.
  - **A. Nguồn** (dải dưới): cầu D3 D1 D2 D4 → C1 → C5 → U1 → C6 → C2 → +5V.
  - **D. MCU**: Blue Pill dựng dọc, USB hướng xuống. **E. Giao tiếp**: J7 OLED góc trên phải, J6 UART và 2 nút
    mép phải, J5 PZEM dưới đầu USB.
- T1 (trên) là biến áp đo áp, T2 (dưới) là biến áp nguồn.

## 2. File

| File | Dùng để |
|---|---|
| `NILM_Board.kicad_pro` | Mở dự án bằng KiCad 10. Thư viện riêng `NILM` nằm trong `lib/`, đã khai báo theo dự án |
| `output/fab/NILM_InUi_BCu_1-1.pdf` | **Bản in ủi** mặt đồng: 1:1, không lật, đen trắng, có chấm tâm lỗ khoan |
| `output/fab/NILM_LapRap_MatTren.pdf` | Sơ đồ lắp ráp mặt trên, phóng vừa A4: ký hiệu, giá trị, dây nối nếu có (màu đỏ) |
| `output/fab/DayNoi_W.txt` | Danh sách dây nối kèm toạ độ. Bản hiện tại: không có dây nối |
| `output/fab/NILM_Schematic.pdf` | Schematic (A3): dây nối thật giữa các chân, tên net ghi trên dây, chia khối A–E |
| `output/fab/gerber/` | Gerber, file khoan, bản đồ lỗ, `drill_report.txt` (chỉ cần nếu đặt xưởng làm) |
| `output/fab/render_top.png`, `render_bottom.png` | Ảnh 3D 2 mặt. Từ 6/12/2026, 35/48 linh kiện có mô hình 3D (mục 12) |
| `output/pcb_preview.png` | Ảnh xem nhanh đường dây: đỏ = 220 V, xanh lá = GND, cam = đồng B.Cu, xanh dương = dây nối |
| `output/erc.rpt`, `output/drc.rpt` | Báo cáo kiểm tra |
| `NILM_Board.thermal.json` | Cấu hình mô phỏng nhiệt KiTherm. File này do `scripts/thermal_cases.py` ghi, đang để ở ca `xau_nhat_tan_nhom`. Bản ngày 5/12 lưu ở `.bak_0612` |
| `scripts/thermal_cases.py` | Tạo 7 ca mô phỏng nhiệt (điển hình, xấu nhất, có hoặc không có tản nhôm và biến áp) và chạy KiTherm (`--run`). Chỉ ghi file `.thermal.json`, không đụng tới mạch in |
| `scripts/thermal_parts.py` | Đọc nhiệt độ mạch in dưới từng linh kiện từ kết quả KiTherm. Chạy bằng Python của KiTherm (xem docstring) |
| `thermal_sim/` | Kết quả KiTherm (lưới, VTU, báo cáo), khoảng 500 MB, không nộp. Bảng kết quả và ảnh ở `sim/ket_qua/kitherm_2026-12-06/` |

## 3. Tạo lại

```
cd E:\TK-HTN\Project-TKHTN\hardware\NILM_Board
E:\Kicad\bin\python.exe scripts\build_all.py
```

- Một lệnh chạy hết: thư viện → schematic → ERC → netlist → so netlist → PCB (đặt linh kiện, đi dây) → DRC (đổ
  lại đồng) → xuất file. Dừng ngay khi có lỗi. Mất khoảng 30 giây.
- **Lệnh này ghi đè schematic và PCB.** Muốn thay đổi thì sửa script rồi chạy lại:

| Muốn đổi | Sửa ở |
|---|---|
| Vị trí, góc xoay linh kiện | Bảng `PLACE` trong `scripts/gen_pcb.py` |
| Thứ tự đi dây, độ rộng vết, khe hở | `ROUTE_ORDER`, `track_width()`, `clearance()` trong `scripts/gen_pcb.py` |
| Footprint (khoảng cách chân, cỡ lỗ) | `scripts/gen_lib.py` |
| Net của từng chân, giá trị linh kiện | Bảng linh kiện (`add(...)`) trong `scripts/gen_sch.py` |
| Hình vẽ schematic: vị trí ký hiệu, đường dây, nhãn tên net | Toạ độ trong `add(...)`, các bảng `WIRES`, `LABELS`, `POWER` trong `scripts/gen_sch.py` |
| Luật DRC, net class | `write_project_files()` trong `scripts/gen_sch.py` |

Nếu chỉ sửa hình vẽ schematic (không đổi net) thì không cần tạo lại mạch in. Chạy riêng phần schematic:

```
python scripts\gen_sch.py
E:\Kicad\bin\kicad-cli.exe sch upgrade NILM_Board.kicad_sch
E:\Kicad\bin\kicad-cli.exe sch erc --severity-all -o output\erc.rpt NILM_Board.kicad_sch
E:\Kicad\bin\kicad-cli.exe sch export netlist --format kicadxml -o output\NILM_Board.xml NILM_Board.kicad_sch
python scripts\check_netlist.py
E:\Kicad\bin\kicad-cli.exe pcb drc --schematic-parity -o output\drc_kiem.rpt NILM_Board.kicad_pcb
E:\Kicad\bin\kicad-cli.exe sch export pdf -o output\fab\NILM_Schematic.pdf NILM_Board.kicad_sch
```

- `gen_sch.py` tự dò dây trước khi ghi file. Nó dừng nếu có chân sai net, chân chưa nối, dây cắt chéo hoặc dây bỏ lửng.
- Lệnh DRC ở trên không có `--save-board`, nên không ghi gì vào mạch in. Nó chỉ báo lệch schematic–PCB, phải bằng 0.

Nếu buộc phải sửa tay trong KiCad, ghi lại ở mục 11 và **không chạy lại** `build_all.py` cho tới khi đã chép phần sửa
vào script (`PLACE`, `USER_HV_TRACKS`, `REF_POS`, `ROUTE_GUIDES` trong `gen_pcb.py`).

**Đừng bấm F8 (Update PCB from Schematic) rồi lưu đè**: mạch do script tạo; F8 chỉ dùng để xem, không cần.

## 4. Kiểm 1:1 với linh kiện thật — bắt buộc trước khi ủi

1. In `NILM_InUi_BCu_1-1.pdf` ở tỉ lệ **100 %**: tắt "Fit to page", chọn "Actual size".
2. Đo khung mạch trên giấy phải đúng 145 × 98 mm.
3. Đặt linh kiện thật lên giấy, chân phải trùng tâm pad.

| Linh kiện | Giả định của footprint | Tin cậy | Nếu lệch |
|---|---|---|---|
| T1, T2: biến áp 220VAC/9VAC 200mA | Footprint `Transformer_EI35_2x5_P5.0mm_R21mm`, lấy theo ảnh của shop (6/12/2026):<br>- thân 30 × 35 mm, cao 32 mm; 2 hàng chân cách 21 mm;<br>- **220 V (cuộn đỏ): hàng 3 chân bên trái**, ở 0 – 9,5 – 19 mm;<br>- 9 V: hàng 5 chân bước 5 mm bên phải.<br>Chỉ hàn chân đầu và cuối mỗi hàng; các chân giữa đi qua lỗ không mạ (Ø2,0 bên 220 V, Ø2,4 bên 9 V, có vòng cấm đồng bán kính 2,5 mm).<br>Pad oval cho phép khoan lệch: pad 220 V dài theo hàng (chân ở 0/19 hoặc 1/20 mm); pad 9 V dài theo chiều ngang (2 hàng cách 21–22,4 mm). Khoan theo chân thật, không theo chấm tâm | [Có khả năng cao] theo ảnh, chưa đo hàng thật | Sửa `Transformer_EI35…R21mm` trong `gen_lib.py`. Hàng 220 V phải giữ ở x = 30 mm (dây 220 V vẽ tay nối vào đó) |
| F1: đế cầu chì BLX-B | Mỗi kẹp 1 chân, 2 chân cách 22,6 mm. Pad oval 5 × 3 mm chịu được lệch khoảng ±1 mm | [Ước đoán] | Sửa `Fuseholder_5x20_BLX-B…` |
| U2: Blue Pill | 2 hàng cách 15,24 mm. Chân 1 (PB12) ở đầu USB. Nhìn từ trên: hàng PB12…3V3 bên phải, hàng VBAT…GND bên trái, USB hướng xuống mép dưới | [Có khả năng cao] | Đối chiếu nhãn in trên module |
| J1: ổ cắm AC hình số 8 (C8) hàn PCB 90° (10/12/2026) | Footprint `IEC_C8_Inlet_RightAngle_P12.2mm`. 2 chân dẹt 1,2 × 0,6 mm cách nhau 12,2 mm (tâm chân, người dùng xác nhận; số 12,6 trên bản vẽ shop đo lệch ra 2 bên). Lỗ Ø1,6, pad oval 4,0 × 3,2 mm. Tâm pad cách mép trái 4,5 mm, mặt bích nằm ngoài mép mạch, miệng ổ quay ra mép trái. Pad L (y 16) thẳng hàng F1 | Bước chân [Chắc chắn]. Khoảng cách mặt bích → hàng chân: bản vẽ không ghi, **chưa đo** | Chân thật nằm sâu hơn 4,5 mm (khả năng cao) thì thân ổ chìa ra ngoài mép, vẫn lắp được, cần vỏ hộp đỡ mặt bích. Chỉ khi mặt bích cách chân < 4,5 mm mới phải sửa (mặt bích thấp hơn đáy thân khoảng 1,2 mm sẽ cấn mặt mạch) |
| J2: jack 3,5 mm PJ-307 (nhóm đổi 10/12/2026) | Footprint `Connector_Audio:PJ-307` của KiCad (theo PJ-307C của Boom), pad oval 2,5 × 1,8 mm, lỗ oval 1,7 × 0,9 mm, 5 lỗ chốt nhựa Ø0,762 mm. T → CT_P, S → VMID_I; TN, R, RN để trống | [Có khả năng cao] | Jack Thegioiic (mã IC3234) là hàng OEM: đo thứ tự chân và chốt (mục 10) |
| J3: domino KF301 | Bước 5,08 mm, quay miệng ra mép trái | [Chắc chắn] | |
| BT1: đế pin CR2032 xuyên lỗ (Thegioiic, 24,3 × 22,1 × 8,7 mm) | 2 chân cách 20,6 mm: + ở tai kẹp (pad vuông, dưới), − ở lò xo đáy (trên). Đế cùng kiểu có khoảng chân 20,5–20,8 mm; pad oval 4,2 mm chịu lệch ±0,6 mm | [Ước đoán] | Nếu chân lệch ít: khoan lệch trong pad oval. Lệch nhiều: sửa `BatteryHolder_CR2032…` trong `gen_lib.py` |
| U1: L7805CV có tản | Lỗ Ø1,1. Tản nhôm kẹp phía sau lưng (phía trên trong hình), chừa khoảng 15 × 10 mm | [Có khả năng cao] | |
| C1: 2200 µF/25 V | Đường kính 13 mm, bước 5 mm | [Có khả năng cao] | |
| RV1: 07D471K | Bước 5 mm | [Có khả năng cao] | |

**Kiểm chiều in.**
- Góc dưới-trái vùng 220 V có chữ đồng `NILM v1.0 B.Cu`. Trên giấy, chữ này phải **đọc ngược**.
- Sau khi ủi và ăn mòn, nhìn vào mặt đồng thì chữ đọc xuôi.
- Nếu chữ trên giấy đọc xuôi là in sai: đã bật lật hình trong máy in.

## 5. Làm mạch

1. In bằng máy in **laser** lên giấy bóng (giấy decal hoặc giấy in ảnh), 100 %, độ đậm tối đa.
2. Kiểm bản in:
   - vết 1,0 mm và khe 0,6 mm không dính nhau;
   - vùng GND đen đặc;
   - chữ đồng đọc ngược.
3. Ủi, ngâm giấy, bóc, rồi tô lại chỗ mực bị hở bằng bút lông dầu. Ăn mòn xong rửa sạch mực.
4. Khoan. Chấm trắng giữa pad là tâm lỗ. Cỡ lỗ trong file (`drill_report.txt`):

| Lỗ | Số lỗ | Cho |
|---|---|---|
| 0,8 mm | 40 | Điện trở, tụ nhỏ, 1N4148, tụ hóa D5 |
| 0,9 mm | 2 | R3 (burden 1/2 W, chân to hơn) |
| 1,0 mm | 66 | Blue Pill, header, nút nhấn, điểm đo, MOV RV1, tụ C1 |
| 1,1 mm | 11 | L7805, 1N4007 |
| 1,3 mm | 10 | Chân biến áp, domino KF301 J3 |
| 1,5 mm | 4 | Đế cầu chì (2 lỗ), đế pin BT1 (2 lỗ) |
| 1,6 mm | 2 | Ổ C8 J1 (chân dẹt 1,2 × 0,6 mm, đường chéo khoảng 1,34 mm) |
| 0,9 mm oval 1,7 × 0,9 | 5 | Jack PJ-307 J2: khoan tròn 1,0–1,2 mm theo chân thật |
| 0,762 mm | 5 | Lỗ chốt nhựa của J2: khoan theo chốt thật (thường to hơn), hoặc cắt chốt |
| 2,0 mm | 2 | Lỗ không mạ cho chân giữa hàng 220 V của T1, T2 |
| 2,4 mm | 6 | Lỗ không mạ cho 3 chân giữa hàng 9 V của T1, T2 |
| 3,2 mm | 4 | Lỗ vít M3 |

Bảng trên tính theo mạch ngày 10/12/2026 (`kicad-cli pcb export drill`). Lỗ biến áp: đặt biến áp thật lên mạch đã ăn mòn, đánh dấu đúng chỗ từng chân rồi mới khoan. Pad và lỗ biến áp
được làm rộng hơn chân để chịu sai lệch của ảnh shop (mục 4), nên chấm tâm chưa chắc trùng chân thật.

5. Kiểm mạch trần bằng đồng hồ vạn năng, chế độ thông mạch:
   - L–N, +5V–GND, +3V3–GND, VRAW–GND **không** được thông;
   - mọi chân GND phải thông với nhau (không có dây nối nào phải hàn thêm).

## 6. Lắp ráp

1. Hàn linh kiện thấp đến cao (không có dây nối):
   - điện trở, diode (2 dây CT chạy ở mặt đồng ngay dưới R1, khác mặt với thân R1 nên hàn R1 sát mạch bình thường);
   - tụ nhỏ, nút, header, hàng rào cái;
   - tụ hóa, L7805 và tản, đế pin BT1 (chưa lắp pin);
   - jack J2, ổ C8 J1, domino J3, đế cầu chì, biến áp.
2. Blue Pill:
   - hàn hàng rào cái 2 × 20 lên mạch;
   - header SWD 4 chân trên module hàn **thẳng đứng**, để dây ST-Link cắm từ trên xuống, không vướng J7 và J6.
3. **Lần cấp điện đầu tiên, chưa cắm Blue Pill:**
   - cắm điện qua 1 bóng đèn sợi đốt 40–60 W mắc nối tiếp; nếu chập, bóng sáng mạnh và hạn dòng;
   - mạch đặt trong hộp, không chạm vùng 220 V.
   - Đo: VRAW khoảng 12–16 V DC (gần như không tải nên cao hơn danh định 9 VAC × 1,41), +5V = 4,8–5,2 V.
4. Trước khi cắm Blue Pill: đo điện trở giữa chân **VB** và chân **3.3** trên module, phải **không thông**.
   [Ước đoán] Nếu một bản Blue Pill nối thẳng VB vào 3V3 thì pin CR2032 sẽ bị nạp ngược: khi đó không lắp pin.
5. Cắt điện, cắm Blue Pill, lắp pin CR2032 (mặt + hướng lên, áp vào tai kẹp), cấp điện lại. Đo:

| Điểm | Giá trị |
|---|---|
| +3V3 | Khoảng 3,3 V |
| VMID_V, VMID_I | Khoảng 1,65 V |
| TP1 (ADC_V), DC | Khoảng 1,55 V |
| TP2 (ADC_I), DC | Khoảng 1,65 V |
| TP3 | GND, dùng làm chuẩn khi đo |
| VBAT (chân + của BT1) | Khoảng 3 V |

6. **CT:** cắm jack SCT-013-000 thẳng vào J2 **trước** khi kẹp quanh dây đang có tải; tháo
   thì gỡ kẹp trước, rút jack sau. [Có khả năng cao] CT ngõ ra dòng mà bị hở mạch có thể sinh điện áp cao ở 2 đầu
   dây. Kẹp quanh **1 dây** (L hoặc N), không kẹp cả dây đôi.

## 7. Dây nối (jumper)

Bản hiện tại **không cần dây nối**. Bản bố trí trước (4/12/2026) có 3 dây GND W1–W3, nay đã bỏ.
Nếu sau này chạy lại script mà router cần dây nối, danh sách và toạ độ nằm ở `output/fab/DayNoi_W.txt`
(dây đồng có bọc 0,5–0,6 mm, hàn ở mặt linh kiện).

## 8. Thứ tự chân đầu nối

"Trái → phải" là khi nhìn từ mặt linh kiện, mạch đặt như hình (vùng 220 V bên trái).

| Đầu nối | Chân theo số | Trên mạch | Ghi chú |
|---|---|---|---|
| J1 AC IN (220 V vào), ổ C8 | 1 = N, 2 = L | L ở trên, N ở dưới; có nhãn L/N trên lụa | Cắm dây nguồn đầu C7 (hình số 8) từ mép trái. C7 và phích US không phân cực, nên L và N có thể đảo. Về an toàn không sao: cả 2 cực đều coi là 220 V, cầu chì vẫn nối tiếp sơ cấp. Về đo: đảo phích của J1 làm đổi dấu V, nên đổi dấu P **mỗi lần cắm**. Nếu J1 lấy điện từ chính ổ kéo dài có kẹp CT thì đảo phích ổ kéo dài làm đổi dấu cả V lẫn I, P giữ nguyên. Firmware không được coi dấu P là cố định (mục 10.4) |
| J3 PZEM AC (220 V ra PZEM) | 1 = N, 2 = L sau cầu chì | L ở trên, N ở dưới | Chỉ dùng khi chạy PZEM |
| J2 CT (mép trên), jack PJ-307 | T = CT_P, S = VMID_I; TN, R, RN để trống | Miệng jack quay ra mép trên | Cắm thẳng phích 3,5 mm của SCT-013-000: đầu mũi (tip) và thân (sleeve); vòng giữa (ring) không nối. Rút phích ra thì R3 vẫn giữ CT_P bằng VMID_I (ADC đọc 0 A) |
| J5 PZEM TTL | 1 = +5V, 2 = RX của PZEM (← PB10), 3 = TX của PZEM (→ PB11), 4 = GND | Trái → phải: GND, TX, RX, +5V | Nối dupont theo nhãn in trên PZEM |
| J6 UART (CP2102) | 1 = GND, 2 = TX của MCU (PA9), 3 = RX của MCU (PA10) | Trái → phải: chân 3, 2, 1 | PA9 → RX của CP2102; TX của CP2102 → PA10; GND chung |
| J7 OLED (từ 11/12/2026) | 1 = +3V3, 2 = GND, 3 = SCL (PB6), 4 = SDA (PB7) | Trái → phải: SDA, SCL, GND, +3V3 (pad vuông = chân 1, bên phải) | Khớp module SSD1306 0,96" xếp chân **VCC–GND–SCL–SDA** (module nhóm mua): dây bus cái–cái 4 chân nối thẳng chân 1 ↔ VCC, …, chân 4 ↔ SDA. Cắm ngược dây thì module không có nguồn, không chập nguồn. Chữ lụa không có trên mạch ủi: chấm bút lông "VCC" cạnh pad vuông. Module xếp chân kiểu khác (ví dụ GND–VCC–SCL–SDA) thì **không** cắm thẳng dây bus, nối từng dây theo nhãn |
| BT1 đế pin CR2032 | 1 = + (VBAT), 2 = − (GND) | + (tai kẹp, pad vuông) ở dưới, − ở trên | Hàn thẳng lên mạch. Pin đặt mặt + hướng lên |
| SW1 Học (PB12), SW2 Chọn (PB13) | — | SW1 ở mép phải, SW2 ở dưới | Tụ 100 nF chống dội (C7, C8) đặt cạnh nút |

## 9. An toàn

- Vùng bên trái đường chấm trên lụa (nhãn "220 VAC – NGUY HIEM") mang điện lưới. Khi đang cắm điện,
  **không chạm** vào vùng này và mặt hàn bên dưới nó.
- Chỉ cấp điện khi mạch nằm trong hộp có nắp. Luôn có 2 người. Đo xong mới rút điện.
- Hai lỗ vít bên trái nằm trong vùng 220 V; vòng cấm đồng quanh lỗ bán kính 8 mm. Dùng vít nhựa hoặc trụ đồng
  không nối đất ra vỏ kim loại.
- Không thay cầu chì lớn hơn 0,25 A.

## 10. Giả định cần kiểm khi có linh kiện

1. Biến áp T1, T2 (footprint lấy theo ảnh shop, chưa đo hàng thật). [Có khả năng cao]
   - Cuộn 220 V là hàng 3 chân. Đo điện trở: cuộn 220 V lớn hơn cuộn 9 V nhiều lần.
   - Khoảng cách tâm 2 hàng chân (21 mm theo ảnh) và vị trí 3 chân hàng 220 V (0 – 9,5 – 19 mm theo ảnh).
   - **Chân giữa hàng 220 V** có thông với 2 chân đầu–cuối không. Không thông là chân giả, lắp bình thường. Nếu
     thông (điểm giữa cuộn 220 V), chân này mang điện lưới mà chỉ cách dây N vẽ tay của T1 khoảng 0,5–1 mm. Khi đó
     phải sửa dây N trước khi ủi.
   - 3 chân giữa hàng 9 V có thông với cuộn dây không. Đã có vòng cấm đồng nên chạm GND rất khó, nhưng vẫn nên biết.
   - Nhãn trên thân ghi mấy VA (ảnh shop có vẻ ghi 3 VA).
2. Khoảng cách chân đế cầu chì BLX-B. [Ước đoán]
3. Sơ đồ chân Blue Pill (đối chiếu nhãn trên module). [Có khả năng cao]
4. Pha của T1. Nếu P âm khi đo tải điện trở thì đảo dấu KI trong firmware hoặc lật chiều kẹp CT. Không cần
   sửa mạch.
5. Khoảng cách 2 chân đế pin BT1 (footprint 20,6 mm). [Ước đoán]
6. Phích CT và jack J2 (PJ-307). [Có khả năng cao]
   - Phích CT: đầu mũi – thân thông qua cuộn dây (vài chục đến hơn 100 Ω); vòng giữa hở với cả 2.
   - Jack PJ-307 của Thegioiic (hàng OEM), chưa cắm phích: T–TN thông, R–RN thông; cắm phích thì T–TN hở. Khác thế
     là thứ tự chân khác footprint `PJ-307` của KiCad, phải sửa footprint trước khi ủi.
   - Lỗ chốt nhựa trong footprint chỉ Ø0,762 mm: đo chốt thật rồi khoan theo chốt. Mô hình 3D `pj-307.step` (bên
     thứ ba) vẽ chốt Ø1,0 mm, dài 1 mm. Nếu chốt thật đúng 1 mm thì khoan lỗ 1,0 mm; khi đó cũng hết 5 lỗi DRC
     `drill_out_of_range`. [Ước đoán]
7. Chân VB của Blue Pill không nối thẳng vào 3.3 (mục 6). [Ước đoán]
9. Ổ C8 J1. [Ước đoán]
   - Khoảng cách tâm 2 chân: 12,2 mm (đã xác nhận theo bản vẽ). Đo lại trên hàng thật.
   - **Khoảng cách từ mặt sau mặt bích tới tâm hàng chân** và chiều sâu thân: bản vẽ shop không ghi. Mạch đặt tâm pad
     cách mép 4,5 mm; số đo phải ≥ 4,5 mm thì mặt bích mới nằm ngoài mép mạch. Đo ra lớn hơn nhiều thì thân ổ chìa
     ra ngoài mép, vẫn lắp được, nhưng phải khoét vỏ hộp đỡ mặt bích để cắm rút dây không đè lên 2 mối hàn.
   - **Khoảng cách từ tâm chân tới mặt sau thân phải ≤ 5,4 mm.** Courtyard đế cầu chì F1 bắt đầu cách tâm chân J1
     5,47 mm. Mô hình 3D (mục 12) giả định 4,8 mm, nên còn khoảng 0,7 mm. Ổ thật dài hơn thì phải dời F1 (vùng 220 V,
     cần nhóm đồng ý).
8. Nút nhấn 6×6 mm: khi không nhấn, đo thông mạch giữa 2 chân cách 6,5 mm, phải thông (cùng 1 lá kim loại).
   Footprint đã đánh số theo cách này từ 6/12/2026. Nếu nút thật lại thông giữa 2 chân cách 4,5 mm thì phải sửa lại
   footprint. [Có khả năng cao]

## 11. Sửa tay (ghi lại nếu có)

| Ngày | Người | Sửa gì | Đã đưa vào script chưa |
|---|---|---|---|
| 4/12/2026 | Nhóm | Vẽ lại vùng 220 V: vị trí J1, F1, RV1, J3, T1, T2 và 27 đoạn dây L, L_F, N | Rồi: `PLACE` + `USER_HV_TRACKS` trong `gen_pcb.py`. Bản vẽ tay lưu ở `backup/NILM_Board_ban-tay_2026-12-04_1505.kicad_pcb` |
| 5/12/2026 | Claude (theo yêu cầu) | J2 ra mép trên (đầu chuyển jack 3,5 mm); J8 (header pin có dây) đổi thành BT1 đế CR2032 hàn mạch; dời cụm VMID_V | Rồi (script) |
| 6/12/2026 | Claude (theo yêu cầu) | Sửa số pad footprint `SW_PUSH_6mm`: bản cũ làm chân BTN chập GND qua lá kim loại trong nút, nút luôn ở trạng thái nhấn. Gắn mô hình 3D (mục 12). Đi dây lại chỉ đổi net `/BTN_SEL`, `/CT_P`; vị trí linh kiện và vùng 220 V giữ nguyên | Rồi: `gen_lib.py`. Bản trước lưu ở `backup/2026-12-06_truoc-sua-SW-3D/` |
| 6/12/2026 | Claude (theo yêu cầu) | Footprint biến áp theo ảnh shop. Bản cũ đoán sai: 2 hàng cách 25 mm và hàng 5 chân là 220 V. Bản mới: 2 hàng cách 21 mm, hàng 3 chân là 220 V, pad oval, vòng cấm đồng quanh chân giữa hàng 9 V (`PIN_KEEP`). T1, T2 giữ vị trí; dây 220 V vẽ tay giữ nguyên; chỉ net `/AC1`, `/AC2`, `/V_SEC` đi lại | Rồi: `gen_lib.py`, `gen_pcb.py`. Bản trước lưu ở `backup/2026-12-06_truoc-sua-bien-ap/` |
| 10/12/2026 | Nhóm (trong KiCad) | Vẽ lại dây 220 V rộng 2,5 mm (23 đoạn); J2 đổi sang jack PJ-307 (symbol `AudioJack3_SwitchTR`, footprint `Connector_Audio:PJ-307`); J7 dời lên (121,96; 4,5) | **Chưa**: `USER_HV_TRACKS`, `PLACE`, `gen_sch.py` vẫn là bản cũ |
| 10/12/2026 | Claude (theo yêu cầu) | J1 đổi từ domino sang ổ C8 `IEC_C8_Inlet_RightAngle_P12.2mm`: thay footprint trực tiếp trên mạch in đã sửa tay (không tạo lại mạch), kéo dây L về pad mới, dây N vào pad mới bằng 1 đoạn 45°, bỏ 2 chữ lụa L/N cũ. Kết quả: ERC 0; DRC chỉ còn 5 lỗi lỗ chốt của J2 (có từ trước), 0 chưa nối, 0 lệch schematic | Rồi: `gen_lib.py`, `gen_sch.py`, `gen_pcb.py` (phần J1). Bản trước lưu ở `backup/2026-12-10_truoc-doi-J1-C8/` |
| 6–10/12/2026 | Nhóm (trong KiCad) | Gắn mô hình 3D cho BT1, F1, J3, RV1, J2 và board Blue Pill (U2) | **Chưa**: bảng `MODELS` trong `gen_lib.py` không có các mô hình này |
| 10/12/2026 | Claude (theo yêu cầu) | Gắn mô hình 3D cho J1 (VRML tự vẽ, `scripts/gen_3d.py`). J2: sửa Z của mô hình từ 1 về 0 mm, chép `pj-307.step` vào `lib/NILM.3dshapes/`. Sửa thẳng file chữ ở 3 chỗ; DRC không đổi | Rồi: `gen_3d.py`, `MODELS` trong `gen_lib.py` (J1). J2 dùng footprint chuẩn của KiCad nên mô hình chỉ nằm trên mạch. Bản trước lưu ở `backup/2026-12-10_truoc-3D-J1-J2/` |
| 11/12/2026 | Nhóm (trong KiCad) | Xóa đoạn dây +3V3 thừa 0,5 mm ở (102,5; 64,0). J7 cho khớp module OLED VCC–GND–SCL–SDA: schematic đổi J7.3 = SCL, J7.4 = SDA; mạch in xoay J7 −90° đặt ở (123,5; 7,0), dây +3V3 vòng phía trên header (y = 4) xuống x = 112,5 nối đường 3V3 ở y = 22, đi lại SDA/SCL. Claude kiểm: ERC 0; DRC (đổ lại vùng đồng trên bản sao, có so schematic) chỉ còn 5 lỗi lỗ chốt J2, 0 chưa nối, 0 lệch schematic; netlist chỉ khác J7.3/J7.4 | **Chưa**: `gen_sch.py`, `gen_pcb.py` vẫn là bản cũ |
| | | | |

## 12. Mô hình 3D

Các mô hình được khai báo trong bảng `MODELS` của `scripts/gen_lib.py` và lấy từ thư viện có sẵn của KiCad 10
(`${KICAD10_3DMODEL_DIR}`). Vị trí chân trong từng file STEP đã được đo và so với pad (6/12/2026).

| Linh kiện | Mô hình | Ghi chú |
|---|---|---|
| U2 Blue Pill | 2 × `PinSocket_1x20_P2.54mm_Vertical` | Chỉ có đế cắm, chưa có board Blue Pill. 40/40 chân khớp |
| C1, C2–C4 | `CP_Radial_D13.0mm_P5.00mm`, `CP_Radial_D5.0mm_P2.50mm` | Kéo theo trục z cho đúng chiều cao tụ thật: 21 mm và 12 mm |
| C5–C10 | `C_Disc_D5.0mm_W2.5mm_P5.00mm` | C9, C10 thật là tụ film, nhưng ảnh 3D có dáng tụ gốm vì dùng chung footprint |
| D1–D4, D5–D8 | `D_DO-41_SOD81…`, `D_DO-35_SOD27…` | |
| R1–R8 | `R_Axial_DIN0207…P10.16mm`, `R_Axial_DIN0309…P12.70mm` (R3) | |
| U1 | `TO-220-3_Vertical` | Không có tản nhôm |
| J5–J7 | `PinHeader_1x0n_P2.54mm_Vertical` | |
| SW1, SW2 | `SW_PUSH_6mm_H5mm` | Nút thật cao 6 mm, mô hình cao 5 mm |
| T1, T2 | `Transformer_CHK_EI30-2VA_1xSec`, kéo giãn | Thân đúng 30 × 35 × 32 mm theo ảnh shop. Chân trong mô hình giãn theo và lệch pad tới khoảng 1 mm; mô hình có 5 chân ở cả 2 hàng (biến áp thật: 3 chân bên 220 V). Chỉ dùng để xem thân |
| J1 ổ C8 (10/12) | `${KIPRJMOD}/lib/NILM.3dshapes/IEC_C8_Inlet_RightAngle_P12.2mm.wrl`, tự vẽ bằng `scripts/gen_3d.py` | Không có mô hình miễn phí khớp chân 12,2 mm. Kích thước theo bản vẽ shop; chiều sâu theo Qualtek 770W-X2/10, bản gốc mà hàng shop sao chép (mặt bích dày 1,7 mm, tổng 14,5 mm); mặt bích cách hàng chân 8 mm như F.Fab [Ước đoán]. VRML chỉ hiện trong 3D Viewer và ảnh render, không có trong STEP xuất ra |
| J2 jack PJ-307 (10/12) | `${KIPRJMOD}/lib/NILM.3dshapes/pj-307.step`, xoay (−90, 0, 90), dời (4,5; 6; 0) | File của bên thứ ba (nhóm tải, chưa rõ giấy phép). Đã kiểm bằng xuất STL: 5 chân và 5 chốt nhựa trùng pad và lỗ. Gắn thẳng trên mạch vì footprint là của KiCad, không qua `MODELS` |

**Nhóm gắn thêm trong KiCad (6–10/12), chưa có trong `MODELS`:** BT1 (`BAT-SMD_CR2032_C9900016310.wrl`), F1
(`Fuseholder_Cylinder-5x20mm_Schurter_0031_8201`), J3 (`TerminalBlock_Phoenix_MKDS-1,5-2-5.08`), RV1
(`RV_Disc_D9mm_W4.5mm_P5mm`), board Blue Pill trên U2 (`YAAJ_BluePill.step`, 87 MB). Hai file BT1 và Blue Pill nằm ở
thư mục cài KiCad (`E:\Kicad\share\kicad\3dmodels\`), không thuộc thư viện chuẩn, nên máy khác mở mạch sẽ không thấy.

**Để trống:** H1–H4 (lỗ vít). TP1–TP3 nay không còn trên mạch. Link tải tham khảo (chưa tải, chưa đo):
- Board Blue Pill: https://grabcad.com/library?query=stm32%20blue%20pill (cần đăng nhập GrabCAD).
- Đế CR2032 MYOUNG BS-07-A1BJ001, giống footprint nhất (khoảng chân 20,8 mm):
  https://lcsc.com/product-detail/Button-And-Strip-Battery-Connector_MYOUNG-BS-07-A1BJ001_C2979167.html
  (mô hình 3D lấy qua EasyEDA).
- KF301-5.0-2P: https://www.lcsc.com/product-detail/Screw-Terminal-Blocks_Cixi-Kefa-Elec-KF301-5-0-2P_C474881.html
- Đế cầu chì BLX-A-B: https://jlcpcb.com/partdetail/BLX-A-B/C41371862. Trang ghi khoảng chân 22,3 mm, footprint đang
  là 22,6 mm.

**Thêm mô hình tự tải** (từ 10/12 không chạy `build_all.py`, xem mục 11):
1. Lưu file `.step` vào `lib/NILM.3dshapes/`. Mô hình tự vẽ thì thêm hàm vào `scripts/gen_3d.py` rồi chạy script đó.
2. Thêm một dòng `mdl(f"{P3D}/<tên>.step", off=..., rot=...)` vào `MODELS` trong `gen_lib.py`, rồi chạy `gen_lib.py`.
3. Mạch in không tự nhận mô hình mới từ thư viện. Gắn vào từng linh kiện trong KiCad (Footprint Properties → 3D Models),
   hoặc sửa thẳng file `.kicad_pcb` khi KiCad đã đóng.
4. Mở 3D Viewer để kiểm chân có trùng lỗ không.

Quy ước: trục Y của 3D hướng lên, ngược trục y của mạch in; offset cộng sau khi xoay; rotate z = +90 là quay theo
chiều kim đồng hồ khi nhìn từ trên.
