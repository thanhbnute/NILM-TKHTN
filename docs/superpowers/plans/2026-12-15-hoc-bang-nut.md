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

## Review Focus

1. Mạch khởi động lúc nút Chọn đang bị đè (kẹt hoặc chạm mass): không được xóa kWh. Cần thấy cả 2 nút nhả ít nhất một
   lần sau khi khởi động thì mới tính giữ. Test ở Task 3.
2. Thả tay sau khi đã giữ (dù đủ hay chưa đủ 5 s) không được sinh thêm một lần bấm nhanh (đổi trang). Test ở Task 3.
3. Đang giữ Chọn thì nhấn thêm Học: chuyển sang XOA HOC và đếm lại từ đầu, không xóa kWh. Test ở Task 3.
4. Đã đủ 6 lớp, hoặc tập học tải từ PC có 7–8 lớp: tên mới bị từ chối và tập học không đổi. Tên đã có vẫn học được.
   Test ở Task 1 và Task 2.
5. Đang học thì lượt học hết 60 s mà không có sự kiện bật: màn LẤY MẪU báo hết giờ và cho học tiếp hoặc xong, không
   treo. Không học được mẫu nào thì không lưu. Reviewer kiểm ở Task 5.

---

### Task 1: Python `train_learn_add`

**Files:**
- Modify: `python/nilm_ref.py` (thêm hằng `LEARN_CLS_MAX = 6`, `LEARN_PER_CLS = 10` và hàm mới)
- Test: `python/tests/test_nilm_ref.py` (thêm class `TestLearnAdd`)
- Create: `docs/superpowers/plans/2026-12-15-hoc-bang-nut-ledger.md`

**Interfaces:**
- Produces: `train_learn_add(train: list[tuple[tuple[int, int, int], str]], name: str, x: tuple[int, int, int]) -> str | None`
  - Sửa `train` tại chỗ.
  - Trả `None` khi thành công; trả `"PARAM"`, `"RANGE"` hoặc `"FULL"` khi lỗi, và khi lỗi thì `train` không đổi.
  - Thứ tự lớp là thứ tự xuất hiện đầu tiên trong `train`, như `n_cls` của bản C.

**Luật** (đúng thứ tự, theo spec §4.3):
1. Kiểm tên. Tên hợp lệ khớp `[a-z0-9_]{1,11}`, sai thì trả `"PARAM"`.
2. Kiểm đặc trưng. Mỗi `x[k]` phải nằm trong `0…FEAT_MAX`, sai thì trả `"RANGE"`.
3. Tên chưa có mà số lớp ≥ `LEARN_CLS_MAX`: trả `"FULL"` và chưa cắt gì.
4. Cắt mọi lớp còn tối đa `LEARN_PER_CLS` mẫu, bỏ mẫu cũ nhất, tức mẫu đứng trước trong list.
5. Lớp của `name` đã đủ `LEARN_PER_CLS` mẫu: bỏ mẫu cũ nhất của lớp đó.
6. Đã có `TRAIN_MAX` mẫu: trả `"FULL"`. Nếu tới đây mới trả FULL thì các bước cắt ở 4–5 vẫn giữ.
7. Thêm `(x, name)` vào cuối list.

- [ ] **Step 1: Viết test** trong `TestLearnAdd`.
  - Hàm dựng mẫu `mk(counts: list[tuple[str, int]])` sinh mẫu thứ i của lớp c là `((c*100 + i, 0, 0), tên)`.
  - Các lớp xếp nối tiếp nhau, lớp đầu trước.

