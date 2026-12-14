"""Tạo schematic NILM_Board.kicad_sch và các file dự án (.kicad_pro, .kicad_dru, bảng thư viện).

Bản vẽ (từ 5/12/2026) nối dây thật giữa các chân, tên net ghi trên dây bằng nhãn (label). Chỉ GND, +3V3, +5V
dùng ký hiệu nguồn. Bản trước chỉ có 1 đoạn dây ngắn từ mỗi chân tới nhãn; netlist hai bản giống hệt nhau
(cùng ký hiệu, giá trị, footprint, UUID, net), nên mạch in không phải sửa.

Script tự dò dây trước khi ghi file, và dừng nếu gặp một trong các lỗi sau:
- chân nằm sai net, hoặc chưa nối;
- chân không dùng (no-connect) bị dây chạm vào;
- dây cắt chéo hoặc chồng lên nhau;
- đầu dây bỏ lửng;
- một net có tên bị tách thành nhiều đoạn rời.

Chạy: py -3.11 scripts\\gen_sch.py   (từ thư mục hardware\\NILM_Board), sau đó:
      E:\\Kicad\\bin\\kicad-cli.exe sch upgrade NILM_Board.kicad_sch
      E:\\Kicad\\bin\\kicad-cli.exe sch erc NILM_Board.kicad_sch -o output\\erc.rpt
"""
import json
import math
import uuid
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sexpr import Q, dumps, find, find_all, new_uuid, parse  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
KILIB = Path(r"E:\Kicad\share\kicad\symbols")
PROJECT = "NILM_Board"
ROOT_UUID = "6f1c7a52-3d9e-4c1b-9a51-7d2f0e4b8a10"

POWER_NETS = {"GND", "+5V", "+3V3"}


def sym_uuid(ref):
    """UUID cố định theo ký hiệu linh kiện: tạo lại schematic không làm đứt liên kết với PCB."""
    return Q(str(uuid.uuid5(uuid.NAMESPACE_URL, "nilm-board/" + ref)))

# --------------------------------------------------------------------------------------------
# Danh sách linh kiện: (ref, lib_id, value, footprint, (x, y), góc xoay, {chân: net}, mô tả, tùy chọn)
#   {chân: net} là bảng nối dây gốc: check_netlist.py so netlist KiCad với bảng này.
#   Tùy chọn: mirror = "x" (lật trên-dưới) hoặc "y" (lật trái-phải), chỉ dùng với góc 0;
#             ref, val = (x, y, căn lề) chỗ ghi ký hiệu và giá trị; chu = phai/trai/ngang/tren_duoi.
#   Toạ độ mm, lưới 1,27 mm, trục y hướng xuống (như KiCad).
# --------------------------------------------------------------------------------------------
FP = "NILM:"
C = []


def add(refdes, lib_id, value, fp, pos, rot, pins, desc="", **opt):
    C.append(dict(ref=refdes, lib_id=lib_id, value=value, fp=FP + fp if fp else "", pos=pos, rot=rot,
                  pins=pins, desc=desc, opt=opt))


SCREW, TR, D, R = "Connector:Screw_Terminal_01x02", "Device:Transformer_1P_1S", "Device:D", "Device:R"
CC, CP, TP = "Device:C", "Device:C_Polarized", "Connector:TestPoint"
TR_FP = "Transformer_EI35_2x5_P5.0mm_R21mm"

# Khối A: 220 V và khối nguồn. Hai thanh ngang L_F (trên) và N (dưới); T1, J1–F1, RV1, J3, T2 nối giữa hai thanh.
add("J1", SCREW, "MAINS_IN", "IEC_C8_Inlet_RightAngle_P12.2mm", (60.96, 66.04), 180,
    {"1": "N", "2": "L"},
    "Ổ cắm AC hình số 8 (IEC C8) hàn PCB vào 220 VAC: chân 1 = N, chân 2 = L. Cắm dây nguồn C7",
    ref=(60.96, 69.85, None), val=(60.96, 72.39, None))
add("F1", "Device:Fuse", "0.2A F 5x20", "Fuseholder_5x20_BLX-B_P22.6mm", (76.2, 57.15), 180,
    {"1": "L", "2": "L_F"}, "Cầu chì ống thủy tinh 0,2 A tác động nhanh",
    ref=(73.66, 55.88, "right"), val=(73.66, 58.42, "right"))
add("RV1", "Device:Varistor", "07D471K", "MOV_Disc_D9mm_P5.00mm", (86.36, 63.5), 0,
    {"1": "L_F", "2": "N"}, "Varistor chống xung (tùy chọn)")
add("J3", SCREW, "PZEM_AC", "TerminalBlock_KF301-2P_P5.08mm", (104.14, 64.77), 180,
    {"1": "N", "2": "L_F"}, "Ra 220 V cho PZEM-004T: chân 1 = N, chân 2 = L sau cầu chì",
    ref=(104.14, 69.85, None), val=(104.14, 72.39, None))
add("T2", TR, "220V/9V 200mA (nguồn)", TR_FP, (132.08, 63.5), 0, {"1": "L_F", "2": "N", "3": "AC2", "4": "AC1"},
    "Biến áp nguồn T2", ref=(132.08, 45.72, None), val=(132.08, 48.26, None))
add("D1", D, "1N4007", "D_DO-41_P10.16mm", (157.48, 50.8), 270, {"1": "VRAW", "2": "AC1"})
add("D3", D, "1N4007", "D_DO-41_P10.16mm", (157.48, 66.04), 270, {"1": "AC1", "2": "GND"})
add("D2", D, "1N4007", "D_DO-41_P10.16mm", (172.72, 50.8), 270, {"1": "VRAW", "2": "AC2"})
add("D4", D, "1N4007", "D_DO-41_P10.16mm", (172.72, 66.04), 270, {"1": "AC2", "2": "GND"})
add("C1", CP, "2200u 25V", "CP_Radial_D13.0mm_P5.00mm", (195.58, 50.8), 0, {"1": "VRAW", "2": "GND"})
add("C5", CC, "100n", "C_Disc_P5.00mm", (215.9, 50.8), 0, {"1": "VRAW", "2": "GND"})
add("U1", "Regulator_Linear:L7805", "L7805CV", "TO-220-3_Vertical", (236.22, 40.64), 0,
    {"1": "VRAW", "2": "GND", "3": "+5V"}, "Ổn áp 5 V, có tản nhôm kẹp",
    ref=(236.22, 34.29, None), val=(238.76, 53.34, "left"))
