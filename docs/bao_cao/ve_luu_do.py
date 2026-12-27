"""Vẽ sơ đồ khối tổng quát (Hình 3.1) và 8 lưu đồ thuật toán cho báo cáo (PNG 200 dpi).

Nội dung lưu đồ lấy theo firmware v1.2 (App/nilm/nilm_det.c, nilm_core.c, nilm_knn.c, nilm_energy.c,
App/services/svc_meas.c, svc_ui.c, svc_storage.c, App/common/ui_btn.c, App/app/app_main.c) và hằng số trong
App/config/app_config.h. Sửa firmware thì xem lại hình tương ứng.

Chạy:  py -3.11 -I docs/bao_cao/ve_luu_do.py [thư_mục_ra]      (mặc định docs/bao_cao/hinh)
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                   # noqa: E402
from matplotlib.patches import Circle, FancyBboxPatch, Polygon    # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "hinh")
plt.rcParams["font.family"] = "Arial"
plt.rcParams["mathtext.fontset"] = "custom"
plt.rcParams["mathtext.rm"] = "Arial"
plt.rcParams["mathtext.it"] = "Arial:italic"
plt.rcParams["mathtext.bf"] = "Arial:bold"

FS = 8.5          # cỡ chữ trong hình (pt, in đúng cỡ khi chèn rộng bằng hình)
LW = 0.9
INK = "#222222"
TERM_FC = "#eeeeee"

# Kích thước mặc định (inch)
SIZE = {"term": (2.4, 0.42), "proc": (2.8, 0.5), "dec": (2.6, 0.72), "io": (2.8, 0.5)}


class Flow:
    """Lưu đồ: nút đặt theo tâm (inch), cạnh là đường gấp khúc có mũi tên ở cuối."""

    def __init__(self, w, h):
        self.fig = plt.figure(figsize=(w, h))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, w)
        self.ax.set_ylim(0, h)
        self.ax.set_aspect("equal")
        self.ax.axis("off")
        self.n = {}

    def node(self, key, kind, x, y, text, w=None, h=None, dashed=False):
        dw, dh = SIZE[kind]
        w = dw if w is None else w
        h = dh if h is None else h
        ax = self.ax
        ls = "--" if dashed else "-"
        if kind == "term":
            ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                        boxstyle=f"round,pad=0,rounding_size={h / 2}",
                                        fc=TERM_FC, ec=INK, lw=LW))
        elif kind == "proc":
            ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="square,pad=0",
                                        fc="white", ec=INK, lw=LW, ls=ls))
        elif kind == "dec":
            ax.add_patch(Polygon([(x - w / 2, y), (x, y + h / 2), (x + w / 2, y), (x, y - h / 2)],
                                 closed=True, fc="white", ec=INK, lw=LW))
        elif kind == "io":
            k = 0.15
            ax.add_patch(Polygon([(x - w / 2 + k, y + h / 2), (x + w / 2 + k, y + h / 2),
                                  (x + w / 2 - k, y - h / 2), (x - w / 2 - k, y - h / 2)],
                                 closed=True, fc="white", ec=INK, lw=LW))
        ax.text(x, y, text, ha="center", va="center", fontsize=FS, linespacing=1.25)
        self.n[key] = (kind, x, y, w, h)
        return self

    def p(self, key, side):
        """Điểm neo: t, b, l, r (hình thoi: đỉnh; hình bình hành: giữa cạnh xiên)."""
        kind, x, y, w, h = self.n[key]
        if side == "t":
            return (x, y + h / 2)
        if side == "b":
            return (x, y - h / 2)
        return (x - w / 2, y) if side == "l" else (x + w / 2, y)

    def line(self, pts, arrow=True, label=None, lpos=None, ha="left", dashed=False):
        ax = self.ax
        ls = "--" if dashed else "-"
        xs = [q[0] for q in pts]
        ys = [q[1] for q in pts]
        if arrow:
            ax.plot(xs[:-1], ys[:-1], color=INK, lw=LW, ls=ls, solid_capstyle="butt")
            ax.annotate("", xy=pts[-1], xytext=pts[-2],
                        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color=INK, lw=LW,
                                        ls=ls, shrinkA=0, shrinkB=0))
        else:
            ax.plot(xs, ys, color=INK, lw=LW, ls=ls, solid_capstyle="butt")
        if label:
            x0, y0 = pts[0] if lpos is None else lpos
            ax.text(x0, y0, label, fontsize=FS - 0.5, ha=ha, va="bottom", style="italic")

    def yes(self, pts, side="r", **kw):
        self._lab(pts, "Đúng", side, **kw)

    def no(self, pts, side="r", **kw):
        self._lab(pts, "Sai", side, **kw)

    def _lab(self, pts, word, side, arrow=True):
        x0, y0 = pts[0]
        x1, y1 = pts[1]
        if abs(x1 - x0) < 1e-6:              # đi xuống/lên: chữ bên phải đường, sát điểm đầu
            pos = (x0 + 0.06, y0 - 0.15 if y1 < y0 else y0 + 0.04)
            self.line(pts, arrow=arrow, label=word, lpos=pos)
        else:                                 # đi ngang: chữ trên đường, sát điểm đầu
            pos = (x0 + (0.05 if x1 > x0 else -0.05), y0 + 0.03)
            self.line(pts, arrow=arrow, label=word, lpos=pos, ha="left" if x1 > x0 else "right")

    def dot(self, x, y):
        self.ax.add_patch(Circle((x, y), 0.03, fc=INK, ec=INK))

    def conn(self, x, y, t):
        self.ax.add_patch(Circle((x, y), 0.13, fc="white", ec=INK, lw=LW))
        self.ax.text(x, y, t, ha="center", va="center", fontsize=FS, fontweight="bold")

    def save(self, name):
        os.makedirs(OUT, exist_ok=True)
        self.fig.savefig(os.path.join(OUT, name), dpi=200)
        plt.close(self.fig)
        print("ve", name)


# ---------------------------------------------------------------------------------------------------------------
def hinh_3_1():
    """Sơ đồ khối tổng quát: chỉ chức năng, không tên linh kiện."""
    f = Flow(6.5, 4.3)
    ax = f.ax

    def blk(x, y, w, h, text, fc="white", bold_first=True, dashed=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06",
                                    fc=fc, ec=INK, lw=LW, ls="--" if dashed else "-"))
        lines = text.split("\n")
        if not bold_first:
            ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=FS - 0.5)
            return
        step = 0.16
        y0 = y + h / 2 + (len(lines) - 1) * step / 2
        for i, s in enumerate(lines):
            ax.text(x + w / 2, y0 - i * step, s, ha="center", va="center", fontsize=FS - 0.5,
                    fontweight="bold" if i == 0 else "normal")

    HV, MCU = "#fbe3e3", "#fff4d6"
    blk(0.05, 3.3, 1.25, 0.6, "Lưới điện\n220 V, 50 Hz", fc=HV)
    blk(0.05, 0.2, 1.25, 0.6, "Tải cắm trên\nổ cắm kéo dài", fc=HV)
    blk(1.65, 3.25, 1.5, 0.7, "Khối nguồn\ncách ly, ổn áp")
    blk(1.65, 1.95, 1.5, 0.95, "Khối đo điện áp\nhạ áp, cách ly,\nđưa về dải ADC,\nlọc chống chồng phổ")
    blk(1.65, 0.55, 1.5, 0.95, "Khối đo dòng điện\ncảm biến dòng,\nđưa về dải ADC,\nlọc chống chồng phổ")
    ax.add_patch(FancyBboxPatch((3.5, 0.55), 1.55, 3.4, boxstyle="round,pad=0,rounding_size=0.06",
                                fc=MCU, ec=INK, lw=LW))
    ax.text(4.275, 3.62, "KHỐI XỬ LÝ\nTRUNG TÂM", ha="center", va="center", fontsize=FS, fontweight="bold",
            linespacing=1.2)
    ax.text(3.6, 2.2, "• lấy mẫu đồng thời\n   2 kênh\n• tính V, I, P, Q, PF,\n   f, dòng hài\n"
            "• phát hiện và\n   nhận dạng\n   thiết bị\n• cộng kWh,\n   tiền điện", ha="left", va="center",
            fontsize=FS - 0.5, linespacing=1.25)
    RX, RW = 5.35, 1.12
    blk(RX, 3.4, RW, 0.5, "Khối hiển thị", bold_first=False)
    blk(RX, 2.7, RW, 0.5, "Khối nút nhấn\n(2 nút)", bold_first=False)
    blk(RX, 1.85, RW, 0.65, "Khối lưu trữ và\nđồng hồ thời\ngian thực", bold_first=False)
    blk(RX, 1.15, RW, 0.5, "Khối giao tiếp\nmáy tính", bold_first=False)
    blk(RX, 0.35, RW, 0.6, "Khối đồng hồ\nchuẩn (tùy chọn)", bold_first=False, dashed=True)

    sm = FS - 1.5
    f.line([(1.3, 3.6), (1.65, 3.6)])
    f.line([(0.95, 3.3), (0.95, 2.42), (1.65, 2.42)])
    f.line([(0.4, 3.3), (0.4, 0.8)])
    f.line([(0.4, 1.02), (1.65, 1.02)])
    f.dot(0.4, 1.02)
    ax.text(0.45, 1.75, "dây pha", fontsize=sm, rotation=90, va="center", ha="left")
    ax.text(1.0, 2.46, "điện áp lưới", fontsize=sm, ha="left", va="bottom")
    ax.text(1.0, 1.06, "dòng tải", fontsize=sm, ha="left", va="bottom")
    f.line([(3.15, 3.6), (3.5, 3.6)], dashed=True)
    ax.text(3.325, 3.64, "nguồn\nDC", fontsize=sm, ha="center", va="bottom", linespacing=1.0)
    f.line([(3.15, 2.42), (3.5, 2.42)])
    f.line([(3.15, 1.02), (3.5, 1.02)])
    ax.text(3.325, 2.46, "tín hiệu\náp", fontsize=sm, ha="center", va="bottom", linespacing=1.0)
    ax.text(3.325, 1.06, "tín hiệu\ndòng", fontsize=sm, ha="center", va="bottom", linespacing=1.0)
    f.line([(5.05, 3.65), (RX, 3.65)])
    f.line([(RX, 2.95), (5.05, 2.95)])
    for y, d in ((2.17, False), (1.4, False), (0.65, True)):
        f.line([(5.05, y), (RX, y)], dashed=d)
        f.line([(RX, y), (5.05, y)], dashed=d)
    ax.text(0.05, 0.02, "Nét đứt: nguồn một chiều cho các khối hạ áp; khối tùy chọn.", fontsize=sm,
            ha="left", va="bottom", style="italic")
    f.save("h3_1_so_do_khoi_tong_quat.png")


def hinh_6_1():
    """Phát hiện sự kiện (nilm_det.c)."""
    f = Flow(6.7, 7.55)
    X, R = 1.85, 4.95
    f.node("s", "term", X, 7.25, "Bắt đầu: có mẫu mới (P, Q, h3)\n10 mẫu/s (trung bình 5 khung 20 ms)",
           w=3.3, h=0.5)
    f.node("d1", "dec", X, 6.4, "Đang ở\nQUÁ ĐỘ?", w=2.0, h=0.7)
    f.node("q1", "proc", X, 5.4, "Thêm mẫu vào vòng 10 mẫu cuối;\nghi bước nhảy lớn nhất của P, h3",
           w=3.1, h=0.55)
    f.node("d3", "dec", X, 4.35, "Đủ 10 mẫu và\nmax − min của P\n≤ 10 W (ổn định)?", w=2.9, h=0.95)
    f.node("d4", "dec", X, 3.15, "QUÁ ĐỘ đã kéo dài\n≥ 5 s (50 mẫu)?", w=2.7, h=0.8)
    f.node("q2", "proc", X, 2.1, "Mức sau = trung vị vòng; về ỔN ĐỊNH\nΔP, ΔQ, Δh3 = mức sau − mức trước",
           w=3.3, h=0.55)
    f.node("d5", "dec", X, 1.15, "|ΔP| ≥ 20 W hoặc\n|Δh3| ≥ 25 mA?", w=2.7, h=0.8)
    f.node("o", "io", X, 0.3, "Xuất sự kiện BẬT/TẮT\n(ΔP, ΔQ, Δh3, thời điểm)", w=2.7, h=0.48)
    f.node("d2", "dec", R, 5.35, "Đủ 10 mẫu và mẫu lệch\ntrung vị vòng > 15 W (P)\nhoặc > 20 mA (h3)?",
           w=2.75, h=1.0)
    f.node("s1", "proc", R, 4.25, "Mức trước = trung vị vòng;\nxóa vòng; vào QUÁ ĐỘ", w=2.3, h=0.55)
    f.node("s2", "proc", R, 3.35, "Thêm mẫu vào vòng\n10 mẫu (1 s)", w=2.3, h=0.5)
    f.node("e", "term", R, 0.3, "Kết thúc", w=1.6)

    f.line([f.p("s", "b"), f.p("d1", "t")])
    f.yes([f.p("d1", "b"), f.p("q1", "t")])
    f.no([f.p("d1", "r"), (R, 6.4), f.p("d2", "t")])
    f.line([f.p("q1", "b"), f.p("d3", "t")])
    f.no([f.p("d3", "b"), f.p("d4", "t")])
    l3 = f.p("d3", "l")
    f.yes([l3, (0.12, l3[1]), (0.12, 2.1), f.p("q2", "l")], side="l")
    f.yes([f.p("d4", "b"), f.p("q2", "t")])
    f.line([f.p("q2", "b"), f.p("d5", "t")])
    f.yes([f.p("d5", "b"), f.p("o", "t")])
    BX = 3.62
    r4 = f.p("d4", "r")
    f.no([r4, (BX, r4[1]), (BX, 0.3)], arrow=False)
    r5 = f.p("d5", "r")
    f.no([r5, (BX, r5[1])], arrow=False)
    f.dot(BX, r5[1])
    f.line([f.p("o", "r"), f.p("e", "l")])
    f.dot(BX, 0.3)
    f.yes([f.p("d2", "b"), f.p("s1", "t")])
    f.line([f.p("s1", "b"), f.p("s2", "t")])
    r2 = f.p("d2", "r")
    f.no([r2, (6.6, r2[1]), (6.6, 3.35), f.p("s2", "r")])
    f.line([f.p("s2", "b"), f.p("e", "t")])
    f.save("h6_1_luu_do_phat_hien_su_kien.png")


def hinh_6_2():
    """Nhận dạng một sự kiện (nilm_core.c, nilm_knn.c)."""
    f = Flow(6.6, 8.2)
    C, A, B = 3.3, 1.6, 4.9
    f.node("s", "term", C, 7.9, "Bắt đầu: có sự kiện (ΔP, ΔQ, Δh3)", w=3.2)
    f.node("x", "proc", C, 7.2, "Đặc trưng x = (|ΔP|, |ΔQ|, |Δh3|)", w=3.2, h=0.42)
    f.node("d0", "dec", C, 6.45, "Sự kiện BẬT?", w=1.9, h=0.6)
    f.node("a1", "proc", A, 5.55, "z = (x − μ)/σ; tìm 3 mẫu\ngần z nhất trong tập học", w=2.6, h=0.55)
    f.node("a2", "dec", A, 4.55, "Mẫu gần nhất nằm\ntrong ngưỡng loại bỏ\ncủa lớp nó?", w=2.6, h=0.95)
    f.node("a3", "proc", A, 3.5, "Các láng giềng trong ngưỡng\nbỏ phiếu → lớp c", w=2.6, h=0.55)
    f.node("a4", "dec", A, 2.5, "c là nguồn xung\nđang chạy?", w=2.3, h=0.75)
    f.node("a5", "proc", A, 1.55, "Thêm c vào danh sách\nđang chạy; báo c BẬT", w=2.6, h=0.55)
    f.node("b1", "dec", B, 5.6, "Có thiết bị\nđang chạy?", w=2.2, h=0.75)
    f.node("b2", "proc", B, 4.65, "Chọn thiết bị r đang chạy\ngần x nhất (thang z)", w=2.6, h=0.55)
    f.node("b3", "dec", B, 3.7, "r là nguồn xung và\nh3 còn lại vẫn cao?", w=2.6, h=0.8)
    f.node("b4", "dec", B, 2.6, "r là nguồn xung hoặc\nkhoảng cách ≤ ngưỡng\nloại bỏ của r?", w=2.6,
           h=0.9)
    f.node("b5", "proc", B, 1.55, "Xóa r khỏi danh sách\nđang chạy; báo r TẮT", w=2.6, h=0.55)
    f.node("e", "term", C, 0.22, "Kết thúc", w=1.6)

    f.line([f.p("s", "b"), f.p("x", "t")])
    f.line([f.p("x", "b"), f.p("d0", "t")])
    l0 = f.p("d0", "l")
    f.yes([l0, (A, l0[1]), f.p("a1", "t")], side="l")
    r0 = f.p("d0", "r")
    f.no([r0, (B, r0[1]), f.p("b1", "t")])
    f.line([f.p("a1", "b"), f.p("a2", "t")])
    f.yes([f.p("a2", "b"), f.p("a3", "t")])
    f.line([f.p("a3", "b"), f.p("a4", "t")])
    f.no([f.p("a4", "b"), f.p("a5", "t")])
    f.yes([f.p("b1", "b"), f.p("b2", "t")])
    f.line([f.p("b2", "b"), f.p("b3", "t")])
    f.no([f.p("b3", "b"), f.p("b4", "t")])
    f.yes([f.p("b4", "b"), f.p("b5", "t")])

    def to_conn(key, cx, word, t):
        q = f.p(key, "r")
        f.line([q, (cx - 0.13, q[1])])
        f.conn(cx, q[1], t)
        f.ax.text(cx, q[1] + 0.16, word, fontsize=FS - 0.5, ha="center", va="bottom", style="italic")

    to_conn("a2", 3.2, "Sai", "U")
    to_conn("a4", 3.2, "Đúng", "G")
    to_conn("b1", 6.42, "Sai", "U")
    to_conn("b3", 6.42, "Đúng", "G")
    to_conn("b4", 6.42, "Sai", "U")
    f.node("u", "proc", A, 0.8, "Không xác định: điện năng\ncộng vào phần \"Khác\"", w=2.6, h=0.5)
    f.node("g", "proc", B, 0.8, "Gộp vào mức của nguồn\nxung, không báo sự kiện", w=2.6, h=0.5)
    f.conn(0.13, 0.8, "U")
    f.line([(0.26, 0.8), f.p("u", "l")])
    f.conn(6.42, 0.8, "G")
    f.line([(6.29, 0.8), f.p("g", "r")])
    BY = 1.16
    f.line([f.p("a5", "b"), (A, BY), (B, BY), f.p("b5", "b")], arrow=False)
    f.dot(C, BY)
    f.line([(C, BY), f.p("e", "t")])
    ub = f.p("u", "b")
    f.line([ub, (ub[0], 0.22), f.p("e", "l")])
    gb = f.p("g", "b")
    f.line([gb, (gb[0], 0.22), f.p("e", "r")])
    f.save("h6_2_luu_do_nhan_dang.png")


def hinh_6_3():
    """Học thiết bị bằng nút (svc_ui.c, nilm_train.c)."""
    f = Flow(6.6, 8.2)
    X = 3.1
    f.node("s", "term", X, 7.95, "Bắt đầu: bấm nhanh Học ở màn hình thường", w=3.8)
    f.node("p1", "proc", X, 7.4, "Màn CHỌN TÊN: hiện tên đầu tiên (quat)", w=3.6, h=0.42)
    JY = 7.0
    f.node("dc", "dec", X, 6.6, "Bấm nhanh Chọn?", w=2.2, h=0.55)
    f.node("nx", "proc", 5.5, 6.6, "Sang tên kế tiếp", w=1.6, h=0.42)
    f.node("dh", "dec", X, 5.85, "Bấm nhanh Học?", w=2.0, h=0.55)
    f.node("dt", "dec", 0.95, 5.85, "30 s không\nthao tác?", w=1.75, h=0.7)
    f.node("df", "dec", X, 5.05, "Tên mới và đã\nđủ 6 thiết bị?", w=2.3, h=0.7)
    f.node("fu", "io", 5.5, 5.05, "Báo \"DA DU 6 TB\"", w=1.6, h=0.42)
    f.node("arm", "proc", X, 4.25, "Màn LẤY MẪU: mở lượt học; sự kiện BẬT\nkế tiếp (trong 60 s) là 1 mẫu của tên này",
           w=3.75, h=0.55)
    J2 = 3.8
    f.node("de", "dec", X, 3.4, "Có sự kiện BẬT?", w=2.1, h=0.55)
    f.node("ad", "proc", 5.5, 3.4, "Thêm mẫu (đủ 10 mẫu\nthì bỏ mẫu cũ nhất);\ntính lại kNN", w=1.75, h=0.62)
    JA = 2.92
    f.node("dh2", "dec", X, 2.6, "Bấm nhanh Học?", w=2.1, h=0.55)
    f.node("ar2", "proc", 5.5, 2.6, "Mở lượt học mới", w=1.75, h=0.42)
    f.node("dx", "dec", X, 1.8, "Bấm nhanh Chọn hoặc\n90 s không thao tác?", w=2.7, h=0.7)
    f.node("dn", "proc", X, 1.0, "Hủy lượt đang chờ; có mẫu mới thì\nlưu tập học vào flash (trang 62)",
           w=3.4, h=0.55)
    f.node("e", "term", X, 0.3, "Kết thúc: về màn hình thường", w=3.0)

    f.line([f.p("s", "b"), f.p("p1", "t")])
    f.line([f.p("p1", "b"), f.p("dc", "t")])
    f.yes([f.p("dc", "r"), f.p("nx", "l")])
    nt = f.p("nx", "t")
    f.line([nt, (nt[0], JY)], arrow=False)
    f.dot(nt[0], JY)
    f.no([f.p("dc", "b"), f.p("dh", "t")])
    f.no([f.p("dh", "l"), f.p("dt", "r")])
    tt = f.p("dt", "t")
    f.no([tt, (tt[0], JY), (X - 0.02, JY)], arrow=False)
    fr = f.p("fu", "r")
    f.line([fr, (6.45, fr[1]), (6.45, JY), (X, JY)])
    f.yes([f.p("dh", "b"), f.p("df", "t")])
    f.yes([f.p("df", "r"), f.p("fu", "l")])
    f.no([f.p("df", "b"), f.p("arm", "t")])
    f.line([f.p("arm", "b"), f.p("de", "t")])
    f.yes([f.p("de", "r"), f.p("ad", "l")])
    ab = f.p("ad", "b")
    f.line([ab, (ab[0], JA), (X, JA)])
    f.no([f.p("de", "b"), f.p("dh2", "t")])
    f.yes([f.p("dh2", "r"), f.p("ar2", "l")])
    rr = f.p("ar2", "r")
    f.line([rr, (6.5, rr[1]), (6.5, J2), (X, J2)])
    f.no([f.p("dh2", "b"), f.p("dx", "t")])
    lx = f.p("dx", "l")
    f.no([lx, (1.4, lx[1]), (1.4, J2), (X - 0.02, J2)], arrow=False)
    f.yes([f.p("dx", "b"), f.p("dn", "t")])
    f.line([f.p("dn", "b"), f.p("e", "t")])
    db = f.p("dt", "b")
    f.yes([db, (db[0], 0.3), f.p("e", "l")])
    f.save("h6_3_luu_do_hoc_bang_nut.png")


def hinh_6_4():
    """Cộng điện năng mỗi khung và sang ngày/tháng (nilm_energy.c, svc_energy.c)."""
    f = Flow(6.3, 7.5)
    X = 2.6
    f.node("s", "term", X, 7.25, "Bắt đầu: có khung đo 20 ms", w=2.8)
    f.node("p1", "proc", X, 6.6, "$P$ = công suất của khung (khung lỗi hoặc $P$ < 0 thì $P$ = 0);\n"
           "$\\Delta t$ = thời điểm khung − khung trước, kẹp ≤ 2 s", w=4.6, h=0.6)
    f.node("p3", "proc", X, 5.8, "$S$ = tổng mức công suất $P_i$ của\ncác thiết bị đang chạy", w=3.2, h=0.55)
    f.node("d1", "dec", X, 5.05, "$S$ ≤ $P$?", w=1.6, h=0.55)
    f.node("y1", "proc", 0.8, 4.4, "$P^{\\prime}_{i}$ = $P_i$", w=1.3, h=0.42)
    f.node("n1", "proc", 4.5, 4.4, "$P^{\\prime}_{i}$ = $P_i \\cdot P / S$", w=1.9, h=0.42)
    JY = 4.0
    f.node("p4", "proc", X, 3.55, "$E_{\\mathrm{tổng}}$ += $P\\Delta t$;   $E_{\\mathrm{ngày}}$ += $P\\Delta t$;\n"
           "$E_i$ += $P^{\\prime}_{i}\\Delta t$ cho từng thiết bị", w=3.6, h=0.6)
    f.node("d2", "dec", X, 2.7, "Đã qua 1 s từ\nlần kiểm trước?", w=2.3, h=0.7)
    f.node("p5", "proc", X, 1.95, "Đọc ngày giờ từ RTC", w=2.4, h=0.42)
    f.node("d3", "dec", X, 1.2, "Sang ngày mới\nhoặc tháng mới?", w=2.4, h=0.7)
    f.node("p6", "proc", X, 0.4, "Sang tháng: xóa $E_{\\mathrm{tổng}}$, $E_{\\mathrm{ngày}}$, $E_i$ (kỳ mới); "
           "sang ngày:\nxóa $E_{\\mathrm{ngày}}$. Xin T_Storage ghi kWh vào flash", w=4.4, h=0.6)
    f.node("e", "term", X, -0.35, "Kết thúc", w=1.6)

    f.line([f.p("s", "b"), f.p("p1", "t")])
    f.line([f.p("p1", "b"), f.p("p3", "t")])
    f.line([f.p("p3", "b"), f.p("d1", "t")])
    l1 = f.p("d1", "l")
    f.yes([l1, (0.8, l1[1]), f.p("y1", "t")], side="l")
    r1 = f.p("d1", "r")
    f.no([r1, (4.5, r1[1]), f.p("n1", "t")])
    yb, nb = f.p("y1", "b"), f.p("n1", "b")
    f.line([yb, (yb[0], JY), (nb[0], JY), nb], arrow=False)
    f.dot(X, JY)
    f.line([(X, JY), f.p("p4", "t")])
    f.line([f.p("p4", "b"), f.p("d2", "t")])
    f.yes([f.p("d2", "b"), f.p("p5", "t")])
    f.line([f.p("p5", "b"), f.p("d3", "t")])
    f.yes([f.p("d3", "b"), f.p("p6", "t")])
    f.line([f.p("p6", "b"), f.p("e", "t")])
    BX = 5.3
    r2 = f.p("d2", "r")
    f.no([r2, (BX, r2[1]), (BX, -0.35), f.p("e", "r")])
    r3 = f.p("d3", "r")
    f.no([r3, (BX, r3[1])], arrow=False)
    f.dot(BX, r3[1])
    f.ax.set_ylim(-0.6, 7.5)
    f.fig.set_size_inches(6.3, 8.1)
    f.save("h6_4_luu_do_dien_nang.png")


def hinh_7_2():
    """Chương trình chính (main.c, app_main.c)."""
    f = Flow(6.3, 7.4)
    X = 2.9
    f.node("s", "term", X, 7.1, "Bắt đầu: cấp nguồn hoặc reset", w=3.0)
    f.node("p1", "proc", X, 6.4, "Khởi tạo HAL, xung nhịp 72 MHz, GPIO, DMA,\nADC1, ADC2, I2C1, IWDG, TIM3, "
           "USART1, USART3", w=4.2, h=0.55)
    f.node("p2", "proc", X, 5.65, "Đọc và xóa nguyên nhân reset;\nkhởi động watchdog và RTC", w=3.4, h=0.55)
    f.node("p3", "proc", X, 4.9, "Đọc flash: hệ số hiệu chuẩn (trang 60/61),\ntập học (trang 62), "
           "nhật ký kWh (trang 63)", w=4.2, h=0.55)
    f.node("d1", "dec", X, 4.1, "Bản ghi đúng CRC?", w=2.4, h=0.62)
    f.node("df", "proc", 5.25, 3.35, "Phần hỏng dùng giá trị\nmặc định (hệ số mặc định,\ntập học rỗng, kWh = 0)",
           w=1.95, h=0.72)
    JY = 2.8
    f.node("p4", "proc", X, 2.4, "Tính μ, σ, ngưỡng loại bỏ của kNN", w=3.4, h=0.42)
    f.node("o", "io", X, 1.7, "Gửi dòng khởi động qua UART\n(phiên bản, nguyên nhân reset)", w=3.2, h=0.55)
    f.node("p5", "proc", X, 0.95, "Tạo 3 hàng đợi, 1 mutex và\n7 tác vụ FreeRTOS (Bảng 7.1)", w=3.4, h=0.55)
    f.node("e", "term", X, 0.25, "Chạy bộ lập lịch: các tác vụ chạy song song", w=4.0)
    for a, b in (("s", "p1"), ("p1", "p2"), ("p2", "p3"), ("p3", "d1"), ("p4", "o"), ("o", "p5"), ("p5", "e")):
        f.line([f.p(a, "b"), f.p(b, "t")])
    f.yes([f.p("d1", "b"), f.p("p4", "t")])
    r = f.p("d1", "r")
    f.no([r, (5.25, r[1]), f.p("df", "t")])
    b = f.p("df", "b")
    f.line([b, (b[0], JY), (X, JY)])
    f.save("h7_2_luu_do_chuong_trinh_chinh.png")


def hinh_7_3():
    """Xử lý một khung đo, tác vụ T_Measure (svc_meas.c, dsp_frame.c, dsp_vloss.c)."""
    f = Flow(6.3, 7.9)
    X = 3.3
    f.node("s", "term", X, 7.6, "Bắt đầu tác vụ T_Measure", w=2.8)
    f.node("p0", "proc", X, 6.95, "Hiệu chuẩn ADC; khởi động TIM3 (3.200 Hz),\nADC1 + ADC2 đồng thời, DMA vòng",
           w=4.0, h=0.55)
    JY = 6.45
    f.node("p1", "proc", X, 6.05, "Báo sống cho T_Super", w=2.6, h=0.42)
    f.node("d1", "dec", X, 5.25, "Có ngắt nửa bộ đệm\ntrong 100 ms?", w=2.6, h=0.75)
    f.node("to", "proc", 1.05, 5.25, "Đếm quá hạn", w=1.2, h=0.42)
    f.node("p2", "proc", X, 4.4, "Lấy 64 cặp mẫu (V, I) của nửa vừa đầy", w=3.8, h=0.42)
    f.node("p3", "proc", X, 3.6, "Mỗi mẫu: trừ offset; bù pha áp; trễ áp 16 mẫu; cộng\nΣv², Σi², Σv·i, "
           "Σv[n−16]·i; Goertzel bậc 3, 5; dò điểm cắt 0", w=4.6, h=0.6)
    f.node("p4", "proc", X, 2.8, "Tính Vrms, Irms, P, Q, h3, h5, f; cập nhật offset;\nnhân hệ số hiệu chuẩn "
           "→ khung MeasFrame", w=4.6, h=0.55)
    f.node("d2", "dec", X, 1.9, "Áp < 110 V sau khi đã\n≥ 176 V liên tục 1 s?", w=2.9, h=0.8)
    f.node("ur", "proc", 5.5, 1.2, "Xin T_Storage\nghi khẩn kWh", w=1.4, h=0.5)
    JB = 0.85
    f.node("o", "io", X, 0.4, "Gửi khung vào hàng đợi T_NILM\n(và T_Comm khi bật gửi luồng)", w=3.3, h=0.55)
    f.line([f.p("s", "b"), f.p("p0", "t")])
    f.line([f.p("p0", "b"), f.p("p1", "t")])
    f.line([f.p("p1", "b"), f.p("d1", "t")])
    f.no([f.p("d1", "l"), f.p("to", "r")])
    tt = f.p("to", "t")
    f.line([tt, (tt[0], JY)], arrow=False)
    f.dot(tt[0], JY)
    f.yes([f.p("d1", "b"), f.p("p2", "t")])
    f.line([f.p("p2", "b"), f.p("p3", "t")])
    f.line([f.p("p3", "b"), f.p("p4", "t")])
    f.line([f.p("p4", "b"), f.p("d2", "t")])
    r = f.p("d2", "r")
    f.yes([r, (5.5, r[1]), f.p("ur", "t")])
    b = f.p("ur", "b")
    f.line([b, (b[0], JB), (X, JB)])
    f.no([f.p("d2", "b"), f.p("o", "t")])
    ob = f.p("o", "b")
    f.line([ob, (X, 0.0), (0.15, 0.0), (0.15, JY), (X, JY)])
    f.ax.set_ylim(-0.15, 7.9)
    f.fig.set_size_inches(6.3, 8.05)
    f.save("h7_3_luu_do_khung_do.png")


def hinh_7_4():
    """Lưu định kỳ và ghi khẩn, tác vụ T_Storage (svc_storage.c, nv_log.c)."""
    f = Flow(6.45, 7.9)
    X = 2.75
    f.node("s", "term", X, 7.6, "Bắt đầu tác vụ T_Storage;\nhạn ghi định kỳ = bây giờ + 10 phút", w=3.8, h=0.5)
    JY = 7.1
    f.node("p1", "proc", X, 6.7, "Báo sống; chờ yêu cầu tối đa 500 ms", w=3.6, h=0.42)
    f.node("d1", "dec", X, 6.0, "Yêu cầu ghi khẩn?", w=2.3, h=0.6)
    f.node("u", "proc", 5.3, 6.0, "Ghi bản kWh vào ô\ntrống kế tiếp, không\nxóa trang (~2 ms)", w=1.85, h=0.66)
    f.node("d2", "dec", X, 5.15, "Có yêu cầu khác?", w=2.3, h=0.6)
    f.node("o", "proc", 5.3, 5.15, "Ghi hiệu chuẩn (60/61),\ntập học (62), hoặc đặt\ncờ ghi kWh bắt buộc",
           w=1.85, h=0.66)
    JD = 4.6
    f.node("d3", "dec", X, 4.1, "Đến hạn 10 phút hoặc\ncó cờ ghi bắt buộc?", w=2.8, h=0.75)
    f.node("d4", "dec", X, 3.1, "Ghi bắt buộc, hoặc kWh\nkhác bản đã ghi (CRC)?", w=3.0, h=0.75)
    f.node("d5", "dec", X, 2.1, "Chỉ còn ô cuối của\ntrang 63 (để ghi khẩn)?", w=2.9, h=0.75)
    f.node("d6", "dec", 5.25, 2.1, "Điện lưới\nổn định?", w=1.5, h=0.65)
    f.node("er", "proc", 5.25, 1.3, "Xóa trang 63,\nchọn ô 0", w=1.5, h=0.5)
    f.node("nx", "proc", X, 1.3, "Chọn ô kế tiếp", w=2.0, h=0.42)
    JW = 0.92
    f.node("w", "proc", X, 0.5, "Ghi bản 64 B (số thứ tự + CRC-16), đọc lại kiểm tra", w=4.6, h=0.42)
    f.line([f.p("s", "b"), f.p("p1", "t")])
    f.line([f.p("p1", "b"), f.p("d1", "t")])
    f.yes([f.p("d1", "r"), f.p("u", "l")])
    f.no([f.p("d1", "b"), f.p("d2", "t")])
    f.yes([f.p("d2", "r"), f.p("o", "l")])
    f.no([f.p("d2", "b"), f.p("d3", "t")])
    ur, orr = f.p("u", "r"), f.p("o", "r")
    f.line([ur, (6.35, ur[1]), (6.35, JD), (X, JD)])
    f.line([orr, (6.35, orr[1])], arrow=False)
    f.dot(6.35, orr[1])
    f.yes([f.p("d3", "b"), f.p("d4", "t")])
    f.yes([f.p("d4", "b"), f.p("d5", "t")])
    f.yes([f.p("d5", "r"), f.p("d6", "l")])
    f.no([f.p("d5", "b"), f.p("nx", "t")])
    f.yes([f.p("d6", "b"), f.p("er", "t")])
    eb = f.p("er", "b")
    f.line([eb, (eb[0], JW), (X, JW)])
    f.line([f.p("nx", "b"), f.p("w", "t")])
    LX, BY = 0.12, 0.05
    for k in ("d3", "d4"):
        q = f.p(k, "l")
        f.no([q, (LX, q[1])], arrow=False)
        f.dot(LX, q[1])
    r6 = f.p("d6", "r")
    f.line([r6, (6.35, r6[1]), (6.35, BY), (LX, BY)], arrow=False)
    f.ax.text(r6[0] + 0.04, r6[1] + 0.03, "Sai", fontsize=FS - 0.5, ha="left", va="bottom",
              style="italic")
    wb = f.p("w", "b")
    f.line([wb, (wb[0], BY)], arrow=False)
    f.dot(wb[0], BY)
    f.line([(LX, BY), (LX, JY), (X, JY)])
    f.ax.set_ylim(-0.1, 7.9)
    f.fig.set_size_inches(6.45, 8.0)
    f.save("h7_4_luu_do_luu_tru.png")


def hinh_7_7():
    """Xử lý nút trong tác vụ T_UI (ui_btn.c, svc_ui.c)."""
    f = Flow(6.6, 7.6)
    X, R = 2.05, 4.9
    f.node("s", "term", X, 7.3, "Bắt đầu: T_UI thức (mỗi 200 ms;\n50 ms khi đang đè nút)", w=3.4, h=0.5)
    f.node("p1", "proc", X, 6.55, "Đọc mức 2 nút và cờ ngắt\ncạnh xuống (chống dội 20 ms)", w=3.2, h=0.55)
    f.node("d1", "dec", X, 5.7, "Đang đè\ncả 2 nút?", w=1.9, h=0.75)
    f.node("b1", "dec", R, 5.7, "Đủ 5 s (từ nút thứ hai)\nvà OLED đã hiện\nđếm ngược?", w=2.6, h=0.95)
    f.node("b2", "proc", R, 4.75, "Xóa tập học, lưu trang 62;\nbáo \"DA XOA HOC\"", w=2.5, h=0.55)
    f.node("d2", "dec", X, 4.2, "Đang đè Chọn\nmột mình ≥ 1 s?", w=2.3, h=0.8)
    f.node("k1", "dec", R, 3.6, "Đủ 5 s và OLED\nđã hiện đếm ngược?", w=2.6, h=0.8)
    f.node("k2", "proc", R, 2.7, "Xóa kWh tháng, bắt đầu\nkỳ mới; báo \"DA XOA kWh\"", w=2.5, h=0.55)
    f.node("d3", "dec", X, 2.75, "Vừa nhả 1 nút,\nđè < 1 s?", w=2.1, h=0.8)
    f.node("q", "proc", X, 1.75, "Bấm nhanh Chọn: trang kế, tên kế\nhoặc xong học. Bấm nhanh Học:\nvào học, "
           "chốt tên hoặc thêm mẫu", w=3.3, h=0.75)
    JQ = 1.27
    f.node("dr", "proc", X, 0.85, "Vẽ trang hiện tại lên OLED (kèm\n\"GIU n s: XOA ...\" khi đang giữ)",
           w=3.3, h=0.55)
    f.node("e", "term", X, 0.15, "Kết thúc nhịp", w=1.8)
    f.line([f.p("s", "b"), f.p("p1", "t")])
    f.line([f.p("p1", "b"), f.p("d1", "t")])
    f.yes([f.p("d1", "r"), f.p("b1", "l")])
    f.yes([f.p("b1", "b"), f.p("b2", "t")])
    f.no([f.p("d1", "b"), f.p("d2", "t")])
    l2 = f.p("d2", "r")
    f.yes([l2, (3.4, l2[1]), (3.4, 3.6), f.p("k1", "l")])
    f.yes([f.p("k1", "b"), f.p("k2", "t")])
    f.no([f.p("d2", "b"), f.p("d3", "t")])
    f.yes([f.p("d3", "b"), f.p("q", "t")])
    f.line([f.p("q", "b"), f.p("dr", "t")])
    f.line([f.p("dr", "b"), f.p("e", "t")])
    l3 = f.p("d3", "l")
    f.no([l3, (0.15, l3[1]), (0.15, JQ), (X, JQ)])
    VX = 6.5
    rb = f.p("b1", "r")
    f.no([rb, (VX, rb[1]), (VX, 0.85), f.p("dr", "r")])
    for k in ("b2", "k2"):
        q = f.p(k, "r")
        f.line([q, (VX, q[1])], arrow=False)
        f.dot(VX, q[1])
    rk = f.p("k1", "r")
    f.no([rk, (VX, rk[1])], arrow=False)
    f.dot(VX, rk[1])
    f.ax.set_ylim(-0.12, 7.6)
    f.fig.set_size_inches(6.6, 7.72)
    f.save("h7_7_luu_do_xu_ly_nut.png")


def main():
    for fn in (hinh_3_1, hinh_6_1, hinh_6_2, hinh_6_3, hinh_6_4, hinh_7_2, hinh_7_3, hinh_7_4, hinh_7_7):
        fn()


if __name__ == "__main__":
    main()
