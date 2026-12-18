# kWh và tiền điện theo từng thiết bị (firmware v1.1): kế hoạch thực hiện

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Mạch tự cộng kWh tháng, kWh hôm nay, kWh và tiền của từng thiết bị đã học và phần Khác. Có giờ thực (RTC
chạy pin) để tự sang ngày, sang tháng. Số liệu còn sau khi mất điện (trang flash 63: ghi 10 phút một lần, cộng ghi
khẩn). Hiện trên OLED và qua lệnh UART `time`, `kwh`.

**Architecture:**
- Phần thuần, thử trên PC, khớp từng bit với `python/energy_ref.py`:
  - `nilm/nilm_energy`: cộng, chia P, sang kỳ, gắn tập học, đóng gói 54 B;
  - `nilm/nilm_tariff`: 5 bậc, VAT, chia tiền;
  - `common/civil`: đổi giây ↔ ngày giờ;
  - `common/nv_log`: chọn ô trong trang nhật ký;
  - `dsp/dsp_vloss`: phát hiện mất điện nhanh.
- `bsp/bsp_rtc`: RTC điều khiển bằng thanh ghi, không qua HAL RTC và không sửa `.ioc`. Lúc khởi động không chờ LSE.
- Lớp services:
  - `svc_energy` giữ trạng thái dưới mutex NILM. T_NILM gọi nó mỗi khung, mỗi quyết định và mỗi 1 s.
  - `svc_storage` ghi trang 63; `svc_meas` gửi yêu cầu ghi khẩn.
  - CLI và OLED chỉ đọc qua `svc_energy_sum` và `svc_energy_dev`.

**Tech Stack:**
- C11: arm-none-eabi-gcc 14.3; MSYS2 GCC 15.2 với UBSan cho test PC.
- FreeRTOS CMSIS-RTOS v2.
- Python 3.11, unittest.

**Spec:** docs/superpowers/specs/2026-12-15-kwh-tien-dien-design.md. Quy tắc: docs/04_QuyTac_Firmware.md.

## Global Constraints

**Git và sổ**
- Nhánh `nilm-kwh`, tách từ `nilm-c` (2eb67b2).
- Mỗi task một commit. Thông điệp không dấu, dạng `nilm-kwh T<N>: …`, dòng cuối là
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Không add `data/raw/2026-12-15/` và `.claude/settings.local.json`. Không push, không merge.
- Sổ: `docs/superpowers/plans/2026-12-15-kwh-tien-dien-ledger.md`, commit cùng task.
  - Mỗi task 1 dòng `Task N: complete …`, kèm flash/RAM sau build.
  - Lệch kế hoạch thì ghi `Ruling: <quyết định> — <lý do> — <cái giá nếu sai>`.
- `BAN_GIAO.md` do build sinh. Commit bản do build Debug sinh, nên build Debug chạy sau cùng.

**Khớp từng bit (G3)**
- `nilm_energy`, `nilm_tariff`, `civil` phải khớp `build/host/energy_vectors.txt`. File này do `python/energy_ref.py
  --vectors` sinh, với hạt giống cố định.
- Mọi số chia đều không âm, nên `//` của Python và `/` của C cho cùng kết quả.

**Không tràn số (B3; ghi giá trị lớn nhất trong chú thích)**
- P·Δt ≤ 65.535 × 2.000: tính trên u32.
- mức·P ≤ 65.535²: tính trên u32.
- Tiền tính trên u64, kết quả kẹp về u32.

**Quy tắc firmware** (check_rules chặn build)
- nilm và dsp: không biến tĩnh (A7); không HAL, RTOS, stdio, stdlib, math.
- HAL và thanh ghi chỉ ở bsp (A3).
- D2: chỉ svc_storage gọi bsp_flash. Sau khởi động, chỉ T_NILM đụng RTC.
- F3: chỉ T_Storage xóa flash.
- `.h` mới có khối đầu 7 trường (A6). Hằng số chỉnh được chỉ đặt ở `app_config.h` (A5). Mọi lần chờ đều có hạn (D4).
- Hàm có thể lỗi trả `app_err_t` kèm `APP_MUST_CHECK` (E1).
- Mỗi lỗi có bộ đếm, hiện ở `stat` và trang HỆ THỐNG (E2). Dữ liệu đọc từ flash hoặc UART phải kiểm dải (E5).
- Mỗi hàm dùng ≤ 256 B ngăn xếp (C2). Hàm vẽ dùng struct nhỏ và tách hàm `APP_NOINLINE`.