```python
def test_new_class_into_empty(self):
    t = []
    self.assertIsNone(n.train_learn_add(t, "den", (100, 10, 5)))
    self.assertEqual(t, [((100, 10, 5), "den")])

def test_trims_old_set_and_adds_sixth(self):      # tập 14/12: 13/11/11/15/13
    t = mk([("am_dun", 13), ("ban_ui", 11), ("sac_laptop", 11), ("quat_so3", 15), ("quat_so1", 13)])
    self.assertIsNone(n.train_learn_add(t, "quat", (7, 7, 7)))
    self.assertEqual(len(t), 51)
    self.assertEqual([x[0] for x, d in t if d == "am_dun"], list(range(3, 13)))   # còn 10 mẫu mới nhất
    self.assertEqual(t[-1], ((7, 7, 7), "quat"))

def test_full_class_drops_its_oldest(self):
    t = mk([("den", 10), ("tivi", 3)])
    self.assertIsNone(n.train_learn_add(t, "den", (9, 9, 9)))
    self.assertEqual([x[0] for x, d in t if d == "den"], list(range(1, 10)) + [9])
    self.assertEqual(len(t), 13)

def test_seventh_class_refused_unchanged(self):
    t = mk([("c0", 11), ("c1", 11), ("c2", 10), ("c3", 10), ("c4", 10), ("c5", 10)])   # 62 ≤ 64
    before = list(t)
    self.assertEqual(n.train_learn_add(t, "tivi", (1, 1, 1)), "FULL")
    self.assertEqual(t, before)                    # không cắt khi FULL ở bước 3

def test_existing_name_ok_when_six_classes(self):
    t = mk([(f"c{k}", 2) for k in range(6)])
    self.assertIsNone(n.train_learn_add(t, "c0", (5, 5, 5)))

def test_uploaded_eight_classes(self):             # tập tải từ PC: 8 lớp × 8 = 64
    t = mk([(f"c{k}", 8) for k in range(8)])
    self.assertEqual(n.train_learn_add(t, "den", (1, 1, 1)), "FULL")
    self.assertEqual(n.train_learn_add(t, "c3", (1, 1, 1)), "FULL")   # bước 6: 64 mẫu, không lớp nào > 10

def test_bad_input_unchanged(self):
    t = mk([("den", 2)])
    before = list(t)
    self.assertEqual(n.train_learn_add(t, "Quat", (1, 1, 1)), "PARAM")
    self.assertEqual(n.train_learn_add(t, "den", (n.FEAT_MAX + 1, 0, 0)), "RANGE")
    self.assertEqual(t, before)
```

- [ ] **Step 2: Chạy test, phải thấy hỏng.**
  - Lệnh: `py -3.11 -I -m unittest discover -s python/tests -k LearnAdd` (từ gốc worktree).
  - Mong đợi: lỗi `AttributeError: ... train_learn_add`.
- [ ] **Step 3: Viết hàm `train_learn_add` trong `python/nilm_ref.py`**, theo đúng 7 bước luật ở trên.
- [ ] **Step 4: Chạy lại cả bộ Python** `py -3.11 -I -m unittest discover -s python/tests`. Mong đợi: OK, 92 test
  (85 + 7).
- [ ] **Step 5: Tạo sổ.**
  - Dòng đầu: `# Sổ: học và xóa bằng nút (v1.2)`.
  - Thêm dòng ghi Task 1.
  - Commit với message `nilm-nut T1: train_learn_add Python (6 lop x 10 mau)`.

### Task 2: C `nilm_train_learn_add`, đường học dùng nó

**Files:**
- Modify:
  - `firmware/NILM_FW/App/config/app_config.h`: thêm `NILM_LEARN_CLS_MAX 6U`, `NILM_LEARN_PER_CLS 10U`, đặt cạnh
    `NILM_TRAIN_MAX`; đổi `APP_FW_VERSION_STR` thành `"1.2.0"`.
  - `firmware/NILM_FW/App/nilm/nilm_train.h` và `nilm_train.c`: thêm hàm mới.
  - `firmware/NILM_FW/App/nilm/nilm_core.c`: trong `core_on`, nhánh `c->learn`, gọi `nilm_train_learn_add` thay cho
    `nilm_train_add`.
- Test: `firmware/NILM_FW/tests/host/test_nilm.c`

