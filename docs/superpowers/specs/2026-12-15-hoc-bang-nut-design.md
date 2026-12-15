# Thiết kế: học thiết bị và xóa dữ liệu bằng nút (firmware v1.2, FR4)

- Cập nhật: đã làm, xem sổ `docs/superpowers/plans/2026-12-15-hoc-bang-nut-ledger.md`. Người dùng quyết định ngày 16/12/2026:
  cắt font 7x10 còn 44 ký tự (hết flash).
- Ngày: 15/12/2026. Làm tiếp trên nhánh `nilm-kwh` (sau v1.1 kWh, HEAD 5d4c87d).
- Người dùng duyệt từng phần trong hội thoại 15/12/2026, rồi nói "làm":
  - học bằng nút, tên chọn từ danh sách có sẵn (cách A);
  - danh sách 10 tên, bỏ lò vi sóng;
  - tối đa 6 thiết bị × 10 mẫu;
  - giữ nút để xóa số điện và xóa tập học.
- Đặc tả gốc: docs/00 FR4 ("Chế độ học: bấm Học, bật thiết bị, chọn tên từ danh sách có sẵn bằng nút Chọn, rồi lưu",
  Bắt buộc). Spec v1.1 (`2026-12-15-kwh-tien-dien-design.md`) để FR4 ở mục "Không làm lần này". Tài liệu này làm phần đó.

## 1. Mục đích

Mạch phải dùng được khi không cắm máy tính, ví dụ lúc demo trước thầy hay để ở nhà. Hiện tại:
- học thiết bị chỉ làm được qua UART (`learn <tên>`, rồi `nilm save`);
- xóa số điện (`kwh reset`) và xóa tập học (`nilm clr`) cũng chỉ làm được qua UART.

Nút Học (PB12) đã nối dây và có ngắt, nhưng firmware chưa dùng (`svc_ui.c`, `handle_buttons` chỉ xử lý Chọn).

## 2. Mục tiêu, không làm, không được

**Mục tiêu**

| Mã | Nội dung |
|---|---|
| H1 | Học một thiết bị bằng 2 nút: chọn tên từ danh sách, bật thiết bị để lấy mẫu, xong thì tự lưu vào flash |
| H2 | Giữ Chọn 5 s: đưa số điện về 0 và bắt đầu kỳ mới, như `kwh reset` |
| H3 | Giữ cả Học và Chọn 5 s: xóa toàn bộ tập học và lưu, như `nilm clr` rồi `nilm save` |
| H4 | Tập học không bao giờ đầy khi học bằng nút: tối đa 6 thiết bị, mỗi thiết bị giữ 10 mẫu mới nhất |

**Không làm lần này**
- Xóa riêng một thiết bị.
- Đổi tên thiết bị đã học.
- Nhập tên tự do bằng nút.
- Đổi giới hạn của đường upload từ PC (`nilm add`, `nilm_eval.py upload`): vẫn 8 lớp và 64 mẫu như cũ.

**Không được**
- Bấm nhanh nút Chọn phải vẫn đổi trang như hiện nay.
- Không được xóa dữ liệu chỉ vì bấm nhầm một lần. Hai thao tác xóa đều phải giữ đủ 5 s, có đếm ngược trên OLED, và thả tay sớm thì hủy.
- Không vượt flash 61.440 B, RAM 19.456 B. Vượt thì dừng lại hỏi người dùng, không tự bỏ tính năng.
- Tuân docs/04, đặc biệt các luật: A7 (không biến tĩnh trong nilm), D2 (owner), F3 (chỉ T_Storage xóa flash), G3 (C khớp Python).

## 3. Các cách đã cân nhắc

Cách đặt tên khi không có bàn phím:

| Cách | Mô tả | Được | Mất | Kết quả |
|---|---|---|---|---|
| **A** | Chọn tên từ danh sách có sẵn | Nhanh, dễ dùng khi demo, ít flash | Chỉ có các tên trong danh sách | **Người dùng chọn** |
| B | Tự đặt "tb<n>" | Nhẹ nhất | OLED không cho biết tên thật | Dùng làm mục cuối của danh sách A |
| C | Nhập từng chữ bằng 2 nút | Đặt tên gì cũng được | Bấm vài chục lần, có thể không đủ flash | Bỏ |

