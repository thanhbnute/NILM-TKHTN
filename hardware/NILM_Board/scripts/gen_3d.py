"""Tạo mô hình 3D tự vẽ (VRML 2.0) cho linh kiện không có mô hình đúng: lib/NILM.3dshapes/*.wrl.

Hiện có: ổ AC hình số 8 J1 (footprint IEC_C8_Inlet_RightAngle_P12.2mm), 10/12/2026.
Chạy: py -3.11 scripts\\gen_3d.py   (từ thư mục hardware\\NILM_Board), rồi chạy gen_lib.py để gắn mô hình vào footprint.

Quy ước VRML của KiCad: 1 đơn vị = 2,54 mm (0,1 inch); gốc = gốc footprint; X theo x của mạch in, Y NGƯỢC y của
mạch in, Z hướng lên từ mặt trên mạch. File .wrl chỉ hiện trong 3D Viewer và ảnh render, KHÔNG có trong file STEP xuất ra.
"""
import math
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "lib" / "NILM.3dshapes"
U = 2.54

BLACK = (0.10, 0.10, 0.11)
HOLE = (0.02, 0.02, 0.02)
METAL = (0.78, 0.78, 0.72)
TIN = (0.86, 0.86, 0.88)


class Model:
    def __init__(self):
        self.shapes = []          # (màu, điểm, mặt)

    def add(self, color, pts, faces):
        self.shapes.append((color, [(x, -y, z) for x, y, z in pts], faces))   # y mạch in → Y của 3D

    def box(self, x0, y0, z0, x1, y1, z1, color):
        p = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        # thứ tự đỉnh tính theo toạ độ mạch in (y xuống); đổi dấu y làm ngược chiều quay nên viết ngược lại ở đây
        faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        self.add(color, p, faces)

    def disc_x(self, x, yc, zc, r, color, n=32):
        """Đĩa tròn nằm trong mặt phẳng x = const, quay mặt về phía x âm (mặt trước ổ)."""
        p = [(x, yc + r * math.cos(2 * math.pi * k / n), zc + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
        self.add(color, p, [tuple(range(n))])

    def quad_x(self, x, y0, z0, y1, z1, color):
        self.add(color, [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], [(0, 1, 2, 3)])

    def write(self, path):
        lines = ["#VRML V2.0 utf8", "# Tạo bằng scripts/gen_3d.py, không sửa tay"]
        for color, pts, faces in self.shapes:
            c = " ".join(f"{v:.3f}" for v in color)
            pt = ", ".join(" ".join(f"{v / U:.5f}" for v in q) for q in pts)
            fi = ", ".join(",".join(str(i) for i in fc) + ",-1" for fc in faces)
            lines.append("Shape {\n  appearance Appearance { material Material { diffuseColor " + c +
                         " specularColor 0.2 0.2 0.2 shininess 0.3 } }\n  geometry IndexedFaceSet { solid FALSE "
                         "creaseAngle 0.5\n    coord Coordinate { point [ " + pt + " ] }\n    coordIndex [ " + fi + " ] } }")
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        print(f"  {path.relative_to(ROOT)}")


def iec_c8():
    """Ổ C8 hàn PCB 90°. Số đo bản vẽ Thegioiic: mặt bích 21,8 x 15, thân 18,4 x 13,4, chân 1,2 x 0,6 cách 12,2,
    dài 4,2 dưới thân, mặt bích thấp hơn đáy thân 1,2. Lấy theo Qualtek 770W-X2/10 (bản gốc mà hàng shop sao chép):
    mặt bích dày 1,7, tổng chiều sâu 14,5. Giả định như lớp F.Fab của footprint: mặt sau mặt bích cách hàng chân
    8 mm [Ước đoán, chưa đo]. Lỗ hình số 8 và 2 chốt Ø2,36 chỉ để nhìn, kích thước gần đúng."""
    m = Model()
    p, d = 12.2, 8.0                       # bước chân; mặt sau mặt bích → hàng chân (giả định như footprint)
    yc = -p / 2                            # tâm ổ theo y của mạch in
    t_fl, depth = 1.7, 14.5                # Qualtek
    xf = -d - t_fl                         # mặt trước ổ
    m.box(xf, yc - 10.9, -1.2, -d, yc + 10.9, 13.8, BLACK)          # mặt bích 21,8 x 15
    m.box(-d, yc - 9.2, 0.0, xf + depth, yc + 9.2, 13.4, BLACK)     # thân 18,4 x 13,4
    zc, a, r = 6.5, 3.0, 2.85              # lỗ hình số 8: 2 vòng bán kính r, tâm cách a về 2 phía
    xs = xf - 0.02
    for s in (-1, 1):
        m.disc_x(xs, yc + s * a, zc, r, HOLE)
        m.disc_x(xs - 0.02, yc + s * a, zc, 1.18, METAL)            # đầu chốt Ø2,36
    m.quad_x(xs, yc - a, zc - 1.6, yc + a, zc + 1.6, HOLE)          # eo giữa 2 vòng
    for y in (0.0, -p):                    # 2 chân dẹt 1,2 x 0,6 dài 4,2 dưới thân
        m.box(-0.6, y - 0.3, -4.2, 0.6, y + 0.3, 0.0, TIN)
    m.write(OUT / "IEC_C8_Inlet_RightAngle_P12.2mm.wrl")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    iec_c8()
