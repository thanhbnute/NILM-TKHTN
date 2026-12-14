# Việc đang làm dở (cập nhật 10/12/2026)

## Đã xong
- **4/12/2026: bố trí lại theo khối A–E.**
  - Vùng 220 V nhóm vẽ tay được giữ nguyên, nằm trong `USER_HV_TRACKS` của `scripts/gen_pcb.py`.
  - Mạch không còn dây nối W1–W3.
- **5/12/2026: J2 (biến dòng) dời ra mép trên** để cắm đầu chuyển jack 3,5 mm.
  - 2 dây CT chui dưới thân R1 xuống khối C, nên không cần dây nối.
- **5/12/2026: J8 (header pin có dây) đổi thành BT1**, đế CR2032 xuyên lỗ hàn thẳng lên mạch.
  - Cụm VMID_V dời sang cột sát Blue Pill.
- **Khai báo jumper đã đưa vào symbol:** Blue Pill (chân 20/38, 19/39/40) và SW_Push. Bấm F8 không còn xoá khai báo nữa.
- **Chữ lụa đã sắp lại:** T1, T2, hàng chữ C9/D6/R2, R5/R6, C7/C8, nhãn khối B.
- **Kết quả kiểm tra:**
  - `build_all.py`: ERC 0, netlist 0 lỗi, DRC 0 vi phạm / 0 chưa nối / 0 lệch schematic.
  - `output/fab/` đã xuất lại theo bản mới.
  - Thử bỏ nhóm jumper của Blue Pill: GND vẫn liền; chỉ còn +3V3 (chân 20–38) dựa vào module, vì module là nguồn 3V3.
- **BOM:**
  - Đầu chuyển jack: số lượng 1.
  - Đế pin xuyên lỗ: 912 đ.
  - C9, C10 đổi sang tụ film polyester 10 nF ±5 % 2A103J (399 đ, chân cách 4 mm, nắn ra 5 mm). Schematic và footprint giữ nguyên.
  - Tổng tiền mua PA chính 607.711 đ.
- **Tài liệu:** đã cập nhật README, CLAUDE.md, docstring `build_all.py`.
- **5/12/2026, 15:50: vẽ lại schematic chính bằng dây nối thật**, tên net vẫn ghi trên dây (nhãn).
  - Chỉ sửa phần vẽ trong `scripts/gen_sch.py`. Không chạy `gen_pcb.py` / `build_all.py`; `NILM_Board.kicad_pcb` không
    đổi (md5 trước và sau giống nhau).
  - Kết quả kiểm tra:
    - ERC 0/0, `check_netlist.py` 0 lỗi.
    - Netlist so với bản cũ: 48 linh kiện, 47 net, không khác gì (giá trị, footprint, UUID, net).
    - DRC đối chiếu schematic–PCB (chỉ đọc): 0 lệch, 0 vi phạm.
  - Đã xuất lại `output/fab/NILM_Schematic.pdf`. Bản cũ lưu ở `backup/2026-12-05_truoc-noi-day-sch/`.
- **6/12/2026: sửa footprint nút nhấn và gắn mô hình 3D** (KiCad đã đóng, người dùng chọn "làm cả hai").
  - **Lỗi đã sửa:** footprint `SW_PUSH_6mm` đánh số sai cặp chân.
    - Trong nút 6×6 mm, 2 chân cách 6,5 mm là cùng 1 lá kim loại, luôn nối với nhau (Omron B3F, footprint chuẩn
      của KiCad).
    - Bản cũ cho cùng số 2 chân cách 4,5 mm. Chân BTN_LEARN, BTN_SEL vì vậy nối thẳng xuống GND qua lá kim loại,
      và nút luôn ở trạng thái nhấn.
    - Subagent tìm mô hình 3D phát hiện lỗi này; Claude đã kiểm lại trên footprint và trên mạch in.
  - **Mô hình 3D:** 35/48 linh kiện có mô hình có sẵn của KiCad. Chi tiết và link tải ở README mục 12.
  - **Kết quả `build_all.py`:**
    - ERC 0, netlist 0 lỗi;
    - đi dây xong, không cần dây nối;
    - DRC 0 vi phạm / 0 chưa nối / 0 lệch schematic.
    - Chỉ net `/BTN_SEL` và `/CT_P` đổi đường. Vị trí linh kiện và vùng 220 V giữ nguyên.
    - Đã xuất lại `output/fab/`.
  - **Mô phỏng nhiệt** không cần chạy lại cho kết luận vì nguồn nhiệt dùng khối thân khai báo riêng. Lần chạy kế
    tiếp, KiTherm sẽ tự dựng lại lưới vì board đã đổi.