add("C6", CC, "100n", "C_Disc_P5.00mm", (254.0, 50.8), 0, {"1": "+5V", "2": "GND"})
add("C2", CP, "100u 25V", "CP_Radial_D5.0mm_P2.50mm", (269.24, 50.8), 0, {"1": "+5V", "2": "GND"})

# Khối B: đo điện áp. T1 nằm đầu trái thanh 220 V (xoay 180°: sơ cấp bên phải, thứ cấp bên trái).
add("T1", TR, "220V/9V 200mA (đo áp)", TR_FP, (40.64, 63.5), 180, {"1": "N", "2": "L_F", "3": "V_SEC", "4": "GND"},
    "Biến áp đo áp T1, chạy không tải", ref=(40.64, 45.72, None), val=(40.64, 48.26, None))
add("R1", R, "180k 1%", "R_Axial_P10.16mm", (40.64, 125.73), 90, {"1": "V_SEC", "2": "ADC_V"})
add("C9", CC, "10n", "C_Disc_P5.00mm", (53.34, 133.35), 0, {"1": "ADC_V", "2": "GND"},
    "C_V: lọc chống chồng phổ kênh áp")
add("D5", D, "1N4148", "D_DO-35_P7.62mm", (66.04, 118.11), 270, {"1": "+3V3", "2": "ADC_V"})
add("D6", D, "1N4148", "D_DO-35_P7.62mm", (66.04, 133.35), 270, {"1": "ADC_V", "2": "GND"})
add("R2", R, "12k 1%", "R_Axial_P10.16mm", (81.28, 135.89), 0, {"1": "ADC_V", "2": "VMID_V"})
add("R5", R, "10k 1%", "R_Axial_P10.16mm", (96.52, 140.97), 0, {"1": "+3V3", "2": "VMID_V"})
add("R6", R, "10k 1%", "R_Axial_P10.16mm", (111.76, 151.13), 0, {"1": "VMID_V", "2": "GND"})
add("C3", CP, "100u 25V", "CP_Radial_D5.0mm_P2.50mm", (127.0, 151.13), 0, {"1": "VMID_V", "2": "GND"})
add("TP1", TP, "ADC_V", "TestPoint_THT_D2.5mm", (147.32, 125.73), 0, {"1": "ADC_V"},
    ref=(149.86, 120.65, "left"), val=(149.86, 123.19, "left"))

# Khối C: đo dòng điện
add("J2", SCREW, "CT_SCT013", "TerminalBlock_KF301-2P_P5.08mm", (30.48, 190.5), 0,
    {"1": "CT_P", "2": "VMID_I"},
    "Domino ở mép trên mạch, nối biến dòng SCT-013-000 qua đầu chuyển jack 3,5 mm cái sang domino (đầu mũi + thân jack)",
    mirror="y", ref=(30.48, 184.15, None), val=(30.48, 186.69, None))
add("R3", R, "180R 1/2W 1%", "R_Axial_P12.70mm", (45.72, 198.12), 0, {"1": "CT_P", "2": "VMID_I"},
    "Burden biến dòng")
add("R4", R, "10k 1%", "R_Axial_P10.16mm", (78.74, 190.5), 90, {"1": "CT_P", "2": "ADC_I"})
add("C10", CC, "10n", "C_Disc_P5.00mm", (93.98, 196.85), 0, {"1": "ADC_I", "2": "GND"},
    "C_I: lọc chống chồng phổ kênh dòng")
add("D7", D, "1N4148", "D_DO-35_P7.62mm", (106.68, 182.88), 270, {"1": "+3V3", "2": "ADC_I"})
add("D8", D, "1N4148", "D_DO-35_P7.62mm", (106.68, 196.85), 270, {"1": "ADC_I", "2": "GND"})
add("R7", R, "10k 1%", "R_Axial_P10.16mm", (66.04, 201.93), 0, {"1": "+3V3", "2": "VMID_I"})
add("R8", R, "10k 1%", "R_Axial_P10.16mm", (76.2, 214.63), 0, {"1": "VMID_I", "2": "GND"})
add("C4", CP, "100u 25V", "CP_Radial_D5.0mm_P2.50mm", (91.44, 214.63), 0, {"1": "VMID_I", "2": "GND"})
add("TP2", TP, "ADC_I", "TestPoint_THT_D2.5mm", (124.46, 190.5), 0, {"1": "ADC_I"},
    ref=(127.0, 185.42, "left"), val=(127.0, 187.96, "left"))
add("TP3", TP, "GND", "TestPoint_THT_D2.5mm", (137.16, 200.66), 0, {"1": "GND"},
    ref=(139.7, 195.58, "left"), val=(139.7, 198.12, "left"))

# Khối D: MCU. Blue Pill xoay 180°: chân 21–40 (ADC, PZEM, VBAT) bên trái, chân 1–20 (nút, UART, I2C) bên phải.
BP_PINS = {"1": "BTN_LEARN", "2": "BTN_SEL", "6": "UART_TX", "7": "UART_RX", "14": "SCL", "15": "SDA",
           "18": "+5V", "19": "GND", "20": "+3V3", "21": "VBAT", "25": "ADC_V", "26": "ADC_I",
           "35": "PZ_RX", "36": "PZ_TX", "38": "+3V3", "39": "GND", "40": "GND"}
