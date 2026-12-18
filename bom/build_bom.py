"""Tạo bom/BOM_NILM.xlsx cho dự án NILM.

Giá, tồn kho, MOQ và bội số lấy từ trang tìm kiếm Thegioiic ngày 4/12/2026 (đế pin BT1 và tụ C9/C10 tra ngày 5/12).
Sửa số lượng mua (cột G) hoặc đơn giá (cột I) ngay trong Excel; mọi tổng là công thức.
Chạy lại:  py -3.11 bom\\build_bom.py   (Python 3.11 có openpyxl; bản 3.13 mặc định thì không)
Chạy thử ra file khác:  py -3.11 bom\\build_bom.py --out <đường dẫn>.xlsx

Muốn đổi linh kiện thì sửa ở đây rồi chạy lại, đừng sửa thẳng trong file Excel: lần chạy sau sẽ đè mất.
Lịch sử:
- 5/12/2026: J2 nối qua đầu chuyển jack (mua 1), BT1 đổi sang đế xuyên lỗ, bỏ J8, C9/C10 đổi sang tụ film 2A103J.
  Các thay đổi này lúc đầu chỉ sửa trong file Excel; ngày 6/12 mới đưa vào script.
- 6/12/2026: thêm ghi chú đo nút nhấn (SW1, SW2) và ghi chú bắt buộc lắp tản nhôm (HS1).
- 10/12/2026: J1 đổi từ domino sang ổ cắm AC hình số 8 (C8) hàn PCB; J2 đổi sang jack PJ-307 hàn PCB (nhóm sửa
  schematic), bỏ đầu chuyển jack. Giá ổ C8 và PJ-307 chưa tra: để nền vàng, nhóm điền khi mua.
- 18/12/2026: thêm sheet Gia1Board: giá vật tư 1 board khi sản xuất nhiều (lượng dùng thật quy về đơn vị bán,
  có dây nguồn C7, không tính MOQ và vật tư tiêu hao).
"""
import argparse
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

sys.stdout.reconfigure(encoding="utf-8")
OUT = Path(__file__).with_name("BOM_NILM.xlsx")
TG = "https://www.thegioiic.com/"
DATE = "4/12/2026"

FONT = "Arial"
F_BASE = Font(name=FONT, size=10)
F_BOLD = Font(name=FONT, size=10, bold=True)
F_TITLE = Font(name=FONT, size=13, bold=True)
F_INPUT = Font(name=FONT, size=10, color="0000FF")
F_LINK = Font(name=FONT, size=10, color="0563C1", underline="single")
F_XSHEET = Font(name=FONT, size=10, color="008000")
FILL_HEAD = PatternFill("solid", fgColor="D9E1F2")
FILL_EST = PatternFill("solid", fgColor="FFFF00")
FILL_TOTAL = PatternFill("solid", fgColor="F2F2F2")
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
NUM = '#,##0;-#,##0;"-"'
WRAP = Alignment(wrap_text=True, vertical="top")

HEAD = ["STT", "Ký hiệu", "Tên hàng (theo nơi bán)", "Thông số / vai trò", "Footprint KiCad",
        "SL/bộ", "SL mua", "MOQ / bội số", "Đơn giá (đ)", "Thành tiền mua (đ)", "Chi phí/bộ (đ)",
        f"Tồn kho {DATE}", "Nơi mua", "Link", "Từ khóa tìm ở ICDayRoi", "Ghi chú"]
WIDTH = [5, 12, 44, 30, 30, 7, 8, 11, 11, 14, 13, 11, 11, 36, 24, 46]