**Interfaces:**
- Consumes: luật của Task 1. Bản C phải cho đúng các kết quả như 7 test Python.
- Produces: `APP_MUST_CHECK app_err_t nilm_train_learn_add(nilm_train_t *t, const char *name, const int32_t x[3]);`
  - Trả `APP_OK`, `APP_ERR_PARAM`, `APP_ERR_RANGE` hoặc `APP_ERR_FULL`.
  - Xóa mẫu bằng cách dồn `smp[]` lên trước, rồi điền 0 vào chỗ trống cuối mảng. Tập học phải vẫn qua được
    `nilm_train_valid`.
  - Tên lớp, `n_cls` và chỉ số lớp không đổi.

- [ ] **Step 1: Viết test.**
  - Thêm 7 `TEST(nilm_train_learn_*)` vào `test_nilm.c`, cùng ca, cùng số với 7 test của Task 1.
  - Hàm dựng mẫu cho C: mẫu thứ i của lớp c có `x = {c*100+i, 0, 0}`.
  - Kiểm thêm `nilm_train_valid(&t)` sau mỗi ca thành công.
  - Ca "đã có 6 lớp, thêm tên đã có" phải kiểm thêm: `nilm_train_count` của lớp đó tăng 1, và `t.n_cls` vẫn là 6.
- [ ] **Step 2: Chạy test, phải thấy hỏng.**
  - Lệnh: `py -3.11 -I firmware/NILM_FW/tools/host_test.py`.
  - Mong đợi: lỗi biên dịch "implicit declaration of nilm_train_learn_add".
- [ ] **Step 3: Viết hàm.**
  - Viết `nilm_train_learn_add` trong `nilm_train.c`, không dùng `static`, đệm trên ngăn xếp ≤ 256 B.
  - Đổi lời gọi trong `core_on`.
- [ ] **Step 4: Chạy lại.**
  - `host_test.py` phải ra ALL PASS, kể cả `test_nilm_vectors`. Đường học không nằm trong vector, nên vector không đổi.
  - `build.py` phải ra BUILD OK. Ghi số flash/RAM.
- [ ] **Step 5: Commit** với message `nilm-nut T2: nilm_train_learn_add C, duong hoc dung gioi han 6x10`. Ghi sổ.

### Task 3: Nhận dạng thao tác nút (`ui_btn`)

**Files:**
- Create: `firmware/NILM_FW/App/common/ui_btn.h` và `ui_btn.c`. Hàm thuần, không gọi RTOS hay HAL, có khối đầu A6.
- Modify: `firmware/NILM_FW/App/config/app_config.h`: thêm `UI_BTN_HOLD_START_MS 1000U`, `UI_BTN_HOLD_MS 5000U`,
  `UI_BTN_POLL_MS 50U`.
- Test: `firmware/NILM_FW/tests/host/test_ui_btn.c`

**Interfaces:**
- Produces:
```c
typedef enum { UI_BTN_NONE = 0, UI_BTN_SHORT_LEARN, UI_BTN_SHORT_SELECT, UI_BTN_ERASE_KWH, UI_BTN_ERASE_LEARN } ui_btn_act_t;
typedef enum { UI_HOLD_NONE = 0, UI_HOLD_KWH, UI_HOLD_LEARN } ui_hold_t;
typedef struct { /* trạng thái do bên gọi giữ; trường tự chọn */ } ui_btn_t;
void ui_btn_init(ui_btn_t *b);                       /* trạng thái "chờ nhả hết" */
ui_btn_act_t ui_btn_step(ui_btn_t *b, bool learn_down, bool select_down, uint32_t now_ms);
ui_hold_t ui_btn_hold(const ui_btn_t *b, uint32_t now_ms, uint8_t *left_s);  /* đếm ngược đang hiện, left_s = 1…4 */
```

**Luật:**
- Sau `ui_btn_init`, mọi nút bị bỏ qua cho tới khi thấy cả 2 nút cùng nhả. Đây là Review Focus 1.
- Bấm nhanh: nhả trước `UI_BTN_HOLD_START_MS`.
  - Sinh `UI_BTN_SHORT_*` **lúc nhả**.
  - Bỏ lần bấm cách lần bấm nhanh trước ít hơn `UI_BTN_DEBOUNCE_MS`.
