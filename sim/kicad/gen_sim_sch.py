"""Tạo 3 project KiCad chỉ để mô phỏng phần analog của bo NILM (mở bằng KiCad 10 → Inspect → Simulator).

    01_KenhAp/      T1 + phân áp + VMID_V + lọc + diode kẹp
    02_KhoiNguon/   cầu chì + T2 + cầu diode + tụ lọc + L7805 + tải
    03_KenhDong/    nguồn dòng thay CT + burden + lọc + VMID_I + diode kẹp

Giá trị linh kiện và tên net lấy theo schematic chính (hardware/NILM_Board). Mô hình giống
sim/ngspice/run_ngspice.py, nên số đo khớp bảng mong đợi trong docs/03_HuongDan_MoPhong_Proteus.md.

Chạy:  python sim/kicad/gen_sim_sch.py
Script ghi .kicad_sch, .kicad_pro, nilm_sim.lib vào từng thư mục, nâng định dạng bằng kicad-cli,
chạy ERC, xuất netlist SPICE và chạy thử ngspice để kiểm số.
"""
import atexit
import json
import math
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "hardware" / "NILM_Board" / "scripts"))
from sexpr import Q, dumps, find, find_all, new_uuid, parse  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
KILIB = Path(r"E:\Kicad\share\kicad\symbols")
KICLI = Path(r"E:\Kicad\bin\kicad-cli.exe")

SIMLIB = """* Mô hình mô phỏng cho bo NILM (giống sim/ngspice/run_ngspice.py). Thông số biến áp: docs/03 mục 2.
.model D1N4148 D(IS=4.352n N=1.906 RS=0.6458 BV=110 IBV=0.0001 CJO=7.048p VJ=0.869 M=0.03 FC=0.5 TT=3.48n)
.model D1N4007 D(IS=7.02767n RS=0.0341512 N=1.80803 EG=1.05743 XTI=5 BV=1000 IBV=5e-08 CJO=1e-11 VJ=0.7 M=0.5 FC=0.5 TT=1e-07)

* Biến áp 220 V / 9 V 200 mA: 2 cuộn ghép. ls = điện cảm thứ cấp (0.125 H -> 11 V không tải ở 220 V)
* CW = điện dung vòng dây thứ cấp. Ở 50 Hz là 3,2 MOhm nên không đổi số đo, nhưng thiếu nó thì lúc diode cầu ngắt,
* điện cảm rò dao động ở tần số MHz và ngspice hay dừng với lỗi "Timestep too small".
.subckt TRAN P1 P2 S1 S2 params: ls=0.125 lp=50 rp=1k rs=5
RP P1 PI {rp}
LP PI P2 {lp}
RS S1 SI {rs}
LS SI S2 {ls}
KT LP LS 0.999
CW S1 S2 1n
.ends TRAN

* L7805 mô hình hành vi: ra min(5 V, Vin - 2 V), dòng vào = dòng ra + 5 mA tĩnh
.subckt L7805 IN GND OUT
BREG OI GND V = min(5.0, max(V(IN,GND)-2.0, 0))
VSNS OI OUT 0
FIN IN GND VSNS 1
BIQ IN GND I = 5m*min(1, max(V(IN,GND), 0))
.ends L7805

* Lưới điện: vpk = biên độ đỉnh (V), tcut = thời điểm mất điện (s); 100 = không mất điện
.subckt MAINS L N params: vpk=311 tcut=100
BAC L N V = {vpk}*sin(2*3.14159265358979*50*time)*u({tcut}-time)
.ends MAINS
"""


# ------------------------------------------------------------------ mô tả 3 mạch
def lib(name, pins, params=None):
    d = {"Sim.Library": "nilm_sim.lib", "Sim.Name": name, "Sim.Pins": pins}
    if params:
        d["Sim.Params"] = params
    return d


def vdc(v):
    return {"Sim.Device": "V", "Sim.Type": "DC", "Sim.Pins": "1=+ 2=-", "Sim.Params": f"dc={v}"}


D4148 = lib("D1N4148", "1=K 2=A")
D4007 = lib("D1N4007", "1=K 2=A")
TRAN = lambda ls: lib("TRAN", "1=P1 2=P2 3=S1 4=S2", f"ls={ls}")  # noqa: E731
MAINS = lambda vpk, tcut=100: lib("MAINS", "1=L 2=N", f"vpk={vpk} tcut={tcut}")  # noqa: E731
VSIN, VDC, ISIN = "Simulation_SPICE:VSIN", "Simulation_SPICE:VDC", "Simulation_SPICE:ISIN"
R, C, CP, D = "Device:R", "Device:C", "Device:C_Polarized", "Device:D"
TR, FUSE, REG = "Device:Transformer_1P_1S", "Device:Fuse", "Regulator_Linear:L7805"