# (ký hiệu, tên, thông số, footprint, SL/bộ, SL mua, moq, bội số, đơn giá, tồn kho, nơi mua, slug, từ khóa ICDayRoi, ghi chú, ước đoán?)
MAIN = [
    ("U2", "Mạch STM32F103C8T6 Micro USB Hàn Chân Sẵn (Blue Pill)", "72 MHz, flash 64 KB, RAM 20 KB",
     "NILM:BluePill_Socket_2x20_P2.54mm_W15.24mm", 1, 1, 1, 1, 60192, 505, "Thegioiic",
     "mach-stm32f103c8t6-micro-usb-han-chan-san", "blue pill stm32f103c8t6",
     "Cắm lên đế hàng rào cái. Bản chưa hàn chân 54.720 đ", False),
    ("Đế U2", "Hàng Rào Cái Đơn 2.54mm 40 Chân 1 Hàng Cao 11.8mm Xuyên Lỗ", "Đế cắm Blue Pill",
     "(trong footprint U2)", 2, 2, 1, 1, 2622, 1195, "Thegioiic",
     "hang-rao-cai-don-2-54mm-40-chan-1-hang-cao-11-8mm-xuyen-lo", "header cái 1x40 2.54",
     "Cắt mỗi thanh lấy 1 đoạn 20 chân (đường cắt làm hỏng 1 chân)", False),
    ("T1, T2", "Biến Áp Vào 220VAC Ra 9VAC 200mA", "9 V × 200 mA = 1,8 VA, chân hàn PCB, thân 30 x 35 x 32 mm",
     "NILM:Transformer_EI35_2x5_P5.0mm_R21mm", 2, 2, 1, 1, 58140, 14, "Thegioiic",
     "bien-a-p-vao-220vac-ra-9vac-200ma", "biến áp 9V 200mA",
     "T1 chỉ đo áp, T2 cấp nguồn. Theo ảnh shop: hàng 3 chân (cuộn đỏ) là 220 V, hàng 5 chân là 9 V, 2 hàng cách "
     "21 mm. ĐO trước khi ủi: khoảng cách 2 hàng, vị trí 3 chân hàng 220 V, điện trở 2 cuộn (cuộn 220 V lớn hơn "
     "nhiều), chân giữa hàng 220 V có thông với cuộn dây không (README mạch, mục 10)", False),
    ("CT1 (J2)", "SCT-013-000 Cảm Biến Dòng AC 100A", "100 A : 50 mA (shop ghi 1:1800)",
     "(cắm thẳng vào jack J2)", 1, 1, 1, 1, 135660, 47, "Thegioiic",
     "sct-013-000-cam-bien-dong-ac-100a", "SCT-013-000",
     "Giữ nguyên jack 3,5 mm, cắm thẳng vào J2 (PJ-307): đầu mũi (tip) → CT_P, thân (sleeve) → VMID_I", False),
    ("DS1 (J7)", "LCD OLED SSD1306 0.96inch 128x64 Chữ Trắng 4 Chân Giao Tiếp IIC", "I2C, 3,3–5 V",
     "(dây dupont vào J7)", 1, 1, 1, 1, 57000, 38, "Thegioiic",
     "lcd-oled-ssd1306-0-96inch-128x64-chu-trang-4-chan-giao-tiep-iic", "oled 0.96 i2c",
     "Kiểm thứ tự chân module (GND VCC SCL SDA) trước khi nối", False),
    ("U1", "L7805CV IC Ổn Áp 5V 1.5A", "TO-220", "NILM:TO-220-3_Vertical", 1, 2, 1, 1, 7814, 659,
     "Thegioiic", "l7805cv-ic-on-ap-5v-1-5a", "L7805CV", "Mua dư 1 con", False),
    ("HS1", "Nhôm Tản Nhiệt TO-220 20x15x10 Màu Bạc", "Kẹp vào U1", "(cơ khí)", 1, 1, 1, 1, 1710, 122,
     "Thegioiic", "nhom-tan-nhiet-to-220-20x15x10-mau-bac", "tản nhiệt TO-220",
     "BẮT BUỘC lắp. Mô phỏng nhiệt KiTherm 6/12/2026, trường hợp xấu nhất: không tản thì U1 khoảng 98 °C, "
     "có tản khoảng 69 °C (docs/00 mục B7.4)", False),
    ("D1–D4", "1N4007 Diode Chỉnh Lưu 1A 1KV DO-204AL", "Cầu chỉnh lưu", "NILM:D_DO-41_P10.16mm",
     4, 20, 20, 10, 342, 13645, "Thegioiic", "1n4007-diode-chinh-luu-1a-1kv-do-204al", "1N4007",
     "MOQ 20", False),
    ("D5–D8", "1N4148 Diode Chỉnh Lưu 0.15A 75V DO-35",
     "Bảo vệ phụ chân ADC: chia dòng lỗi với diode trong chip. Bảo vệ chính là R1, R4 nối tiếp",
     "NILM:D_DO-35_P7.62mm", 4, 20, 20, 10, 342, 1680, "Thegioiic",
     "1n4148-diode-chinh-luu-0-15a-75v-do-35", "1N4148", "MOQ 20", False),
    ("C1", "Tụ Hóa 2200uF 25V 13x21mm Xuyên Lỗ", "Lọc sau cầu", "NILM:CP_Radial_D13.0mm_P5.00mm",
     1, 2, 1, 1, 3420, 2647, "Thegioiic", "tu-hoa-2200uf-25v-13x21mm-xuyen-lo", "tụ hóa 2200uF 25V",
     "Mua dư 1", False),
    ("C2, C3, C4", "Tụ hóa 100uF 25V 5x12mm Xuyên Lỗ", "C2 ra 5 V; C3 VMID_V; C4 VMID_I",
     "NILM:CP_Radial_D5.0mm_P2.50mm", 3, 10, 10, 5, 684, 11373, "Thegioiic",
     "tu-hoa-100uf-25v-5x12mm-xuyen-lo", "tụ hóa 100uF 25V", "MOQ 10", False),
    ("C5–C8", "Tụ Gốm Tròn 100nF (0.1uF) 50V", "C5 vào 7805, C6 ra 7805, C7/C8 chống dội nút",
     "NILM:C_Disc_P5.00mm", 4, 20, 20, 10, 144, 24745, "Thegioiic", "tu-gom-tron-100nf-0-1uf-50v",
     "tụ gốm 104 50V", "MOQ 20. Dùng 100 nF thay 330 nF ở ngõ vào 7805 (xem docs/00 mục 0.1)", False),
    ("C9, C10", "Tụ Kẹo Xanh 10nF 100VDC 2A103J-CL11",
     "C9 = C_V lọc kênh áp; C10 = C_I lọc kênh dòng. Film polyester ±5 %, ít trôi theo nhiệt",
     "NILM:C_Disc_P5.00mm", 2, 20, 20, 10, 399, 260, "Thegioiic", "tu-keo-xanh-10nf-100vdc-2a103j-cl11",
     "tụ mylar 103 2A103J",
     "MOQ 20. Chân cách 4 mm: nắn ra 5 mm cho vừa footprint. Thay tụ gốm multilayer (chưa rõ điện môi, "
     "lệch ±10–20 %) để 2 kênh lệch pha ít (5/12/2026)", False),
    ("R1", "Điện Trở 180 KOhm 1/4W 1% 5 Vòng Màu", "Phân áp kênh áp", "NILM:R_Axial_P10.16mm",
     1, 50, 50, 50, 76, 4250, "Thegioiic", "dien-tro-180-kohm-1-4w-1-5-vong-mau", "điện trở 180K 1%",
     "MOQ 50", False),
    ("R2", "Điện Trở 12 KOhm 1/4W 1% 5 Vòng Màu", "Phân áp kênh áp", "NILM:R_Axial_P10.16mm",
     1, 50, 50, 50, 64, 4650, "Thegioiic", "dien-tro-12-kohm-1-4w-1-5-vong-mau", "điện trở 12K 1%",
     "MOQ 50", False),
    ("R4–R8", "Điện Trở 10 KOhm 1/4W 1% 5 Vòng Màu", "R4 lọc kênh dòng; R5–R8 tạo VMID",
     "NILM:R_Axial_P10.16mm", 5, 50, 50, 50, 64, 25100, "Thegioiic",
     "dien-tro-10-kohm-1-4w-1-5-vong-mau", "điện trở 10K 1%", "MOQ 50", False),
    ("R3", "Điện Trở 180 Ohm 1/2W 1% 5 Vòng Màu", "Burden biến dòng", "NILM:R_Axial_P12.70mm",
     1, 20, 20, 10, 308, 50, "Thegioiic", "dien-tro-180-ohm-1-2w-1-5-vong-mau", "điện trở 180R 1/2W 1%",
     "MOQ 20; tồn kho chỉ 50", False),
    ("F1", "Cầu Chì Ống Thủy Tinh 0.2A 5x20mm Tốc Độ F", "Bảo vệ sơ cấp", "(lắp trong đế F1)",
     1, 10, 10, 5, 570, 411, "Thegioiic", "cau-chi-ong-thuy-tinh-0-2a-5x20mm-toc-do-f",
     "cầu chì 0.2A 5x20", "MOQ 10", False),
    ("F1 (đế)", "BLX-B Đế Cầu Chì 5x20mm Hàn PCB", "250 VAC 6 A, có nắp",
     "NILM:Fuseholder_5x20_BLX-B_P22.6mm", 1, 1, 1, 1, 2850, 1059, "Thegioiic",
     "blx-b-de-cau-chi-5x20mm-han-pcb", "đế cầu chì 5x20 hàn PCB",
     "ĐO khoảng cách chân trước khi ủi. Thay thế: PTF-77B (22 mm) 2.964 đ", False),
    ("RV1", "Tụ Chống Sét Varistor 07D471K 470V", "Chống xung (tùy chọn)", "NILM:MOV_Disc_D9mm_P5.00mm",
     1, 1, 1, 1, 1140, 4000, "Thegioiic", "tu-chong-set-varistor-07d471k-470v", "varistor 07D471K",
     "Tùy chọn", False),
    ("J1", "Ổ cắm AC hình số 8 (C8) hàn PCB 90 độ", "Vào 220 V; cắm dây nguồn C7 (sheet DungCu)",
     "NILM:IEC_C8_Inlet_RightAngle_P12.2mm", 1, 2, 1, 1, 5000, None, "Thegioiic", "",
     "ổ cắm AC số 8 hàn PCB",
     "Giá ước tính, chưa có link: điền khi mua. Chân cách 12,2 mm (tâm). ĐO trước khi ủi: khoảng cách mặt bích → "
     "hàng chân và chiều sâu thân (bản vẽ shop không ghi). Mua dư 1", True),
    ("J2", "PJ-307 Cổng Audio 3.5mm 3 Cực 5 Chân Hàn PCB Màu Đen", "Jack biến dòng CT (mép trên mạch), mã IC3234",
     "Connector_Audio:PJ-307", 1, 2, 1, 1, 3000, None, "Thegioiic", "", "jack 3.5mm PJ-307",
     "Giá ước tính, chưa có link: điền khi mua. ĐO trước khi ủi: chưa cắm phích thì T–TN và R–RN thông; lỗ chốt "
     "nhựa Ø0,76 mm nhỏ hơn luật khoan 0,8 mm (5 lỗi DRC), khoan theo chốt thật. Mua dư 1", True),
    ("J3", "KF301-2-V Domino 2 Chân Thẳng 5.08mm 300V 10A Hàn PCB", "J3 ra 220 V cho PZEM",
     "NILM:TerminalBlock_KF301-2P_P5.08mm", 1, 1, 1, 1,
     1710, 1014, "Thegioiic", "kf301-2-v-domino-2-chan-thang-5-08mm-300v-10a-han-pcb", "domino KF301 2P",
     "", False),
    ("SW1, SW2", "Nút Nhấn 6x6mm Cao 6mm 4 Chân Xuyên Lỗ", "Nút Học, nút Chọn", "NILM:SW_PUSH_6mm",
     2, 20, 20, 10, 456, 9004, "Thegioiic", "nut-nhan-6x6mm-cao-6mm-4-chan-xuyen-lo", "nút nhấn 6x6 4 chân",
     "MOQ 20. ĐO trước khi ủi: 2 chân cách 6,5 mm phải thông nhau (cùng 1 lá). Nếu nút thật thông theo "
     "cạnh 4,5 mm thì phải xoay footprint (README mạch, mục 10)", False),
    ("BT1", "Đế Pin CR2032 3V Xuyên Lỗ", "Giữ RTC (VBAT); hàn thẳng lên mạch, 24,3 x 22,1 x 8,7 mm",
     "NILM:BatteryHolder_CR2032_THT_P20.6mm", 1, 1, 1, 1, 912, 5986, "Thegioiic",
     "de-pin-cr2032-3v-xuyen-lo", "đế pin CR2032 xuyên lỗ",
     "Giá tra 5/12/2026. ĐO khoảng cách 2 chân trước khi ủi: footprint 20,6 mm, pad oval cho phép 20,0–21,2 mm",
     False),
    ("BT1 (pin)", "Pin CMOS CR2032 3V Maxell", "", "", 1, 1, 1, 1, 6400, 995, "Thegioiic",
     "pin-cmos-cr2032-3v-maxell", "pin CR2032", "", False),
    ("J5–J7", "Hàng Rào Đực Đơn 2.54mm 40 Chân 1 Hàng Cao 11.2mm Xuyên Lỗ Màu Đen",
     "J5 PZEM 4 chân, J6 UART 3, J7 OLED 4", "NILM:PinHeader_1x0n_P2.54mm", 1, 5, 5, 1, 798,
     9892, "Thegioiic", "hang-rao-duc-don-2-54mm-40-chan-1-hang-cao-11-2mm-xuyen-lo-mau-den",
     "header đực 1x40 2.54", "MOQ 5", False),
    ("(dây J5, J7)", "Dây Bus Cái-Cái 4 Tiếp Điểm 2.54mm Dài 20cm", "Nối OLED và PZEM", "", 2, 2, 1, 1,
     3064, 2996, "Thegioiic", "day-bus-cai-cai-4-tiep-diem-2-54mm-dai-20cm", "dây bus cái cái 4P", "",
     False),
    ("(dây J6)", "Dây Bus Cái-Cái 3 Tiếp Điểm 2.54mm Dài 20cm", "Nối CP2102", "", 1, 1, 1, 1, 2298, 2059,
     "Thegioiic", "day-bus-cai-cai-3-tiep-diem-2-54mm-dai-20cm", "dây bus cái cái 3P", "", False),
    ("PCB", "Tấm Đồng PCB 1 Lớp 15x20cm Dày 1.5mm", "Phíp FR-4 1 mặt", "", 1, 1, 1, 1, 21660, 207,
     "Thegioiic", "tam-dong-pcb-1-lop-15x20cm-day-1-5mm", "phíp đồng 1 mặt 15x20",
     "1 tấm cắt được 2 mạch 145 × 98 mm: 1 mạch chính + 1 dự phòng", False),
    ("H1–H4", "Trụ Đồng HEX-M3 Đực-Cái Dài 11mm", "Chân đỡ mạch", "NILM:MountingHole_3.2mm_M3",
     4, 4, 1, 1, 1596, 9865, "Thegioiic", "tru-dong-hex-m3-duc-cai-dai-11mm", "trụ đồng M3 11mm", "",
     False),
    ("(H1–H4)", "Đai Ốc M3 Inox 304", "Siết trụ đồng", "", 4, 20, 20, 10, 388, 15996, "Thegioiic",
     "dai-oc-m3-inox-304", "đai ốc M3", "MOQ 20", False),
    ("(H1–H4)", "Ốc Vít GB9074.8 M3 x 6mm 304", "Bắt trụ đồng vào hộp", "", 4, 5, 5, 5, 855, 4715,
     "Thegioiic", "oc-vit-gb9074-8-m3-x-6mm-304", "ốc vít M3 6mm", "MOQ 5", False),
    ("F1 (dự phòng)", "Cầu Chì Ống Thủy Tinh 0.25A 5x20mm Tốc Độ F", "Dùng nếu 0,2 A đứt khi cắm điện",
     "", 0, 10, 10, 5, 570, 553, "Thegioiic", "cau-chi-ong-thuy-tinh-0-25a-5x20mm-toc-do-f",
     "cầu chì 0.25A 5x20", "MOQ 10. Không tính vào chi phí/bộ", False),
    ("Vỏ", "Hộp nhựa ≥ 160 × 110 × 60 mm", "Che phần 220 V", "", 1, 1, 1, 1, 60000, None, "Mua ngoài",
     "", "hộp nhựa điện tử",
     "Giá ước tính. Thegioiic 'Hộp Nhựa 150x100x50' 36.480 đ đang hết hàng và nhỏ hơn mạch", True),
]

