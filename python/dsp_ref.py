"""dsp_ref.py — Mô hình tham chiếu của App/dsp (firmware NILM), khớp TỪNG BIT với bản C.

Đây là đặc tả thực thi được của phần DSP (CLAUDE.md: "Mô hình Python là đặc tả thực thi được").
Mỗi hàm ở đây ứng với một hàm C cùng tên trong firmware/NILM_FW/App/dsp/. Quy tắc để khớp bit:
  - số nguyên Python không tràn, nên phải tự giới hạn ở chỗ C quay vòng (uint32: & 0xFFFFFFFF);
  - phép chia C làm tròn về 0 → dùng cdiv(), KHÔNG dùng // với số âm;
  - phép >> của C với số có dấu là dịch số học (GCC) → giống >> của Python.

Dùng:
  py -3.11 -I python/dsp_ref.py --vectors build/host/dsp_vectors.txt   sinh vector cho tests/host/test_vectors.c
  py -3.11 -I python/dsp_ref.py --demo                                 in kết quả một tín hiệu 230 V / 5 A
Thư viện: from dsp_ref import FrameState, frame_process, calib_apply, Calib (nilm_uart.py replay dùng để so).
"""
from __future__ import annotations

import argparse
import math
import random
import sys
from dataclasses import dataclass, field
from pathlib import Path

# ---- hằng số: phải giống App/config/app_config.h, dsp_goertzel.h, dsp_calib.h, meas_frame.h
MEAS_FS_HZ = 3200
MEAS_N_PER_FRAME = 64
MEAS_Q_DELAY_SAMPLES = 16
MEAS_ADC_MAX_LSB = 4095
MEAS_ADC_MID_LSB = 2048
MEAS_CLIP_MARGIN_LSB = 4
MEAS_OFFSET_SHIFT = 4
MEAS_SETTLE_FRAMES = 3
MEAS_FREQ_HYST_Q4 = 800
MEAS_FREQ_TIMEOUT = 320
MEAS_FREQ_MIN_HZ = 40
MEAS_FREQ_MAX_HZ = 70
MEAS_I_MIN_Q4 = 48
DSP_GOERTZEL_K3_Q14 = 31357
DSP_GOERTZEL_K5_Q14 = 28898
DSP_CALIB_KV_DEFAULT = 257813
DSP_CALIB_KI_DEFAULT = 8952
DSP_CALIB_K_DEFAULT = 27264   # đo trên mạch thật 14/12/2026: V trễ I 3,73° → làm sớm V
MEAS_SRC_ADC = 0
MEAS_FLAG_VALID, MEAS_FLAG_CLIPPED, MEAS_FLAG_VLOSS, MEAS_FLAG_STALE = 0x01, 0x02, 0x04, 0x08

U16_MAX = 0xFFFF
U32 = 0xFFFFFFFF
I32_MIN, I32_MAX = -(1 << 31), (1 << 31) - 1
PER_MIN_Q8 = MEAS_FS_HZ * 256 // MEAS_FREQ_MAX_HZ
PER_MAX_Q8 = MEAS_FS_HZ * 256 // MEAS_FREQ_MIN_HZ


def cdiv(a: int, b: int) -> int:
    """Chia nguyên kiểu C (làm tròn về 0)."""
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


def isqrt64(x: int) -> int:
    return math.isqrt(x)


# ---------------------------------------------------------------- dsp_offset
@dataclass
class Offset:
    mid_q16: int = MEAS_ADC_MID_LSB * 65536
    primed: bool = False

    def update(self, sum_raw: int, n: int, shift: int) -> None:
        if n == 0:
            return
        mean_q16 = (sum_raw << 16) // n            # không âm: // giống chia C
        if not self.primed:
            self.mid_q16 = mean_q16
            self.primed = True
        else:
            self.mid_q16 += (mean_q16 - self.mid_q16) >> shift

    def q4(self) -> int:
        return (self.mid_q16 + 2048) >> 12


