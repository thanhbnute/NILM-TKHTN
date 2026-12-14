"""tao_nhan.py — Tạo nhan.csv (nhãn bật/tắt) cho dữ liệu ngày 14/12/2026 bằng ngưỡng riêng từng thiết bị.

Chạy:  py -3.11 -I data/raw/2026-12-14/tao_nhan.py            (in ra khác biệt so với nhan.csv hiện có)
       py -3.11 -I data/raw/2026-12-14/tao_nhan.py --ghi      (ghi đè nhan.csv)

Cách làm: trung bình 5 khung (10 Hz), so ngưỡng theo từng thiết bị, chống dội 0,8 s (trạng thái mới phải giữ 8 mẫu).
Thứ tự phiên và thao tác theo ghi chép khi thu (README.md cùng thư mục). Đây là nhãn bán tự động: ngưỡng do người chọn
theo từng phiên, không dùng thuật toán NILM, nên dùng làm "đáp án" để chấm nilm_ref.py được.
Hai nhãn suy từ dữ liệu (người dùng chưa xác nhận lúc thu, xem README mục "Nhãn suy từ dữ liệu"):
  - p8 ~18,9 s quạt số 3 tắt (quạt chạy sẵn từ phiên trước);
  - p5 ~327 s quạt số 3 bật lại (sau khi tắt ở ~248 s).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

D = Path(__file__).resolve().parent
MINLEN = 8          # 0,8 s


def load(f: str):
    d = np.genfromtxt(D / f, delimiter=",", names=True)
    d = d[~np.isnan(d["p_dW"])]
    n = len(d) // 5 * 5
    r = lambda k: d[k][:n].reshape(-1, 5).mean(1)  # noqa: E731
    return r("host_s"), r("p_dW") / 10, r("q_dvar") / 10, r("h3_mA")


def edges(t, x, thr, minlen=MINLEN):
    on = x > thr
    st, out, k = on[0], [], 0
    while k < len(on):
        if on[k] != st and np.all(on[k:k + minlen] == on[k]):
            st = on[k]
            out.append((t[k], "bat" if st else "tat"))
        k += 1
    return on[0], out


def first_after(t, cond, t_from=0.0, minlen=MINLEN):
    """Thời điểm đầu tiên sau t_from mà cond đúng liên tục minlen mẫu."""
    for k in range(len(t)):
        if t[k] >= t_from and np.all(cond[k:k + minlen]):
            return t[k]
    return None


def must(t_found, what: str) -> float:
    if t_found is None:
        raise SystemExit(f"tao_nhan: không tìm thấy mốc '{what}' — dữ liệu khác ghi chép, kiểm lại README")
    return t_found


SPEC = [  # file, thiết bị, tín hiệu, ngưỡng (W hoặc mA)
    ("p1_binh_dun.csv", "am_dun", "p", 500),
    ("p2_banui.csv", "ban_ui", "p", 400),
    ("p3_sac_laptop.csv", "sac_laptop", "h3", 25),
    ("p6_quat_so3_kiemlai.csv", "quat_so3", "p", 12),
    ("p8_banui_treo.csv", "ban_ui", "p", 400),
    ("p5_ket_hop.csv", "sac_laptop", "h3", 25),
    ("p5_ket_hop.csv", "am_dun", "p", 500),
]


def build() -> list[tuple[str, float, str, str]]:
    rows = []
    for f, dev, sig, thr in SPEC:
        t, p, q, h = load(f)
        x = {"p": p, "h3": h}[sig]
        if f == "p5_ket_hop.csv" and dev == "sac_laptop":
            x = x * (p < 500)                       # h3 tăng theo ấm đun (méo áp) → chỉ xét khi ấm tắt
        _, ev = edges(t, x, thr)
        rows += [(f, round(tt, 1), dev, a) for tt, a in ev]
    # p4 / p7: quạt, số 3 rồi số 1 theo thứ tự thao tác; mốc chia theo ghi chép phiên
    for f, split in (("p4_quat_so3_so1.csv", 275), ("p7_quat_chu_ky_dai.csv", 245)):
        t, p, q, h = load(f)
        _, ev = edges(t, p, 12)
        rows += [(f, round(tt, 1), "quat_so3" if tt < split else "quat_so1", a) for tt, a in ev]
    # p5: quạt chạy sẵn, tắt khi P < 10 W lần đầu; bật lại khi P > 12 W (ấm, sạc đều tắt) sau lúc tắt
    t, p, q, h = load("p5_ket_hop.csv")
    t_off = must(first_after(t, p < 10), "p5 tắt quạt")
    rows.append(("p5_ket_hop.csv", round(t_off, 1), "quat_so3", "tat"))
    t_on = first_after(t, (p > 12) & (h < 25) & (p < 500), t_off + 5)
    if t_on is not None:
        rows.append(("p5_ket_hop.csv", round(t_on, 1), "quat_so3", "bat"))
    # p8: quạt chạy sẵn từ phiên trước, tắt khi P < 10 W lần đầu (bàn ủi lúc đó đang tắt)
    t, p, q, h = load("p8_banui_treo.csv")
    rows.append(("p8_banui_treo.csv", round(must(first_after(t, p < 10), "p8 tắt quạt"), 1), "quat_so3", "tat"))
    rows.sort()
    return rows


def main() -> int:
    rows = build()
    text = "file,t_s,thiet_bi,hanh_dong\n" + "".join(f"{f},{ts},{d},{a}\n" for f, ts, d, a in rows)
    old = (D / "nhan.csv").read_text(encoding="utf-8") if (D / "nhan.csv").exists() else ""
    old_set, new_set = set(old.splitlines()[1:]), set(text.splitlines()[1:])
    for ln in sorted(old_set - new_set):
        print("- " + ln)
    for ln in sorted(new_set - old_set):
        print("+ " + ln)
    print(f"{len(rows)} nhan ({len(new_set - old_set)} moi, {len(old_set - new_set)} bo)")
    if "--ghi" in sys.argv:
        (D / "nhan.csv").write_text(text, encoding="utf-8", newline="")
        print("da ghi nhan.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