- Giữ Chọn một mình:
  - Từ `UI_BTN_HOLD_START_MS`, `ui_btn_hold` trả `UI_HOLD_KWH`.
  - Tới `UI_BTN_HOLD_MS` thì sinh `UI_BTN_ERASE_KWH` đúng 1 lần.
- Cả 2 nút cùng đè:
  - Đếm từ lúc nút thứ hai đè xuống. `ui_btn_hold` trả `UI_HOLD_LEARN` ngay, không chờ 1 s.
  - Tới `UI_BTN_HOLD_MS` thì sinh `UI_BTN_ERASE_LEARN` đúng 1 lần.
- Giữ Học một mình quá `UI_BTN_HOLD_START_MS`: không làm gì.
- Sau bất kỳ lần giữ nào (đủ hay hủy), mọi thứ bị bỏ qua cho tới khi cả 2 nút nhả. Thả tay không sinh bấm nhanh.
- `left_s` = số giây còn lại, làm tròn lên: `(UI_BTN_HOLD_MS − đã giữ + 999) / 1000`.

- [ ] **Step 1: Viết test.**
  - Mỗi test gọi `ui_btn_step` theo nhịp 50 ms.
  - Hàm `run(b, learn, sel, t0, t1)` gọi step từ t0 tới t1, trả hành động cuối khác `NONE`.

| Test | Kịch bản | Mong đợi |
|---|---|---|
| `ui_btn_short_select` | nhả hết, đè Chọn 200 ms, nhả | đúng 1 lần `UI_BTN_SHORT_SELECT`, lúc nhả |
| `ui_btn_short_learn` | tương tự với nút Học | `UI_BTN_SHORT_LEARN` |
| `ui_btn_hold_select_erases_kwh_once` | đè Chọn 6000 ms | đúng 1 `UI_BTN_ERASE_KWH`, ở mốc ≥ 5000 ms. Nhả: `NONE` |
| `ui_btn_hold_4900_cancels` | đè Chọn 4900 ms, nhả | không có hành động nào, kể cả lúc nhả |
| `ui_btn_countdown` | đè Chọn | ở 1200 ms: `ui_btn_hold` = `UI_HOLD_KWH`, `left_s` = 4. Ở 4100 ms: `left_s` = 1. Ở 800 ms: `UI_HOLD_NONE` |
| `ui_btn_select_then_learn_switches` | đè Chọn 3000 ms, thêm Học, giữ 5000 ms | không có `ERASE_KWH`, có đúng 1 `UI_BTN_ERASE_LEARN` |
| `ui_btn_both_release_early_cancels` | đè 2 nút 3000 ms, nhả 1 nút | không có hành động nào |
| `ui_btn_boot_held_ignored` | init khi Chọn đang đè, giữ 10 s; nhả; đè lại 200 ms | không có hành động trong lúc giữ; lần bấm sau ra `SHORT_SELECT` |
| `ui_btn_debounce` | 2 lần bấm nhanh cách nhau 100 ms | chỉ 1 `SHORT_SELECT` |

- [ ] **Step 2: Chạy `host_test.py`, phải thấy hỏng.** Mong đợi: lỗi biên dịch vì chưa có `ui_btn.h`.
- [ ] **Step 3: Viết `ui_btn.c`.** Dùng một máy trạng thái nhỏ, các trạng thái: chờ nhả, rảnh, đè 1 nút, giữ, giữ 2 nút,
  đã xong.
- [ ] **Step 4: Chạy lại** `host_test.py` (phải ALL PASS) và `build.py` (phải BUILD OK; module chưa được gọi nên
  flash gần như không đổi).
- [ ] **Step 5: Commit** với message `nilm-nut T3: ui_btn nhan dang bam nhanh, giu 5 s, giu 2 nut`. Ghi sổ.

### Task 4: `svc_ui`: dùng `ui_btn`, đếm ngược, hai thao tác xóa

**Files:**
- Modify:
  - `firmware/NILM_FW/App/services/svc_ui.c`
  - `firmware/NILM_FW/App/config/app_config.h`: thêm `UI_MSG_MS 2000U`.
  - `firmware/NILM_FW/App/services/svc_ui.h` (nếu thêm trường thống kê).