- **6/12/2026: `bom/build_bom.py` đã khớp lại với file BOM.**
  - Đưa vào script các thay đổi ngày 5/12, trước đây chỉ sửa trong file xlsx: J2 dùng đầu chuyển jack, BT1, bỏ J8,
    C9/C10 dùng tụ film.
  - Ghi chú mới:
    - SW1/SW2: đo 2 chân cách 6,5 mm trước khi ủi.
    - HS1: bắt buộc lắp (KiTherm: không tản 98 °C, có tản 69 °C).
    - Sheet HuongDan: thêm đế pin và nút nhấn vào danh sách cần đo trước khi ủi.
  - Sửa lỗi có sẵn: link của C9/C10 và BT1 hiện chữ mới nhưng khi bấm vẫn mở trang sản phẩm cũ.
  - So từng ô với bản cũ: chỉ khác 5 ô trên. Số lượng, giá và tổng tiền không đổi.
  - Chi tiết tiền:
    - PA chính 607.711 đ, chi phí 1 bộ 526.374 đ;
    - cả đơn 1.262.731 đ; trừ Blue Pill và ST-Link đã có, còn khoảng 1,16 triệu.
- **6/12/2026: sửa footprint biến áp theo ảnh của shop** (người dùng gửi 4 ảnh, nói "làm").
  - **Lỗi đã sửa:** footprint cũ (R25mm) đoán theo mẫu EI38 của KiCad và sai 2 chỗ:
    - 2 hàng chân cách 25 mm; thật là 21 mm;
    - coi hàng 5 chân là 220 V; thật là hàng 3 chân (cuộn đỏ). Ủi theo bản cũ thì cuộn 9 V nối vào dây 220 V.
  - **Footprint mới `Transformer_EI35_2x5_P5.0mm_R21mm`:**
    - thân 30 × 35 × 32 mm;
    - hàng 220 V (3 chân) ở x = 30 như cũ, pad oval dài theo hàng;
    - hàng 9 V (5 chân) dời vào x = 51,7, pad oval dài theo chiều ngang.
  - **Vòng cấm đồng** bán kính 2,5 mm quanh 3 chân giữa hàng 9 V (`PIN_KEEP` trong `gen_pcb.py`).
    - Trước đó đồng GND chỉ cách mép lỗ 0,3 mm; nay chân cách đồng ≥ 1,33 mm.
    - Lý do: nếu chân giữa của T2 là điểm giữa cuộn và chạm GND, T2 sẽ quá tải mà cầu chì không đứt.
  - **Kết quả `build_all.py`:** ERC 0, DRC 0 / 0 / 0, không cần dây nối.
    - Dây 220 V vẽ tay giữ nguyên từng đoạn; các đầu dây vẫn nằm trong pad mới, đúng net.
    - Chỉ `/AC1`, `/AC2`, `/V_SEC` đi lại.
  - **Cập nhật kèm theo:**
    - mô hình 3D: EI30 kéo giãn;
    - khối biến áp trong `thermal_cases.py` và `NILM_Board.thermal.json`: chưa chạy lại mô phỏng;
    - BOM: dòng T1, T2 (tên footprint, thân, ghi chú đo);
    - README mục 4, 5, 10, 11, 12; docs/00; skill KiTherm.