add("U2", "NILM:BluePill_STM32F103C8", "BluePill_STM32F103C8T6", "BluePill_Socket_2x20_P2.54mm_W15.24mm",
    (289.56, 139.7), 180, BP_PINS, "Blue Pill cắm trên đế. PB10 = TX tới PZEM (open-drain), PB11 = RX từ PZEM",
    ref=(289.56, 111.76, None), val=(289.56, 167.64, None))
add("BT1", "Device:Battery_Cell", "CR2032", "BatteryHolder_CR2032_THT_P20.6mm", (256.54, 111.76), 0,
    {"1": "VBAT", "2": "GND"}, "Pin CR2032 giữ RTC, đế hàn mạch: chân 1 (+, tai kẹp) → VBAT, chân 2 (−) → GND",
    ref=(252.73, 110.49, "right"), val=(252.73, 113.03, "right"))
add("J5", "Connector_Generic:Conn_01x04", "PZEM_TTL", "PinHeader_1x04_P2.54mm", (246.38, 177.8), 0,
    {"1": "+5V", "2": "PZ_RX", "3": "PZ_TX", "4": "GND"},
    "Cùng thứ tự với header TTL của PZEM: 1 +5V, 2 RX của PZEM (← PB10), 3 TX của PZEM (→ PB11), 4 GND",
    mirror="y", ref=(243.84, 176.53, "right"), val=(243.84, 179.07, "right"))

# Khối E: giao tiếp
add("J6", "Connector_Generic:Conn_01x03", "UART_PC", "PinHeader_1x03_P2.54mm", (335.28, 151.13), 0,
    {"1": "GND", "2": "UART_TX", "3": "UART_RX"},
    "1 GND, 2 TX của MCU (PA9) → RX của CP2102, 3 RX của MCU (PA10) ← TX của CP2102",
    mirror="x", ref=(337.82, 149.86, "left"), val=(337.82, 152.4, "left"))
add("J7", "Connector_Generic:Conn_01x04", "OLED_I2C", "PinHeader_1x04_P2.54mm", (335.28, 125.73), 0,
    {"1": "+3V3", "2": "GND", "3": "SDA", "4": "SCL"},
    "1 +3V3, 2 GND, 3 SDA, 4 SCL. Nối dây dupont theo NHÃN trên module OLED (mỗi module xếp chân khác nhau)",
    ref=(337.82, 124.46, "left"), val=(337.82, 127.0, "left"))
add("SW1", "Switch:SW_Push", "HOC", "SW_PUSH_6mm", (340.36, 177.8), 0, {"1": "BTN_LEARN", "2": "GND"},
    "Nút Học (PB12)", ref=(340.36, 172.72, None), val=(340.36, 181.61, None))
add("C7", CC, "100n", "C_Disc_P5.00mm", (320.04, 181.61), 0, {"1": "BTN_LEARN", "2": "GND"})
add("SW2", "Switch:SW_Push", "CHON", "SW_PUSH_6mm", (340.36, 161.29), 0, {"1": "BTN_SEL", "2": "GND"},
    "Nút Chọn (PB13)", ref=(340.36, 156.21, None), val=(340.36, 165.1, None))
add("C8", CC, "100n", "C_Disc_P5.00mm", (320.04, 165.1), 0, {"1": "BTN_SEL", "2": "GND"})
for i, x in enumerate((330.2, 342.9, 355.6, 368.3), 1):
    add(f"H{i}", "Mechanical:MountingHole", "M3", "MountingHole_3.2mm_M3", (x, 218.44), 0, {},
        ref=(x, 213.36, None), val=(x, 223.52, None))

# --------------------------------------------------------------------------------------------
# Dây: đường gấp khúc, chỉ đoạn ngang/dọc. Điểm là (x, y) hoặc "KÝHIỆU.chân".
# Chỗ rẽ nhánh phải là một điểm của đường gấp khúc hoặc một chân; chấm nối được thêm tự động.
# --------------------------------------------------------------------------------------------
WIRES = [
    # A – 220 V: thanh L_F (y 50,8) và N (y 76,2)
    ["T1.2", (50.8, 50.8), (121.92, 50.8), "T2.1"],
    ["T1.1", (50.8, 76.2), (121.92, 76.2), "T2.2"],
    ["J1.1", (68.58, 66.04), (68.58, 76.2)],
    ["J1.2", (76.2, 63.5), "F1.1"],
    ["F1.2", (76.2, 50.8)],
    [(86.36, 50.8), "RV1.1"], ["RV1.2", (86.36, 76.2)],
    ["J3.2", (111.76, 62.23), (111.76, 50.8)],
    ["J3.1", (114.3, 64.77), (114.3, 76.2)],
    # A – cầu chỉnh lưu, ổn áp
    ["T2.4", (157.48, 58.42)],
    ["D1.2", (157.48, 58.42), "D3.1"],
    ["D2.2", (172.72, 58.42), "D4.1"],
    ["T2.3", (147.32, 68.58), (147.32, 83.82), (185.42, 83.82), (185.42, 58.42), (172.72, 58.42)],
    ["D1.1", (157.48, 40.64), "U1.1"], ["D2.1", (172.72, 40.64)],
    [(195.58, 40.64), "C1.1"], [(215.9, 40.64), "C5.1"],
    ["U1.3", (269.24, 40.64), "C2.1"], [(254.0, 40.64), "C6.1"],
    ["C1.2", (195.58, 60.96), (269.24, 60.96), "C2.2"],
    ["C5.2", (215.9, 60.96)], ["U1.2", (236.22, 60.96)], ["C6.2", (254.0, 60.96)],
    # B – đo áp
    ["T1.3", (25.4, 58.42), (25.4, 125.73), "R1.1"],
    ["R1.2", "U2.25"],
    [(53.34, 125.73), "C9.1"],
    ["D5.2", (66.04, 125.73), "D6.1"],
    [(81.28, 125.73), "R2.1"],
    ["R2.2", (81.28, 147.32), "C3.1"],
    ["R5.2", (96.52, 147.32)],
    # C – đo dòng
    ["J2.1", "R4.1"],
    [(45.72, 190.5), "R3.1"],
    ["J2.2", (38.1, 193.04), (38.1, 208.28), (91.44, 208.28), "C4.1"],
    ["R3.2", (45.72, 208.28)], ["R7.2", (66.04, 208.28)], [(76.2, 208.28), "R8.1"],
    ["R4.2", (231.14, 190.5), (231.14, 128.27), "U2.26"],
    [(93.98, 190.5), "C10.1"],
    ["D7.2", (106.68, 190.5), "D8.1"],
    # D – MCU
    ["U2.21", (264.16, 115.57), (264.16, 104.14), (256.54, 104.14), "BT1.1"],
    ["U2.35", (254.0, 151.13), (254.0, 177.8), "J5.2"],
    ["U2.36", (256.54, 153.67), (256.54, 180.34), "J5.3"],
    ["U2.38", (266.7, 158.75)],
    ["U2.39", (269.24, 161.29), (269.24, 163.83), "U2.40"],
    ["U2.20", (320.04, 115.57)],
    ["U2.19", (309.88, 118.11)],
    ["U2.18", (309.88, 120.65)],
    # E – giao tiếp
    ["U2.15", "J7.3"], ["U2.14", "J7.4"],
    ["J7.1", (325.12, 123.19)], ["J7.2", (325.12, 125.73)],
    ["U2.7", "J6.3"], ["U2.6", "J6.2"], ["J6.1", (325.12, 153.67)],
    ["U2.2", "SW2.1"], ["SW2.2", (350.52, 161.29)], ["SW1.2", (350.52, 177.8)],
    ["U2.1", (312.42, 163.83), (312.42, 177.8), "SW1.1"],
]

