# Dữ liệu thô ngày 14/12/2026: sự kiện bật/tắt của 4 thiết bị

Thu bằng mạch NILM thật (PA chính, SCT-013-000 kẹp trên dây pha của ổ kéo dài). Lưới khoảng 224–227 V khi không tải.

## Cách thu

- Mạch chạy firmware v1 (bản dựng 14/12/2026, bù pha k Q14), lệnh `stream on`, 50 khung/s (mỗi khung 20 ms).
- Hiệu chuẩn lúc thu: `kv=288215 ki=8866 k=27264`. kv chỉnh theo đồng hồ vạn năng, ổ 230 V. ki chỉnh theo bình đun:
  R nguội 33,7 Ω (đã trừ que đo). k chỉnh để bình đun thuần trở cho Q ≈ 0.
  Sai số ước tính khoảng ±1,5 % (giới hạn của đồng hồ). Chưa so với PZEM.
- Script ghi ở scratchpad, không lưu trong project: mở COM8, đọc khung MeasFrame bằng `python/nilm_proto.py`, ghi CSV từng
  dòng. Muốn thu lại thì dùng `python/nilm_uart.py stream --seconds N --csv F`: file chỉ được ghi khi kết thúc,
  và không có cột `host_s`.

## Cột trong CSV

| Cột | Đơn vị | Ghi chú |
|---|---|---|
| `host_s` | giây | thời điểm máy tính nhận khung, tính từ lúc bắt đầu ghi |
| `t_ms` | ms | đồng hồ của mạch (tick FreeRTOS) |
| `v_mV`, `i_mA` | mV, mA | RMS trong khung 20 ms |
| `p_dW`, `q_dvar` | 0,1 W, 0,1 var | Q dương là dòng trễ pha (tải cảm) |
| `pf_x1000` | ‰ | \|P\| / (V·I) |
| `f_cHz` | 0,01 Hz | |
| `h3_mA`, `h5_mA` | mA | RMS hài bậc 3 và 5 của dòng (Goertzel) |
| `seq` | | số thứ tự khung 16 bit; khung mất là chỗ seq nhảy cóc |
| `src`, `flags` | | src 0 = ADC; flags bit 0 = hợp lệ, bit 1 = chạm biên ADC, bit 2 = mất áp |

## Các phiên

Thời điểm (s) là `host_s` do bộ phát hiện tạm tính ra (so trung vị 1 s trước và sau, ngưỡng 15 W). Chỉ dùng để đối chiếu,
không phải nhãn chuẩn.

| File | Thiết bị | Người dùng làm | Sự kiện thấy được | Ghi chú |
|---|---|---|---|---|
| `p1_binh_dun.csv` (260 s) | Bình đun GUCKDD GD-ST29 1500 W | bật 10 s, tắt 10 s, nhiều lần, bắt đầu từ giây 49 | 9 cặp: bật +1382…+1393 W, tắt −1361…−1375 W, ΔQ ≈ 0 | Lần 10 nằm ngoài thời gian ghi. Tắt nhỏ hơn bật khoảng 20 W vì dây nung nóng lên làm R tăng |
| `p2_banui.csv` (330 s) | Bàn ủi, núm nhiệt cao nhất | cắm/rút phích 3 lần, sau đó để cắm nguyên | 5 cặp: 3 lần tay (25,6–76,9 s) và 2 lần rơ-le nhiệt tự đóng (172,0 s; 264,6 s), mỗi lần khoảng 7,6 s. ΔP +915…+934 W, ΔQ ≈ 0 | Rơ-le nhiệt ngắt ở 76,9 s, nên lần tay thứ 3 chỉ dài 4 s |
| `p3_sac_laptop.csv` (300 s) | Sạc laptop, đầu sạc cắm vào laptop | cắm/rút cục sạc vào ổ khoảng 15 s/15 s, 7–8 lần | Lúc cắm P dao động 12–36 W, PF 0,53–0,59, Q ≈ 0, h3 47–95 mA, h5 45–80 mA. Xung lúc cắm 140–290 W trong 1 khung | Bộ phát hiện tạm báo 24 sự kiện, có sự kiện giả do laptop tự đổi dòng sạc. Cần thuật toán tốt hơn |
| `p4_quat_so3_so1.csv` (560 s) | Quạt hộp Deluxe BD1012 (cũ) | số 3: bật 15 s, tắt 15 s, 8 lần; nghỉ 20 s; số 1: 8 lần | 32 sự kiện. Số 3: bật +33,4 W, +20,7 var. Số 1: bật +27,5 W, +13,7 var | Bật chỉ 15 s nên phần lớn là **giai đoạn khởi động** của số 3 (xem p6) |
| `p5_ket_hop.csv` (360 s) | Quạt số 3 chạy suốt + sạc + bình đun | quạt bật trước lúc ghi; sạc cắm/rút 4 lần; bình đun bật/tắt 4 lần; tắt quạt ở 248,7 s; quạt bật lại ở 327 s (suy từ dữ liệu) | Sạc +27…+34 W; bình đun +1395…+1400 W; tắt quạt −25,2 W, −17,4 var | Đặc trưng của từng thiết bị gần như không đổi khi có thiết bị khác cùng chạy |
| `p6_quat_so3_kiemlai.csv` (150 s) | Quạt số 3 | đang chạy; tắt ở 21 s, bật ở 26 s, để chạy tới hết | Khởi động: 33,0–33,3 W trong khoảng 10 s, tụt về **26,2 W ổn định** sau khoảng 15 s (Q 23 → 20,7 var) | Quạt cũ mất khoảng 12 s mới quay đủ tốc độ |
| `p7_quat_chu_ky_dai.csv` (570 s) | Quạt | đang chạy (tắt ở 7,8 s); số 3: bật 30 s, tắt 15 s, 5 lần; số 1: 5 lần | Số 3: bật +33 W, tắt −24,4…−25,2 W, −17,2…−18,0 var. Số 1: bật +27…+28 W, tắt −25,6…−26,5 W, −12,9…−13,4 var | Khi ổn định, số 1 và số 3 có **P gần bằng nhau**, chỉ khác Q và khác giai đoạn khởi động |
| `p8_banui_treo.csv` (630 s) | Bàn ủi treo, núm cao nhất, để cắm suốt | quạt số 3 còn chạy từ trước (tắt ở 18,9 s); cắm bàn ủi rồi để rơ-le nhiệt tự đóng/ngắt | 6 cặp: lần đầu đốt nóng 36,6 s (36,6–73,2 s), sau đó rơ-le nhiệt đóng khoảng 7 s mỗi 96–98 s (226,0; 323,9; 423,4; 519,6; 615,4 s). ΔP +941…+949 W, tắt −928…−941 W, ΔQ ≈ 0, Δh3 +119…+135 mA | Lần đóng đầu sau đốt nóng tới muộn (153 s) vì quá nhiệt lúc đầu |

