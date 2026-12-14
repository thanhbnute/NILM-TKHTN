# Nguồn font OLED

| Mục | Giá trị |
|---|---|
| Thư viện | afiskon/stm32-ssd1306 (https://github.com/afiskon/stm32-ssd1306) |
| Commit | 25bd2e93aa8fe556ea52929fd20f736ca4b1d736 |
| Giấy phép | MIT (file `LICENSE`, Copyright (c) 2018 Aleksander Alekseev) |
| Ngày lấy | 12/12/2026, người dùng duyệt tải |

File lấy nguyên bản, không sửa:

- `ssd1306_fonts.c`, `ssd1306_fonts.h` (thư mục `ssd1306/` của kho).

File của nhóm:

- `ssd1306.h`: shim, chỉ khai báo `SSD1306_Font_t` và bật 3 font 6x8, 7x10, 11x18 (khoảng 6,8 KB flash).

Không dùng driver `ssd1306.c` gốc vì nó chờ `HAL_MAX_DELAY` và bỏ qua kết quả HAL (trái quy tắc D4, E1).
Driver của nhóm là `App/devices/dev_ssd1306.c`, chỉ đọc bảng font theo cách của bản gốc:
mỗi ký tự 32..126 gồm `height` số `uint16_t`, mỗi số là một hàng, bit 15 là cột trái.

Thư mục này nằm ngoài các lớp của `check_rules.py` (không bị soát quy tắc), nhưng vẫn biên dịch với cờ cảnh báo
của `App/app.cmake`.