# ---------------------------------------------------------------- dsp_freq
@dataclass
class Freq:
    n: int = 0
    last_q8: int = 0
    per_q8: int = 0
    prev: int = 0
    since: int = U16_MAX
    armed: bool = False
    have_last: bool = False

    def push(self, x: int, hyst: int) -> None:
        if x < -hyst:
            self.armed = True
        elif self.armed and x >= 0 and self.prev < 0:
            num = -self.prev
            den = x - self.prev
            frac_q8 = (num << 8) // den
            t_q8 = ((((self.n - 1) & U32) << 8) + frac_q8) & U32
            if self.have_last:
                per = (t_q8 - self.last_q8) & U32
                if PER_MIN_Q8 <= per <= PER_MAX_Q8:
                    if self.per_q8 == 0:
                        self.per_q8 = per
                    else:
                        self.per_q8 += (per - self.per_q8 + 4) >> 3
                    self.since = 0
            self.last_q8 = t_q8
            self.have_last = True
            self.armed = False
        self.prev = x
        self.n = (self.n + 1) & U32
        if self.since < U16_MAX:
            self.since += 1
        if self.since > MEAS_FREQ_TIMEOUT:
            self.per_q8 = 0

    def cHz(self, fs_hz: int) -> int:
        if self.per_q8 <= 0 or self.since > MEAS_FREQ_TIMEOUT:
            return 0
        return ((fs_hz * 25600 + self.per_q8 // 2) // self.per_q8) & U16_MAX


# ---------------------------------------------------------------- dsp_goertzel
@dataclass
class Goertzel:
    coeff_q14: int
    s1: int = 0
    s2: int = 0

    def push(self, x: int) -> None:
        s0 = x + ((self.coeff_q14 * self.s1) >> 14) - self.s2
        self.s2 = self.s1
        self.s1 = s0

    def mag2(self) -> int:
        m = self.s1 * self.s1 + self.s2 * self.s2 - ((self.coeff_q14 * self.s1) >> 14) * self.s2
        return m if m > 0 else 0


def phase_interp(v_prev: int, v_now: int, k_q14: int) -> int:
    """k Q14 trong [0; 2): 0 = trễ 1 mẫu, 16384 = giữ nguyên, > 16384 = ngoại suy (làm sớm áp)."""
    return v_prev + ((k_q14 * (v_now - v_prev)) >> 14)


# ---------------------------------------------------------------- dsp_frame
@dataclass
class FrameState:
    off_v: Offset = field(default_factory=Offset)
    off_i: Offset = field(default_factory=Offset)
    freq: Freq = field(default_factory=Freq)
    v_prev_q4: int = 0
    dly: list = field(default_factory=lambda: [0] * MEAS_Q_DELAY_SAMPLES)
    dly_pos: int = 0
    frames: int = 0


@dataclass
class FrameOut:
    v_rms_q4: int
    i_rms_q4: int
    p_q8: int
    q_q8: int
    h3_q4: int
    h5_q4: int
    f_cHz: int
    v_min_lsb: int
    v_max_lsb: int
    i_min_lsb: int
    i_max_lsb: int
    off_v_q4: int
    off_i_q4: int
    clipped: bool
    settled: bool

    def as_list(self) -> list[int]:
        return [self.v_rms_q4, self.i_rms_q4, self.p_q8, self.q_q8, self.h3_q4, self.h5_q4, self.f_cHz,
                self.v_min_lsb, self.v_max_lsb, self.i_min_lsb, self.i_max_lsb, self.off_v_q4, self.off_i_q4,
                int(self.clipped), int(self.settled)]


def frame_process(s: FrameState, pairs: list[int], phase_k_q14: int) -> FrameOut:
    n = len(pairs)
    assert 0 < n <= MEAS_N_PER_FRAME
    off_v, off_i = s.off_v.q4(), s.off_i.q4()
    vv = ii = vi = vq = 0
    g3, g5 = Goertzel(DSP_GOERTZEL_K3_Q14), Goertzel(DSP_GOERTZEL_K5_Q14)
    sum_v = sum_i = 0
    v_min = i_min = U16_MAX
    v_max = i_max = 0
    for w in pairs:
        v_raw = w & 0x0FFF
        i_raw = (w >> 16) & 0x0FFF
        sum_v += v_raw
        sum_i += i_raw
        v_min, v_max = min(v_min, v_raw), max(v_max, v_raw)
        i_min, i_max = min(i_min, i_raw), max(i_max, i_raw)
        v = v_raw * 16 - off_v
        i = i_raw * 16 - off_i
        v_c = phase_interp(s.v_prev_q4, v, phase_k_q14)
        s.v_prev_q4 = v
        v_q = s.dly[s.dly_pos]
        s.dly[s.dly_pos] = v_c
        s.dly_pos = (s.dly_pos + 1) % MEAS_Q_DELAY_SAMPLES
        vv += v_c * v_c
        ii += i * i
        vi += v_c * i
        vq += v_q * i
        if s.off_v.primed:                       # khung đầu: offset danh định, điểm cắt lệch
            s.freq.push(v, MEAS_FREQ_HYST_Q4)
        g3.push(i)
        g5.push(i)
    lo, hi = MEAS_CLIP_MARGIN_LSB, MEAS_ADC_MAX_LSB - MEAS_CLIP_MARGIN_LSB
    out = FrameOut(
        v_rms_q4=isqrt64(cdiv(vv, n)), i_rms_q4=isqrt64(cdiv(ii, n)),
        p_q8=cdiv(vi, n), q_q8=cdiv(vq, n),
        h3_q4=isqrt64(2 * g3.mag2()) // n, h5_q4=isqrt64(2 * g5.mag2()) // n,
        f_cHz=s.freq.cHz(MEAS_FS_HZ),
        v_min_lsb=v_min, v_max_lsb=v_max, i_min_lsb=i_min, i_max_lsb=i_max,
        off_v_q4=off_v, off_i_q4=off_i,
        clipped=v_min <= lo or i_min <= lo or v_max >= hi or i_max >= hi,
        settled=False)
    s.off_v.update(sum_v, n, MEAS_OFFSET_SHIFT)
    s.off_i.update(sum_i, n, MEAS_OFFSET_SHIFT)
    if s.frames < U32:
        s.frames += 1
    out.settled = s.frames > MEAS_SETTLE_FRAMES
    return out


# ---------------------------------------------------------------- dsp_calib
@dataclass
class Calib:
    kv_uV: int = DSP_CALIB_KV_DEFAULT
    ki_uA: int = DSP_CALIB_KI_DEFAULT
    phase_k_q14: int = DSP_CALIB_K_DEFAULT


def _sat_i32(x: int) -> int:
    return max(I32_MIN, min(I32_MAX, x))


def _sat_u16(x: int) -> int:
    return max(0, min(U16_MAX, x))


def calib_apply(o: FrameOut, c: Calib) -> dict:
    """Các trường số đo của MeasFrame (không gồm t_ms, seq, src)."""
    ki_abs = abs(c.ki_uA)
    kvki = cdiv(c.kv_uV * c.ki_uA, 1000)
    pf = 0
    if o.i_rms_q4 >= MEAS_I_MIN_Q4 and o.v_rms_q4 != 0:
        pf = min(1000, cdiv(abs(o.p_q8) * 1000, o.v_rms_q4 * o.i_rms_q4))
    flags = (MEAS_FLAG_VALID if o.settled else 0) | (MEAS_FLAG_CLIPPED if o.clipped else 0) | \
            (MEAS_FLAG_VLOSS if o.f_cHz == 0 else 0)
    return {
        "v_mV": _sat_i32(cdiv(o.v_rms_q4 * c.kv_uV, 16000)),
        "i_mA": _sat_i32(cdiv(o.i_rms_q4 * ki_abs, 16000)),
        "p_dW": _sat_i32(cdiv(o.p_q8 * kvki, 25600000000)),
        "q_dvar": _sat_i32(cdiv(o.q_q8 * kvki, 25600000000)),
        "pf_x1000": pf,
        "f_cHz": o.f_cHz,
        "h3_mA": _sat_u16(cdiv(o.h3_q4 * ki_abs, 16000)),
        "h5_mA": _sat_u16(cdiv(o.h5_q4 * ki_abs, 16000)),
        "flags": flags,
    }


MEAS_KEYS = ("v_mV", "i_mA", "p_dW", "q_dvar", "pf_x1000", "f_cHz", "h3_mA", "h5_mA", "flags")


# ---------------------------------------------------------------- tín hiệu thử
def synth(nframes: int, *, f_hz=50.0, v_amp=1290.0, v_mid=1871.0, v_ph=0.0, i_amp=790.0, i_mid=2048.0,
          i_ph=-36.87, h3=0.0, h5=0.0, noise=0.0, seed=1, t0=0) -> list[list[int]]:
    """Khung từ DMA (V ở bit 15:0, I ở bit 31:16) của sóng sin có hài và nhiễu; biên độ tính bằng LSB."""
    rnd = random.Random(seed)
    frames = []
    t = t0
    for _ in range(nframes):
        fr = []
        for _ in range(MEAS_N_PER_FRAME):
            w = 2 * math.pi * f_hz * t / MEAS_FS_HZ
            v = v_mid + v_amp * math.sin(w + math.radians(v_ph)) + rnd.gauss(0, noise)
            i = i_mid + i_amp * (math.sin(w + math.radians(i_ph)) + h3 * math.sin(3 * w + 0.7)
                                 + h5 * math.sin(5 * w - 1.1)) + rnd.gauss(0, noise)
            vr = max(0, min(MEAS_ADC_MAX_LSB, round(v)))
            ir = max(0, min(MEAS_ADC_MAX_LSB, round(i)))
            fr.append(vr | (ir << 16))
            t += 1
        frames.append(fr)
    return frames


def vector_cases() -> list[tuple[str, Calib, list[list[int]]]]:
    d = Calib()
    cases = [
        ("p230v5a_pf08", Calib(phase_k_q14=16384), synth(12)),
        ("harm_h3_h5", d, synth(8, i_ph=0.0, h3=0.10, h5=0.05, noise=0.6, seed=2)),
        ("f49_5", d, synth(12, f_hz=49.5, noise=0.8, seed=3)),
        ("f50_5", d, synth(12, f_hz=50.5, noise=0.8, seed=4)),
        ("vloss", d, synth(6, noise=0.5, seed=5) + synth(8, v_amp=0.0, i_amp=200.0, noise=0.5, seed=6, t0=384)),
        ("clip_both", d, synth(6, v_amp=4243.0, i_amp=4243.0, i_ph=0.0)),
        ("clip_anti", Calib(ki_uA=-9000), synth(6, v_amp=4243.0, i_amp=4243.0, i_ph=180.0)),
        ("phase_3_3", Calib(phase_k_q14=6769), synth(10, v_ph=3.3, i_ph=-60.0, noise=0.4, seed=7)),
        ("phase_lag_3_7", d, synth(10, v_ph=-3.73, i_ph=0.0, noise=0.4, seed=9)),
        ("no_load", Calib(kv_uV=300000, ki_uA=6000, phase_k_q14=0), synth(6, i_amp=0.0, noise=1.5, seed=8)),
    ]
    rnd = random.Random(99)                            # khung ngẫu nhiên toàn dải: dò tràn/làm tròn
    cases.append(("random", Calib(kv_uV=400000, ki_uA=-15000, phase_k_q14=16384),
                  [[rnd.randrange(4096) | (rnd.randrange(4096) << 16) for _ in range(64)] for _ in range(6)]))
    return cases


def write_vectors(path: Path) -> int:
    lines = ["# dsp_vectors v1 — sinh bởi python/dsp_ref.py --vectors; đọc bởi tests/host/test_vectors.c"]
    nfr = 0
    for name, c, frames in vector_cases():
        lines.append(f"case {name} {c.kv_uV} {c.ki_uA} {c.phase_k_q14}")
        s = FrameState()
        for fr in frames:
            o = frame_process(s, fr, c.phase_k_q14)
            m = calib_apply(o, c)
            lines.append("f " + " ".join(f"{w:08X}" for w in fr))
            lines.append("o " + " ".join(str(x) for x in o.as_list()))
            lines.append("m " + " ".join(str(m[k]) for k in MEAS_KEYS))
            nfr += 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return nfr


def main(argv=None) -> int:
    for st in (sys.stdout, sys.stderr):                # cửa sổ Windows mặc định cp1252
        try:
            st.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--vectors", type=Path, help="ghi file vector cho test C")
    ap.add_argument("--demo", action="store_true", help="in kết quả tín hiệu 230 V / 5 A / PF 0,8")
    a = ap.parse_args(argv)
    if a.vectors:
        n = write_vectors(a.vectors)
        print(f"dsp_ref: {n} khung → {a.vectors}")
    if a.demo or not a.vectors:
        s, c = FrameState(), Calib(phase_k_q14=16384)
        for fr in synth(10):
            o = frame_process(s, fr, c.phase_k_q14)
        print(calib_apply(o, c))
    return 0


if __name__ == "__main__":
    sys.exit(main())
