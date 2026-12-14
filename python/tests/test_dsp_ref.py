"""dsp_ref.py phải qua các ca vật lý của test_dsp.c (Task 4) với cùng ngưỡng."""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import dsp_ref as d  # noqa: E402

V_LSB_PER_V = 1e6 / d.DSP_CALIB_KV_DEFAULT
I_LSB_PER_A = 1e6 / d.DSP_CALIB_KI_DEFAULT


def amp_v(v_rms):
    return v_rms * math.sqrt(2) * V_LSB_PER_V


def amp_i(i_rms):
    return i_rms * math.sqrt(2) * I_LSB_PER_A


def run(frames, c):
    s = d.FrameState()
    o = m = None
    for fr in frames:
        o = d.frame_process(s, fr, c.phase_k_q14)
        m = d.calib_apply(o, c)
    return o, m


def rel(a, b):
    return abs(a - b) / abs(b)


class TestPhysics(unittest.TestCase):
    def test_230V_5A_pf08(self):
        c = d.Calib(phase_k_q14=16384)
        o, m = run(d.synth(20, v_amp=amp_v(230), i_amp=amp_i(5), i_ph=-36.8699), c)
        self.assertLess(rel(m["v_mV"], 230000), 0.005)
        self.assertLess(rel(m["i_mA"], 5000), 0.005)
        self.assertLess(rel(m["p_dW"], 9200), 0.01)
        self.assertLess(rel(m["q_dvar"], 6900), 0.01)
        self.assertLessEqual(abs(m["pf_x1000"] - 800), 10)
        self.assertLessEqual(abs(m["f_cHz"] - 5000), 5)
        self.assertTrue(m["flags"] & d.MEAS_FLAG_VALID)
        self.assertFalse(m["flags"] & (d.MEAS_FLAG_CLIPPED | d.MEAS_FLAG_VLOSS))
        self.assertLessEqual(abs(o.off_v_q4 - 1871 * 16), 16)
        self.assertTrue(o.settled)

    def test_harmonics(self):
        o, m = run(d.synth(10, v_amp=amp_v(230), i_amp=amp_i(5), i_ph=0.0, h3=0.10, h5=0.05), d.Calib())
        self.assertLess(rel(m["h3_mA"], 500), 0.05)
        self.assertLess(rel(m["h5_mA"], 250), 0.05)

    def test_freq_49_5_and_50_5(self):
        for f, want in ((49.5, 4950), (50.5, 5050)):
            o, m = run(d.synth(30, f_hz=f, v_amp=amp_v(230), i_amp=amp_i(1), i_ph=0.0), d.Calib())
            self.assertLessEqual(abs(m["f_cHz"] - want), 5, f)

    def test_no_current(self):
        o, m = run(d.synth(10, v_amp=amp_v(242), i_amp=0.0), d.Calib(phase_k_q14=16384))   # biên độ ×1
        self.assertLess(m["i_mA"], 20)
        self.assertEqual(m["pf_x1000"], 0)
        self.assertLess(rel(m["v_mV"], 242000), 0.005)

    def test_voltage_loss(self):
        c = d.Calib()
        s = d.FrameState()
        for fr in d.synth(10, v_amp=amp_v(230), i_amp=amp_i(2), i_ph=0.0):
            o = d.frame_process(s, fr, c.phase_k_q14)
        self.assertLessEqual(abs(o.f_cHz - 5000), 5)
        lost_at = 0
        for k, fr in enumerate(d.synth(8, v_amp=0.0, i_amp=amp_i(2), i_ph=0.0, t0=640), start=1):
            o = d.frame_process(s, fr, c.phase_k_q14)
            m = d.calib_apply(o, c)
            if not lost_at and o.f_cHz == 0:
                lost_at = k
                self.assertTrue(m["flags"] & d.MEAS_FLAG_VLOSS)
        self.assertTrue(1 <= lost_at <= 6)
        self.assertEqual(o.f_cHz, 0)

    def test_clipping(self):
        a = 3000 * math.sqrt(2)
        o, m = run(d.synth(6, v_amp=a, i_amp=a, i_ph=0.0), d.Calib())
        self.assertTrue(o.clipped)
        self.assertTrue(m["flags"] & d.MEAS_FLAG_CLIPPED)
        self.assertGreater(m["p_dW"], 0)
        self.assertEqual(o.v_min_lsb, 0)
        self.assertEqual(o.i_max_lsb, 4095)
        o, m = run(d.synth(6, v_amp=a, i_amp=a, i_ph=180.0), d.Calib())
        self.assertLess(m["p_dW"], 0)

    def test_phasecal_3_3_deg(self):
        fr = d.synth(20, v_amp=amp_v(230), i_amp=amp_i(5), v_ph=3.3, i_ph=-60.0)
        o, m = run(fr, d.Calib(phase_k_q14=6769))
        self.assertLess(rel(m["p_dW"], 5750), 0.005)
        o, m = run(fr, d.Calib(phase_k_q14=16384))
        self.assertGreater(rel(m["p_dW"], 5750), 0.05)

    def test_phasecal_v_lags_3_7_deg(self):
        """Mạch thật 14/12/2026: V trễ I 3,73° → k = 27264 (Q14, ngoại suy) cho tải thuần trở Q ≈ 0."""
        fr = d.synth(20, v_amp=amp_v(230), i_amp=amp_i(5), v_ph=-3.73, i_ph=0.0)
        o, m = run(fr, d.Calib(phase_k_q14=27264))
        self.assertLess(rel(m["p_dW"], 11562), 0.003)   # 1150 W × 1,0054 (biên độ ngoại suy, kv bù)
        self.assertGreaterEqual(m["pf_x1000"], 999)
        self.assertLess(abs(m["q_dvar"]), 25)
        o, m = run(fr, d.Calib(phase_k_q14=16384))
        self.assertLess(m["q_dvar"], -600)
        self.assertEqual(d.DSP_CALIB_K_DEFAULT, 27264)


if __name__ == "__main__":
    unittest.main()