PZEM = [
    ("PZEM1", "PZEM-004T Mạch Đo Điện AC Giao Tiếp UART 100A", "Kèm CT 100 A; Modbus-RTU 9600",
     "(nối J3 + J5)", 1, 1, 1, 1, 340860, 20, "Thegioiic", "pzem-004t-mach-do-dien-ac-giao-tiep-uart-100a",
     "PZEM-004T v3 100A", "MUA NGAY: vừa là đồng hồ chuẩn hiệu chuẩn, vừa là PA dự phòng", False),
]

# (ký hiệu trong PA_Chinh để tham chiếu đơn giá, mô tả, SL bỏ/bộ)
SAVE_L2 = [
    ("CT1 (J2)", "SCT-013-000 (dùng CT kèm PZEM)", 1),
    ("T1, T2", "Biến áp T1 (giữ T2 cho nguồn)", 1),
    ("R1", "R1 180k", 1),
    ("R2", "R2 12k", 1),
    ("R3", "R3 180 Ω 1/2 W", 1),
    ("R4–R8", "R4–R8 10k", 5),
    ("C2, C3, C4", "C3, C4 100 µF", 2),
    ("C9, C10", "C9, C10 10 nF", 2),
    ("D5–D8", "D5–D8 1N4148", 4),
    ("J2", "J2 jack biến dòng PJ-307", 1),
]

