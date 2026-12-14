---
name: kitherm-pcb-thermal
description: Mô phỏng nhiệt mạch in KiCad (.kicad_pcb) bằng KiTherm — mô phỏng FEM 3D trạng thái xác lập (Gmsh + SPARTA/SciPy/Elmer, giao diện web http://127.0.0.1:8765). Dùng skill này mỗi khi người dùng muốn biết linh kiện hay mạch in nóng bao nhiêu độ, kiểm tra tản nhiệt IC ổn áp (L7805), diode cầu, biến áp, diện tích đồng tản nhiệt, nhiệt độ trong hộp kín, hệ số đối lưu h, via nhiệt; khi nhắc tới "mô phỏng nhiệt", "thermal simulation", "KiTherm", "nhiệt độ mối nối Tj", "θJA", "linh kiện có nóng không"; hoặc khi cài đặt, chia lưới hay giải KiTherm bị lỗi (kể cả hết bộ nhớ GPU, thư mục report trống, kết quả nóng hơn tính tay). Skill gồm cách cài (phải hỏi người dùng trước khi tải), cách chạy bằng giao diện và dòng lệnh, ước công suất tỏa nhiệt từng linh kiện, đọc kết quả và kiểm chứng bằng tính tay.
---

# Mô phỏng nhiệt PCB KiCad bằng KiTherm

KiTherm (https://github.com/samerps/KiTherm, giấy phép GPL-3.0) đọc thẳng file `.kicad_pcb`, dựng hình học
đồng và điện môi, chia lưới Gmsh rồi giải phương trình dẫn nhiệt 3D ở trạng thái xác lập. Đầu vào chính
là công suất tỏa nhiệt (W) của từng linh kiện, nhiệt độ môi trường và hệ số đối lưu. Đầu ra là bản đồ
nhiệt độ của mạch in và nhiệt độ từng linh kiện.

Nguồn: bài "KiTherm mô phỏng nhiệt PCB KiCad" (tramsackysu.com), README, INSTALL.md và
`.claude/skills/kitherm/SKILL.md` của kho KiTherm (đọc ngày 4/12/2026).

## Giới hạn cần nói với người dùng trước

- [Chắc chắn] KiTherm đang ở giai đoạn phát triển sớm. Tác giả ghi rõ kết quả chưa thay được công cụ
  mô phỏng nhiệt chuyên nghiệp và phải kiểm chứng bằng đo đạc hoặc tính tay.
- [Chắc chắn] KiTherm chỉ giải trạng thái xác lập: không có quá độ, không mô phỏng được dòng khởi động
  hay thời gian nóng lên.
- [Chắc chắn] Các phần không mô hình hóa: lớp phủ hàn (solder mask) trong mô hình cơ bản, lụa in, các
  linh kiện không khai báo là nguồn nhiệt. Luồng khí chỉ là tính năng thử nghiệm; mặc định dùng hệ số
  đối lưu h.
- [Chắc chắn, đã chạy 6/12/2026] Mạch in NILM 1 mặt chạy được. File board không khai báo stack-up, nên
  KiTherm tự lấy 2 lớp đồng × 35 µm, dày 1,6 mm. Lớp F.Cu của mô hình chỉ có pad, và lỗ pad được tính như lỗ mạ.
  Mạch ủi thật không có hai thứ này, nhưng ảnh hưởng nhỏ.
- [Có khả năng cao] Tản nhôm kẹp vào TO-220 chưa có mục khai báo riêng. Cách đã dùng: một biên đối lưu có h cố
  định đặt trên mặt `src_<REF>_top` của thân, với h = 1 / ((θSA + θCS) · A_mặt_trên). Xem mục 4.3. Cách này
  không dựng hình tản thật, nên vẫn phải so với tính tay ở mục 6.

## 1. Kiểm tra môi trường (không tải gì khi chưa được phép)

Luật của dự án: **hỏi người dùng trước khi tải hoặc cài bất cứ thứ gì.** Trước tiên chỉ kiểm tra:

```powershell
where.exe kitherm uv git        # máy này đã có uv và git; kitherm cần kiểm lại
kitherm env                     # nếu đã cài: liệt kê Python, NumPy, SciPy, Gmsh, SPARTA, Elmer, kicad-cli
```

Nếu thiếu thì đưa người dùng lệnh dưới đây để duyệt (dùng AskUserQuestion), không tự chạy:

```powershell
# Cách 1 — cài KiTherm (~2 MB) rồi tự cài NumPy/SciPy/Gmsh vào Python của máy
uv tool install "kitherm @ git+https://github.com/samerps/KiTherm"
py -m pip install numpy scipy gmsh
py -m pip install sparta-solver psutil   # tùy chọn: bộ giải nhanh (AGPL-3.0), đo RAM trên Windows

# Cách 2 — để uv tự lo mọi thứ (NumPy, SciPy, Gmsh, SPARTA, matplotlib), tải nhiều hơn
uv tool install "kitherm[all] @ git+https://github.com/samerps/KiTherm"

kitherm env                              # kiểm tra lại
```

Nếu sau khi cài mà lệnh `kitherm` không chạy được: mở terminal mới, hoặc chạy `uv tool update-shell`.
Cập nhật bằng `uv tool upgrade kitherm`, gỡ bằng `uv tool uninstall kitherm`.

Đặc thù máy này: KiCad 10.0.6 cài ở `E:\Kicad`, không nằm trong `C:\Program Files\KiCad\`, nên KiTherm có
thể không tự tìm thấy `kicad-cli`. Vào Settings > Tool locations > kicad-cli của KiTherm và trỏ tới
`E:\Kicad\bin\kicad-cli.exe`. Cách khác là thêm `E:\Kicad\bin` vào PATH. Không có kicad-cli thì KiTherm
dùng bộ đọc đồng có sẵn của nó. Bộ giải Elmer là tùy chọn, không cần cho skill này.

Trạng thái máy này (6/12/2026):
- KiTherm 0.2.0 cài bằng uv. Lệnh `kitherm` nằm ở `C:\Users\THANH\.local\bin`; trong Git Bash phải thêm
  `export PATH="$PATH:/c/Users/THANH/.local/bin"`.
- Python của KiTherm, có numpy và module `kitherm`: `%APPDATA%\uv\tools\kitherm\Scripts\python.exe`.
- SPARTA chạy trên GPU MX330, chỉ có 1,92 GiB bộ nhớ.
- Elmer đã giải nén ở `E:\Elmer\Elmer-26.1` nhưng **chưa chạy thử**. Không dùng Elmer; xem mục 4.2, ý 3.

## 2. Chuẩn bị board trước khi mô phỏng

1. Board phải qua DRC sạch và đã đổ đồng (zone). Với NILM_Board, `scripts/build_all.py` đã tự đổ đồng.
   **Không** chạy lệnh sau khi KiCad đang mở board (có file `~*.kicad_pcb.lck`), và không chạy với board do script
   tạo khi chưa được phép:
   `E:\Kicad\bin\kicad-cli.exe pcb drc --refill-zones --save-board -o drc.rpt <board>.kicad_pcb`
   KiTherm chỉ đọc file board đã lưu. Thay đổi chưa lưu trong KiCad sẽ không được tính.
2. Đường viền Edge.Cuts phải khép kín.
3. Ghi lại thông số lớp: phíp đồng FR-4 dày 1,5 mm, đồng 35 µm (1 oz), 1 lớp đồng (B.Cu).
   [Ước đoán] Độ dày đồng phíp bán lẻ thường là 35 µm; nếu nhà bán ghi khác thì sửa theo nhà bán.
4. Không sửa board từ phía KiTherm. KiTherm ghi `<board>.thermal.json` cạnh board và kết quả vào thư mục
   `thermal_sim/` cạnh board. Thư mục này lớn (lưới, VTU), nên không đưa vào bộ hồ sơ nộp; chỉ lấy ảnh
   PNG và file PDF báo cáo.

## 3. Ước công suất tỏa nhiệt từng linh kiện

Chạy script đi kèm. Script tính công suất cho các linh kiện nóng của mạch NILM (L7805, cầu diode, điện
trở burden, phân áp) và Tj ước tính của L7805:

```powershell
py -I .claude\skills\kitherm-pcb-thermal\scripts\heat_sources.py --vsec 11 --iload 0.1 --ta 40
py -I .claude\skills\kitherm-pcb-thermal\scripts\heat_sources.py --help   # xem các tham số
```

Ba trường hợp nên chạy:

| Trường hợp | Mục đích | Tham số gợi ý |
|---|---|---|
| Điển hình | Tải bình thường | `--vsec 10.5 --iload 0.05 --ta 35` |
| Xấu nhất | Lưới cao, biến áp không tải điện áp cao, tải lớn nhất | `--vsec 12.5 --iload 0.1 --ta 45` |
| Đo thật | Sau khi đo Vsec và dòng tải bằng đồng hồ | điền giá trị đo |

Linh kiện dưới khoảng 10 mW (burden, phân áp) không cần khai báo làm nguồn nhiệt.

**Biến áp phải khai báo làm nguồn nhiệt.** Script không tính biến áp, mà tổn hao của nó ngang L7805.
Số đã dùng ngày 6/12/2026 cho EI35 1,8 VA [Ước đoán]:
- Tổn hao lõi: khoảng 0,30 W ở 220 V, khoảng 0,35 W ở 242 V (tăng theo V²).
- Tổn hao dây đồng của T2: I_rms² · R. Ở đây R ≈ (V_không tải − V_định mức) / I_định mức ≈ (11,7 − 9) / 0,2 = 13,5 Ω,
  và I_rms ≈ 1,8–2 · I_dc vì cầu chỉnh lưu nạp tụ.
- Tổng: T1 0,30 / 0,35 W; T2 0,45 / 0,90 W (điển hình / xấu nhất).

Đo được thì sửa ngay. Có thể đặt PZEM-004T ở phía sơ cấp để đọc P, độ phân giải 0,1 W.

## 4. Chạy KiTherm

### 4.1 Cách chính trong dự án NILM: script đã có sẵn

Chạy trong `hardware\NILM_Board\`:

```powershell
py scripts\thermal_cases.py --list                     # 7 ca: điển hình / xấu nhất / có tản nhôm, có / chưa có biến áp
py scripts\thermal_cases.py xau_nhat_tan_nhom --run    # ghi NILM_Board.thermal.json, rồi chạy check → run → report-pdf
py scripts\thermal_cases.py all --run                  # cả 7 ca, khoảng 10 phút
& "$env:APPDATA\uv\tools\kitherm\Scripts\python.exe" scripts\thermal_parts.py dien_hinh xau_nhat xau_nhat_tan_nhom
```

- `thermal_cases.py` đã làm sẵn cả 4 điều ở mục 4.2. Muốn đổi công suất, Ta, θSA hay tổn hao biến áp thì sửa
  bảng ở đầu script, không sửa tay file `.thermal.json`.
- `thermal_parts.py` in nhiệt độ mạch in dưới từng linh kiện; KiTherm chỉ báo nhiệt độ các nguồn nhiệt.
- Kết quả đã chạy ngày 6/12/2026: `sim/ket_qua/kitherm_2026-12-06/README.md` và docs/00 mục B7.4.

### 4.2 Bốn điều bắt buộc (bài học ngày 6/12/2026)

1. **Biên đối lưu tự nhiên phải có bức xạ: `"emissivity": 0.9`.**
   - Cấu hình mặc định và ca thử ngày 5/12 không có khóa này, nên KiTherm chỉ tính đối lưu.
   - Hậu quả: U1 ra 65 °C thay vì 57 °C (Ta 35 °C, 0,4 W), lệch tính tay khoảng 50 %. Khi không có tản, bức xạ
     mang khoảng 55 % nhiệt.
   - Đồng hở tự lấy ε theo `materials.finish` (HASL khoảng 0,1).
   - Ví dụ:
     ```json
     {"name": "Doi luu tu nhien", "type": "convection", "h_mode": "natural", "emissivity": 0.9,
      "surfaces": ["top_cu", "top_bare", "bottom_cu", "bottom_bare", "edges", "sources_top", "sources_sides"]}
     ```
2. **`kitherm run` KHÔNG xuất báo cáo.** Lệnh này chỉ dựng lưới (khi cần) và giải; thư mục `report/` vẫn trống.
   Phải chạy thêm `kitherm report-pdf <cfg> --case <ca>` để có `00_summary.png`, `01_map_top.png`,
   `01_map_bottom.png` và `report.pdf`.
3. **Luôn ép `KT_SOLVER=own`** (SPARTA, hoặc SciPy nếu không có SPARTA) bằng biến môi trường, mỗi lần chạy:
   - PowerShell: `$env:KT_SOLVER = "own"`
   - Git Bash: `export KT_SOLVER=own`

   KiTherm chọn bộ giải theo thứ tự: tham số → `KT_SOLVER` → `solver.engine` trong cấu hình → `solver_engine` trong
   `settings.json` → mặc định. Ép biến môi trường thì không bị cấu hình hay giao diện đổi sang Elmer, vốn chưa
   kiểm trên máy này.

   Cách kiểm: log phải có dòng `running SPARTA for case ...`, và `results.json` phải có `"engine": "own"`.
4. **Có khối nguồn nhiệt lớn (ví dụ biến áp 32 × 35 × 29 mm) thì bật chia lưới theo từng linh kiện:
   `"mesh": {..., "per_part": true}`.**
   - Không bật thì vùng quanh khối lớn cũng chia mịn theo `fine` 0,3 mm. Ngày 6/12, lưới lên 600 nghìn nút, cần
     2,34 GiB bộ nhớ GPU và bị báo lỗi (xem mục 7).
   - Bật `per_part` thì mỗi nguồn nhiệt có cỡ lưới riêng: sát nguồn = cạnh nhỏ / 10, trong thân = min(t/4, cạnh/8).
     Lưới còn khoảng 110 nghìn nút.
   - So với lưới cũ, U1 chỉ lệch ≤ 0,6 °C.
   - Mọi ca cần so với nhau phải dùng cùng một kiểu lưới.

Các điểm khác cần biết:
- Lưới được dựng lại mỗi khi đổi nguồn nhiệt (vị trí, thân), board hay cấu hình lưới, mất khoảng 1–5 phút.
- Đổi công suất, Ta hay điều kiện biên thì không phải dựng lại lưới; chỉ giải lại, khoảng 30–60 s mỗi ca.
- `kitherm run --case X` xóa thư mục `thermal_sim/X/` cũ trước khi ghi. Muốn giữ kết quả cũ thì đặt tên ca khác.

### 4.3 Khai báo tản nhôm và biến áp (cách đã dùng, chưa đo đối chứng)

**Tản nhôm kẹp vào U1:**
- Dùng biên đối lưu có h cố định, không đặt `h_mode`, chỉ trên mặt `src_U1_top`.
- Bỏ `sources_top` khỏi biên đối lưu tự nhiên, thay bằng `src_<REF>_top` của các nguồn còn lại. Một mặt không được
  nằm trong hai biên cùng lúc.
- Ví dụ (θSA 30 + θCS 1 °C/W, mặt trên thân 10 × 4,8 mm):
  ```json
  {"name": "Tan nhom U1", "type": "convection", "h": 672.0, "surfaces": ["src_U1_top"]}
  ```
- KiTherm phát nhiệt đều trong thể tích thân. Nhiệt trở từ giữa khối 15 mm lên mặt trên khoảng 7,8 °C/W,
  gần θJC + θCS ≈ 6 °C/W, nên cách này chấp nhận được.

**Biến áp hàn mạch (EI35):**
- `contact: "pads"`, thân theo lớp fab của footprint, `k 5`, `attach t 2.0, k 58`.
  - Từ 6/12/2026: `w 30, h 35, t 32, cx 10.5`, theo ảnh của shop (footprint R21mm).
  - Kết quả ngày 6/12 chạy với khối cũ `w 32, h 35, t 29, cx 12.5`.
- Lấy kích thước thân và chân từ bản vẽ hoặc ảnh của shop, đừng lấy theo footprint mẫu của KiCad. Ngày 6/12/2026,
  footprint đoán theo mẫu EI38 của KiCad sai cả khoảng cách hàng chân lẫn hàng nào là sơ cấp.
- Mỗi chân là một cột cao 2 mm, không áp cả mặt đáy xuống mạch.

### 4.4 Giao diện web

```powershell
kitherm hardware\NILM_Board\NILM_Board.kicad_pcb
```

Trình duyệt mở `http://127.0.0.1:8765/`; máy chủ chỉ nghe trên máy cục bộ. Làm theo trình hướng dẫn
8 bước của giao diện. Những điểm cần nhập đúng:

- **Nguồn nhiệt**: bấm vào từng linh kiện tỏa nhiệt rồi nhập công suất (W) lấy từ mục 3. Có thể chọn
  nhiều linh kiện theo tên, ví dụ `D1,D2,D3,D4`. Chọn loại vỏ gần đúng: L7805 là TO-220, 1N4007 là diode
  trục (dùng loại custom nếu không có).
- **Hình dạng thân**: `body_outline` theo `fab` hoặc `courtyard`.
- **Lớp và vật liệu**: ghi đè độ dày đồng (0,5/1/2/3 oz) và độ dày điện môi theo mục 2.
- **Điều kiện biên**: `ambient_C` (35–45 °C cho hộp kín ở Việt Nam), đối lưu tự nhiên
  (`h_mode: "natural"`), **emissivity 0,9**, hướng đặt board (`horizontal` nếu nằm ngang trong hộp).
- **Lưới**: bật cỡ lưới theo từng linh kiện (`per_part`) nếu có biến áp hay khối lớn.
- **Bộ giải**: chọn SPARTA ("own"), không chọn Elmer.

Giao diện ghi đè `NILM_Board.thermal.json`. Lần sau chạy `thermal_cases.py` thì file này lại bị ghi theo bảng
trong script.

### 4.5 Lệnh KiTherm (đã chạy thử trên máy này: check, run, report-pdf, sweep --param list)

```powershell
$env:KT_SOLVER = "own"
kitherm check board.thermal.json                    # kiểm tra cấu hình, in "OK"
kitherm run   board.thermal.json --case baseline    # dựng lưới (nếu cần) + giải. KHÔNG xuất báo cáo
kitherm report-pdf board.thermal.json --case baseline   # PNG + report.pdf trong thermal_sim/<ca>/report/
kitherm sweep board.thermal.json --param list       # các tham số quét được (power:U1, ambient, ...)
kitherm sweep board.thermal.json --case baseline --param power:U1 --values 0.4,0.7,1.0
kitherm init  board.kicad_pcb                       # tạo board.thermal.json mới (chưa chạy thử)
kitherm clean board.thermal.json                    # xóa kết quả (chưa chạy thử; --all xóa cả thermal_sim/)
```

Lệnh `sweep` hữu ích để thấy nhiệt độ thay đổi theo công suất L7805.

## 5. Đọc kết quả

Kết quả nằm trong `thermal_sim/<case>/` (`results.json`, `mesh/*.vtu` mở được bằng ParaView). Báo cáo
nằm trong `thermal_sim/<case>/report/` (PNG và `report.pdf`, cần matplotlib). Báo cáo chỉ có sau khi chạy
`kitherm report-pdf` (mục 4.2, ý 2).

- `results.json` cho biết các số sau:
  - `sources[]`: Tmax, Rth của từng nguồn nhiệt.
  - `surfaces{}`: nhiệt thoát qua từng mặt, tách đối lưu `conv_W` và bức xạ `rad_W`.
  - `energy_error_pct`: phải gần 0.
  - `engine`: phải là `"own"`.
- Nhiệt độ của tụ, MCU và các linh kiện khác không có trong `results.json`. Lấy bằng `scripts\thermal_parts.py`
  (mục 4.1).
- Nếu tự đọc VTU: toạ độ mô hình là u = x − cx, v = cy − y (lật trục y), z = 0 ở mặt dưới board. (cx, cy) là tâm
  khung bao board. Đơn vị là mm; nhiệt độ tính bằng K.

So với các ngưỡng sau:

| Linh kiện | Ngưỡng | Mục tiêu thiết kế |
|---|---|---|
| L7805 (Tj) | 125 °C (vận hành), bảo vệ nhiệt ~150 °C | ≤ 100 °C ở trường hợp xấu nhất |
| Tụ hóa 2200 µF / 100 µF | nhiệt độ định mức 85 °C hoặc 105 °C ghi trên vỏ | ≤ 60 °C (cứ giảm 10 °C thì tuổi thọ tăng khoảng gấp đôi) |
| Diode 1N4007 | Tj 150 °C | ≤ 100 °C |
| Mạch in FR-4 | Tg khoảng 130 °C | ≤ 90 °C |
| STM32 Blue Pill | 85 °C (dải công nghiệp) | đặt xa L7805, ≤ 50 °C |
| Biến áp EI35 | cách điện cấp A 105 °C (biến áp rẻ thường không ghi) | ≤ 90 °C [Ước đoán] |
| Pin CR2032 | thường 60–70 °C tùy hãng | ≤ 60 °C |

Nếu L7805 vượt mục tiêu: tăng tản nhiệt, giảm điện áp vào (biến áp thấp hơn), hoặc thêm điện trở
công suất nối tiếp trước L7805 để chia bớt nhiệt. Nếu tụ gần L7805 quá nóng: dời tụ xa L7805 hoặc
xa tản nhôm.

## 6. Kiểm chứng bằng tính tay (luôn làm)

- Tj = Ta + P × (θJC + θCS + θSA). Với L7805 TO-220: θJC ≈ 5 °C/W, θJA không tản ≈ 50 °C/W
  [Có khả năng cao, theo datasheet ST]. Tản nhôm kẹp 20×15×10 mm: θSA ≈ 25–35 °C/W [Ước đoán].
- Script ở mục 3 in sẵn cả hai trường hợp, có và không có tản nhôm.
- Nếu KiTherm và tính tay lệch nhau quá khoảng 20 %, **trước hết kiểm `emissivity`** (mục 4.2, ý 1). Sau đó mới
  xem công suất nhập vào, hệ số h, độ dày đồng và việc KiTherm có tính tới tản nhôm hay không.
- Mức khớp đã đạt ngày 6/12/2026: ca không tản, độ tăng nhiệt lệch +10 % và −1,5 %, Rth của U1 là 49–55 °C/W
  (datasheet θJA 50 °C/W).
- Ca có tản nhôm: tính tay coi toàn bộ nhiệt đi qua tản nên là **cận trên**. KiTherm cho một phần nhiệt (khoảng
  40 %) đi xuống mạch in và thoát qua mặt bên thân, nên ra thấp hơn (68,7 so với 83,7 °C). Báo cáo phải ghi
  khoảng giữa hai số, không chỉ một số.
- Đo thật: cho mạch chạy 30–60 phút ở tải lớn nhất rồi đo vỏ L7805, tụ và biến áp bằng nhiệt kế đầu
  dò hoặc nhiệt kế hồng ngoại. Ghi Ta và kết quả vào báo cáo.

## 7. Lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| `kicad-cli` trả mã thoát 2 dù file xuất ra vẫn tốt | Mã 2 có nghĩa là có cảnh báo; kiểm tra file đầu ra có tồn tại không, đừng dựa vào mã thoát |
| Gmsh bị sập khi chia lưới khối (lỗi heap HXT) | KiTherm đã dùng Delaunay trước; đừng đặt `KT_ALGO3D=hxt`. Nếu vẫn sập, chạy lại hoặc làm thô lưới |
| Lọc net (`--net-filter`) không ra file | Danh sách net phải cách nhau bằng dấu phẩy, không có khoảng trắng, không dùng `|` hay `{a,b}` |
| Máy hết RAM | Chạy từ giao diện có giới hạn `memory_limit_pct` (mặc định 90 %); chạy dòng lệnh thì không có giới hạn này. Làm thô lưới |
| Build lần đầu rất lâu | Bình thường: board 4 lớp mẫu mất khoảng 11 phút, các lần sau ngắn hơn nhiều. Board 1 lớp nhỏ sẽ nhanh hơn |
| `kitherm` không nhận lệnh | Mở terminal mới hoặc chạy `uv tool update-shell` |
| Không tìm thấy kicad-cli | Trỏ Settings > Tool locations tới `E:\Kicad\bin\kicad-cli.exe` |
| U1 nóng hơn tính tay khoảng 35–50 %, `rad_W` = 0 trong `results.json` | Thiếu `"emissivity": 0.9` ở biên đối lưu tự nhiên (mục 4.2, ý 1) |
| Thư mục `thermal_sim/<ca>/report/` trống sau `kitherm run` | Bình thường: chạy thêm `kitherm report-pdf <cfg> --case <ca>` |
| `unsupported: factorization needs 2.34 GiB of GPU buffers, NVIDIA GeForce MX330 has 1.92 GiB` | Lưới quá mịn. Bật `mesh.per_part` (mục 4.2, ý 4) hoặc làm thô lưới. Giải bằng CPU (`KT_SPARTA_BACKEND=cpu`) chỉ khi RAM còn trống nhiều, vì máy này thường chỉ trống khoảng 3 GB |
| Log ghi `running ElmerSolver`, hoặc `results.json` có `"engine": "elmer"` | Chưa ép `KT_SOLVER=own` (mục 4.2, ý 3). Dừng lại và chạy lại với biến môi trường |
| `kitherm solve` báo "The mesh is out of date" | Board, nguồn nhiệt hoặc lưới đã đổi. Dùng `kitherm run`, lệnh này tự dựng lại lưới |
| Ký tự `°C`, `m²` hiện thành `�` trong log | Chỉ là lỗi hiển thị của console Windows (cp1252), số liệu vẫn đúng |
| `warning: No stack-up in the board file` | Board không khai báo stack-up, KiTherm tự lấy 2 lớp × 35 µm, dày 1,6 mm. Chấp nhận được với phíp 1,5–1,6 mm |

## 8. Ghi vào hồ sơ dự án

- Đưa ảnh bản đồ nhiệt và bảng "công suất / nhiệt độ / ngưỡng" vào mục kiểm chứng khối nguồn (B7) của
  `docs/00_PhanTich_DeTai.md` và vào báo cáo cuối. Bản ngày 6/12/2026: docs/00 mục B7.4, ảnh và README ở
  `sim/ket_qua/kitherm_2026-12-06/`. Chạy lại thì tạo thư mục mới theo ngày, không ghi đè bản cũ.
- Ghi rõ các giả định (Ta, h, Vsec, Iload, có hay không có tản nhôm) và gắn mức tin cậy.
- Kết luận phải dựa trên số đo thật nếu có; mô phỏng chỉ để so sánh phương án bố trí.
