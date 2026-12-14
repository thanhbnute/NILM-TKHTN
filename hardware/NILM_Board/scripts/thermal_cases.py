"""Tạo các ca mô phỏng nhiệt KiTherm cho NILM_Board, và chạy chúng nếu cần.

Chạy trong thư mục hardware/NILM_Board:
    py scripts/thermal_cases.py --list                     # liệt kê các ca
    py scripts/thermal_cases.py xau_nhat_tan_nhom          # chỉ ghi NILM_Board.thermal.json cho ca này
    py scripts/thermal_cases.py dien_hinh xau_nhat --run   # ghi file, rồi chạy kitherm check / run / report-pdf
    py scripts/thermal_cases.py all --run                  # chạy cả 7 ca, khoảng 10 phút trên máy có GPU MX330

Cách dùng kết quả:
- Nhiệt độ của từng linh kiện xem bằng scripts/thermal_parts.py.
- Kết quả 6/12/2026 có ở sim/ket_qua/kitherm_2026-12-06/README.md và docs/00 mục B7.4.

Script chỉ ghi NILM_Board.thermal.json, không đụng .kicad_pcb. Mọi lần chạy đều ép KT_SOLVER=own (SPARTA, GPU) nên
không gọi Elmer. Hai nhóm ca dùng hai lưới khác nhau, mỗi lần đổi nhóm KiTherm tự dựng lại lưới (khoảng 3–4 phút):
- nhóm có biến áp: T1, T2 là nguồn nhiệt;
- nhóm *_chua_BA: chỉ có U1 và D1–D4.

Nguồn số liệu công suất:
- U1, D1–D4: .claude/skills/kitherm-pcb-thermal/scripts/heat_sources.py
    điển hình:  --vsec 10.5 --iload 0.05 --ta 35
    xấu nhất:   --vsec 12.5 --iload 0.1  --ta 45
- T1, T2: ước tính [Ước đoán], xem docs/00 mục B7.4. Đo được thì sửa ở TRANSFORMER bên dưới.
    lõi khoảng 0,30 W ở 220 V và 0,35 W ở 242 V (tăng theo V²);
    dây đồng của T2 = I_rms² · 13,5 Ω, với I_rms ≈ 1,8–2 · I_dc: 0,14 W ở 50 mA, 0,54 W ở 100 mA.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

BOARD_DIR = Path(__file__).resolve().parent.parent
CFG = BOARD_DIR / "NILM_Board.thermal.json"

# Thân linh kiện, tính trong toạ độ footprint (mm); t là chiều cao, k là W/mK.
U1_BODY = dict(preset="custom", contact="full",
               body=dict(w=10.0, h=4.8, cx=2.54, cy=-0.87, t=15.0, k=20.0),      # TO-220 đứng
               attach=dict(t=0.0, k=58.0))
D_BODY = dict(preset="custom", contact="full",
              body=dict(w=12.4, h=2.7, cx=5.08, cy=0.0, t=2.7, k=10.0),           # DO-41 nằm
              attach=dict(t=0.0, k=58.0))
# Biến áp 220V/9V: khối 30 x 35 x 32 mm theo ảnh của shop (6/12/2026), trùng lớp fab của footprint R21mm (tâm thân
# cách chân sơ cấp trên 10,5 mm theo chiều ngang). Kết quả mô phỏng ngày 6/12 chạy với khối cũ 32 x 35 x 29 mm.
# k = 5 là hệ số hiệu dụng của lõi thép, cuộn dây và khung nhựa [Ước đoán]. Thân chỉ chạm board qua các pad của
# footprint, mỗi pad là một cột cao 2 mm.
T_BODY = dict(preset="custom", contact="pads",
              body=dict(w=30.0, h=35.0, cx=10.5, cy=10.0, t=32.0, k=5.0),
              attach=dict(t=2.0, k=58.0))

# Tản nhôm kẹp vào U1, quy về một hệ số h đặt trên mặt trên thân U1: h = 1 / ((θSA + θCS) · A)
THETA_SA, THETA_CS = 30.0, 1.0                       # °C/W, θSA là [Ước đoán] cho tản 20x15x10 mm
H_HEATSINK = 1.0 / ((THETA_SA + THETA_CS) * U1_BODY["body"]["w"] * U1_BODY["body"]["h"] * 1e-6)

TYPICAL = dict(ta=35.0, U1=0.402, D=0.0244)
WORST = dict(ta=45.0, U1=1.075, D=0.0489)
TRANSFORMER = {"typ": dict(T1=0.30, T2=0.45), "worst": dict(T1=0.35, T2=0.90), "none": dict(T1=None, T2=None)}

CASES = {
    # ca chính, có biến áp
    "dien_hinh":                      dict(**TYPICAL, **TRANSFORMER["typ"], hs=False, rad=True),
    "xau_nhat":                       dict(**WORST, **TRANSFORMER["worst"], hs=False, rad=True),
    "xau_nhat_tan_nhom":              dict(**WORST, **TRANSFORMER["worst"], hs=True, rad=True),
    # chưa có biến áp, giữ lại để so sánh
    "dien_hinh_chua_BA":              dict(**TYPICAL, **TRANSFORMER["none"], hs=False, rad=True),
    "xau_nhat_chua_BA":               dict(**WORST, **TRANSFORMER["none"], hs=False, rad=True),
    "xau_nhat_tan_nhom_chua_BA":      dict(**WORST, **TRANSFORMER["none"], hs=True, rad=True),
    "dien_hinh_chua_BA_khong_buc_xa": dict(**TYPICAL, **TRANSFORMER["none"], hs=False, rad=False),
}
# Thứ tự chạy với "all": cùng nhóm lưới đi liền nhau
ORDER = ["dien_hinh_chua_BA_khong_buc_xa", "dien_hinh_chua_BA", "xau_nhat_chua_BA", "xau_nhat_tan_nhom_chua_BA",
         "dien_hinh", "xau_nhat", "xau_nhat_tan_nhom"]

NATURAL_SURFACES = ["top_cu", "top_bare", "bottom_cu", "bottom_bare", "edges", "sources_top", "sources_sides"]

# Cỡ lưới tự động theo từng nguồn nhiệt (KiTherm "per_part"): sát nguồn = cạnh nhỏ / 10, trong thân = min(t/4, cạnh/8).
# Không bật thì vùng quanh 2 biến áp 32 x 35 mm cũng chia 0,3 mm: 600 nghìn nút, cần 2,34 GiB bộ nhớ GPU, trong khi
# MX330 chỉ có 1,92 GiB (thử ngày 6/12/2026).
MESH_PER_PART = True


def source(ref: str, power: float, tmpl: dict) -> dict:
    s = json.loads(json.dumps(tmpl))
    return dict(ref=ref, power=power, **s)


def make_case(base: dict, name: str) -> dict:
    c = CASES[name]
    p = {k: v for k, v in base.items() if k not in ("case", "sources", "boundaries", "ambient_C")}
    srcs = [source("U1", c["U1"], U1_BODY)] + [source(f"D{i}", c["D"], D_BODY) for i in range(1, 5)]
    for t in ("T1", "T2"):
        if c[t] is not None:
            srcs.append(source(t, c[t], T_BODY))
    nat = {"name": "Doi luu tu nhien trong hop", "type": "convection", "h_mode": "natural",
           "surfaces": list(NATURAL_SURFACES)}
    if c["rad"]:
        nat["emissivity"] = 0.9          # nhựa, FR-4, lớp phủ; đồng hở tự lấy theo lớp phủ (materials.finish)
    bcs = [nat]
    if c["hs"]:
        nat["surfaces"] = [s for s in nat["surfaces"] if s != "sources_top"] + \
            [f"src_{s['ref']}_top" for s in srcs if s["ref"] != "U1"]
        bcs.append({"name": f"Tan nhom U1 (theta_SA {THETA_SA:g} + theta_CS {THETA_CS:g} C/W)",
                    "type": "convection", "h": round(H_HEATSINK, 1), "surfaces": ["src_U1_top"]})
    p.update(case=name, ambient_C=c["ta"], sources=srcs, boundaries=bcs)
    p["mesh"] = dict(p.get("mesh") or {}, per_part=MESH_PER_PART)
    return p


def kitherm_exe() -> str:
    exe = shutil.which("kitherm") or str(Path.home() / ".local" / "bin" / "kitherm.exe")
    if not Path(exe).exists() and not shutil.which(exe):
        sys.exit("Không tìm thấy lệnh kitherm (xem CLAUDE.md, mục Công cụ trên máy)")
    return exe


def run(name: str, log_dir: Path) -> None:
    env = dict(os.environ, KT_SOLVER="own")
    exe = kitherm_exe()
    log = log_dir / f"run_{name}.log"
    with open(log, "w", encoding="utf-8", errors="replace") as fh:
        for step in (["check"], ["run", "--case", name], ["report-pdf", "--case", name]):
            r = subprocess.run([exe, step[0], CFG.name, *step[1:]], cwd=BOARD_DIR, env=env,
                               stdout=fh, stderr=subprocess.STDOUT)
            if r.returncode != 0:
                sys.exit(f"{name}: kitherm {step[0]} lỗi (mã {r.returncode}), xem {log}")
    res = json.loads((BOARD_DIR / "thermal_sim" / name / "results.json").read_text(encoding="utf-8"))
    srcs = ", ".join(f"{s['ref']} {s['T_max_C']:.1f}" for s in res["sources"])
    print(f"{name}: sai số năng lượng {res['energy_error_pct']:+.3f} %, Tmax (°C): {srcs}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cases", nargs="*", help="tên ca, hoặc all")
    ap.add_argument("--list", action="store_true", help="liệt kê các ca")
    ap.add_argument("--run", action="store_true", help="chạy kitherm sau khi ghi file cấu hình")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if a.list or not a.cases:
        for n in ORDER:
            c = CASES[n]
            print(f"{n:32s} Ta {c['ta']:g} °C, U1 {c['U1']} W, D {c['D']} W, T1 {c['T1']}, T2 {c['T2']}, "
                  f"tản nhôm {'có' if c['hs'] else 'không'}, bức xạ {'có' if c['rad'] else 'không'}")
        return
    names = ORDER if a.cases == ["all"] else a.cases
    bad = [n for n in names if n not in CASES]
    if bad:
        sys.exit(f"Không có ca: {bad}. Xem --list")
    base = json.loads(CFG.read_text(encoding="utf-8"))
    log_dir = BOARD_DIR / "thermal_sim"
    log_dir.mkdir(exist_ok=True)
    for n in names:
        CFG.write_text(json.dumps(make_case(base, n), indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"đã ghi {CFG.name} cho ca {n}")
        if a.run:
            run(n, log_dir)


if __name__ == "__main__":
    main()