TOOLS = [
    ("—", "Mạch Nạp Mini ST-LINK V2", "Nạp và gỡ lỗi SWD", "", 1, 1, 1, 1, 44460, 215, "Thegioiic",
     "mach-nap-mini-st-link-v2", "ST-LINK V2 mini", "Nạp khi mạch có điện: chỉ nối SWDIO, SWCLK, GND", False),
    ("—", "CP2102 Mạch Chuyển Đổi USB To TTL UART", "Thu dữ liệu; đọc PZEM từ PC", "", 1, 1, 1, 1,
     44460, 489, "Thegioiic", "cp2102-mach-chuyen-doi-usb-to-ttl-uart", "CP2102 USB TTL", "", False),
    ("—", "MB-102 Breadboard Cắm Linh Kiện 830 Lỗ", "Vòng 1 (chỉ phần hạ áp)", "", 1, 1, 1, 1, 21660, 683,
     "Thegioiic", "mb-102-breadboard-cam-linh-kien-830-lo", "breadboard 830", "", False),
    ("—", "Dây Cắm Testboard Đực-Đực Dài 20cm Màu Trắng", "Breadboard", "", 20, 20, 1, 1, 912, 1487,
     "Thegioiic", "day-cam-testboard-duc-duc-dai-20cm-mau-trang", "dây cắm đực đực", "", False),
    ("—", "Dây Cắm Testboard Đực-Cái Dài 20cm Màu Đen", "Nối CP2102, ST-LINK với breadboard", "", 10, 10,
     1, 1, 1482, 1491, "Thegioiic", "day-cam-testboard-duc-cai-dai-20cm-mau-den", "dây cắm đực cái", "",
     False),
    ("—", "Thiếc Hàn Vinasemi 1.0 Sn63 Pb37 30G", "", "", 1, 1, 1, 1, 25000, 85, "Thegioiic",
     "thiec-han-vinasemi-1-0-sn63-pb37-30g", "thiếc hàn 1.0", "", False),
    ("—", "Dây Cáp Nguồn AC 5A 220VAC Số 8 Dài 1m, C7 Nối Phích Cắm US", "Cấp 220 V: cắm đầu C7 vào J1 (ổ C8)",
     "", 1, 2, 1, 1, 10260, 641, "Thegioiic", "day-cap-nguon-ac-5a-220vac-so-8-dai-1m-c7-noi-phich-cam-us",
     "dây nguồn AC phích", "Mua 2: 1 cho mạch, 1 dự phòng", False),
    ("—", "Muối FeCl3 ăn mòn mạch in", "Ăn mòn", "", 1, 1, 1, 1, 25000, None, "Mua ngoài", "",
     "muối ăn mòn mạch in", "Thegioiic không bán. Giá ước tính", True),
    ("—", "Giấy in chuyển nhiệt (ủi mạch)", "In mực laser", "", 1, 1, 1, 1, 10000, None, "Mua ngoài", "",
     "giấy ủi mạch", "Giá ước tính", True),
    ("—", "Mũi khoan PCB 0,8 / 1,0 / 1,3 mm", "Khoan lỗ", "", 1, 1, 1, 1, 30000, None, "Mua ngoài", "",
     "mũi khoan PCB", "Giá ước tính cho 3 mũi", True),
    ("—", "Ổ cắm kéo dài 2–3 lỗ", "Làm dây đo: tách dây L luồn qua CT", "", 1, 1, 1, 1, 60000, None,
     "Mua ngoài", "", "", "Giá ước tính", True),
]


