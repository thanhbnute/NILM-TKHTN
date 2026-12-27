---
name: nilm-flowchart-style
description: "Lưu đồ báo cáo NILM — không dùng vòng tròn nối U/G, rối thì tách chương trình con, đúng logic quan trọng hơn chiều cao hình"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 18c9122d-9641-48ef-b6ce-11f6631d7de0
  modified: 2026-12-26T08:11:30.623Z
---

Lưu đồ thuật toán trong báo cáo NILM không dùng ký hiệu vòng tròn nối (U, G…): người dùng sợ thầy không chấp nhận. Lưu đồ rối thì tách thành chương trình chính + chương trình con (khối chữ nhật hai vạch đứng); mỗi chương trình con chỉ một khối "Không xác định", một khối "Gộp", không đường cắt nhau.

**Why:** 26/12/2026 người dùng nói "hình cao hơn không quan trọng, quan trọng là đúng logic" và chọn tách chương trình con cho Hình 3.10 (nhận dạng một sự kiện).

**How to apply:** Vẽ lại/vẽ mới lưu đồ thì đối chiếu từng nhánh với code trước. Báo cáo đánh số hình bằng chữ thường (không có trường SEQ), nên ghép các lưu đồ con thành một ảnh có nhãn a), b), c) để khỏi đánh lại số. Vẽ xong gửi xem trước, chỉ chèn vào báo cáo khi được bảo. Liên quan [[nilm-kwh-progress]].
