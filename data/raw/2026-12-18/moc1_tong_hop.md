# Mốc 1: so sánh mạch đo (PA chính) với PZEM-004T, 18/12/2026

Firmware 1.2.0 (Release, 18/12 07:45), hệ số hiệu chuẩn kv=288215, ki=8866, k=27264 (hiệu chuẩn 14/12).
Mỗi lần đo: trung bình các khung 20 ms của mạch (lệnh `meas`, ~3,6 khung/s) và các mẫu 1 s của PZEM
trong cùng khoảng thời gian. Script: `python/moc1_so_pzem.py` (đọc qua UART COM8). File thô: moc1_<tải>.csv.

| Tải | Thời gian | P mạch (W) | P PZEM (W) | Lệch P | Lệch V | Lệch I | PF mạch / PZEM |
|---|---|---|---|---|---|---|---|
| Ấm đun (điện trở) | 30 s | 1404,26 | 1409,17 | −0,35 % | −0,45 % | +0,07 % | 0,999 / 1,000 |
| Quạt (cảm) | 30 s | 27,10 | 27,56 | −1,67 % | −0,49 % | +0,15 % | 0,794 / 0,807 |
| Sạc laptop (phi tuyến) | 120 s | 15,46 | 15,93 | −2,96 % | −0,48 % | −4,27 % | 0,530 / 0,525 |
| Sạc laptop + quạt | 30 s | 41,25 | 42,18 | −2,20 % | −0,44 % | −2,33 % | 0,808 / 0,804 |

Tiêu chí Mốc 1 (P lệch ≤ 5 % với ấm, quạt, sạc laptop): **đạt** với cả 3 tải.

Ghi chú:
- Sạc laptop đo 30 s ra P −5,06 %, I −6,16 % (moc1_sac_laptop.csv). Công suất sạc dao động mạnh
  (σ khung 20 ms ≈ 6–10 W trên trung bình 15–20 W), mạch lấy 1 khung 20 ms mỗi lần hỏi còn PZEM trung bình 1 s,
  nên cần đo lâu hơn; 120 s ra −2,96 %.
- I của sạc laptop lệch −4,3 % (> 3 % của docs/01): dòng 0,13 A chỉ ~1,3 % dải đo 10 A.
- Q: quạt khớp (+0,8 %). Sạc laptop lệch lớn vì PZEM tính Q từ S và P nên gồm cả công suất méo dạng sóng,
  mạch chỉ tính phần lệch pha cơ bản (V trễ 1/4 chu kỳ). Ấm đun: Q thật ≈ 0 (PF 1,000); PZEM ra 48 var do làm tròn
  khi lấy căn S² − P², mạch ra −4 var (0,3 % của P).
- V tụt còn ~219 V khi chạy ấm 1,4 kW (sụt áp dây), cả hai bên cùng thấy.
- Đo năng lượng (FR5, 16/12): kWh mạch lệch −0,7 % so với PZEM.
