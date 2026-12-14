"""Tạo thư viện riêng của dự án: lib/NILM.kicad_sym và lib/NILM.pretty/*.kicad_mod.

Footprint làm cho mạch in 1 mặt ủi tay: pad to (≥ 1,7 mm), lỗ khoan 0,8–1,5 mm, khe giữa 2 pad ≥ 0,6 mm.
Chạy: py -3.11 scripts\\gen_lib.py   (từ thư mục hardware\\NILM_Board)
"""
import sys
import math
import uuid
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "lib"
PRETTY = LIB / "NILM.pretty"
FP_VERSION = "20241229"


def u():
    return str(uuid.uuid4())


def f(x):
    s = f"{x:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


# ---- Mô hình 3D (6/12/2026). Chỉ dùng mô hình có sẵn của KiCad 10 mà chân khớp với pad (đã đo vị trí chân trong
# file STEP). Quy ước của khối (model): toạ độ 3D có +Y hướng LÊN (ngược trục y của mạch in); offset (mm) cộng
# SAU khi xoay; rotate z = +90 là quay cùng chiều kim đồng hồ khi nhìn từ trên.
# Chưa gắn (người dùng chọn để trống tới khi có mô hình đúng): BT1 đế CR2032, J3 KF301, F1 đế cầu chì, RV1 MOV,
# test point, lỗ vít, board Blue Pill, tản nhôm của L7805. Mô hình tự tải hoặc tự vẽ lưu ở lib/NILM.3dshapes/, dùng P3D.
# 10/12/2026: J1 ổ C8 dùng mô hình tự vẽ (scripts/gen_3d.py, chạy trước file này). J2 dùng footprint có sẵn của KiCad
# (Connector_Audio:PJ-307) nên mô hình pj-307.step gắn thẳng trên mạch in, không qua bảng này.
K3D = "${KICAD10_3DMODEL_DIR}"
P3D = "${KIPRJMOD}/lib/NILM.3dshapes"
SOCK20 = f"{K3D}/Connector_PinSocket_2.54mm.3dshapes/PinSocket_1x20_P2.54mm_Vertical.step"
def HDR(n):
    return f"{K3D}/Connector_PinHeader_2.54mm.3dshapes/PinHeader_1x{n:02d}_P2.54mm_Vertical.step"


