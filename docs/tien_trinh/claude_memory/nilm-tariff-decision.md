---
name: nilm-tariff-decision
description: "Biểu giá điện chốt cho firmware kWh v1.1 (15/12/2026): ngưỡng 100/200/400/700, giá 1901/2289/2894/3456/3844, VAT 8 %"
metadata:
  node_type: memory
  type: project
  originSessionId: 18c9122d-9641-48ef-b6ce-11f6631d7de0
  modified: 2026-12-15T04:40:44.565Z
---

Người dùng chốt ngày 15/12/2026: VAT 8 %. Bảng giá sinh hoạt từ 1/11/2026 (đơn giá chưa VAT, theo báo SGGP và ANTD; SGGP ghi QĐ 2892/QĐ-BCT, số QĐ chưa đối chiếu văn bản gốc): ngưỡng 100/200/400/700 kWh, giá 1901/2289/2894/3456/3844 đ/kWh. Đã ghi vào spec mục 5.5 và Task 4 của kế hoạch kwh-tien-dien.

**Why:** người dùng bảo "vat 8% đi"; mức giảm 2 % VAT kéo dài tới hết 31/12/2026, sau đó có thể về 10 % (phải sửa hằng số và nạp lại).

**How to apply:** đây là các hằng `TARIFF_*` trong app_config.h; không đổi khi chưa được người dùng đồng ý. Kiểm tay: 100 kWh → 205.308 đ. Liên quan [[nilm-algorithm-progress]].

Phần cứng (15/12): CR2032 đã lắp. Người dùng tưởng thạch anh "8000" là thạch anh RTC (thật ra là 8 MHz HSE); 15/12 tối nạp v1.1: `time` báo rtc=RUN sau 60 s, nên LSE 32,768 kHz trên Blue Pill có và chạy được.
