"""Vẽ Hình KH.1 (biểu đồ Gantt) từ ke_hoach.py.

Chạy:  py -3.11 -I ve_gantt.py [thư_mục_ra]      -> gantt.png (200 dpi, rộng 16,5 cm)
"""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ke_hoach as K  # noqa: E402

plt.rcParams["font.family"] = "Arial"
plt.rcParams["hatch.linewidth"] = 0.8
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
MAU = {"TV1": "#257de0", "TV2": "#f47230", "TV3": "#00b894", "nhieu": "#f2a600"}
FS = 6.5


def mau(tv):
    return MAU.get(tv, MAU["nhieu"])


def main(out_dir):
    rows = []                       # (loại, id, nhãn, dữ liệu)
    for g in ["1", "2", "3", "4", "5"]:
        vs = [v for v in K.VIEC if v[0][0] == g]
        rows.append(("nhom", g, f"{g}  {K.NHOM[g]}", vs))
        for v in vs:
            rows.append(("viec", v[0], f"{v[0]}  {v[1]}", v))
    n = len(rows)
    y = {r[1]: i for i, r in enumerate(rows)}

    fig, ax = plt.subplots(figsize=(16.5 / 2.54, 0.43 / 2.54 * n + 2.6 / 2.54), dpi=200)
    x0, x1 = 2, 29
    ax.set_xlim(x0, x1)
    ax.set_ylim(n - 0.4, -1.75)

    # nền 3 vòng xoắn ốc
    for i, (a, b, ten) in enumerate(K.VONG):
        ax.axvspan(a, b, color="#f4f4f4" if i % 2 == 0 else "#fbfbfb", zorder=0, lw=0)
        ax.text((a + b) / 2, -0.75, ten, ha="center", va="center", fontsize=FS, color=INK2)
    for d in range(x0, x1 + 1):
        ax.axvline(d, color=GRID, lw=0.4, zorder=0.5)

    # mốc thời gian
    ax.axvline(K.HAN_NOP + 1, color=INK, lw=0.9, ls=(0, (4, 2)), zorder=3)
    ax.text(K.HAN_NOP + 0.9, -1.4, "Hạn nộp 22/12", fontsize=FS - 0.5, color=INK, ha="right", va="center")
    ax.axvline(K.NGAY_CAP_NHAT + 1, color=INK2, lw=0.8, ls=(0, (1, 1.5)), zorder=3)
    ax.text(K.NGAY_CAP_NHAT + 1.1, -1.4, "Cập nhật 24/12", fontsize=FS - 0.5, color=INK2, ha="left", va="center")

    h_kh, h_tt = 0.62, 0.40
    for kind, rid, label, data in rows:
        yi = y[rid]
        if kind == "nhom":
            a = min(v[8][0] for v in data)
            b = max(v[8][1] for v in data)
            ax.barh(yi, b - a, left=a, height=0.22, color="#4d4d4d", zorder=2)
            ax.text(x0 - 0.15, yi, label, ha="right", va="center", fontsize=FS, fontweight="bold", color=INK)
            continue
        v = data
        (ka, kb), (ta, tb) = v[7], v[8]
        c = mau(v[5])
        ax.barh(yi, kb - ka, left=ka, height=h_kh, color="#dcdcdc", zorder=1.5, lw=0)
        # phần đúng hạn, phần trễ (gạch chéo), phần dự kiến sau ngày cập nhật (nhạt + gạch)
        on = min(tb, max(kb, ta))
        if on > ta:
            ax.barh(yi, on - ta, left=ta, height=h_tt, color=c, zorder=2, lw=0)
        if tb > on:
            cut = max(on, min(tb, K.NGAY_CAP_NHAT + 1))
            if cut > on:
                ax.barh(yi, cut - on, left=on, height=h_tt, color=c, zorder=2, hatch="////",
                        edgecolor="white", lw=0)
            if tb > cut:
                ax.barh(yi, tb - cut, left=cut, height=h_tt, color=c, alpha=0.45, zorder=2, hatch="////",
                        edgecolor="white", lw=0)
        ax.text(x0 - 0.15, yi, label, ha="right", va="center", fontsize=FS, color=INK)
        ax.text(tb + (0.45 if v[0] in ("2.3.1", "5.1.2") else 0.15), yi, v[5].replace(" + ", "+"), ha="left", va="center", fontsize=FS - 0.8, color=INK2)
        if v[0] in ("2.3.1", "5.1.2"):
            for xm, fill in ((kb, "white"), (tb, INK)) if v[0] == "5.1.2" else ((tb, INK),):
                ax.plot(xm, yi, marker="D", ms=4.2, mfc=fill, mec=INK, mew=0.8, zorder=4)

    # mũi tên phụ thuộc (việc trước -> việc sau), theo ngày thực tế
    ids = {v[0]: v for v in K.VIEC}
    for v in K.VIEC:
        for t in v[6]:
            px, py = ids[t][8][1], y[t]
            sx, sy = v[8][0], y[v[0]]
            dy = 0.22 if sy > py else -0.22
            ax.plot([px, px], [py + dy, sy], color="#8c8c8c", lw=0.45, zorder=2.5)
            if sx - px > 0.05:
                ax.annotate("", xy=(sx, sy), xytext=(px, sy), zorder=2.5,
                            arrowprops=dict(arrowstyle="-|>", lw=0.45, color="#8c8c8c", mutation_scale=5,
                                            shrinkA=0, shrinkB=0))
            else:
                ax.plot(px, sy - dy * 0.9, marker="v" if dy > 0 else "^", ms=2.4, color="#8c8c8c", zorder=2.5)

    ax.set_yticks([])
    ticks = list(range(2, 29, 2))
    ax.set_xticks([t + 0.5 for t in ticks])
    ax.set_xticklabels([f"{t}/12" for t in ticks], fontsize=FS, color=INK2)
    ax.tick_params(axis="x", length=0, pad=2)
    for s in ("left", "right", "top"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#bdbdbd")
    ax.spines["bottom"].set_linewidth(0.6)

    leg = [Patch(color=MAU["TV1"], label="TV1 phần cứng"), Patch(color=MAU["TV2"], label="TV2 firmware"),
           Patch(color=MAU["TV3"], label="TV3 thuật toán, báo cáo"),
           Patch(color=MAU["nhieu"], label="Nhiều thành viên"),
           Patch(color="#dcdcdc", label="Kế hoạch"),
           Patch(facecolor="#8c8c8c", hatch="////", edgecolor="white", label="Trễ / dự kiến"),
           plt.Line2D([], [], marker="D", ls="", mfc="white", mec=INK, ms=4, label="Mốc (kế hoạch)"),
           plt.Line2D([], [], marker="D", ls="", mfc=INK, mec=INK, ms=4, label="Mốc (thực tế, dự kiến)")]
    ax.legend(handles=leg, loc="upper center", bbox_to_anchor=(0.36, -0.035), ncol=4, fontsize=FS - 0.3,
              frameon=False, handlelength=1.6, columnspacing=1.2)
    fig.subplots_adjust(left=0.27, right=0.985, top=0.99, bottom=0.09)
    out = os.path.join(out_dir, "gantt.png")
    fig.savefig(out, dpi=200)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else HERE)