Cách xử lý khi tập học đầy:

| Cách | Mô tả | Kết quả |
|---|---|---|
| Giới hạn mỗi thiết bị (6 × 10) | Học lại một thiết bị thì mẫu mới thay mẫu cũ nhất của chính nó | **Người dùng chọn** |
| Báo đầy rồi xóa hết | Muốn thêm thiết bị thì phải học lại cả bộ | Bỏ |

Dùng nút RESET của Blue Pill: không làm được, vì nút này nối thẳng chân reset cứng nên firmware không đếm được thời gian giữ.

Kiểm định chéo trên dữ liệu 14/12 (`nilm_eval` với script cắt mẫu, chạy 15/12): giữ toàn bộ, giữ 10 và giữ 8 mẫu mỗi
thiết bị đều đạt 100 % (128/128 đầu-cuối). Cắt còn 10 mẫu không làm giảm độ chính xác trên bộ dữ liệu này.

## 4. Thiết kế

### 4.1 Nút

| Thao tác | Kết quả |
|---|---|
| Bấm nhanh Chọn (ở màn thường) | Đổi trang như cũ |
| Bấm nhanh Học (ở màn thường) | Vào màn CHỌN TÊN |
| Giữ Chọn ≥ 5 s | Xóa số điện (H2) |
| Giữ Học + Chọn ≥ 5 s | Xóa tập học (H3) |

- "Bấm nhanh" là thả tay trước 1 s. "Giữ" bắt đầu đếm ngược sau 1 s và kích hoạt ở 5 s.
- Trong lúc đếm ngược, OLED hiện thanh đảo màu ở dòng y 55: "GIU 3s: XOA kWh" hoặc "GIU 3s: XOA HOC", số giây giảm dần.
- Thả tay trước 5 s thì hủy, không có tác dụng gì.
- Xong thì hiện "DA XOA kWh" hoặc "DA XOA HOC" trong 2 s.
- Giữ 2 nút luôn ưu tiên hơn giữ 1 nút: đang giữ Chọn mà nhấn thêm Học thì chuyển sang đếm ngược XOA HOC từ đầu.

### 4.2 Học (H1)

**Màn CHỌN TÊN**
```
┌─────────────────────┐
│ HOC THIET BI        │
│ > noi_com           │
│   (da hoc 4 mau)    │
│ Chon=doi  Hoc=chon  │
└─────────────────────┘
```
- Chọn: chuyển sang tên kế tiếp, quay vòng.
- Học: chốt tên.
- Không bấm gì 30 s thì thoát về màn thường.
- Danh sách, theo thứ tự: `quat`, `sac_laptop`, `am_dun`, `ban_ui`, `den`, `tu_lanh`, `noi_com`, `may_say_toc`,
  `tivi`, `may_bom`, rồi mục cuối `tb<n>`.
  - `n` là số thứ tự của lớp mới: n_cls + 1.
  - Danh sách chỉ có 10 tên cố định cộng `tb<n>`. Người dùng chốt 15/12: không đưa tên đã học (như `quat_so3`) vào.
    Quạt học dưới tên `quat`, ở một số cố định.
  - Tên trong danh sách trùng một lớp đã học (hiện có `am_dun`, `ban_ui`, `sac_laptop`) thì học thêm mẫu cho lớp đó.
    Dòng 3 hiện "(da hoc N mau)".
- Đã đủ 6 thiết bị mà chốt một tên chưa học: hiện "DA DU 6 TB" 2 s, ở lại màn CHỌN TÊN.

**Màn LẤY MẪU**
```
┌─────────────────────┐
│ HOC: noi_com        │
│ Bat thiet bi...  42s│
│ Mau: 5/10           │
│ Hoc=them  Chon=xong │
└─────────────────────┘
```
- Chốt tên thì firmware gọi `svc_nilm_learn(tên)`.
  - Sự kiện BẬT kế tiếp thành 1 mẫu, đường `core_on` sẵn có.
  - Nếu 60 s (`NILM_LEARN_TIMEOUT_MS`) không có sự kiện BẬT thì lượt học hết hạn.
