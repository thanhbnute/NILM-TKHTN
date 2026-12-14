"""Ước công suất tỏa nhiệt từng linh kiện của mạch NILM để nhập vào KiTherm.

Khối nguồn: biến áp T2 (thứ cấp Vsec RMS) -> cầu 4 diode D1..D4 -> tụ C1 -> L7805 (U1) -> 5 V.
Khối đo: điện trở burden R3 của biến dòng, phân áp R1/R2 của kênh áp.

Ví dụ:
    py -I heat_sources.py --vsec 11 --iload 0.1 --ta 40
    py -I heat_sources.py --vsec 12.5 --iload 0.1 --ta 45 --json
"""
import argparse
import json
import math
import sys


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--vsec", type=float, default=11.0, help="điện áp thứ cấp T2 khi có tải, V RMS (mặc định 11)")
    p.add_argument("--iload", type=float, default=0.1, help="dòng tải 5 V, A (mặc định 0.1)")
    p.add_argument("--vout", type=float, default=5.0, help="điện áp ra ổn áp, V")
    p.add_argument("--vf", type=float, default=0.85, help="sụt áp 1 diode chỉnh lưu, V")
    p.add_argument("--cbulk", type=float, default=2200e-6, help="tụ lọc sau cầu, F")
    p.add_argument("--fline", type=float, default=50.0, help="tần số lưới, Hz")
    p.add_argument("--ta", type=float, default=40.0, help="nhiệt độ môi trường, °C")
    p.add_argument("--theta-jc", type=float, default=5.0, help="L7805 θJC, °C/W")
    p.add_argument("--theta-ja", type=float, default=50.0, help="L7805 θJA khi không có tản nhôm, °C/W")
    p.add_argument("--theta-cs", type=float, default=1.0, help="tiếp xúc vỏ - tản nhôm, °C/W")
    p.add_argument("--theta-sa", type=float, default=30.0, help="tản nhôm kẹp 20x15x10 ra không khí, °C/W (ước đoán)")
    p.add_argument("--ct-ratio", type=float, default=2000.0, help="tỉ số biến dòng (2000 chuẩn, 1800 theo shop)")
    p.add_argument("--iprim", type=float, default=10.0, help="dòng tải lớn nhất qua biến dòng, A RMS")
    p.add_argument("--rburden", type=float, default=180.0, help="điện trở burden, ohm")
    p.add_argument("--vsense", type=float, default=11.0, help="điện áp thứ cấp T1 (không tải), V RMS")
    p.add_argument("--r1", type=float, default=180e3, help="điện trở phân áp trên, ohm")
    p.add_argument("--r2", type=float, default=12e3, help="điện trở phân áp dưới, ohm")
    p.add_argument("--json", action="store_true", help="in thêm JSON để dán vào ghi chú")
    a = p.parse_args()

    # Chỉnh lưu cầu + tụ: đỉnh trừ 2 diode, gợn sóng tam giác ở 2*fline.
    v_peak = math.sqrt(2) * a.vsec - 2 * a.vf
    ripple = a.iload / (2 * a.fline * a.cbulk)
    v_in_avg = v_peak - ripple / 2
    v_in_min = v_peak - ripple
    dropout_ok = v_in_min >= a.vout + 2.0

    p_u1 = max(v_in_avg - a.vout, 0.0) * a.iload
    # Mỗi diode dẫn nửa thời gian; dòng đỉnh hẹp làm tổn hao thật lớn hơn khoảng 10-20 %.
    p_diode = a.vf * (a.iload / 2) * 1.15
    i_ct = a.iprim / a.ct_ratio
    p_burden = i_ct ** 2 * a.rburden
    p_r1 = (a.vsense / (a.r1 + a.r2)) ** 2 * a.r1

    tj_heatsink = a.ta + p_u1 * (a.theta_jc + a.theta_cs + a.theta_sa)
    tj_bare = a.ta + p_u1 * a.theta_ja

    rows = [
        ("U1", "L7805 TO-220", p_u1),
        ("D1..D4", "1N4007 (mỗi con)", p_diode),
        ("R3", f"burden {a.rburden:.0f} ohm @ {a.iprim:.0f} A", p_burden),
        ("R1", f"phân áp {a.r1/1e3:.0f}k", p_r1),
    ]

    print("== Điểm làm việc khối nguồn ==")
    print(f"Vsec = {a.vsec:.2f} V RMS, Iload = {a.iload*1e3:.0f} mA")
    print(f"Đỉnh sau cầu = {v_peak:.2f} V, gợn sóng = {ripple:.3f} V, Vin TB = {v_in_avg:.2f} V, Vin min = {v_in_min:.2f} V")
    print(f"Dư áp cho L7805 (cần Vin min >= {a.vout + 2:.1f} V): {'ĐẠT' if dropout_ok else 'KHÔNG ĐẠT'}")
    print()
    print("== Công suất tỏa nhiệt (nhập vào KiTherm ở bước nguồn nhiệt) ==")
    print(f"{'Ref':<8}{'Linh kiện':<28}{'P (W)':>10}  Ghi chú")
    for ref, name, pw in rows:
        note = "khai báo nguồn nhiệt" if pw >= 0.01 else "bỏ qua (< 10 mW)"
        print(f"{ref:<8}{name:<28}{pw:>10.4f}  {note}")
    print()
    print("== Kiểm chứng tay cho L7805 ==")
    print(f"Ta = {a.ta:.1f} °C")
    print(f"Có tản nhôm : Tj = {tj_heatsink:.1f} °C  (θ = {a.theta_jc}+{a.theta_cs}+{a.theta_sa} °C/W)")
    print(f"Không tản   : Tj = {tj_bare:.1f} °C  (θJA = {a.theta_ja} °C/W)")
    verdict = "ĐẠT" if tj_heatsink <= 100 else "CẦN XEM LẠI"
    print(f"Mục tiêu Tj <= 100 °C (có tản): {verdict}")

    if a.json:
        out = {
            "assumptions": vars(a),
            "operating_point": {"v_peak": v_peak, "ripple": ripple, "v_in_avg": v_in_avg, "v_in_min": v_in_min},
            "sources_W": {ref: round(pw, 4) for ref, _, pw in rows},
            "tj_C": {"heatsink": round(tj_heatsink, 1), "bare": round(tj_bare, 1)},
        }
        print()
        print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
