"""Chạy ngspice (thư viện có sẵn trong KiCad 10) cho 3 mạch analog của bo NILM.

Mục đích: ra số kỳ vọng để nhóm so với mô phỏng Proteus (docs/03_HuongDan_MoPhong_Proteus.md).
Thông số dùng đúng thông số mẫu trong docs/03 mục 2 (biến áp) và giá trị linh kiện của schematic KiCad.

Chạy:  python sim/ngspice/run_ngspice.py
Ra:    sim/ngspice/cir/*.cir      netlist đã chạy (mở được bằng ngspice hay LTspice để xem)
       sim/ngspice/ket_qua.json   toàn bộ số đo
       bảng tóm tắt in ra màn hình

Mô hình (giả định, xem docs/03):
- Biến áp: 2 cuộn ghép k = 0,999, Lp = 50 H, Ls = 0,125 H (11 V không tải ở 220 V), Rp = 1 kΩ, Rs = 5 Ω,
  điện dung vòng dây 1 nF song song thứ cấp (3,2 MΩ ở 50 Hz, không đổi số đo; thiếu nó thì lúc diode cầu ngắt,
  điện cảm rò dao động với điện dung diode ở tần số MHz và ngspice hay dừng vì "Timestep too small").
- 1N4007, 1N4148: mô hình SPICE thông dụng.
- L7805: mô hình hành vi, ra min(5 V, Vin − 2 V), dòng vào = dòng ra + 5 mA tĩnh.
- Biến dòng SCT-013: nguồn dòng hình sin.
- N nối GND qua 100 MΩ (chỉ để SPICE có đường DC, ngoài đời không có).
"""
import ctypes
import json
import math
import os
import shutil
import sys
import tempfile

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
CIR = os.path.join(HERE, "cir")
NGDLL = r"E:\Kicad\bin\ngspice.dll"
F = 50.0
TSTEP = 10e-6          # 2000 điểm mỗi chu kỳ 50 Hz

MODELS = """
.model D1N4148 D(IS=4.352n N=1.906 RS=0.6458 BV=110 IBV=0.0001 CJO=7.048p VJ=0.869 M=0.03 FC=0.5 TT=3.48n)
.model D1N4007 D(IS=7.02767n RS=0.0341512 N=1.80803 EG=1.05743 XTI=5 BV=1000 IBV=5e-08 CJO=1e-11 VJ=0.7 M=0.5 FC=0.5 TT=1e-07)
.subckt TRAN P1 P2 S1 S2 ls=0.125
RP P1 PI 1k
LP PI P2 50
RS S1 SI 5
LS SI S2 {ls}
KT LP LS 0.999
CW S1 S2 1n
.ends
.subckt L7805 IN GND OUT
BREG OI GND V = min(5.0, max(V(IN,GND)-2.0, 0))
VSNS OI OUT 0
FIN IN GND VSNS 1
BIQ IN GND I = 5m*min(1, max(V(IN,GND), 0))
.ends
"""


# ---------------------------------------------------------------- ngspice qua thư viện dùng chung
class NgSpice:
    def __init__(self):
        os.add_dll_directory(os.path.dirname(NGDLL))
        self.lib = ctypes.CDLL(NGDLL)
        self.log = []
        send_char = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
        send_stat = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
        ctrl_exit = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool,
                                     ctypes.c_int, ctypes.c_void_p)
        self._pc = send_char(lambda s, i, u: self.log.append(s.decode("utf-8", "replace")) or 0)
        self._ps = send_stat(lambda s, i, u: 0)
        self._ex = ctrl_exit(lambda st, unl, q, i, u: 0)
        self.lib.ngSpice_Init(self._pc, self._ps, self._ex, None, None, None, None)
        self.lib.ngSpice_Command.argtypes = [ctypes.c_char_p]

    def cmd(self, s):
        return self.lib.ngSpice_Command(s.encode())

    def run(self, cir_path, vectors, tmp):
        self.log.clear()
        out = os.path.join(tmp, "o.txt").replace("\\", "/")
        self.cmd("source " + cir_path.replace("\\", "/"))
        self.cmd("run")
        self.cmd("set wr_singlescale")
        self.cmd("set wr_vecnames")
        self.cmd("option numdgt=8")
        self.cmd("wrdata " + out + " " + " ".join(vectors))
        self.cmd("remcirc")
        self.cmd("destroy all")
        if not os.path.exists(out):
            raise RuntimeError("ngspice không ra file. Log:\n" + "".join(self.log[-30:]))
        names = ["time"] + vectors          # cột 1 là thời gian, sau đó đúng thứ tự vectors
        d = np.loadtxt(out, skiprows=1)
        if d.shape[1] != len(names):
            raise RuntimeError(f"số cột {d.shape[1]} khác số vector {len(names)}")
        os.remove(out)
        errs = [l for l in self.log if "error" in l.lower() or "too small" in l or "aborted" in l]
        if errs:
            raise RuntimeError("ngspice báo lỗi:\n" + "".join(errs[:10]))
        return {n.lower(): d[:, i] for i, n in enumerate(names)}