**Interfaces:**
- Consumes:
  - `ui_btn_*` từ Task 3.
  - `svc_energy_reset_month()`, `svc_nilm_clear()`, `svc_storage_request_save_nilm()`. Cả ba đã có và đều có
    `APP_MUST_CHECK`.
- Produces:
  - `handle_buttons` mới trả về hành động cho Task 5.
  - Một hàm vẽ thông báo 2 s dùng chung, `ui_msg(const char *s)`, để Task 5 dùng.

**Việc cần làm:**
- **Vòng lặp T_UI:**
  - Còn nút nào đang đè thì `osThreadFlagsWait` chờ `UI_BTN_POLL_MS`; không thì chờ `UI_PERIOD_MS`.
  - Mỗi vòng gọi `ui_btn_step(&s_btn, bsp_io_btn_down(LEARN), bsp_io_btn_down(SELECT), now)`.
- **`UI_BTN_SHORT_SELECT`:** đổi trang như code hiện tại.
- **`UI_BTN_SHORT_LEARN`:** Task 4 để trống (Task 5 làm).
- **Đếm ngược:** `ui_btn_hold` khác `NONE` thì vẽ thanh đảo màu ở dòng y 55 với chuỗi "GIU <s>s: XOA kWh" hoặc
  "GIU <s>s: XOA HOC". Thanh này đè lên mọi trang.
- **`UI_BTN_ERASE_KWH`:** gọi `svc_energy_reset_month()`.
  - OK thì hiện "DA XOA kWh" trong `UI_MSG_MS`.
  - Lỗi thì hiện "LOI <tên lỗi>" bằng `app_err_str`.
- **`UI_BTN_ERASE_LEARN`:** gọi `svc_nilm_clear()`, rồi `svc_storage_request_save_nilm()`.
  - Cả hai OK thì hiện "DA XOA HOC".
  - Lỗi thì hiện "LOI <tên lỗi>".
- Đếm số lần xóa vào `svc_ui_stats_t` nếu còn RAM. Không bắt buộc; nếu không làm thì ghi Ruling.
- **OLED đang lỗi:** thao tác nút vẫn chạy; chỉ phần vẽ bị bỏ qua.

- [ ] **Step 1:** Sửa code như trên.
- [ ] **Step 2: Kiểm tra.**
  - `build.py --preset Release` rồi `build.py`: phải BUILD OK và flash ≤ 61.440 B. Ghi số.
  - `host_test.py`: ALL PASS.
  - `check_rules` (chạy trong `build.py`): 0 vi phạm.
- [ ] **Step 3: Commit** với message `nilm-nut T4: giu Chon 5 s xoa kWh, giu 2 nut xoa tap hoc`. Ghi sổ.

### Task 5: `svc_ui`: màn CHỌN TÊN và LẤY MẪU

**Files:**
- Modify:
  - `firmware/NILM_FW/App/services/svc_ui.c`
  - `firmware/NILM_FW/App/config/app_config.h`: thêm `UI_PICK_TIMEOUT_MS 30000U`.

**Interfaces:**
- Consumes:
  - Hành động của Task 4: `UI_BTN_SHORT_LEARN`, `UI_BTN_SHORT_SELECT`.
  - `ui_msg`.
  - `svc_nilm_learn(name)`.
  - `svc_nilm_view(&v)`: cho `v.learn` (khác `""` khi đang chờ) và `v.learn_left_ms`.
  - `svc_nilm_status(&st)`: cho số lớp.
  - `svc_nilm_class(cls, name, &count)`: tìm tên và đếm mẫu.
  - `svc_storage_request_save_nilm()`.

**Hành vi:** theo spec §4.2. Chuỗi trên màn theo Global Constraints.

| Màn | Học | Chọn | Tự thoát |
|---|---|---|---|
| Thường | vào CHỌN TÊN, đặt con trỏ ở tên đầu `quat` | đổi trang | |
| CHỌN TÊN | chốt tên (xem bên dưới) | tên kế, quay vòng 11 mục | `UI_PICK_TIMEOUT_MS` không bấm → Thường |
| LẤY MẪU | gọi lại `svc_nilm_learn(tên)` để lấy mẫu tiếp | xong | không |

