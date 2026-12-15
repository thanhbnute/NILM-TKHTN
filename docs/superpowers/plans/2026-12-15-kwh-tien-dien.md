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

## Review Focus

1. **Mất điện đúng lúc đang xóa trang 63, hoặc lúc đang ghi dở một ô** (ô có dữ liệu nhưng sai CRC, hoặc ô trắng nằm
   giữa các ô đã ghi).
   - Mong đợi: khởi động lấy ô hợp lệ có seq lớn nhất; ghi tiếp sau ô không trắng cuối cùng; không ghi đè ô hỏng.
   - Test: `nv_log_scan_*` (Task 2); rút phích thật (Task 11).
2. **Đổi tập học giữa tháng.**
   - Mong đợi:
     - `nilm clr` rồi upload lại đúng file: giữ kWh.
     - Upload file khác: xóa kWh từng thiết bị, giữ tổng.
     - `nilm clr` rồi học lại ít lớp hơn: không kẹt mãi ở "chờ gắn".
   - Test: `test_bind_extend_pending_reset`, `test_bind_pending_times_out` (Task 1); chuỗi `gan_tap_hoc` trong vector
     (Task 3).
3. **Không có giờ** (chưa đặt, LSE không chạy, không có pin), **hoặc đặt giờ sang tháng khác.**
   - Mong đợi:
     - Vẫn cộng điện năng, không sang kỳ; `kwh reset` giữ kỳ cũ.
     - Đặt giờ lần đầu: nhận kỳ, giữ tổng, xóa "hôm nay".
     - Lệnh `time` đặt giờ báo `ERR STATE` khi RTC chưa RUN.
   - Test: `test_date_adopt_day_month`, `test_reset_keeps_period_without_time` (Task 1);
     `test_set_time_stops_on_err` (Task 8).
4. **Khung đến không đều**: mất khung (hàng đợi đầy, CPU dừng lúc xóa flash), bộ đếm ms quay vòng, khoảng hở > 2 s,
   khung không VALID hoặc STALE.
   - Test: `test_dt_clamped_and_wraps`, `test_invalid_or_stale_frame_counts_zero` (Task 1); chuỗi ngẫu nhiên có khung
     hở (Task 3).
5. **P và mức bất thường**: P âm (biến dòng cắm ngược), P > 6,5 kW, tổng mức > P, mục chạy có lớp −1 hoặc ≥ 8, mức âm.
   - Test: `test_split_scales_when_levels_exceed_p`, `test_frame_clamps_extremes` (Task 1); vector `bien` (Task 3);
     UBSan bẫy tràn số.

---

### Task 1: Mô hình Python `energy_ref.py` (đặc tả thực thi được)

**Files:**
- Create: `python/energy_ref.py`, `python/tests/test_energy_ref.py`,
  `docs/superpowers/plans/2026-12-15-kwh-tien-dien-ledger.md`
- Commit cùng task: spec và file kế hoạch này

**Interfaces:**
- Produces: các task C dịch theo những tên này.
  ```python
  WH_UNITS = 36_000_000; DT_MAX_MS = 2000; P_MAX_DW = 65535; BIND_WAIT_S = 30
  CLASS_MAX = 8; NAME_LEN = 12; REC_LEN = 54; FLAG_VALID = 0x01; FLAG_STALE = 0x08; ACT_ON = 1
  DATE_SAME, DATE_ADOPT, DATE_DAY, DATE_MONTH = 0, 1, 2, 3
  BIND_SAME, BIND_PENDING, BIND_RESET, BIND_EXTEND = 0, 1, 2, 3
  class Acc:  # wh: int, frac: int
      def add(self, x: int) -> None
      def clear(self) -> None
  def split(p: int, levels: list[int]) -> tuple[list[int], int]       # (phần từng mức, Khác)
  def name_crc(names: list[str], n: int) -> int
  class Energy:
      def frame(self, t_ms: int, flags: int, p_dW: int, runs: list[tuple[int, int]]) -> None  # runs: [(cls, mức dW)]
      def on(self, act: int, cls: int) -> None
      def date(self, yymm: int, dd: int) -> int
      def bind(self, names: list[str]) -> int
      def other_wh(self, n_cls: int) -> int
      def reset(self, yymm: int, dd: int, has_time: bool) -> None
      def pack(self) -> bytes
      @staticmethod
      def valid(b: bytes) -> bool
      def unpack(self, b: bytes) -> bool
      def dump(self) -> list[int]
  class Tariff(NamedTuple):  # limits: tuple[int, int, int, int]; prices: tuple[int, int, int, int, int]; vat: int
  def tariff_ok(t: Tariff) -> bool
  def cost_vnd(t: Tariff, wh: int) -> int
  def share_vnd(cost: int, wh_i: int, wh_tot: int) -> int
  def permille(wh_i: int, wh_tot: int) -> int
  def tier(t: Tariff, wh: int) -> int
  def write_vectors(path: Path) -> int        # CLI: energy_ref.py --vectors <file>, theo kiểu dsp_ref.py
  ```

**Luật tính** (cụ thể hóa spec 5.2–5.6; C dịch đúng như vậy)

- **Bộ cộng `Acc.add(x)`:** `frac += x`; `wh += frac // WH_UNITS`, bão hòa ở 2³² − 1; `frac %= WH_UNITS`.
- **Khởi tạo:** mọi số bằng 0, `bind_crc = 0xFFFF`, `pending = False`.

**`Energy.frame`**
- P = kẹp(p_dW, 0, P_MAX_DW) nếu có cờ VALID và không có cờ STALE; ngược lại P = 0.
- Δt:
  - khung đầu (`has_t` sai): Δt = 0;
  - sau đó: Δt = `min((t − last_t) & 0xFFFFFFFF, DT_MAX_MS)`;
  - luôn đặt `last_t = t`, `has_t = True`.
- Đầu khung xóa `p_cls[]` và `running`.
- Mỗi mục có 0 ≤ cls < 8:
  - mức = kẹp(lvl, 0, P_MAX_DW);
  - S = Σ mức của các mục này;
  - phần = mức nếu S ≤ P, ngược lại `mức·P // S`;
  - `p_cls[cls] += phần`; `running |= 1 << cls`.
- `p_other = P − Σ phần`.
- `total` và `day` cộng P·Δt.
- Nếu không `pending`: mục có `cls < n_bind` thì `cls[cls]` cộng phần·Δt.

**Các hàm khác của `Energy`**
- `on(act, cls)`: nếu `act == ACT_ON`, 0 ≤ cls < 8 và không `pending` thì `n_on[cls] = min(255, n_on[cls] + 1)`.
- `date(yymm, dd)`, theo thứ tự:
  1. `self.yymm == 0`: nhận kỳ, xóa `day`, trả ADOPT.
  2. Khác tháng: xóa total, day, cls[], n_on[]; nhận kỳ; trả MONTH.
  3. Khác ngày: xóa day, nhận dd, trả DAY.
  4. Còn lại: trả SAME.
- `bind(names)`, với n = len(names):
  - n < n_bind: `pend_s += 1` (dừng ở 255).
    - Đủ `BIND_WAIT_S` lần thì gắn lại, trả RESET.
    - Chưa đủ thì `pending = True`, trả PENDING.
  - Ngược lại `pend_s = 0`, rồi:
    1. `name_crc(names, n_bind) != bind_crc`: gắn lại, trả RESET.
    2. Đặt `pending = False`.
    3. n > n_bind: `n_bind = n`, `bind_crc = name_crc(names, n)`, trả EXTEND.
    4. Còn lại: trả SAME.
  - "Gắn lại" = xóa cls[] và n_on[]; `n_bind = n`; `bind_crc = name_crc(names, n)`; `pending = False`; `pend_s = 0`.
- `other_wh(n_cls)` = max(0, total.wh − Σ cls[i].wh) với i < min(n_cls, n_bind).
- `reset(yymm, dd, has_time)`: xóa total, day, cls[], n_on[]. Nếu `has_time` thì nhận kỳ. Giữ nguyên gắn tập học và
  `pending`.
- `name_crc(names, n)`: `nilm_proto.crc16_modbus` của n tên ASCII, mỗi tên đệm 0 tới 12 B. Khi n = 0 thì bằng 0xFFFF.

