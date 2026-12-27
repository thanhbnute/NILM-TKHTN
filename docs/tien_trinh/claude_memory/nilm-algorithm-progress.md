---
name: nilm-algorithm-progress
description: "NILM port C nhánh nilm-c xong, đã nạp mạch + push 14/12; tập học 63 mẫu ở trang 62; còn phiên thử Mốc 2 (kịch bản 20 bước, score ≥ 80 %) do người dùng làm"
metadata:
  node_type: memory
  type: project
  originSessionId: 18c9122d-9641-48ef-b6ce-11f6631d7de0
  modified: 2026-12-14T09:44:33.322Z
---

14/12/2026: mô hình NILM Python (`python/nilm_ref.py` + `python/nilm_eval.py`) xong 6/6 task theo
docs/superpowers/plans/2026-12-14-nilm-ref.md. Mọi Ruling, số liệu trước/sau và các điểm nhỏ hoãn lại nằm ở
`docs/superpowers/plans/2026-12-14-nilm-ref-ledger.md`.

Kết quả trên dữ liệu `data/raw/2026-12-14/` (8 phiên, 128 nhãn, 5 lớp am_dun/ban_ui/quat_so3/quat_so1/sac_laptop):
- Phát hiện 128/128, 0 sự kiện giả. Đầu-cuối 100 %, đánh giá bằng cách học trên các phiên khác rồi chạy phiên này.
- Chạy trực tiếp trên mạch thì nhận đúng bàn ủi bật/tắt.
- Các ngưỡng được chọn trên chính bộ dữ liệu này, nên con số là lạc quan và cần một phiên thử mới.

Nhãn tạo bằng `data/raw/2026-12-14/tao_nhan.py`. Có 2 nhãn quạt suy từ dữ liệu (p8 18,9 s và p5 327 s), người dùng
chưa xác nhận.

**Why:** Mốc 2 (15/12) đòi nhận dạng chạy trên mạch thật, đúng ≥ 80 % với 5 thiết bị. Người dùng muốn nhận dạng chạy
ngay trong mạch, không cần laptop: "người ta chỉ cắm và sài".

**How to apply:**
- Port C (App/nilm + T_NILM) đang làm theo `docs/superpowers/plans/2026-12-14-nilm-c.md`; sổ Ruling/tiến độ ở
  `…/2026-12-14-nilm-c-ledger.md` (đọc sổ + `git log` trước khi làm tiếp).
  - 14/12: dự án đã có git, repo riêng tư GitHub thanhbnute/NILM-TKHTN (main = commit đầu 52284a6). Port C trên
    nhánh `nilm-c`, mỗi task một commit; T1–T10 XONG (T10 = 7bec975): khớp từng bit Python, T_NILM, trang 62,
    lệnh nilm/learn, OLED THIET BI, khung UART loại 5, nilm_eval upload/board/score.
    Task 11 bước 1–2 xong 14/12 ~23:30 (người dùng bảo "làm đi"): mạch COM8 đã nạp Release, tập học 63 mẫu CRC 0xE3FB
    lưu trang 62 (load=OK sau reset). Nhánh nilm-c ĐÃ push lên origin (2eb67b2). Còn bước 3–4: người dùng làm kịch bản
    data/raw/2026-12-15/kich_ban_moc2.txt (20 bước, file chưa commit) trong lúc chạy board, rồi score ≥ 80 %.
  - Người dùng duyệt 14/12: giới hạn C4 RAM 19.456 B, flash 61.440 B (giới hạn vật lý: vùng lưu trữ từ 0x0800F000);
    Debug dịch -Os -g3 (thay -Og). Cuối T10: flash 55.872 B, RAM 18.896 B (còn 560 B).
  - Vector so khớp do host_test.py tự sinh (build/host/nilm_vectors.txt).
- Nếu port C không kịp, phương án dự phòng là
  `py -3.11 -I python/nilm_eval.py live --port COM8 --seconds N`.
- Còn chờ người dùng quyết:
  - có sửa sai số Q theo tần số ngay trong DSP firmware không (xem [[nilm-firmware-v1-progress]]);
  - xác nhận 2 nhãn suy từ dữ liệu.

Liên quan: [[nilm-working-rules]], [[project-nilm-context]].