def write_cir(name, body, tstop, tstart=0.0):
    os.makedirs(CIR, exist_ok=True)
    p = os.path.join(CIR, name + ".cir")
    with open(p, "w", encoding="ascii") as fh:
        fh.write(f"* {name}\n{MODELS}\n{body}\n.options interp reltol=1e-4\n"
                 f".tran {TSTEP} {tstop} {tstart} {TSTEP}\n.end\n")
    return p


# ---------------------------------------------------------------- đo trên dạng sóng
def window(d, t0, t1):
    t = d["time"]
    m = (t >= t0 - 1e-9) & (t < t1 - 1e-9)
    return {k: v[m] for k, v in d.items()}


def fund(t, x):
    """Biên độ và pha (độ) của thành phần 50 Hz, trên số nguyên chu kỳ lấy mẫu đều."""
    c = np.exp(-2j * np.pi * F * t)
    z = 2 * np.mean(x * c)
    return abs(z), math.degrees(np.angle(z))


def lag_deg(t, ref, sig):
    """Tín hiệu trễ so với tham chiếu bao nhiêu độ (dương = trễ)."""
    a = fund(t, ref)[1] - fund(t, sig)[1]
    return (a + 180) % 360 - 180


def rms_ac(x):
    return float(np.sqrt(np.mean((x - x.mean()) ** 2)))


def r(x, n=4):
    return float(round(float(x), n))


# ---------------------------------------------------------------- 1. kênh đo áp
def kenh_ap(ng, tmp, case, vpk=311.0, ls=0.125, v33=3.3, c9="10n"):
    body = f"""
VAC L N SIN(0 {vpk} 50)
RN N 0 100Meg
XT1 L N V_SEC S2 TRAN ls={ls}
VLINK S2 0 0
R1 V_SEC ADC_V 180k
R2 ADC_V VMID_V 12k
C9 ADC_V 0 {c9}
D5 ADC_V D5K D1N4148
VD5 D5K V33 0
VD6 0 D6A 0
D6 D6A ADC_V D1N4148
R5 V33 VMID_V 10k
R6 VMID_V 0 10k
C3 VMID_V C3E 100u
RC3 C3E 0 0.3
V33 V33 0 {v33}
"""
    p = write_cir("kenh_ap_" + case, body, 0.6)
    d = window(ng.run(p, ["v(l,n)", "v(v_sec)", "v(adc_v)", "v(vmid_v)", "v(n)", "i(vlink)",
                          "i(vd5)", "i(vd6)"], tmp), 0.5, 0.6)
    t = d["time"]
    adc = d["v(adc_v)"]
    return dict(
        v_sec_rms=r(rms_ac(d["v(v_sec)"]), 3), v_sec_pk=r(fund(t, d["v(v_sec)"])[0], 3),
        adc_min=r(adc.min(), 3), adc_max=r(adc.max(), 3), adc_dc=r(adc.mean(), 4),
        adc_amp=r(fund(t, adc)[0], 4),
        vmid_dc=r(d["v(vmid_v)"].mean(), 4), vmid_ripple_mVpp=r(np.ptp(d["v(vmid_v)"]) * 1e3, 2),
        i_gnd_link_uA_rms=r(rms_ac(d["i(vlink)"]) * 1e6, 2), i_gnd_link_uA_dc=r(d["i(vlink)"].mean() * 1e6, 2),
        i_rn_nA_max=r(np.abs(d["v(n)"]).max() / 100e6 * 1e9, 4),
        lag_adc_vs_vsec_deg=r(lag_deg(t, d["v(v_sec)"], adc), 3),
        lag_adc_vs_vsec_us=r(lag_deg(t, d["v(v_sec)"], adc) / 360 / F * 1e6, 1),
        lag_vsec_vs_mains_deg=r(lag_deg(t, d["v(l,n)"], d["v(v_sec)"]), 3),
        lag_adc_vs_mains_deg=r(lag_deg(t, d["v(l,n)"], adc), 3),
        i_d5_max_uA=r(d["i(vd5)"].max() * 1e6, 2), i_d6_max_uA=r(d["i(vd6)"].max() * 1e6, 2),
    )