# Tên net ghi trên dây: (net, x, y), điểm phải nằm trên một đoạn dây ngang; chữ chạy sang phải.
LABELS = [
    ("L", 69.85, 63.5), ("L_F", 55.88, 50.8), ("N", 55.88, 76.2),
    ("AC1", 144.78, 58.42), ("AC2", 149.86, 83.82), ("VRAW", 160.02, 40.64),
    ("V_SEC", 27.94, 125.73), ("ADC_V", 45.72, 125.73), ("VMID_V", 82.55, 147.32), ("ADC_V", 236.22, 125.73),
    ("CT_P", 36.83, 190.5), ("VMID_I", 48.26, 208.28), ("ADC_I", 83.82, 190.5), ("ADC_I", 236.22, 128.27),
    ("VBAT", 257.81, 104.14), ("PZ_RX", 259.08, 151.13), ("PZ_TX", 259.08, 153.67),
    ("SDA", 309.88, 128.27), ("SCL", 309.88, 130.81), ("UART_RX", 309.88, 148.59), ("UART_TX", 309.88, 151.13),
    ("BTN_SEL", 321.31, 161.29), ("BTN_LEARN", 321.31, 177.8),
]

# Ký hiệu nguồn: (net, điểm[, hướng thân]). Hướng mặc định: GND xuống, +3V3/+5V lên.
POWER = [
    ("GND", "T1.4"), ("GND", "D3.2"), ("GND", "D4.2"), ("GND", (226.06, 60.96)), ("+5V", (248.92, 40.64)),
    ("+3V3", "D5.1"), ("+3V3", "R5.1"),
    ("GND", "C9.2"), ("GND", "D6.2"), ("GND", "R6.2"), ("GND", "C3.2"),
    ("+3V3", "R7.1"), ("+3V3", "D7.1"),
    ("GND", "C10.2"), ("GND", "D8.2"), ("GND", "R8.2"), ("GND", "C4.2"), ("GND", "TP3.1"),
    ("GND", "BT1.2"), ("+5V", "J5.1"), ("GND", "J5.4"),
    ("+3V3", (266.7, 158.75), "trai"), ("GND", (269.24, 163.83)),
    ("+3V3", (309.88, 115.57)), ("GND", (309.88, 118.11), "phai"), ("+5V", (309.88, 120.65), "phai"),
    ("+3V3", (325.12, 123.19)), ("GND", (325.12, 125.73), "trai"), ("GND", (325.12, 153.67)),
    ("GND", "C8.2"), ("GND", (350.52, 161.29)), ("GND", "C7.2"), ("GND", (350.52, 177.8)),
]

# Cờ nguồn cho ERC: (net được cờ, điểm, hướng). Net ghi ở đây chỉ để script kiểm cờ nằm đúng chỗ.
FLAGS = [("VRAW", (187.96, 40.64), "len"), ("GND", (246.38, 60.96), "xuong"), ("+3V3", (320.04, 115.57), "len")]

TEXTS = [
    ("A. 220 VAC VÀ KHỐI NGUỒN (B7)", (25.4, 27.94), 2.0),
    ("Phần 220 V cách mọi đồng hạ áp ≥ 6 mm (luật DRC). Cầu chì F1 trước mọi linh kiện.", (25.4, 33.02), 1.27),
    ("T2: cầu D1–D4 → C1 2200 µF → U1 L7805 → +5V vào chân 5V Blue Pill. Tụ vào 100 nF (C5 đặt sát U1).",
     (152.4, 91.44), 1.27),
    ("B. ĐO ĐIỆN ÁP: T1 không tải, k = 12/(180+12) = 0,0625; VMID_V = 1,65 V; RC 11,25 kΩ × 10 nF",
     (30.48, 101.6), 2.0),
    ("Đảo dấu T1 hoặc CT chỉ làm P âm: sửa bằng hệ số trong firmware.", (30.48, 106.68), 1.27),
    ("C. ĐO DÒNG: SCT-013-000 100 A:50 mA, burden 180 Ω; VMID_I riêng; RC 10 kΩ × 10 nF", (25.4, 170.18), 2.0),
    ("D. MCU STM32F103C8T6 (Blue Pill cắm đế)", (241.3, 96.52), 2.0),
    ("PA0 = ADC1 (áp), PA1 = ADC2 (dòng): dual regular simultaneous, TIM3 3,2 kHz, DMA1 kênh 1", (241.3, 198.12),
     1.27),
    ("PB10/PB11 = USART3 (chịu 5 V) tới PZEM; PA9/PA10 = USART1 tới PC; PB6/PB7 = I2C1 OLED", (241.3, 203.2),
     1.27),
    ("E. GIAO TIẾP VÀ NÚT", (322.58, 96.52), 2.0),
    ("Lỗ vít M3 (không nối điện)", (325.12, 208.28), 1.27),
]