- **10/12/2026: J1 đổi từ domino sang ổ cắm AC hình số 8 (C8) hàn PCB** (người dùng gửi bản vẽ shop, nói "làm").
  - **Phát hiện trước khi làm:** mạch in và schematic đã được nhóm sửa tay trong KiCad, chưa chép vào script:
    23 đoạn dây 220 V vẽ lại rộng 2,5 mm, J2 đổi sang jack PJ-307, J7 dời lên (121,96; 4,5). Chạy `gen_pcb.py` /
    `build_all.py` sẽ xoá hết. Vì vậy **không tạo lại mạch**: sửa thẳng trên file đã lưu bằng pcbnew.
  - Footprint mới `IEC_C8_Inlet_RightAngle_P12.2mm` (`gen_lib.py`): chân cách 12,2 mm (tâm), lỗ Ø1,6, pad oval
    4,0 × 3,2. Đặt tâm pad cách mép trái 4,5 mm (sát nhất luật 220 V), mặt bích nằm ngoài mép: chân thật nằm sâu
    hơn thì thân ổ chìa ra ngoài, không đè F1. Pad L (y 16) thẳng hàng F1.1; N vào dây N cũ bằng 1 đoạn 45°.
  - Schematic: chỉ đổi 2 trường Footprint và Description của J1 (diff 2 dòng), giữ CRLF.
  - Kết quả: ERC 0. DRC 5 vi phạm, đều là lỗ chốt Ø0,762 mm của J2 PJ-307 (có từ trước khi đổi J1), 0 chưa nối,
    0 lệch schematic. L–N gần nhất quanh J1 6,92 mm; mép pad J1 cách mép mạch 2,5 mm.
  - Script: `gen_lib.py`, `gen_sch.py` (J1), `gen_pcb.py` (PLACE, 2 đoạn dây J1, chữ lụa) đã sửa phần J1; thêm cảnh
    báo ở `gen_pcb.py`, `build_all.py`.
  - BOM (`build_bom.py`): thêm J1 ổ C8 và J2 PJ-307 (giá ước tính 5.000 đ và 3.000 đ, nền vàng, chưa có link); domino
    còn 1 cho J3; bỏ đầu chuyển jack; dây nguồn C7 cắm thẳng vào J1. PA chính 608.321 đ (+610), chi phí 1 bộ
    518.984 đ (−7.390), cả đơn 1.263.341 đ.
  - Cập nhật README mạch (mục 1, 4, 5, 6, 8, 10, 11, 12) và CLAUDE.md. Bản trước: `backup/2026-12-10_truoc-doi-J1-C8/`.
  - **Chưa làm:** `output/fab/` vẫn là bản 6/12 (chưa có J1 ổ C8, J2 jack). Xuất lại khi đã đo ổ C8 và jack thật.
- **10/12/2026: gắn mô hình 3D cho J1 (ổ C8) và J2 (jack PJ-307)** (người dùng chọn phương án A).
  - J1: không tìm được mô hình miễn phí có chân cách 12,2 mm. Mô hình VRML tự vẽ bằng `scripts/gen_3d.py`, lưu ở
    `lib/NILM.3dshapes/IEC_C8_Inlet_RightAngle_P12.2mm.wrl`. Kích thước lấy từ bản vẽ shop, chiều sâu lấy theo
    Qualtek 770W-X2/10 (mặt bích dày 1,7 mm, tổng 14,5 mm), mặt bích cách hàng chân 8 mm như lớp F.Fab [Ước đoán].
    Mô hình chỉ hiện trong 3D Viewer và ảnh render, không có trong file STEP xuất ra. Đã gắn qua `MODELS` của
    `gen_lib.py` và thêm thẳng vào J1 trên mạch.
  - J2: nhóm đã gắn `pj-307.step` (file của bên thứ ba, đặt trong thư mục cài KiCad) với Z = 1 mm, làm thân jack
    lơ lửng 1 mm. Đã sửa Z = 0: 5 chốt nhựa lọt vào 5 lỗ không mạ, thân nằm sát mạch. Đã chép file vào
    `lib/NILM.3dshapes/` và trỏ bằng `${KIPRJMOD}`, để máy khác cũng mở được.
  - Mạch in: sửa thẳng file chữ ở 3 chỗ, không lưu lại bằng pcbnew. DRC không đổi: 5 lỗi lỗ chốt J2 (có từ trước),
    0 chưa nối, 0 lệch schematic.
  - **Phát hiện:** theo giả định trên, mặt sau thân J1 chỉ cách courtyard F1 khoảng 0,7 mm (xem Cảnh báo 2).
    Mô hình jack PJ-307 có chốt nhựa Ø1,0 mm, trong khi lỗ footprint chỉ Ø0,762 mm.
  - Còn 2 mô hình nhóm gắn trong KiCad nằm ở thư mục cài KiCad, không thuộc thư viện chuẩn:
    `BAT-SMD_CR2032_C9900016310.wrl` (BT1) và `YAAJ_BluePill.step` (U2). Máy khác mở mạch sẽ không thấy 2 mô hình
    này. Chưa chép vì chưa được yêu cầu.
  - Bản trước: `backup/2026-12-10_truoc-3D-J1-J2/`.