# ---------------------------------------------------------------- 2. khối nguồn
def khoi_nguon(ng, tmp, case, vpk=311.0, rload=50.0, tcut=None, fault=False, tstop=0.6):
    cut = f"*u({tcut}-time)" if tcut else ""
    body = f"""
BAC L N V = {vpk}*sin(2*3.14159265358979*50*time){cut}
RN N 0 100Meg
VIP L LF 0
RF LF LS 1.5
XT2 LS N S1X AC2 TRAN
VIS S1X AC1 0
D1 AC1 VRAW D1N4007
D2 AC2 VRAW D1N4007
VD3 0 D3A 0
D3 D3A AC1 D1N4007
D4 0 AC2 D1N4007
RFLT AC2 0 {"1m" if fault else "1T"}
C1 VRAW C1E 2200u
RC1 C1E 0 0.05
C5 VRAW 0 100n
XU1 VRAW 0 V5 L7805
C6 V5 0 100n
C2 V5 C2E 100u
RC2 C2E 0 0.3
RLOAD V5 0 {rload}
"""
    p = write_cir("khoi_nguon_" + case, body, tstop)
    d = ng.run(p, ["v(vraw)", "v(v5)", "v(ac1)", "v(ac2)", "i(vd3)", "i(vip)", "i(vis)"], tmp)
    if tcut:
        t, v5 = d["time"], d["v(v5)"]
        after = (t > tcut) & (v5 < 4.75)
        hold = float(t[after][0] - tcut) if after.any() else float("nan")
        return dict(hold_ms=r(hold * 1e3, 1), vraw_at_cut=r(np.interp(tcut, t, d["v(vraw)"]), 3))
    w = window(d, 0.5, 0.6)
    return dict(
        vraw_max=r(w["v(vraw)"].max(), 3), vraw_min=r(w["v(vraw)"].min(), 3),
        ripple=r(np.ptp(w["v(vraw)"]), 3), v5_min=r(w["v(v5)"].min(), 3), v5_mean=r(w["v(v5)"].mean(), 3),
        ac1_min=r(w["v(ac1)"].min(), 3), ac1_max=r(w["v(ac1)"].max(), 3),
        ac2_min=r(w["v(ac2)"].min(), 3), ac2_max=r(w["v(ac2)"].max(), 3),
        i_d3_pk=r(w["i(vd3)"].max(), 3), i_sec_rms=r(np.sqrt(np.mean(w["i(vis)"] ** 2)), 4),
        i_pri_rms_mA=r(np.sqrt(np.mean(w["i(vip)"] ** 2)) * 1e3, 2),
    )


def thoi_gian_giu(ng, tmp, case, vpk, rload):
    """Cắt lưới ở 8 thời điểm khác nhau trong nửa chu kỳ, lấy trường hợp ngắn nhất."""
    res = []
    for k in range(8):
        tc = 0.6 + k * 1.25e-3
        res.append(khoi_nguon(ng, tmp, f"{case}_cat{k}", vpk=vpk, rload=rload, tcut=tc, tstop=tc + 0.45))
    worst = min(res, key=lambda x: x["hold_ms"])
    return dict(hold_ms_min=worst["hold_ms"], hold_ms_max=max(x["hold_ms"] for x in res),
                vraw_at_cut_worst=worst["vraw_at_cut"])