**Bộ nhớ (C4)**
- Giới hạn: flash ≤ 61.440 B, RAM tĩnh ≤ 19.456 B. Hiện dùng 55.872 / 18.896.
- Đo sau mỗi build. Vượt thì **dừng và hỏi**, không tự bớt tính năng.
- Mỗi task phải còn ≥ 25 % ngăn xếp (`stat stk`, Task 11).

**Không được làm**
- Sửa `.ioc`; sửa `Core/` ngoài vùng USER CODE; đổi ưu tiên task; tạo task mới.
- Thêm font: chỉ dùng afiskon 6x8, 7x10, 11x18. Chữ OLED không dấu, mỗi dòng 6x8 ≤ 21 ký tự.
- Đổi giá điện khác bảng đã chốt ở spec mục 5.5 (VAT 8 %). Test vectơ dùng giá giả và ghi rõ "GIÁ GIẢ"; giá thật chỉ
  kiểm ở `nilm_tariff_config_values`.
- Nạp chip khi người dùng chưa bảo. Khi nạp, đọc chip ID trước (`tools/flash.py`).
- Tải hoặc cài bất cứ thứ gì.

**Lệnh kiểm**

| Lệnh | Đạt khi |
|---|---|
| `py -3.11 -I firmware/NILM_FW/tools/host_test.py` | dòng cuối `ALL PASS` |
| `py -3.11 -I firmware/NILM_FW/tools/build.py` và `… --preset Release` | có dòng `BUILD OK` |
| `py -3.11 -I -m unittest discover -s python/tests` | `OK` |
| `py -3.11 -I -m unittest discover -s firmware/NILM_FW/tools/tests` | `Ran 92 tests … OK` |

## Trạng thái task

> Rút gọn ngày 18/12/2026: các bước chi tiết và code mẫu của task đã xong đã xóa (xem code và `git log`). Quyết định (Ruling) và kết quả kiểm từng task ở file ledger cùng tên. Task còn mở giữ nguyên văn bên dưới.

| Task | Nội dung | Trạng thái |
|---|---|---|
| 1 | Mô hình Python `energy_ref.py` (đặc tả thực thi được) | Xong 7d5bf20 |
| 2 | Phần chung C: lịch, in số có dấu chấm, chọn ô nhật ký, đọc vector | Xong c0c1067, f291842 |
| 3 | `nilm_energy` C khớp từng bit | Xong f51a564 |
| 4 | `nilm_tariff` C khớp từng bit | Xong 0220c13 |
| 5 | `bsp_rtc` điều khiển bằng thanh ghi | Xong 7e87541 |
| 6 | `svc_energy`, nạp và ghi trang 63, nối vào T_NILM | Xong ff06892 |
| 7 | Phát hiện mất điện nhanh (`dsp_vloss`) và ghi khẩn | Xong 50e00c8 |
| 8 | Lệnh UART `time`, `kwh`, `pzem ewh=`, `stat`, và `nilm_uart.py time` | Xong a5c1a01, 488fbf5 |
| 9 | OLED theo bản vẽ docs/oled 01–03 | Xong 0cece4c, ed209aa |
| 10 | Kiểm tổng và tài liệu | Xong c112981, c716cc8; sửa sau rà cuối 8dcb4fe, 8945a86 |
| 11 | Thử trên mạch (chỉ làm khi người dùng bảo nạp) | Xong 46a9b30, 5d4c87d, fa8364c (FR5 đạt, lệch −0,7 %) |
