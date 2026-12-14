"""Tạo giai_dap/LinhKien_GiaiThich.xlsx: vì sao dùng từng linh kiện và vì sao chọn giá trị đó.

Chạy:  py -3.11 giai_dap/tao_bang_linh_kien.py   (cần openpyxl)

Sheet:
  LinhKien  : bảng từng linh kiện (chức năng, lý do chọn giá trị, chọn khác thì sao, lưu ý lắp/đo)
  KhongDung : linh kiện cố ý KHÔNG dùng và lý do
  TinhToan  : các phép tính dẫn tới giá trị linh kiện. Ô chữ xanh dương là số nhập, sửa được;
              ô chữ đen là công thức Excel, tự tính lại khi mở file.
Nguồn số liệu: hardware/NILM_Board/scripts/gen_sch.py, docs/00_PhanTich_DeTai.md (B4.3, B7),
bom/build_bom.py, kết quả mô phỏng sim/ket_qua/. Cập nhật theo thiết kế ngày 6/12/2026.
Sửa nội dung trong script này rồi chạy lại, không sửa thẳng file xlsx.
"""
import math
import re
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

OUT = Path(__file__).with_name("LinhKien_GiaiThich.xlsx")
FONT = "Arial"
F_BASE = Font(name=FONT, size=10)
F_BOLD = Font(name=FONT, size=10, bold=True)
F_TITLE = Font(name=FONT, size=13, bold=True)
F_NOTE = Font(name=FONT, size=9, italic=True, color="595959")
F_INPUT = Font(name=FONT, size=10, color="0000FF")
FILL_HEAD = PatternFill("solid", fgColor="D9E1F2")
FILL_SEC = PatternFill("solid", fgColor="F2F2F2")
FILL_HV = PatternFill("solid", fgColor="FCE4D6")      # khối có 220 V
WRAP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="top", wrap_text=True)
THIN = Side(style="thin", color="BFBFBF")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

# ---------------------------------------------------------------------------------------------------------------
# Sheet LinhKien
# (ký hiệu, loại, giá trị / mã, nối giữa, tại sao dùng, tại sao giá trị này, chọn khác thì sao, tin cậy, lưu ý)
# ---------------------------------------------------------------------------------------------------------------
HEAD = ["STT", "Ký hiệu", "Loại linh kiện", "Giá trị / mã hàng", "Nối giữa (net)", "Tại sao dùng",
        "Tại sao chọn giá trị này", "Nếu chọn khác thì sao", "Mức tin cậy", "Lưu ý khi lắp / kiểm tra"]
WIDTH = [5, 10, 16, 20, 24, 38, 60, 46, 14, 46]

