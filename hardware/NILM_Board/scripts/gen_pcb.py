"""Tạo mạch in NILM_Board.kicad_pcb (1 mặt đồng B.Cu, dây nối trên mặt linh kiện vẽ ở F.Cu).

Bố trí theo khối chức năng của schematic, tín hiệu chạy trái → phải đúng thứ tự trên schematic:
  220 V (trái, GIỮ NGUYÊN theo bản vẽ tay của nhóm ngày 4/12/2026: vị trí linh kiện + USER_HV_TRACKS)
  A. Nguồn (dải dưới):   T2 → cầu D3 D1 D2 D4 → C1 → C5 → U1 7805 → C6 → C2 → +5V
  B. Đo áp (dải trên):   T1 → R1 → C9 → D6 → R2 (+ cụm VMID_V: R6 R5 C3) → D5 → TP1 → PA0
  C. Đo dòng (dải giữa): J2 (CT, ở MÉP TRÊN để cắm đầu chuyển jack 3,5 mm) → 2 dây nối F.Cu qua V_SEC → R3 → R4
                         → C10 → D8 D7 → TP2 → PA1 (cụm VMID_I: R8 C4 R7)
  D. MCU (phải):         Blue Pill dựng dọc; BT1 (đế pin CR2032 hàn mạch) ở dải trên, dây VBAT luồn dưới +3V3
  E. Giao tiếp (mép phải, góc trên-phải, dưới Blue Pill): J7 OLED, J6 UART, nút + tụ chống dội, J5 PZEM
GND không kéo dây: dùng vùng đồng GND phía hạ áp. Chỗ nào vùng đồng bị cắt rời thì thêm dây ở GND_LINKS.

Các bước: đọc netlist → đặt linh kiện theo PLACE → vẽ dây 220 V cố định → đi dây hạ áp bằng router.py
→ dây GND bổ sung → vùng cấm quanh lỗ vít, đổ đồng GND → chữ trên lụa → lưu file → ảnh output/pcb_preview.png.
Chạy (từ hardware\\NILM_Board):
    E:\\Kicad\\bin\\kicad-cli.exe sch export netlist --format kicadxml -o output\\NILM_Board.xml NILM_Board.kicad_sch
    E:\\Kicad\\bin\\python.exe scripts\\gen_pcb.py
    E:\\Kicad\\bin\\kicad-cli.exe pcb drc --schematic-parity --severity-all --refill-zones --save-board ^
        -o output\\drc.rpt NILM_Board.kicad_pcb
Bước DRC phải có --refill-zones --save-board: bộ đổ đồng gọi từ python không áp luật mép mạch và lỗ NPTH,
kicad-cli đổ lại đúng luật rồi lưu đè.
CẢNH BÁO: chạy lại script sẽ GHI ĐÈ NILM_Board.kicad_pcb. Dây 220 V vẽ tay đã chép vào USER_HV_TRACKS nên không
mất; chỉnh tay khác trong KiCad phải chép vào bảng PLACE / USER_HV_TRACKS / GND_LINKS thì mới giữ được.
CẢNH BÁO 10/12/2026: NILM_Board.kicad_pcb hiện CÓ chỉnh tay trong KiCad CHƯA chép vào script: 23 đoạn dây 220 V vẽ
lại rộng 2,5 mm (bảng USER_HV_TRACKS dưới đây vẫn là bản 2 mm ngày 4/12), J2 đổi sang jack PJ-307 (mép trên), J7
dời lên (121,96; 4,5). ĐỪNG chạy script này (hay build_all.py) cho tới khi chép xong các chỉnh tay đó vào bảng.
Riêng J1 (ổ C8) đã sửa ở cả mạch in lẫn script.
"""
import math
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import pcbnew

sys.path.insert(0, str(Path(__file__).parent))
import router as R  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "lib" / "NILM.pretty"
PCB = ROOT / "NILM_Board.kicad_pcb"
OUT = ROOT / "output"
W, H = 145.0, 98.0               # kích thước mạch (mm)
OX, OY = 40.0, 40.0              # góc trên-trái của mạch trên trang KiCad

MAINS = {"/L", "/N", "/L_F"}
POWER = {"/AC1", "/AC2", "/VRAW", "+5V"}
HV_EDGE_X = 43.0                 # đường ranh giới vẽ trên lụa giữa vùng 220 V và vùng hạ áp