# Sheet Gia1Board: món không dùng trọn đơn vị bán. ký hiệu -> (đơn vị bán, lượng dùng/board, cách tính)
BOARD_UNIT = {
    "Đế U2": ("thanh 40 chân", 2,
              "Cần 2 đoạn 20 chân. Hàng rào cái mất 1 chân ở chỗ cắt nên 1 thanh 40 chân chỉ lấy được 1 đoạn 20"),
    "J5–J7": ("thanh 40 chân", "=11/40",
              "J5 PZEM 4 + J6 UART 3 + J7 OLED 4 = 11 chân; hàng rào đực bẻ rời không mất chân"),
    "PCB": ("tấm 15 × 20 cm", 0.5, "Mạch 145 × 98 mm: 1 tấm cắt được 2 mạch"),
}
# Món ở sheet DungCu nhưng thiết bị nào cũng cần: (đầu tên hàng trong TOOLS, đơn vị, cách tính)
BOARD_FROM_TOOLS = [
    ("Dây Cáp Nguồn AC 5A", "sợi", "Mỗi thiết bị cần 1 sợi để cắm điện vào J1 (ổ C8)"),
]
BOARD_HEAD = ["STT", "Ký hiệu", "Tên hàng", "Đơn vị bán", "Đơn giá theo đơn vị bán (đ)", "Lượng dùng/board",
              "Giá/board (đ)", "Cách tính"]
BOARD_WIDTH = [5, 12, 44, 14, 14, 11, 13, 62]