# ---------------------------------------------------------------- 3. kênh đo dòng
def kenh_dong(ng, tmp, case, ipk, c10="10n"):
    body = f"""
ICT VMID_I CT_P SIN(0 {ipk} 50)
R3 CT_P VMID_I 180
R4 CT_P ADC_I 10k
C10 ADC_I 0 {c10}
D7 ADC_I D7K D1N4148
VD7 D7K V33 0
VD8 0 D8A 0
D8 D8A ADC_I D1N4148
R7 V33 VMID_I 10k
R8 VMID_I 0 10k
C4 VMID_I C4E 100u
RC4 C4E 0 0.3
V33 V33 0 3.3
"""
    p = write_cir("kenh_dong_" + case, body, 0.2)
    d = window(ng.run(p, ["v(ct_p,vmid_i)", "v(adc_i)", "v(vmid_i)", "i(vd7)", "i(vd8)"], tmp), 0.1, 0.2)
    t, adc, vb = d["time"], d["v(adc_i)"], d["v(ct_p,vmid_i)"]
    ict = np.sin(2 * np.pi * F * t)          # dòng CT (cùng pha với dòng dây tải)
    return dict(
        v_r3_rms=r(rms_ac(vb), 4), adc_min=r(adc.min(), 3), adc_max=r(adc.max(), 3), adc_dc=r(adc.mean(), 4),
        adc_rms_mV=r(rms_ac(adc) * 1e3, 3),
        lag_deg=r(lag_deg(t, ict, adc), 3), lag_us=r(lag_deg(t, ict, adc) / 360 / F * 1e6, 1),
        lag_vs_vr3_deg=r(lag_deg(t, vb, adc), 3), p_r3_W=r(np.mean(vb ** 2) / 180, 4),
        i_d7_max_mA=r(d["i(vd7)"].max() * 1e3, 3), i_d8_max_mA=r(d["i(vd8)"].max() * 1e3, 3),
    )


def main():
    ng = NgSpice()
    tmp = tempfile.mkdtemp(prefix="ngs_")
    R = {}
    try:
        print("1. Kênh đo áp ...")
        R["kenh_ap"] = {
            "220V": kenh_ap(ng, tmp, "220V"),
            "242V": kenh_ap(ng, tmp, "242V", vpk=342.0),
            "220V_bienap14V": kenh_ap(ng, tmp, "220V_14V", ls=0.2025),
            "220V_mat3V3": kenh_ap(ng, tmp, "220V_mat3V3", v33=0.0),
            "220V_C9_11n": kenh_ap(ng, tmp, "220V_C9_11n", c9="11n"),
        }
        print("2. Khối nguồn ...")
        kn = {}
        for name, vpk, rl in (("198V_100mA", 280.0, 50.0), ("220V_50mA", 311.0, 100.0),
                              ("220V_100mA", 311.0, 50.0), ("242V_100mA", 342.0, 50.0)):
            kn[name] = khoi_nguon(ng, tmp, name, vpk=vpk, rload=rl)
        kn["loi_AC2_GND_220V_100mA"] = khoi_nguon(ng, tmp, "loi_AC2_GND", vpk=311.0, rload=50.0, fault=True)
        for name, vpk, rl in (("220V_50mA", 311.0, 100.0), ("220V_100mA", 311.0, 50.0),
                              ("198V_100mA", 280.0, 50.0)):
            kn[name].update(thoi_gian_giu(ng, tmp, "giu_" + name, vpk, rl))
        R["khoi_nguon"] = kn
        print("3. Kênh đo dòng ...")
        s2 = math.sqrt(2)
        R["kenh_dong"] = {
            "10A_ti2000": kenh_dong(ng, tmp, "10A_2000", 10 / 2000 * s2),
            "10A_ti1800": kenh_dong(ng, tmp, "10A_1800", 10 / 1800 * s2),
            "20W_ti2000": kenh_dong(ng, tmp, "20W_2000", 20 / 230 / 2000 * s2),
            "20W_ti1800": kenh_dong(ng, tmp, "20W_1800", 20 / 230 / 1800 * s2),
            "100A_ti2000": kenh_dong(ng, tmp, "100A_2000", 100 / 2000 * s2),
            "100A_ti1800": kenh_dong(ng, tmp, "100A_1800", 100 / 1800 * s2),
            "10A_ti2000_C10_9n": kenh_dong(ng, tmp, "10A_2000_C10_9n", 10 / 2000 * s2, c10="9n"),
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ka, kd = R["kenh_ap"], R["kenh_dong"]
    R["lech_pha_2_kenh_deg"] = {
        "danh_dinh": r(ka["220V"]["lag_adc_vs_vsec_deg"] - kd["10A_ti2000"]["lag_deg"], 3),
        "C9_11n_C10_9n": r(ka["220V_C9_11n"]["lag_adc_vs_vsec_deg"] - kd["10A_ti2000_C10_9n"]["lag_deg"], 3),
    }
    with open(os.path.join(HERE, "ket_qua.json"), "w", encoding="utf-8") as fh:
        json.dump(R, fh, ensure_ascii=False, indent=2)
    print(json.dumps(R, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
