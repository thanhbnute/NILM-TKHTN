"""Bản nháp: Hình 3.10 "Lưu đồ nhận dạng một sự kiện" tách thành chương trình chính và hai chương trình con,
không dùng vòng tròn nối. Một ảnh duy nhất để thay g3_7_nhan_dang.png mà không phải đánh lại số hình.

a) chương trình chính   = phần xử lý sự kiện trong nilm_core_push (App/nilm/nilm_core.c)
b) chương trình con BẬT = core_on  (học: nilm_train_learn_add, nilm_knn_fit; phân lớp: nilm_knn_classify)
c) chương trình con TẮT = core_off (core_nearest, core_present, reject_of)

Hằng số (App/config/app_config.h): NILM_OFF_RES_H3 = 20 mA. Kích thước khối tính theo chữ đo thật (8 pt Arial).
Chạy:  py -3.11 -I ve_nhan_dang_con.py      (PNG 200 dpi ghi cạnh file này)
"""
import os
import sys

SRC = r"E:\TK-HTN\Project-TKHTN\docs\bao_cao\ban_20trang"
sys.path.insert(0, SRC)
import ve_luu_do as V           # noqa: E402
import ve_luu_do_gon as G       # noqa: E402  (V.FS = 8.0, chữ Đúng/Sai sát đỉnh hình thoi)

V.OUT = os.path.dirname(os.path.abspath(__file__))
GAP = 0.15                      # khoảng dọc giữa hai khối kề nhau (inch)
SEP = "#bdbdbd"                 # đường phân cách các lưu đồ con

TXT = {
    # a) chương trình chính
    "as": "Bắt đầu: có sự kiện",
    "ax": "Tính x = (|ΔP|, |ΔQ|, |Δh3|)",
    "ad0": "Sự kiện BẬT?",
    "asb": "Xử lý BẬT\n(lưu đồ b)",
    "ast": "Xử lý TẮT\n(lưu đồ c)",
    "ad1": "Danh sách đang\nchạy rỗng?",
    "anb": "Lấy mức sau sự kiện\nlàm mức nền mới",
    "ae": "Kết thúc",
    # b) xử lý sự kiện BẬT
    "bs": "Xử lý BẬT",
    "bdl": "Đang chờ\nmẫu học?",
    "blt": "Thêm x vào tập học\n(tên đang học);\nhết lượt chờ học",
    "bok": "Thêm được?",
    "bfit": "Tính lại μ, σ và\nngưỡng loại bỏ;\nc = lớp vừa học",
    "bknn": "kNN (k = 3) trên\nz = (x − μ)/σ → lớp c",
    "ba2": "Mẫu gần nhất trong\nngưỡng loại bỏ?",
    "ba4": "c là nguồn xung\nđang chạy?",
    "ba5": "Đưa c vào danh sách\nđang chạy (đã có thì\nghi đè); báo c BẬT",
    "bu": "Không xác định;\nđiện năng vào\nphần \"Khác\"",
    "bg": "Gộp vào\nmức của c;\nkhông báo",
    "be": "Trở về",
    # c) xử lý sự kiện TẮT
    "cs": "Xử lý TẮT",
    "cb1": "Danh sách đang\nchạy rỗng?",
    "cb2": "Chọn thiết bị r đang\nchạy gần x nhất",
    "cb3": "r là nguồn xung?",
    "cb4": "h3 còn lại\n> 20 mA?",
    "cb5": "d(x, r) ≤ ngưỡng\nloại bỏ của lớp r?",
    "coff": "Xóa r khỏi danh sách\nđang chạy; báo r TẮT",
    "cg": "r vẫn chạy: gộp vào\nmức của r; không báo",
    "cu": "Không xác định;\ndanh sách giữ nguyên",
    "ce": "Trở về",
}
NOTE_A = ("BẬT nếu ΔP > 0 (khi |ΔP| ≥ 20 W)\n"
          "hoặc Δh3 > 0 (khi |ΔP| < 20 W).")
NOTE_C = ("h3 còn lại = h3 sau sự kiện − h3 nền − tổng h3 của các\n"
          "thiết bị khác trong danh sách đang chạy.\n"
          "d(x, r): khoảng cách từ x tới mức hiện tại của r (thang z).")

KIND = {"term": ("as", "ae", "bs", "be", "cs", "ce"),
        "dec": ("ad0", "ad1", "bdl", "bok", "ba2", "ba4", "cb1", "cb3", "cb4", "cb5")}
DEC_H = {"ad0": 0.50, "ad1": 0.70, "bdl": 0.66, "bok": 0.50, "ba2": 0.75, "ba4": 0.70,
         "cb1": 0.70, "cb3": 0.50, "cb4": 0.68, "cb5": 0.75}


