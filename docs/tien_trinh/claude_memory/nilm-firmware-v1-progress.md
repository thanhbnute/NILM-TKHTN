---
name: nilm-firmware-v1-progress
description: "Firmware NILM v1 trên mạch 220 V; 14/12 đã nạp bản bù pha k Q14 + lưu cal 288215/8866/27264; Q sai theo tần số lưới (chưa sửa ở firmware); sổ Ruling ở docs/superpowers/plans/…-ledger.md"
metadata:
  node_type: memory
  type: project
  originSessionId: 18c9122d-9641-48ef-b6ce-11f6631d7de0
  modified: 2026-12-14T16:10:00.000Z
---

Firmware v1 (phân lớp + check_rules + BAN_GIAO tự sinh) xong 9/9 task, tự soát cuối ngày 12/12/2026 (không subagent).
Plan: docs/superpowers/plans/2026-12-12-firmware-v1.md. Ruling + 2 minor hoãn: docs/superpowers/plans/2026-12-12-firmware-v1-ledger.md.
Release: Flash 47188 B, RAM tĩnh 15984/16384 B (giới hạn C4 16 KB, chip 20 KB).

Đã nạp bản Release lên Blue Pill ngày 12/12/2026, người dùng đồng ý. Thông tin chip:
- ID 0x410, CPUID 0x411FC231, flash 64 KB.
- Rev A (hiếm gặp, có thể là chip nhái hoặc lô cũ).
- VDD đo qua ST-Link 3,03 V.
- ST-Link SN …0032. CP2102 nhận ở COM8.

Vòng thử A (Blue Pill rời, ST-Link cấp nguồn), các mục đều qua:
- 50 khung/s, ovr=0, to=0.
- Thanh ghi ADC dual, DMA, TIM3 3200 Hz đều đúng.
- replay: 92 khung, 0 lệch.
- fuzz 12 kB, không reset.
- test hang/assert/hard ghi đúng loại lỗi, tên, dòng.
- stat stk: T_Measure còn 192/640 B (30 %), T_Comm 288/896 B.

OLED: người dùng xác nhận đúng chiều với UI_OLED_FLIP_X = 0 và UI_OLED_FLIP_Y = 0 (lệnh 0xA0/0xC0). Có thanh MAT AP.
T_Measure tăng lên 192 word, còn trống 45 %. RAM tĩnh 16112/16384 B.

Nút Chọn (PB13) chuyển đủ 3 trang OLED, đã thử ngày 12/12.

13/12/2026, trên mạch thật chạy 220 V:
- SCT đo được. Quạt 43 W, PF 0,97, Q âm (nghi SCT làm dòng vượt pha ở dòng nhỏ). Sạc laptop 15–30 W dao động.
- Chưa có PZEM; nhóm chỉ có quạt làm tải.
- Đã lưu kv = 290204 (ổ 230 V đo bằng đồng hồ) vào flash: cal save → reset → load=OK seq=1.
- ki = 8952 và k = 13537 vẫn là mặc định, chờ PZEM hoặc tải thuần trở.

14/12/2026: người dùng có sạc laptop, bàn ủi, bình đun GUCKDD GD-ST29 1500 W (R nguội 33,7 Ω, đã trừ que 0,7 Ω). Quạt cũ, chạy không ổn định (học lại trước demo).
- Bình đun 6,3 A: mẫu thô cho V TRỄ I 3,73° (thiết kế đoán V sớm 3,3°), nên v1 đo Q = −176 var. SCT gần 2000:1 (không phải 1800).
- Đã sửa firmware (người dùng đồng ý, cần "công thức chứng minh"): k Q14 [0;2), ngoại suy, mặc định 27264; NV_TYPE_CALIB 1→2.
- ĐÃ NẠP 14/12 (bản dựng 13:57, chip 0x410) và lưu `cal 288215 8866 27264` (seq=1, load=OK sau reset). Bình đun kiểm lại: Q +1,5 var, PF 0,999, P 1344 W; sai số ~±1,5 % (giới hạn đồng hồ vạn năng).
- Phát hiện 14/12 (chưa sửa ở firmware): Q dùng V trễ 16 mẫu = 90° chỉ ở 50 Hz → tải thuần trở đo ra Q = −P·sin(90°·(f−50)/50), ±9 var ở 1,4 kW. Đang bù ở lớp NILM (Python); sửa trong DSP firmware phải hỏi người dùng.
- CP2102 lúc cắm dây có thể tuôn rác (0x00 hoặc lặp đoạn banner, > tốc độ UART); tự hết, không phải lỗi chip.

Các mục chưa thử:
- pzem
- vòng B trên mạch 220 V
- 12 giờ

**Why:** chỉ mới thử Blue Pill rời. Phần đo thật, OLED và lưu flash chưa có số liệu. uart_err=496 lúc đầu là do PA10 hở trước khi cắm CP2102.

**How to apply:** khi thử tiếp, bắt đầu từ các mục chưa thử. Mỗi lần nạp lại vẫn phải được người dùng yêu cầu và đọc chip ID trước.
Script thử lỗi ở scratchpad (fault_tests.py) không bền: viết lại nếu cần. Liên quan: [[nilm-firmware-authorship]], [[nilm-working-rules]].