# Mỗi mạch gồm:
#   parts:  (ký hiệu, lib_id, giá trị, x, y, góc xoay, {chân: net}, trường Sim[, tùy chọn])
#           tùy chọn: excl = loại khỏi mô phỏng; chu = chỗ ghi tên/giá trị: phai, trai, ngang, tren_duoi, u1
#           {chân: net} dùng để KIỂM: script dò dây và dừng nếu chân nào không nằm đúng net.
#   Tọa độ (mm) ở đây chưa cộng DX: khi vẽ, mọi x được cộng thêm DX = 12,7 mm (xem build()).
#   wires:  đường gấp khúc, chỉ đoạn ngang/dọc. Điểm là (x, y) (mm) hoặc "KÝHIỆU.chân".
#           Chỗ rẽ nhánh phải là một điểm của đường gấp khúc thì mới được nối (chấm nối tự thêm).
#   labels: (net, x, y): tên net ghi trên dây, đặt tại điểm nằm trên dây.
#   power:  (net, điểm): GND, +3V3, +5V; FLAG_LEN / FLAG_XUONG = PWR_FLAG chĩa lên / xuống.
CIRCUITS = {
    "01_KenhAp": dict(
        title="Mô phỏng kênh đo áp (B) – T1, phân áp 180k/12k, VMID_V, lọc 10 nF, diode kẹp",
        tran=".tran 10u 0.6 0 10u",
        parts=[
            ("G1", VSIN, "LƯỚI 220V", 30.48, 81.28, 0, {"1": "L", "2": "N"}, MAINS(311), {"chu": "trai"}),
            ("R91", R, "100Meg", 45.72, 93.98, 0, {"1": "N", "2": "GND"}, {}),
            ("T1", TR, "220V/9V", 71.12, 81.28, 0, {"1": "L", "2": "N", "3": "S2", "4": "V_SEC"},
             lib("TRAN", "1=P1 2=P2 3=S2 4=S1", "ls=0.125")),
            ("V91", VDC, "0V", 81.28, 96.52, 0, {"1": "S2", "2": "GND"}, vdc(0)),
            ("R1", R, "180k", 96.52, 76.2, 90, {"1": "V_SEC", "2": "ADC_V"}, {}),
            ("C9", C, "10n", 109.22, 91.44, 0, {"1": "ADC_V", "2": "GND"}, {}),
            ("D5", D, "1N4148", 119.38, 64.77, 270, {"1": "+3V3", "2": "ADC_V"}, D4148),
            ("D6", D, "1N4148", 119.38, 91.44, 270, {"1": "ADC_V", "2": "GND"}, D4148),
            ("R2", R, "12k", 134.62, 76.2, 90, {"1": "ADC_V", "2": "VMID_V"}, {}),
            ("R5", R, "10k", 152.4, 64.77, 0, {"1": "+3V3", "2": "VMID_V"}, {}),
            ("R6", R, "10k", 152.4, 91.44, 0, {"1": "VMID_V", "2": "GND"}, {}),
            ("C3", CP, "100u", 165.1, 91.44, 0, {"1": "VMID_V", "2": "GND"}, {}),
            ("V92", VDC, "3V3", 180.34, 81.28, 0, {"1": "+3V3", "2": "GND"}, vdc(3.3)),
        ],
        wires=[
            ["G1.1", "T1.1"],
            ["G1.2", "T1.2"],
            [(45.72, 86.36), "R91.1"],
            ["T1.3", "V91.1"],
            ["V91.2", (81.28, 106.68), (180.34, 106.68), "V92.2"],      # thanh GND
            ["T1.4", "R1.1"],
            ["R1.2", "R2.1"],                                             # ADC_V
            [(109.22, 76.2), "C9.1"], ["C9.2", (109.22, 106.68)],
            ["D5.2", (119.38, 76.2), "D6.1"], ["D6.2", (119.38, 106.68)],
            ["D5.1", (119.38, 55.88), (180.34, 55.88), "V92.1"],         # thanh +3V3
            ["R2.2", (165.1, 76.2), "C3.1"],                              # VMID_V
            ["R5.1", (152.4, 55.88)], ["R5.2", (152.4, 76.2), "R6.1"], ["R6.2", (152.4, 106.68)],
            ["C3.2", (165.1, 106.68)],
        ],
        labels=[("L", 45.72, 76.2), ("N", 53.34, 86.36), ("S2", 81.28, 88.9), ("V_SEC", 83.82, 76.2),
                ("ADC_V", 121.92, 76.2), ("VMID_V", 139.7, 76.2)],
        power=[("GND", "R91.2"), ("GND", (134.62, 106.68)), ("+3V3", (134.62, 55.88)),
               ("FLAG_LEN", (167.64, 55.88)), ("FLAG_XUONG", (96.52, 106.68))],
        notes_y=121.92,
        notes=[
            "Linh kiện chỉ có trong mô phỏng: G1 (lưới), R91 100 MΩ (để SPICE có đường DC, ngoài đời không có),",
            "V91 (nguồn 0 V để đo dòng trên dây T1 → GND), V92 (thay LDO 3,3 V của Blue Pill).",
            "Đo: V(V_SEC), V(ADC_V), V(VMID_V), I(V91). Đọc trong khoảng 0,5–0,6 s (chờ dòng từ hóa của T1 ổn định).",
            "Mong đợi (220 V): ADC_V 0,54–2,48 V; I(V91) 57 µA RMS + 8,4 µA DC; VMID_V 1,608 V; ADC_V trễ V_SEC 120 µs.",
            "Thử: lưới 242 V → G1 vpk=342; biến áp 14 V → T1 ls=0.2025; mất 3,3 V → V92 dc=0. Bảng đầy đủ: docs/03 mục 3.",
        ],
    ),
    "02_KhoiNguon": dict(
        title="Mô phỏng khối nguồn (A) – cầu chì, T2, cầu 1N4007, 2200 µF, L7805, tải",
        tran=".tran 10u 0.6 0 10u",
        parts=[
            ("G1", VSIN, "LƯỚI 220V", 30.48, 81.28, 0, {"1": "L", "2": "N"}, MAINS(311), {"chu": "trai"}),
            ("R91", R, "100Meg", 40.64, 93.98, 0, {"1": "N", "2": "GND"}, {}),
            ("F1", FUSE, "0.2A", 45.72, 76.2, 90, {"1": "L", "2": "L_F"},
             {"Sim.Device": "R", "Sim.Pins": "1=+ 2=-", "Sim.Params": "r=1.5"}),
            ("T2", TR, "220V/9V", 71.12, 81.28, 0, {"1": "L_F", "2": "N", "3": "AC2", "4": "SEC"}, TRAN(0.125)),
            ("V91", VDC, "0V", 91.44, 76.2, 90, {"1": "SEC", "2": "AC1"}, vdc(0)),
            ("D1", D, "1N4007", 111.76, 66.04, 270, {"1": "VRAW", "2": "AC1"}, D4007),
            ("D3", D, "1N4007", 111.76, 86.36, 270, {"1": "AC1", "2": "GND"}, D4007),
            ("D2", D, "1N4007", 127.0, 66.04, 270, {"1": "VRAW", "2": "AC2"}, D4007),
            ("D4", D, "1N4007", 127.0, 86.36, 270, {"1": "AC2", "2": "GND"}, D4007),
            ("R92", R, "1m", 88.9, 107.95, 0, {"1": "AC2", "2": "GND"}, {}, {"excl": True}),
            ("C1", CP, "2200u", 152.4, 68.58, 0, {"1": "VRAW", "2": "C1_ESR"}, {}),
            ("R94", R, "0.05", 152.4, 86.36, 0, {"1": "C1_ESR", "2": "GND"}, {}),
            ("C5", C, "100n", 165.1, 68.58, 0, {"1": "VRAW", "2": "GND"}, {}),
            ("U1", REG, "L7805", 185.42, 55.88, 0, {"1": "VRAW", "2": "GND", "3": "+5V"},
             lib("L7805", "1=IN 2=GND 3=OUT"), {"chu": "u1"}),
            ("C6", C, "100n", 203.2, 68.58, 0, {"1": "+5V", "2": "GND"}, {}),
            ("C2", CP, "100u", 215.9, 68.58, 0, {"1": "+5V", "2": "C2_ESR"}, {}),
            ("R95", R, "0.3", 215.9, 86.36, 0, {"1": "C2_ESR", "2": "GND"}, {}),
            ("R93", R, "50", 228.6, 68.58, 0, {"1": "+5V", "2": "GND"}, {}),
        ],
        wires=[
            ["G1.1", "F1.1"], ["F1.2", "T2.1"],
            ["G1.2", "T2.2"], [(40.64, 86.36), "R91.1"],
            ["T2.4", "V91.1"],
            ["V91.2", (111.76, 76.2)],                                    # AC1 vào nhánh D1/D3
            ["D1.2", (111.76, 76.2), "D3.1"],
            ["D2.2", (127.0, 76.2), "D4.1"],
            ["T2.3", (81.28, 101.6), (139.7, 101.6), (139.7, 76.2), (127.0, 76.2)],   # AC2 vòng dưới cầu
            [(88.9, 101.6), "R92.1"],
            ["D1.1", (111.76, 55.88), "U1.1"], ["D2.1", (127.0, 55.88)],  # thanh VRAW
            ["C1.1", (152.4, 55.88)], ["C1.2", "R94.1"], ["R94.2", (152.4, 109.22)],
            ["C5.1", (165.1, 55.88)], ["C5.2", (165.1, 109.22)],
            ["U1.2", (185.42, 109.22)],
            ["U1.3", (228.6, 55.88), "R93.1"],                            # thanh +5V
            ["C6.1", (203.2, 55.88)], ["C6.2", (203.2, 109.22)],
            ["C2.1", (215.9, 55.88)], ["C2.2", "R95.1"], ["R95.2", (215.9, 109.22)],
            ["R93.2", (228.6, 109.22), (152.4, 109.22)],                  # thanh GND
        ],
        labels=[("L", 35.56, 76.2), ("L_F", 54.61, 76.2), ("N", 50.8, 86.36), ("SEC", 82.55, 76.2),
                ("AC1", 100.33, 76.2), ("AC2", 96.52, 101.6), ("VRAW", 129.54, 55.88),
                ("C1_ESR", 152.4, 77.47), ("C2_ESR", 215.9, 77.47)],
        power=[("GND", "R91.2"), ("GND", "D3.2"), ("GND", "D4.2"), ("GND", "R92.2"), ("GND", (195.58, 109.22)),
               ("+5V", (198.12, 55.88)), ("FLAG_LEN", (144.78, 55.88)), ("FLAG_XUONG", (175.26, 109.22))],
        notes_y=124.46,
        notes=[
            "Linh kiện chỉ có trong mô phỏng: G1 (lưới, tcut = lúc mất điện), R91 100 MΩ, V91 (nguồn 0 V đo dòng thứ cấp),",
            "R93 = tải (50 Ω ≈ 100 mA; 100 Ω ≈ 50 mA), R92 = chỗ chạm AC2–GND (đang loại khỏi mô phỏng). F1 mô phỏng bằng 1,5 Ω.",
            "R94, R95 = ESR của C1, C2 (ngoài đời nằm trong tụ). Không xóa: thiếu ESR thì ngspice hay dừng vì 'Timestep too small'.",
            "Đo: V(VRAW), V(+5V), V(AC1), V(AC2), I(V91), I(D3). Đọc trong khoảng 0,5–0,6 s.",
            "Mong đợi (220 V, 50 Ω): VRAW 10,75–11,05 V, gợn 0,30 V, +5V = 5,00 V, I(D3) đỉnh 0,39 A.",
            "Giữ nguồn: G1 tcut=0.6, sửa .tran thành 1.0 s, đo từ 0,6 s tới lúc +5V < 4,75 V (mong đợi 85–90 ms).",
            "Lỗi nối AC2 xuống GND: bỏ 'Exclude from simulation' của R92 (1 mΩ). Mong đợi I(D3) đỉnh 2,1 A. KHÔNG thử trên mạch thật.",
        ],
    ),
    "03_KenhDong": dict(
        title="Mô phỏng kênh đo dòng (C) – nguồn dòng thay SCT-013, burden 180 Ω, lọc 10k/10 nF, VMID_I",
        tran=".tran 10u 0.2 0 10u",
        parts=[
            ("I1", ISIN, "CT 10A", 40.64, 88.9, 180, {"1": "VMID_I", "2": "CT_P"},
             {"Sim.Device": "I", "Sim.Type": "SIN", "Sim.Pins": "1=+ 2=-", "Sim.Params": "dc=0 ampl=7.071m f=50"},
             {"chu": "trai"}),
            ("R3", R, "180", 55.88, 88.9, 0, {"1": "CT_P", "2": "VMID_I"}, {}),
            ("R4", R, "10k", 76.2, 76.2, 90, {"1": "CT_P", "2": "ADC_I"}, {}),
            ("C10", C, "10n", 99.06, 88.9, 0, {"1": "ADC_I", "2": "GND"}, {}),
            ("D7", D, "1N4148", 109.22, 66.04, 270, {"1": "+3V3", "2": "ADC_I"}, D4148),
            ("D8", D, "1N4148", 109.22, 88.9, 270, {"1": "ADC_I", "2": "GND"}, D4148),
            ("R8", R, "10k", 66.04, 111.76, 0, {"1": "VMID_I", "2": "GND"}, {}),
            ("C4", CP, "100u", 76.2, 111.76, 0, {"1": "VMID_I", "2": "GND"}, {}),
            ("R7", R, "10k", 86.36, 93.98, 0, {"1": "+3V3", "2": "VMID_I"}, {}),
            ("V92", VDC, "3V3", 124.46, 88.9, 0, {"1": "+3V3", "2": "GND"}, vdc(3.3)),
        ],
        wires=[
            ["I1.2", (40.64, 76.2), "R4.1"], ["R3.1", (55.88, 76.2)],                 # CT_P
            ["I1.1", (40.64, 101.6), (86.36, 101.6), "R7.2"], ["R3.2", (55.88, 101.6)],  # VMID_I
            [(66.04, 101.6), "R8.1"], ["R8.2", (66.04, 121.92)],
            [(76.2, 101.6), "C4.1"], ["C4.2", (76.2, 121.92)],
            ["R4.2", (109.22, 76.2)],                                                  # ADC_I
            [(99.06, 76.2), "C10.1"], ["C10.2", (99.06, 121.92)],
            ["D7.2", (109.22, 76.2), "D8.1"], ["D8.2", (109.22, 121.92)],
            ["D7.1", (109.22, 55.88), (124.46, 55.88), "V92.1"],                     # thanh +3V3
            ["V92.2", (124.46, 121.92), (66.04, 121.92)],                             # thanh GND
        ],
        labels=[("CT_P", 63.5, 76.2), ("ADC_I", 86.36, 76.2), ("VMID_I", 43.18, 101.6)],
        power=[("+3V3", "R7.1"), ("+3V3", (114.3, 55.88)), ("GND", (93.98, 121.92)),
               ("FLAG_XUONG", (119.38, 55.88)), ("FLAG_XUONG", (83.82, 121.92))],
        notes_y=134.62,
        notes=[
            "I1 thay biến dòng SCT-013: biên độ ĐỈNH của dòng thứ cấp. 10 A tỉ số 2000 → 7.071m; tỉ số 1800 → 7.857m;",
            "tải 20 W → 61.5u; quá tải 100 A → 70.71m. Sửa ở Sim.Params của I1 (ampl=...). V92 thay LDO 3,3 V.",
            "Đo: V(CT_P), V(ADC_I), V(VMID_I), I(D7), I(D8). Đọc trong khoảng 0,1–0,2 s.",
            "Mong đợi (10 A, tỉ số 2000): ADC_I 0,378–2,922 V quanh 1,65 V; ADC_I trễ dòng I1 102 µs (1,83°).",
            "Quá tải 100 A: ADC_I bị D7, D8 giữ trong −0,61…3,91 V, dòng diode khoảng 1 mA. Bảng đầy đủ: docs/03 mục 5.",
        ],
    ),
}