# ref: (x, y, góc) theo toạ độ mạch (gốc ở góc trên-trái, y hướng xuống); (x, y) là gốc footprint (thường = pad 1)
PLACE = {
    # --- 220 V (bên trái): GIỮ NGUYÊN như bản vẽ tay ngày 4/12/2026 ---
    # J1 ổ C8 (10/12/2026, thay domino): pad 2 (L) y 16 thẳng hàng F1.1, pad 1 (N) y 28,2; tâm pad cách mép trái
    # 4,5 mm (sát nhất luật 220 V cho phép), mặt bích nằm ngoài mép mạch, miệng ổ quay ra mép trái
    "J1": (4.5, 28.2, 0),
    "F1": (17, 16, 270),
    # Biến áp: gốc footprint là chân sơ cấp trên. Từ 6/12/2026 dùng footprint R21mm (theo ảnh shop): sơ cấp là hàng
    # 3 chân ở x = 30, pad oval tâm y +0,5 và +19,5 (đầu dây 220 V vẽ tay ở y 12/32 và 49,5/69,5 vẫn nằm trong pad);
    # thứ cấp là hàng 5 chân, pad tâm x = 51,7.
    "T1": (30, 12, 0),           # biến áp đo (trên): thứ cấp V_SEC y 32, GND y 12
    "T2": (30, 49.5, 0),         # biến áp nguồn (dưới): thứ cấp AC1 y 49,5, AC2 y 69,5
    "RV1": (17, 61.5, 270),
    "J3": (6, 66.58, 90),
    # --- A. NGUỒN (dải dưới), trái → phải: cầu → C1 → C5 → U1 → C6 → C2 ---
    # cầu 4 diode đứng: hàng pad trên AC1 AC1 AC2 AC2, hàng pad dưới GND VRAW VRAW GND (GND ở 2 góc ngoài)
    "D3": (46.5, 81.5, 270),     # K = AC1 (trên), A = GND (dưới)
    "D1": (51, 91.66, 90),       # K = VRAW (dưới), A = AC1 (trên)
    "D2": (55.5, 91.66, 90),     # K = VRAW (dưới), A = AC2 (trên)
    "D4": (60, 81.5, 270),       # K = AC2 (trên), A = GND (dưới)
    "C1": (67.5, 87, 0),         # 2200 µF, cách tản nhiệt U1 ~7 mm (C5 nằm giữa)
    "C5": (80.4, 85, 270),       # 100 nF ngõ vào, sát chân 1 của U1
    "U1": (89, 92, 0),           # L7805 + tản nhôm quay lên trên
    "C6": (101.7, 85, 270),      # 100 nF ngõ ra
    "C2": (106.2, 89, 0),        # 100 µF ngõ ra
    # --- B. ĐO ÁP (dải trên): trục ADC_V y = 33 chạy sang PA0, linh kiện song song treo lên trên ---
    "R1": (74, 33, 0),           # 180k nối tiếp: V_SEC (trái) → ADC_V (phải)
    "C9": (88.5, 33, 90),        # 10 nF lọc chống chồng phổ (GND ở trên)
    "D6": (92.5, 33, 90),        # kẹp về GND (GND ở trên)
    "R2": (96.5, 33, 90),        # 12k: ADC_V (dưới) → VMID_V (trên), ngay dưới cụm VMID_V
    "D5": (100.5, 25.38, 270),   # kẹp về +3V3 (K ở trên)
    "TP1": (104.3, 35.8, 0),
    "R6": (96.5, 19.84, 90),     # cụm VMID_V trong cột giữa BT1 và Blue Pill: R6 (VMID_V dưới, GND trên)
    "R5": (100.5, 22.5, 90),     # +3V3 (dưới, sát K của D5) → VMID_V (trên)
    "C3": (104, 7.5, 90),        # 100 µF: VMID_V (dưới), GND (trên)
    "BT1": (82.6, 26.5, 90),     # đế CR2032 dựng theo trục dọc: + (tai kẹp) ở dưới, − ở trên; thân Ø22 mm
    # --- C. ĐO DÒNG (dải giữa): trục ADC_I y = 46,5 chạy sang PA1, linh kiện treo xuống dưới ---
    "J2": (62.5, 5, 0),          # domino CT ở MÉP TRÊN, miệng luồn dây quay ra mép; nối đầu chuyển jack 3,5 mm
    "R3": (75, 44.5, 270),       # burden 180 Ω sát J2
    "R4": (80, 46.5, 0),         # 10k nối tiếp: CT_P → ADC_I
    "C10": (94.5, 46.5, 270),
    "D8": (98.5, 46.5, 270),     # kẹp về GND
    "D7": (102.5, 54.12, 90),    # kẹp về +3V3 (K ở dưới)
    "TP2": (104.3, 42.6, 0),
    "R8": (79, 57.2, 270),       # cụm VMID_I dưới đường CT
    "C4": (84.5, 57.2, 270),
    "R7": (90.5, 67.36, 90),
    "TP3": (99, 40, 0),          # GND đo, nằm giữa TP1 và TP2
    # --- D. MCU ---
    "U2": (126, 76, 90),         # Blue Pill dựng dọc: cột phải = chân 1-20 (x 126), cột trái = chân 21-40 (x 110,76)
    # --- E. GIAO TIẾP ---
    "J7": (128, 16, 90),         # OLED: +3V3, GND, SDA, SCL (trái → phải), góc trên-phải
    "J6": (141, 63.84, 180),     # UART: RX, TX, GND (trên → dưới), ngang tầm PA10/PA9
    "C8": (132.2, 73.46, 90),    # nút Chọn: chân PB13 → C8 → SW2
    "SW2": (136, 68.96, 0),
    "C7": (132.2, 78.5, 270),    # nút Học: chân PB12 → C7 → SW1
    "SW1": (136, 78.5, 0),
    "J5": (121.5, 85.5, 270),    # PZEM TTL: GND, TX, RX, +5V (trái → phải), dưới đầu USB của Blue Pill
    # --- lỗ vít ---
    "H1": (4.5, 4.5, 0),
    "H2": (140.5, 4.5, 0),
    "H3": (4.5, 93.5, 0),
    "H4": (141, 94.5, 0),
}
REF_POS = {   # vị trí chữ ký hiệu trên lụa (toạ độ mạch) ở những chỗ vị trí mặc định bị chồng hoặc ra ngoài mép
    "J3": (6, 56.8),
    "D3": (46.5, 78.9), "D1": (51, 78.9), "D2": (55.5, 78.9), "D4": (60, 78.9),
    "U1": (91.54, 86.3), "C6": (101.7, 82.3),
    "C10": (94.5, 54.4), "D8": (98.5, 56.8), "D7": (102.5, 56.8), "J2": (65.04, 10.4),
    "BT1": (82.6, 12.0), "TP1": (101.0, 36.8), "TP3": (95.6, 40.0), "TP2": (101.0, 43.2),
    "U2": (118.4, 50, 90), "J6": (137.6, 61.3),
    "T1": (38.5, 6.5), "T2": (38.5, 44.0),                       # trong thân biến áp, phía 220 V, xa vạch HV
    "C9": (88.5, 35.2), "D6": (92.5, 35.2), "R2": (96.5, 35.2),  # hàng chữ ngay dưới trục ADC_V
    "R6": (96.5, 7.6), "R5": (100.0, 10.3),                      # trên đầu cụm VMID_V
    "C7": (132.2, 86.4), "C8": (132.2, 66.3),                    # tránh chân SW1 và viền Blue Pill
}   # (x, y[, góc])
HIDE_REF = {"H1", "H2", "H3", "H4", "SW1", "SW2"}   # SW1/SW2: tên in chung với nhãn nút ("SW1 HOC")
HOLE_KEEP = {"H1": 8.0, "H3": 8.0, "H2": 3.8, "H4": 3.8}   # bán kính vùng cấm đồng quanh lỗ vít (mm)
# Chân không nối của biến áp ở phía hạ áp (3 chân giữa hàng 9 V): cấm đồng trong bán kính này quanh tâm lỗ (mm).
# Các chân này có thể là điểm giữa cuộn thứ cấp; nếu chân của T2 chạm vùng GND thì T2 quá tải mà cầu chì không đứt
# (docs/00). Không có vùng cấm thì đồng GND chỉ cách mép lỗ 0,3 mm. Lỗ phía 220 V (chân giữa hàng sơ cấp) không
# làm vùng cấm vì sẽ đè lên dây N vẽ tay.
PIN_KEEP = {"T1": 2.5, "T2": 2.5}
NO_BODY = {"U2", "H1", "H2", "H3", "H4"}   # dây nối được đi dưới Blue Pill (module cao trên hàng rào cái)
JUMPER_GROUPS = {"U2": [("19", "39", "40"), ("20", "38")]}