# --------------------------------------------------------------------------------------------
def load_lib_symbols():
    need = {}
    for c in C:
        need.setdefault(c["lib_id"].split(":")[0], set()).add(c["lib_id"].split(":")[1])
    need.setdefault("power", set()).update({"GND", "+5V", "+3V3", "PWR_FLAG"})
    out = {}
    for lib, names in need.items():
        path = ROOT / "lib" / "NILM.kicad_sym" if lib == "NILM" else KILIB / f"{lib}.kicad_sym"
        root = parse(path.read_text(encoding="utf-8"))
        syms = {str(s[1]): s for s in find_all(root, "symbol")}
        for nm in names:
            s = syms[nm]
            if find(s, "extends") is not None:
                raise SystemExit(f"{lib}:{nm} kế thừa symbol khác, cần làm phẳng")
            s = list(s)
            s[1] = Q(f"{lib}:{nm}")
            if f"{lib}:{nm}" == "Switch:SW_Push":
                # nút 4 chân: 2 chân cùng số nối sẵn bên trong. Khai báo trên symbol để F8 (Update PCB) không xoá
                # cờ tương ứng của footprint
                s = [c for c in s if not (isinstance(c, list) and c and c[0] == "duplicate_pin_numbers_are_jumpers")]
                k = next(i for i, c in enumerate(s) if isinstance(c, list) and c and c[0] == "on_board")
                s.insert(k + 1, ["duplicate_pin_numbers_are_jumpers", "yes"])
            out[f"{lib}:{nm}"] = s
    return out


def sym_pins(sym):
    pins = {}

    def walk(n):
        for c in n:
            if isinstance(c, list) and c:
                if c[0] == "pin":
                    at = find(c, "at")
                    num = str(find(c, "number")[1])
                    pins[num] = (float(at[1]), float(at[2]), float(at[3]))
                else:
                    walk(c)
    walk(sym)
    return pins


def rot(vx, vy, deg):
    a = math.radians(deg)
    return (round(vx * math.cos(a) - vy * math.sin(a), 4), round(vx * math.sin(a) + vy * math.cos(a), 4))


def pin_end(pos, r, pin, mirror=None):
    """Điểm nối của chân (toạ độ schematic) và hướng đi ra ngoài (dx, dy) theo toạ độ schematic.
    mirror "y" lật trái-phải (đổi dấu x thư viện), "x" lật trên-dưới (đổi dấu y thư viện)."""
    px, py, ang = pin
    ox, oy = -math.cos(math.radians(ang)), -math.sin(math.radians(ang))
    if mirror == "y":
        px, ox = -px, -ox
    elif mirror == "x":
        py, oy = -py, -oy
    rx, ry = rot(px, py, r)
    dx, dy = rot(ox, oy, r)
    return (round(pos[0] + rx, 4), round(pos[1] - ry, 4)), (round(dx), round(-dy))


def K(p):
    return (round(p[0], 3), round(p[1], 3))


def _inside(q, a, b):
    """q nằm hẳn bên trong đoạn ngang/dọc a–b (không tính 2 đầu)."""
    if a[0] == b[0] == q[0]:
        return min(a[1], b[1]) < q[1] < max(a[1], b[1])
    if a[1] == b[1] == q[1]:
        return min(a[0], b[0]) < q[0] < max(a[0], b[0])
    return False


def file_justify(j, r, mirror=None):
    """Căn lề muốn thấy trên bản vẽ → giá trị ghi vào file. KiCad lật chữ cho khỏi ngược (ký hiệu xoay 90/180°,
    hoặc lật trái-phải) và khi đó đảo luôn căn lề, nên phải đảo trước để bù lại."""
    flip = (r in (90, 180)) != (mirror == "y")
    return {"left": "right", "right": "left"}.get(j, j) if flip else j


def prop(name, value, x, y, hide=False, justify=None, ang=0):
    eff = ["effects", ["font", ["size", 1.27, 1.27]]]
    if justify:
        eff.append(["justify", justify])
    if hide:
        eff.append(["hide", "yes"])
    return ["property", Q(name), Q(value), ["at", x, y, ang], eff]