# ------------------------------------------------------------------ hình học (giống gen_sch.py)
def rot(vx, vy, deg):
    a = math.radians(deg)
    return (round(vx * math.cos(a) - vy * math.sin(a), 4), round(vx * math.sin(a) + vy * math.cos(a), 4))


def pin_end(pos, r, pin):
    px, py, ang = pin
    rx, ry = rot(px, py, r)
    dx, dy = rot(-math.cos(math.radians(ang)), -math.sin(math.radians(ang)), r)
    return (round(pos[0] + rx, 4), round(pos[1] - ry, 4)), (round(dx), round(-dy))


def prop(name, value, x, y, hide=False, justify=None, size=1.27, ang=0):
    eff = ["effects", ["font", ["size", size, size]]]
    if justify:
        eff.append(["justify", justify])
    if hide:
        eff.append(["hide", "yes"])
    return ["property", Q(name), Q(value), ["at", x, y, ang], eff]


def sym_pins(sym):
    pins = {}

    def walk(n):
        for c in n:
            if isinstance(c, list) and c:
                if c[0] == "pin":
                    at = find(c, "at")
                    pins[str(find(c, "number")[1])] = (float(at[1]), float(at[2]), float(at[3]))
                else:
                    walk(c)
    walk(sym)
    return pins