class Flow(G.Flow):
    def size(self, text):
        t = self.ax.text(0, 0, text, fontsize=V.FS, linespacing=1.25)
        bb = t.get_window_extent(renderer=self.fig.canvas.get_renderer())
        t.remove()
        return bb.width / self.fig.dpi, bb.height / self.fig.dpi

    def box(self, text, px=0.10, py=0.07, minh=0.30):
        tw, th = self.size(text)
        return tw + 2 * px, max(th + 2 * py, minh)

    def dia(self, text, h):
        """Hình thoi cao h, đủ rộng để khung chữ (cộng lề) nằm trong."""
        tw, th = self.size(text)
        b = h / 2
        a = (tw / 2 + 0.04) / (1 - (th / 2 + 0.02) / b)
        return 2 * a, h

    def sub(self, key, x, y, text, w, h):
        """Khối chương trình con: chữ nhật có hai vạch đứng hai bên."""
        self.node(key, "proc", x, y, text, w, h)
        for s in (-1, 1):
            xx = x + s * (w / 2 - 0.07)
            self.ax.plot([xx, xx], [y - h / 2, y + h / 2], color=V.INK, lw=V.LW)

    def label(self, x, y, text):
        self.ax.text(x, y, text, ha="left", va="top", fontsize=V.FS, fontweight="bold", linespacing=1.25)