def sheet_board(wb, m_first, m_tot, t_first):
    """Giá vật tư 1 board khi sản xuất nhiều. Trả về (sheet, dòng tổng)."""
    ws = wb.create_sheet("Gia1Board")
    setup(ws, BOARD_WIDTH)
    ws["A1"] = "Giá vật tư 1 board khi sản xuất nhiều"
    ws["A1"].font = F_TITLE
    ws["A2"] = (f"Lượng dùng thật trên 1 board, quy về đơn vị bán của cửa hàng. Không tính số lượng mua tối thiểu "
                f"(MOQ) dư ra, vật tư tiêu hao (thiếc, FeCl3, giấy ủi) và dụng cụ. Đơn giá lẻ Thegioiic tra ngày "
                f"{DATE}, lấy từ sheet PA_Chinh và DungCu; chưa tính giá sỉ.")
    ws["A2"].font = F_BASE
    header_row(ws, 4, BOARD_HEAD)
    rows = []  # (ký hiệu, tên, đơn vị, công thức giá, lượng, cách tính, ước đoán?)
    for i, it in enumerate(MAIN):
        ref, name, qty, est = it[0], it[1], it[4], it[14]
        if qty == 0:
            continue
        r_src = m_first + i
        unit, use, how = BOARD_UNIT.get(ref, ("cái", f"=PA_Chinh!F{r_src}", "SL/bộ ở sheet PA_Chinh"))
        rows.append((ref, name, unit, f"=PA_Chinh!I{r_src}", use, how, est))
    for prefix, unit, how in BOARD_FROM_TOOLS:
        i = next(k for k, t in enumerate(TOOLS) if t[1].startswith(prefix))
        rows.append((TOOLS[i][0], TOOLS[i][1], unit, f"=DungCu!I{t_first + i}", 1, how, TOOLS[i][14]))
    r = 5
    for n, (ref, name, unit, price, use, how, est) in enumerate(rows, 1):
        vals = [n, ref, name, unit, price, use, f"=E{r}*F{r}", how]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(row=r, column=c, value=v)
            cell.font = F_BASE
            cell.border = BORDER
            cell.alignment = WRAP
        ws.cell(row=r, column=5).font = F_XSHEET
        ws.cell(row=r, column=5).number_format = NUM
        use_cell = ws.cell(row=r, column=6)
        use_cell.number_format = "General"
        use_cell.font = F_XSHEET if isinstance(use, str) and "!" in use else F_INPUT
        ws.cell(row=r, column=7).number_format = NUM
        if est:
            ws.cell(row=r, column=5).fill = FILL_EST
        r += 1
    first, last = 5, r - 1
    tot = r
    ws.cell(row=tot, column=3, value="TỔNG GIÁ VẬT TƯ 1 BOARD").font = F_BOLD
    t = ws.cell(row=tot, column=7, value=f"=SUM(G{first}:G{last})")
    t.font = F_BOLD
    t.number_format = NUM
    for c in range(1, 9):
        ws.cell(row=tot, column=c).fill = FILL_TOTAL
        ws.cell(row=tot, column=c).border = BORDER
    extra = [
        ("Chi phí/bộ ở sheet PA_Chinh (dùng trọn đơn vị bán, chưa có dây C7)", f"=PA_Chinh!K{m_tot}"),
        ("Chênh lệch so với PA_Chinh", f"=G{tot}-G{tot + 2}"),
        ("Đánh giá NFR8 (≤ 700.000 đ)", f'=IF(G{tot}<=700000,"Đạt","Vượt")'),
    ]
    for k, (label, formula) in enumerate(extra, 2):
        ws.cell(row=tot + k, column=3, value=label).font = F_BASE
        c = ws.cell(row=tot + k, column=7, value=formula)
        c.number_format = NUM
        c.font = F_XSHEET if "!" in formula else F_BASE
    ws.cell(row=tot + 6, column=3, value=(
        "Chữ xanh dương: số nhập tay (lượng dùng của món không dùng trọn đơn vị bán). Chữ xanh lá: lấy từ sheet khác. "
        "Ô nền vàng: giá ước tính [Ước đoán].")).font = F_BASE
    ws.freeze_panes = "D5"
    return ws, tot


def setup(ws, widths):
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def header_row(ws, row, cols):
    for c, h in enumerate(cols, 1):
        cell = ws.cell(row=row, column=c, value=h)
        cell.font = F_BOLD
        cell.fill = FILL_HEAD
        cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        cell.border = BORDER
    ws.row_dimensions[row].height = 30


def item_rows(ws, start, items):
    """Ghi các dòng hàng theo bố cục A..P; trả về (dòng đầu, dòng cuối)."""
    r = start
    for n, it in enumerate(items, 1):
        ref, name, spec, fp, qty, buy, moq, mult, price, stock, shop, slug, kw, note, est = it
        vals = [n, ref, name, spec, fp, qty, buy, f"{moq} / {mult}", price, f"=G{r}*I{r}", f"=F{r}*I{r}",
                stock if stock is not None else "—", shop, TG + slug if slug else "", kw, note]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(row=r, column=c, value=v)
            cell.font = F_BASE
            cell.border = BORDER
            cell.alignment = WRAP
        for c in (9, 10, 11):
            ws.cell(row=r, column=c).number_format = NUM
        ws.cell(row=r, column=12).number_format = NUM
        ws.cell(row=r, column=7).font = F_INPUT
        ws.cell(row=r, column=9).font = F_INPUT
        if slug:
            link = ws.cell(row=r, column=14)
            link.hyperlink = TG + slug
            link.font = F_LINK
        if est:
            ws.cell(row=r, column=9).fill = FILL_EST
            ws.cell(row=r, column=9).comment = Comment("Giá ước tính [Ước đoán], chưa tra ở cửa hàng.", "BOM")
        r += 1
    return start, r - 1