SECTIONS = [
    ("A. Vào 220 V và khối nguồn (vùng 220 V tô cam)", True, [
        ("J1", "Domino 2 chân", "KF301-2P, bước 5,08 mm, 300 V 10 A",
         "1 = N, 2 = L (dây nguồn vào)",
         "Đưa điện 220 V từ dây nguồn vào mạch bằng vít, tháo lắp được.",
         "Chịu 300 V / 10 A, dư xa dòng của mạch (dưới 0,1 A). Chân tròn bước 5,08 mm dễ khoan, dễ ủi. "
         "Cùng loại với J2, J3 nên chỉ mua 1 mã hàng.",
         "Hàn dây thẳng lên mạch thì khó tháo và dễ đứt chân hàn khi dây bị kéo.",
         "Chắc chắn",
         "Dây ≥ 0,5 mm². Vặn chặt, không để lòi sợi đồng. Toàn bộ phần 220 V nằm trong hộp kín."),
        ("F1", "Cầu chì ống thủy tinh", "0,2 A tác động nhanh (F), 5 × 20 mm",
         "L → L_F (trên dây L, trước mọi linh kiện khác)",
         "Ngắt điện khi chập phía 220 V hoặc biến áp hỏng, để dây không cháy.",
         "Dòng sơ cấp bình thường dưới 0,1 A (dòng từ hóa của 2 biến áp cộng tải của T2). 0,2 A là loại nhỏ nhất "
         "Thegioiic có; shop không bán loại chậm (T). Phân tích I²t dòng khởi động của 2 biến áp nhỏ cho thấy loại "
         "nhanh 0,2 A chịu được lúc cắm điện.",
         "Lớn hơn (0,5–1 A): khó đứt khi có lỗi nhỏ. Nhỏ hơn: dễ đứt ngay lúc cắm điện vì dòng khởi động của biến áp.",
         "Ước đoán (dòng sơ cấp); Chắc chắn (vị trí)",
         "Nếu đứt ngay khi cắm điện mà mạch không lỗi: thay con 0,25 A F dự phòng (có trong BOM). Cầu chì KHÔNG cứu "
         "được lỗi chạm AC2–GND của T2 (sơ cấp chỉ lên khoảng 47 mA), nên phải đo thông mạch trước khi cắm điện."),
        ("F1 (đế)", "Đế cầu chì (fuseholder)", "BLX-B 5 × 20 mm, hàn mạch, có nắp, 250 VAC 6 A",
         "Giữ ống cầu chì F1",
         "Thay cầu chì không cần hàn. Nắp che phần kim loại mang 220 V. Hàn thẳng ống thủy tinh dễ làm nứt ống.",
         "Đúng cỡ ống 5 × 20 mm. 250 VAC 6 A là định mức của đế; dòng ngắt do ống cầu chì quyết định.",
         "Đế không nắp: hở kim loại 220 V.",
         "Chắc chắn",
         "Đo khoảng cách 2 chân của đế thật trước khi ủi (footprint 22,6 mm). Đế thay thế: PTF-77B (khoảng 22 mm)."),
        ("RV1", "Varistor (MOV)", "07D471K, 470 V, đĩa 7 mm",
         "L_F – N (sau cầu chì)",
         "Hấp thụ xung áp trên lưới (sét lan truyền, đóng cắt tải cảm). Linh kiện tùy chọn.",
         "Điện áp danh định 470 V, chịu liên tục 300 VAC, cao hơn lưới lớn nhất 242 V (+10 %) một khoảng an toàn. "
         "Đặt SAU cầu chì: nếu MOV hỏng chập thì cầu chì đứt, không cháy dây.",
         "Loại 391K (250 VAC) quá sát lưới 242 V, dễ dẫn và nóng. Đặt trước cầu chì thì MOV chập sẽ không có gì ngắt.",
         "Có khả năng cao",
         "Khi có xung lớn, MOV dẫn mạnh và thường làm đứt F1: thiết bị tắt an toàn, chỉ cần thay cầu chì."),
        ("T2", "Biến áp nguồn", "220 VAC → 9 VAC 200 mA (1,8 VA), hàn mạch",
         "Sơ cấp: L_F, N. Thứ cấp: AC1, AC2 (vào cầu diode)",
         "Hạ áp và cách ly với lưới để cấp nguồn cho mạch. Tách riêng với T1 (biến áp đo) để dòng nạp tụ không làm "
         "méo sóng áp đang đo.",
         "9 V đủ để sau cầu diode và tụ còn VRAW ≥ 9,3 V khi lưới thấp (−10 %), trên mức 7 V mà 7805 cần. "
         "Tải 50–100 mA DC cho dòng thứ cấp RMS khoảng 160–180 mA, dưới định mức 200 mA. Cùng loại với T1 nên mua 1 mã, "
         "hỏng con nào đổi chéo được.",
         "Biến áp 6 V: lưới thấp thì VRAW dưới 7 V, 7805 mất ổn áp. Biến áp 12 V: 7805 tỏa nhiệt nhiều hơn. "
         "Module nguồn xung (HLK-PM01): là module (thầy yêu cầu hạn chế) và gây nhiễu ADC.",
         "Có khả năng cao",
         "Thứ cấp T2 TUYỆT ĐỐI không được chạm GND (chập qua D3/D4, biến áp quá tải 5,5 lần mà cầu chì không đứt). "
         "Trước khi cắm điện, đo AC1 và AC2 với GND: không được gần 0 Ω."),
        ("D1–D4", "Diode chỉnh lưu", "1N4007 (1 A, 1000 V), DO-41",
         "Cầu: AC1, AC2 → VRAW (D1, D2); GND → AC1, AC2 (D3, D4)",
         "Cầu chỉnh lưu toàn sóng, đổi 9 VAC thành điện áp một chiều.",
         "Áp ngược cần chịu khoảng 20 V (đỉnh thứ cấp khoảng 19,8 V); 1N4007 chịu 1000 V. Dòng 0,1 A rất nhỏ so với 1 A, "
         "và chịu được xung khoảng 30 A lúc tụ nạp khi cắm điện. Giá bằng 1N4001, dễ mua. Mỗi con chỉ tỏa 24–49 mW.",
         "1N4148 (150 mA): không chịu được xung nạp tụ. Chỉnh lưu nửa sóng (1 diode): gợn gấp đôi và lõi biến áp bị "
         "từ hóa một chiều.",
         "Chắc chắn",
         "Vạch trên thân là cathode. D1, D2: cathode lên VRAW. D3, D4: anode xuống GND."),
        ("C1", "Tụ hóa", "2200 µF 25 V, 13 × 21 mm",
         "VRAW – GND",
         "Lọc gợn sau cầu diode. Giữ nguồn trong vài chục ms khi mất điện để firmware kịp ghi khẩn dữ liệu kWh.",
         "Gợn ΔV = I / (2·f·C) = 0,1 / (100 × 2200 µ) ≈ 0,45 V ở 100 mA. Vin của 7805 thấp nhất khoảng 9,3 V khi lưới "
         "−10 %. Giữ nguồn khoảng 40 ms theo tính tay (tụ −20 %), mô phỏng ra 54–60 ms ở lưới 198 V; firmware chỉ cần "
         "khoảng 2 ms để ghi khẩn. Áp trên tụ cao nhất khoảng 18,1 V (không tải, lưới cao), nên tụ 25 V còn dư khoảng 28 %.",
         "1000 µF: gợn khoảng 0,9 V và chỉ giữ nguồn khoảng 20 ms. Tụ 16 V: không đủ cho 18,1 V.",
         "Chắc chắn (tính); thời gian giữ nguồn sẽ đo thật",
         "Đúng cực tính (vạch trên vỏ là cực âm). Xem sheet TinhToan, mục Nguồn."),
        ("C5", "Tụ gốm", "100 nF 50 V (mã 104)",
         "VRAW – GND, sát chân vào của U1",
         "Lọc nhiễu tần số cao ở ngõ vào 7805; tụ hóa lọc kém ở tần số cao.",
         "Datasheet ST chỉ bắt buộc 0,33 µF khi 7805 đặt xa tụ lọc; ở đây C1 nằm sát U1 nên 100 nF là đủ. "
         "Dùng chung mã 100 nF với C6, C7, C8 (MOQ 20).",
         "330 nF: phải mua tối thiểu 20 con chỉ để dùng 1 con.",
         "Có khả năng cao",
         "Đặt càng sát chân U1 càng tốt."),
        ("U1", "IC ổn áp tuyến tính", "L7805CV, 5 V 1,5 A, TO-220",
         "VRAW → +5V (chân 2 = GND)",
         "Ổn áp 5 V cho chân 5V của Blue Pill (LDO trên Blue Pill hạ tiếp xuống 3,3 V), cho OLED và cổng PZEM.",
         "Ổn áp tuyến tính nên ít nhiễu cho ADC; xuyên lỗ; không phải module; rẻ (khoảng 7.800 đ). Cần Vin ≥ 7 V. "
         "Tỏa 0,40 W (điển hình) đến 1,08 W (xấu nhất).",
         "Nguồn xung (buck): là module và gây nhiễu ADC. Ổn áp bằng zener: tốn điện, ổn định kém.",
         "Chắc chắn",
         "BẮT BUỘC lắp tản nhôm HS1. KiTherm, ca xấu nhất: không tản U1 khoảng 98 °C, có tản khoảng 69 °C."),
        ("HS1", "Tản nhiệt nhôm", "TO-220, 20 × 15 × 10 mm",
         "Kẹp vào tab của U1",
         "Tản nhiệt cho U1 để giữ nhiệt độ mối nối dưới 100 °C.",
         "θSA ước khoảng 30 °C/W. Tj xấu nhất = 45 + 1,075 × (5 + 1 + 30) ≈ 84 °C theo tính tay; KiTherm ra khoảng 69 °C "
         "vì một phần nhiệt đi xuống mạch in. Mục tiêu ≤ 100 °C.",
         "Không tản: U1 khoảng 98 °C, mạch in dưới U1 trên 90 °C, Blue Pill trên 50 °C (KiTherm, ca xấu nhất).",
         "Ước đoán (θSA của tản)",
         "Bôi keo tản nhiệt giữa tab và tản. Tab của L7805 nối GND nên tản chạm GND không sao, nhưng không được chạm vùng 220 V."),
        ("C6", "Tụ gốm", "100 nF 50 V",
         "+5V – GND, sát chân ra của U1",
         "Ổn định ngõ ra 7805 và lọc nhiễu cao tần.",
         "Theo mạch mẫu trong datasheet ST (0,1 µF ở ngõ ra). Cùng mã 100 nF với C5, C7, C8.",
         "Không có: ngõ ra 7805 dễ dao động khi tải thay đổi nhanh.",
         "Chắc chắn",
         ""),
        ("C2", "Tụ hóa", "100 µF 25 V, 5 × 12 mm",
         "+5V – GND",
         "Dự trữ năng lượng cho lúc tải đổi đột ngột (OLED, ghi flash).",
         "100 µF đủ dự trữ cho tải vài chục mA. Cùng mã với C3, C4 (mua 1 lô 10 con). 25 V dư cho 5 V. Không cần diode "
         "chống ngược từ ngõ ra về ngõ vào vì ngõ vào có 2200 µF, xả chậm hơn ngõ ra.",
         "Tụ quá lớn ở ngõ ra: không cần thiết, tốn chỗ.",
         "Có khả năng cao",
         "Đúng cực tính."),
    ]),
    ("B. Kênh đo điện áp (T1 nằm ở vùng 220 V)", False, [
        ("T1", "Biến áp dùng để đo áp", "220 VAC → 9 VAC 200 mA, cùng loại T2",
         "Sơ cấp: N, L_F. Thứ cấp: chân 3 = V_SEC, chân 4 = GND",
         "Hạ điện áp lưới xuống mức an toàn và cách ly với lưới để ADC đo được dạng sóng áp. Chạy gần như không tải "
         "(dưới 0,1 mA) nên sóng ra là bản thu nhỏ sạch của điện áp lưới.",
         "9 V: sau bộ phân áp 1/16 thì vừa dải ADC. Không tải thì ra khoảng 11 V (lưới 220 V), có thể tới khoảng 14 V khi "
         "lưới 242 V. Một đầu thứ cấp nối GND để có mốc 0 V; an toàn vì thứ cấp đã cách ly khỏi lưới (emonTx V3 làm giống vậy).",
         "Dùng chung với T2: dòng nạp tụ làm bẹt đỉnh sóng, V, P, Q đo sai. Phân áp thẳng từ 220 V: không cách ly, "
         "nguy hiểm khi cắm laptop qua UART, ST-Link. Module ZMPT101B: là module.",
         "Chắc chắn (nguyên lý); Ước đoán (11–14 V)",
         "Trước khi ủi: đo khoảng cách 2 hàng chân (ảnh shop ghi 21 mm), điện trở 2 cuộn (cuộn 220 V lớn hơn nhiều), "
         "chân giữa hàng 220 V có thông với cuộn dây không. Khi có điện: đo V thứ cấp không tải; nếu quy về lưới 220 V "
         "mà trên 12,7 V thì đổi R1 lên 220 kΩ."),
        ("R1", "Điện trở màng kim loại", "180 kΩ 1 % 1/4 W",
         "V_SEC → ADC_V",
         "Nửa trên của bộ phân áp. Đồng thời là bảo vệ chính: hạn dòng lỗi vào chân PA0.",
         "Tỉ số k = R2 / (R1 + R2) = 12 / 192 = 1/16. Sóng ±15,5 V (11 V RMS) còn ±0,97 V ở ADC; ca xấu nhất 14 V RMS "
         "thì ADC_V nằm trong 0,27–2,75 V, chưa chạm biên 0 V và 3,3 V. Dòng qua R1 chỉ khoảng 0,06 mA nên T1 coi như "
         "không tải. Nếu T1 hỏng chập (đỉnh 311 V), dòng vào chân chỉ khoảng 1,7 mA, dưới giới hạn 5 mA. Loại 1 % màng "
         "kim loại ít trôi theo nhiệt (50–100 ppm/°C) nên hệ số hiệu chuẩn giữ ổn định.",
         "120 kΩ / 10 kΩ (đặc tả gốc, k = 1/13): khi thứ cấp lên 14 V thì đáy sóng sát 0 V. R1 lớn hơn nhiều: trở kháng "
         "nguồn vượt khoảng 50 kΩ mà ADC cho phép ở thời gian lấy mẫu 71,5 chu kỳ, và tín hiệu nhỏ đi.",
         "Chắc chắn",
         "Xem sheet TinhToan, mục Kênh áp."),
        ("R2", "Điện trở màng kim loại", "12 kΩ 1 % 1/4 W",
         "ADC_V → VMID_V",
         "Nửa dưới của bộ phân áp. Nối về điểm offset VMID_V (không nối GND) để sóng dao động quanh khoảng 1,5 V, "
         "không bao giờ âm.",
         "Cùng R1 cho k = 1/16. Trở kháng Thevenin R1 ∥ R2 = 11,25 kΩ, dùng làm điện trở của bộ lọc chống chồng phổ với C9.",
         "Nối R2 xuống GND thay vì VMID_V: nửa âm của sóng đi thẳng vào chân ADC (âm), ADC không đo được.",
         "Chắc chắn",
         ""),
        ("C9", "Tụ film polyester", "10 nF ±5 % 100 V (2A103J, tụ kẹo xanh)",
         "ADC_V – GND",
         "Lọc chống chồng phổ cho kênh áp, và trữ điện tích cho tụ lấy mẫu của ADC.",
         "Với 11,25 kΩ: tần số cắt 1,41 kHz, dưới tần số Nyquist 1,6 kHz (lấy mẫu 3.200 Hz). 10 nF lớn gấp khoảng 1.250 "
         "lần tụ lấy mẫu 8 pF của ADC nên sai số nạp dưới 0,1 %. Dùng tụ film ±5 % (không dùng tụ gốm) để 2 kênh lệch pha "
         "ít (khoảng 0,34°) và ít trôi theo nhiệt.",
         "100 nF: tần số cắt 141 Hz, mất hài bậc 3, 5 mà NILM cần, lệch pha khoảng 20°. 1 nF: tần số cắt 14 kHz, hết tác "
         "dụng chống chồng phổ. Tụ gốm X7R ±10 %: 2 kênh có thể lệch tới khoảng 0,72°, sai số P khoảng 2,2 % ở PF 0,5; "
         "Y5V còn trôi mạnh theo nhiệt.",
         "Chắc chắn (tính); Có khả năng cao (lệch pha)",
         "Chân tụ thật cách 4 mm, footprint 5 mm: nắn chân ra một chút. Mua tối thiểu 20 con."),
        ("D5", "Diode tín hiệu", "1N4148, DO-35",
         "Anode ADC_V, cathode +3V3",
         "Kẹp trên: không cho PA0 vượt quá 3,3 V + khoảng 0,6 V khi có lỗi. Đây là bảo vệ PHỤ.",
         "1N4148 rẻ, nhanh, dòng rò nhỏ. Nó dẫn ở khoảng 0,6 V, ngang diode bảo vệ có sẵn trong chip, nên chỉ chia bớt "
         "dòng lỗi. Bảo vệ chính là R1 nối tiếp.",
         "Schottky BAT85 (khoảng 0,3 V): kẹp sớm hơn chip nhưng rò lớn, gây méo nhẹ qua trở kháng 11 kΩ. Zener 3,3 V: đầu "
         "gối mềm, bắt đầu rò từ khoảng 2,5–2,8 V nên làm méo đỉnh sóng.",
         "Có khả năng cao",
         "Vạch trên thân (cathode) quay về phía +3V3."),
        ("D6", "Diode tín hiệu", "1N4148, DO-35",
         "Anode GND, cathode ADC_V",
         "Kẹp dưới: không cho PA0 xuống dưới khoảng −0,6 V, ví dụ lúc vừa cấp điện, VMID còn 0 V mà sóng đã xuống âm.",
         "Như D5.",
         "Như D5.",
         "Có khả năng cao",
         "Vạch trên thân (cathode) quay về phía ADC_V."),
        ("R5, R6", "Điện trở màng kim loại", "10 kΩ 1 % 1/4 W",
         "R5: +3V3 → VMID_V; R6: VMID_V → GND",
         "Chia đôi 3,3 V để tạo điểm offset VMID_V khoảng 1,65 V, giữa dải ADC.",
         "Lấy từ 3,3 V, cũng là điện áp tham chiếu của ADC, nên offset và thang đo dịch cùng nhau. 10 kΩ chỉ tốn khoảng "
         "0,165 mA, trở kháng điểm giữa 5 kΩ. Thực tế VMID_V khoảng 1,61 V vì nhánh R1 + R2 (192 kΩ, đi qua cuộn T1 "
         "xuống GND) kéo xuống: 1,65 × 192/197 ≈ 1,61 V, nên ADC_V một chiều khoảng 1,51 V. Firmware trừ mức một chiều "
         "nên không ảnh hưởng.",
         "100 kΩ: đỡ tốn dòng nhưng VMID bị kéo lệch nhiều hơn và dễ nhiễm nhiễu. 1 kΩ: tốn 1,65 mA vô ích.",
         "Chắc chắn",
         "Mỗi kênh có điểm offset riêng (VMID_V, VMID_I)."),
        ("C3", "Tụ hóa", "100 µF 25 V",
         "VMID_V – GND",
         "Biến VMID_V thành \"đất xoay chiều\": giữ offset đứng yên khi dòng xoay chiều từ R2 chảy vào. Đây cũng là "
         "đường khép kín vòng dòng của cuộn T1 (V_SEC → R1 → R2 → VMID_V → C3 → GND → chân 4 của T1).",
         "Trở kháng ở 50 Hz = 1 / (2π × 50 × 100 µ) ≈ 31,8 Ω, rất nhỏ so với 5 kΩ, nên gợn chỉ khoảng 3,3 mV. Hằng số thời "
         "gian 5 kΩ × 100 µF = 0,5 s: sau khi cấp điện, firmware chờ 2–3 s rồi mới hiệu chuẩn offset. Cùng mã với C2, C4.",
         "10 µF (đặc tả gốc): trở kháng khoảng 318 Ω, gợn lớn gấp 10. Dùng chung một điểm offset cho 2 kênh: gợn này lọt "
         "sang kênh dòng thành dòng giả, sinh công suất giả cỡ vài W (khoảng 6 W).",
         "Chắc chắn",
         "Đúng cực tính. C3 làm kênh áp lệch pha thêm khoảng 0,14° (đã tính trong con số 0,34°)."),
        ("TP1", "Điểm đo (test point)", "Pad 2,5 mm, lỗ 1 mm, không mua gì",
         "ADC_V",
         "Chỗ cắm que đồng hồ để kiểm tra mức một chiều của PA0 khi ráp mạch.",
         "Khoảng 1,51 V DC so với TP3. Pad nằm ngay trên đường dây tới PA0, không tạo nhánh thừa.",
         "Bỏ được, nhưng khi đó phải đo ở chân PA0 của Blue Pill, khó chạm và dễ trượt sang chân bên cạnh.",
         "Chắc chắn",
         "README mạch mục 6 đang ghi TP1 khoảng 1,55 V là số cũ; đúng là khoảng 1,51 V."),
    ]),
    ("C. Kênh đo dòng điện", False, [
        ("CT1", "Biến dòng kẹp", "SCT-013-000, 100 A : 50 mA (ngõ ra dòng)",
         "Qua đầu chuyển jack 3,5 mm → domino J2",
         "Đo dòng tải mà không phải cắt dây, cách ly với lưới.",
         "Loại ngõ ra dòng, không có burden bên trong, nên tự chọn burden cho dải 10 A. Tỉ số chuẩn 2000 "
         "(Thegioiic ghi 1:1800).",
         "Loại ngõ ra áp (SCT-013-030…): burden cố định bên trong, không chỉnh được độ nhạy cho dải 10 A.",
         "Có khả năng cao",
         "Chỉ kẹp 1 dây L (kẹp cả dây đôi thì dòng triệt tiêu, đo ra 0). Kẹp ngược chiều thì P ra âm, sửa bằng firmware. "
         "Cắm jack trước rồi mới kẹp CT; tháo thì gỡ kẹp trước."),
        ("J2", "Domino 2 chân", "KF301-2P, bước 5,08 mm",
         "1 = CT_P, 2 = VMID_I",
         "Nối biến dòng vào mạch qua đầu chuyển jack 3,5 mm cái sang domino (giữ nguyên jack của CT).",
         "Domino chân tròn dễ làm mạch 1 mặt, cùng loại J1, J3. Đặt ở mép trên mạch cho dễ đi dây ra ngoài.",
         "Jack 3,5 mm hàn mạch: mỗi loại xếp chân một kiểu, chân dẹt, khó khoan và ủi. Cắt jack của CT để bắt thẳng: "
         "không rút ra cắm lại được.",
         "Chắc chắn",
         "Đầu chuyển: ốc tip → J2 chân 1, ốc sleeve → J2 chân 2, ốc ring bỏ trống. Đo trước: cặp ốc thông nhau (vài chục "
         "đến hơn 100 Ω) là 2 đầu cuộn dây CT."),
        ("R3", "Điện trở burden", "180 Ω 1 % 1/2 W",
         "CT_P – VMID_I (song song với CT)",
         "Đổi dòng thứ cấp của CT thành điện áp để ADC đọc được.",
         "10 A → 5 mA → 0,9 V RMS (đỉnh 1,27 V), dưới nửa thang 1,65 V; nếu tỉ số thật là 1800 thì đỉnh 1,41 V. Bắt đầu "
         "cắt ngọn ở khoảng 13 A (khoảng 11,7 A với tỉ số 1800). Tải nhỏ 20 W cho khoảng 10 LSB RMS, đủ để nhận ra. "
         "1/2 W: bình thường chỉ tỏa khoảng 5 mW, nhưng chịu được 0,45 W khi kẹp nhầm vào dây 100 A, và ít tự nóng nên ổn định.",
         "200 Ω (đặc tả gốc): với tỉ số 1800 thì đỉnh 1,57 V, sát mép ADC. 22 Ω (mạch OpenEnergyMonitor, dải 100 A): tải "
         "20 W chỉ khoảng 1 LSB, không nhận ra.",
         "Chắc chắn",
         "Thegioiic còn ít hàng (50 con), nên mua sớm."),
        ("R4", "Điện trở màng kim loại", "10 kΩ 1 % 1/4 W",
         "CT_P → ADC_I",
         "Cùng C10 làm bộ lọc chống chồng phổ cho kênh dòng. Đồng thời là bảo vệ chính, hạn dòng lỗi vào chân PA1.",
         "(R4 + R3) × C10 = 10,18 kΩ × 10 nF, tần số cắt 1,56 kHz, gần với kênh áp (11,25 kΩ) nên 2 kênh lệch pha ít. "
         "Kẹp nhầm vào dây 100 A: dòng vào chân chỉ khoảng 1 mA, dưới 5 mA. Trở kháng nguồn vẫn dưới 50 kΩ.",
         "1 kΩ (đặc tả gốc): dòng lỗi lớn hơn 10 lần, và hằng số thời gian khác xa kênh áp nên lệch pha nhiều.",
         "Chắc chắn",
         ""),
        ("C10", "Tụ film polyester", "10 nF ±5 % 100 V (2A103J)",
         "ADC_I – GND",
         "Lọc chống chồng phổ cho kênh dòng.",
         "Giống C9 để 2 bộ lọc gần bằng nhau, 2 kênh lệch pha ít.",
         "Như C9.",
         "Chắc chắn",
         "Như C9."),
        ("D7", "Diode tín hiệu", "1N4148",
         "Anode ADC_I, cathode +3V3",
         "Kẹp trên cho PA1 (bảo vệ phụ).",
         "Như D5. Mô phỏng quá tải 100 A: ADC_I bị kẹp ở khoảng 3,97 V, dòng qua D7 khoảng 1,04 mA (dưới 5 mA).",
         "Như D5.",
         "Có khả năng cao",
         "Vạch (cathode) quay về phía +3V3."),
        ("D8", "Diode tín hiệu", "1N4148",
         "Anode GND, cathode ADC_I",
         "Kẹp dưới cho PA1. Lúc vừa cấp điện, VMID_I còn 0 V mà tín hiệu đi xuống dưới 0: D8 cùng R4 giữ chân an toàn.",
         "Như D5.",
         "Như D5.",
         "Có khả năng cao",
         "Vạch (cathode) quay về phía ADC_I."),
        ("R7, R8", "Điện trở màng kim loại", "10 kΩ 1 % 1/4 W",
         "R7: +3V3 → VMID_I; R8: VMID_I → GND",
         "Tạo điểm offset VMID_I khoảng 1,65 V riêng cho kênh dòng.",
         "Như R5, R6. VMID_I đúng khoảng 1,65 V vì CT không có đường một chiều xuống GND.",
         "Dùng chung với VMID_V: sinh công suất giả (xem C3).",
         "Chắc chắn",
         ""),
        ("C4", "Tụ hóa", "100 µF 25 V",
         "VMID_I – GND",
         "Đất xoay chiều cho kênh dòng, giữ VMID_I đứng yên.",
         "Như C3.",
         "Như C3.",
         "Chắc chắn",
         "Đúng cực tính."),
        ("TP2", "Điểm đo", "Pad 2,5 mm, lỗ 1 mm",
         "ADC_I",
         "Kiểm tra mức một chiều của PA1 khi ráp mạch.",
         "Khoảng 1,65 V DC so với TP3.",
         "Bỏ được (xem TP1).",
         "Chắc chắn",
         ""),
        ("TP3", "Điểm đo", "Pad 2,5 mm, lỗ 1 mm",
         "GND",
         "Chỗ kẹp que đen (GND) ngay cạnh TP1, TP2.",
         "Đặt giữa TP1 và TP2 cho tiện đo.",
         "Bỏ được.",
         "Chắc chắn",
         ""),
    ]),
    ("D. Vi điều khiển, giao tiếp, giao diện", False, [
        ("U2", "Module vi điều khiển", "Blue Pill STM32F103C8T6, cắm trên đế 2 × 20 chân",
         "PA0 ADC_V, PA1 ADC_I, PB6/PB7 I2C, PA9/PA10 UART, PB10/PB11 PZEM, PB12/PB13 nút, VBAT",
         "Lấy mẫu ADC, tính P, Q, phát hiện sự kiện, nhận dạng kNN, tính kWh và tiền điện, giao diện.",
         "72 MHz, flash 64 KB, RAM 20 KB, có 2 ADC lấy mẫu đồng thời, RTC có chân VBAT. kNN chỉ tốn khoảng 1,5 KB RAM. "
         "Cắm trên đế để thay được khi hỏng.",
         "Arduino Uno (ATmega328): chỉ 1 ADC 10 bit, 2 KB RAM, không có RTC.",
         "Chắc chắn",
         "Trước khi lắp pin: đo chân VB và chân 3.3 trên module, phải KHÔNG thông."),
        ("BT1", "Pin CR2032 + đế xuyên lỗ", "CR2032 3 V; đế hàn mạch, chân cách 20,6 mm",
         "+ → VBAT, − → GND",
         "Giữ đồng hồ thời gian thực (RTC) khi mất điện, để tính tiền điện và kWh theo thời gian đúng.",
         "CR2032 khoảng 220 mAh, RTC chỉ tốn cỡ µA nên dùng được nhiều năm. Đế hàn thẳng lên mạch thay cho đế có dây và "
         "công tắc (lỡ gạt OFF là mất giờ).",
         "Không có pin: mỗi lần mất điện phải chỉnh giờ lại.",
         "Có khả năng cao",
         "Nếu VB thông với 3.3 trên Blue Pill thì pin sẽ bị nạp ngược: khi đó KHÔNG lắp pin. Đo khoảng cách chân đế thật "
         "trước khi ủi."),
        ("SW1, SW2", "Nút nhấn", "6 × 6 mm, cao 6 mm, 4 chân",
         "SW1: PB12 (BTN_LEARN) – GND; SW2: PB13 (BTN_SEL) – GND",
         "Nút Học và nút Chọn của giao diện.",
         "Dùng điện trở kéo lên CÓ SẴN trong STM32 (30–50 kΩ, thường 40 kΩ), nên không cần điện trở ngoài. Nút hàn ngay "
         "trên mạch, cách Blue Pill vài cm, nên cũng không cần điện trở nối tiếp để chống tĩnh điện.",
         "Thêm 2 điện trở 10 kΩ kéo lên ngoài: nút chạy kể cả khi firmware quên bật kéo lên, nhưng phải đi dây lại.",
         "Chắc chắn",
         "CubeMX mặc định để chân EXTI ở No pull: PHẢI chọn Pull-up cho PB12, PB13 (Falling edge). Đo trước khi ủi: 2 chân "
         "cách 6,5 mm phải thông nhau (cùng 1 lá)."),
        ("C7, C8", "Tụ gốm", "100 nF 50 V",
         "C7: BTN_LEARN – GND; C8: BTN_SEL – GND",
         "Chống dội phím bằng phần cứng và lọc nhiễu cảm ứng vào chân nút.",
         "Với điện trở kéo lên trong chip: τ = 40 kΩ × 100 nF ≈ 4 ms (3–5 ms). Tiếp điểm nảy dưới 1 ms thì tụ chỉ kịp nạp "
         "dưới 1 V, chưa tới ngưỡng, nên không sinh ngắt giả. Nhả nút thì chân lên mức 1 sau 2–4 ms; chân vào có Schmitt "
         "trigger nên cạnh lên chậm vẫn đọc đúng. Cùng mã 100 nF với C5, C6.",
         "Không có tụ: mỗi lần nhấn có thể sinh nhiều ngắt. Tụ quá lớn (10 µF): nhả nút mất khoảng 0,4 s.",
         "Có khả năng cao",
         "Firmware vẫn nên chống dội thêm 20–50 ms. Khi nhấn, tụ xả thẳng qua nút (khoảng 0,5 µJ), không đáng lo."),
        ("J5", "Header đực 4 chân", "2,54 mm",
         "1 +5V, 2 PZ_RX (← PB10), 3 PZ_TX (→ PB11), 4 GND",
         "Cổng TTL nối PZEM-004T: phương án dự phòng và đồng hồ chuẩn để hiệu chuẩn.",
         "PB10/PB11 (USART3) chịu được 5 V; PB10 cấu hình open-drain. Không dùng PA2/PA3 vì không chịu 5 V.",
         "Bỏ J5: không cắm PZEM để hiệu chuẩn lại được nữa.",
         "Chắc chắn",
         "Cắm trùng tên với nhãn trên PZEM (RX vào RX, TX vào TX): mạch đã đảo TX/RX sẵn bên trong."),
        ("J3", "Domino 2 chân", "KF301-2P",
         "1 = N, 2 = L_F (sau cầu chì)",
         "Đưa 220 V sang đầu đo áp của PZEM (phương án dự phòng).",
         "Lấy sau cầu chì F1 nên được bảo vệ chung.",
         "Nếu không dùng PZEM: không hàn J3, mạch in giữ nguyên.",
         "Chắc chắn",
         "Không hàn thì 2 pad của J3 vẫn có 220 V: phải nằm trong hộp kín."),
        ("J6", "Header đực 3 chân", "2,54 mm",
         "1 GND, 2 UART_TX (PA9), 3 UART_RX (PA10)",
         "Gửi dữ liệu đo lên PC qua mạch USB–UART CP2102, để thu dữ liệu và chỉnh thuật toán bằng Python.",
         "USART1 của STM32, 3 dây là đủ (không cần nguồn từ PC).",
         "",
         "Chắc chắn",
         "Đảo chéo: TX của MCU vào RX của CP2102 và ngược lại. Không nối chân 5V/3V3 của CP2102 vào mạch."),
        ("J7", "Header đực 4 chân", "2,54 mm",
         "1 +3V3, 2 GND, 3 SDA (PB7), 4 SCL (PB6)",
         "Nối màn OLED SSD1306 0,96\" bằng dây dupont.",
         "Cấp 3,3 V để mức logic I2C khớp với STM32. Dùng dây dupont vì mỗi loại module OLED xếp chân một kiểu. Mạch không "
         "có điện trở kéo lên I2C vì module OLED thường có sẵn (4,7–10 kΩ).",
         "",
         "Có khả năng cao (kéo lên có sẵn trên module)",
         "Nối theo NHÃN in trên module, không theo vị trí. Kiểm tra: đo điện trở giữa SDA và VCC trên module, khoảng "
         "4,7–10 kΩ là đã có kéo lên."),
        ("H1–H4", "Lỗ bắt vít", "M3 (lỗ 3,2 mm)",
         "Không nối điện",
         "Bắt mạch vào hộp bằng trụ đồng hoặc trụ nhựa.",
         "M3 là cỡ vít phổ biến nhất.",
         "",
         "Chắc chắn",
         "Vít và trụ không được chạm vùng 220 V."),
    ]),
]

