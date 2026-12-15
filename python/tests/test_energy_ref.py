"""energy_ref.py: đặc tả thực thi được của kWh + tiền điện (firmware v1.1)."""
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import energy_ref as e  # noqa: E402
from nilm_proto import crc16_modbus  # noqa: E402

FAKE = e.Tariff((50, 100, 200, 300), (1000, 2000, 3000, 4000, 5000), 8)  # GIÁ GIẢ
VALID = e.FLAG_VALID


def feed(en, frames):
    """frames: [(t, flags, p, runs)]"""
    for t, fl, p, runs in frames:
        en.frame(t, fl, p, runs)


class TestAccSplit(unittest.TestCase):
    def test_acc_carries_whole_wh(self):
        a = e.Acc()
        a.add(36_000_005)
        self.assertEqual((a.wh, a.frac), (1, 5))
        a.add(35_999_995)
        self.assertEqual((a.wh, a.frac), (2, 0))

    def test_split_keeps_levels_when_below_p(self):
        self.assertEqual(e.split(1500, [800, 400]), ([800, 400], 300))

    def test_split_scales_when_levels_exceed_p(self):
        self.assertEqual(e.split(1000, [800, 400]), ([666, 333], 1))
        self.assertEqual(e.split(0, [500]), ([0], 0))


class TestFrame(unittest.TestCase):
    def test_frame_accumulates_total_day_devices(self):
        en = e.Energy()
        self.assertEqual(en.bind(["a"]), e.BIND_EXTEND)
        feed(en, [(i * 1000, VALID, 3600, [(0, 3600)]) for i in range(11)])
        self.assertEqual(en.total.wh, 1)
        self.assertEqual(en.day.wh, 1)
        self.assertEqual(en.cls[0].wh, 1)
        for a in (en.total, en.day, en.cls[0]):
            self.assertEqual(a.frac, 0)
        self.assertEqual(en.other_wh(1), 0)

    def test_invalid_or_stale_frame_counts_zero(self):
        en = e.Energy()
        feed(en, [(0, VALID, 1000, []), (1000, 0, 1000, []),
                  (2000, VALID | e.FLAG_STALE, 1000, []), (3000, VALID, 1000, [])])
        self.assertEqual(en.total.frac, 1_000_000)

    def test_dt_clamped_and_wraps(self):
        en = e.Energy()
        en.frame(2**32 - 500, VALID, 1000, [])
        en.frame(500, VALID, 1000, [])
        self.assertEqual(en.total.frac, 1_000_000)
        en.frame(10_500, VALID, 1000, [])
        self.assertEqual(en.total.frac, 3_000_000)

    def test_frame_clamps_extremes(self):
        en = e.Energy()
        en.frame(0, VALID, -500, [])
        self.assertEqual(en.p_other, 0)
        en.frame(20, VALID, 70_000, [(0, 80_000), (-1, 500), (8, 500), (1, -20)])
        self.assertEqual(en.p_cls[0], 65535)
        self.assertEqual(en.p_cls[1], 0)
        self.assertEqual(en.running, 0b11)
        self.assertEqual(en.p_other, 0)