# Dây 220 V nhóm vẽ tay trong KiCad ngày 4/12/2026 (chép nguyên từ mạch, rộng 2 mm, lớp B.Cu): net, x1, y1, x2, y2, rộng
USER_HV_TRACKS = [
    ("/L", 4.500, 16.000, 16.000, 16.000, 2.0),      # 10/12/2026: kéo về pad L của ổ C8 (cũ: từ x 6)
    ("/L", 16.000, 16.000, 17.000, 16.000, 2.0),
    ("/L_F", 6.000, 61.500, 16.000, 61.500, 2.0),
    ("/L_F", 16.000, 61.500, 17.000, 61.500, 2.0),
    ("/L_F", 17.000, 61.500, 18.000, 61.500, 2.0),
    ("/L_F", 18.000, 61.500, 29.000, 50.500, 2.0),
    ("/L_F", 27.900, 38.600, 17.000, 38.600, 2.0),
    ("/L_F", 27.900, 38.600, 30.000, 40.700, 2.0),
    ("/L_F", 29.000, 50.500, 30.000, 49.500, 2.0),
    ("/L_F", 30.000, 32.000, 30.000, 36.500, 2.0),
    ("/L_F", 30.000, 36.500, 27.900, 38.600, 2.0),
    ("/L_F", 30.000, 40.700, 30.000, 49.500, 2.0),
    ("/N", 4.500, 28.200, 8.200, 24.500, 2.0),       # 10/12/2026: từ pad N của ổ C8, thay 2 đoạn từ (6; 21,08)
    ("/N", 8.200, 24.500, 10.000, 24.500, 2.0),
    ("/N", 6.000, 66.580, 7.000, 66.500, 2.0),
    ("/N", 7.000, 66.500, 16.000, 66.500, 2.0),
    ("/N", 10.000, 24.500, 31.000, 24.500, 2.0),
    ("/N", 16.000, 66.500, 17.000, 66.500, 2.0),
    ("/N", 20.000, 69.500, 17.000, 66.500, 2.0),
    ("/N", 27.500, 15.000, 27.500, 24.500, 2.0),
    ("/N", 29.500, 13.000, 27.500, 15.000, 2.0),
    ("/N", 30.000, 12.000, 29.500, 13.000, 2.0),
    ("/N", 30.000, 69.500, 20.000, 69.500, 2.0),
    ("/N", 31.000, 24.500, 35.000, 28.500, 2.0),
    ("/N", 31.000, 68.500, 30.000, 69.500, 2.0),
    ("/N", 35.000, 28.500, 35.000, 64.500, 2.0),
    ("/N", 35.000, 64.500, 31.000, 68.500, 2.0),
]