## Điểm cần biết khi dùng

- Bình đun và bàn ủi chạy cùng lúc thì vượt 10 A, nên không có trong dữ liệu (và không được làm).
- SCT lệch pha thay đổi theo mức dòng (−11,4° ở 0,2 A, −3,7° ở 6,3 A, đo trên mẫu thô). k được chỉnh ở 6,3 A, nên Q của tải
  nhỏ (quạt) **thấp hơn thật**, nhưng lặp lại đều giữa các lần đo.
- Có mất vài khung do UART (p1: 2, p2: 2, p4: 17, p5: 3, p6: 1, p7: 6, p8: 4; có vài lỗi CRC). Tỉ lệ dưới 0,1 %, khi phân
  tích nhận ra được qua `seq`.
- Khoảng 5 giây đầu mỗi file là nền (không tải). Riêng p5, p6, p7, p8: quạt đã chạy sẵn lúc bắt đầu ghi.
- Sạc laptop chỉ 12–53 W (trung vị 1 s) và đổi liên tục, nhiều lúc **dưới ngưỡng 20 W**. Dấu hiệu chắc chắn là h3: khi cắm
  luôn ≥ 36 mA, khi rút về khoảng 4 mA.

## Nhãn (`nhan.csv`)

- 128 nhãn, cột `file,t_s,thiet_bi,hanh_dong` (`t_s` theo `host_s`). Tạo bằng `tao_nhan.py` cùng thư mục: so ngưỡng
  riêng từng thiết bị trên trung bình 10 Hz, chống dội 0,8 s. Ngưỡng: bình đun P > 500 W, bàn ủi P > 400 W, quạt P > 12 W,
  sạc h3 > 25 mA (ở p5 chỉ xét khi P < 500 W, vì h3 tăng theo bình đun). Quạt số 3/số 1 chia theo thứ tự thao tác.
- Không dùng thuật toán NILM để tạo nhãn, nên dùng làm đáp án chấm `python/nilm_ref.py` được
  (`py -3.11 -I python/nilm_eval.py eval data/raw/2026-12-14`).
- **Nhãn suy từ dữ liệu** (người dùng chưa xác nhận lúc thu) [Có khả năng cao]:
  - p8 18,9 s quạt số 3 tắt: −24,1 W, −17,2 var, Δh3 −4 mA, trùng dấu hiệu tắt quạt số 3 ở p5/p7.
  - p5 327,0 s quạt số 3 bật lại: +33,4 W, +21 var, 20 s sau tụt về khoảng 25 W, Q/P khoảng 0,74 (số 3 khoảng 0,70,
    số 1 khoảng 0,51).