class TestPeriodBind(unittest.TestCase):
    def test_date_adopt_day_month(self):
        en = e.Energy()
        en.bind(["a"])
        feed(en, [(0, VALID, 3600, [(0, 3600)]), (1000, VALID, 3600, [(0, 3600)])])
        tot = en.total.frac
        self.assertGreater(tot, 0)
        self.assertEqual(en.date(2612, 15), e.DATE_ADOPT)
        self.assertEqual((en.total.frac, en.day.frac), (tot, 0))
        self.assertEqual(en.date(2612, 15), e.DATE_SAME)
        en.frame(2000, VALID, 3600, [(0, 3600)])
        tot = en.total.frac
        self.assertEqual(en.date(2612, 16), e.DATE_DAY)
        self.assertEqual(en.total.frac, tot)
        self.assertEqual(en.day.frac, 0)
        en.on(e.ACT_ON, 0)
        self.assertEqual(en.date(2701, 1), e.DATE_MONTH)
        self.assertEqual((en.total.wh, en.total.frac), (0, 0))
        self.assertEqual((en.cls[0].wh, en.cls[0].frac), (0, 0))
        self.assertEqual(en.n_on, [0] * 8)

    def test_bind_extend_pending_reset(self):
        en = e.Energy()
        self.assertEqual(en.bind(["a", "b"]), e.BIND_EXTEND)
        self.assertEqual(en.n_bind, 2)
        self.assertEqual(en.bind([]), e.BIND_PENDING)
        feed(en, [(0, VALID, 1000, [(0, 500)]), (1000, VALID, 1000, [(0, 500)])])
        self.assertEqual(en.cls[0].frac, 0)
        self.assertEqual(en.bind(["a", "b"]), e.BIND_SAME)
        self.assertFalse(en.pending)
        feed(en, [(2000, VALID, 1000, [(0, 500)])])
        en.on(e.ACT_ON, 1)
        self.assertGreater(en.cls[0].frac, 0)
        self.assertEqual(en.bind(["x", "b"]), e.BIND_RESET)
        self.assertEqual((en.cls[0].wh, en.cls[0].frac), (0, 0))
        self.assertEqual(en.n_on, [0] * 8)
        self.assertEqual(en.bind_crc, e.name_crc(["x", "b"], 2))

    def test_bind_pending_times_out(self):
        en = e.Energy()
        self.assertEqual(en.bind(["a", "b", "c"]), e.BIND_EXTEND)
        for _ in range(29):
            self.assertEqual(en.bind(["a"]), e.BIND_PENDING)
        self.assertEqual(en.bind(["a"]), e.BIND_RESET)
        self.assertEqual(en.n_bind, 1)
        self.assertFalse(en.pending)

    def test_on_counts_and_saturates(self):
        en = e.Energy()
        en.bind(["a", "b"])
        for _ in range(300):
            en.on(e.ACT_ON, 0)
        self.assertEqual(en.n_on[0], 255)
        before = list(en.n_on)
        en.on(2, 0)
        en.on(1, -1)
        en.on(1, 8)
        self.assertEqual(en.n_on, before)
        en.bind([])
        self.assertTrue(en.pending)
        en.on(1, 1)
        self.assertEqual(en.n_on[1], 0)

    def test_reset_keeps_period_without_time(self):
        en = e.Energy()
        en.bind(["a", "b"])
        en.date(2612, 15)
        feed(en, [(0, VALID, 3600, [(0, 3600)]), (1000, VALID, 3600, [(0, 3600)])])
        en.on(1, 0)
        en.reset(2701, 2, False)
        self.assertEqual((en.yymm, en.dd), (2612, 15))
        self.assertEqual((en.total.frac, en.day.frac, en.cls[0].frac), (0, 0, 0))
        self.assertEqual(en.n_on, [0] * 8)
        en.reset(2701, 2, True)
        self.assertEqual((en.yymm, en.dd), (2701, 2))
        self.assertEqual(en.n_bind, 2)


