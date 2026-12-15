"""nilm_ref.py: hạ mẫu, phát hiện sự kiện, kNN, ghép cặp — tín hiệu tổng hợp (đơn vị như MeasFrame)."""
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import nilm_ref as n  # noqa: E402


def samples(levels, t0=0, q_ratio=0, h3=0, noise=0, seed=1):
    """levels: list[(số mẫu 10 Hz, P dW)] → list[Sample]"""
    rnd = random.Random(seed)
    out, t = [], t0
    for cnt, p in levels:
        for _ in range(cnt):
            pp = p + (rnd.randint(-noise, noise) if noise else 0)
            out.append(n.Sample(t_ms=t, p=pp, q=pp * q_ratio // 100, h3=h3, i=pp // 22))
            t += 100
    return out


def run_detector(ss):
    d = n.Detector()
    return [e for e in (d.push(s) for s in ss) if e is not None]


class TestDetector(unittest.TestCase):
    def test_step_on_off(self):
        ev = run_detector(samples([(30, 20), (60, 13870), (30, 20)]))
        self.assertEqual(len(ev), 2)
        self.assertLessEqual(abs(ev[0].dp - 13850), 10)
        self.assertLessEqual(abs(ev[1].dp + 13850), 10)
        self.assertTrue(ev[0].settled and ev[1].settled)

    def test_noise_no_event(self):
        self.assertEqual(run_detector(samples([(300, 260)], noise=40)), [])

    def test_slow_drift_no_event(self):
        lv = [(20, 330)] + [(1, 330 - k * 68 // 30) for k in range(30)] + [(50, 262)]
        self.assertEqual(run_detector(samples(lv)), [])

    def test_small_step_ignored(self):
        self.assertEqual(run_detector(samples([(30, 20), (60, 140)])), [])

    def test_event_time_at_largest_step(self):
        ev = run_detector(samples([(30, 300), (8, 510), (40, 20)]))   # dao động lên rồi tắt thật, chung 1 QUÁ_ĐỘ
        self.assertEqual(len(ev), 1)
        self.assertLessEqual(abs(ev[0].dp + 280), 2)
        self.assertEqual(ev[0].t_ms, 3800)                              # lúc P tụt, không phải lúc bắt đầu QUÁ_ĐỘ

    def test_two_close_events_merge(self):
        ev = run_detector(samples([(30, 20), (5, 320), (60, 14170)]))   # 0,5 s: chưa ổn định thì gộp
        self.assertEqual(len(ev), 1)
        self.assertLessEqual(abs(ev[0].dp - 14150), 10)


def frame(seq, p, valid=True, q=0, f_chz=5000):
    return {"seq": seq & 0xFFFF, "t_ms": seq * 20, "p_dW": p, "q_dvar": q, "h3_mA": 0, "i_mA": 10,
            "f_cHz": f_chz, "flags": 1 if valid else 0}


class TestDecimator(unittest.TestCase):
    def test_decimator_drops_gap(self):
        d = n.Decimator()
        fr = [frame(s, 100) for s in range(4)] + [frame(s, 500) for s in range(5, 10)]
        out = [x for x in (d.push(f) for f in fr) if x is not None]
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0].p, 500)

    def test_decimator_corrects_q_for_frequency(self):
        # Q của firmware lấy V trễ 16 mẫu (= 90° chỉ ở 50 Hz): tải thuần trở 1385 W ở 50,13 Hz đo ra Q ≈ −57 dvar
        d = n.Decimator()
        out = [x for x in (d.push(frame(s, 13850, q=-57, f_chz=5013)) for s in range(5)) if x is not None]
        self.assertEqual(out[0].q, -57 + 13850 * 13 * 329 // (1 << 20))   # = −1
        d = n.Decimator()
        out = [x for x in (d.push(frame(s, 13850, q=-57, f_chz=0)) for s in range(5)) if x is not None]
        self.assertEqual(out[0].q, -57)                                    # f không hợp lệ: không hiệu chỉnh

    def test_decimator_skips_invalid(self):
        d = n.Decimator()
        fr = [frame(0, 100), frame(1, 100, valid=False)] + [frame(s, 300) for s in range(2, 7)]
        out = [x for x in (d.push(f) for f in fr) if x is not None]
        self.assertEqual([x.p for x in out], [300])



def cluster(center, label, n_pts=5, spread=(30, 10, 3), seed=0):
    rnd = random.Random(seed)
    return [(tuple(c + rnd.randint(-s, s) for c, s in zip(center, spread)), label) for _ in range(n_pts)]


TRAIN = (cluster((13850, 0, 200), "am_dun", seed=1) + cluster((330, 207, 5), "quat_so3", seed=2)
         + cluster((280, 0, 60), "sac_laptop", seed=3))


class TestKnn(unittest.TestCase):
    def test_knn_separates_three_clusters(self):
        k = n.Knn()
        k.fit(TRAIN)
        self.assertEqual(k.classify((13800, 5, 198))[0], "am_dun")
        self.assertEqual(k.classify((335, 200, 6))[0], "quat_so3")
        self.assertEqual(k.classify((270, 3, 58))[0], "sac_laptop")

    def test_knn_rejects_far_point(self):
        k = n.Knn()
        k.fit(TRAIN)
        label, dist = k.classify((7000, -3000, 900))
        self.assertIsNone(label)
        self.assertGreater(dist, k.reject)

    def test_knn_empty_and_single_class(self):
        k = n.Knn()
        k.fit([])
        self.assertIsNone(k.classify((100, 0, 0))[0])
        k.fit([((330, 207, 5), "quat_so3")])
        label, _ = k.classify((330, 207, 5))
        self.assertIn(label, ("quat_so3", None))   # 1 điểm: không chia cho 0, không văng lỗi

    def test_knn_refit_empty_clears_state(self):
        k = n.Knn()
        k.fit(TRAIN)
        k.fit([])
        self.assertEqual((k.train, k.reject_of, k.mean, k.std), ([], {}, (), ()))
        self.assertIsNone(k.classify((330, 207, 5))[0])

    def test_knn_noisy_class_has_wider_reject(self):
        k = n.Knn()
        k.fit(cluster((13850, 40, 200), "am_dun", n_pts=8, spread=(60, 40, 8), seed=1)
              + cluster((330, 207, 5), "quat_so3", n_pts=8, seed=2) + cluster((280, 0, 60), "sac_laptop", n_pts=8, seed=3))
        self.assertEqual(k.classify((13860, 125, 196))[0], "am_dun")    # Q lệch: nhiễu pha của tải lớn
        self.assertIsNone(k.classify((7000, -3000, 900))[0])
        self.assertIsNone(k.classify((330, 100, 5))[0])                 # lớp chặt vẫn giữ ngưỡng chung

    def test_knn_single_example_class_wins_when_close(self):
        k = n.Knn()
        k.fit(cluster((13850, 0, 200), "am_dun", seed=1) + cluster((280, 0, 60), "sac_laptop", seed=3)
              + [((330, 207, 5), "quat_so3")])           # vừa học quạt 1 lần
        self.assertEqual(k.classify((326, 204, 4))[0], "quat_so3")

    def test_features_abs(self):
        e = n.Event(t_ms=0, dp=-13850, dq=-20, dh3=-200, settled=True, peak_i=0)
        self.assertEqual(n.features(e), (13850, 20, 200))

    def test_features_clamped(self):
        # bản C lưu đặc trưng u16: kẹp ở FEAT_MAX để chứng minh z, khoảng cách không tràn int32/int64
        e = n.Event(t_ms=0, dp=70000, dq=-70000, dh3=70000, settled=True, peak_i=0)
        self.assertEqual(n.features(e), (65535, 65535, 65535))


def fan_samples(levels):
    """levels: list[(số mẫu, P dW)]; quạt: Q = 0,63·P, h3 = 5 mA khi chạy, nền 0."""
    out, t = [], 0
    for cnt, p in levels:
        for _ in range(cnt):
            out.append(n.Sample(t_ms=t, p=p, q=p * 63 // 100, h3=5 if p else 0, i=p // 22))
            t += 100
    return out


def run_nilm(nilm, ss):
    return [d for s in ss for d in nilm.push(s)]


class TestNilm(unittest.TestCase):
    def setUp(self):
        k = n.Knn()
        k.fit(TRAIN)
        self.nilm = n.Nilm(k)

    def test_fan_startup_then_off_pairs(self):
        drift = [(1, 330 - j * 68 // 120) for j in range(120)]          # 12 s trôi 330 → 262
        on_part = fan_samples([(30, 0), (20, 330)] + drift + [(300, 262)])
        dec = run_nilm(self.nilm, on_part)
        self.assertEqual([(d.action, d.device) for d in dec], [("bat", "quat_so3")])
        r = self.nilm.running["quat_so3"]
        self.assertLessEqual(abs(r.p - 262), 5)                          # đã bám theo phần khởi động
        self.assertLessEqual(abs(r.q - 262 * 63 // 100), 5)
        off = fan_samples([(40, 0)])
        for s in off:
            s.t_ms += on_part[-1].t_ms + 100
        dec = run_nilm(self.nilm, off)
        self.assertEqual([(d.action, d.device) for d in dec], [("tat", "quat_so3")])
        self.assertEqual(self.nilm.running, {})

    def test_two_devices_together_is_unknown(self):
        # Review Focus 2: ấm + quạt bật trong cùng 1 QUÁ_ĐỘ → 1 sự kiện tổng, kNN không gán bừa
        lv = [(30, 18, 30, 4), (60, 18 + 13850 + 330, 30 + 207, 4 + 200 + 5), (60, 18, 30, 4)]
        ss, t = [], 0
        for cnt, p, q, h3 in lv:
            for _ in range(cnt):
                ss.append(n.Sample(t_ms=t, p=p, q=q, h3=h3, i=p // 22))
                t += 100
        dec = run_nilm(self.nilm, ss)
        self.assertEqual([(d.action, d.device) for d in dec], [("bat", None), ("tat", None)])

    def test_off_without_running_is_unknown(self):
        dec = run_nilm(self.nilm, fan_samples([(30, 262), (40, 0)]))
        self.assertEqual(len(dec), 1)
        self.assertEqual(dec[0].action, "tat")
        self.assertIsNone(dec[0].device)

    def test_nearest_far_running_device_no_crash(self):
        # tập học suy biến: h3 mọi mẫu bằng nhau → std = 1 → khoảng cách z > I32_MAX; trước đây văng KeyError ''
        k = n.Knn()
        k.fit([((1000, 10, 5), "a"), ((1100, 12, 5), "a")])
        nilm = n.Nilm(k)
        nilm.running = {"a": n.Running(1000, 10, 5, 0)}
        name, d = nilm._nearest((1000, 10, 400))
        self.assertEqual(name, "a")
        self.assertGreater(d, n.I32_MAX)


def charger_samples(levels, t0=0):
    """levels: list[(số mẫu, P dW, h3 mA)] — sạc: Q ≈ 0, h3 lớn dù P nhỏ."""
    out, t = [], t0
    for cnt, p, h3 in levels:
        for _ in range(cnt):
            out.append(n.Sample(t_ms=t, p=p, q=15, h3=h3, i=27 + 3 * h3 // 2))
            t += 100
    return out


class TestVariableLoad(unittest.TestCase):
    """Review Focus 5: sạc laptop P < 20 W nhưng h3 nhảy rõ; dao động khi đang sạc không thành cặp bật/tắt giả."""

    def setUp(self):
        k = n.Knn()
        k.fit(TRAIN)
        self.nilm = n.Nilm(k)

    def test_small_p_step_with_h3_is_event(self):
        ev = run_detector(charger_samples([(30, 18, 4), (60, 135, 48)]))
        self.assertEqual(len(ev), 1)
        self.assertLessEqual(abs(ev[0].dh3 - 44), 2)

    def test_charger_fluctuation_no_false_pair(self):
        ss = charger_samples([(30, 18, 4), (60, 298, 64), (40, 578, 124), (40, 300, 70), (60, 18, 4)])
        dec = run_nilm(self.nilm, ss)
        self.assertEqual([(d.action, d.device) for d in dec], [("bat", "sac_laptop"), ("tat", "sac_laptop")])
        self.assertEqual(self.nilm.running, {})

    def test_fan_off_while_charger_runs(self):
        lv = [(30, 18, 30, 4), (60, 348, 237, 9), (60, 628, 237, 69), (60, 298, 30, 86), (60, 18, 30, 4)]
        ss, t = [], 0
        for cnt, p, q, h3 in lv:
            for _ in range(cnt):
                ss.append(n.Sample(t_ms=t, p=p, q=q, h3=h3, i=p // 2))
                t += 100
        dec = run_nilm(self.nilm, ss)
        self.assertEqual([(d.action, d.device) for d in dec],
                         [("bat", "quat_so3"), ("bat", "sac_laptop"), ("tat", "quat_so3"), ("tat", "sac_laptop")])
        self.assertEqual(self.nilm.running, {})

    def test_base_ignores_ramp_plateau(self):
        lv = [(30, 18, 30, 4), (15, 75, 20, 23), (60, 300, 15, 70), (40, 130, 15, 40), (60, 18, 30, 4)]
        ss, t = [], 0
        for cnt, p, q, h3 in lv:
            for _ in range(cnt):
                ss.append(n.Sample(t_ms=t, p=p, q=q, h3=h3, i=p // 2))
                t += 100
        dec = run_nilm(self.nilm, ss)
        self.assertEqual([(d.action, d.device) for d in dec], [("bat", "sac_laptop"), ("tat", "sac_laptop")])
        self.assertEqual(self.nilm.base[2], 4)


def mk(counts):
    """Dựng tập học: lớp c (thứ tự trong counts) có mẫu thứ i là ((c*100 + i, 0, 0), tên); các lớp nối tiếp nhau."""
    t = []
    for c, (name, cnt) in enumerate(counts):
        t += [((c * 100 + i, 0, 0), name) for i in range(cnt)]
    return t


class TestLearnAdd(unittest.TestCase):
    def test_new_class_into_empty(self):
        t = []
        self.assertIsNone(n.train_learn_add(t, "den", (100, 10, 5)))
        self.assertEqual(t, [((100, 10, 5), "den")])

    def test_trims_old_set_and_adds_sixth(self):      # tập 14/12: 13/11/11/15/13
        t = mk([("am_dun", 13), ("ban_ui", 11), ("sac_laptop", 11), ("quat_so3", 15), ("quat_so1", 13)])
        self.assertIsNone(n.train_learn_add(t, "quat", (7, 7, 7)))
        self.assertEqual(len(t), 51)
        self.assertEqual([x[0] for x, d in t if d == "am_dun"], list(range(3, 13)))   # còn 10 mẫu mới nhất
        self.assertEqual(t[-1], ((7, 7, 7), "quat"))

    def test_full_class_drops_its_oldest(self):
        t = mk([("den", 10), ("tivi", 3)])
        self.assertIsNone(n.train_learn_add(t, "den", (9, 9, 9)))
        self.assertEqual([x[0] for x, d in t if d == "den"], list(range(1, 10)) + [9])
        self.assertEqual(len(t), 13)

    def test_seventh_class_refused_unchanged(self):
        t = mk([("c0", 11), ("c1", 11), ("c2", 10), ("c3", 10), ("c4", 10), ("c5", 10)])   # 62 <= 64
        before = list(t)
        self.assertEqual(n.train_learn_add(t, "tivi", (1, 1, 1)), "FULL")
        self.assertEqual(t, before)                    # không cắt khi FULL ở bước 3

    def test_existing_name_ok_when_six_classes(self):
        t = mk([(f"c{k}", 2) for k in range(6)])
        self.assertIsNone(n.train_learn_add(t, "c0", (5, 5, 5)))

    def test_uploaded_eight_classes(self):             # tập tải từ PC: 8 lớp x 8 = 64
        t = mk([(f"c{k}", 8) for k in range(8)])
        self.assertEqual(n.train_learn_add(t, "den", (1, 1, 1)), "FULL")
        self.assertEqual(n.train_learn_add(t, "c3", (1, 1, 1)), "FULL")   # bước 6: 64 mẫu, không lớp nào > 10

    def test_bad_input_unchanged(self):
        t = mk([("den", 2)])
        before = list(t)
        self.assertEqual(n.train_learn_add(t, "Quat", (1, 1, 1)), "PARAM")
        self.assertEqual(n.train_learn_add(t, "den", (n.FEAT_MAX + 1, 0, 0)), "RANGE")
        self.assertEqual(t, before)


if __name__ == "__main__":
    unittest.main()