## An toàn 220 V (bắt buộc)
- 220 V **không** đưa lên breadboard. Vòng 1: biến áp và cầu chì nằm trong hộp riêng, chỉ đưa 9 VAC ra ngoài.
- Mọi chỗ mang điện lưới phải nằm trong hộp kín **trước khi** cắm điện:
  - J1, J3 (kể cả khi bỏ trống J3: 2 pad vẫn có 220 V);
  - sơ cấp T1, T2; F1, RV1;
  - chỗ tách dây L để kẹp CT;
  - phía đo của PZEM.
- Sửa hay đo lại thì rút phích trước. Chờ khoảng 1 phút để tụ C1 2200 µF xả.
- Cắm điện lần đầu: lắp cầu chì 0,2 A F (không thay bằng dây đồng), cắm qua ổ có CB/RCD. Đứng xa, không chạm mạch.
- Trước khi lắp: đo bằng đồng hồ vạn năng (thang Ω lớn nhất) giữa sơ cấp và thứ cấp của T1, T2, phải không thông.
  Khi đã cắm điện, chỉ chạm vào phần hạ áp (UART, ST-Link, nút), và chỉ khi hộp đã đóng.
- Không nối mass PC (USB) vào bất kỳ điểm nào phía 220 V.

## Cảnh báo
0. **(10/12) Không chạy `build_all.py`, `gen_sch.py`, `gen_pcb.py`**: file KiCad có chỉnh tay chưa chép vào script
   (dây 220 V 2,5 mm, J2 PJ-307, J7). Muốn dùng lại script thì phải chép các chỉnh tay đó vào bảng trước.
1. KiCad đã đóng (5/12). Từ nay mở KiCad chỉ để xem; không bấm F8 rồi lưu, không lưu đè file do script tạo.
2. **Ổ C8 (J1) và jack PJ-307 (J2): đo hàng thật trước khi ủi.** Ổ C8: khoảng cách mặt sau mặt bích → tâm chân
   phải ≥ 4,5 mm, và **tâm chân → mặt sau thân phải ≤ 5,4 mm**, nếu không thì thân ổ đè lên đế cầu chì F1 (mô hình
   3D đang giả định 4,8 mm). Jack: T–TN, R–RN thông khi chưa cắm phích; đo chốt nhựa (lỗ trong footprint chỉ
   Ø0,762, mô hình 3D có chốt Ø1,0).
   (Đầu chuyển jack sang domino không cần mua nữa.)
3. **Đo khoảng cách 2 chân đế BT1 thật** trước khi ủi.
   - Footprint là 20,6 mm, pad oval chịu lệch ±0,6 mm.
   - Khoảng cách này là [Ước đoán], lấy theo các đế cùng kiểu.
4. **Đo chân VB với chân 3.3 trên Blue Pill**, phải không thông. Có thông thì không lắp pin.
5. **Sửa BOM thì sửa trong `bom/build_bom.py`** rồi chạy lại `py -3.11 bom\build_bom.py`. Không sửa thẳng file
   xlsx: lần chạy sau sẽ đè mất. Script đã khớp với file từ 6/12/2026. Chạy thử ra file khác bằng `--out`.
