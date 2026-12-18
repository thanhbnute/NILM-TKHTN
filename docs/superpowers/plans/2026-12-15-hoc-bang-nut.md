# Học và xóa bằng nút (firmware v1.2, FR4): kế hoạch thực hiện

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Học thiết bị mới bằng 2 nút (chọn tên từ danh sách cố định), giữ nút để xóa số điện hoặc xóa tập học, và giữ tập học trong giới hạn 6 thiết bị × 10 mẫu.

**Architecture:**
- Luật giới hạn tập học là hàm thuần `nilm_train_learn_add`, viết bằng Python trước (`nilm_ref.py`), rồi bản C khớp
  từng ca.
- Nhận dạng thao tác nút (bấm nhanh, giữ 5 s, giữ 2 nút) là hàm thuần ở `App/common/ui_btn.c`, có test trên PC.
- `svc_ui.c` dùng hai phần trên để vẽ màn CHỌN TÊN, LẤY MẪU, thanh đếm ngược, và gọi các hàm dịch vụ sẵn có:
  - `svc_nilm_learn`;
  - `svc_nilm_clear`;
  - `svc_energy_reset_month`;
  - `svc_storage_request_save_nilm`.

**Tech Stack:** C11 (STM32F103, FreeRTOS CMSIS-RTOS v2, CMake/Ninja qua `tools/build.py`), MSYS2 GCC cho test trên PC
(`tools/host_test.py`), Python 3.11 `unittest`.

**Spec:** `docs/superpowers/specs/2026-12-15-hoc-bang-nut-design.md`

## Global Constraints

- **Nơi làm:** nhánh `nilm-kwh`, worktree `E:\TK-HTN\Project-TKHTN\.worktrees\nilm-kwh`. Không push, không merge.
  Không nạp chip: việc nạp chỉ làm ở Task 7, sau khi FR5 xong.
- **Phạm vi code:** chỉ sửa trong `App/`. Không sửa `Core/` ngoài các vùng USER CODE, không sửa `.ioc`.
- **Quy tắc docs/04:**
  - A3: HAL chỉ dùng ở bsp.
  - A5: hằng số đặt ở `app_config.h`.
  - A6: mỗi file mới có khối đầu 7 trường.
  - A7: không có biến `static` trong `dsp/` và `nilm/`.
  - C2: mỗi hàm dùng ≤ 256 B ngăn xếp.
  - D2: chỉ file được phép mới gọi hàm bsp (danh sách owner trong `check_rules`).
  - E1: hàm trả lỗi phải có `APP_MUST_CHECK`.
  - F3: chỉ T_Storage xóa flash.
  - G3: bản C khớp Python.
- **Giới hạn bộ nhớ:** flash ≤ 61.440 B, RAM ≤ 19.456 B, ở cả Debug và Release. Hiện dùng 60.180 / 19.072.
  Vượt thì DỪNG, báo BLOCKED kèm số đo, không tự bỏ tính năng.
- **Hằng số mới (`app_config.h`):**
  - `NILM_LEARN_CLS_MAX 6U`
  - `NILM_LEARN_PER_CLS 10U`
  - `UI_BTN_HOLD_START_MS 1000U`
  - `UI_BTN_HOLD_MS 5000U`
  - `UI_BTN_POLL_MS 50U`
  - `UI_PICK_TIMEOUT_MS 30000U`
  - `UI_MSG_MS 2000U`
- **Danh sách tên, đúng thứ tự:** `quat`, `sac_laptop`, `am_dun`, `ban_ui`, `den`, `tu_lanh`, `noi_com`,
  `may_say_toc`, `tivi`, `may_bom`, rồi mục cuối `tb<n>` với n = n_cls + 1 (ví dụ `tb6`).
- **Chữ trên OLED:** không dấu, font 6x8, ≤ 21 ký tự mỗi dòng. Các chuỗi cố định:
  - Đếm ngược: "GIU <s>s: XOA kWh", "GIU <s>s: XOA HOC".
  - Thông báo: "DA XOA kWh", "DA XOA HOC", "DA DU 6 TB", "KHONG HOC DUOC".