# Thứ tự đi dây hạ áp (220 V đã vẽ sẵn, GND dùng vùng đồng). Trục ADC đi TRƯỚC +3V3 để +3V3 phải vòng qua
# đầu Blue Pill (chân 20) cho kênh áp và lấy từ chân 38 cho kênh dòng, không cắt ngang 2 trục tín hiệu.
ROUTE_ORDER = ["/PZ_TX", "/PZ_RX",                         # bám khe giữa 2 hàng chân Blue Pill, xuống J5
               "/AC1", "/AC2", "/VRAW", "+5V",
               "/V_SEC", "/ADC_V", "/VMID_V",
               "/CT_P", "/ADC_I", "/VMID_I",
               "/VBAT", "/BTN_SEL", "/BTN_LEARN", "/SDA", "/SCL", "/UART_RX", "/UART_TX",
               "+3V3"]
ROUTE_START = {"+3V3": "U2", "+5V": "U1", "/VRAW": "C1"}   # cây nối bắt đầu từ nguồn của net
GND_LINKS = []   # cặp pad GND phải nối bằng dây vì vùng đồng bị cắt rời, ví dụ ("J7.2", "U2.19")
# Vùng cấm riêng từng net: (net, x0, y0, x1, y1, lý do)
ROUTE_GUIDES = [
    ("+3V3", 102.0, 22.8, 113.0, 27.5, "+3V3 vòng qua đầu Blue Pill phải đi cao, chừa lối cho VBAT vào chân 21"),
    ("/VBAT", 85.0, 14.0, 102.5, 28.6, "VBAT luồn dưới đầu C9 D6 R2 D5 (y ~30,5), không vây pad GND của C9, D6"),
]

# Chữ trên lụa (ASCII): (chữ, x, y, cỡ, góc)
LABELS = [
    ("L", 2.2, 61.5, 1.0, 0), ("N", 2.2, 66.58, 1.0, 0),     # chữ L/N của J1 nằm trong footprint ổ C8
    ("AC IN", 6, 9.5, 1.0, 0), ("PZEM AC", 6, 72.5, 1.0, 0),
    ("HA AP (<= 12 V)", 51, 2.0, 1.0, 0),
    ("A. NGUON: T2 > CAU D1-D4 > C1 > U1 7805 > +5V", 78, 96.4, 1.0, 0),
    ("B. DO AP: T1 > R1 > C9 D6 > R2 > D5 > PA0", 79.5, 37.4, 1.0, 0),
    ("C. DO DONG: J2 (CT) > R3 > R4 > C10 > D8 D7 > PA1", 84, 74.5, 1.0, 0),
    ("D. MCU BLUE PILL", 116, 9.0, 1.0, 0),
    ("E. GIAO TIEP", 141.5, 47, 1.0, 90),
    ("CT (JACK 3.5)", 65.04, 12.0, 1.0, 0), ("PIN CR2032", 82.6, 14.0, 1.0, 0), ("OLED", 131.8, 12.4, 1.0, 0), ("UART", 141, 55.2, 1.0, 0),
    ("SW2 CHON", 139.25, 66.5, 1.0, 0), ("SW1 HOC", 139.25, 86.3, 1.0, 0), ("PZEM TTL", 117.7, 89.2, 1.0, 0),
]
# Đường gạch phân khối trên lụa (y, x đầu, x cuối): B|C giữa đo áp và đo dòng, C|A giữa đo dòng và nguồn
BLOCK_LINES = [(39.0, 60.5, 93.0), (76.8, 60.5, 106.0)]