NOT_USED = [
    ("Diode zener", "Không dùng ở đâu cả",
     "Ở chân ADC: zener 3,3 V có đầu gối mềm, bắt đầu rò từ khoảng 2,5–2,8 V trong khi tín hiệu lên tới khoảng 2,8 V, nên "
     "méo đỉnh sóng; dung sai ±5 % (3,13–3,47 V) có lúc kẹp muộn quá mức chân chịu được. Diode nối về đường 3,3 V thì luôn "
     "bám theo 3,3 V thật. Ở nguồn: ổn áp zener tốn điện, ổn định kém; 7805 và LDO của Blue Pill làm tốt hơn. Ở CT: R4 và "
     "diode kẹp đã đủ.", "Có khả năng cao"),
    ("Điện trở kéo lên cho 2 nút", "SW1, SW2",
     "Dùng điện trở kéo lên trong STM32 (30–50 kΩ). Chỉ cần bật Pull-up trong CubeMX.", "Chắc chắn"),
    ("Điện trở nối tiếp chân nút", "SW1, SW2",
     "Nút hàn trên mạch, gần MCU, không có dây dài nên không cần chống tĩnh điện bằng điện trở.", "Có khả năng cao"),
    ("Điện trở kéo lên I2C", "J7 (OLED)",
     "Module OLED thường có sẵn 4,7–10 kΩ. Kiểm tra trên module thật trước khi chạy.", "Có khả năng cao"),
    ("Tụ 0,33 µF ở ngõ vào 7805", "U1",
     "Datasheet chỉ bắt buộc khi 7805 nằm xa tụ lọc. C1 2200 µF đặt sát U1 nên dùng C5 100 nF (cùng mã với tụ khác).",
     "Có khả năng cao"),
    ("Diode chống ngược cho 7805", "U1",
     "Ngõ vào có tụ 2200 µF, xả chậm hơn ngõ ra 100 µF, nên ngõ ra không bao giờ cao hơn ngõ vào.", "Có khả năng cao"),
    ("Module nguồn xung (HLK-PM01), module đo áp (ZMPT101B)", "Khối nguồn, kênh áp",
     "Thầy yêu cầu hạn chế module. Nguồn xung còn gây nhiễu ADC.", "Chắc chắn"),
    ("Nối dây N của lưới với GND của mạch", "",
     "Tuyệt đối không. N và GND là 2 net khác nhau, cách ly qua biến áp. Nối vào thì GND của STM32 mang điện lưới, chạm "
     "vào bị giật, cắm laptop sẽ hỏng máy. R91 100 MΩ trong file mô phỏng chỉ để bộ giải chạy được, mạch thật không có.",
     "Chắc chắn"),
]

