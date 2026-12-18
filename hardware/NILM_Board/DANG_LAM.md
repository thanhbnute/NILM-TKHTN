# Mạch in NILM: việc còn mở và lưu ý (cập nhật 18/12/2026)

Mạch đã làm xong và đang chạy với 220 V. Các việc đã xong trước đó (bố trí khối A–E, đổi J1/J2/BT1, sửa footprint
nút nhấn, mô hình 3D, mô phỏng ngspice/Proteus, mua linh kiện, Mốc 1) đã xóa khỏi file này; xem `git log` và
`README.md`. Số liệu mô phỏng dùng cho báo cáo ở `sim/ket_qua/README.md`.

## Còn mở
1. Đo thời gian giữ nguồn thật khi mất điện. `docs/00` ghi ≥ 44 ms (tính tay); Proteus ra khoảng 56–58 ms ở 198 V,
   100 mA. Nhóm chốt 5/12: đo trên mạch thật rồi mới hiệu chỉnh con số này.

## An toàn 220 V (bắt buộc)
- 220 V **không** đưa lên breadboard.
- Mọi chỗ mang điện lưới phải nằm trong hộp kín **trước khi** cắm điện:
  - J1, J3 (kể cả khi bỏ trống J3: 2 pad vẫn có 220 V);
  - sơ cấp T1, T2; F1, RV1;
  - chỗ tách dây L để kẹp CT;
  - phía đo của PZEM.
- Sửa hay đo lại thì rút phích trước. Chờ khoảng 1 phút để tụ C1 2200 µF xả.
- Cắm điện lần đầu: lắp cầu chì 0,2 A F (không thay bằng dây đồng), cắm qua ổ có CB/RCD. Đứng xa, không chạm mạch.
- Trước khi lắp: đo bằng đồng hồ vạn năng (thang Ω lớn nhất) giữa sơ cấp và thứ cấp của T1, T2, phải không thông.
  Khi đã cắm điện, chỉ chạm vào phần hạ áp (UART, ST-Link, nút), và chỉ khi hộp đã đóng.
- Không nối mass PC (USB) vào bất kỳ điểm nào phía 220 V.

## Cảnh báo
1. **(10/12) Không chạy `build_all.py`, `gen_sch.py`, `gen_pcb.py`**: file KiCad có chỉnh tay chưa chép vào script
   (dây 220 V 2,5 mm, J2 PJ-307, J7). Muốn dùng lại script thì phải chép các chỉnh tay đó vào bảng trước.
2. KiCad đã đóng (5/12). Từ nay mở KiCad chỉ để xem; không bấm F8 rồi lưu, không lưu đè file do script tạo.
3. **Sửa BOM thì sửa trong `bom/build_bom.py`** rồi chạy lại `py -3.11 bom\build_bom.py`. Không sửa thẳng file
   xlsx: lần chạy sau sẽ đè mất. Script đã khớp với file từ 6/12/2026. Chạy thử ra file khác bằng `--out`.

## Bản lưu
| Bản | Nội dung |
|---|---|
| `backup/2026-12-04_1615_dang-lam/` | Trạng thái 4/12 lúc 16:15, trước khi đổi J2 và BT1 |
| `backup/NILM_Board_ban-tay_2026-12-04_1505.kicad_pcb` | Bản nhóm vẽ tay |
| `backup/BOM_NILM_2026-12-05_truoc-doi-J2-BT1.xlsx` | BOM trước khi sửa ngày 5/12 |
| `backup/BOM_NILM_2026-12-05_truoc-doi-C9C10.xlsx` | BOM trước khi đổi C9/C10 sang tụ film |
| `backup/2026-12-05_truoc-noi-day-sch/` | Schematic (kiểu nhãn), `gen_sch.py`, PCB, `.kicad_pro`, PDF trước khi vẽ lại bằng dây nối |
| `backup/2026-12-06_truoc-sua-SW-3D/` | PCB, schematic, dự án, `lib/`, `output/`, `gen_lib.py` trước khi sửa footprint nút nhấn và gắn mô hình 3D (md5 ở `md5_truoc.txt`) |
| `backup/BOM_NILM_2026-12-06_truoc-dong-bo-script.xlsx` | BOM trước khi tạo lại bằng script ngày 6/12 |
| `backup/build_bom_2026-12-06_truoc-dong-bo.py` | Script BOM cũ (nội dung ngày 4/12) |
| `backup/2026-12-10_truoc-doi-J1-C8/` | Schematic, PCB (bản nhóm sửa tay lúc 09:46 ngày 10/12), dự án, `lib/`, `scripts/`, README, DANG_LAM, CLAUDE.md, BOM và `build_bom.py` trước khi đổi J1 sang ổ C8 (md5 ở `md5_truoc.txt`) |
| `backup/2026-12-10_truoc-3D-J1-J2/` | PCB, `lib/`, `gen_lib.py`, `build_all.py`, README, DANG_LAM, CLAUDE.md trước khi gắn mô hình 3D cho J1, J2 (md5 ở `md5_truoc.txt`) |
| `backup/2026-12-06_truoc-sua-bien-ap/` | PCB, schematic, dự án, `lib/` (có footprint R25mm cũ), `output/`, `gen_lib.py`, `gen_sch.py`, `gen_pcb.py`, `thermal_cases.py`, `.thermal.json`, BOM và `build_bom.py` trước khi sửa footprint biến áp (md5 ở `md5_truoc.txt`) |
