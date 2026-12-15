"""energy_ref — mô hình tham chiếu kWh và tiền điện theo thiết bị (firmware v1.1).

Đặc tả thực thi được: nilm/nilm_energy, nilm/nilm_tariff, common/civil, common/nv_log dịch từ đây, khớp từng bit (G3).
Chỉ dùng số nguyên (//, %), mọi số chia không âm nên // của Python và / của C cho cùng kết quả.

  py -3.11 -I python/energy_ref.py --vectors build/host/energy_vectors.txt   sinh vector cho test C
"""
from __future__ import annotations

import argparse
import random
import struct
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nilm_proto import crc16_modbus  # noqa: E402

# ---- hằng số: phải giống App/config/app_config.h và nilm_energy.h
WH_UNITS = 36_000_000       # 1 Wh = 36.000.000 đơn vị dW·ms (0,1 W · 1 ms)
DT_MAX_MS = 2000
P_MAX_DW = 65535
BIND_WAIT_S = 30
CLASS_MAX = 8
NAME_LEN = 12
REC_LEN = 54
FLAG_VALID = 0x01
FLAG_STALE = 0x08
ACT_ON = 1
DATE_SAME, DATE_ADOPT, DATE_DAY, DATE_MONTH = 0, 1, 2, 3
BIND_SAME, BIND_PENDING, BIND_RESET, BIND_EXTEND = 0, 1, 2, 3
U32_MAX = 0xFFFFFFFF
REC_FMT = "<II8IHHBB8B"


def _clamp(x: int, lo: int, hi: int) -> int:
    return lo if x < lo else hi if x > hi else x