# ---------------------------------------------------------------------------------------------------------------
# Sheet TinhToan: số nhập (chữ xanh) và công thức (chữ đen). Biểu thức viết một lần, dùng cho cả Excel và Python.
# {ten} là tên ô; hàm dùng được: SQRT, PI(), ATAN, DEGREES.
# ---------------------------------------------------------------------------------------------------------------
INPUTS = [
    ("Chung", [
        ("f", "Tần số lưới", 50, "Hz", "", "0"),
        ("V33", "Điện áp 3,3 V (cũng là áp tham chiếu ADC)", 3.3, "V", "", "0.00"),
        ("V_luoi", "Điện áp lưới danh định", 220, "V RMS", "", "0"),
    ]),
    ("Kênh áp", [
        ("Vsec_kt", "Thứ cấp T1 không tải, lưới 220 V", 11, "V RMS", "[Ước đoán] Đo thật rồi sửa", "0.0"),
        ("Vsec_max", "Thứ cấp T1 ca xấu nhất (lưới 242 V)", 14, "V RMS", "[Ước đoán]", "0.0"),
        ("R1", "R1", 180, "kΩ", "", "0.0"),
        ("R2", "R2", 12, "kΩ", "", "0.0"),
        ("R5", "R5 (= R7)", 10, "kΩ", "", "0.0"),
        ("R6", "R6 (= R8)", 10, "kΩ", "", "0.0"),
        ("C9", "C9 (= C10)", 10, "nF", "", "0.0"),
        ("C3", "C3 (= C4)", 100, "µF", "", "0"),
        ("Vpk_loi", "Đỉnh 220 V nếu T1 chập sơ cấp sang thứ cấp", 311, "V", "", "0"),
    ]),
    ("Kênh dòng", [
        ("N_CT", "Tỉ số biến dòng", 2000, "", "Thegioiic ghi 1800: thử đổi để xem", "0"),
        ("I_tai", "Dòng tải lớn nhất cần đo", 10, "A RMS", "", "0.0"),
        ("R3", "R3 (burden)", 180, "Ω", "", "0"),
        ("R4", "R4", 10, "kΩ", "", "0.0"),
        ("P_min", "Tải nhỏ nhất cần nhận ra", 20, "W", "", "0"),
        ("I_qt", "Dòng khi kẹp nhầm dây lớn", 100, "A RMS", "", "0"),
        ("Vd_kep", "Sụt áp 1N4148 khi kẹp", 0.65, "V", "", "0.00"),
    ]),
    ("Nguồn", [
        ("C1", "C1", 2200, "µF", "", "0"),
        ("k_tu", "Hệ số dung sai tụ C1 (−20 %)", 0.8, "", "", "0.0"),
        ("Vd", "Sụt áp 1N4007 ở dòng nạp tụ", 0.85, "V", "", "0.00"),
        ("I_max", "Dòng tải 5 V lớn nhất", 0.1, "A", "", "0.000"),
        ("Vsec2_thap", "Thứ cấp T2 có tải, lưới −10 %", 8.1, "V RMS", "[Ước đoán]", "0.0"),
        ("Vin_min7805", "Vin nhỏ nhất 7805 cần (5 V + 2 V)", 7, "V", "", "0.0"),
        ("Vsec2_dh", "Thứ cấp T2, ca điển hình", 10.5, "V RMS", "[Ước đoán]", "0.0"),
        ("I_dh", "Dòng tải 5 V, ca điển hình", 0.05, "A", "", "0.000"),
        ("Vsec2_xn", "Thứ cấp T2, ca xấu nhất", 12.5, "V RMS", "[Ước đoán]", "0.0"),
        ("Ta", "Nhiệt độ không khí trong hộp, ca xấu nhất", 45, "°C", "", "0"),
        ("th_JC", "θJC của L7805", 5, "°C/W", "Datasheet ST", "0"),
        ("th_CS", "θCS (keo tản nhiệt)", 1, "°C/W", "", "0"),
        ("th_SA", "θSA của tản nhôm 20×15×10", 30, "°C/W", "[Ước đoán]", "0"),
        ("th_JA", "θJA của L7805 không tản", 50, "°C/W", "Datasheet ST", "0"),
    ]),
    ("Nút", [
        ("R_PU", "Điện trở kéo lên trong STM32", 40, "kΩ", "Datasheet: 30–50 kΩ", "0"),
        ("C7", "C7 (= C8)", 100, "nF", "", "0"),
    ]),
]