def mm(v):
    return pcbnew.FromMM(v)


def vec(x, y):
    return pcbnew.VECTOR2I(mm(x + OX), mm(y + OY))


def clearance(a, b):
    if a == b:
        return 0.0
    ha, hb = a in MAINS, b in MAINS
    if ha != hb:
        return 6.0
    if ha and hb:
        return 2.0
    return 0.6


def track_width(net):
    if net in MAINS:
        return 2.0
    if net in POWER:
        return 1.5
    return 1.0


def edge_clear(net):
    return 2.0 if net in MAINS else 1.0


def read_netlist():
    root = ET.parse(OUT / "NILM_Board.xml").getroot()
    comps = {}
    for c in root.iter("comp"):
        fields = {f.get("name"): (f.text or "") for f in c.iter("field")}
        comps[c.get("ref")] = dict(value=c.findtext("value"), fp=c.findtext("footprint"),
                                   uuid=c.findtext("tstamps"), desc=fields.get("Description", ""),
                                   datasheet=fields.get("Datasheet", ""))
    pinnet = {}
    nets = []
    for n in root.iter("net"):
        name = n.get("name")
        nets.append(name)
        for node in n.iter("node"):
            pinnet[(node.get("ref"), node.get("pin"))] = name
    return comps, pinnet, nets


def pad_shape(p):
    pos = p.GetPosition()
    cx, cy = pcbnew.ToMM(pos.x) - OX, pcbnew.ToMM(pos.y) - OY
    sz = p.GetSize(pcbnew.F_Cu)
    sx, sy = pcbnew.ToMM(sz.x), pcbnew.ToMM(sz.y)
    ang = p.GetOrientationDegrees()
    shp = p.GetShape(pcbnew.F_Cu)
    if shp == pcbnew.PAD_SHAPE_CIRCLE:
        return R.Shape("circle", cx=cx, cy=cy, r=sx / 2)
    if shp == pcbnew.PAD_SHAPE_OVAL:
        return R.Shape("oval", cx=cx, cy=cy, sx=sx, sy=sy, ang=ang)
    return R.Shape("rect", cx=cx, cy=cy, sx=sx, sy=sy, ang=ang)


def courtyard_box(fp):
    xs, ys = [], []
    for g in fp.GraphicalItems():
        if g.GetLayer() == pcbnew.F_CrtYd:
            bb = g.GetBoundingBox()
            xs += [pcbnew.ToMM(bb.GetLeft()) - OX, pcbnew.ToMM(bb.GetRight()) - OX]
            ys += [pcbnew.ToMM(bb.GetTop()) - OY, pcbnew.ToMM(bb.GetBottom()) - OY]
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def check_overlaps(boxes):
    bad = []
    refs = sorted(boxes)
    for i, a in enumerate(refs):
        for b in refs[i + 1:]:
            A, B = boxes[a], boxes[b]
            if A is None or B is None:
                continue
            if A[0] < B[2] and B[0] < A[2] and A[1] < B[3] and B[1] < A[3]:
                bad.append((a, b))
        A = boxes[a]
        if A and not a.startswith("H") and (A[0] < 0 or A[1] < 0 or A[2] > W or A[3] > H):
            bad.append((a, "MÉP MẠCH"))
    return bad


def add_poly_zone(board, pts, net=None, layer=pcbnew.B_Cu, rule_area=False, name=""):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    if rule_area:
        ls = pcbnew.LSET()
        ls.AddLayer(pcbnew.F_Cu)
        ls.AddLayer(pcbnew.B_Cu)
        z.SetLayerSet(ls)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
    else:
        z.SetNet(net)
        z.SetLocalClearance(mm(0.8))
        z.SetMinThickness(mm(0.8))
        z.SetThermalReliefGap(mm(0.6))
        z.SetThermalReliefSpokeWidth(mm(1.0))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    if name:
        z.SetZoneName(name)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(mm(x + OX), mm(y + OY))
    board.Add(z)
    return z


def add_text(board, text, x, y, size=1.5, layer=pcbnew.F_SilkS, angle=0, thick=0.2):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetPosition(vec(x, y))
    t.SetLayer(layer)
    t.SetMirrored(layer in (pcbnew.B_Cu, pcbnew.B_SilkS))
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(thick))
    t.SetTextAngleDegrees(angle)
    board.Add(t)