class Acc:
    """Bộ cộng năng lượng: wh nguyên + frac đơn vị dW·ms (< WH_UNITS)."""

    def __init__(self) -> None:
        self.wh = 0
        self.frac = 0

    def add(self, x: int) -> None:      # x ≤ 65.535 × 2.000 (u32)
        self.frac += x
        self.wh = min(U32_MAX, self.wh + self.frac // WH_UNITS)
        self.frac %= WH_UNITS

    def clear(self) -> None:
        self.wh = 0
        self.frac = 0


def split(p: int, levels: list[int]) -> tuple[list[int], int]:
    """Chia P cho các mức: S ≤ P thì giữ nguyên, ngược lại co tỉ lệ mức·P // S. Trả (phần, Khác)."""
    lv = [_clamp(x, 0, P_MAX_DW) for x in levels]      # mức·P ≤ 65.535² (u32)
    s = sum(lv)
    parts = lv if s <= p else [x * p // s for x in lv]
    return parts, p - sum(parts)


def name_crc(names: list[str], n: int) -> int:
    """CRC16-MODBUS của n tên ASCII, mỗi tên đệm 0 tới NAME_LEN byte. n = 0 thì 0xFFFF."""
    crc = 0xFFFF
    for nm in names[:n]:
        raw = nm.encode("ascii")
        if len(raw) >= NAME_LEN:
            raise ValueError(f"tên quá dài: {nm!r}")
        crc = crc16_modbus(raw + bytes(NAME_LEN - len(raw)), crc)
    return crc


class Energy:
    def __init__(self) -> None:
        self.total, self.day = Acc(), Acc()
        self.cls = [Acc() for _ in range(CLASS_MAX)]
        self.n_on = [0] * CLASS_MAX
        self.p_cls = [0] * CLASS_MAX
        self.p_other = 0
        self.running = 0
        self.yymm = 0
        self.dd = 0
        self.n_bind = 0
        self.bind_crc = 0xFFFF
        self.pending = False
        self.pend_s = 0
        self.has_t = False
        self.last_t = 0

    # ---- khung đo
    def frame(self, t_ms: int, flags: int, p_dW: int, runs: list[tuple[int, int]]) -> None:
        ok = (flags & FLAG_VALID) and not (flags & FLAG_STALE)
        p = _clamp(p_dW, 0, P_MAX_DW) if ok else 0
        dt = min((t_ms - self.last_t) & U32_MAX, DT_MAX_MS) if self.has_t else 0
        self.last_t = t_ms & U32_MAX
        self.has_t = True
        self.p_cls = [0] * CLASS_MAX
        self.running = 0
        used = [(c, lv) for c, lv in runs if 0 <= c < CLASS_MAX]
        parts, _ = split(p, [lv for _, lv in used])
        for (c, _), ph in zip(used, parts):
            self.p_cls[c] += ph
            self.running |= 1 << c
        self.p_other = p - sum(parts)
        self.total.add(p * dt)              # ≤ 65.535 × 2.000
        self.day.add(p * dt)
        if not self.pending:
            for (c, _), ph in zip(used, parts):
                if c < self.n_bind:
                    self.cls[c].add(ph * dt)

    def on(self, act: int, cls: int) -> None:
        if act == ACT_ON and 0 <= cls < CLASS_MAX and not self.pending:
            self.n_on[cls] = min(255, self.n_on[cls] + 1)

    def _clear_cls(self) -> None:
        for a in self.cls:
            a.clear()
        self.n_on = [0] * CLASS_MAX

    # ---- sang kỳ
    def date(self, yymm: int, dd: int) -> int:
        if self.yymm == 0:
            self.yymm, self.dd = yymm, dd
            self.day.clear()
            return DATE_ADOPT
        if yymm != self.yymm:
            self.total.clear()
            self.day.clear()
            self._clear_cls()
            self.yymm, self.dd = yymm, dd
            return DATE_MONTH
        if dd != self.dd:
            self.day.clear()
            self.dd = dd
            return DATE_DAY
        return DATE_SAME

    # ---- gắn tập học
    def _rebind(self, names: list[str], n: int) -> None:
        self._clear_cls()
        self.n_bind = n
        self.bind_crc = name_crc(names, n)
        self.pending = False
        self.pend_s = 0

    def bind(self, names: list[str]) -> int:
        n = len(names)
        if n < self.n_bind:
            self.pend_s = min(255, self.pend_s + 1)
            if self.pend_s >= BIND_WAIT_S:
                self._rebind(names, n)
                return BIND_RESET
            self.pending = True
            return BIND_PENDING
        self.pend_s = 0
        if name_crc(names, self.n_bind) != self.bind_crc:
            self._rebind(names, n)
            return BIND_RESET
        self.pending = False
        if n > self.n_bind:
            self.n_bind = n
            self.bind_crc = name_crc(names, n)
            return BIND_EXTEND
        return BIND_SAME

    def other_wh(self, n_cls: int) -> int:
        s = sum(self.cls[i].wh for i in range(min(n_cls, self.n_bind, CLASS_MAX)))
        return max(0, self.total.wh - s)

    def reset(self, yymm: int, dd: int, has_time: bool) -> None:
        self.total.clear()
        self.day.clear()
        self._clear_cls()
        if has_time:
            self.yymm, self.dd = yymm, dd

    # ---- đóng gói 54 B
    def pack(self) -> bytes:
        return struct.pack(REC_FMT, self.total.wh, self.day.wh, *[a.wh for a in self.cls],
                           self.yymm, self.bind_crc, self.dd, self.n_bind, *self.n_on)

    @staticmethod
    def valid(b: bytes) -> bool:
        if len(b) != REC_LEN:
            return False
        f = struct.unpack(REC_FMT, b)
        yymm, dd, n_bind = f[10], f[12], f[13]
        period = (yymm == 0 and dd == 0) or (
            26 <= yymm // 100 <= 99 and 1 <= yymm % 100 <= 12 and 1 <= dd <= 31)
        return period and n_bind <= CLASS_MAX

    def unpack(self, b: bytes) -> bool:
        if not Energy.valid(b):
            return False
        f = struct.unpack(REC_FMT, b)
        self.__init__()
        self.total.wh, self.day.wh = f[0], f[1]
        for i in range(CLASS_MAX):
            self.cls[i].wh = f[2 + i]
        self.yymm, self.bind_crc, self.dd, self.n_bind = f[10], f[11], f[12], f[13]
        self.n_on = list(f[14:22])
        return True

    def dump(self) -> list[int]:
        out = [self.total.wh, self.total.frac, self.day.wh, self.day.frac]
        for a in self.cls:
            out += [a.wh, a.frac]
        out += self.n_on + self.p_cls
        out += [self.p_other, self.running, self.yymm, self.dd, self.n_bind, self.bind_crc,
                int(self.pending), self.pend_s, int(self.has_t), self.last_t]
        return out


# ---- tiền điện
class Tariff(NamedTuple):
    limits: tuple[int, int, int, int]            # L1..L4 (kWh)
    prices: tuple[int, int, int, int, int]       # đồng/kWh, bậc 1..5
    vat: int                                     # %


def tariff_ok(t: Tariff) -> bool:
    l1, l2, l3, l4 = t.limits
    return all(p > 0 for p in t.prices) and 0 < l1 < l2 < l3 < l4


def cost_vnd(t: Tariff, wh: int) -> int:
    """Tiền (đồng, làm tròn) cho wh Wh. m ở mili-đồng; u64 trong C, kết quả kẹp u32."""
    m = 0
    lo = 0
    for k in range(5):
        if k < 4:
            hi = t.limits[k]
            m += _clamp(wh - lo * 1000, 0, (hi - lo) * 1000) * t.prices[k]
            lo = hi
        else:
            m += max(0, wh - lo * 1000) * t.prices[4]
    return min(U32_MAX, (m * (100 + t.vat) + 50_000) // 100_000)


def share_vnd(cost: int, wh_i: int, wh_tot: int) -> int:
    if wh_tot == 0:
        return 0
    return min(cost, (cost * wh_i + wh_tot // 2) // wh_tot)


def permille(wh_i: int, wh_tot: int) -> int:
    if wh_tot == 0:
        return 0
    return min(1000, (wh_i * 1000 + wh_tot // 2) // wh_tot)


def tier(t: Tariff, wh: int) -> int:
    for k in range(4):
        if wh <= t.limits[k] * 1000:
            return k + 1
    return 5


# ---- file vector cho test C
class _Rec:
    """Ghi dòng vector và áp cùng thao tác lên một Energy (mô hình tham chiếu)."""

    def __init__(self, out: list[str], title: str) -> None:
        self.out, self.en, self.names = out, Energy(), []
        out.append(f"# chuoi: {title}")
        out.append("b")

    def n(self, names: list[str]) -> None:
        for nm in names:
            assert len(nm) <= NAME_LEN - 1 and nm.isascii()
        self.names = list(names)
        self.out.append(" ".join(["n"] + self.names))

    def f(self, t: int, flags: int, p: int, runs: list[tuple[int, int]] = ()) -> None:
        runs = list(runs)
        self.en.frame(t, flags, p, runs)
        self.out.append(" ".join(["f", str(t), str(flags), str(p)] + [str(v) for r in runs for v in r]))

    def o(self, act: int, cls: int) -> None:
        self.en.on(act, cls)
        self.out.append(f"o {act} {cls}")

    def y(self, yymm: int, dd: int) -> int:
        kq = self.en.date(yymm, dd)
        self.out.append(f"y {yymm} {dd} {kq}")
        return kq

    def k(self) -> int:
        kq = self.en.bind(self.names)
        self.out.append(f"k {kq}")
        return kq

    def r(self, yymm: int, dd: int, has_time: bool) -> None:
        self.en.reset(yymm, dd, has_time)
        self.out.append(f"r {yymm} {dd} {int(has_time)}")

    def x(self) -> None:
        self.out.append("x " + " ".join(str(v) for v in self.en.dump()))

    def end(self) -> None:
        """x, w (Khác với 0, n_bind, 8 lớp), p (đóng gói và kiểm khứ hồi)."""
        self.x()
        for n_cls in sorted({0, self.en.n_bind, CLASS_MAX}):
            self.out.append(f"w {n_cls} {self.en.other_wh(n_cls)}")
        b = self.en.pack()
        e2 = Energy()
        assert e2.unpack(b) and e2.pack() == b
        self.out.append("p " + " ".join(str(v) for v in b))


def _hand_chains(out: list[str]) -> None:
    V, S = FLAG_VALID, FLAG_STALE

    r = _Rec(out, "co_ban")
    r.n(["lo_vi_song", "quat"])
    r.k()
    for i in range(30):
        r.f(i * 1000, V, 2500, [(0, 1500), (1, 600)])
        if i in (0, 10):
            r.o(ACT_ON, i // 10)
        if i == 14:
            r.x()
    r.end()

    r = _Rec(out, "thu_nho")
    r.n(["a", "b"])
    r.k()
    for i in range(20):
        r.f(i * 500, V, 1000, [(0, 800), (1, 400)])
        if i == 9:
            r.x()
    r.end()

    r = _Rec(out, "khung_loi")
    r.n(["a"])
    r.k()
    for i, fl in enumerate([V, 0, V | S, V, S, V, 0x02, V | 0x02, V]):
        r.f(i * 1000, fl, 1200, [(0, 900)])
    r.end()

    r = _Rec(out, "dt")
    r.n(["a"])
    r.k()
    r.f(0, V, 1000, [(0, 1000)])
    r.f(1000, V, 1000, [(0, 1000)])
    r.f(6000, V, 1000, [(0, 1000)])           # hở 5 s, kẹp 2000 ms
    r.f(6020, V, 1000, [(0, 1000)])
    r.x()
    r.f(2**32 - 1000, V, 1000, [(0, 1000)])   # quay vòng 2^32
    r.f(2**32 - 20, V, 1000, [(0, 1000)])
    r.f(480, V, 1000, [(0, 1000)])            # Δt = 500
    r.f(500, V, 1000, [(0, 1000)])
    r.f(500, V, 1000, [(0, 1000)])            # Δt = 0
    r.end()

    r = _Rec(out, "ky")
    r.n(["a"])
    r.k()
    r.f(0, V, 3000, [(0, 3000)])
    r.f(1000, V, 3000, [(0, 3000)])
    r.y(2612, 15)
    r.y(2612, 15)
    r.f(2000, V, 3000, [(0, 3000)])
    r.o(ACT_ON, 0)
    r.x()
    r.y(2612, 16)
    r.f(3000, V, 3000, [(0, 3000)])
    r.y(2701, 1)
    r.f(4000, V, 3000, [(0, 3000)])
    r.y(2701, 1)
    r.end()

    r = _Rec(out, "gan_tap_hoc")
    r.n(["a", "b"])
    r.k()                                     # EXTEND
    for i in range(6):
        r.f(i * 1000, V, 2000, [(0, 800), (1, 900)])
    r.o(ACT_ON, 1)
    r.n([])
    r.k()                                     # PENDING khi clr
    for i in range(6, 9):
        r.f(i * 1000, V, 2000, [(0, 800)])
    r.n(["a", "b"])
    r.k()                                     # SAME khi nạp lại đúng
    r.f(9000, V, 2000, [(0, 800), (1, 900)])
    r.x()
    r.n(["x", "b"])
    r.k()                                     # RESET khi đổi tên
    r.f(10_000, V, 2000, [(0, 800), (1, 900)])
    r.x()
    r.n(["x", "b", "c"])
    r.k()                                     # EXTEND
    r.n(["x"])
    for _ in range(BIND_WAIT_S):              # PENDING 29 lần rồi RESET ở lần thứ 30
        r.k()
    r.f(11_000, V, 2000, [(0, 800)])
    r.end()

    r = _Rec(out, "bien")
    r.n(["a", "b"])
    r.k()
    r.f(0, V, -500, [])
    r.f(1000, V, -500, [(0, 100)])
    r.f(2000, V, 70_000, [(0, 80_000), (-1, 500), (8, 500), (1, -20)])
    r.f(3000, V, 70_000, [(0, 70_000), (1, 70_000)])
    r.f(4000, V, 65_535, [(0, 65_535), (1, 65_535), (7, 65_535)])
    r.f(5000, V, 1000, [(1, -5), (0, 0)])
    r.f(6000, V, 1000, [(-1, 500), (8, 500), (100, 7)])
    r.f(7000, 0xFF, 1000, [(0, 500)])
    r.x()
    for _ in range(300):
        r.o(ACT_ON, 0)
    r.o(2, 0)
    r.o(0, 1)
    r.o(ACT_ON, -1)
    r.o(ACT_ON, 8)
    r.end()

    r = _Rec(out, "reset")
    r.n(["a", "b"])
    r.k()
    r.y(2612, 15)
    for i in range(5):
        r.f(i * 1000, V, 3000, [(0, 1000), (1, 500)])
    r.o(ACT_ON, 0)
    r.r(2701, 2, False)                       # không giờ: giữ kỳ
    r.x()
    for i in range(5, 8):
        r.f(i * 1000, V, 3000, [(0, 1000)])
    r.r(2701, 2, True)                        # có giờ: nhận kỳ
    r.x()
    r.end()


_POOL = ["lo_vi_song", "quat", "may_say", "den", "sac_laptop", "bep", "ket_nuoc", "tv"]


def _random_chain(out: list[str], rng: random.Random, idx: int, n_frames: int = 2000) -> None:
    r = _Rec(out, f"ngau_nhien_{idx}")
    t = rng.randrange(2**32) if idx % 2 else 0
    yymm, dd = 2612, rng.randint(1, 28)
    names: list[str] = []
    for i in range(n_frames):
        if i and i % 50 == 0:
            u = rng.random()
            if u < 0.55:
                pass
            elif u < 0.75 and len(names) < CLASS_MAX:
                names = names + [rng.choice(_POOL)]
            elif u < 0.90 and names:
                names = names[:rng.randint(0, len(names) - 1)]
            else:
                names = rng.sample(_POOL, rng.randint(0, 6))
            r.n(names)
            r.k()
        if i and i % 500 == 0:
            u = rng.random()
            if u < 0.5:
                dd = min(28, dd + 1)
            elif u < 0.8:
                dd = 1
                yymm = yymm + 1 if yymm % 100 < 12 else (yymm // 100 + 1) * 100 + 1
            r.y(yymm, dd)
        t = (t + (rng.randint(40, 3000) if rng.random() < 0.05 else 20)) & U32_MAX
        u = rng.random()
        flags = 0 if u < 0.02 else (FLAG_VALID | FLAG_STALE if u < 0.03 else FLAG_VALID)
        p = rng.randint(0, 30_000)
        runs = [(rng.randint(0, 5), rng.randint(0, p // 2 + 1)) for _ in range(rng.randint(0, 4))]
        r.f(t, flags, p, runs)
        if rng.random() < 0.03:
            r.o(rng.choice([0, 1, 1, 1, 2]), rng.randint(-1, 8))
        if (i + 1) % 50 == 0:
            r.x()
    r.end()


def _valid_cases(out: list[str], rng: random.Random) -> None:
    out.append("# v: payload bat ky, 1 neu hop le")
    base = [(0, 0, 0), (0, 1, 0), (2513, 1, 0), (2512, 1, 0), (2612, 0, 0), (2612, 31, 0), (2612, 32, 0),
            (2612, 1, 8), (2612, 1, 9), (2601, 1, 0), (2699, 31, 8), (2700, 1, 0), (2612, 13, 0),
            (9912, 31, 8), (2600, 1, 0), (2601, 0, 3), (0, 0, 9), (0, 0, 8), (2612, 15, 255), (2611, 30, 1)]
    for yymm, dd, nb in base:
        b = struct.pack(REC_FMT, rng.randrange(2**32), rng.randrange(2**32),
                        *[rng.randrange(2**32) for _ in range(8)], yymm, rng.randrange(65536), dd, nb,
                        *[rng.randrange(256) for _ in range(8)])
        out.append("v " + " ".join(str(v) for v in b) + f" {int(Energy.valid(b))}")


def _tariff_cases(out: list[str], rng: random.Random) -> None:
    sets = [("gia_A", FAKE_A), ("gia_B", FAKE_B), ("chua_dat", Tariff((0,) * 4, (0,) * 5, 0))]
    for name, t in sets:
        out.append(f"# bieu gia {name} (GIA GIA, chi de thu)")
        out.append("t " + " ".join(str(v) for v in (*t.limits, *t.prices, t.vat)) + f" {int(tariff_ok(t))}")
        whs = [0, 1, U32_MAX, U32_MAX - 1]
        for lk in t.limits:
            whs += [lk * 1000, lk * 1000 + 1, max(0, lk * 1000 - 1)]
        whs += [rng.randint(0, 600_000) for _ in range(70)] + [rng.randint(0, U32_MAX) for _ in range(30)]
        for wh in whs:
            out.append(f"s {wh} {cost_vnd(t, wh)} {tier(t, wh)}")


def _share_cases(out: list[str], rng: random.Random) -> None:
    out.append("# h: chia tien")
    cases = [(0, 0, 0), (1000, 5, 0), (1000, 5, 3), (1000, 3, 3), (1000, 1, 3), (U32_MAX, U32_MAX, U32_MAX),
             (U32_MAX, U32_MAX - 1, U32_MAX), (U32_MAX, 1, U32_MAX), (324_000, 50_000, 150_000),
             (0, 100, 300), (1, 1, 2), (5, 1, 3)]
    for _ in range(188):
        tot = rng.randint(0, 600_000) if rng.random() < 0.8 else rng.randint(0, U32_MAX)
        cases.append((rng.randint(0, 3_000_000) if rng.random() < 0.8 else rng.randint(0, U32_MAX),
                      rng.randint(0, tot), tot))
    for c, wi, wt in cases:
        out.append(f"h {c} {wi} {wt} {share_vnd(c, wi, wt)} {permille(wi, wt)}")


def _calendar_cases(out: list[str], rng: random.Random) -> None:
    out.append("# d: lich (dap an tu datetime)")
    epoch = datetime(2000, 1, 1, tzinfo=timezone.utc)   # giay tu 2000-01-01 00:00:00 gio dia phuong (dat nhu UTC)

    def sec_of(*a: int) -> int:
        return int((datetime(*a, tzinfo=timezone.utc) - epoch).total_seconds())

    secs = [0, 820_540_800, 850_638_605, sec_of(2028, 2, 29), sec_of(2028, 2, 29, 23, 59, 59), sec_of(2028, 3, 1),
            sec_of(2026, 12, 31, 23, 59, 59), sec_of(2027, 1, 1), sec_of(2099, 12, 31, 23, 59, 59)]
    secs += [rng.randint(0, 3_155_759_999) for _ in range(1000)]
    for s in secs:
        d = epoch + timedelta(seconds=s)
        out.append(f"d {s} {d.year} {d.month} {d.day} {d.hour} {d.minute} {d.second}")


FAKE_A = Tariff((50, 100, 200, 300), (1000, 2000, 3000, 4000, 5000), 8)   # GIÁ GIẢ
FAKE_B = Tariff((50, 100, 200, 300), (1000, 2000, 3000, 4000, 5000), 0)   # GIÁ GIẢ


def write_vectors(path: Path) -> int:
    """Ghi file vector (hạt giống cố định). Trả số dòng dữ liệu (không tính chú thích)."""
    rng = random.Random(20261215)
    out = ["# energy_vectors: sinh boi python/energy_ref.py --vectors, KHONG sua tay"]
    for nm, v in (("WH_UNITS", WH_UNITS), ("DT_MAX_MS", DT_MAX_MS), ("P_MAX_DW", P_MAX_DW),
                  ("BIND_WAIT_S", BIND_WAIT_S), ("REC_LEN", REC_LEN), ("CLASS_MAX", CLASS_MAX),
                  ("NAME_LEN", NAME_LEN)):
        out.append(f"c {nm} {v}")
    _hand_chains(out)
    for i in range(10):
        _random_chain(out, rng, i)
    _valid_cases(out, rng)
    _tariff_cases(out, rng)
    _share_cases(out, rng)
    _calendar_cases(out, rng)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return sum(1 for ln in out if not ln.startswith("#"))


def main(argv=None) -> int:
    for st in (sys.stdout, sys.stderr):
        try:
            st.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--vectors", type=Path, required=True, help="ghi file vector cho test C")
    a = ap.parse_args(argv)
    n = write_vectors(a.vectors)
    print(f"energy_ref: {n} dòng → {a.vectors}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