CALCS = [
    ("Kênh áp", [
        ("k", "Tỉ số phân áp k = R2 / (R1 + R2)", "{R2}/({R1}+{R2})", "", "0.0000", "0,0625"),
        ("I_R1", "Dòng qua R1 (tải lên T1)", "{Vsec_kt}/({R1}+{R2})*1000", "µA RMS", "0.0", "57 µA (mô phỏng)"),
        ("VMID_V", "VMID_V thực tế (bị nhánh R1 + R2 kéo xuống)",
         "{V33}*{R6}/({R5}+{R6})*({R1}+{R2})/({R5}*{R6}/({R5}+{R6})+{R1}+{R2})", "V", "0.000", "1,608 V"),
        ("ADCV_dc", "ADC_V một chiều = VMID_V × R1 / (R1 + R2)", "{VMID_V}*{R1}/({R1}+{R2})", "V", "0.000",
         "1,508 V"),
        ("ADCV_amp", "Biên độ ADC_V, lưới 220 V", "{Vsec_kt}*SQRT(2)*{k}", "V", "0.000", "0,97 V"),
        ("ADCV_lo", "ADC_V thấp nhất, lưới 220 V", "{ADCV_dc}-{ADCV_amp}", "V", "0.000", "0,54 V"),
        ("ADCV_hi", "ADC_V cao nhất, lưới 220 V", "{ADCV_dc}+{ADCV_amp}", "V", "0.000", "2,48 V"),
        ("ADCV_lo2", "ADC_V thấp nhất, ca xấu nhất (phải > 0)", "{ADCV_dc}-{Vsec_max}*SQRT(2)*{k}", "V", "0.000",
         "0,27 V"),
        ("ADCV_hi2", "ADC_V cao nhất, ca xấu nhất (phải < 3,3)", "{ADCV_dc}+{Vsec_max}*SQRT(2)*{k}", "V", "0.000",
         "2,75 V"),
        ("Rth", "Trở kháng Thevenin R1 ∥ R2", "{R1}*{R2}/({R1}+{R2})", "kΩ", "0.00", "11,25 kΩ"),
        ("fcV", "Tần số cắt lọc kênh áp", "1/(2*PI()*{Rth}*1000*{C9}*1E-9)", "Hz", "0", "1,41 kHz"),
        ("phV", "Pha lọc kênh áp ở 50 Hz", "DEGREES(ATAN(2*PI()*{f}*{Rth}*1000*{C9}*1E-9))", "°", "0.00",
         "2,02°"),
        ("I_loiV", "Dòng lỗi vào PA0 khi T1 chập (bảo vệ bằng R1)", "{Vpk_loi}/{R1}", "mA", "0.00",
         "1,7 mA (< 5 mA)"),
        ("Z_C3", "Trở kháng C3 ở 50 Hz", "1/(2*PI()*{f}*{C3}*1E-6)", "Ω", "0.0", "31,8 Ω"),
        ("tau_VMID", "Thời gian lên của VMID sau khi cấp điện (τ)", "{R5}*{R6}/({R5}+{R6})*1000*{C3}*1E-6", "s",
         "0.00", "0,5 s"),
    ]),
    ("Kênh dòng", [
        ("I_CT", "Dòng thứ cấp CT ở dòng tải lớn nhất", "{I_tai}/{N_CT}*1000", "mA RMS", "0.00", "5 mA"),
        ("V_bd", "Áp trên burden, RMS", "{I_tai}/{N_CT}*{R3}", "V RMS", "0.000", "0,90 V"),
        ("V_bd_pk", "Áp trên burden, đỉnh", "{V_bd}*SQRT(2)", "V", "0.000", "1,27 V"),
        ("ADCI_lo", "ADC_I thấp nhất", "{V33}/2-{V_bd_pk}", "V", "0.000", "0,378 V (ngspice, tính cả lọc RC giảm biên độ ~0,05 %)"),
        ("ADCI_hi", "ADC_I cao nhất", "{V33}/2+{V_bd_pk}", "V", "0.000", "2,922 V (ngspice, như trên)"),
        ("I_cat", "Dòng tải bắt đầu bị cắt ngọn", "({V33}/2)/({R3}*SQRT(2))*{N_CT}", "A RMS", "0.0",
         "khoảng 13 A"),
        ("LSB", "1 LSB của ADC 12 bit", "{V33}/4096*1000", "mV", "0.000", "0,806 mV"),
        ("V_min", "Áp trên burden với tải nhỏ nhất", "{P_min}/{V_luoi}/{N_CT}*{R3}*1000", "mV RMS", "0.0",
         "khoảng 8 mV"),
        ("LSB_min", "Số LSB RMS với tải nhỏ nhất", "{V_min}/{LSB}", "LSB", "0.0", "khoảng 10 LSB"),
        ("fcI", "Tần số cắt lọc kênh dòng", "1/(2*PI()*({R4}*1000+{R3})*{C9}*1E-9)", "Hz", "0", "1,56 kHz"),
        ("phI", "Pha lọc kênh dòng ở 50 Hz", "DEGREES(ATAN(2*PI()*{f}*({R4}*1000+{R3})*{C9}*1E-9))", "°", "0.00",
         "1,83°"),
        ("dph", "Lệch pha 2 bộ lọc (tính tay)", "{phV}-{phI}", "°", "0.00",
         "0,19° tính tay; 0,34° mô phỏng (tính thêm C3)"),
        ("I_loiI", "Dòng lỗi vào PA1 khi kẹp nhầm dây lớn (bảo vệ bằng R4)",
         "({V33}/2+{I_qt}/{N_CT}*SQRT(2)*{R3}-({V33}+{Vd_kep}))/{R4}", "mA", "0.00", "khoảng 1,04 mA (< 5 mA)"),
        ("P_R3", "Công suất trên R3 ở dòng tải lớn nhất", "({I_tai}/{N_CT})*({I_tai}/{N_CT})*{R3}*1000", "mW",
         "0.0", "4,5 mW"),
        ("P_R3qt", "Công suất trên R3 khi kẹp nhầm dây lớn", "({I_qt}/{N_CT})*({I_qt}/{N_CT})*{R3}", "W", "0.00",
         "0,45 W (< 1/2 W)"),
    ]),
    ("Nguồn", [
        ("gon", "Gợn trên C1 = I / (2·f·C)", "{I_max}/(2*{f}*{C1}*1E-6)", "V", "0.000", "0,45 V"),
        ("Vin_min", "Vin 7805 thấp nhất (lưới −10 %)", "{Vsec2_thap}*SQRT(2)-2*{Vd}-{gon}", "V", "0.00",
         "khoảng 9,3 V (≥ 7 V)"),
        ("t_giu", "Thời gian giữ nguồn khi mất điện", "{k_tu}*{C1}*1E-6*({Vin_min}-{Vin_min7805})/{I_max}*1000",
         "ms", "0.0", "docs/00 ghi ≥ 44 ms (lấy ΔV 2,5 V); mô phỏng 54–60 ms; sẽ đo thật"),
        ("P_dh", "Công suất L7805, ca điển hình",
         "({Vsec2_dh}*SQRT(2)-2*{Vd}-{I_dh}/(2*{f}*{C1}*1E-6)/2-5)*{I_dh}", "W", "0.000", "0,40 W"),
        ("P_xn", "Công suất L7805, ca xấu nhất",
         "({Vsec2_xn}*SQRT(2)-2*{Vd}-{I_max}/(2*{f}*{C1}*1E-6)/2-5)*{I_max}", "W", "0.000", "1,075 W"),
        ("Tj_tan", "Tj L7805 có tản, ca xấu nhất (tính tay)", "{Ta}+{P_xn}*({th_JC}+{th_CS}+{th_SA})", "°C", "0.0",
         "83,7 °C (KiTherm khoảng 69 °C)"),
        ("Tj_kotan", "Tj L7805 không tản, ca xấu nhất", "{Ta}+{P_xn}*{th_JA}", "°C", "0.0",
         "98,8 °C (KiTherm 98 °C)"),
    ]),
    ("Nút", [
        ("tau_nut", "Hằng số thời gian chống dội τ = R_PU × C7", "{R_PU}*1000*{C7}*1E-9*1000", "ms", "0.0",
         "khoảng 4 ms"),
    ]),
]