6. **Biến áp: footprint lấy theo ảnh shop, chưa đo hàng thật.** Có hàng thì đo trước khi ủi (README mạch, mục 10).
   Quan trọng nhất là **chân giữa hàng 220 V**: nếu thông với cuộn dây thì nó mang điện lưới, và với T1 chỉ cách
   dây N vẽ tay 0,55–1,05 mm (luật L–N là 2 mm). Khi đó phải sửa dây N của T1 trước khi ủi; đây là dây nhóm vẽ tay,
   cần nhóm đồng ý.

## Còn lại
1. Nhóm in 1:1 `output/fab/NILM_InUi_BCu_1-1.pdf`, đối chiếu linh kiện thật: biến áp, đế cầu chì, đế pin.
2. **Mô phỏng nhiệt KiTherm đã chạy xong (6/12/2026, người dùng nói "làm").** Kết quả ở
   `sim/ket_qua/kitherm_2026-12-06/README.md` và docs/00 mục B7.4.
   - Chạy lại: `py scripts/thermal_cases.py all --run` (7 ca, khoảng 10 phút), rồi `scripts/thermal_parts.py` để
     lấy nhiệt độ từng linh kiện.
   - **Kết luận: tản nhôm cho L7805 là bắt buộc.**
     - Có tản, ca xấu nhất (Ta 45 °C, 100 mA): U1 68,7 °C (tính tay 83,7), C1 52,5, T2 54,9, Blue Pill 49,1,
       FR-4 68,2. Tất cả đạt.
     - Không tản: U1 98,0 °C, FR-4 94,2 °C, C2 59,9 °C, Blue Pill 53,0 °C. Không đạt.
   - Lỗi ở lần thử 5/12: thiếu bức xạ (`emissivity`), nên U1 ra 65 °C thay vì 57 °C. Đã sửa.
   - Đã thêm T1, T2 làm nguồn nhiệt, tổn hao 0,30–0,90 W [Ước đoán]. Lưới chuyển sang `per_part` (khoảng 110 nghìn
     nút), vì để lưới cũ thì 2 khối biến áp làm lưới lên 600 nghìn nút, vượt bộ nhớ GPU. Đổi lưới chỉ làm U1 lệch
     ≤ 0,6 °C.
   - Bộ giải là SPARTA (script ép `KT_SOLVER=own`). Elmer đã cài nhưng chưa chạy thử; nhóm chạy `kitherm env` để kiểm.
   - `thermal_sim/` nặng khoảng 500 MB, không nộp. Có thể xóa ca `thu_cai_dat` (board cũ).
   - Việc còn lại: đo thật sau khi lắp mạch (docs/00 mục 8, dòng B7), rồi đưa Ta, θSA và tổn hao biến áp đo được
     vào `thermal_cases.py`.

3. Thời gian giữ nguồn khi mất điện: `docs/00` ghi ≥ 44 ms (tính với ΔV 2,5 V; tính lại từ Vin min 9,3 V được khoảng 40 ms).
   Nhóm chốt ngày 5/12: đo thật khi hệ thống chạy rồi mới hiệu chỉnh con số này.
