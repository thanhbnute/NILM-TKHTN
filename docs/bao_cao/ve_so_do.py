"""Vẽ các sơ đồ khối cho báo cáo (PNG, 200 dpi) vào docs/bao_cao/hinh/.

Chạy:  py -3.11 -I docs/bao_cao/ve_so_do.py
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                       # noqa: E402
from matplotlib.patches import FancyBboxPatch, Rectangle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "hinh")
plt.rcParams["font.family"] = "Arial"

EDGE = "#333333"
HV = "#fbe3e3"      # vùng 220 V
LV = "#e8f0fb"      # vùng hạ áp
MCU = "#fff4d6"


def box(ax, x, y, w, h, text, fc="white", bold=False, size=9):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=fc, ec=EDGE, lw=1.0))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size,
            fontweight="bold" if bold else "normal", wrap=True)
    return (x, y, w, h)


def arrow(ax, x1, y1, x2, y2, text="", two=False, dy=0.12):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="<|-|>" if two else "-|>", color=EDGE, lw=1.0,
                                shrinkA=0, shrinkB=0))
    if text:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + dy, text, ha="center", va="bottom", fontsize=7.5, color="#444")


def so_do_phan_cung():
    fig, ax = plt.subplots(figsize=(11, 6.2))
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 6.2)
    ax.axis("off")
    ax.add_patch(Rectangle((0.1, 0.25), 3.55, 5.6, fc=HV, ec="#c66", lw=1, ls="--"))
    ax.text(0.2, 5.62, "Vùng 220 V (cách ly ≥ 6 mm)", fontsize=8.5, color="#a33", fontweight="bold")
    ax.add_patch(Rectangle((3.85, 0.25), 7.05, 5.6, fc=LV, ec="#68a", lw=1, ls="--"))
    ax.text(3.95, 5.62, "Vùng hạ áp (≤ 18 V)", fontsize=8.5, color="#357", fontweight="bold")

    box(ax, 0.25, 4.45, 1.5, 0.9, "Ổ cắm IEC C8 (J1)\ncầu chì 0,2 A F\nMOV 07D471K", size=8)
    box(ax, 0.25, 1.1, 1.5, 0.9, "Dây pha cấp\ncho tải\n(ổ cắm kéo dài)", size=8)
    box(ax, 2.1, 4.6, 1.4, 0.75, "Biến áp T1\n9 VAC (chỉ đo)", size=8)
    box(ax, 2.1, 3.3, 1.4, 0.75, "Biến áp T2\n9 VAC (nguồn)", size=8)
    box(ax, 2.1, 1.1, 1.4, 0.9, "Biến dòng\nSCT-013-000\n100 A : 50 mA", size=8)
    arrow(ax, 1.75, 4.95, 2.1, 4.95)
    arrow(ax, 1.75, 4.7, 2.1, 3.7)
    ax.plot([1.0, 1.0], [4.45, 2.0], color=EDGE, lw=1.0, ls=":")
    ax.text(1.05, 3.1, "dây pha của tải\nđi qua lõi CT", fontsize=7, color="#444")
    arrow(ax, 1.75, 1.55, 2.1, 1.55)

    box(ax, 4.0, 4.45, 2.0, 0.95, "Phân áp 180 kΩ / 12 kΩ\nVMID_V, lọc RC\n11,25 kΩ – 10 nF", size=8)
    box(ax, 4.0, 3.2, 2.0, 0.95, "Cầu 4 × 1N4007\n2200 µF / 25 V\nL7805 + tản nhôm", size=8)
    box(ax, 4.0, 1.0, 2.0, 1.15, "Burden 180 Ω\nVMID_I, lọc RC\n10 kΩ – 10 nF\njack PJ-307 (J2)", size=8)
    arrow(ax, 3.5, 4.95, 4.0, 4.95)
    arrow(ax, 3.5, 3.675, 4.0, 3.675)
    arrow(ax, 3.5, 1.55, 4.0, 1.55)

    box(ax, 6.6, 1.35, 2.0, 3.75, "STM32F103C8T6\n(Blue Pill)\n\nADC1 + ADC2\nđồng thời 3,2 kHz\nFreeRTOS\nRTC + VBAT", fc=MCU,
        size=8.5)
    arrow(ax, 6.0, 4.925, 6.6, 4.925, "PA0", dy=0.04)
    arrow(ax, 6.0, 3.675, 6.6, 3.675, "5 V", dy=0.04)
    arrow(ax, 6.0, 1.575, 6.6, 1.575, "PA1", dy=0.04)

    ys = (4.4, 3.65, 2.9, 2.15, 1.4)
    labels = ("OLED SSD1306\nI2C PB6/PB7", "2 nút Học/Chọn\nPB12/PB13", "PZEM-004T v3\nUSART3 PB10/11",
              "PC (UART)\nUSART1 PA9/10", "Pin CR2032\nVBAT (RTC)")
    kinds = ("out", "in", "two", "two", "in")
    for y, t, k in zip(ys, labels, kinds):
        box(ax, 9.2, y, 1.55, 0.62, t, size=8)
        c = y + 0.31
        if k == "in":
            arrow(ax, 9.2, c, 8.6, c)
        else:
            arrow(ax, 8.6, c, 9.2, c, two=(k == "two"))
    box(ax, 6.6, 0.4, 2.0, 0.65, "ST-Link V2 (SWD)\nPA13/PA14", size=8)
    arrow(ax, 7.6, 1.05, 7.6, 1.35, two=True)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "so_do_khoi_phan_cung.png"), dpi=200)
    plt.close(fig)


def so_do_firmware():
    fig, ax = plt.subplots(figsize=(11, 5.6))
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 5.6)
    ax.axis("off")
    box(ax, 0.2, 4.2, 2.0, 0.9, "TIM3 3.200 Hz → ADC kép\n→ DMA vòng 2 × 64 cặp\n(ngắt nửa / đầy, 20 ms)", fc=MCU, size=8)
    box(ax, 2.8, 4.2, 2.2, 0.9, "T_Measure (AboveNormal)\nDSP 1 khung: Vrms, Irms,\nP, Q, f, h3, h5 → MeasFrame", size=8)
    box(ax, 5.6, 4.2, 2.4, 0.9, "T_NILM (Normal)\n5 khung → mẫu 10 Hz → phát hiện\nsự kiện → kNN → cộng kWh", size=8)
    box(ax, 8.6, 4.2, 2.2, 0.9, "Tập học, kWh từng thiết bị\n(dữ liệu chung, khóa mutex)", fc="#eef6ea", size=8)
    arrow(ax, 2.2, 4.65, 2.8, 4.65, "cờ ngắt")
    arrow(ax, 5.0, 4.65, 5.6, 4.65, "hàng đợi")
    arrow(ax, 8.0, 4.65, 8.6, 4.65)

    box(ax, 0.2, 2.2, 2.0, 0.9, "T_Pzem (BelowNormal)\nModbus-RTU 1 s\n(khi bật pzem on)", size=8)
    box(ax, 2.8, 2.2, 2.2, 0.9, "T_Comm (Normal)\nlệnh UART, luồng khung đo,\nnạp tập học từ PC", size=8)
    box(ax, 5.6, 2.2, 2.4, 0.9, "T_UI (Low)\n200 ms (50 ms khi giữ nút)\nvẽ OLED, đọc 2 nút, học", size=8)
    box(ax, 8.6, 2.2, 2.2, 0.9, "T_Storage (Low)\nflash trang 60–63, 10 phút\nhoặc ghi khẩn khi mất điện", size=8)
    arrow(ax, 9.7, 4.2, 9.7, 3.1, two=True)
    arrow(ax, 6.8, 4.2, 6.8, 3.1, two=True)
    ax.text(6.88, 3.62, "đọc ảnh chụp,\ngửi lệnh học", fontsize=7.5, color="#444", va="center")
    arrow(ax, 3.9, 4.2, 3.9, 3.1)
    ax.text(3.98, 3.62, "khung đo", fontsize=7.5, color="#444", va="center")
    arrow(ax, 2.2, 2.65, 2.8, 2.65)
    ax.text(2.5, 2.55, "khung\nPZEM", ha="center", va="top", fontsize=7.5, color="#444")

    box(ax, 0.2, 0.4, 10.6, 0.9, "T_Super (High), 500 ms: kiểm nhịp sống của mọi task, chỉ nạp watchdog IWDG (≈ 2 s) "
        "khi tất cả còn chạy; nháy LED PC13", fc="#f3f3f3", size=8.5)
    for x in (1.2, 3.9, 6.8, 9.7):
        ax.plot([x, x], [1.3, 2.2], color="#999", lw=0.8, ls=":")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "so_do_firmware.png"), dpi=200)
    plt.close(fig)


def main():
    os.makedirs(OUT, exist_ok=True)
    so_do_phan_cung()
    so_do_firmware()
    sys.stdout.reconfigure(encoding="utf-8")
    print("Đã vẽ vào", OUT)


if __name__ == "__main__":
    main()