def est_height(texts_widths, line_h=13.2):
    """Ước chiều cao hàng theo số dòng cần để hiện hết chữ trong các cột có ngắt dòng.
    Arial 10 trong Excel cao 13,2 pt/dòng; ước ~1 ký tự mỗi đơn vị độ rộng cột (Excel AutoFit kiểm ngày 6/12)."""
    lines = 1
    for text, width in texts_widths:
        if not text:
            continue
        per_line = max(1.0, width * 1.0)
        n = sum(max(1, math.ceil(len(part) / per_line)) for part in str(text).split("\n"))
        lines = max(lines, n)
    return min(409, lines * line_h + 4)


def build_linhkien(wb):
    ws = wb.active
    ws.title = "LinhKien"
    ws["A1"] = "Vì sao dùng từng linh kiện và vì sao chọn giá trị đó – mạch NILM (thiết kế ngày 6/12/2026)"
    ws["A1"].font = F_TITLE
    ws["A2"] = ("Nguồn: schematic (hardware/NILM_Board/scripts/gen_sch.py), docs/00 mục B4.3, B7, BOM, kết quả mô "
                "phỏng ngspice, Proteus, KiTherm. Mức tin cậy: Chắc chắn / Có khả năng cao / Ước đoán. Các phép tính có "
                "ở sheet TinhToan; linh kiện cố ý không dùng ở sheet KhongDung.")
    ws["A2"].font = F_NOTE
    ws["A2"].alignment = WRAP
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(HEAD))
    ws.row_dimensions[2].height = 27
    for c, (h, w) in enumerate(zip(HEAD, WIDTH), 1):
        cell = ws.cell(row=4, column=c, value=h)
        cell.font, cell.fill, cell.alignment, cell.border = F_BOLD, FILL_HEAD, CENTER, BOX
        ws.column_dimensions[cell.column_letter].width = w
    r, stt = 5, 0
    for title, hv, rows in SECTIONS:
        ws.cell(row=r, column=1, value=title).font = F_BOLD
        for c in range(1, len(HEAD) + 1):
            ws.cell(row=r, column=c).fill = FILL_SEC
            ws.cell(row=r, column=c).border = BOX
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=len(HEAD))
        r += 1
        for row in rows:
            stt += 1
            vals = [stt, *row]
            for c, v in enumerate(vals, 1):
                cell = ws.cell(row=r, column=c, value=v)
                cell.font, cell.border = F_BASE, BOX
                cell.alignment = CENTER if c in (1, 9) else WRAP
            if hv and row[0] in ("J1", "F1", "F1 (đế)", "RV1", "T2"):
                ws.cell(row=r, column=2).fill = FILL_HV
            if row[0] == "T1":
                ws.cell(row=r, column=2).fill = FILL_HV
            ws.cell(row=r, column=2).font = F_BOLD
            ws.row_dimensions[r].height = est_height([(v, WIDTH[c - 1]) for c, v in enumerate(vals, 1)])
            r += 1
    ws.freeze_panes = "C5"
    ws.auto_filter.ref = f"A4:{ws.cell(row=r - 1, column=len(HEAD)).coordinate}"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "4:4"
    return stt