4. Mô phỏng phần analog theo `docs/03_HuongDan_MoPhong_Proteus.md`.
   - **Có sẵn 3 project KiCad mô phỏng** (5/12) ở `sim/kicad/`: mở bằng KiCad 10 → Inspect → Simulator (docs/03 mục 10).
     `python sim/kicad/gen_sim_sch.py` tạo lại và tự kiểm: ERC 0/0, 16/16 phép thử khớp `ket_qua.json`.
   - **Bản vẽ nối dây (5/12):** 3 project đã vẽ lại: nối dây giữa các chân, có tên net trên dây, khổ A4.
     Kết quả: ERC 0/0, netlist giống hệt bản cũ, 16/16 phép thử ngspice khớp.
   - Proteus 8.15 (tùy chọn): nhóm tự vẽ 3 file trong `sim/proteus/` nếu muốn đối chiếu.
   - **Proteus đã chạy (5–6/12).** Ảnh, bảng kết quả, danh sách kiểm tra (V1–V5, I1–I5, N1–N9, P1–P2) và bảng lỗi
     L01–L18 ở `sim/ket_qua/README.md`; ảnh ở `sim/ket_qua/proteus_2026-12-06/`.
     - **Đạt đủ 21/21 mục (6/12)**, khớp ngspice. Số đáng ghi vào báo cáo:
       - dòng qua D7/D8 khi kẹp nhầm dây 100 A: khoảng 1,02 mA (< 5 mA);
       - giữ nguồn khi mất lưới: khoảng 88–90 ms (220 V, 100 mA), khoảng 56–58 ms (198 V, trường hợp xấu nhất);
       - lỗi AC2 nối GND: biến áp quá tải 5,5 lần mà cầu chì không đứt, +5V vẫn 5 V, nên phải đo thông mạch trước khi cắm điện;
       - lệch pha cả chuỗi: ADC_V sớm hơn ADC_I khoảng 3,4°, phần lớn do T1 (khoảng 3,6°), phần do 2 bộ lọc chỉ khoảng 0,25°.
         PHASECAL phải hiệu chuẩn với biến áp thật.
     - ISINE hiểu Amplitude là giá trị đỉnh. Biên độ chỉ bằng nửa lúc trước là do R10 180 Ω song song R6, đã bỏ.
     - File `NILM.pdsprj` ở thư mục gốc là bản mạch chính. Bản có công tắc cắt nguồn (N6–N8):
       `sim/proteus/NILM_N6_giu-nguon_tu-autosave-0311.pdsprj`. Sau P2 phải trả C5, C7 về 10 nF và NUMSTEPS về 50.
   - Đã sửa tài liệu (6/12, người dùng nói "làm"):
     - docs/03: thêm mục 0b (lỗi Proteus đã gặp), cách đo giữ nguồn bằng VSWITCH + VPULSE, cách đo lệch pha
       (NUMSTEPS, `ADC_V-0.9375*VMID_V`), điền cột Proteus ở bảng mục 7.
     - docs/00: ADC_V một chiều 1,508 V (VMID_V 1,608 V), dải 0,54–2,48 V; lệch pha do bộ lọc 0,34° và 0,72°;
       lệch pha cả chuỗi khoảng 3,3° chủ yếu do T1; tài liệu [24] [25] emonTx V3; KiTherm đã cài; kết quả mô phỏng
       giữ nguồn và lỗi AC2–GND.
     - CLAUDE.md: lệch pha 0,34° và 3,3°.
   - Số kỳ vọng đã chạy bằng ngspice của KiCad (5/12): `python sim/ngspice/run_ngspice.py`, khoảng 70 giây.
     Mô hình biến áp có thêm tụ 1 nF song song thứ cấp để ngspice không dừng giữa chừng; số đổi dưới 0,2 %.
   - Các lỗi trong bản Proteus nhóm vẽ ngày 5/12 (thứ cấp TR2 chạm GND, diode kẹp ngược, GND phần 7805 hở, sai giá trị
     tụ) đã sửa xong trong lúc chạy 5–6/12.
   - Đã so netlist 3 project `sim/kicad/` với schematic chính (6/12, xuất bằng kicad-cli, so 61 chân của các linh kiện
     chung). Kết quả: khớp. Chỉ khác ở những chỗ cố ý:
     - kênh dòng: giống hệt;
     - khối nguồn: C1, C2 về GND qua điện trở ESR (R94, R95), chỉ có trong mô phỏng;
     - kênh áp: T1 trong mô phỏng nối trước cầu chì, và mỗi cuộn đảo 2 đầu so với mạch chính. Cấu trúc vẫn như nhau:
       sơ cấp giữa L và N, thứ cấp giữa V_SEC và GND.
     - Chiều cuộn dây chỉ quyết định dấu của P. Biến áp thật và CT đều không đánh dấu cực tính, nên ở Mốc 1 phải thử
       với tải điện trở: nếu P âm thì đảo dấu trong firmware hoặc kẹp CT ngược lại.
     - Bản Proteus không xuất được netlist (file nhị phân). Bản đó đã được kiểm gián tiếp: 21/21 kết quả khớp ngspice.