def route(pins_of):
    """Tách dây tại mọi điểm nối, dò net, kiểm từng chân. Dừng (không ghi file) nếu bản vẽ sai."""
    pinpos, expect = {}, {}
    for c in C:
        for num, pin in pins_of[c["lib_id"]].items():
            pinpos[f"{c['ref']}.{num}"] = K(pin_end(c["pos"], c["rot"], pin, c["opt"].get("mirror"))[0])
            expect[f"{c['ref']}.{num}"] = c["pins"].get(num)

    def pt(p):
        return pinpos[p] if isinstance(p, str) else K(p)

    segs = []
    for poly in WIRES:
        ps = [pt(p) for p in poly]
        for a, b in zip(ps, ps[1:]):
            if a[0] != b[0] and a[1] != b[1]:
                raise SystemExit(f"dây xiên {a} → {b} (chỉ được ngang hoặc dọc)")
            if a != b:
                segs.append((a, b))
    labs = [(n, K((x, y))) for n, x, y in LABELS]
    pwrs = [(p[0], pt(p[1]), p[2] if len(p) > 2 else ("xuong" if p[0] == "GND" else "len")) for p in POWER]
    flags = [(n, pt(p), d) for n, p, d in FLAGS]
    special = ({q for s in segs for q in s} | set(pinpos.values()) | {q for _, q in labs}
               | {q for _, q, _ in pwrs} | {q for _, q, _ in flags})
    split = []
    for a, b in segs:
        cut = sorted((q for q in special if _inside(q, a, b)), key=lambda q: abs(q[0] - a[0]) + abs(q[1] - a[1]))
        chain = [a, *cut, b]
        split += list(zip(chain, chain[1:]))

    errs = []
    for i, (a, b) in enumerate(split):            # dây cắt chéo nhau hoặc chồng lên nhau
        for c_, e in split[i + 1:]:
            ha, hc = a[1] == b[1], c_[1] == e[1]
            if ha != hc:
                h, v = ((a, b), (c_, e)) if ha else ((c_, e), (a, b))
                q = (v[0][0], h[0][1])
                if _inside(q, *h) and _inside(q, *v):
                    errs.append(f"dây cắt nhau tại {q}")
            elif (ha and a[1] == c_[1]) or (not ha and a[0] == c_[0]):
                k = 0 if ha else 1
                lo, hi = max(min(a[k], b[k]), min(c_[k], e[k])), min(max(a[k], b[k]), max(c_[k], e[k]))
                if hi > lo:
                    errs.append(f"dây chồng lên nhau {a}–{b} và {c_}–{e}")

    parent = {}

    def find_(q):
        parent.setdefault(q, q)
        while parent[q] != q:
            parent[q] = parent[parent[q]]
            q = parent[q]
        return q

    for a, b in split:
        parent[find_(a)] = find_(b)
    names = {}
    for n, q in labs + [(n, q) for n, q, _ in pwrs]:
        root = find_(q)
        if names.setdefault(root, n) != n:
            errs.append(f"net {names[root]} và {n} bị nối vào nhau tại {q}")
    ends = {}
    for s in split:
        for q in s:
            ends[q] = ends.get(q, 0) + 1
    pwr_at = {q for _, q, _ in pwrs} | {q for _, q, _ in flags}
    pin_at = set(pinpos.values())
    for n, q in labs:
        if q not in ends:
            errs.append(f"nhãn {n} tại {q} không nằm trên dây")
        else:
            nb = [s for s in split if q in s]
            if not any(a[1] == b[1] for a, b in nb):
                errs.append(f"nhãn {n} tại {q} nằm trên dây dọc (chữ sẽ nằm ngang lệch khỏi dây)")
    for key, q in pinpos.items():
        if expect[key] is None:
            if q in ends or q in pwr_at:
                errs.append(f"chân {key} không dùng (no-connect) nhưng bị nối")
        elif q not in ends and q not in pwr_at:
            errs.append(f"chân {key} chưa nối")
        elif names.get(find_(q)) != expect[key]:
            errs.append(f"chân {key} đang ở net {names.get(find_(q))}, cần {expect[key]}")
    for n, q, _ in pwrs:
        if q not in ends and q not in pin_at:
            errs.append(f"{n} tại {q} không nối vào đâu")
    for n, q, _ in flags:
        if q not in ends and q not in pin_at:
            errs.append(f"PWR_FLAG tại {q} không nối vào đâu")
        elif names.get(find_(q)) != n:
            errs.append(f"PWR_FLAG tại {q} nằm ở net {names.get(find_(q))}, cần {n}")
    for q, n in ends.items():                     # đầu dây bỏ lửng
        if n == 1 and q not in pin_at and q not in pwr_at:
            errs.append(f"đầu dây bỏ lửng tại {q}")
    islands = {}                                  # mỗi net có tên phải là 1 khối dây liền
    for n, q in labs:
        islands.setdefault(n, set()).add(find_(q))
    for key, q in pinpos.items():
        n = expect[key]
        if n and n not in POWER_NETS:
            islands.setdefault(n, set()).add(find_(q))
    for n, roots in islands.items():
        if len(roots) > 1:
            errs.append(f"net {n} bị tách làm {len(roots)} khối dây rời")
    if errs:
        raise SystemExit("Bản vẽ sai, không ghi file:\n  " + "\n  ".join(errs))
    cnt = dict(ends)
    for q in list(pin_at) + [q for _, q, _ in pwrs] + [q for _, q, _ in flags]:
        cnt[q] = cnt.get(q, 0) + 1
    juncs = sorted(q for q, n in cnt.items() if n >= 3 and q in ends)
    ncs = sorted(q for key, q in pinpos.items() if expect[key] is None)
    return split, juncs, labs, pwrs, flags, ncs


def field_place(c, pins_of):
    """Chỗ ghi Reference và Value: ((x, y, căn lề), (x, y, căn lề)), căn lề theo bản vẽ."""
    o = c["opt"]
    if "ref" in o:
        return o["ref"], o["val"]
    x, y = c["pos"]
    mode = o.get("chu")
    if mode is None:
        dirs = [pin_end(c["pos"], c["rot"], p, o.get("mirror"))[1] for p in pins_of[c["lib_id"]].values()]
        mode = ("phai" if len(dirs) == 2 and all(dx == 0 for dx, _ in dirs)
                else "ngang" if len(dirs) == 2 and all(dy == 0 for _, dy in dirs) else "tren_duoi")
    if mode == "phai":
        return (x + 2.54, y - 1.27, "left"), (x + 2.54, y + 1.27, "left")
    if mode == "trai":
        return (x - 2.54, y - 1.27, "right"), (x - 2.54, y + 1.27, "right")
    if mode == "ngang":
        return (x, y - 2.54, None), (x, y + 2.54, None)
    return (x, y - 7.62, None), (x, y + 7.62, None)