def load_symbols(lib_ids):
    out = {}
    by_lib = {}
    for lid in lib_ids:
        by_lib.setdefault(lid.split(":")[0], set()).add(lid.split(":")[1])
    for lib_name, names in by_lib.items():
        root = parse((KILIB / f"{lib_name}.kicad_sym").read_text(encoding="utf-8"))
        syms = {str(s[1]): s for s in find_all(root, "symbol")}
        for nm in names:
            s = list(syms[nm])
            if find(s, "extends") is not None:
                raise SystemExit(f"{lib_name}:{nm} kế thừa symbol khác")
            s[1] = Q(f"{lib_name}:{nm}")
            out[f"{lib_name}:{nm}"] = s
    return out


# ------------------------------------------------------------------ ghi một project
def K(p):
    return (round(p[0], 3), round(p[1], 3))


def _inside(q, a, b):
    """q nằm hẳn bên trong đoạn ngang/dọc a–b (không tính 2 đầu)."""
    if a[0] == b[0] == q[0]:
        return min(a[1], b[1]) < q[1] < max(a[1], b[1])
    if a[1] == b[1] == q[1]:
        return min(a[0], b[0]) < q[0] < max(a[0], b[0])
    return False


def field_pos(lib_id, x, y, mode):
    """Chỗ ghi Reference, Value, Sim.Params: (x, y, căn lề)."""
    src = lib_id.startswith("Simulation_SPICE")
    if mode in ("phai", "trai"):
        dx = (3.81 if src else 2.54) * (1 if mode == "phai" else -1)
        j = "left" if mode == "phai" else "right"
        return {"Reference": (x + dx, y - 1.27, j), "Value": (x + dx, y + 1.27, j), "Sim": (x + dx, y + 3.81, j)}
    if mode == "ngang":
        dy = 4.45 if src else 2.54
        return {"Reference": (x, y - dy, None), "Value": (x, y + dy, None), "Sim": (x, y + dy + 1.91, None)}
    if mode == "u1":
        return {"Reference": (x, y - 7.62, None), "Value": (x + 2.54, y + 10.16, "left"),
                "Sim": (x + 2.54, y + 12.07, "left")}
    return {"Reference": (x, y - 7.62, None), "Value": (x, y + 7.62, None), "Sim": (x, y + 9.53, None)}