5. Mua linh kiện theo BOM (5/12 đã tổng hợp, khoảng 1,16 triệu; đã có Blue Pill và ST-Link). Mua sớm đầu chuyển jack.
6. Mốc 1 (8/12): hiệu chuẩn mạch đo với PZEM.
   - Hai CT kẹp chung 1 dây L, cùng chiều. PZEM lấy áp qua J3, giao tiếp qua J5 (trùng tên cắm vào nhau: RX–RX, TX–TX).
   - Đạt nếu P lệch ≤ 5 % với tải điện trở, quạt, sạc laptop. Trước đó thử PZEM riêng với PC qua CP2102.
7. Sau Mốc 1:
   - Đạt: dùng mạch đo tự làm, mạch in giữ nguyên. Bỏ trống J3; J5 nên vẫn hàn để sau này hiệu chuẩn lại.
   - Không đạt: chuyển sang phương án PZEM (docs/02).
   - Sau đó mới in 1:1, đối chiếu linh kiện thật, rồi ủi mạch.
8. Firmware: CubeMX (TIM3 3,2 kHz → ADC1+ADC2 dual, DMA), T_Measure, T_Pzem (Modbus 9600, địa chỉ 0xF8), MeasFrame.
   Thu dữ liệu qua UART để viết NILM bằng Python trước, rồi mới chuyển sang C.

## Bản lưu
| Bản | Nội dung |
|---|---|
| `backup/2026-12-04_1615_dang-lam/` | Trạng thái 4/12 lúc 16:15, trước khi đổi J2 và BT1 |
| `backup/NILM_Board_ban-tay_2026-12-04_1505.kicad_pcb` | Bản nhóm vẽ tay |
| `backup/BOM_NILM_2026-12-05_truoc-doi-J2-BT1.xlsx` | BOM trước khi sửa ngày 5/12 |
| `backup/BOM_NILM_2026-12-05_truoc-doi-C9C10.xlsx` | BOM trước khi đổi C9/C10 sang tụ film |
| `backup/2026-12-05_truoc-noi-day-sch/` | Schematic (kiểu nhãn), `gen_sch.py`, PCB, `.kicad_pro`, PDF trước khi vẽ lại bằng dây nối |
| `backup/2026-12-06_truoc-sua-SW-3D/` | PCB, schematic, dự án, `lib/`, `output/`, `gen_lib.py` trước khi sửa footprint nút nhấn và gắn mô hình 3D (md5 ở `md5_truoc.txt`) |
| `backup/BOM_NILM_2026-12-06_truoc-dong-bo-script.xlsx` | BOM trước khi tạo lại bằng script ngày 6/12 |
| `backup/build_bom_2026-12-06_truoc-dong-bo.py` | Script BOM cũ (nội dung ngày 4/12) |
| `backup/2026-12-10_truoc-doi-J1-C8/` | Schematic, PCB (bản nhóm sửa tay lúc 09:46 ngày 10/12), dự án, `lib/`, `scripts/`, README, DANG_LAM, CLAUDE.md, BOM và `build_bom.py` trước khi đổi J1 sang ổ C8 (md5 ở `md5_truoc.txt`) |
| `backup/2026-12-10_truoc-3D-J1-J2/` | PCB, `lib/`, `gen_lib.py`, `build_all.py`, README, DANG_LAM, CLAUDE.md trước khi gắn mô hình 3D cho J1, J2 (md5 ở `md5_truoc.txt`) |
| `backup/2026-12-06_truoc-sua-bien-ap/` | PCB, schematic, dự án, `lib/` (có footprint R25mm cũ), `output/`, `gen_lib.py`, `gen_sch.py`, `gen_pcb.py`, `thermal_cases.py`, `.thermal.json`, BOM và `build_bom.py` trước khi sửa footprint biến áp (md5 ở `md5_truoc.txt`) |