def mdl(path, off=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    return path, off, scale, rot


MODELS = {
    # 2 hàng rào cái 1x20: mô hình KiCad xếp chân theo trục y, xoay −90 để chân chạy theo trục x như footprint.
    # Hàng B ở y = −15,24 trên mạch in, tức +15,24 theo trục Y của 3D.
    "BluePill_Socket_2x20_P2.54mm_W15.24mm": [mdl(SOCK20, rot=(0, 0, -90)),
                                              mdl(SOCK20, off=(0, 15.24, 0), rot=(0, 0, -90))],
    # Mô hình tụ hoá của KiCad cao bằng đường kính; kéo theo trục z cho đúng tụ thật 13x21 và 5x12 mm.
    "CP_Radial_D13.0mm_P5.00mm": [mdl(f"{K3D}/Capacitor_THT.3dshapes/CP_Radial_D13.0mm_P5.00mm.step",
                                      scale=(1, 1, 21 / 13))],
    "CP_Radial_D5.0mm_P2.50mm": [mdl(f"{K3D}/Capacitor_THT.3dshapes/CP_Radial_D5.0mm_P2.50mm.step",
                                     scale=(1, 1, 12 / 5))],
    # Dùng chung cho tụ gốm C5–C8 và tụ film C9, C10 (C9, C10 thật là tụ film, ảnh 3D chỉ có dáng tụ gốm).
    "C_Disc_P5.00mm": [mdl(f"{K3D}/Capacitor_THT.3dshapes/C_Disc_D5.0mm_W2.5mm_P5.00mm.step")],
    "D_DO-35_P7.62mm": [mdl(f"{K3D}/Diode_THT.3dshapes/D_DO-35_SOD27_P7.62mm_Horizontal.step")],
    # Ổ C8: mô hình VRML tự vẽ theo bản vẽ shop + Qualtek 770W-X2/10, gốc trùng gốc footprint (không cần xoay, dời).
    "IEC_C8_Inlet_RightAngle_P12.2mm": [mdl(f"{P3D}/IEC_C8_Inlet_RightAngle_P12.2mm.wrl")],
    "D_DO-41_P10.16mm": [mdl(f"{K3D}/Diode_THT.3dshapes/D_DO-41_SOD81_P10.16mm_Horizontal.step")],
    "PinHeader_1x02_P2.54mm": [mdl(HDR(2))],
    "PinHeader_1x03_P2.54mm": [mdl(HDR(3))],
    "PinHeader_1x04_P2.54mm": [mdl(HDR(4))],
    "R_Axial_P10.16mm": [mdl(f"{K3D}/Resistor_THT.3dshapes/R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal.step")],
    "R_Axial_P12.70mm": [mdl(f"{K3D}/Resistor_THT.3dshapes/R_Axial_DIN0309_L9.0mm_D3.2mm_P12.70mm_Horizontal.step")],
    "SW_PUSH_6mm": [mdl(f"{K3D}/Button_Switch_THT.3dshapes/SW_PUSH_6mm_H5mm.step")],   # nút thật cao 6, mô hình 5
    "TO-220-3_Vertical": [mdl(f"{K3D}/Package_TO_SOT_THT.3dshapes/TO-220-3_Vertical.step")],
    # Biến áp: mô hình EI30 của KiCad (thân x −3,5..23,5, Y −6..26, z đến 34,7; chân 2 hàng cách 20 mm) kéo giãn
    # thành thân thật theo ảnh shop: 30 x 35 x 32 mm, đặt ở x −4,5..25,5, y −7,5..27,5 như lớp fab. Chân trong mô
    # hình giãn theo (2 hàng cách 22,2 mm, hàng dài 21,9 mm) nên lệch pad tới 1 mm: chỉ để xem thân, không để kiểm chân.
    "Transformer_EI35_2x5_P5.0mm_R21mm": [mdl(f"{K3D}/Transformer_THT.3dshapes/Transformer_CHK_EI30-2VA_1xSec.step",
                                              off=(-4.5 + 3.5 * 30 / 27, -27.5 + 6 * 35 / 32, 0),
                                              scale=(30 / 27, 35 / 32, 32 / 34.7))],
}


def models_for(name):
    """Các khối (model ...) của footprint; bỏ qua mô hình tự tải (P3D) nếu file chưa có."""
    out = []
    for path, off, scale, rot in MODELS.get(name, []):
        if path.startswith("${KIPRJMOD}/") and not (ROOT / path[len("${KIPRJMOD}/"):]).exists():
            print(f"  bỏ qua mô hình chưa có: {path}")
            continue
        xyz = lambda v: " ".join(f(c) for c in v)   # noqa: E731
        out.append(f'\t(model "{path}"\n\t\t(offset (xyz {xyz(off)}))\n\t\t(scale (xyz {xyz(scale)}))\n'
                   f'\t\t(rotate (xyz {xyz(rot)}))\n\t)\n')
    return "".join(out)


class FP:
    def __init__(self, name, descr, tags, ref_at=(0, -3), val_at=(0, 3)):
        self.name = name
        self.items = []
        self.descr = descr
        self.tags = tags
        self.ref_at = ref_at
        self.val_at = val_at

    def line(self, x1, y1, x2, y2, layer="F.SilkS", w=0.12):
        self.items.append(f'\t(fp_line (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) '
                          f'(stroke (width {f(w)}) (type solid)) (layer "{layer}") (uuid "{u()}"))')

    def rect(self, x1, y1, x2, y2, layer="F.SilkS", w=0.12):
        self.items.append(f'\t(fp_rect (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) '
                          f'(stroke (width {f(w)}) (type solid)) (fill no) (layer "{layer}") (uuid "{u()}"))')

    def circle(self, cx, cy, r, layer="F.SilkS", w=0.12):
        self.items.append(f'\t(fp_circle (center {f(cx)} {f(cy)}) (end {f(cx + r)} {f(cy)}) '
                          f'(stroke (width {f(w)}) (type solid)) (fill no) (layer "{layer}") (uuid "{u()}"))')

    def arc(self, sx, sy, mx, my, ex, ey, layer="F.SilkS", w=0.12):
        self.items.append(f'	(fp_arc (start {f(sx)} {f(sy)}) (mid {f(mx)} {f(my)}) (end {f(ex)} {f(ey)}) '
                          f'(stroke (width {f(w)}) (type solid)) (layer "{layer}") (uuid "{u()}"))')

    def poly(self, pts, layer="F.CrtYd", w=0.05):
        xy = " ".join(f"(xy {f(x)} {f(y)})" for x, y in pts)
        self.items.append(f'	(fp_poly (pts {xy}) (stroke (width {f(w)}) (type solid)) (fill no) '
                          f'(layer "{layer}") (uuid "{u()}"))')

    def text(self, s, x, y, layer="F.SilkS", size=1.0, rot=0):
        self.items.append(f'\t(fp_text user "{s}" (at {f(x)} {f(y)} {f(rot)}) (layer "{layer}") (uuid "{u()}") '
                          f'(effects (font (size {f(size)} {f(size)}) (thickness {f(size * 0.15)}))))')

    def pad(self, num, x, y, shape, sx, sy, drill, rot=0):
        self.items.append(f'\t(pad "{num}" thru_hole {shape} (at {f(x)} {f(y)}{" " + f(rot) if rot else ""}) '
                          f'(size {f(sx)} {f(sy)}) (drill {f(drill)}) (layers "*.Cu" "*.Mask") '
                          f'(remove_unused_layers no) (uuid "{u()}"))')

    def npth(self, x, y, d):
        self.items.append(f'\t(pad "" np_thru_hole circle (at {f(x)} {f(y)}) (size {f(d)} {f(d)}) '
                          f'(drill {f(d)}) (layers "*.Cu" "*.Mask") (uuid "{u()}"))')

    def courtyard(self, x1, y1, x2, y2):
        self.rect(x1, y1, x2, y2, "F.CrtYd", 0.05)

    def fab(self, x1, y1, x2, y2):
        self.rect(x1, y1, x2, y2, "F.Fab", 0.1)

    def save(self, attr="through_hole", extra=""):
        """extra: các dòng thêm sau (attr), ví dụ khai báo nhóm pad nối sẵn bên trong linh kiện."""
        rx, ry = self.ref_at
        vx, vy = self.val_at
        body = "\n".join(self.items)
        txt = (f'(footprint "{self.name}"\n\t(version {FP_VERSION})\n\t(generator "nilm_gen_lib")\n'
               f'\t(layer "F.Cu")\n\t(descr "{self.descr}")\n\t(tags "{self.tags}")\n'
               f'\t(property "Reference" "REF**" (at {f(rx)} {f(ry)} 0) (layer "F.SilkS") (uuid "{u()}") '
               f'(effects (font (size 1 1) (thickness 0.15))))\n'
               f'\t(property "Value" "{self.name}" (at {f(vx)} {f(vy)} 0) (layer "F.Fab") (uuid "{u()}") '
               f'(effects (font (size 1 1) (thickness 0.15))))\n'
               f'\t(attr {attr})\n{extra}{body}\n\t(embedded_fonts no)\n{models_for(self.name)})\n')
        (PRETTY / f"{self.name}.kicad_mod").write_text(txt, encoding="utf-8")
        return self.name


def two_pin(name, descr, pitch, pad_d, drill, body_l, body_w, pad1_rect=False, band=False, tags=""):
    fp = FP(name, descr, tags, ref_at=(pitch / 2, -body_w / 2 - 1.6), val_at=(pitch / 2, body_w / 2 + 1.6))
    fp.pad("1", 0, 0, "rect" if pad1_rect else "circle", pad_d, pad_d, drill)
    fp.pad("2", pitch, 0, "circle", pad_d, pad_d, drill)
    x1, x2 = (pitch - body_l) / 2, (pitch + body_l) / 2
    fp.rect(x1, -body_w / 2, x2, body_w / 2)
    fp.fab(x1, -body_w / 2, x2, body_w / 2)
    if band:
        fp.line(x1 + 0.6, -body_w / 2, x1 + 0.6, body_w / 2, w=0.4)
    fp.courtyard(min(-pad_d / 2, x1) - 0.4, -max(pad_d, body_w) / 2 - 0.4,
                 max(pitch + pad_d / 2, x2) + 0.4, max(pad_d, body_w) / 2 + 0.4)
    return fp.save()


def radial_cap(name, descr, pitch, dia, pad_d, drill):
    fp = FP(name, descr, "CP radial electrolytic", ref_at=(pitch / 2, -dia / 2 - 1.4),
            val_at=(pitch / 2, dia / 2 + 1.4))
    fp.pad("1", 0, 0, "rect", pad_d, pad_d, drill)
    fp.pad("2", pitch, 0, "circle", pad_d, pad_d, drill)
    fp.circle(pitch / 2, 0, dia / 2)
    fp.circle(pitch / 2, 0, dia / 2, "F.Fab", 0.1)
    fp.text("+", -pad_d / 2 - 0.9, -dia / 4 if dia > 6 else -pad_d, size=1.0)
    fp.courtyard(pitch / 2 - dia / 2 - 0.4, -dia / 2 - 0.4, pitch / 2 + dia / 2 + 0.4, dia / 2 + 0.4)
    return fp.save()


def header(n):
    name = f"PinHeader_1x{n:02d}_P2.54mm"
    fp = FP(name, f"Header đực 1x{n}, bước 2,54 mm, pad oval cho mạch ủi", "pin header",
            ref_at=(0, -2.8), val_at=(0, (n - 1) * 2.54 + 2.8))
    for i in range(n):
        fp.pad(str(i + 1), 0, i * 2.54, "rect" if i == 0 else "oval", 2.4, 1.8, 1.0)
    fp.rect(-1.4, -1.4, 1.4, (n - 1) * 2.54 + 1.4)
    fp.courtyard(-1.7, -1.7, 1.7, (n - 1) * 2.54 + 1.7)
    return fp.save()


def main():
    PRETTY.mkdir(parents=True, exist_ok=True)
    made = []

    # Blue Pill trên 2 hàng rào cái, đánh số kiểu DIP (ngược chiều kim đồng hồ khi nhìn từ mặt linh kiện):
    # hàng A (chân 1–20: PB12 … 3V3) ở y = 0, đi từ đầu USB (x = 0) sang đầu SWD;
    # hàng B (chân 21–40: VBAT … GND) ở y = −15,24, đi ngược lại, nên chân 21 (VBAT) đối diện chân 20 (3V3)
    # và chân 40 (GND) đối diện chân 1 (PB12) ở đầu USB, đúng như mạch Blue Pill thật.
    fp = FP("BluePill_Socket_2x20_P2.54mm_W15.24mm",
            "Đế cắm Blue Pill STM32F103C8T6: 2 hàng rào cái 1x20, cách nhau 15,24 mm. Đánh số kiểu DIP: "
            "chân 1 (PB12) và 40 (GND) ở đầu USB, chân 20 (3V3) và 21 (VBAT) ở đầu SWD",
            "STM32 Blue Pill socket", ref_at=(24.13, -20.6), val_at=(24.13, 5.2))
    for i in range(20):
        fp.pad(str(i + 1), i * 2.54, 0, "rect" if i == 0 else "oval", 1.8, 2.4, 1.0)
        fp.pad(str(21 + i), (19 - i) * 2.54, -15.24, "oval", 1.8, 2.4, 1.0)
    fp.rect(-2.55, -19.05, 50.81, 3.81)
    fp.fab(-2.55, -19.05, 50.81, 3.81)
    fp.text("USB", -1.2, -7.62, size=1.0, rot=90)
    fp.text("SWD", 49.6, -7.62, size=1.0, rot=90)
    fp.text("A", -2.0, 2.4, size=0.8)
    fp.text("B", -2.0, -17.6, size=0.8)
    fp.courtyard(-3.1, -19.55, 57.0, 4.3)  # chừa chỗ cắm dây ST-Link ở đầu SWD
    # Chân 3V3 (20, 38) và GND (19, 39, 40) đã nối với nhau trên module Blue Pill: khai báo để KiCad
    # không đòi đi dây đồng giữa chúng (mạch 1 mặt đỡ phải bắc cầu).
    made.append(fp.save(extra='\t(duplicate_pad_numbers_are_jumpers no)\n'
                              '\t(jumper_pad_groups ("20" "38") ("19" "39" "40"))\n'))

    # Biến áp 220VAC/9VAC hàn PCB của Thegioiic, kích thước lấy theo ảnh của shop (6/12/2026), CHƯA đo hàng thật:
    # - thân 30 mm (chiều nối 2 hàng chân) × 35 mm (dọc hàng chân), cao 32 mm; 2 hàng chân cách 21 mm;
    # - sơ cấp 220 V (cuộn đỏ): hàng 3 chân ở 0 – 9,5 – 19 mm, đặt bên trái (phía 220 V của mạch);
    # - thứ cấp 9 V (cuộn xanh): hàng 5 chân bước 5 mm (0 – 20 mm), bên phải.
    # Hai chỗ chưa chắc nên làm pad oval để khoan theo chân thật:
    # - hàng 3 chân có thể nằm ở 0 – 9,5 – 19 hoặc 1 – 10,5 – 20 mm (tuỳ ảnh mặt chân chụp từ phía nào), nên pad
    #   sơ cấp dài theo hàng, tâm ở 0,5 và 19,5; lỗ chân giữa Ø2 ở 10 phủ cả 9,5 và 10,5;
    # - 2 hàng có thể cách 21–22,4 mm (ảnh chụp nghiêng), nên pad thứ cấp dài theo chiều ngang, tâm ở x = 21,7.
    # Chân giữa hàng 220 V và 3 chân giữa hàng 9 V chỉ khoan lỗ, không nối đồng. Bản cũ (R25mm, 6/12/2026 trở về
    # trước) đoán sai: 2 hàng cách 25 mm và hàng 5 chân là sơ cấp.
    tx = 21.7                                                    # tâm pad hàng 9 V
    fp = FP("Transformer_EI35_2x5_P5.0mm_R21mm",
            "Biến áp 220V/9V hàn PCB, thân 30x35x32 mm. Sơ cấp: hàng 3 chân bên trái (pad 1 trên, 2 dưới). "
            "Thứ cấp: hàng 5 chân bước 5 mm bên phải (pad 4 trên, 3 dưới). Pad oval: khoan theo chân thật",
            "transformer EI35 PCB", ref_at=(10.5, -9.5), val_at=(10.5, 29.5))
    fp.pad("1", 0, 0.5, "oval", 3.0, 4.5, 1.3)
    fp.pad("2", 0, 19.5, "oval", 3.0, 4.5, 1.3)
    fp.npth(0, 10, 2.0)
    fp.pad("4", tx, 0, "oval", 4.5, 3.0, 1.3)
    fp.pad("3", tx, 20, "oval", 4.5, 3.0, 1.3)
    for y in (5, 10, 15):
        fp.npth(tx, y, 2.4)
    fp.rect(-4.5, -7.5, 25.5, 27.5)
    fp.fab(-4.5, -7.5, 25.5, 27.5)
    fp.line(10.5, -7.5, 10.5, 27.5, w=0.12)                    # vách ngăn giữa 2 cuộn dây
    fp.text("220V", 4.0, 10, size=1.2, rot=90)
    fp.text("9V", 17.0, 10, size=1.2, rot=90)
    fp.courtyard(-5.0, -8.0, 26.0, 28.0)
    made.append(fp.save())

    # Đế cầu chì 5x20 hàn PCB (BLX-B): pad oval dài theo trục để chịu sai lệch khoảng cách chân 22–23 mm.
    fp = FP("Fuseholder_5x20_BLX-B_P22.6mm",
            "Đế cầu chì 5x20 có nắp, hàn PCB. Pad oval 5x3 mm để chịu sai lệch chân; đo hàng thật trước khi ủi",
            "fuse holder 5x20", ref_at=(11.3, -6.0), val_at=(11.3, 6.0))
    fp.pad("1", 0, 0, "oval", 5.0, 3.0, 1.5)
    fp.pad("2", 22.6, 0, "oval", 5.0, 3.0, 1.5)
    fp.rect(-3.9, -4.6, 26.5, 4.6)
    fp.fab(-3.9, -4.6, 26.5, 4.6)
    fp.courtyard(-4.4, -5.1, 27.0, 5.1)
    made.append(fp.save())

    # Domino KF301-2P bước 5,08 (dây luồn vào từ phía y âm).
    fp = FP("TerminalBlock_KF301-2P_P5.08mm", "Domino KF301 2 chân bước 5,08 mm, 300 V 10 A",
            "terminal block KF301", ref_at=(2.54, -5.4), val_at=(2.54, 5.2))
    fp.pad("1", 0, 0, "rect", 2.5, 2.5, 1.3)
    fp.pad("2", 5.08, 0, "circle", 2.5, 2.5, 1.3)
    fp.rect(-2.54, -4.1, 7.62, 3.6)
    fp.line(-2.54, -3.3, 7.62, -3.3, w=0.3)
    fp.fab(-2.54, -4.1, 7.62, 3.6)
    fp.courtyard(-3.0, -4.6, 8.1, 4.1)
    made.append(fp.save())

    # Ổ cắm AC hình số 8 (IEC C8) hàn PCB 90° (10/12/2026, thay domino J1). Số liệu theo bản vẽ Thegioiic:
    # mặt bích 21,8 x 15 mm, thân 18,4 x 13,4 mm, 2 chân dẹt 1,2 x 0,6 mm cách nhau 12,2 mm (tâm chân; số 12,6 trên
    # hình nhìn trước là đo lệch ra 2 bên, người dùng xác nhận), chân dài 4,2 mm dưới thân. Mặt bích thấp hơn đáy
    # thân khoảng 1,2 mm (15 − 13,4 và 4,2 − 3) nên mặt bích phải nằm NGOÀI mép mạch.
    # Bản vẽ KHÔNG có khoảng cách mặt bích → hàng chân và chiều sâu thân: CHƯA ĐO [Ước đoán]. Vì vậy đặt chân sát mép
    # nhất mà luật 220 V cho phép (tâm pad cách mép 4,5 mm, mép pad cách mép mạch 2,5 mm): chân thật nằm sâu hơn thì
    # thân ổ chìa ra ngoài mép mạch, không đè lên F1. Lớp F.Fab vẽ thân theo giả định mặt bích cách hàng chân 8 mm.
    # Gốc footprint = pad 1 (N); pad 2 (L) ở trên 12,2 mm; miệng ổ quay về phía x âm (ra mép mạch).
    c8_p, c8_d, c8_back = 12.2, 8.0, 1.5        # bước chân; mặt bích → hàng chân (giả định); thân sau hàng chân
    c8_cy = -c8_p / 2
    fp = FP("IEC_C8_Inlet_RightAngle_P12.2mm",
            "Ổ cắm AC hình số 8 (IEC C8) hàn PCB 90 độ, 2,5 A 250 V. Pad 1 = N, pad 2 = L, chân cách 12,2 mm. "
            "Mặt bích nằm ngoài mép mạch; khoảng cách mặt bích tới chân CHƯA ĐO",
            "IEC 60320 C8 inlet figure 8 mains", ref_at=(4.8, c8_cy), val_at=(-c8_d / 2, c8_cy))
    fp.pad("1", 0, 0, "oval", 4.0, 3.2, 1.6)
    fp.pad("2", 0, -c8_p, "oval", 4.0, 3.2, 1.6)
    fp.rect(-c8_d, c8_cy - 9.2, c8_back, c8_cy + 9.2, "F.Fab", 0.1)                 # thân 18,4 mm
    fp.rect(-c8_d - 2.36, c8_cy - 10.9, -c8_d, c8_cy + 10.9, "F.Fab", 0.1)          # mặt bích 21,8 mm
    fp.text("C8 220V", -c8_d / 2, c8_cy + 4.0, layer="F.Fab", size=1.0, rot=90)
    # lụa: phần thân nằm trên mạch khi đặt pad cách mép 4,5 mm (x ≥ −4); cạnh sau vẽ lùi ra x = 2,6 cho khỏi đè pad
    fp.line(-4.0, c8_cy - 9.2, 2.6, c8_cy - 9.2)
    fp.line(-4.0, c8_cy + 9.2, 2.6, c8_cy + 9.2)
    fp.line(2.6, c8_cy - 9.2, 2.6, c8_cy + 9.2)
    fp.text("N", 4.2, 0, size=1.2)
    fp.text("L", 4.2, -c8_p, size=1.2)
    fp.courtyard(-c8_d - 2.86, c8_cy - 11.4, 3.1, c8_cy + 11.4)
    made.append(fp.save())

    made.append(two_pin("R_Axial_P10.16mm", "Điện trở 1/4 W, bước 10,16 mm, pad 2,0 mm", 10.16, 2.0, 0.8, 6.3, 2.5,
                        tags="resistor axial"))
    made.append(two_pin("R_Axial_P12.70mm", "Điện trở 1/2 W, bước 12,7 mm, pad 2,0 mm", 12.7, 2.0, 0.9, 9.0, 3.2,
                        tags="resistor axial"))
    made.append(two_pin("D_DO-41_P10.16mm", "Diode DO-41 (1N4007), bước 10,16 mm; pad 1 = catốt", 10.16, 2.2, 1.1,
                        5.2, 2.7, pad1_rect=True, band=True, tags="diode DO-41"))
    made.append(two_pin("D_DO-35_P7.62mm", "Diode DO-35 (1N4148), bước 7,62 mm; pad 1 = catốt", 7.62, 2.0, 0.8,
                        4.0, 2.0, pad1_rect=True, band=True, tags="diode DO-35"))
    made.append(two_pin("C_Disc_P5.00mm", "Tụ gốm, bước 5 mm (bẻ chân nếu tụ bước 2,54)", 5.0, 2.0, 0.8, 5.0, 2.6,
                        tags="capacitor ceramic"))
    made.append(two_pin("MOV_Disc_D9mm_P5.00mm", "Varistor đĩa 07D (đường kính ~9 mm), bước 5 mm", 5.0, 2.4, 1.0,
                        9.0, 4.5, tags="varistor MOV"))
    made.append(radial_cap("CP_Radial_D5.0mm_P2.50mm", "Tụ hóa D5 mm, bước 2,5 mm", 2.5, 5.0, 1.7, 0.8))
    made.append(radial_cap("CP_Radial_D13.0mm_P5.00mm", "Tụ hóa D13 mm, bước 5 mm", 5.0, 13.0, 2.4, 1.0))

    # TO-220 đứng; tản nhôm kẹp 20x15x10 nằm sau lưng (phía y âm).
    fp = FP("TO-220-3_Vertical", "TO-220-3 đứng, pad oval; chừa chỗ tản nhôm kẹp 15x10 mm phía sau",
            "TO-220 vertical", ref_at=(2.54, 3.2), val_at=(2.54, -15.0))
    for i in range(3):
        fp.pad(str(i + 1), i * 2.54, 0, "rect" if i == 0 else "oval", 1.9, 2.6, 1.1)
    fp.rect(-2.46, -3.27, 7.54, 1.53)
    fp.line(-2.46, -1.87, 7.54, -1.87)
    fp.rect(-4.96, -13.4, 10.04, -3.4, "F.Fab", 0.1)
    fp.text("HS", 2.54, -8.4, layer="F.Fab", size=1.0)
    fp.courtyard(-5.2, -13.7, 10.3, 2.0)
    made.append(fp.save())

    # Nút 6x6 mm: 2 chân cách 6,5 mm (2 bên thân) là cùng 1 lá kim loại, luôn nối với nhau; nhấn thì nối 2 lá
    # (cách 4,5 mm). Giống Omron B3F và footprint SW_PUSH_6mm của KiCad. Sửa 6/12/2026: bản cũ cho cùng số 2 chân
    # cách 4,5 mm, làm chân BTN nối thẳng xuống GND qua lá kim loại (nút luôn ở trạng thái nhấn).
    fp = FP("SW_PUSH_6mm", "Nút nhấn 6x6 mm 4 chân; 2 chân cùng số (cách 6,5 mm) nối sẵn bên trong", "push button",
            ref_at=(3.25, -2.2), val_at=(3.25, 6.7))
    fp.pad("1", 0, 0, "circle", 2.2, 2.2, 1.0)
    fp.pad("1", 6.5, 0, "circle", 2.2, 2.2, 1.0)
    fp.pad("2", 0, 4.5, "circle", 2.2, 2.2, 1.0)
    fp.pad("2", 6.5, 4.5, "circle", 2.2, 2.2, 1.0)
    fp.rect(0.25, -0.75, 6.25, 5.25)
    fp.circle(3.25, 2.25, 1.7)
    fp.courtyard(-1.5, -1.5, 8.0, 6.0)
    made.append(fp.save(extra="\t(duplicate_pad_numbers_are_jumpers yes)\n"))

    for n in (2, 3, 4):
        made.append(header(n))

    # Đế pin CR2032 xuyên lỗ nằm ngang (Thegioiic "Đế Pin CR2032 3V Xuyên Lỗ", 24,3 x 22,1 x 8,7 mm, kiểu BS-7):
    # pad 1 (+) ở tai kẹp, pad 2 (−) ở lò xo đáy gần mép đối diện. Đế cùng kiểu có khoảng chân 20,5–20,8 mm
    # (Keystone 103: 20,49; MYOUNG BS-07: 20,8) nên lấy 20,6 và làm pad oval 4,2 mm dọc trục: khoan lệch được
    # ±0,6 mm. PHẢI đo đế thật trước khi ủi. Thân tròn Ø 22,1 mm, tâm cách pad 1 12,2 mm.
    p, cx, r = 20.6, 12.2, 11.05
    fp = FP("BatteryHolder_CR2032_THT_P20.6mm",
            "Đế pin CR2032 xuyên lỗ 2 chân (kiểu BS-7), khoảng chân 20,6 mm (đế thật 20,5–20,8: đo trước khi ủi)",
            "battery holder CR2032 coin cell THT", ref_at=(cx, 0), val_at=(cx, 3.0))
    fp.pad("1", 0, 0, "rect", 4.2, 2.8, 1.5)
    fp.pad("2", p, 0, "oval", 4.2, 2.8, 1.5)
    ys = 3.4                                   # chỗ hở của vòng lụa quanh tai kẹp (pad 1)
    xs = cx - math.sqrt((r + 0.15) ** 2 - ys ** 2)
    fp.arc(xs, -ys, cx + r + 0.15, 0, xs, ys)
    fp.circle(cx, 0, r, "F.Fab", 0.1)
    fp.rect(-0.85, -3.15, cx - r + 0.3, 3.15, "F.Fab", 0.1)
    fp.text("+", 3.6, -2.4, size=1.2)
    fp.text("CR2032", cx, -3.2, layer="F.Fab", size=1.0)
    rc, yt = r + 0.55, 3.9                     # vỏ cấm: vòng tròn thân + tai kẹp
    a0 = math.atan2(yt, -math.sqrt(rc ** 2 - yt ** 2))
    pts = [(cx - math.sqrt(rc ** 2 - yt ** 2), yt), (-2.6, yt), (-2.6, -yt), (cx - math.sqrt(rc ** 2 - yt ** 2), -yt)]
    n = 48
    for i in range(1, n):
        a = -a0 + (2 * a0) * i / n             # từ góc −a0 đi qua 0 (phía pad 2) tới +a0
        pts.append((cx + rc * math.cos(a), rc * math.sin(a)))
    fp.poly(pts)
    made.append(fp.save())

    fp = FP("TestPoint_THT_D2.5mm", "Điểm đo: pad 2,5 mm, lỗ 1,0 mm (cắm que đo hoặc hàn khuyên dây)",
            "test point", ref_at=(0, -2.4), val_at=(0, 2.4))
    fp.pad("1", 0, 0, "circle", 2.5, 2.5, 1.0)
    fp.circle(0, 0, 1.6)
    fp.courtyard(-1.9, -1.9, 1.9, 1.9)
    made.append(fp.save())

    fp = FP("MountingHole_3.2mm_M3", "Lỗ bắt vít M3, không mạ; vùng cấm đồng bán kính 4 mm", "mounting hole M3",
            ref_at=(0, -4.6), val_at=(0, 4.6))
    fp.npth(0, 0, 3.2)
    fp.circle(0, 0, 3.0)
    fp.circle(0, 0, 4.0, "F.CrtYd", 0.05)
    made.append(fp.save("exclude_from_pos_files exclude_from_bom"))

    write_symbol_lib()
    print(f"{len(made)} footprint -> {PRETTY}")
    for m in made:
        print("  NILM:" + m)


# Blue Pill: hàng A (đầu USB → đầu SWD) và hàng B, đúng thứ tự in trên module.
ROW_A = ["PB12", "PB13", "PB14", "PB15", "PA8", "PA9", "PA10", "PA11", "PA12", "PA15",
         "PB3", "PB4", "PB5", "PB6", "PB7", "PB8", "PB9", "5V", "GND", "3V3"]
ROW_B = ["VBAT", "PC13", "PC14", "PC15", "PA0", "PA1", "PA2", "PA3", "PA4", "PA5",
         "PA6", "PA7", "PB0", "PB1", "PB10", "PB11", "NRST", "3V3", "GND", "GND"]


def write_symbol_lib():
    pins = []
    for i, name in enumerate(ROW_A):
        y = 24.13 - i * 2.54
        pins.append(f'\t\t\t(pin passive line (at -17.78 {f(y)} 0) (length 5.08) '
                    f'(name "{name}" (effects (font (size 1.27 1.27)))) '
                    f'(number "{i + 1}" (effects (font (size 1.27 1.27)))))')
    for i, name in enumerate(ROW_B):
        y = 24.13 - (19 - i) * 2.54  # hàng B đi ngược: GND (40) ở đầu USB, VBAT (21) ở đầu SWD
        pins.append(f'\t\t\t(pin passive line (at 17.78 {f(y)} 180) (length 5.08) '
                    f'(name "{name}" (effects (font (size 1.27 1.27)))) '
                    f'(number "{21 + i}" (effects (font (size 1.27 1.27)))))')
    sym = f'''(kicad_symbol_lib
	(version 20241209)
	(generator "nilm_gen_lib")
	(symbol "BluePill_STM32F103C8"
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(duplicate_pin_numbers_are_jumpers no)
		(jumper_pin_groups ("20" "38") ("19" "39" "40"))
		(property "Reference" "U" (at 0 29.21 0) (effects (font (size 1.27 1.27))))
		(property "Value" "BluePill_STM32F103C8" (at 0 -29.21 0) (effects (font (size 1.27 1.27))))
		(property "Footprint" "NILM:BluePill_Socket_2x20_P2.54mm_W15.24mm" (at 0 -31.75 0) (effects (font (size 1.27 1.27)) (hide yes)))
		(property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
		(property "Description" "Module Blue Pill STM32F103C8T6 cắm trên 2 hàng rào cái 1x20. Hàng A = chân 1-20 (PB12 ở đầu USB), hàng B = chân 21-40 (VBAT ở đầu SWD), đánh số kiểu DIP" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
		(symbol "BluePill_STM32F103C8_0_1"
			(rectangle (start -12.7 26.67) (end 12.7 -26.67) (stroke (width 0.254) (type default)) (fill (type background)))
			(text "USB" (at 0 24.13 0) (effects (font (size 1.27 1.27))))
			(text "SWD" (at 0 -24.13 0) (effects (font (size 1.27 1.27))))
		)
		(symbol "BluePill_STM32F103C8_1_1"
{chr(10).join(pins)}
		)
		(embedded_fonts no)
	)
)
'''
    (LIB / "NILM.kicad_sym").write_text(sym, encoding="utf-8")
    print(f"symbol -> {LIB / 'NILM.kicad_sym'}")


if __name__ == "__main__":
    main()
