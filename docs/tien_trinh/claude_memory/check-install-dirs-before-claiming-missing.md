---
name: check-install-dirs-before-claiming-missing
description: "Trước khi báo \"máy không có công cụ X\", tìm cả các thư mục cài đặt ngoài PATH (msys64, plugin CubeIDE, PlatformIO)"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 18c9122d-9641-48ef-b6ce-11f6631d7de0
  modified: 2026-12-11T19:22:37.191Z
---

Ngày 12/12/2026 mình báo nhầm với người dùng rằng máy không có trình biên dịch C cho PC, vì chỉ chạy `which gcc`.
Thực tế máy có MSYS2 GCC 15.2 ở `C:\msys64\ucrt64\bin`. Sau đó phải đính chính và đổi kế hoạch test.

**Why:** người dùng ra quyết định dựa trên kết luận này. Ở đây kết luận sai đã bỏ mất cả phần test trên PC.

**How to apply:** trước khi kết luận thiếu một công cụ, tìm ở `C:\msys64`, `E:\STMicroelectronics\...\plugins`,
`E:\PlatformIO\core\packages`, `E:\Kicad\bin`, `%LOCALAPPDATA%\Programs` và `C:\Program Files*`. Khi báo, ghi rõ
đã tìm ở những đâu. Đây là cách áp dụng "nêu sai sót trước, gắn mức tin cậy" trong [[nilm-working-rules]].