DIRS = {"len": (0, -1), "xuong": (0, 1), "trai": (-1, 0), "phai": (1, 0)}


def main():
    libsyms = load_lib_symbols()
    pins_of = {k: sym_pins(v) for k, v in libsyms.items()}
    split, juncs, labs, pwrs, flags, ncs = route(pins_of)
    items = []
    pwr_n = [0]

    def power_symbol(net, at, way, flag=False):
        """Ký hiệu nguồn tại `at`, thân chĩa theo `way` (len/xuong/trai/phai)."""
        pwr_n[0] += 1
        lib_id = "power:PWR_FLAG" if flag else f"power:{net}"
        body = (0, 1) if (net == "GND" and not flag) else (0, -1)   # hướng thân khi góc 0 (toạ độ schematic)
        want = DIRS[way]
        r = next(cand for cand in (0, 90, 180, 270)
                 if (lambda b: (round(b[0]), round(-b[1])))(rot(body[0], -body[1], cand)) == want)
        ref = f"#FLG0{pwr_n[0]}" if flag else f"#PWR0{pwr_n[0]:02d}"
        value = "PWR_FLAG" if flag else net
        vx, vy = at[0] + want[0] * 3.81, at[1] + want[1] * 3.81
        j = "left" if want[0] > 0 else "right" if want[0] < 0 else None
        fa = 90 if r in (90, 270) else 0
        items.append(["symbol", ["lib_id", Q(lib_id)], ["at", at[0], at[1], r], ["unit", 1],
                      ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"], ["dnp", "no"],
                      ["uuid", new_uuid()],
                      prop("Reference", ref, at[0], at[1], hide=True, ang=fa),
                      prop("Value", value, round(vx, 4), round(vy, 4), justify=file_justify(j, r), ang=fa),
                      prop("Footprint", "", at[0], at[1], hide=True),
                      prop("Datasheet", "", at[0], at[1], hide=True),
                      prop("Description", "", at[0], at[1], hide=True),
                      ["pin", Q("1"), ["uuid", new_uuid()]],
                      ["instances", ["project", Q(PROJECT), ["path", Q("/" + ROOT_UUID), ["reference", Q(ref)],
                                                              ["unit", 1]]]]])

    for net, q, way in pwrs:
        power_symbol(net, q, way)
    for net, q, way in flags:
        power_symbol(net, q, way, flag=True)

    for c in C:
        x, y = c["pos"]
        r = c["rot"]
        mir = c["opt"].get("mirror")
        if mir and r:
            raise SystemExit(f"{c['ref']}: chỉ lật (mirror) ký hiệu ở góc 0")
        (rx, ry, rj), (vx, vy, vj) = field_place(c, pins_of)
        fa = 90 if r in (90, 270) else 0          # góc chữ tính theo hướng ký hiệu: xoay 90/270 thì chữ 90 mới nằm ngang
        node = ["symbol", ["lib_id", Q(c["lib_id"])], ["at", x, y, r], *([["mirror", mir]] if mir else []),
                ["unit", 1], ["exclude_from_sim", "no"], ["in_bom", "no" if c["ref"].startswith("H") else "yes"],
                ["on_board", "yes"], ["dnp", "no"], ["uuid", sym_uuid(c["ref"])],
                prop("Reference", c["ref"], rx, ry, justify=file_justify(rj, r, mir), ang=fa),
                prop("Value", c["value"], vx, vy, justify=file_justify(vj, r, mir), ang=fa),
                prop("Footprint", c["fp"], x, y, hide=True),
                prop("Datasheet", "~", x, y, hide=True),
                prop("Description", c["desc"], x, y, hide=True)]
        for num in sorted(pins_of[c["lib_id"]], key=lambda s: int(s) if s.isdigit() else 0):
            node.append(["pin", Q(num), ["uuid", new_uuid()]])
        node.append(["instances", ["project", Q(PROJECT), ["path", Q("/" + ROOT_UUID), ["reference", Q(c["ref"])],
                                                           ["unit", 1]]]])
        items.append(node)

    wires = [["wire", ["pts", ["xy", a[0], a[1]], ["xy", b[0], b[1]]], ["stroke", ["width", 0], ["type", "default"]],
              ["uuid", new_uuid()]] for a, b in split]
    junctions = [["junction", ["at", q[0], q[1]], ["diameter", 0], ["color", 0, 0, 0, 0], ["uuid", new_uuid()]]
                 for q in juncs]
    labels = [["label", Q(n), ["at", q[0], q[1], 0], ["fields_autoplaced", "yes"],
               ["effects", ["font", ["size", 1.27, 1.27]], ["justify", "left", "bottom"]], ["uuid", new_uuid()]]
              for n, q in labs]
    no_connects = [["no_connect", ["at", q[0], q[1]], ["uuid", new_uuid()]] for q in ncs]
    texts = [["text", Q(t), ["exclude_from_sim", "no"], ["at", x, y, 0],
              ["effects", ["font", ["size", s, s], ["thickness", 0.3 if s > 1.5 else 0.15]], ["justify", "left"]],
              ["uuid", new_uuid()]] for t, (x, y), s in TEXTS]

    sch = ["kicad_sch", ["version", 20250114], ["generator", Q("eeschema")], ["generator_version", Q("9.0")],
           ["uuid", Q(ROOT_UUID)], ["paper", Q("A3")],
           ["title_block", ["title", Q("NILM – mạch đo và điều khiển (PCB 1 mặt)")], ["date", Q("2026-12-05")],
            ["rev", Q("1.1")], ["company", Q("HCMUTE – Thiết kế hệ thống nhúng")],
            ["comment", 1, Q("GVHD: PGS.TS Phan Văn Ca")], ["comment", 2, Q("Nhóm 3 thành viên (điền tên)")],
            ["comment", 3, Q("Tạo bằng scripts/gen_sch.py – sửa script rồi chạy lại")]],
           ["lib_symbols", *libsyms.values()],
           *junctions, *no_connects, *wires, *labels, *texts, *items,
           ["sheet_instances", ["path", Q("/"), ["page", Q("1")]]],
           ["embedded_fonts", "no"]]
    (ROOT / f"{PROJECT}.kicad_sch").write_text(dumps(sch) + "\n", encoding="utf-8")
    nets = sorted({n for c in C for n in c["pins"].values()})
    print(f"schematic: {len(C)} linh kiện, {len(nets)} net, {len(split)} đoạn dây, {len(juncs)} chấm nối, "
          f"{len(labs)} nhãn, {len(pwrs)} ký hiệu nguồn, {len(ncs)} chân không nối")
    write_project_files()