- Học xong 1 mẫu thì "Mau" tăng (đọc bằng `svc_nilm_class`). Dòng 2 đổi thành "Tat roi bat lai, Hoc=them".
- Học: lấy thêm 1 mẫu, gọi lại `svc_nilm_learn`.
- Chọn: xong. Nếu đã học được ít nhất 1 mẫu thì gửi `svc_storage_request_save_nilm()`. T_Storage ghi trang 62, nên luật F3 không đổi. Sau đó về màn thường.
- Bị từ chối (FULL hoặc lỗi khóa) thì hiện "KHONG HOC DUOC" 2 s rồi về màn thường.

### 4.3 Giới hạn tập học khi học (H4)

Thêm hằng số `NILM_LEARN_CLS_MAX` 6 và `NILM_LEARN_PER_CLS` 10 vào `app_config.h`.

Đường học (`core_on`, nhánh `c->learn`) gọi một hàm mới `nilm_train_learn_add(t, name, x)` thay cho `nilm_train_add`.
Hàm làm theo thứ tự:
1. Cắt mọi lớp còn tối đa 10 mẫu mới nhất. Mẫu cũ hơn bị xóa; các mẫu còn lại giữ nguyên thứ tự.
2. Tên đã có và lớp đó đủ 10 mẫu: xóa mẫu cũ nhất của lớp đó.
3. Tên mới mà đã có ≥ 6 lớp: trả `APP_ERR_FULL`.
4. Thêm mẫu bằng `nilm_train_add`.

Hệ quả:
- Chỉ số lớp và tên lớp không đổi, nên gắn kWh theo CRC tên không bị ảnh hưởng.
- Tập học hiện tại (5 lớp, 63 mẫu) sẽ còn 50 mẫu ở lần học đầu tiên bằng nút hoặc bằng `learn`. Lệnh `learn` qua UART dùng chung đường này.
- Mô hình Python `nilm_ref.py` thêm hàm cùng tên, cùng luật (luật G3). Test trên PC so bản C với các ca giống hệt.

### 4.4 Xóa (H2, H3)

- **H2** gọi `svc_energy_reset_month()`, giống `kwh reset`. Hàm này đã ghi bản ghi bắt buộc.
- **H3** gọi `svc_nilm_clear()` rồi `svc_storage_request_save_nilm()`, giống `nilm clr` rồi `nilm save`. Sau đó trang THIẾT BỊ hiện "CHUA HOC". Phần gắn kWh theo tên xử lý như sau `nilm clr` hiện nay.

### 4.5 Ước tính tài nguyên [Ước đoán]

- Flash: 10 tên khoảng 130 B, máy trạng thái UI khoảng 600–800 B, cắt tập học khoảng 150 B. Tổng khoảng 0,9–1,1 KB, trong khi còn 1.260 B.
- RAM: dưới 16 B biến trạng thái UI.
- Ngăn xếp T_UI còn 272/768 B trống.
- Đo thật sau từng task. Vượt thì dừng và hỏi.

## 5. Kiểm thử

- Trên PC:
  - `nilm_train_learn_add` ở cả Python và C:
    - lớp mới;
    - lớp đủ 10;
    - tập cũ 13/11/11/15/13 bị cắt còn 10;
    - lớp thứ 7 bị từ chối;
    - tên đã có khi đã đủ 6 lớp vẫn học được.
  - Logic nút là hàm thuần (đầu vào: trạng thái nút và thời gian; đầu ra: hành động), có test trên PC:
    - bấm nhanh;
    - giữ 4,9 s rồi thả;
    - giữ 5 s;
    - giữ Chọn rồi thêm Học.
- Trên mạch (sau FR5):
  - học 1 thiết bị mới bằng nút, 5 mẫu, rồi reset: thiết bị vẫn còn và nhận dạng đúng;
  - giữ Chọn 5 s thì `kwh` về 0;
  - giữ 2 nút 5 s thì `nilm` ra `n=0`.
  - Học lại tập cũ bằng `nilm_eval.py upload` để trả lại trạng thái cho phiên thử Mốc 2.

## 6. Để người dựng tự quyết

- Bố cục chữ chính xác của các màn, trong khung 21 ký tự × font 6x8.
- Cách tách logic nút khỏi `svc_ui.c` (file đã dài 641 dòng).
- Thứ tự commit.