def ve(name="g3_7_nhan_dang_con.png"):
    W, H0 = 6.75, 11.0
    f = Flow(W, H0)
    Z = {}
    for k, s in TXT.items():
        if k in KIND["dec"]:
            Z[k] = f.dia(s, DEC_H[k])
        elif k in KIND["term"]:
            Z[k] = f.box(s, px=0.18)
        elif k in ("asb", "ast"):
            Z[k] = f.box(s, px=0.16)
        else:
            Z[k] = f.box(s)

    def w(k):
        return Z[k][0]

    def h(k):
        return Z[k][1]

    def Y(t):                    # t: khoảng cách từ mép trên của hình (inch)
        return H0 - t

    def nxt(t0, h0, h1, gap=GAP):
        return t0 + h0 / 2 + gap + h1 / 2

    def note(x, y, text, va="center"):
        """Ghi chú chữ nghiêng nhỏ; trả (rộng, cao) inch để kiểm tràn."""
        o = f.ax.text(x, y, text, ha="left", va=va, fontsize=V.FS - 0.5, style="italic", linespacing=1.25)
        bb = o.get_window_extent(renderer=f.fig.canvas.get_renderer())
        return bb.width / f.fig.dpi, bb.height / f.fig.dpi

    def put(k, x, t):
        kind = "term" if k in KIND["term"] else "dec" if k in KIND["dec"] else "proc"
        if k in ("asb", "ast"):
            f.sub(k, x, Y(t), TXT[k], *Z[k])
        else:
            f.node(k, kind, x, Y(t), TXT[k], *Z[k])

    # ======================= a) chương trình chính =======================
    XA0, XA1 = 0.05, 2.26
    ca, xra = 0.84, 1.80               # cột chính, cột "Xử lý TẮT"
    f.label(XA0, Y(0.05), "a) Chương trình chính")
    t = 0.32 + h("as") / 2
    put("as", ca, t)
    t_ax = nxt(t, h("as"), h("ax"))
    put("ax", ca, t_ax)
    t_d0 = nxt(t_ax, h("ax"), h("ad0"))
    put("ad0", ca, t_d0)
    hs = max(h("asb"), h("ast"))
    t_sb = nxt(t_d0, h("ad0"), hs, 0.18)
    put("asb", ca, t_sb)
    put("ast", xra, t_sb)
    t_m1 = t_sb + hs / 2 + 0.12
    t_d1 = nxt(t_m1, 0, h("ad1"))
    put("ad1", ca, t_d1)
    t_nb = nxt(t_d1, h("ad1"), h("anb"))
    put("anb", ca, t_nb)
    t_m2 = t_nb + h("anb") / 2 + 0.12
    t_ae = nxt(t_m2, 0, h("ae"))
    put("ae", ca, t_ae)

    f.line([f.p("as", "b"), f.p("ax", "t")])
    f.line([f.p("ax", "b"), f.p("ad0", "t")])
    f.yes([f.p("ad0", "b"), f.p("asb", "t")])
    r0 = f.p("ad0", "r")
    f.no([r0, (xra, r0[1]), f.p("ast", "t")])
    f.line([f.p("asb", "b"), (ca, Y(t_m1))], arrow=False)
    f.line([f.p("ast", "b"), (xra, Y(t_m1)), (ca, Y(t_m1))], arrow=False)
    f.dot(ca, Y(t_m1))
    f.line([(ca, Y(t_m1)), f.p("ad1", "t")])
    f.yes([f.p("ad1", "b"), f.p("anb", "t")])
    r1 = f.p("ad1", "r")
    xb = max(r1[0], f.p("anb", "r")[0]) + 0.25
    f.no([r1, (xb, r1[1]), (xb, Y(t_m2)), (ca, Y(t_m2))], arrow=False)
    f.line([f.p("anb", "b"), (ca, Y(t_m2))], arrow=False)
    f.dot(ca, Y(t_m2))
    f.line([(ca, Y(t_m2)), f.p("ae", "t")])
    na = note(XA0 + 0.05, Y(t_ae + h("ae") / 2 + 0.10), NOTE_A, va="top")
    bot_a = t_ae + h("ae") / 2 + 0.10 + na[1]

    # ======================= b) xử lý sự kiện BẬT =======================
    XB0 = 2.40
    lw_ = max(w("blt"), w("bok"), w("bfit"))
    Lb = XB0 + lw_ / 2
    Mb = max(Lb + w("blt") / 2 + 0.24 + w("bdl") / 2,
             Lb + w("bok") / 2 + 0.24 + w("bknn") / 2,
             Lb + w("bfit") / 2 + 0.15 + w("ba2") / 2)
    f.label(XB0, Y(0.05), "b) Chương trình con\nxử lý sự kiện BẬT")
    t_bs = 0.12 + h("bs") / 2
    put("bs", Mb, t_bs)
    t_dl = nxt(t_bs, h("bs"), h("bdl"))
    put("bdl", Mb, t_dl)
    put("blt", Lb, t_dl)
    t_k = max(nxt(t_dl, h("bdl"), h("bknn")), nxt(t_dl, h("blt"), h("bok")))
    put("bknn", Mb, t_k)
    put("bok", Lb, t_k)
    t_a2 = max(nxt(t_k, h("bknn"), h("ba2")), nxt(t_k, h("bok"), h("bfit")))
    put("ba2", Mb, t_a2)
    put("bfit", Lb, t_a2)
    t_a4 = nxt(t_a2, h("ba2"), h("ba4"))
    put("ba4", Mb, t_a4)
    t_a5 = nxt(t_a4, h("ba4"), h("ba5"))
    put("ba5", Mb, t_a5)
    xu = Mb + w("ba2") / 2 + 0.24 + w("bu") / 2
    xg = Mb + w("ba4") / 2 + 0.38 + w("bg") / 2      # 0.38: đủ chỗ chữ "Đúng"
    put("bu", xu, t_a2)
    put("bg", xg, t_a4)
    t_bb = t_a5 + h("ba5") / 2 + 0.12
    t_be = nxt(t_bb, 0, h("be"))
    put("be", Mb, t_be)
    xbus = max(f.p("bu", "r")[0], f.p("bg", "r")[0]) + 0.12

    f.line([f.p("bs", "b"), f.p("bdl", "t")])
    f.yes([f.p("bdl", "l"), f.p("blt", "r")])
    f.no([f.p("bdl", "b"), f.p("bknn", "t")])
    f.line([f.p("blt", "b"), f.p("bok", "t")])
    f.no([f.p("bok", "r"), f.p("bknn", "l")])
    f.yes([f.p("bok", "b"), f.p("bfit", "t")])
    l5 = f.p("ba5", "l")
    f.line([f.p("bfit", "b"), (Lb, l5[1]), l5])
    f.line([f.p("bknn", "b"), f.p("ba2", "t")])
    f.yes([f.p("ba2", "b"), f.p("ba4", "t")])
    f.no([f.p("ba2", "r"), f.p("bu", "l")])
    f.no([f.p("ba4", "b"), f.p("ba5", "t")])
    f.yes([f.p("ba4", "r"), f.p("bg", "l")])
    ur = f.p("bu", "r")
    f.line([ur, (xbus, ur[1]), (xbus, Y(t_bb)), (Mb, Y(t_bb))], arrow=False)
    f.line([f.p("bg", "b"), (xg, Y(t_bb))], arrow=False)
    f.dot(xg, Y(t_bb))
    f.line([f.p("ba5", "b"), (Mb, Y(t_bb))], arrow=False)
    f.dot(Mb, Y(t_bb))
    f.line([(Mb, Y(t_bb)), f.p("be", "t")])
    bot_b = t_be + h("be") / 2

    # ======================= c) xử lý sự kiện TẮT =======================
    T2 = max(bot_a, bot_b) + 0.16          # mép trên lưu đồ c
    XC0 = 0.05
    gG, g45, g5U = 0.38, 0.40, 0.40                 # khoảng ngang: Gộp|b4, b4|b5, b5|đường U
    Mc = w("cg") + gG + w("cb4") / 2                # tạm đặt mép trái khối Gộp ở 0
    x5 = Mc + w("cb4") / 2 + g45 + w("cb5") / 2
    xU = x5 + w("cb5") / 2 + g5U
    off = (XC0 + (W - 0.05)) / 2 - (xU + w("cu") / 2) / 2    # căn giữa lưu đồ c theo bề ngang hình
    Mc, x5, xU = Mc + off, x5 + off, xU + off
    xG = Mc - w("cb4") / 2 - gG - w("cg") / 2
    f.label(XC0, Y(T2 + 0.05), "c) Chương trình con\nxử lý sự kiện TẮT")
    t_cs = T2 + 0.12 + h("cs") / 2
    put("cs", Mc, t_cs)
    t_c1 = nxt(t_cs, h("cs"), h("cb1"))
    put("cb1", Mc, t_c1)
    t_c2 = nxt(t_c1, h("cb1"), h("cb2"))
    put("cb2", Mc, t_c2)
    t_c3 = nxt(t_c2, h("cb2"), h("cb3"))
    put("cb3", Mc, t_c3)
    h45 = max(h("cb4"), h("cb5"), h("cg"))
    t_c4 = nxt(t_c3, h("cb3"), h45, 0.18)
    put("cb4", Mc, t_c4)
    put("cb5", x5, t_c4)
    put("cg", xG, t_c4)
    t_off = nxt(t_c4, h45, max(h("coff"), h("cu")))
    put("coff", Mc, t_off)
    put("cu", xU, t_off)
    t_cb = t_off + max(h("coff"), h("cu")) / 2 + 0.12
    t_ce = nxt(t_cb, 0, h("ce"))
    put("ce", Mc, t_ce)

    f.line([f.p("cs", "b"), f.p("cb1", "t")])
    r1 = f.p("cb1", "r")
    f.yes([r1, (xU, r1[1]), f.p("cu", "t")])
    f.no([f.p("cb1", "b"), f.p("cb2", "t")])
    f.line([f.p("cb2", "b"), f.p("cb3", "t")])
    f.yes([f.p("cb3", "b"), f.p("cb4", "t")])
    r3 = f.p("cb3", "r")
    f.no([r3, (x5, r3[1]), f.p("cb5", "t")])
    f.yes([f.p("cb4", "l"), f.p("cg", "r")])
    f.no([f.p("cb4", "b"), f.p("coff", "t")])
    roff = f.p("coff", "r")
    f.yes([f.p("cb5", "b"), (x5, roff[1]), roff])
    r5 = f.p("cb5", "r")
    f.no([r5, (xU, r5[1])], arrow=False)
    f.dot(xU, r5[1])
    f.line([f.p("cg", "b"), (xG, Y(t_cb)), (xU, Y(t_cb)), f.p("cu", "b")], arrow=False)
    f.line([f.p("coff", "b"), (Mc, Y(t_cb))], arrow=False)
    f.dot(Mc, Y(t_cb))
    f.line([(Mc, Y(t_cb)), f.p("ce", "t")])
    xn = Mc + w("ce") / 2 + 0.45
    nc = note(xn, Y(t_ce), NOTE_C)
    bot = max(t_ce + h("ce") / 2, t_ce + nc[1] / 2) + 0.06

    # đường phân cách
    xs = (XA1 + XB0) / 2 - 0.03
    f.ax.plot([xs, xs], [Y(0.03), Y(T2 - 0.08)], color=SEP, lw=0.6)
    f.ax.plot([0.03, W - 0.03], [Y(T2 - 0.08)] * 2, color=SEP, lw=0.6)

    print(f"a: phải {max(f.p('ast', 'r')[0], xb, XA0 + 0.05 + na[0]):.2f}  b: trái {XB0:.2f} phải {xbus:.2f}  "
          f"c: trái {xG - w('cg') / 2:.2f} phải {f.p('cu', 'r')[0]:.2f}  ghi chú c: {xn:.2f}–{xn + nc[0]:.2f}")
    print(f"cao: a {bot_a:.2f}  b {bot_b:.2f}  c {bot - T2:.2f}  tổng {bot:.2f} in")
    f.ax.set_ylim(H0 - bot, H0)
    f.fig.set_size_inches(W, bot)
    f.save(name)


if __name__ == "__main__":
    ve()