def total_row(ws, r, first, last, label):
    ws.cell(row=r, column=3, value=label).font = F_BOLD
    for c in (10, 11):
        col = get_column_letter(c)
        cell = ws.cell(row=r, column=c, value=f"=SUM({col}{first}:{col}{last})")
        cell.font = F_BOLD
        cell.number_format = NUM
    for c in range(1, 17):
        ws.cell(row=r, column=c).fill = FILL_TOTAL
        ws.cell(row=r, column=c).border = BORDER
    return r


def sheet_items(wb, title, heading, items, note):
    ws = wb.create_sheet(title)
    setup(ws, WIDTH)
    ws["A1"] = heading
    ws["A1"].font = F_TITLE
    ws["A2"] = note
    ws["A2"].font = F_BASE
    header_row(ws, 4, HEAD)
    first, last = item_rows(ws, 5, items)
    tot = total_row(ws, last + 1, first, last, "TỔNG")
    ws.freeze_panes = "D5"
    return ws, first, last, tot


def main():
    ap = argparse.ArgumentParser(description="Tạo file BOM Excel cho dự án NILM")
    ap.add_argument("--out", type=Path, default=OUT, help=f"file ra (mặc định {OUT})")
    out = ap.parse_args().out
    wb = Workbook()
    guide = wb.active
    guide.title = "HuongDan"

    ws_main, m_first, m_last, m_tot = sheet_items(
        wb, "PA_Chinh", "BOM – Phương án chính (mạch đo tự thiết kế)", MAIN,
        f"Giá Thegioiic tra ngày {DATE}. Shop dự phòng: ICDayRoi (tìm theo cột O). Ký hiệu khớp schematic KiCad.")
    ws_pz, p_first, p_last, p_tot = sheet_items(
        wb, "PA_DuPhong", "BOM – Phương án dự phòng (PZEM-004T v3)", PZEM,
        "PZEM mua ngay ở cả hai phương án. Phần dưới tính chi phí/bộ nếu chỉ dùng PZEM (mức 2).")
    ws_tool, t_first, t_last, t_tot = sheet_items(
        wb, "DungCu", "Dụng cụ và vật tư phát triển (không tính vào chi phí/bộ)", TOOLS,
        "Mua 1 lần cho cả nhóm. Dòng nền vàng ở cột đơn giá là giá ước tính.")

    # Tra đơn giá trong PA_Chinh theo ký hiệu.
    ref_row = {MAIN[i][0]: m_first + i for i in range(len(MAIN))}

    # PA_DuPhong: bảng linh kiện bỏ được ở mức 2.
    r = p_tot + 2
    ws_pz.cell(row=r, column=3, value="Linh kiện PA chính bỏ được khi chỉ dùng PZEM (mức 2)").font = F_BOLD
    r += 1
    header_row(ws_pz, r, ["STT", "Tham chiếu", "Linh kiện bỏ", "", "", "SL bỏ/bộ", "", "", "Đơn giá (đ)",
                          "", "Tiết kiệm/bộ (đ)"])
    r += 1
    s_first = r
    for n, (ref, desc, q) in enumerate(SAVE_L2, 1):
        ws_pz.cell(row=r, column=1, value=n)
        ws_pz.cell(row=r, column=2, value=ref)
        ws_pz.cell(row=r, column=3, value=desc)
        ws_pz.cell(row=r, column=6, value=q).font = F_INPUT
        pc = ws_pz.cell(row=r, column=9, value=f"=PA_Chinh!I{ref_row[ref]}")
        pc.font = F_XSHEET
        pc.number_format = NUM
        sc = ws_pz.cell(row=r, column=11, value=f"=F{r}*I{r}")
        sc.number_format = NUM
        for c in range(1, 12):
            cell = ws_pz.cell(row=r, column=c)
            cell.border = BORDER
            if c not in (6, 9):
                cell.font = F_BASE
        r += 1
    s_last = r - 1
    ws_pz.cell(row=r, column=3, value="Tổng tiết kiệm/bộ").font = F_BOLD
    sv = ws_pz.cell(row=r, column=11, value=f"=SUM(K{s_first}:K{s_last})")
    sv.font = F_BOLD
    sv.number_format = NUM
    save_tot = r
    r += 2
    ws_pz.cell(row=r, column=3, value="Chi phí vật tư 1 bộ ở mức 2 (chỉ PZEM)").font = F_BOLD
    l2 = ws_pz.cell(row=r, column=11, value=f"=PA_Chinh!K{m_tot}-K{save_tot}+K{p_tot}")
    l2.font = F_BOLD
    l2.number_format = NUM
    l2_row = r

    ws_board, b_tot = sheet_board(wb, m_first, m_tot, t_first)

    # Tổng hợp.
    ws = wb.create_sheet("TongHop")
    setup(ws, [4, 52, 18, 50])
    ws["B1"] = "Tổng hợp chi phí – dự án NILM"
    ws["B1"].font = F_TITLE
    rows = [
        ("Tiền mua PA chính (theo MOQ, có hàng dự phòng)", f"=PA_Chinh!J{m_tot}", "Sheet PA_Chinh, cột J"),
        ("Tiền mua PZEM (PA dự phòng, mua ngay)", f"=PA_DuPhong!J{p_tot}", "Sheet PA_DuPhong"),
        ("Dụng cụ và vật tư phát triển", f"=DungCu!J{t_tot}", "Sheet DungCu"),
        ("TỔNG ĐƠN HÀNG", "=SUM(C3:C5)", ""),
        (None, None, None),
        ("Trong đó mua ở Thegioiic",
         '=SUMIF(PA_Chinh!M:M,"Thegioiic",PA_Chinh!J:J)+SUMIF(PA_DuPhong!M:M,"Thegioiic",PA_DuPhong!J:J)'
         '+SUMIF(DungCu!M:M,"Thegioiic",DungCu!J:J)', "Đặt 1 đơn"),
        ("Mua ngoài (giá ước tính)", "=C6-C8", "Hộp, FeCl3, giấy ủi, mũi khoan, ổ cắm"),
        (None, None, None),
        ("Chi phí vật tư 1 bộ PA chính (không tính MOQ dư)", f"=PA_Chinh!K{m_tot}", "Chỉ số NFR8"),
        ("Giới hạn NFR8", 700000, "Từ docs/00, bảng NFR"),
        ("Đánh giá NFR8", '=IF(C11<=C12,"Đạt","Vượt")', ""),
        ("Chi phí vật tư 1 bộ ở mức 2 (chỉ PZEM)", f"=PA_DuPhong!K{l2_row}", "Tham khảo"),
        ("Giá vật tư 1 board khi sản xuất nhiều", f"=Gia1Board!G{b_tot}",
         "Sheet Gia1Board: lượng dùng thật, có dây C7, không tính MOQ và vật tư tiêu hao"),
    ]
    for i, (label, formula, note) in enumerate(rows, 3):
        if label is None:
            continue
        ws.cell(row=i, column=2, value=label).font = F_BOLD if label.isupper() else F_BASE
        c = ws.cell(row=i, column=3, value=formula)
        c.number_format = NUM
        c.font = F_INPUT if isinstance(formula, (int, float)) else (
            F_XSHEET if isinstance(formula, str) and "!" in formula and "SUMIF" not in formula else F_BASE)
        ws.cell(row=i, column=4, value=note).font = F_BASE
        for col in (2, 3, 4):
            ws.cell(row=i, column=col).border = BORDER
    ws["C6"].font = F_BOLD

    # Hướng dẫn.
    setup(guide, [3, 110])
    lines = [
        ("BOM dự án NILM – hướng dẫn đọc và sửa", F_TITLE),
        (f"Nguồn giá: trang tìm kiếm Thegioiic (thegioiic.com), tra ngày {DATE}. Giá có thể đổi; bấm link ở cột N để xem giá mới.", F_BASE),
        ("Shop dự phòng: ICDayRoi (icdayroi.com) – tìm theo từ khóa ở cột O nếu Thegioiic hết hàng.", F_BASE),
        ("", F_BASE),
        ("Ô được sửa: cột G (SL mua) và cột I (đơn giá) – chữ xanh dương. Mọi ô chữ đen là công thức, không sửa.", F_BASE),
        ("Chữ xanh lá: công thức lấy số từ sheet khác. Ô nền vàng: giá ước tính [Ước đoán], cần hỏi giá khi mua.", F_BASE),
        ("SL mua đã làm tròn lên theo MOQ / bội số của shop (cột H), nên Thành tiền mua > Chi phí/bộ.", F_BASE),
        ("Chi phí/bộ = SL/bộ × đơn giá: đây là chi phí vật tư của 1 thiết bị, dùng để so với NFR8 (≤ 700.000 đ).", F_BASE),
        ("", F_BASE),
        ("Sheet PA_Chinh: linh kiện mạch chung (dùng cho cả 2 phương án). Ký hiệu khớp schematic KiCad.", F_BASE),
        ("Sheet PA_DuPhong: PZEM-004T (mua ngay) và phần linh kiện bỏ được nếu chỉ dùng PZEM.", F_BASE),
        ("Sheet DungCu: dụng cụ, vật tư phát triển – mua 1 lần, không tính vào chi phí/bộ.", F_BASE),
        ("Sheet TongHop: tổng đơn hàng, phần mua ở Thegioiic, đánh giá NFR8.", F_BASE),
        ("Sheet Gia1Board: giá vật tư 1 board khi sản xuất nhiều – lượng dùng thật (ví dụ 11/40 thanh hàng rào, "
         "1/2 tấm đồng), có dây nguồn C7, không tính MOQ và vật tư tiêu hao.", F_BASE),
        ("", F_BASE),
        ("Lưu ý trước khi ủi mạch: đo biến áp (vị trí chân, cuộn nào là sơ cấp), đế cầu chì và đế pin CR2032 "
         "(khoảng cách chân), nút nhấn (2 chân cách 6,5 mm phải thông nhau), ổ C8 J1 (mặt bích → chân), "
         "jack PJ-307 J2 (thứ tự chân, chốt nhựa).", F_BOLD),
        ("Tạo lại file: py -3.11 bom\\build_bom.py (script nằm cạnh file này).", F_BASE),
    ]
    for i, (text, font) in enumerate(lines, 1):
        c = guide.cell(row=i, column=2, value=text)
        c.font = font
        c.alignment = Alignment(wrap_text=True, vertical="top")

    wb.move_sheet("TongHop", offset=-4)
    wb.move_sheet("Gia1Board", offset=-2)
    wb.save(out)
    print(f"Đã ghi {out}")
    print(f"PA_Chinh: dòng {m_first}-{m_last}, tổng ở dòng {m_tot}; PA_DuPhong tổng {p_tot}, mức 2 ở dòng {l2_row};"
          f" DungCu tổng {t_tot}")


if __name__ == "__main__":
    main()