def route(name, spec, pins_of):
    """Tách dây tại mọi điểm nối, dò net, kiểm từng chân. Trả về (đoạn dây, chấm nối, vị trí chân)."""
    pinpos, expect = {}, {}
    for part in spec["parts"]:
        ref, lib_id, _, x, y, r, pins = part[:7]
        for num, pin in pins_of[lib_id].items():
            pinpos[f"{ref}.{num}"] = K(pin_end((x, y), r, pin)[0])
            expect[f"{ref}.{num}"] = pins[num]

    def pt(p):
        return pinpos[p] if isinstance(p, str) else K(p)

    segs = []
    for poly in spec["wires"]:
        ps = [pt(p) for p in poly]
        for a, b in zip(ps, ps[1:]):
            if a[0] != b[0] and a[1] != b[1]:
                raise SystemExit(f"{name}: dây xiên {a} → {b} (chỉ được ngang hoặc dọc)")
            if a != b:
                segs.append((a, b))
    labs = [(n, K((x, y))) for n, x, y in spec["labels"]]
    pwrs = [(n, pt(p)) for n, p in spec["power"]]
    special = {q for s in segs for q in s} | set(pinpos.values()) | {q for _, q in labs} | {q for _, q in pwrs}
    split = []
    for a, b in segs:
        cut = sorted((q for q in special if _inside(q, a, b)), key=lambda q: abs(q[0] - a[0]) + abs(q[1] - a[1]))
        chain = [a, *cut, b]
        split += list(zip(chain, chain[1:]))

    errs = []
    for i, (a, b) in enumerate(split):            # dây cắt chéo nhau hoặc chồng lên nhau
        for c, e in split[i + 1:]:
            ha, hc = a[1] == b[1], c[1] == e[1]
            if ha != hc:
                h, v = ((a, b), (c, e)) if ha else ((c, e), (a, b))
                q = (v[0][0], h[0][1])
                if _inside(q, *h) and _inside(q, *v):
                    errs.append(f"dây cắt nhau tại {q}")
            elif (ha and a[1] == c[1]) or (not ha and a[0] == c[0]):
                k = 0 if ha else 1
                lo, hi = max(min(a[k], b[k]), min(c[k], e[k])), min(max(a[k], b[k]), max(c[k], e[k]))
                if hi > lo:
                    errs.append(f"dây chồng lên nhau {a}–{b} và {c}–{e}")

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
    for n, q in labs + [(n, q) for n, q in pwrs if not n.startswith("FLAG")]:
        root = find_(q)
        if names.setdefault(root, n) != n:
            errs.append(f"net {names[root]} và {n} bị nối vào nhau tại {q}")
    ends = {}
    for s in split:
        for q in s:
            ends[q] = ends.get(q, 0) + 1
    pwr_at = {q for _, q in pwrs}
    for n, q in labs:
        if q not in ends:
            errs.append(f"nhãn {n} tại {q} không nằm trên dây")
    for key, q in pinpos.items():
        if q not in ends and q not in pwr_at:
            errs.append(f"chân {key} chưa nối")
        elif names.get(find_(q)) != expect[key]:
            errs.append(f"chân {key} đang ở net {names.get(find_(q))}, cần {expect[key]}")
    for n, q in pwrs:
        if q not in ends and q not in set(pinpos.values()):
            errs.append(f"{n} tại {q} không nối vào đâu")
    if errs:
        raise SystemExit(f"{name}: bản vẽ sai\n  " + "\n  ".join(errs))
    cnt = dict(ends)
    for q in list(pinpos.values()) + [q for _, q in pwrs]:
        cnt[q] = cnt.get(q, 0) + 1
    juncs = sorted(q for q, n in cnt.items() if n >= 3 and q in ends)
    return split, juncs, labs, pwrs


DX = 12.7   # dời cả mạch sang phải (mm) khi vẽ, để chữ bên trái G1/I1 không chạm khung giấy


def _doi(spec, dx):
    """Cộng dx vào mọi tọa độ x của mạch (linh kiện, dây, nhãn, nguồn)."""
    def p(q):
        return q if isinstance(q, str) else (round(q[0] + dx, 3), q[1])
    s = dict(spec)
    s["parts"] = [(*t[:3], round(t[3] + dx, 3), *t[4:]) for t in spec["parts"]]
    s["wires"] = [[p(q) for q in w] for w in spec["wires"]]
    s["labels"] = [(n, round(x + dx, 3), y) for n, x, y in spec["labels"]]
    s["power"] = [(n, p(q)) for n, q in spec["power"]]
    return s