**Đóng gói**
- `pack()` = `struct.pack("<II8IHHBB8B", total.wh, day.wh, *cls.wh, yymm, bind_crc, dd, n_bind, *n_on)`, đủ 54 B.
- `valid(b)` đúng khi cả ba điều sau đều đúng:
  - `len(b) == 54`;
  - hoặc (`yymm == 0` và `dd == 0`), hoặc (26 ≤ yymm // 100 ≤ 99, 1 ≤ yymm % 100 ≤ 12, 1 ≤ dd ≤ 31);
  - `n_bind ≤ 8`.
- `unpack(b)`:
  - `b` không hợp lệ: trả False, trạng thái giữ nguyên.
  - Hợp lệ: nạp các trường; mọi `frac`, `p_cls`, `p_other`, `running`, `pend_s`, `last_t` về 0;
    `pending = has_t = False`.
- `dump()`: 46 số, theo đúng thứ tự:
  1. `total.wh total.frac day.wh day.frac`;
  2. 8 cặp `cls.wh cls.frac`;
  3. 8 số `n_on`;
  4. 8 số `p_cls`;
  5. `p_other running yymm dd n_bind bind_crc pending pend_s has_t last_t`.

**Tiền điện**
- L0 = 0. Wh trong bậc k = kẹp(wh − L_{k−1}·1000, 0, (L_k − L_{k−1})·1000); bậc 5 không có trần.
- m = Σ Wh_k·giá_k (mili-đồng).
- `cost = min(2³² − 1, (m·(100 + vat) + 50_000) // 100_000)`.
- `share` = 0 nếu wh_tot = 0; ngược lại `min(cost, (cost·wh_i + wh_tot // 2) // wh_tot)`.
- `permille` = 0 nếu wh_tot = 0; ngược lại `min(1000, (wh_i·1000 + wh_tot // 2) // wh_tot)`.
- `tier` = k nhỏ nhất trong 1…4 mà wh ≤ L_k·1000; không có thì 5.
- `tariff_ok` đúng khi mọi giá > 0 và 0 < L1 < L2 < L3 < L4.

**File vector**

Mỗi dòng gồm thẻ rồi các số nguyên, cách nhau 1 dấu cách. Dòng bắt đầu bằng `#` là chú thích.

| Thẻ | Nội dung | Test C làm gì |
|---|---|---|
| `c <TÊN> <giá trị>` | WH_UNITS, DT_MAX_MS, P_MAX_DW, BIND_WAIT_S, REC_LEN, CLASS_MAX, NAME_LEN | So với hằng số C |
| `b` | Bắt đầu một chuỗi mới | `nilm_energy_init` |
| `n <tên…>` | Tập học hiện tại, 0–8 tên | Dựng `nilm_train_t`: xóa 0 toàn bộ, đặt `n_cls`, `name[]` |
| `f <t_ms> <flags> <p_dW> [<cls> <mức>]…` | Một khung | `nilm_energy_frame` |
| `o <act> <cls>` | Một quyết định | `nilm_energy_on` |
| `y <yymm> <dd> <kq>` | Sang kỳ | `nilm_energy_date` phải trả kq |
| `k <kq>` | Gắn tập học, lấy tên ở dòng `n` gần nhất | `nilm_energy_bind` phải trả kq |
| `r <yymm> <dd> <has_time>` | Lệnh `kwh reset` | `nilm_energy_reset` |
| `x <46 số>` | Trạng thái mong đợi | So với `dump` |
| `w <n_cls> <wh>` | kWh của Khác | `nilm_energy_other_wh` phải trả wh |
| `p <54 byte>` | Đóng gói | So `nilm_energy_pack`; rồi unpack vào trạng thái mới, pack lại, phải ra đúng 54 byte này |
| `v <54 byte> <0/1>` | Payload bất kỳ | `nilm_energy_valid` |
| `t <L1..L4> <giá1..5> <vat> <ok>` | Đặt biểu giá | `nilm_tariff_ok` phải trả ok |
| `s <wh> <tiền> <bậc>` | Tính theo biểu giá hiện tại | `nilm_tariff_cost`, `nilm_tariff_tier` |
| `h <tiền> <wh_i> <wh_tot> <phần> <‰>` | Chia tiền | `nilm_tariff_share`, `nilm_tariff_permille` |
| `d <sec> <y> <mo> <d> <h> <mi> <s>` | Lịch; đáp án lấy từ `datetime` | `civil_from_sec`, `civil_to_sec` |

**`write_vectors` sinh gì** (hạt giống `random.Random(20261215)`)
- **Chuỗi viết tay:**
  - `co_ban`: 2 thiết bị, S ≤ P.
  - `thu_nho`: S > P.
  - `khung_loi`: khung không VALID, khung STALE.
  - `dt`: hở 5 s; t quay vòng qua 2³².
  - `ky`: ADOPT, SAME, DAY, MONTH.
  - `gan_tap_hoc`: EXTEND → PENDING khi clr → SAME khi nạp lại đúng → RESET khi đổi tên → PENDING 29 lần rồi RESET ở
    lần thứ 30.
  - `bien`: P âm; P 70.000; mức > 65.535; mức âm; cls −1 và 8; n_on lên tới 255.
  - `reset`: có giờ và không có giờ.
- **10 chuỗi ngẫu nhiên**, mỗi chuỗi 2.000 khung:
  - bước 20 ms; 5 % khung hở 40–3.000 ms;
  - P trong 0–30.000; 2 % khung không VALID;
  - 0–4 mục đang chạy, lớp 0–5; thỉnh thoảng có dòng `o`;
  - `k` mỗi 50 khung, với tập tên đổi ngẫu nhiên; `y` mỗi 500 khung;
  - `x` mỗi 50 khung và ở cuối chuỗi; `w` và `p` ở cuối chuỗi.
- **`v`:** 20 payload sửa tay ở biên: yymm 0 với dd 1; yymm 2513; yymm 2512; dd 0, 31, 32; n_bind 8, 9.
- **Biểu giá:** 3 bộ, mỗi bộ có 100 dòng `s` ngẫu nhiên, cộng các biên 0, L_k·1000, L_k·1000 + 1, 2³² − 1.
  - giả A: ngưỡng `(50, 100, 200, 300)`, giá `(1000, 2000, 3000, 4000, 5000)`, vat 8;
  - giả B: cùng ngưỡng và giá, vat 0;
  - chưa đặt: toàn 0.
- **Chia tiền:** 200 dòng `h` ngẫu nhiên, cộng các biên: wh_tot = 0, wh_i > wh_tot, số lớn nhất.
- **Lịch:** 1.000 dòng `d` ngẫu nhiên trong 0…3.155.759.999, cộng các mốc:
  - 0 và 820.540.800;
  - 29/02/2028 00:00:00, 29/02/2028 23:59:59, 01/03/2028;
  - 31/12/2026 23:59:59, 01/01/2027;
  - 31/12/2099 23:59:59.

- [ ] **Step 0: Tạo nhánh.** Chạy `git switch -c nilm-kwh` khi đang ở `nilm-c`, HEAD 2eb67b2.
  - Expected: `Switched to a new branch 'nilm-kwh'`.
- [ ] **Step 1: Viết test** `python/tests/test_energy_ref.py`.
  - GIÁ GIẢ dùng chung: `FAKE = Tariff((50, 100, 200, 300), (1000, 2000, 3000, 4000, 5000), 8)`.
  - Bộ cộng và chia P:
    - `test_acc_carries_whole_wh`: `add(36_000_005)` → `(wh, frac) == (1, 5)`; tiếp `add(35_999_995)` → `(2, 0)`.
    - `test_split_keeps_levels_when_below_p`: `split(1500, [800, 400]) == ([800, 400], 300)`.
    - `test_split_scales_when_levels_exceed_p`: `split(1000, [800, 400]) == ([666, 333], 1)`;
      `split(0, [500]) == ([0], 0)`.
  - Khung:
    - `test_frame_accumulates_total_day_devices`:
      - `bind(["a"]) == EXTEND`;
      - 11 khung t = 0, 1000 … 10000, VALID, P 3600, runs `[(0, 3600)]`;
      - Expected: `total.wh == day.wh == cls[0].wh == 1`, mọi frac = 0, `other_wh(1) == 0`.
    - `test_invalid_or_stale_frame_counts_zero`:
      - 4 khung, P 1000: t=0 VALID; t=1000 flags 0; t=2000 VALID|STALE; t=3000 VALID;
      - Expected: `total.frac == 1_000_000` (chỉ khung cuối được cộng, Δt 1000).
    - `test_dt_clamped_and_wraps`:
      - P 1000: t = 2³² − 500, rồi t = 500 → `total.frac == 1_000_000`;
      - rồi t = 10.500 → `total.frac == 3_000_000` (Δt bị kẹp ở 2000).
    - `test_frame_clamps_extremes`:
      - P −500, không có mục chạy → `p_other == 0`;
      - P 70.000, runs `[(0, 80_000), (-1, 500), (8, 500), (1, -20)]` → `p_cls[0] == 65535`, `p_cls[1] == 0`,
        `running == 0b11`, `p_other == 0`.
  - Sang kỳ, gắn, đếm:
    - `test_date_adopt_day_month`, trên một Energy mới:
      - `date(2612, 15) == ADOPT`, tổng giữ nguyên, `day` về 0;
      - gọi lại `date(2612, 15) == SAME`;
      - `date(2612, 16) == DAY`, tổng giữ nguyên;
      - `date(2701, 1) == MONTH`, total, cls, n_on về 0.
    - `test_bind_extend_pending_reset`:
      - `bind(["a", "b"]) == EXTEND`, `n_bind == 2`;
      - `bind([]) == PENDING`; 2 khung P 1000 với runs `[(0, 500)]` → `cls[0].frac == 0`;
      - `bind(["a", "b"]) == SAME`, `pending` sai;
      - `bind(["x", "b"]) == RESET`: cls[] và n_on[] về 0, `bind_crc == name_crc(["x", "b"], 2)`.
    - `test_bind_pending_times_out`: `bind(["a", "b", "c"])` (EXTEND); 29 lần `bind(["a"]) == PENDING`; lần thứ 30
      `== RESET`, khi đó `n_bind == 1` và `pending` sai.
    - `test_on_counts_and_saturates`:
      - 300 lần `on(1, 0)` → `n_on[0] == 255`;
      - `on(2, 0)`, `on(1, -1)`, `on(1, 8)` không đổi gì;
      - khi đang pending thì không đếm.
    - `test_reset_keeps_period_without_time`: kỳ 2612/15.
      - `reset(2701, 2, False)`: kỳ vẫn 2612/15, các số về 0;
      - `reset(2701, 2, True)`: kỳ thành 2701/2;
      - `n_bind` giữ nguyên.
  - Đóng gói:
    - `test_pack_layout`: dựng trạng thái tay; `struct.unpack("<II8IHHBB8B", pack())` khớp từng trường; `len == 54`.
    - `test_valid_rejects_bad_period_and_nbind`, viết theo cặp (yymm, dd) hoặc n_bind:
      - False: (0, 1), (2513, 1), (2512, 1), (2612, 0), (2612, 32), n_bind 9;
      - True: (0, 0), (2612, 31), n_bind 8.
    - `test_unpack_roundtrip_and_reject`:
      - `e2.unpack(b)` là True với `b = e.pack()`; `e2.pack() == b`; mọi frac của e2 bằng 0;
      - với payload xấu: `unpack` trả False và `e2.pack()` không đổi.
    - `test_name_crc`: `name_crc([], 0) == 0xFFFF`; `name_crc(["a"], 1) == crc16_modbus(b"a" + bytes(11))`.
  - Tiền:
    - `test_cost_tiers_fake_prices`: `cost_vnd(FAKE, wh)` với wh = 150_000 → 324_000; 350_000 → 1_188_000; 1 → 1;
      0 → 0.
    - `test_tier_boundaries`: wh = 0 → 1; 50_000 → 1; 50_001 → 2; 300_000 → 4; 300_001 → 5.
    - `test_share_and_permille`:
      - `share_vnd(324_000, 50_000, 150_000) == 108_000`; `permille(50_000, 150_000) == 333`;
      - `share_vnd(1000, 1, 3) == 333`;
      - wh_tot = 0 thì cả hai bằng 0;
      - `permille(5, 3) == 1000`.
    - `test_tariff_ok_rules`: toàn 0 → False; ngưỡng (50, 50, 200, 300) → False; một giá bằng 0 → False;
      FAKE → True.
  - File vector:
    - `test_vectors_written`: `write_vectors(tmp)` trả > 0; có đủ các thẻ c b n f o y k r x w p v t s h d; có
      ≥ 1.000 dòng `d`.
- [ ] **Step 2: Chạy** `py -3.11 -I -m unittest discover -s python/tests`.
  - Expected: lỗi import `energy_ref`.
- [ ] **Step 3: Viết** `python/energy_ref.py` theo Interfaces. Lệnh `--vectors PATH` viết theo kiểu argparse của
  `dsp_ref.py`.
- [ ] **Step 4: Chạy lại.**
  - Expected: `Ran 83 tests … OK` (62 test cũ + 21 test mới).
- [ ] **Step 5: Ghi sổ và commit.**
  - Tạo sổ. Dòng đầu: `# Sổ — kế hoạch docs/superpowers/plans/2026-12-15-kwh-tien-dien.md`. Thêm dòng
    `Task 1: complete …`.
  - `git add` 5 file: `python/energy_ref.py`, `python/tests/test_energy_ref.py`, spec, file kế hoạch này, sổ.
  - `git commit -m "nilm-kwh T1: mo hinh Python energy_ref, spec va ke hoach"`.

### Task 2: Phần chung C: lịch, in số có dấu chấm, chọn ô nhật ký, đọc vector

**Files:**
- Create:
  - `firmware/NILM_FW/App/common/civil.h/.c`, `App/common/nv_log.h/.c`;
  - `firmware/NILM_FW/tests/host/tvec.h/.c`, `tests/host/test_civil.c`.
- Modify:
  - `App/common/fmt.h/.c`: thêm `fmt_u32_grp`;
  - `App/app.cmake`: thêm `civil.c`, `nv_log.c` vào `APP_SRC_COMMON`;
  - `tools/host_test.py`: gọi `energy_ref.py --vectors build/host/energy_vectors.txt` giống cách đang gọi
    `dsp_ref.py`; sửa docstring.
- Không sửa `test_nilm_vectors.c` và `test_vectors.c`: chúng giữ bộ đọc riêng.

**Interfaces:**
- Produces:
  ```c
  /* civil.h — giây tính từ 2000-01-01 00:00:00 giờ Việt Nam (UTC+7) */
  #define CIVIL_STR_LEN 20U                     /* "YYYY-MM-DD HH:MM:SS" + '\0' */
  typedef struct { uint16_t y; uint8_t mo, d, h, mi, s; } civil_t;
  void civil_from_sec(uint32_t sec, civil_t *c);                        /* mọi u32 (tới năm 2136) */
  APP_MUST_CHECK app_err_t civil_to_sec(const civil_t *c, uint32_t *sec); /* PARAM: ngoài 2000–2099, ngày/giờ sai */
  APP_MUST_CHECK app_err_t civil_parse(const char *date, const char *time, uint32_t *sec);
  void civil_format(const civil_t *c, char out[CIVIL_STR_LEN]);
  uint16_t civil_yymm(const civil_t *c);       /* (y − 2000)·100 + mo */
  /* fmt.h */
  void fmt_u32_grp(fmt_t *f, uint32_t v, char sep);   /* 98500, '.' → "98.500" */
  /* nv_log.h — trang nhật ký n ô ghi tuần tự */
  #define NV_LOG_BLANK 0U   /* ô trắng (toàn 0xFF) */
  #define NV_LOG_BAD   1U   /* có dữ liệu nhưng hỏng: CRC, kiểu, dải */
  #define NV_LOG_OK    2U
  void nv_log_scan(const uint8_t *st, const uint32_t *seq, uint8_t n, uint8_t *best, uint8_t *next);
  APP_MUST_CHECK app_err_t nv_log_plan(uint8_t next, uint8_t n, bool urgent, bool *erase, uint8_t *slot);
  /* tests/host/tvec.h — bộ đọc vector dùng chung cho test mới (dòng ≤ 1023 ký tự) */
  typedef struct { FILE *fp; uint32_t no; char tag; char line[1024]; } tvec_t;
  bool tvec_open(tvec_t *v, const char *file);          /* false kèm lời nhắc nếu thiếu file */
  bool tvec_next(tvec_t *v);                            /* bỏ dòng trống và dòng '#' */
  uint32_t tvec_ints(const tvec_t *v, int64_t *out, uint32_t max);
  bool tvec_word(const tvec_t *v, uint32_t k, char *out, size_t cap);   /* từ thứ k sau thẻ (dòng c, n) */
  ```
- Luật của `civil_parse`:
  - đúng 10 và 8 ký tự; chữ số ở đúng chỗ; dấu `-` và `:` ở đúng chỗ;
  - sau đó gọi `civil_to_sec`.
- Luật của `nv_log_scan`:
  - `best` = ô OK có seq lớn nhất; seq bằng nhau thì lấy ô đứng sau; không có ô OK thì `best = n`.
  - `next` = ô ngay sau ô không BLANK cuối cùng; cả trang BLANK thì `next = 0`.
- Luật của `nv_log_plan`:
  - Khẩn: `next < n` → không xóa, ghi ô `next`; ngược lại trả FULL.
  - Thường: `next ≥ n − 1` → xóa trang, ghi ô 0; ngược lại không xóa, ghi ô `next`.

- [ ] **Step 1: Viết test** `tests/host/test_civil.c`.
  - Lịch:
    - `civil_vec`: với mọi dòng `d`, `civil_from_sec` ra đúng các trường và `civil_to_sec` trả lại đúng sec.
      `CHECK(n_d >= 1000)`.
    - `civil_parse_valid`: `("2026-12-15", "08:30:05")` → OK và sec = 850638605; `("2028-02-29", "23:59:59")` → OK.
    - `civil_parse_rejects`: mọi cặp sau trả PARAM:
      - `("2026-02-29", "00:00:00")`, `("2026-13-01", "00:00:00")`;
      - `("2026-12-15", "24:00:00")`, `("2026-12-15", "08:60:00")`;
      - `("2026-1-05", "00:00:00")`, `("2100-01-01", "00:00:00")`, `("1999-12-31", "23:59:59")`;
      - `("2026-12-15", "8:30:05")`, `("2026/12/15", "08:30:05")`, `("2026-12-1a", "08:30:05")`.
    - `civil_format_pads`: sec 850638605 → `"2026-12-15 08:30:05"`; sec 0 → `"2000-01-01 00:00:00"`;
      `civil_yymm == 2612`.
  - In số:
    - `fmt_u32_grp_inserts_dots`: 0 → "0"; 999 → "999"; 1000 → "1.000"; 98500 → "98.500"; 1234567 → "1.234.567";
      4294967295 → "4.294.967.295".
  - Chọn ô nhật ký (n = 16):
    - `nv_log_scan_picks_highest_seq`: OK seq 5, 7, 6 rồi BLANK → `best 1`, `next 3`.
    - `nv_log_scan_tie_takes_later`: OK 5, BAD, OK 5, rồi BLANK → `best 2`, `next 3`.
    - `nv_log_scan_blank_hole_and_full`:
      - OK 1, BLANK, OK 2, rồi BLANK → `best 2`, `next 3`;
      - toàn BLANK → `best 16`, `next 0`;
      - toàn OK, seq = số ô → `best 15`, `next 16`;
      - toàn BAD → `best 16`, `next 16`.
    - `nv_log_plan_normal_erases_at_last_slot`: next 0 → (không xóa, ô 0); 14 → (không xóa, ô 14); 15 → (xóa, ô 0);
      16 → (xóa, ô 0).
    - `nv_log_plan_urgent_never_erases`: next 15 → (không xóa, ô 15), trả OK; 16 → FULL.
- [ ] **Step 2: Chạy** `host_test.py`.
  - Expected: lỗi biên dịch (chưa có `civil.h`).
- [ ] **Step 3: Viết** `civil.c`, `fmt_u32_grp`, `nv_log.c`, `tvec.c`, rồi sửa `host_test.py`.
  - `civil_from_sec` dùng thuật toán days-from-civil của Hinnant, tính trên số nguyên, không dùng stdlib.
- [ ] **Step 4: Chạy lại.**
  - `host_test.py` → Expected: `ALL PASS`.
  - `build.py` → Expected: `BUILD OK`.
- [ ] **Step 5: Ghi sổ và commit.** `nilm-kwh T2: civil, nv_log, fmt_u32_grp, bo doc vector`.

### Task 3: `nilm_energy` C khớp từng bit

**Files:**
- Create: `App/nilm/nilm_energy.h/.c`, `tests/host/test_energy.c`
- Modify:
  - `App/config/app_config.h`: thêm khối KWH với `KWH_DT_MAX_MS 2000U`, `KWH_P_MAX_DW 65535`, `KWH_BIND_WAIT_S 30U`;
  - `App/common/nv_record.h`: thêm `NV_TYPE_KWH 6U`;
  - `App/app.cmake`.

**Interfaces:**
- Consumes:
  - `nilm_run_t` và `NILM_ACT_ON` từ `nilm_core.h`;
  - `nilm_train_t` (`n_cls`, `name[8][12]`);
  - `crc16_modbus`; `MeasFrame`; `tvec_*` (Task 2).
- Produces:
  ```c
  #define NILM_WH_UNITS       36000000U   /* 0,1 W × 1 ms → 1 Wh */
  #define NILM_ENERGY_REC_LEN 54U
  #define NILM_DATE_SAME 0U
  #define NILM_DATE_ADOPT 1U
  #define NILM_DATE_DAY 2U
  #define NILM_DATE_MONTH 3U
  #define NILM_BIND_SAME 0U
  #define NILM_BIND_PENDING 1U
  #define NILM_BIND_RESET 2U
  #define NILM_BIND_EXTEND 3U
  typedef struct { uint32_t wh; uint32_t frac; } nilm_acc_t;          /* frac < NILM_WH_UNITS */
  typedef struct {
      nilm_acc_t total, day, cls[NILM_CLASS_MAX];
      uint32_t last_t_ms;
      uint16_t p_cls_dW[NILM_CLASS_MAX];   /* phần P hiện tại của từng lớp */
      uint16_t p_other_dW;
      uint16_t yymm, bind_crc;             /* yymm 0 = kỳ chưa biết */
      uint8_t n_on[NILM_CLASS_MAX];
      uint8_t dd, n_bind, running, pend_s; /* running: bit lớp đang chạy */
      bool pending, has_t;
  } nilm_energy_t;                         /* 120 B */
  void nilm_energy_init(nilm_energy_t *e);
  void nilm_energy_frame(nilm_energy_t *e, const MeasFrame *m, const nilm_run_t *run, uint8_t n_run);
  void nilm_energy_on(nilm_energy_t *e, uint8_t act, int8_t cls);
  uint8_t nilm_energy_date(nilm_energy_t *e, uint16_t yymm, uint8_t dd);          /* NILM_DATE_* */
  uint8_t nilm_energy_bind(nilm_energy_t *e, const nilm_train_t *t);              /* NILM_BIND_*; n_cls kẹp ≤ 8 */
  uint16_t nilm_energy_name_crc(const nilm_train_t *t, uint8_t n);
  uint32_t nilm_energy_other_wh(const nilm_energy_t *e, uint8_t n_cls);
  void nilm_energy_reset(nilm_energy_t *e, uint16_t yymm, uint8_t dd, bool has_time);
  void nilm_energy_pack(const nilm_energy_t *e, uint8_t out[NILM_ENERGY_REC_LEN]);   /* LE, từng trường */
  bool nilm_energy_valid(const uint8_t in[NILM_ENERGY_REC_LEN]);
  APP_MUST_CHECK app_err_t nilm_energy_unpack(nilm_energy_t *e, const uint8_t in[NILM_ENERGY_REC_LEN]);
                                           /* RANGE nếu !valid, khi đó e giữ nguyên */
  ```
- Luật tính: đúng như Task 1. Hàm `dump` trong test in đúng 46 số theo thứ tự của `Energy.dump`.

- [ ] **Step 1: Viết test** `tests/host/test_energy.c`. Bỏ qua các thẻ t, s, h, d (Task 2 và 4 đọc).
  - `nilm_vec_energy`: chạy theo bảng thẻ ở Task 1.
    - In 8 chỗ lệch đầu tiên, kèm số dòng.
    - `CHECK_EQ(bad, 0)`; `CHECK(n_x >= 400)`.
  - `nilm_vec_energy_consts`: các dòng `c` khớp `NILM_WH_UNITS`, `KWH_DT_MAX_MS`, `KWH_P_MAX_DW`, `KWH_BIND_WAIT_S`,
    `NILM_ENERGY_REC_LEN`, `NILM_CLASS_MAX`, `NILM_NAME_LEN`.
  - `nilm_energy_unpack_rejects_bad`: payload có yymm 2513 → trả RANGE, và `memcmp` cho thấy `e` không đổi.
  - `nilm_energy_name_crc_empty`: `nilm_energy_name_crc(&t, 0) == 0xFFFF`.
- [ ] **Step 2: Chạy** `host_test.py`.
  - Expected: lỗi biên dịch.
- [ ] **Step 3: Viết** `nilm_energy.c` theo luật tính ở Task 1.
- [ ] **Step 4: Chạy lại.**
  - `host_test.py` → Expected: `ALL PASS`.
  - `build.py` và `--preset Release` → Expected: `BUILD OK`. Ghi kích thước vào sổ.
- [ ] **Step 5: Ghi sổ và commit.** `nilm-kwh T3: nilm_energy khop energy_ref`.

### Task 4: `nilm_tariff` C khớp từng bit

**Files:**
- Create: `App/nilm/nilm_tariff.h/.c`
- Modify:
  - `App/config/app_config.h`: `TARIFF_LIMIT_KWH_1..4` = 100U, 200U, 400U, 700U; `TARIFF_PRICE_VND_1..5` = 1901U,
    2289U, 2894U, 3456U, 3844U; `TARIFF_VAT_PCT 8U`. Chú thích: "biểu giá sinh hoạt từ 1/11/2026 (SGGP: QĐ 2892/QĐ-BCT),
    đơn giá chưa VAT; VAT 8 % tới 31/12/2026, sau đó có thể về 10 %; đặt mọi giá = 0 thì không hiện tiền";
  - `App/app.cmake`, `tests/host/test_energy.c`.

**Interfaces:**
- Produces:
  ```c
  typedef struct { uint16_t limit_kwh[4]; uint16_t price_vnd[5]; uint8_t vat_pct; } nilm_tariff_t;
  bool nilm_tariff_ok(const nilm_tariff_t *t);
  uint32_t nilm_tariff_cost(const nilm_tariff_t *t, uint32_t wh);       /* đồng, đã gồm VAT */
  uint8_t nilm_tariff_tier(const nilm_tariff_t *t, uint32_t wh);        /* 1..5 */
  uint32_t nilm_tariff_share(uint32_t cost, uint32_t wh_i, uint32_t wh_tot);
  uint16_t nilm_tariff_permille(uint32_t wh_i, uint32_t wh_tot);
  ```

- [ ] **Step 1: Viết test.**
  - `nilm_vec_tariff`: đọc các dòng t, s, h. `CHECK_EQ(bad, 0)`; `CHECK(n_s >= 300 && n_h >= 200)`.
  - `nilm_tariff_zero_not_ok`: struct toàn 0 → `nilm_tariff_ok == false`.
  - `nilm_tariff_config_values`: struct dựng từ `TARIFF_*` của `app_config.h` → `ok == true`; `cost(100000) == 205308`;
    `cost(150000) == 328914`; `cost(700000) == 2197368`; `cost(800000) == 2612520`; `tier(700000) == 4`;
    `tier(700001) == 5`.
- [ ] **Step 2: Chạy** `host_test.py`.
  - Expected: lỗi biên dịch.
- [ ] **Step 3: Viết** `nilm_tariff.c`. Tính m và tiền trên u64, theo công thức ở Task 1.
- [ ] **Step 4: Chạy lại.**
  - `host_test.py` → Expected: `ALL PASS`.
  - `build.py` → Expected: `BUILD OK`. Ghi kích thước vào sổ.
- [ ] **Step 5: Ghi sổ và commit.** `nilm-kwh T4: nilm_tariff 5 bac, VAT, chia tien`.

### Task 5: `bsp_rtc` điều khiển bằng thanh ghi

**Files:**
- Create: `App/bsp/bsp_rtc.h/.c`
- Modify:
  - `App/config/app_config.h`: `RTC_SEC_MIN 820540800U`, `RTC_LSE_TIMEOUT_MS 5000U`, `RTC_SPIN_MAX 100000U`. Số
    cuối là số vòng chờ RSF/RTOFF tối đa, khoảng 14 ms;
  - `App/app/app_main.c`: gọi `bsp_rtc_init()` ngay sau `bsp_wdg_init()`;
  - `App/app.cmake`.

**Interfaces:**
- Produces:
  ```c
  #define BSP_RTC_OFF   0U   /* chưa init */
  #define BSP_RTC_START 1U   /* đang chờ LSE */
  #define BSP_RTC_RUN   2U
  #define BSP_RTC_FAIL  3U   /* LSE không lên trong RTC_LSE_TIMEOUT_MS, hoặc chờ RSF/RTOFF quá hạn */
  void bsp_rtc_init(void);                    /* trước RTOS, sau bsp_fault_init (cần DBP đã bật); không chờ LSE */
  void bsp_rtc_poll(uint32_t now_ms);         /* T_NILM gọi mỗi 1 s */
  uint8_t bsp_rtc_state(void);
  const char *bsp_rtc_state_name(uint8_t st); /* "OFF" "START" "RUN" "FAIL" */
  APP_MUST_CHECK app_err_t bsp_rtc_get(uint32_t *sec);   /* STATE nếu chưa RUN */
  APP_MUST_CHECK app_err_t bsp_rtc_set(uint32_t sec);    /* STATE nếu chưa RUN; TIMEOUT nếu RTOFF không lên */
  uint32_t bsp_rtc_error_count(void);
  ```

- [ ] **Step 1: Viết** `bsp_rtc.c` theo trình tự thanh ghi dưới đây (RM0008 mục 18). Mọi vòng chờ dừng sau
  `RTC_SPIN_MAX` lần; quá hạn thì chuyển FAIL (hoặc trả TIMEOUT), và cộng 1 lỗi.
  1. **`init`**: đọc `RCC->BDCR`.
     - Nếu `RTCEN`, `RTCSEL == RCC_BDCR_RTCSEL_LSE` và `LSERDY` đều đúng (có pin, RTC đang chạy): xóa
       `RTC_CRL_RSF`, chờ RSF lên, chuyển RUN.
     - Nếu không:
       - `RTCSEL` khác 0 và khác LSE: đặt rồi xóa `RCC_BDCR_BDRST`;
       - đặt `RCC_BDCR_LSEON`, ghi t0 = `bsp_sys_ms()`, chuyển START.
  2. **`poll`** (khi ở START):
     - Có `LSERDY`:
       1. đặt `RTCSEL_LSE`, rồi đặt `RTCEN`;
       2. xóa RSF, chờ RSF;
       3. chờ `RTC_CRL_RTOFF`; đặt `CNF`;
       4. ghi `PRLH = 0`, `PRLL = 32767`, `CNTH = 0`, `CNTL = 0`;
       5. xóa `CNF`, chờ RTOFF, chuyển RUN.
     - Chưa có `LSERDY` mà `now − t0 ≥ RTC_LSE_TIMEOUT_MS`: chuyển FAIL, cộng 1 lỗi, không thử lại.
  3. **`get`**: đọc `CNTH`, `CNTL`, `CNTH` lần nữa. Hai lần CNTH khác nhau thì đọc lại `CNTL`.
     Kết quả: `sec = (CNTH << 16) | CNTL`.
  4. **`set`**: chờ RTOFF; đặt `CNF`; ghi `CNTH`, `CNTL`; xóa `CNF`; chờ RTOFF.
- [ ] **Step 2: Build.**
  - `build.py` và `--preset Release` → Expected: `BUILD OK`; check_rules không báo A3/D4.
  - `build.py --analyze` → Expected: không có cảnh báo trong `bsp_rtc.c`.
  - Phần này chỉ thử được trên mạch, ở Task 11.
- [ ] **Step 3: Ghi sổ và commit.** `nilm-kwh T5: bsp_rtc thanh ghi, khong cho LSE`.

### Task 6: `svc_energy`, nạp và ghi trang 63, nối vào T_NILM

**Files:**
- Create: `App/services/svc_energy.h/.c`
- Modify:
  - `App/services/svc_storage.h/.c`, `App/services/svc_nilm.c`, `App/app/app_main.c`, `App/app.cmake`;
  - `App/config/app_config.h`:
    - `APP_FW_VERSION_STR "1.1.0"`;
    - `NV_KWH_ADDR 0x0800FC00U`, `KWH_REC_LEN 64U`, `KWH_SLOTS 16U`, `KWH_LOCK_MS 20U`, `KWH_TICK_MS 1000U`;
    - sửa chú thích của `NV_NILM_ADDR`;
  - `docs/00_PhanTich_DeTai.md` mục B5.3 (G4): trang 63, 16 ô × 64 B, bảng payload ở spec 5.6, ô cuối dành cho ghi
    khẩn, tuổi thọ 2,85 năm thay cho 9,5 năm, rủi ro khi xóa trang.

**Interfaces:**
- Consumes: Task 2–5.
- Produces (`svc_energy.h`):
  ```c
  #define SVC_ENERGY_OTHER 0xFFU          /* chỉ số "Khác" cho svc_energy_dev */
  typedef struct {
      uint32_t sec;                       /* giờ RTC; 0 = chưa có giờ */
      uint32_t wh_total, wh_day, wh_other;
      uint32_t vnd;                       /* tiền tổng tháng; chỉ đúng khi tariff_ok */
      uint16_t yymm, bind_crc, p_other_dW;
      uint8_t dd, n_bind, n_cls, tier;    /* n_cls: số lớp ở nhịp 1 s gần nhất; tier 0 khi chưa có giá */
      uint8_t rtc, load;                  /* BSP_RTC_*; app_err_t khi nạp nhật ký lúc khởi động */
      bool pending, tariff_ok;
  } svc_energy_sum_t;
  typedef struct { uint32_t wh, vnd; uint16_t p_dW, permille; uint8_t n_on; bool on; } svc_energy_dev_t;
  void svc_energy_init(void);             /* trước RTOS, sau bsp_rtc_init và svc_nilm_init */
  void svc_energy_frame_locked(const MeasFrame *m, const nilm_core_t *c);
  void svc_energy_event_locked(const nilm_decision_t *d);
  void svc_energy_tick_locked(uint32_t now_ms, const nilm_train_t *t);    /* tự giới hạn 1 lần / KWH_TICK_MS */
  APP_MUST_CHECK app_err_t svc_energy_sum(svc_energy_sum_t *s);           /* TIMEOUT: khóa quá NILM_LOCK_MS */
  APP_MUST_CHECK app_err_t svc_energy_dev(uint8_t cls, svc_energy_dev_t *d); /* RANGE nếu cls ≥ 8 và ≠ OTHER */
  APP_MUST_CHECK app_err_t svc_energy_set_time(uint32_t sec);             /* STATE nếu RTC chưa RUN */
  APP_MUST_CHECK app_err_t svc_energy_reset_month(void);
  APP_MUST_CHECK app_err_t svc_energy_pack(uint8_t out[NILM_ENERGY_REC_LEN], uint32_t timeout_ms);
  ```
- Produces (`svc_storage.h`):
  ```c
  #define SVC_STORAGE_REQ_KWH        3U   /* ghi ngay, luôn ghi: sang kỳ, gắn lại, kwh save/reset */
  #define SVC_STORAGE_REQ_KWH_URGENT 4U   /* mất điện: ô trắng, không xóa trang */
  /* svc_storage_stats_t thêm: uint32_t kwh_seq; uint32_t kwh_urgent; uint8_t kwh_next; */
  APP_MUST_CHECK app_err_t svc_storage_load_kwh(uint8_t payload[NILM_ENERGY_REC_LEN]);   /* trước RTOS */
  APP_MUST_CHECK app_err_t svc_storage_request_save_kwh(void);     /* FULL nếu hàng đợi đầy */
  APP_MUST_CHECK app_err_t svc_storage_request_urgent_kwh(void);
  ```

**svc_energy làm gì**
- Biến tĩnh: `nilm_energy_t`; giờ hiện tại; giờ chờ đặt và cờ của nó; `n_cls`; trạng thái RTC; kết quả nạp; cờ
  `want_save`; mốc tick.
- Biểu giá: `static const nilm_tariff_t` dựng từ các hằng `TARIFF_*`.
- **`init`** (chạy trước RTOS, nên không cần khóa):
  1. `nilm_energy_init`.
  2. `load = svc_storage_load_kwh(p)`; nếu OK thì `load = nilm_energy_unpack`.
  3. `nilm_energy_bind(&e, svc_nilm_train_locked())`. Kết quả RESET hoặc EXTEND thì đặt `want_save`.
- **`frame_locked`**: gọi `nilm_energy_frame(&e, m, c->run, c->n_run)`.
- **`event_locked`**: gọi `nilm_energy_on(&e, d->act, d->cls)`.
- **`tick_locked`**: lần đầu, rồi cứ mỗi `KWH_TICK_MS`:
  1. `bsp_rtc_poll`.
  2. Có giờ chờ đặt và RTC đang RUN: `bsp_rtc_set`, rồi xóa cờ chờ (lỗi đã được bsp_rtc đếm).
  3. Chép trạng thái RTC.
  4. `bsp_rtc_get` OK và sec ≥ `RTC_SEC_MIN`: lưu sec; đổi sang `civil`; gọi `nilm_energy_date`. Kết quả khác SAME
     thì đặt `want_save`. Không có giờ thì sec = 0.
  5. `n_cls = t->n_cls`; gọi `nilm_energy_bind`. Kết quả RESET hoặc EXTEND thì đặt `want_save`.
  6. Có `want_save` và `svc_storage_request_save_kwh() == APP_OK` thì xóa `want_save`.
- **`sum` và `dev`**: lấy khóa trong `NILM_LOCK_MS`. Tiền, bậc và ‰ dùng `nilm_tariff_*`. Khi chưa có giá thì tiền = 0.
  - Mỗi lớp i: `wh = cls[i].wh`, `p = p_cls_dW[i]`, `n_on[i]`, `on` = bit i của `running`.
  - Với `SVC_ENERGY_OTHER`: `wh = other_wh(n_cls)`, `p = p_other_dW`, `n_on = 0`, `on = false`.
- **`set_time`**: trong khóa, kiểm RTC đang RUN, rồi ghi giờ chờ đặt.
- **`reset_month`**: trong khóa, gọi `nilm_energy_reset(&e, kỳ của giờ hiện tại, has_time = sec ≠ 0)` và đặt
  `want_save`.
- **`pack`**: lấy khóa trong `timeout_ms`, gọi `nilm_energy_pack`.

**T_NILM (`svc_nilm.c`)**
- `step()`:
  - có quyết định: gọi `ev_put(&d)` rồi `svc_energy_event_locked(&d)`;
  - mọi khung: sau đó gọi `svc_energy_frame_locked(m, &s_core)`.
- Vòng lặp: hết hạn chờ khung không `continue` nữa, mà vẫn lấy khóa. Đã lấy khóa thì:
  1. nếu có khung: chạy `step`;
  2. `svc_energy_tick_locked(bsp_sys_ms(), &s_train)`;
  3. mở khóa.
- Biến `miss` chỉ tăng khi có khung mà không lấy được khóa.
- `app_main_init`: gọi `svc_energy_init()` ngay sau `svc_nilm_init()`.

**svc_storage làm gì**
- **`load_kwh`** (trước RTOS):
  - Đọc 16 ô, mỗi ô 64 B, vào `s_nbuf` sẵn có. `nv_record_unpack(type NV_TYPE_KWH)` rồi `nilm_energy_valid`:
    - OK → NV_LOG_OK;
    - EMPTY → BLANK;
    - còn lại → BAD.
  - Gọi `nv_log_scan`. Có ô `best`: đọc lại ô đó, đặt `kwh_seq = seq`, `last_crc = crc16_modbus(payload)`, trả OK.
  - Không có: toàn BLANK thì trả EMPTY, ngược lại trả CRC; `last_crc = 0`.
  - Luôn đặt `kwh_next = next`.
- **`save_kwh(urgent, force)`**:
  1. `svc_energy_pack(p, KWH_LOCK_MS)`, tính `c = crc16_modbus(p)`.
  2. Không `force` mà `c == last_crc`: bỏ qua; không đếm, cũng không tính là lỗi.
  3. `nv_log_plan(kwh_next, KWH_SLOTS, urgent, …)`.
  4. Cần xóa: xóa trang `NV_KWH_ADDR`. Xóa hỏng thì `kwh_next = KWH_SLOTS` và trả lỗi.
  5. `kwh_next = slot + 1`.
  6. `nv_record_pack(s_nbuf, KWH_REC_LEN, NV_TYPE_KWH, kwh_seq + 1, p, 54)`.
  7. `bsp_flash_write(NV_KWH_ADDR + slot·64)`, rồi `verify`.
  8. OK: `kwh_seq++`, `last_crc = c`; nếu là ghi khẩn thì `kwh_urgent++`.
- **Task loop**: chờ 500 ms như cũ.
  - Lúc bắt đầu: `due = now + STORAGE_PERIOD_MS`. Nếu `kwh_next ≥ KWH_SLOTS` thì ghi ngay, với `force`.
  - `REQ_KWH` → `save_kwh(false, true)`.
  - `REQ_KWH_URGENT` → `save_kwh(true, false)`. FULL tính là lỗi.
  - Sau mỗi yêu cầu, và mỗi lần hết hạn chờ: nếu `now − due ≥ 0` thì `due += STORAGE_PERIOD_MS` và gọi
    `save_kwh(false, false)`.
  - Mỗi lần ghi thật, đếm vào `saves` hoặc `errors` như các bản ghi khác.

- [ ] **Step 1: Viết** theo Interfaces và các mục mô tả ở trên. Sửa docs/00 B5.3.
- [ ] **Step 2: Kiểm.**
  - `build.py` và `--preset Release` → Expected: `BUILD OK`, trong giới hạn C4, không có cảnh báo
    `-Wstack-usage`.
  - `host_test.py` → Expected: `ALL PASS`.
  - unittest python → Expected: `Ran 83 tests … OK`.
  - Phần này dùng RTOS và flash nên không thử được trên PC: thử trên mạch ở Task 11. Phần thuần đã có test ở Task 2–4.
- [ ] **Step 3: Ghi sổ và commit.** Thông điệp `nilm-kwh T6: svc_energy, nhat ky trang 63, noi T_NILM`. Commit kèm
  `BAN_GIAO.md` và kích thước.

### Task 7: Phát hiện mất điện nhanh (`dsp_vloss`) và ghi khẩn

**Files:**
- Create: `App/dsp/dsp_vloss.h/.c`, `tests/host/test_vloss.c`
- Modify:
  - `App/config/app_config.h`: `KWH_VLOSS_MV 110000`, `KWH_VARM_MV 176000`, `KWH_ARM_FRAMES 50U`;
  - `App/services/svc_meas.h/.c`: thêm `vloss_trips` và `vloss_qfull` vào `svc_meas_stats_t`;
  - `App/app.cmake`.

**Interfaces:**
- Consumes: `svc_storage_request_urgent_kwh` (Task 6).
- Produces:
  ```c
  typedef struct { uint8_t n_ok; bool armed; } dsp_vloss_t;
  void dsp_vloss_init(dsp_vloss_t *v);
  bool dsp_vloss_push(dsp_vloss_t *v, const MeasFrame *m);   /* true đúng 1 lần cho mỗi lần mất điện sau khi đã canh */
  ```
- Luật:
  - Đang canh: khung có `v_mV < KWH_VLOSS_MV` → bỏ canh, `n_ok = 0`, trả true.
  - Chưa canh: khung có cờ VALID và `v_mV ≥ KWH_VARM_MV` → `n_ok++` (dừng ở `KWH_ARM_FRAMES`); đủ thì chuyển sang
    canh. Khung khác → `n_ok = 0`.
- Trong `svc_meas`: `process_half` gọi `dsp_vloss_push` ngay sau `dsp_calib_apply`. Trả true thì:
  - `vloss_trips++`;
  - gọi `svc_storage_request_urgent_kwh()`, không chờ; lỗi thì `vloss_qfull++`.

- [ ] **Step 1: Viết test** `tests/host/test_vloss.c`.
  - `dsp_vloss_arms_after_50_frames`:
    - 49 khung 230 V có VALID, rồi 1 khung 50 V → false;
    - thêm 50 khung 230 V, rồi 1 khung 50 V → true.
  - `dsp_vloss_trips_once`: sau lần true, 10 khung 0 V đều false; 50 khung 230 V rồi 1 khung 0 V → true.
  - `dsp_vloss_usb_never_arms`: 1.000 khung 0 V có VALID → không lần nào true.
  - `dsp_vloss_needs_valid_and_continuous`:
    - 50 khung 230 V không có VALID, rồi khung 0 V → false;
    - 30 khung có VALID, 1 khung 150 V, 30 khung có VALID, rồi khung 0 V → false (đếm lại từ đầu);
    - thêm 20 khung, rồi khung 0 V → true.
  - `dsp_vloss_threshold_edges`: sau khi đã canh, khung 110.000 mV → false; khung 109.999 mV → true.
- [ ] **Step 2: Chạy** `host_test.py`.
  - Expected: lỗi biên dịch.
- [ ] **Step 3: Viết** `dsp_vloss.c` và phần `svc_meas` (`dsp_vloss_init` gọi ở đầu task).
- [ ] **Step 4: Chạy lại.**
  - `host_test.py` → Expected: `ALL PASS`.
  - `build.py` và `--preset Release` → Expected: `BUILD OK`. Ghi kích thước.
- [ ] **Step 5: Ghi sổ và commit.** `nilm-kwh T7: dsp_vloss, ghi khan khi mat dien`.

### Task 8: Lệnh UART `time`, `kwh`, `pzem ewh=`, `stat`, và `nilm_uart.py time`

**Files:**
- Modify:
  - `App/services/svc_cli.c`;
  - `App/services/svc_pzem.h/.c`: thêm `bool svc_pzem_energy(uint32_t *wh)`. `e_Wh` được chép cùng `s_latest` trong
    critical section. Trả false nếu chưa có số liệu;
  - `python/nilm_uart.py`, `python/tests/test_uart.py`;
  - `docs/00_PhanTich_DeTai.md` (G4): bảng lệnh UART thêm `time`, `kwh`, `kwh dev|save|reset`, `pzem ewh=`.

**Interfaces:** dòng trả lời, chốt từng ký tự.

| Lệnh | Trả lời |
|---|---|
| `time` | `OK time 2026-12-15 08:30:05 rtc=RUN`. Chưa có giờ: `OK time - rtc=START`. Trạng thái là một trong OFF, START, RUN, FAIL |
| `time <YYYY-MM-DD> <HH:MM:SS>` | `OK time set`. Sai định dạng: `ERR 1 PARAM`. Trước 2026-01-01: `ERR 6 RANGE`. RTC chưa RUN: `ERR 9 STATE`. Khóa quá hạn: `ERR 2 TIMEOUT` |
| `kwh` | `OK kwh ky=2612 dd=15 wh=45612 day=3210 khac=1234 vnd=98500 bac=3 n=5 bind=0x0000ABCD pend=0 seq=37 next=5 load=OK`. Chưa có giá: `vnd=- bac=-` |
| `kwh dev` | `OK kwh dev am_dun:1250:3:2700 ban_ui:0:0:0 … khac:340:-:735`, mỗi lớp `tên:Wh:lần:đồng`, lớp i < n_cls. Chưa có giá: trường đồng là `-`. Đang chờ gắn: thêm ` pend` ở cuối |
| `kwh save` | `OK kwh save`; hàng đợi đầy: `ERR 8 FULL` |
| `kwh reset` | `OK kwh reset` |
| `pzem` | Thêm ` ewh=<Wh>` ngay sau các trường của khung, khi có số liệu |
| `stat` | Thêm ` st_urg=<kwh_urgent> vlf=<vloss_trips> vlq=<vloss_qfull> rtc_err=<bsp_rtc_error_count>` |
| `help` | Có thêm `time` và `kwh` |

- Python:
  ```python
  def set_time(link, now: datetime.datetime, wait_s: float = 1.5, sleep=time.sleep) -> tuple[bool, str]
  ```
  1. Gửi `time YYYY-MM-DD HH:MM:SS`, lấy từ `now`, chính xác tới giây.
  2. Trả lời không bắt đầu bằng `OK time set` → trả `(False, trả lời)`.
  3. `sleep(wait_s)`, rồi gửi `time` và đọc giờ trong dòng trả lời.
  4. Trả `(|giờ đọc được − (now + wait_s)| ≤ 2 s, dòng trả lời)`.
  - Lệnh con: `nilm_uart.py -p COM8 time` in dòng đọc lại; mã thoát 0 nếu đúng, 1 nếu sai.

- [ ] **Step 1: Viết test** trong `python/tests/test_uart.py`, dùng link giả. Link giả ghi lại các dòng đã gửi, trả
  lời dựng sẵn và ghi lại các lần gọi `sleep`.
  - `test_set_time_sends_pc_clock_and_checks_readback`:
    - trả lời dựng sẵn: `"time 2026-12-15 08:30:05"` → `"OK time set"`; `"time"` →
      `"OK time 2026-12-15 08:30:07 rtc=RUN"`;
    - `now = datetime(2026, 12, 15, 8, 30, 5)`;
    - Expected: trả `(True, …)`; các dòng gửi là `["time 2026-12-15 08:30:05", "time"]`; `sleep` được gọi với
      `[1.5]`.
  - `test_set_time_stops_on_err`: trả lời `"ERR 9 STATE"` → `(False, "ERR 9 STATE")`; chỉ gửi 1 dòng; không gọi
    `sleep`.
- [ ] **Step 2: Chạy** unittest python.
  - Expected: 2 lỗi (chưa có `set_time`).
- [ ] **Step 3: Viết** `set_time` và lệnh con `time`. Viết các lệnh CLI C theo bảng, dùng `civil_parse`,
  `civil_format`, `svc_energy_*`, `svc_nilm_class`, `app_err_str`.
- [ ] **Step 4: Chạy lại.**
  - unittest python → Expected: `Ran 85 tests … OK`.
  - `build.py` và `--preset Release` → Expected: `BUILD OK`, trong giới hạn C4.
  - `host_test.py` → Expected: `ALL PASS`.
- [ ] **Step 5: Ghi sổ và commit.** `nilm-kwh T8: lenh time, kwh, pzem ewh, nilm_uart time`.

### Task 9: OLED theo bản vẽ docs/oled 01–03

**Files:**
- Modify: `App/services/svc_ui.c`; khối đầu của `svc_ui.h` (dòng "Vào/Ra" và thứ tự màn).

**Interfaces:**
- Consumes: `svc_energy_sum`, `svc_energy_dev`, `svc_nilm_class`, `svc_nilm_view`, `civil_from_sec`, `fmt_u32_grp`,
  `bsp_rtc_state_name`, `svc_storage_stats`.

**Màn TỔNG** (y tính bằng px, font 6x8 trừ khi ghi khác)

| y | Nội dung | Khi thiếu số liệu |
|---|---|---|
| 0 | `15/12 14:35` ở cột 0; `PA` ở cột 15; `B<bậc>` ở cột 19 | Chưa có giờ: `UP h:mm:ss` như hiện nay. Chưa có giá: không hiện `B<bậc>` |
| 9 | vạch ngang | |
| 12 | P, font 11x18, như hiện nay | |
| 32 | `228.4V 5.42A PF0.95` | |
| 42 | `Hom nay 3.21 kWh` | Chưa có giờ: `Hom nay --` |
| 55 | `T12 45.6kWh 98.500d` | Chưa có giá: `T12 45.6kWh gia?`. Kỳ chưa biết: `T--`. Từ 1000 kWh trở lên thì bỏ số lẻ. Luôn ≤ 21 ký tự |

- Dòng y 55 bị thay bằng thanh đảo màu khi có cảnh báo (`warning_text`, ưu tiên trước) hoặc khi đang học
  (`HOC <tên> <s>s`).
- Dòng y 55 vẽ trong một hàm `APP_NOINLINE` riêng, có `svc_nilm_view_t` cục bộ, để mỗi hàm < 256 B ngăn xếp (C2).

**Màn THIẾT BỊ**

| y | Nội dung |
|---|---|
| 0 | `header_bar("THIET BI")`, và `<k>/<n+1>` ở cột 17 |
| 11 | Tên lớp, font 7x10. Cột 16: `[BAT]` đảo màu khi đang chạy, `TAT` khi không |
| 23 | `P <W> W <n> lan` |
| 33 | `Thang <kWh, 2 số lẻ> kWh` |
| 43 | `Tien <đồng có dấu chấm>d (<‰ in 1 số lẻ>%)`. Chưa có giá: `Tien gia? (<…>%)` |
| 55 | `dev_last_line`, như hiện nay |

**Các màn khác**
- **Khác**: như THIẾT BỊ, nhưng tên là `Khac`, chữ `chua nhan` thay cho `[BAT]`, P là phần Khác hiện tại, không có số
  lần.
- **Chưa học** (n_cls = 0): giống màn hiện nay: `CHUA HOC` và `lenh learn <ten>`.
- **Khóa quá hạn**: `THIET BI  BAN`.
- **CHẨN ĐOÁN**:
  - hàng P, V, I, PF ở y 10, 19, 28, 37;
  - y 46: `f50.00 Q-12.3` (Q tính bằng var, 1 số lẻ);
  - k/Off ở y 55.
- **HỆ THỐNG**: các hàng ở y 10, 19, 28, 37, 46, 55; thêm hàng `RTC <trạng thái> Flash <ss.errors>`.

**Nút Chọn** (bỏ thao tác "giữ để về TỔNG")
- Vòng màn: TỔNG → thiết bị 0 … n−1 → Khác → CHẨN ĐOÁN → HỆ THỐNG → TỔNG.
- n lấy từ `svc_energy_sum().n_cls`; khóa quá hạn thì giữ số cũ.
- n = 0: màn "Chưa học" thay cho các màn thiết bị và màn Khác.
- n giảm khi đang xem: chỉ số đang xem lớn hơn n thì hiện màn Khác.

- [ ] **Step 1: Viết** theo các bảng trên.
- [ ] **Step 2: Kiểm.**
  - `build.py` và `--preset Release` → Expected: `BUILD OK`, không có cảnh báo `-Wstack-usage`, trong giới hạn C4.
  - Ghi kích thước vào sổ.
  - `host_test.py` → Expected: `ALL PASS`.
  - Xem trên mạch ở Task 11.
- [ ] **Step 3: Ghi sổ và commit.** `nilm-kwh T9: OLED tong, thiet bi, khac`.

### Task 10: Kiểm tổng và tài liệu

**Files:**
- Modify:
  - `docs/00_PhanTich_DeTai.md`:
    - B4.4 mục 7–8: thu nhỏ phần thiết bị theo P đo, chờ gắn tối đa 30 s, giá trong `app_config.h`;
    - cách thử FR5 và FR7, theo spec mục 6.
  - `docs/04_QuyTac_Firmware.md`:
    - mục 6: svc_energy dưới mutex NILM; yêu cầu `REQ_KWH` và `REQ_KWH_URGENT`; T_NILM là chủ RTC;
    - đánh dấu F3 và F6 là đã làm.
  - `CLAUDE.md`:
    - mục Lưu dữ liệu: trang 63, 16 ô × 64 B;
    - chỗ đặt giá `TARIFF_*`;
    - lệnh `nilm_uart.py time`.
  - spec: thêm dòng "Cập nhật 15/12/2026: đã làm, xem sổ".

- [ ] **Step 1: Phân tích tĩnh.** Chạy `build.py --analyze` (G2).
  - Expected: `BUILD OK`, không có cảnh báo mới trong `App/`.
- [ ] **Step 2: Chạy đủ các lệnh kiểm.**
  - `host_test.py` → Expected: `ALL PASS`.
  - Release, rồi Debug (chạy sau cùng) → Expected: `BUILD OK`, flash ≤ 61.440 B, RAM ≤ 19.456 B.
  - unittest python → Expected: 85 OK.
  - unittest tools → Expected: 92 OK.
  - Ghi kích thước cuối cùng vào sổ.
- [ ] **Step 3: Cập nhật tài liệu.** Tự rà cả nhánh theo 5 mục Review Focus, ghi kết quả vào sổ.
- [ ] **Step 4: Commit.** `nilm-kwh T10: tai lieu, kiem tong`.

### Task 11: Thử trên mạch (chỉ làm khi người dùng bảo nạp)

- [ ] **Step 1: Nạp.** Hỏi người dùng trước. Nạp bản Release bằng `py -3.11 -I firmware/NILM_FW/tools/flash.py`
  (đọc chip ID trước).
- [ ] **Step 2: Giờ.**
  - Sau ≥ 30 s (`RTC_LSE_TIMEOUT_MS` 30000, sửa 15/12), `time` → Expected: `rtc=RUN`. Nếu `rtc=FAIL` (không có thạch anh 32,768 kHz) thì ghi sổ; phần
    còn lại vẫn thử được, sang kỳ bằng `kwh reset`.
  - `nilm_uart.py -p COM8 time` → Expected: mã thoát 0.
  - Nhấn reset, rồi rút cả USB lẫn điện lưới 1 phút, cắm lại → Expected: `time` vẫn đúng (cần pin CR2032).
- [ ] **Step 3: Nhật ký.**
  - Lần khởi động đầu, `kwh` → Expected: `load=EMPTY seq=1 next=1`. Bản ghi đầu tiên được ghi ngay sau khởi động, vì
    việc gắn 5 lớp có sẵn trả EXTEND.
  - `kwh save` → Expected: `seq=2 next=2`.
  - Nhấn reset → Expected: `load=OK seq=2`.
- [ ] **Step 4: FR5.** `pzem on`, chạy một tải cố định ít nhất 2 giờ.
  - Expected: |Δwh của `kwh` − Δewh của `pzem`| ≤ 5 % Δewh.
- [ ] **Step 5: FR7.** Làm theo spec mục 6, bước 3.
  - Expected: `seq` tăng ≥ 1 và `wh` không nhỏ hơn giá trị đọc trước khi rút trừ vài Wh (spec mục 6, sửa 15/12).
  - Làm thêm các bước ở mục "Thêm vào Task 11" của sổ (`…-ledger.md`): ghi `next` trước khi rút, so `vlf`/`st_urg`,
    đo thời gian chờ khóa khi ghi khẩn.
- [ ] **Step 6: OLED và ngăn xếp.**
  - Bấm qua hết vòng màn, so với docs/oled 01–03.
  - `stat stk` → Expected: mọi task còn ≥ 25 % ngăn xếp.
  - `stat` → Expected: không có lỗi mới.
- [ ] **Step 7 (tùy chọn, làm cuối cùng): Sang tháng.**
  - `time 2026-12-31 23:59:50`, chờ 15 s → Expected: `kwh` cho `ky=2701 dd=1`, `wh` gần 0.
  - Lưu ý: đặt lại giờ thật sau đó cũng là một lần sang kỳ, nên số liệu lại về 0.
- [ ] **Step 8: Ghi sổ.** Ghi kết quả từng bước vào sổ, rồi commit.
