"""Nhiệt độ mạch in dưới từng linh kiện, lấy từ kết quả KiTherm. Script chỉ đọc, không sửa gì.

Script cần NumPy và module kitherm, nên phải chạy bằng Python của KiTherm (Python của máy không có kitherm).
Chạy trong thư mục hardware/NILM_Board:
    $KT = "$env:APPDATA\\uv\\tools\\kitherm\\Scripts\\python.exe"             # PowerShell
    & $KT scripts/thermal_parts.py dien_hinh xau_nhat xau_nhat_tan_nhom
    & $KT scripts/thermal_parts.py dien_hinh xau_nhat --refs U1,C1,C2,U2 --md  # in bảng markdown

Với mỗi linh kiện, script lấy các nút lưới của mạch in (bỏ phần thân nguồn nhiệt cao hơn mặt board) nằm trong
khung courtyard của footprint, rồi in Tmax / Tmean (°C). Riêng nguồn nhiệt (U1, D1–D4, T1, T2) có thêm cột
"thân": nhiệt độ lớn nhất của thân, lấy từ results.json.

Mỗi ca ghi thêm file thermal_sim/<ca>/parts_T.json.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from kitherm import kicad, results

BOARD_DIR = Path(__file__).resolve().parent.parent
SIM = BOARD_DIR / "thermal_sim"


def sample(board, case: str) -> dict:
    """Trả về {ref: dict(value, Tmax, Tmean, body)}; Tmax, Tmean là nhiệt độ mạch in dưới footprint."""
    model = json.loads((SIM / case / "case.json").read_text(encoding="utf-8")) \
        if (SIM / case / "case.json").exists() else {}
    if (model.get("geometry") or {}).get("region"):
        raise SystemExit(f"{case}: ca có region (chỉ mô phỏng một phần board), script chưa hỗ trợ")
    X, _, _, temp, *_ = results.read_vtu(SIM / case / "mesh" / "case_t0001.vtu")
    tc = temp - 273.15 if temp.max() > 200 else temp
    x0, y0, x1, y1 = board.bbox
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2               # KiTherm: u = x - cx, v = cy - y, z = 0 ở mặt dưới
    zb = sum(l.thickness for l in board.stackup) + 1e-3
    on_board = X[:, 2] <= zb
    res = json.loads((SIM / case / "results.json").read_text(encoding="utf-8"))
    body = {s["ref"]: s["T_max_C"] for s in res["sources"]}
    out = {}
    for f in board.footprints:
        poly = f.box_board(f.local_box())
        us = [x - cx for x, _ in poly]
        vs = [cy - y for _, y in poly]
        sel = on_board & (X[:, 0] >= min(us)) & (X[:, 0] <= max(us)) & (X[:, 1] >= min(vs)) & (X[:, 1] <= max(vs))
        if not sel.any():
            continue
        out[f.ref] = dict(value=f.value, Tmax=round(float(tc[sel].max()), 2), Tmean=round(float(tc[sel].mean()), 2),
                          body=body.get(f.ref))
    return dict(case=case, T_ref_C=res["T_ref_C"], parts=out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cases", nargs="+")
    ap.add_argument("--refs", help="chỉ in các linh kiện này, cách nhau bằng dấu phẩy")
    ap.add_argument("--md", action="store_true", help="in bảng markdown")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    board = kicad.load_board(BOARD_DIR / "NILM_Board.kicad_pcb")
    data = {}
    for c in a.cases:
        data[c] = sample(board, c)
        (SIM / c / "parts_T.json").write_text(json.dumps(data[c], indent=1, ensure_ascii=False), encoding="utf-8")
    last = data[a.cases[-1]]["parts"]
    refs = a.refs.split(",") if a.refs else sorted(last, key=lambda r: -last[r]["Tmax"])

    def cell(c, r):
        p = data[c]["parts"].get(r)
        if p is None:
            return "–"
        s = f"{p['Tmax']:.1f} / {p['Tmean']:.1f}"
        return s + (f" (thân {p['body']:.1f})" if p["body"] is not None else "")

    if a.md:
        print("| Linh kiện | " + " | ".join(f"{c} (Ta {data[c]['T_ref_C']:g} °C)" for c in a.cases) + " |")
        print("|---|" + "---|" * len(a.cases))
        for r in refs:
            print(f"| {r} {last.get(r, {}).get('value', '')} | " + " | ".join(cell(c, r) for c in a.cases) + " |")
    else:
        print(f"{'ref':5s} {'giá trị':26s}" + "".join(f" {c[:30]:>30s}" for c in a.cases) + "   (Tmax / Tmean °C)")
        for r in refs:
            print(f"{r:5s} {last.get(r, {}).get('value', '')[:26]:26s}" + "".join(f" {cell(c, r):>30s}" for c in a.cases))


if __name__ == "__main__":
    main()