def add_line(board, x1, y1, x2, y2, layer=pcbnew.F_SilkS, w=0.3):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(vec(x1, y1))
    s.SetEnd(vec(x2, y2))
    s.SetLayer(layer)
    s.SetWidth(mm(w))
    board.Add(s)


def add_track(board, netobj, net, layer, x1, y1, x2, y2, w):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(vec(x1, y1))
    t.SetEnd(vec(x2, y2))
    t.SetWidth(mm(w))
    t.SetLayer(pcbnew.B_Cu if layer == 0 else pcbnew.F_Cu)
    t.SetNet(netobj[net])
    board.Add(t)


def build():
    t0 = time.time()
    comps, pinnet, nets = read_netlist()
    missing = set(comps) - set(PLACE)
    if missing:
        raise SystemExit(f"chưa có vị trí cho: {sorted(missing)}")
    if PCB.exists():
        PCB.unlink()
    board = pcbnew.NewBoard(str(PCB))
    board.SetCopperLayerCount(2)
    ds = board.GetDesignSettings()
    ds.m_MinClearance = mm(0.6)
    ds.m_TrackMinWidth = mm(0.8)
    ds.m_CopperEdgeClearance = mm(1.0)
    ds.m_HoleClearance = mm(0.3)

    netobj = {}
    for name in nets:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netobj[name] = ni

    # viền mạch
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_RECT)
    s.SetStart(vec(0, 0))
    s.SetEnd(vec(W, H))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(mm(0.1))
    board.Add(s)

    rt = R.Router(W, H, clearance, track_width, edge_clear, MAINS)
    boxes = {}
    groups = {}          # net -> list of pad groups
    pad_item = {}        # "REF.số" -> danh sách Item của pad đó
    pin_keep = []        # (x, y, bán kính, ref): vùng cấm đồng quanh chân không nối của biến áp, xem PIN_KEEP
    for ref, info in comps.items():
        lib, name = info["fp"].split(":")
        fp = pcbnew.FootprintLoad(str(LIB), name)
        if fp is None:
            raise SystemExit(f"không nạp được footprint {name}")
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(info["value"])
        for fid, text in ((pcbnew.FIELD_T_DESCRIPTION, info["desc"]), (pcbnew.FIELD_T_DATASHEET, info["datasheet"])):
            f = fp.GetField(fid)
            f.SetText(text)
            f.SetVisible(False)
        x, y, rot = PLACE[ref]
        fp.SetPosition(vec(x, y))
        fp.SetOrientationDegrees(rot)
        if ref in REF_POS:
            rp = REF_POS[ref]
            fp.Reference().SetPosition(vec(rp[0], rp[1]))
            fp.Reference().SetTextAngleDegrees(rp[2] if len(rp) > 2 else 0)
        if ref in HIDE_REF:
            fp.Reference().SetVisible(False)
        fp.SetPath(pcbnew.KIID_PATH("/" + info["uuid"]))
        fp.SetSheetfile("NILM_Board.kicad_sch")
        fp.SetSheetname("/")
        board.Add(fp)
        boxes[ref] = courtyard_box(fp)
        by_num = {}
        for p in fp.Pads():
            num = p.GetNumber()
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                pos = p.GetPosition()
                hx, hy = pcbnew.ToMM(pos.x) - OX, pcbnew.ToMM(pos.y) - OY
                rt.add(R.Item("hole", R.Shape("circle", cx=hx, cy=hy, r=pcbnew.ToMM(p.GetDrillSize().x) / 2),
                              None, (0, 1), ref, num))
                if ref in PIN_KEEP and hx > HV_EDGE_X:
                    pin_keep.append((hx, hy, PIN_KEEP[ref], ref))
                continue
            net = pinnet.get((ref, num))
            if net is None:
                raise SystemExit(f"pad {ref}.{num} không có trong netlist")
            p.SetNet(netobj[net])
            it = R.Item("pad", pad_shape(p), net, (0, 1), ref, num)
            rt.add(it)
            by_num.setdefault(num, []).append(it)
            pad_item.setdefault(f"{ref}.{num}", []).append(it)
        # nhóm pad nối sẵn bên trong linh kiện: cùng số (nút nhấn) hoặc khai báo trong JUMPER_GROUPS
        used = set()
        for grp in JUMPER_GROUPS.get(ref, []):
            items = [it for n in grp for it in by_num.get(n, [])]
            used.update(grp)
            groups.setdefault(items[0].net, []).append(items)
        for num, items in by_num.items():
            if num in used:
                continue
            groups.setdefault(items[0].net, []).append(items)
        if ref not in NO_BODY and boxes[ref]:
            x0, y0, x1, y1 = boxes[ref]
            rt.add(R.Item("body", R.Shape("rect", cx=(x0 + x1) / 2, cy=(y0 + y1) / 2, sx=x1 - x0, sy=y1 - y0, ang=0),
                          None, (1,), ref))
    for h, rk in HOLE_KEEP.items():
        x, y, _ = PLACE[h]
        rt.add(R.Item("keepout", R.Shape("circle", cx=x, cy=y, r=rk), None, (0, 1), h))
    for x, y, rk, ref in pin_keep:
        rt.add(R.Item("keepout", R.Shape("circle", cx=x, cy=y, r=rk), None, (0, 1), ref))
    for net, x0, y0, x1, y1, _why in ROUTE_GUIDES:
        rt.add(R.Item("guide", R.Shape("rect", cx=(x0 + x1) / 2, cy=(y0 + y1) / 2, sx=x1 - x0, sy=y1 - y0, ang=0),
                      net, (0, 1)))

    bad = check_overlaps(boxes)
    if bad:
        print("CHỒNG LẤN courtyard:", bad)

    # ---- dây 220 V vẽ tay: đặt nguyên vào mạch, đồng thời là vật cản (cách ly 6 mm) cho bộ đi dây hạ áp
    for (net, x1, y1, x2, y2, w) in USER_HV_TRACKS:
        add_track(board, netobj, net, 0, x1, y1, x2, y2, w)
        rt.add(R.Item("track", R.Shape("seg", x1=x1, y1=y1, x2=x2, y2=y2, r=w / 2), net, (0,)))

    # ---- đi dây hạ áp
    fails = []
    for net in ROUTE_ORDER:
        if net not in groups:
            print("bỏ qua net không có pad:", net)
            continue
        ok = rt.route_net(net, groups[net], allow_f=True, start_ref=ROUTE_START.get(net))
        if not ok:
            fails.append(net)
    for a, b in GND_LINKS:          # dây GND bổ sung nơi vùng đồng bị cắt rời
        ok = rt.route_net("GND", [pad_item[a], pad_item[b]], allow_f=True)
        if not ok:
            fails.append(f"GND {a}-{b}")
    for line in rt.log:
        print("  ", line)
    nvia = len(rt.vias)
    print(f"đi dây xong {time.time() - t0:.1f} s: {len(rt.tracks)} đoạn, {nvia} lỗ dây nối "
          f"({nvia // 2} dây nối), lỗi: {fails}")
    # Mỗi đường đi bắt đầu và kết thúc ở lớp B nên lỗ dây nối luôn theo cặp: (vào F.Cu, ra F.Cu) = 1 dây nối.
    jumpers = []
    for k in range(0, nvia - 1, 2):
        (net, x1, y1), (_, x2, y2) = rt.vias[k], rt.vias[k + 1]
        jumpers.append((f"W{k // 2 + 1}", net, x1, y1, x2, y2))
    lines = ["Dây nối (jumper) hàn ở MẶT LINH KIỆN, dây đồng 0,6 mm có bọc (hoặc chân linh kiện thừa).",
             "Toạ độ mạch (mm), gốc ở góc trên-trái, y hướng xuống. Đường đi chi tiết: NILM_LapRap_MatTren.pdf."]
    if not jumpers:
        lines.append("Mạch này KHÔNG cần dây nối nào.")
    for name, net, x1, y1, x2, y2 in jumpers:
        lines.append(f"{name}  net {net:5s}  ({x1:.1f}, {y1:.1f}) -> ({x2:.1f}, {y2:.1f})  "
                     f"khoảng cách 2 lỗ {math.hypot(x2 - x1, y2 - y1):.1f} mm")
    for ln in lines[2:]:
        print("  ", ln)

    for (net, layer, x1, y1, x2, y2, w) in rt.tracks:
        add_track(board, netobj, net, layer, x1, y1, x2, y2, w)
    for (net, x, y) in rt.vias:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(vec(x, y))
        v.SetWidth(mm(R.VIA_D))
        v.SetDrill(mm(R.VIA_DRILL))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(netobj[net])
        board.Add(v)

    # ---- vùng cấm quanh lỗ vít, đổ đồng GND phía hạ áp
    for h, rk in HOLE_KEEP.items():
        x, y, _ = PLACE[h]
        pts = [(x + rk * math.cos(2 * math.pi * k / 24), y + rk * math.sin(2 * math.pi * k / 24)) for k in range(24)]
        add_poly_zone(board, pts, rule_area=True, name=f"cam_dong_{h}")
    for k, (x, y, rk, ref) in enumerate(pin_keep):
        pts = [(x + rk * math.cos(2 * math.pi * i / 24), y + rk * math.sin(2 * math.pi * i / 24)) for i in range(24)]
        add_poly_zone(board, pts, rule_area=True, name=f"cam_dong_chan_{ref}_{k}")
    add_poly_zone(board, [(HV_EDGE_X + 1, 0.5), (W - 0.5, 0.5), (W - 0.5, H - 0.5), (HV_EDGE_X + 1, H - 0.5)],
                  net=netobj["GND"], name="GND_ha_ap")

    # ---- lụa: ranh giới 220 V và nhãn
    for y in range(0, int(H), 4):
        add_line(board, HV_EDGE_X, y + 0.5, HV_EDGE_X, min(y + 2.5, H - 0.5))
    for y, xa, xb in BLOCK_LINES:
        x = xa
        while x < xb:
            add_line(board, x, y, min(x + 2.0, xb), y, w=0.15)
            x += 4.0
    add_text(board, "220 VAC - NGUY HIEM", 23, 95, 1.6)
    # chữ đồng mặt dưới: trên bản in ủi (nhìn từ trên, không lật) chữ phải đọc NGƯỢC; sau khi ủi đọc xuôi từ mặt đồng
    add_text(board, "NILM v1.0 B.Cu", 18, 84, 1.8, layer=pcbnew.B_Cu, thick=0.35)
    for txt, x, y, size, ang in LABELS:
        add_text(board, txt, x, y, size, angle=ang, thick=0.15)
    pads = [it for it in rt.items if it.kind == "pad"]
    for name, net, x1, y1, x2, y2 in jumpers:          # tên dây nối: chỗ trống gần dây nhất, không đè pad
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        off = [(1.8, 0), (-1.8, 0)] if abs(x2 - x1) < abs(y2 - y1) else [(0, 1.6), (0, -1.6)]
        cands = [(px + dx, py + dy) for (px, py) in ((mx, my), (x1, y1), (x2, y2)) for dx, dy in off]
        best = max(cands, key=lambda c: min(float(p.shape.dist(c[0], c[1])) for p in pads)
                   if 2 < c[0] < W - 2 and 2 < c[1] < H - 2 else -9)
        add_text(board, name, best[0], best[1], 1.0, thick=0.15)
    (OUT / "jumpers.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    pcbnew.SaveBoard(str(PCB), board)
    print(f"đã lưu {PCB.name} sau {time.time() - t0:.1f} s")
    preview(rt, boxes, fails)
    return fails, nvia


def preview(rt, boxes, fails):
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("không có PIL, bỏ qua ảnh xem trước")
        return
    S = 8
    img = Image.new("RGB", (int(W * S) + 1, int(H * S) + 1), (250, 250, 245))
    d = ImageDraw.Draw(img)
    hv_fill = (255, 235, 235)
    d.rectangle([0, 0, HV_EDGE_X * S, H * S], fill=hv_fill)
    for ref, b in boxes.items():
        if b:
            d.rectangle([b[0] * S, b[1] * S, b[2] * S, b[3] * S], outline=(170, 170, 170))
            d.text((b[0] * S + 2, b[1] * S + 1), ref, fill=(90, 90, 90))
    col = {0: (200, 80, 20), 1: (30, 90, 220)}
    for it in rt.items:
        if it.kind == "track" and it.net in MAINS:
            s = it.shape
            d.line([s.x1 * S, s.y1 * S, s.x2 * S, s.y2 * S], fill=(200, 0, 0), width=max(int(2 * s.r * S), 1))
    for (net, layer, x1, y1, x2, y2, w) in rt.tracks:
        c = (60, 140, 60) if net == "GND" else col[layer]
        if layer == 1:
            c = (30, 90, 220)
        d.line([x1 * S, y1 * S, x2 * S, y2 * S], fill=c, width=max(int(w * S), 1))
    for it in rt.items:
        if it.kind == "pad":
            s = it.shape
            r = (s.r if s.kind in ("circle", "oval") else min(s.sx, s.sy) / 2)
            d.ellipse([(s.cx - r) * S, (s.cy - r) * S, (s.cx + r) * S, (s.cy + r) * S], fill=(120, 120, 120))
        elif it.kind in ("hole", "keepout"):
            s = it.shape
            d.ellipse([(s.cx - s.r) * S, (s.cy - s.r) * S, (s.cx + s.r) * S, (s.cy + s.r) * S], outline=(0, 0, 0))
    for (net, x, y) in rt.vias:
        r = R.VIA_D / 2
        d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], outline=(30, 90, 220), width=3)
    d.text((10, H * S - 14), f"lỗi: {fails}".encode("ascii", "replace").decode(), fill=(200, 0, 0))
    img.save(OUT / "pcb_preview.png")
    print("ảnh xem trước:", OUT / "pcb_preview.png")


if __name__ == "__main__":
    build()