- **Chốt tên:**
  - Tên chưa có mà đã đủ `NILM_LEARN_CLS_MAX` lớp: `ui_msg("DA DU 6 TB")`, ở lại CHỌN TÊN.
  - Ngược lại: gọi `svc_nilm_learn`. Lỗi thì `ui_msg("KHONG HOC DUOC")` rồi về Thường. OK thì sang LẤY MẪU.
- **Màn CHỌN TÊN:** dòng 3 hiện "(da hoc N mau)" nếu tên đã có lớp, không thì để trống.
- **Màn LẤY MẪU:**
  - Đang chờ (`v.learn` khác rỗng): hiện "Bat thiet bi... <s>s".
  - Hết lượt (`v.learn` rỗng): hiện "Tat roi bat lai, Hoc=them". Số mẫu tăng nghĩa là vừa học được; không tăng nghĩa là
    hết giờ.
  - Luôn hiện "Mau: <count>/10" và "Hoc=them  Chon=xong".
- **Xong:** số mẫu lúc xong lớn hơn lúc vào màn thì gọi `svc_storage_request_save_nilm()` và `ui_msg("DA LUU")`; không
  lớn hơn thì về Thường, không lưu.
  - Nếu còn lượt đang chờ thì hủy bằng `svc_nilm_learn(NULL)`.
  - Lưu lỗi thì `ui_msg("LOI <tên lỗi>")`.
- **Thao tác giữ của Task 4 vẫn chạy ở mọi màn.** Xóa tập học khi đang ở CHỌN TÊN hoặc LẤY MẪU thì về màn Thường.

- [ ] **Step 1:** Sửa code như trên. Danh sách tên là mảng `static const char *const` trong `svc_ui.c` (lớp services,
  không bị luật A7). `tb<n>` ghép bằng `fmt`.
- [ ] **Step 2: Kiểm tra** như Task 4. Với từng chuỗi cố định, kiểm ≤ 21 ký tự.
  - Bắt buộc dừng nếu vượt flash.
  - `--analyze` phải 0 cảnh báo.
  - `stat stk` chưa đo được vì chưa nạp; ước lượng ngăn xếp T_UI từ `--callgraph` của `check_rules` và ghi số vào sổ.
- [ ] **Step 3: Commit** với message `nilm-nut T5: hoc bang nut, chon ten, lay mau, luu`. Ghi sổ.

### Task 6: Tài liệu và kiểm tổng

**Files:**
- Modify:
  - `docs/00_PhanTich_DeTai.md`: FR4 ghi "đã làm 15/12/2026 (v1.2)", kèm thao tác nút và giới hạn 6×10. Thêm 2 thao tác
    giữ nút vào chỗ mô tả giao diện.
  - `docs/04_QuyTac_Firmware.md`: thêm `ui_btn` vào bảng module nếu có bảng đó.
  - `CLAUDE.md`:
    - mục Giao diện: 2 nút Học/Chọn, giữ 5 s;
    - mục Thuật toán NILM: tối đa 6 thiết bị × 10 mẫu khi học.
  - `docs/superpowers/specs/2026-12-15-hoc-bang-nut-design.md`: thêm dòng "Cập nhật: đã làm, xem sổ".
- Ghi sổ.

- [ ] **Step 1:** Sửa tài liệu như trên.
- [ ] **Step 2: Chạy đủ bộ kiểm tra.**
  - `host_test.py`.
  - Hai bộ unittest.
  - `build.py --preset Release`, rồi `build.py --analyze`, rồi `build.py` (Debug, chạy sau cùng).
  - Mong đợi: tất cả đạt, 0 cảnh báo, flash/RAM trong giới hạn. Ghi số của Release và Debug vào sổ.
- [ ] **Step 3: Commit** với message `nilm-nut T6: tai lieu FR4, kiem tong`.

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
