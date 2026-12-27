---
name: nilm-working-rules
description: "How the user wants Claude to work on the NILM project — language, answer format, discuss-before-doing, ask before downloads"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 18c9122d-9641-48ef-b6ce-11f6631d7de0
  modified: 2026-12-04T04:24:00.590Z
---

- Trả lời tiếng Việt; nêu sai sót trước; gắn mức tin cậy [Chắc chắn]/[Có khả năng cao]/[Ước đoán] cho nhận định; code người dùng đặt trong USER CODE BEGIN/END (CubeMX).
- Với các sản phẩm lớn (phân tích đề tài, 2 file kế hoạch, BOM, schematic/PCB KiCad): trao đổi đến khi người dùng nói "làm" thì mới tạo file.
- Cần tải/cài gì thêm (phần mềm, plugin) thì hỏi trước.

**Why:** người dùng yêu cầu rõ ngày 2026-12-04; các quy ước đầu tiên nằm trong file đặc tả CLAUDE.md ở thư mục Downloads (không tự nạp ở thư mục dự án).
**How to apply:** mỗi việc lớn → đưa đề xuất + câu hỏi chốt, chờ "làm"; chỉ kiểm tra đọc (không ghi) trước đó. Liên quan [[project-nilm-context]].