def build_khongdung(wb):
    ws = wb.create_sheet("KhongDung")
    ws["A1"] = "Linh kiện cố ý KHÔNG dùng và lý do"
    ws["A1"].font = F_TITLE
    head, width = ["STT", "Linh kiện / cách làm", "Liên quan tới", "Vì sao không dùng", "Mức tin cậy"], [5, 30, 20, 90, 16]
    for c, (h, w) in enumerate(zip(head, width), 1):
        cell = ws.cell(row=3, column=c, value=h)
        cell.font, cell.fill, cell.alignment, cell.border = F_BOLD, FILL_HEAD, CENTER, BOX
        ws.column_dimensions[cell.column_letter].width = w
    for i, row in enumerate(NOT_USED, 1):
        vals = [i, *row]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(row=3 + i, column=c, value=v)
            cell.font, cell.border = F_BASE, BOX
            cell.alignment = CENTER if c in (1, 5) else WRAP
        ws.row_dimensions[3 + i].height = est_height([(v, width[c - 1]) for c, v in enumerate(vals, 1)])
    ws.freeze_panes = "A4"


def build_tinhtoan(wb):
    ws = wb.create_sheet("TinhToan")
    ws["A1"] = "Các phép tính dẫn tới giá trị linh kiện"
    ws["A1"].font = F_TITLE
    ws["A2"] = ("Cách dùng: ô chữ XANH DƯƠNG ở cột D là số nhập, sửa được (ví dụ đổi R1 thành 220 hoặc tỉ số CT thành "
                "1800). Ô chữ đen là công thức, Excel tự tính lại. Số có ghi [Ước đoán] cần thay bằng số đo thật. "
                "Cột F ghi số trong tài liệu hoặc mô phỏng để đối chiếu.")
    ws["A2"].font = F_NOTE
    ws["A2"].alignment = WRAP
    ws.merge_cells("A2:F2")
    ws.row_dimensions[2].height = 40
    head, width = ["Nhóm", "Ký hiệu", "Đại lượng", "Giá trị", "Đơn vị", "Ghi chú / số để đối chiếu"], [12, 12, 52, 12, 10, 52]
    for c, w in enumerate(width, 1):
        ws.column_dimensions[ws.cell(row=1, column=c).column_letter].width = w

    names = {}   # ký hiệu -> (địa chỉ ô tuyệt đối, giá trị Python)

    def header(r, text):
        ws.cell(row=r, column=1, value=text).font = F_BOLD
        for c in range(1, 7):
            ws.cell(row=r, column=c).fill = FILL_SEC
            ws.cell(row=r, column=c).border = BOX
        return r + 1

    def table_head(r):
        for c, h in enumerate(head, 1):
            cell = ws.cell(row=r, column=c, value=h)
            cell.font, cell.fill, cell.alignment, cell.border = F_BOLD, FILL_HEAD, CENTER, BOX
        return r + 1

    r = 4
    ws.cell(row=r, column=1, value="1. Số nhập").font = F_TITLE
    r = table_head(r + 1)
    for group, rows in INPUTS:
        r = header(r, group)
        for key, label, val, unit, note, fmt in rows:
            vals = [group, key, label, val, unit, note]
            for c, v in enumerate(vals, 1):
                cell = ws.cell(row=r, column=c, value=v)
                cell.font, cell.border, cell.alignment = F_BASE, BOX, WRAP
            ws.cell(row=r, column=4).font = F_INPUT
            ws.cell(row=r, column=4).number_format = fmt
            names[key] = (f"$D${r}", float(val))
            r += 1

    funcs = {"SQRT": math.sqrt, "PI": lambda: math.pi, "ATAN": math.atan, "DEGREES": math.degrees}
    results = []
    r += 1
    ws.cell(row=r, column=1, value="2. Kết quả (công thức)").font = F_TITLE
    r = table_head(r + 1)
    for group, rows in CALCS:
        r = header(r, group)
        for key, label, expr, unit, fmt, ref in rows:
            used = re.findall(r"\{(\w+)\}", expr)
            missing = [u for u in used if u not in names]
            if missing:
                raise KeyError(f"{key}: chưa có ô {missing}")
            excel = "=" + re.sub(r"\{(\w+)\}", lambda m: names[m.group(1)][0], expr)
            py = re.sub(r"\{(\w+)\}", lambda m: repr(names[m.group(1)][1]), expr).replace("E-", "e-")
            value = eval(py, {"__builtins__": {}}, funcs)
            vals = [group, key, label, excel, unit, ref]
            for c, v in enumerate(vals, 1):
                cell = ws.cell(row=r, column=c, value=v)
                cell.font, cell.border, cell.alignment = F_BASE, BOX, WRAP
            ws.cell(row=r, column=4).number_format = fmt
            names[key] = (f"$D${r}", value)
            results.append((key, label, value, unit, ref))
            r += 1
    ws.freeze_panes = "A4"
    return results


def main():
    wb = Workbook()
    n = build_linhkien(wb)
    build_khongdung(wb)
    results = build_tinhtoan(wb)
    for ws in wb.worksheets:  # in ra giấy A4, vừa 1 trang ngang
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        if ws.title != "LinhKien":
            ws.page_setup.orientation = "portrait" if ws.title == "TinhToan" else "landscape"
    wb.calculation.fullCalcOnLoad = True
    wb.save(OUT)
    print(f"Đã ghi {OUT} ({n} dòng linh kiện, {len(NOT_USED)} mục không dùng, {len(results)} phép tính)")
    for key, label, value, unit, ref in results:
        print(f"  {key:10s} {value:12.4f} {unit:7s} | tài liệu: {ref}")


if __name__ == "__main__":
    main()