def build(name, spec, base=None):
    spec = _doi(spec, DX)
    d = (base or HERE) / name
    d.mkdir(parents=True, exist_ok=True)
    root_uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, "nilm-sim/" + name))
    lib_ids = {p[1] for p in spec["parts"]} | {"power:GND", "power:+3V3", "power:+5V", "power:PWR_FLAG"}
    libsyms = load_symbols(lib_ids)
    pins_of = {k: sym_pins(v) for k, v in libsyms.items()}
    split, juncs, labs, pwrs = route(name, spec, pins_of)
    items = []

    def inst(ref):
        return ["instances", ["project", Q(name), ["path", Q("/" + root_uuid), ["reference", Q(ref)], ["unit", 1]]]]

    for i, (net, q) in enumerate(pwrs, 1):
        if net.startswith("FLAG"):
            lib_id, ref, value, r = "power:PWR_FLAG", f"#FLG{i:02d}", "PWR_FLAG", 0 if net == "FLAG_LEN" else 180
            vy = q[1] - 3.81 if r == 0 else q[1] + 3.81
        else:
            lib_id, ref, value, r = f"power:{net}", f"#PWR{i:02d}", net, 0
            vy = q[1] + 3.81 if net == "GND" else q[1] - 3.81
        items.append(["symbol", ["lib_id", Q(lib_id)], ["at", q[0], q[1], r], ["unit", 1],
                      ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"], ["dnp", "no"],
                      ["uuid", new_uuid()],
                      prop("Reference", ref, q[0], q[1], hide=True),
                      prop("Value", value, q[0], vy),
                      prop("Footprint", "", q[0], q[1], hide=True),
                      prop("Datasheet", "", q[0], q[1], hide=True),
                      prop("Description", "", q[0], q[1], hide=True),
                      ["pin", Q("1"), ["uuid", new_uuid()]], inst(ref)])

    for part in spec["parts"]:
        ref, lib_id, value, x, y, r, pins, sim = part[:8]
        opt = part[8] if len(part) > 8 else {}
        dirs = [pin_end((x, y), r, pn)[1] for pn in pins_of[lib_id].values()]
        mode = opt.get("chu") or ("phai" if all(dx == 0 for dx, _ in dirs)
                                  else "ngang" if len(dirs) == 2 and all(dy == 0 for _, dy in dirs) else "tren_duoi")
        fp = field_pos(lib_id, x, y, mode)
        fa = 90 if r in (90, 270) else 0      # góc chữ tính theo hướng symbol: xoay 90/270 thì chữ phải 90 mới nằm ngang
        if r in (90, 180):                    # KiCad lật chữ cho khỏi ngược và đảo luôn căn lề: đảo trước để bù lại
            fp = {k: (a, b, {"left": "right", "right": "left"}.get(j, j)) for k, (a, b, j) in fp.items()}
        node = ["symbol", ["lib_id", Q(lib_id)], ["at", x, y, r], ["unit", 1],
                ["exclude_from_sim", "yes" if opt.get("excl") else "no"], ["in_bom", "yes"], ["on_board", "yes"],
                ["dnp", "no"], ["uuid", Q(str(uuid.uuid5(uuid.NAMESPACE_URL, f"nilm-sim/{name}/{ref}")))],
                prop("Reference", ref, fp["Reference"][0], fp["Reference"][1], justify=fp["Reference"][2], ang=fa),
                prop("Value", value, fp["Value"][0], fp["Value"][1], justify=fp["Value"][2], ang=fa),
                prop("Footprint", "", x, y, hide=True),
                prop("Datasheet", "~", x, y, hide=True),
                prop("Description", "", x, y, hide=True)]
        for k, v in sim.items():
            node.append(prop(k, v, fp["Sim"][0], fp["Sim"][1], hide=k != "Sim.Params", justify=fp["Sim"][2],
                             size=1.0, ang=fa))
        for num in sorted(pins_of[lib_id], key=lambda s: int(s) if s.isdigit() else 0):
            node.append(["pin", Q(num), ["uuid", new_uuid()]])
        node.append(inst(ref))
        items.append(node)

    wires = [["wire", ["pts", ["xy", a[0], a[1]], ["xy", b[0], b[1]]], ["stroke", ["width", 0], ["type", "default"]],
              ["uuid", new_uuid()]] for a, b in split]
    junctions = [["junction", ["at", q[0], q[1]], ["diameter", 0], ["color", 0, 0, 0, 0], ["uuid", new_uuid()]]
                 for q in juncs]
    labels = [["label", Q(n), ["at", q[0], q[1], 0], ["fields_autoplaced", "yes"],
               ["effects", ["font", ["size", 1.27, 1.27]], ["justify", "left", "bottom"]], ["uuid", new_uuid()]]
              for n, q in labs]

    def text(t, x, y, s, sim=True):
        return ["text", Q(t), ["exclude_from_sim", "no" if sim else "yes"], ["at", x, y, 0],
                ["effects", ["font", ["size", s, s], ["thickness", 0.3 if s > 1.5 else 0.15]], ["justify", "left"]],
                ["uuid", new_uuid()]]

    texts = [text(spec["title"], 25.4, 25.4, 2.5, sim=False),
             text("Chạy: Inspect → Simulator → Run. Dùng Probe bấm vào dây để vẽ điện áp, bấm vào chân để vẽ dòng. "
                  "Mô hình ở nilm_sim.lib.", 25.4, 31.75, 1.5, sim=False),
             text(spec["tran"], 25.4, 40.64, 2.0)]
    for i, n in enumerate(spec["notes"]):
        texts.append(text(n, 25.4, spec["notes_y"] + i * 5.08, 1.5, sim=False))

    sch = ["kicad_sch", ["version", 20250114], ["generator", Q("eeschema")], ["generator_version", Q("9.0")],
           ["uuid", Q(root_uuid)], ["paper", Q("A4")],
           ["title_block", ["title", Q(spec["title"].split(" – ")[0])], ["date", Q("2026-12-05")], ["rev", Q("1.1")],
            ["company", Q("HCMUTE – Thiết kế hệ thống nhúng")],
            ["comment", 1, Q("Chỉ để mô phỏng – không dùng làm mạch in")],
            ["comment", 2, Q("Tạo bằng sim/kicad/gen_sim_sch.py – sửa script rồi chạy lại")]],
           ["lib_symbols", *libsyms.values()],
           *junctions, *wires, *labels, *texts, *items,
           ["sheet_instances", ["path", Q("/"), ["page", Q("1")]]],
           ["embedded_fonts", "no"]]
    sch_path = d / f"{name}.kicad_sch"
    sch_path.write_text(dumps(sch) + "\n", encoding="utf-8")
    pro = {"meta": {"filename": f"{name}.kicad_pro", "version": 3},
           "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
           "sheets": [[root_uuid, "Root"]], "boards": [], "text_variables": {}}
    (d / f"{name}.kicad_pro").write_text(json.dumps(pro, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (d / "nilm_sim.lib").write_text(SIMLIB, encoding="utf-8")
    return sch_path


def cli(*args):
    p = subprocess.run([str(KICLI), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout + p.stderr).strip()


# ------------------------------------------------------------------ tự kiểm bằng ngspice
# Mỗi trường hợp: (tên, {ký hiệu: {trường: giá trị}}, khóa trong sim/ngspice/ket_qua.json).
# Sửa đúng trường mà người dùng sửa trong KiCad, xuất netlist bằng kicad-cli rồi chạy ngspice.
KIEM = {
    "01_KenhAp": [
        ("220 V", {}, ("kenh_ap", "220V")),
        ("242 V", {"G1": {"Sim.Params": "vpk=342 tcut=100"}}, ("kenh_ap", "242V")),
        ("biến áp 14 V", {"T1": {"Sim.Params": "ls=0.2025"}}, ("kenh_ap", "220V_bienap14V")),
        ("mất 3,3 V", {"V92": {"Sim.Params": "dc=0"}}, ("kenh_ap", "220V_mat3V3")),
    ],
    "02_KhoiNguon": [
        ("220 V, 100 mA", {}, ("khoi_nguon", "220V_100mA")),
        ("220 V, 50 mA", {"R93": {"Value": "100"}}, ("khoi_nguon", "220V_50mA")),
        ("198 V, 100 mA", {"G1": {"Sim.Params": "vpk=280 tcut=100"}}, ("khoi_nguon", "198V_100mA")),
        ("chạm AC2–GND", {"R92": {"exclude_from_sim": "no"}}, ("khoi_nguon", "loi_AC2_GND_220V_100mA")),
        ("giữ nguồn 220 V, 100 mA", {"G1": {"Sim.Params": "vpk=311 tcut=0.6"}, "#tran": ".tran 10u 1.0 0 10u"},
         ("khoi_nguon", "220V_100mA")),
    ],
    "03_KenhDong": [
        ("10 A, tỉ số 2000", {}, ("kenh_dong", "10A_ti2000")),
        ("20 W, tỉ số 2000", {"I1": {"Sim.Params": "dc=0 ampl=61.49u f=50"}}, ("kenh_dong", "20W_ti2000")),
        ("100 A, tỉ số 2000", {"I1": {"Sim.Params": "dc=0 ampl=70.71m f=50"}}, ("kenh_dong", "100A_ti2000")),
    ],
}


# Ngưỡng sai khác tuyệt đối khi so (mặc định 0,01 cho V, A, mA)
SAN = {"i_gnd_link_uA_rms": 0.5, "lag_adc_vs_vsec_us": 1.0, "lag_us": 1.0}


def _ref(s):
    for p in find_all(s, "property"):
        if str(p[1]).strip('"') == "Reference":
            return str(p[2]).strip('"')


def bien_the(sch, edits, out_dir):
    """Chép schematic sang out_dir, sửa trường theo edits, xuất netlist SPICE. Trả về (đường dẫn .cir, thông báo)."""
    root = parse(sch.read_text(encoding="utf-8"))
    for s in find_all(root, "symbol"):
        if find(s, "lib_id") is None:
            continue
        for k, v in edits.get(_ref(s), {}).items():
            if k == "exclude_from_sim":
                find(s, k)[1] = v
                continue
            for p in find_all(s, "property"):
                if str(p[1]).strip('"') == k:
                    p[2] = Q(v)
                    break
            else:
                raise KeyError(f"{_ref(s)} không có trường {k}")
    if "#tran" in edits:
        for t in find_all(root, "text"):
            if str(t[1]).startswith(".tran"):
                t[1] = Q(edits["#tran"])
    txt = dumps(root)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / sch.name).write_text(txt, encoding="utf-8")
    pro = sch.with_suffix(".kicad_pro")      # thiếu .kicad_pro thì KiCad tìm nilm_sim.lib theo thư mục hiện hành
    (out_dir / pro.name).write_text(pro.read_text(encoding="utf-8"), encoding="utf-8")
    (out_dir / "nilm_sim.lib").write_text(SIMLIB, encoding="utf-8")
    cir = out_dir / "t.cir"
    cir.unlink(missing_ok=True)
    _, msg = cli("sch", "export", "netlist", "--format", "spice", "-o", str(cir), str(out_dir / sch.name))
    return cir, msg


def chay(ng, cir, vectors, tmp):
    """Chạy netlist KiCad bằng ngspice. Đổi tên net cho ngspice đọc được (/ADC_V → adc_v, +5V → p5v),
    thêm .options interp để lấy mẫu đều 10 µs (giống KiCad, không đổi độ chính xác)."""
    t = cir.read_text(encoding="utf-8")
    t = re.sub(r"(?<=\s)/", "", t).replace("+5V", "P5V").replace("+3V3", "P3V3")
    extra = ".options interp\n.save all @d3[id] @d7[id] @d8[id]\n" if "D3 " in t or "D7 " in t else ".options interp\n"
    t = t.replace("\n.end", "\n" + extra + ".end")
    p = Path(tmp) / "k.cir"
    p.write_text(t, encoding="utf-8")
    return ng.run(str(p), vectors, tmp)


def kiem():
    sys.path.insert(0, str(ROOT / "sim" / "ngspice"))
    import tempfile

    import numpy as np
    from run_ngspice import F, NgSpice, fund, lag_deg, rms_ac, window  # noqa: F401

    ref = json.loads((ROOT / "sim" / "ngspice" / "ket_qua.json").read_text(encoding="utf-8"))
    ng = NgSpice()
    tmp = tempfile.mkdtemp(prefix="kicad_sim_")
    atexit.register(shutil.rmtree, tmp, True)        # xóa thư mục tạm cả khi dừng vì lỗi
    worst = 0.0
    for name, cases in KIEM.items():
        sch = HERE / name / f"{name}.kicad_sch"
        print(f"\n{name}")
        for label, edits, (grp, key) in cases:
            cir, msg = bien_the(sch, edits, Path(tmp) / "v")
            if msg or not cir.exists():
                raise SystemExit(f"  {label}: kicad-cli báo: {msg}")
            if name == "01_KenhAp":
                d = window(chay(ng, cir, ["v(v_sec)", "v(adc_v)", "v(vmid_v)", "i(v91)"], tmp), 0.5, 0.6)
                adc = d["v(adc_v)"]
                got = dict(adc_min=adc.min(), adc_max=adc.max(), vmid_dc=d["v(vmid_v)"].mean(),
                           i_gnd_link_uA_rms=rms_ac(d["i(v91)"]) * 1e6,
                           lag_adc_vs_vsec_us=lag_deg(d["time"], d["v(v_sec)"], adc) / 360 / F * 1e6)
            elif name == "02_KhoiNguon" and "#tran" in edits:
                d = chay(ng, cir, ["v(vraw)", "v(p5v)"], tmp)
                t, v5 = d["time"], d["v(p5v)"]
                hold = (t[(t > 0.6) & (v5 < 4.75)][0] - 0.6) * 1e3
                lo, hi = ref[grp][key]["hold_ms_min"], ref[grp][key]["hold_ms_max"]
                ok = lo - 1 <= hold <= hi + 1
                print(f"  {label}: giữ nguồn {hold:.1f} ms (ngspice {lo}–{hi} ms, tùy lúc cắt) "
                      f"{'khớp' if ok else 'LỆCH'}")
                worst = max(worst, 0 if ok else 99)
                continue
            elif name == "02_KhoiNguon":
                d = window(chay(ng, cir, ["v(vraw)", "v(p5v)", "v(ac2)", "@d3[id]"], tmp), 0.5, 0.6)
                got = dict(vraw_max=d["v(vraw)"].max(), vraw_min=d["v(vraw)"].min(), ripple=np.ptp(d["v(vraw)"]),
                           v5_mean=d["v(p5v)"].mean(), ac2_max=d["v(ac2)"].max(), i_d3_pk=d["@d3[id]"].max())
            else:
                d = window(chay(ng, cir, ["v(adc_i)", "v(vmid_i)", "@d7[id]"], tmp), 0.1, 0.2)
                t, adc = d["time"], d["v(adc_i)"]
                got = dict(adc_min=adc.min(), adc_max=adc.max(),
                           lag_us=lag_deg(t, np.sin(2 * np.pi * F * t), adc) / 360 / F * 1e6,
                           i_d7_max_mA=d["@d7[id]"].max() * 1e3)
            parts = []
            for k, v in got.items():
                r0 = ref[grp][key][k]
                tol = max(abs(r0) * 0.02, SAN.get(k, 0.01))   # 2 % hoặc ngưỡng tuyệt đối, lấy cái lớn hơn
                dev = abs(v - r0)
                worst = max(worst, dev / tol)
                parts.append(f"{k} {v:.4g} ({r0}){'' if dev <= tol else ' ← LỆCH'}")
            print(f"  {label}: " + "; ".join(parts))
    print("\nKết luận:", "mọi số khớp ket_qua.json (sai khác ≤ 2 %)" if worst <= 1 else "CÓ SỐ LỆCH, xem dòng ← LỆCH")


def main():
    # --ra <thư mục>: ghi ra chỗ khác (để thử, không đụng file đang mở trong KiCad); khi đó bỏ bước ngspice
    base = Path(sys.argv[sys.argv.index("--ra") + 1]) if "--ra" in sys.argv else None
    dang_mo = [n for n in CIRCUITS if base is None and list((HERE / n).glob("*.lck"))]
    if dang_mo:                                   # kiểm cả 3 trước khi ghi, để không ghi dở một nửa
        raise SystemExit(f"{', '.join(dang_mo)} đang mở trong KiCad (có file .lck). Đóng KiCad, không lưu, rồi chạy lại.")
    for name, spec in CIRCUITS.items():
        p = build(name, spec, base)
        code, out = cli("sch", "upgrade", str(p))
        erc_rpt = p.with_suffix(".erc.rpt")
        cli("sch", "erc", "--severity-error", "--severity-warning", "-o", str(erc_rpt), str(p))
        rpt = erc_rpt.read_text(encoding="utf-8", errors="replace") if erc_rpt.exists() else ""
        m = re.search(r"\*\* ERC messages: (\d+)\s+Errors (\d+)\s+Warnings (\d+)", rpt)
        cir = p.with_suffix(".cir")
        code2, out2 = cli("sch", "export", "netlist", "--format", "spice", "-o", str(cir), str(p))
        print(f"{name}: {len(spec['parts'])} linh kiện; ERC {m.group(0) if m else '(không đọc được)'}; "
              f"netlist SPICE {'OK' if cir.exists() else 'LỖI'}{(' – ' + out2) if out2 else ''}")
        erc_rpt.unlink(missing_ok=True)
    if "--khong-kiem" not in sys.argv and base is None:
        kiem()


if __name__ == "__main__":
    main()