class TestPack(unittest.TestCase):
    def test_pack_layout(self):
        en = e.Energy()
        en.total.wh, en.day.wh = 123456, 789
        for i in range(8):
            en.cls[i].wh = 1000 + i
            en.n_on[i] = 10 + i
        en.yymm, en.dd, en.n_bind, en.bind_crc = 2612, 17, 5, 0xBEEF
        b = en.pack()
        self.assertEqual(len(b), 54)
        f = struct.unpack("<II8IHHBB8B", b)
        self.assertEqual(f[0:2], (123456, 789))
        self.assertEqual(f[2:10], tuple(1000 + i for i in range(8)))
        self.assertEqual(f[10:14], (2612, 0xBEEF, 17, 5))
        self.assertEqual(f[14:22], tuple(10 + i for i in range(8)))

    def _blob(self, yymm, dd, n_bind):
        return struct.pack("<II8IHHBB8B", 1, 2, *range(8), yymm, 0x1234, dd, n_bind, *range(8))

    def test_valid_rejects_bad_period_and_nbind(self):
        for yymm, dd in ((0, 1), (2513, 1), (2512, 1), (2612, 0), (2612, 32)):
            self.assertFalse(e.Energy.valid(self._blob(yymm, dd, 0)), (yymm, dd))
        self.assertFalse(e.Energy.valid(self._blob(2612, 1, 9)))
        self.assertTrue(e.Energy.valid(self._blob(0, 0, 0)))
        self.assertTrue(e.Energy.valid(self._blob(2612, 31, 0)))
        self.assertTrue(e.Energy.valid(self._blob(2612, 1, 8)))
        self.assertFalse(e.Energy.valid(b"\0" * 53))

    def test_unpack_roundtrip_and_reject(self):
        en = e.Energy()
        en.bind(["a", "b"])
        en.date(2612, 15)
        feed(en, [(0, VALID, 3600, [(0, 3600)]), (1000, VALID, 3600, [(0, 3600)])])
        en.on(1, 0)
        b = en.pack()
        e2 = e.Energy()
        self.assertTrue(e2.unpack(b))
        self.assertEqual(e2.pack(), b)
        for a in [e2.total, e2.day, *e2.cls]:
            self.assertEqual(a.frac, 0)
        self.assertFalse(e2.pending)
        bad = self._blob(2513, 1, 0)
        self.assertFalse(e2.unpack(bad))
        self.assertEqual(e2.pack(), b)

    def test_name_crc(self):
        self.assertEqual(e.name_crc([], 0), 0xFFFF)
        self.assertEqual(e.name_crc(["a"], 1), crc16_modbus(b"a" + bytes(11)))


class TestTariff(unittest.TestCase):
    def test_cost_tiers_fake_prices(self):
        self.assertEqual(e.cost_vnd(FAKE, 150_000), 324_000)
        self.assertEqual(e.cost_vnd(FAKE, 350_000), 1_188_000)
        self.assertEqual(e.cost_vnd(FAKE, 1), 1)
        self.assertEqual(e.cost_vnd(FAKE, 0), 0)

    def test_tier_boundaries(self):
        for wh, k in ((0, 1), (50_000, 1), (50_001, 2), (300_000, 4), (300_001, 5)):
            self.assertEqual(e.tier(FAKE, wh), k, wh)

    def test_share_and_permille(self):
        self.assertEqual(e.share_vnd(324_000, 50_000, 150_000), 108_000)
        self.assertEqual(e.permille(50_000, 150_000), 333)
        self.assertEqual(e.share_vnd(1000, 1, 3), 333)
        self.assertEqual((e.share_vnd(1000, 5, 0), e.permille(5, 0)), (0, 0))
        self.assertEqual(e.permille(5, 3), 1000)

    def test_tariff_ok_rules(self):
        self.assertFalse(e.tariff_ok(e.Tariff((0,) * 4, (0,) * 5, 0)))
        self.assertFalse(e.tariff_ok(e.Tariff((50, 50, 200, 300), FAKE.prices, 8)))
        self.assertFalse(e.tariff_ok(e.Tariff(FAKE.limits, (1000, 0, 3000, 4000, 5000), 8)))
        self.assertTrue(e.tariff_ok(FAKE))


class TestVectors(unittest.TestCase):
    def test_vectors_written(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "v" / "energy_vectors.txt"
            n = e.write_vectors(p)
            self.assertGreater(n, 0)
            lines = [ln for ln in p.read_text(encoding="utf-8").splitlines() if ln and ln[0] != "#"]
        tags = {ln.split()[0] for ln in lines}
        self.assertTrue(set("cbnforykxwpvtshd") <= tags, tags)
        self.assertGreaterEqual(sum(ln.startswith("d ") for ln in lines), 1000)


if __name__ == "__main__":
    unittest.main()
