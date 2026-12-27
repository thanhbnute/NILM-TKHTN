---
name: nilm-firmware-authorship
description: Claude viết phần lớn firmware NILM; nhóm cần bộ quy tắc chung để hiểu từng phần và nhận bàn giao (chốt 12/12/2026)
metadata:
  node_type: memory
  type: project
  originSessionId: 18c9122d-9641-48ef-b6ce-11f6631d7de0
  modified: 2026-12-11T18:34:53.383Z
---

Ngày 12/12/2026 Claude hỏi ai sẽ đọc hoặc sửa firmware. Người dùng trả lời: "Chủ yếu mình viết, nhưng cũng cần có quy tắc chung để nhóm hiểu từng phần để có thể bàn giao". Câu này lặp lại cụm "chủ yếu mình viết" trong câu hỏi của Claude, nên được hiểu là phần lớn code do Claude viết. Cách hiểu này đã báo lại cho người dùng để họ sửa nếu sai.

Yêu cầu trước đó cùng ngày: "tôi cần các quy tắc để tránh lỗi / và code phải có cấu trúc rõ ràng dựa theo bộ quy tắc".

**Why:** người dùng muốn tránh lỗi, và muốn nhóm hiểu được từng phần của code để bàn giao.

**How to apply:**
- Viết firmware theo bộ quy tắc riêng của dự án, không theo skill chung. Đề xuất đặt ở docs/04_QuyTac_Firmware.md; kiểm xem file đã tồn tại và đã được duyệt chưa.
- Mỗi module phải có phần mô tả đủ để người khác trong nhóm hiểu và nhận bàn giao.
- Giữ tài liệu bàn giao khớp với code.

Liên quan: [[project-nilm-context]], [[nilm-working-rules]].
