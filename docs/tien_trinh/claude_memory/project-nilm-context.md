---
name: project-nilm-context
description: "NILM course project (STM32 Blue Pill energy monitor) — deadline, team, teacher constraints, two-option plan, where things live"
metadata:
  node_type: memory
  type: project
  originSessionId: 18c9122d-9641-48ef-b6ce-11f6631d7de0
  modified: 2026-12-05T03:52:54.733Z
---

Student project, môn Thiết kế hệ thống nhúng (HCMUTE), nhóm 3 người, hạn 2/12/2026 → 22/12/2026 (ngày 1 = 2/12).
Thiết bị NILM đặt ở đầu ổ cắm kéo dài: đo V/I, phát hiện bật/tắt, nhận dạng thiết bị bằng kNN trên MCU, cộng kWh + tiền điện, OLED + 2 nút, không Wi-Fi.

Ràng buộc thầy đặt (từ file đặc tả): hạn chế module, tối ưu chi phí; **mạch in 1 mặt làm thủ công (ủi), linh kiện xuyên lỗ là chính**; quy trình top-down: customer list → yêu cầu chức năng → phân tích chức năng → giải pháp → chọn thiết bị (IO, bộ nhớ… rồi mới MCU) → thư viện → cuối cùng khối nguồn.

Hai phương án (2026-12-04): PA chính = tự thiết kế (SCT-013-000 + biến áp 220VAC/9VAC thường, không điểm giữa + ADC kép STM32F103); PA dự phòng = module PZEM-004T v3. Mỗi PA có file kế hoạch riêng. Hướng đã đề xuất: 1 PCB chung (có cổng PZEM), PZEM vừa dự phòng vừa làm đồng hồ chuẩn hiệu chuẩn PA chính; PZEM nối USART3 PB10/PB11 (chân chịu 5 V), không dùng PA2/PA3.

Quyết định của người dùng (2026-12-04, qua câu hỏi chọn):
- Lưu ở E:\TK-HTN\Project-TKHTN + chép CLAUDE.md đã cập nhật vào đó; tài liệu viết Markdown, xuất Word khi nộp.
- 1 PCB chung (1 mặt, ủi tay, THT); Claude đi dây bằng script + DRC, nhóm soát lại.
- 220 V ĐƯỢC đưa lên PCB (người dùng chọn dù đã được cảnh báo): 2 biến áp "220VAC ra 9VAC 200mA" của Thegioiic — T1 chỉ đo áp (không tải), T2 cấp nguồn qua cầu 4 diode → 7805. Cầu chì 0,2 A tác động nhanh (F) 5×20 trên PCB (Thegioiic không có loại chậm; thay cho T100 mA đã nói trước đó).
- Linh kiện do Claude chọn; mua ở Thegioiic, shop dự phòng ICDayRoi; BOM có giá tra trên 2 shop này.
- Thứ tự làm: theo quy trình (phân tích → 2 kế hoạch → BOM → KiCad). Phân công theo khối kỹ thuật (phần cứng / firmware / thuật toán + báo cáo); tên thành viên chưa có.

Trạng thái 2026-12-04: đã xong phân tích, 2 kế hoạch, BOM, schematic + PCB (tạo lại bằng hardware/NILM_Board/scripts/build_all.py). Cùng ngày người dùng chọn bố trí lại PCB theo khối như schematic, CHỈ giữ vùng 220 V họ vẽ tay (đã chép vào USER_HV_TRACKS trong gen_pcb.py); mạch mới DRC 0, không còn dây nối. 5/12/2026 người dùng chốt thêm (qua câu hỏi chọn): CT nối qua đầu chuyển jack 3,5 mm → domino J2 đặt ở MÉP TRÊN mạch (họ chấp nhận 2 dây nối nhưng router đi được dưới thân R1, 0 dây nối); CR2032 đổi sang đế xuyên lỗ hàn mạch BT1 (bỏ đế có dây + header J8). Đã build lại, DRC 0, output/fab mới, BOM/README/CLAUDE.md đã cập nhật. Trạng thái + cảnh báo ở hardware/NILM_Board/DANG_LAM.md — đọc trước khi làm tiếp. Còn chờ: nhóm in 1:1 đối chiếu linh kiện thật; KiTherm đã cài 5/12/2026 (người dùng bảo "cài KiTherm đi").

**Why:** bài giảng thầy (Vahid–Givargis, Marwedel) nằm ở E:\TK-HTN; thầy chấm theo đúng thứ tự quy trình trên.
**How to apply:** sản phẩm đặt trong E:\TK-HTN\Project-TKHTN (thư mục dự án, còn trống ngày 2026-12-04); mọi tài liệu đi theo thứ tự B1→B7 và dẫn chiếu bài giảng. Xem thêm [[nilm-working-rules]], [[nilm-references]].