- **Đường upload từ PC giữ nguyên giới hạn cũ** (`nilm add`, `nilm_eval.py upload`): 8 lớp, 64 mẫu.
- **Lệnh kiểm tra** (chạy từ gốc worktree):
  - `py -3.11 -I firmware/NILM_FW/tools/host_test.py`
  - `py -3.11 -I -m unittest discover -s python/tests`
  - `py -3.11 -I -m unittest discover -s firmware/NILM_FW/tools/tests`
  - `py -3.11 -I firmware/NILM_FW/tools/build.py`: bản Debug. Chạy sau cùng, vì nó sinh lại `BAN_GIAO.md`; commit file
    đó nếu đổi.
- **Commit:** không dấu, tiền tố `nilm-nut T<N>:`, kết thúc bằng
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- **Sổ:** mỗi task thêm 1 dòng (commit, flash/RAM, Ruling nếu có) vào
  `docs/superpowers/plans/2026-12-15-hoc-bang-nut-ledger.md`. Task 1 tạo file này.

## Trạng thái task

> Rút gọn ngày 18/12/2026: các bước chi tiết và code mẫu của task đã xong đã xóa (xem code và `git log`). Quyết định (Ruling) và kết quả kiểm từng task ở file ledger cùng tên. Task còn mở giữ nguyên văn bên dưới.

| Task | Nội dung | Trạng thái |
|---|---|---|
| 1 | Python `train_learn_add` | Xong 4f3916c |
| 2 | C `nilm_train_learn_add`, đường học dùng nó | Xong 1eaaa90 |
| 3 | Nhận dạng thao tác nút (`ui_btn`) | Xong e4524b4 |
| 4 | `svc_ui`: dùng `ui_btn`, đếm ngược, hai thao tác xóa | Xong 09e8d52 |
| 5 | `svc_ui`: màn CHỌN TÊN và LẤY MẪU | Xong 98dacec, 3a2442a |
| 6 | Tài liệu và kiểm tổng | Xong 84c8b75, 2ae64bb; sửa sau rà cuối 3f7e537, 17361d7 |
| 7 | Thử trên mạch (controller làm cùng người dùng, sau FR5) | **Còn mở**: đã nạp v1.2 và thử một phần 18/12; còn các phép thử nút, OLED rút, stat stk, nạp lại tập học |

## Task còn mở (nguyên văn)

### Task 7: Thử trên mạch (controller làm cùng người dùng, sau FR5)

- [ ] **Step 1: Ghi kết quả FR5 vào sổ v1.1** (`2026-12-15-kwh-tien-dien-ledger.md`) trước, vì Step 4 sẽ xóa kWh.
- [ ] **Step 2: Nạp.**
  - Hỏi người dùng trước khi nạp.
  - `py -3.11 -I firmware/NILM_FW/tools/flash.py --yes`: đọc chip ID trước, nạp bản Release.
  - Đọc `ver`, phải ra `1.2.0`.
- [ ] **Step 3: Học.**
  - Bấm Học, lướt tới một tên chưa có (ví dụ `den` hoặc `quat`), chốt.
  - Bật/tắt thiết bị 5 lần, mỗi lần bấm Học để lấy mẫu tiếp. Bấm Chọn để xong.
  - Kiểm `nilm cls`: có lớp mới với 5 mẫu, các lớp cũ còn ≤ 10 mẫu, tổng ≤ 60.
  - Reset rồi kiểm `nilm cls` lại, phải còn nguyên. Bật thiết bị và xem nhận dạng đúng.
- [ ] **Step 4: Giữ Chọn 5 s.**
  - Thử thả ở khoảng 3 s: không có gì xảy ra.
  - Giữ đủ 5 s: `kwh` ra `wh=0` và có kỳ mới.
- [ ] **Step 5: Giữ 2 nút 5 s.** `nilm` phải ra `n=0`; reset vẫn `n=0`.
- [ ] **Step 6: Trả lại tập học cũ** cho phiên Mốc 2.
  - `py -3.11 -I python/nilm_eval.py upload --port COM8 --save`.
  - `nilm cls` phải ra đúng 5 lớp 13/11/11/15/13.
- [ ] **Step 7: Ghi sổ và commit.** Message: `nilm-nut T7: thu tren mach`.