def write_project_files():
    (ROOT / "sym-lib-table").write_text(
        '(sym_lib_table\n\t(version 7)\n\t(lib (name "NILM") (type "KiCad") (uri "${KIPRJMOD}/lib/NILM.kicad_sym") '
        '(options "") (descr "Thư viện riêng dự án NILM"))\n)\n', encoding="utf-8")
    (ROOT / "fp-lib-table").write_text(
        '(fp_lib_table\n\t(version 7)\n\t(lib (name "NILM") (type "KiCad") (uri "${KIPRJMOD}/lib/NILM.pretty") '
        '(options "") (descr "Footprint mạch ủi 1 mặt"))\n)\n', encoding="utf-8")

    def nc(name, clearance, width, via_d=2.0, via_drill=0.8, prio=0):
        return {"bus_width": 12, "clearance": clearance, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
                "diff_pair_width": 0.2, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                "name": name, "pcb_color": "rgba(0, 0, 0, 0.000)", "priority": prio,
                "schematic_color": "rgba(0, 0, 0, 0.000)", "track_width": width, "via_diameter": via_d,
                "via_drill": via_drill, "wire_width": 6}

    patterns = []
    for net in ("L", "N", "L_F"):
        patterns += [{"netclass": "MAINS", "pattern": net}, {"netclass": "MAINS", "pattern": "/" + net}]
    for net in ("VRAW", "AC1", "AC2"):
        patterns += [{"netclass": "POWER", "pattern": net}, {"netclass": "POWER", "pattern": "/" + net}]
    patterns += [{"netclass": "POWER", "pattern": "+5V"}]
    pro = {
        "board": {
            "design_settings": {
                "defaults": {"board_outline_line_width": 0.1, "copper_line_width": 0.2, "copper_text_size_h": 1.5,
                             "copper_text_size_v": 1.5, "copper_text_thickness": 0.3, "other_line_width": 0.1,
                             "silk_line_width": 0.12, "silk_text_size_h": 1.0, "silk_text_size_v": 1.0,
                             "silk_text_thickness": 0.15},
                "rules": {"max_error": 0.005, "min_clearance": 0.6, "min_connection": 0.0,
                          "min_copper_edge_clearance": 1.0, "min_hole_clearance": 0.3, "min_hole_to_hole": 0.3,
                          "min_microvia_diameter": 0.2, "min_microvia_drill": 0.1, "min_resolved_spokes": 1,
                          "min_silk_clearance": 0.0, "min_text_height": 0.8, "min_text_thickness": 0.08,
                          "min_through_hole_diameter": 0.8, "min_track_width": 0.8, "min_via_annular_width": 0.4,
                          "min_via_diameter": 1.8, "solder_mask_to_copper_clearance": 0.0,
                          "use_height_for_length_calcs": True},
                "rule_severities": {"silk_overlap": "ignore", "silk_over_copper": "ignore",
                                    "silk_edge_clearance": "ignore", "text_height": "ignore",
                                    "text_thickness": "ignore", "lib_footprint_issues": "ignore",
                                    "lib_footprint_mismatch": "ignore", "footprint_type_mismatch": "ignore"},
                "track_widths": [0.0, 1.0, 1.5, 2.0],
                "via_dimensions": [{"diameter": 0.0, "drill": 0.0}, {"diameter": 2.0, "drill": 0.8}],
            },
        },
        "boards": [],
        "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
        "meta": {"filename": f"{PROJECT}.kicad_pro", "version": 3},
        "net_settings": {
            "classes": [nc("Default", 0.6, 1.0, prio=2147483647), nc("POWER", 0.6, 1.5, prio=1),
                        nc("MAINS", 2.0, 2.0, via_d=3.0, via_drill=1.0, prio=0)],
            "meta": {"version": 4},
            "net_colors": None,
            "netclass_assignments": None,
            "netclass_patterns": patterns,
        },
        "pcbnew": {"last_paths": {}, "page_layout_descr_file": ""},
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [[ROOT_UUID, "Root"]],
        "text_variables": {},
    }
    (ROOT / f"{PROJECT}.kicad_pro").write_text(json.dumps(pro, indent=2, ensure_ascii=False) + "\n",
                                               encoding="utf-8")
    (ROOT / f"{PROJECT}.kicad_dru").write_text(
        "(version 1)\n"
        "# Cách ly phần 220 V với phần hạ áp: ≥ 6 mm (cách ly tăng cường, ước tính theo IEC 60664 cho 250 V)\n"
        "(rule \"HV-LV clearance\"\n"
        "\t(constraint clearance (min 6mm))\n"
        "\t(condition \"A.NetClass == 'MAINS' && B.NetClass != 'MAINS'\"))\n"
        "# Đồng 220 V cách mép mạch ≥ 2 mm\n"
        "(rule \"HV edge\"\n"
        "\t(constraint edge_clearance (min 2mm))\n"
        "\t(condition \"A.NetClass == 'MAINS'\"))\n", encoding="utf-8")
    print("project: .kicad_pro, .kicad_dru, sym-lib-table, fp-lib-table")


if __name__ == "__main__":
    main()
