"""nilm_ref.py — Mô hình NILM tham chiếu, chỉ số nguyên (đặc tả cho App/nilm/ trong C).

Luồng: MeasFrame 50/s → Decimator (10 Hz) → Detector (FSM ỔN_ĐỊNH/QUÁ_ĐỘ/XÁC_NHẬN, docs/00 B3.2)
       → Nilm (kNN cho sự kiện bật, ghép cặp sự kiện tắt với thiết bị đang chạy).
Đơn vị: P 0,1 W (dW), Q 0,1 var (dvar), h3 mA, I mA, thời gian ms. Trung vị = sorted(x)[n // 2].
Thiết kế: docs/superpowers/specs/2026-12-14-nilm-ref-design.md
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isqrt

from dsp_ref import cdiv

DEC_N = 5                   # 5 khung 20 ms → 1 mẫu 10 Hz
WIN_N = 10                  # cửa sổ trung vị 1 s
EV_TRIG_DW = 150            # |P − trung vị trước| > 15 W → QUÁ_ĐỘ
EV_MIN_DW = 200             # |ΔP| ≥ 20 W mới là sự kiện
EV_STABLE_RANGE_DW = 100    # max − min của P trong 1 s ≤ 10 W → đã ổn định
EV_TIMEOUT_N = 50           # QUÁ_ĐỘ quá 5 s → xác nhận, settled = False
EV_TRIG_H3 = 20             # |h3 − trung vị trước| > 20 mA → QUÁ_ĐỘ (sạc laptop: P < 20 W nhưng h3 nhảy ≥ 36 mA)
EV_MIN_H3 = 25              # |Δh3| ≥ 25 mA cũng là sự kiện
OFF_RES_H3 = 20             # nguồn xung còn chạy nếu h3 sau > nền + thiết bị còn lại + 20 mA
BASE_DRIFT_DW = 50          # nền chỉ trôi chậm: mức ổn định lệch nền ≤ 5 W và ≤ 10 mA h3 mới cập nhật vào nền
BASE_DRIFT_H3 = 10          # (nấc khởi động của sạc ~6–9 W, +19–21 mA h3 kéo dài 1 s không được thành nền)
FLAG_VALID = 0x01
Q_FCORR_K = 329             # π/10000 · 2^20: Q của firmware lấy V trễ 16 mẫu = 90°·f/50 Hz, nên tải thuần trở đo ra
                            # Q = −P·sin(90°·(f−50)/50) (đo 14/12: −0,030 /Hz, lý thuyết −0,0314 /Hz; ±9 var ở 1,4 kW).
                            # Hiệu chỉnh: q += p·(f_cHz − 5000)·329 / 2^20 (chia làm tròn về 0, tích dùng int64)
F_MIN_CHZ, F_MAX_CHZ = 4800, 5200   # ngoài khoảng này coi f không hợp lệ (mất áp): không hiệu chỉnh


def q_fcorr(p: int, q: int, f_chz: int) -> int:
    """Q đã bỏ sai số do trễ 16 mẫu khác 90° khi f ≠ 50 Hz."""
    if not F_MIN_CHZ <= f_chz <= F_MAX_CHZ:
        return q
    return q + cdiv(p * (f_chz - 5000) * Q_FCORR_K, 1 << 20)


@dataclass
class Sample:
    t_ms: int
    p: int
    q: int
    h3: int
    i: int


@dataclass
class Event:
    t_ms: int       # thời điểm bước nhảy lớn nhất theo hướng sự kiện trong QUÁ_ĐỘ (P; theo h3 nếu |ΔP| < 20 W)
    dp: int
    dq: int
    dh3: int
    settled: bool
    peak_i: int     # I lớn nhất trong QUÁ_ĐỘ (mA, đã trung bình 5 khung)


def median(xs: list[int]) -> int:
    return sorted(xs)[len(xs) // 2]


class Decimator:
    """Trung bình 5 khung VALID liên tiếp theo seq (Q hiệu chỉnh theo f từng khung). Khung lỗi hoặc seq nhảy cóc → bỏ
    phần đang gom, gom lại từ đầu."""

    def __init__(self) -> None:
        self._acc: list[dict] = []
        self._last_seq: int | None = None

    def push(self, f: dict) -> Sample | None:
        seq = int(f["seq"])
        contiguous = self._last_seq is not None and seq == ((self._last_seq + 1) & 0xFFFF)
        self._last_seq = seq
        if not (int(f["flags"]) & FLAG_VALID):
            self._acc = []
            return None
        if not contiguous:
            self._acc = []
        self._acc.append(f)
        if len(self._acc) < DEC_N:
            return None
        a, self._acc = self._acc, []

        def avg(k: str) -> int:
            return cdiv(sum(int(x[k]) for x in a), DEC_N)
        q = cdiv(sum(q_fcorr(int(x["p_dW"]), int(x["q_dvar"]), int(x["f_cHz"])) for x in a), DEC_N)
        return Sample(int(a[-1]["t_ms"]), avg("p_dW"), q, avg("h3_mA"), avg("i_mA"))


class Detector:
    """FSM phát hiện sự kiện: so trung vị 1 s trước QUÁ_ĐỘ với trung vị 1 s khi đã ổn định."""

    def __init__(self) -> None:
        self.hist: list[Sample] = []      # ≤ WIN_N mẫu ổn định gần nhất
        self.buf: list[Sample] = []       # các mẫu trong QUÁ_ĐỘ
        self.before: tuple[int, int, int] = (0, 0, 0)
        self.after: tuple[int, int, int] = (0, 0, 0)    # mức sau sự kiện vừa xác nhận
        self.in_transient = False
        self._prev: Sample | None = None
        self._steps: list[list[int]] = []               # [lên P, t, xuống P, t, lên h3, t, xuống h3, t]

    @staticmethod
    def _med(ss: list[Sample]) -> tuple[int, int, int]:
        return median([s.p for s in ss]), median([s.q for s in ss]), median([s.h3 for s in ss])

    def level(self) -> tuple[int, int, int] | None:
        """Trung vị (P, Q, h3) hiện tại khi đang ỔN_ĐỊNH và đủ 1 s lịch sử, ngược lại None."""
        if self.in_transient or len(self.hist) < WIN_N:
            return None
        return self._med(self.hist)

    def _step(self, dp: int, dh3: int, t_ms: int) -> None:
        """Ghi bước nhảy lớn nhất mỗi hướng (P và h3) trong QUÁ_ĐỘ, kèm thời điểm."""
        st = self._steps
        for k, v in ((0, dp), (1, -dp), (2, dh3), (3, -dh3)):
            if v > st[k][0]:
                st[k] = [v, t_ms]

    def push(self, s: Sample) -> Event | None:
        if not self.in_transient:
            if len(self.hist) == WIN_N and (abs(s.p - median([x.p for x in self.hist])) > EV_TRIG_DW
                                            or abs(s.h3 - median([x.h3 for x in self.hist])) > EV_TRIG_H3):
                self.before = self._med(self.hist)
                self.buf = [s]
                self.in_transient = True
                self._steps = [[0, s.t_ms] for _ in range(4)]
                self._step(s.p - self.before[0], s.h3 - self.before[2], s.t_ms)
                self._prev = s
                return None
            self.hist = (self.hist + [s])[-WIN_N:]
            return None
        self.buf.append(s)
        self._step(s.p - self._prev.p, s.h3 - self._prev.h3, s.t_ms)
        self._prev = s
        last = self.buf[-WIN_N:]
        stable = len(self.buf) >= WIN_N and (max(x.p for x in last) - min(x.p for x in last)) <= EV_STABLE_RANGE_DW
        timeout = len(self.buf) >= EV_TIMEOUT_N
        if not (stable or timeout):
            return None
        after = self._med(last)
        peak = max(x.i for x in self.buf)
        self.in_transient = False
        self.hist = last
        self.buf = []
        self.after = after
        dp, dh3 = after[0] - self.before[0], after[2] - self.before[2]
        if abs(dp) < EV_MIN_DW and abs(dh3) < EV_MIN_H3:
            return None
        if abs(dp) >= EV_MIN_DW:
            t_ms = self._steps[0 if dp > 0 else 1][1]
        else:
            t_ms = self._steps[2 if dh3 > 0 else 3][1]
        return Event(t_ms, dp, after[1] - self.before[1], dh3, stable, peak)


# ---------------------------------------------------------------- đặc trưng và kNN
KNN_K = 3
Z_SCALE = 256               # z-score nhân 256 (để giữ số nguyên)
REJECT_MULT = 3             # ngưỡng loại bỏ = 3 × khoảng cách TB trong cùng lớp (docs/00 B4.4)
I32_MAX = (1 << 31) - 1
FEAT_MAX = 65535            # bản C lưu đặc trưng u16: kẹp ở đây (dữ liệu thật |ΔP| lớn nhất ≈ 14.000 dW)
TRAIN_MAX = 64              # tập học của bản C: tối đa 64 mẫu …
CLASS_MAX = 8               # … 8 lớp …
NAME_LEN = 12               # … tên ≤ 11 ký tự + '\0'
LEARN_CLS_MAX = 6           # học bằng nút: tối đa 6 lớp …
LEARN_PER_CLS = 10          # … mỗi lớp giữ tối đa 10 mẫu mới nhất


def feat3(p: int, q: int, h3: int) -> tuple[int, int, int]:
    """(|p|, |q|, |h3|) kẹp ở FEAT_MAX: giống nilm_feat3 của bản C."""
    return min(abs(p), FEAT_MAX), min(abs(q), FEAT_MAX), min(abs(h3), FEAT_MAX)


def features(e: Event) -> tuple[int, int, int]:
    """(|ΔP|, |ΔQ|, |Δh3|) kẹp ở FEAT_MAX: cùng dạng cho sự kiện bật và tắt."""
    return feat3(e.dp, e.dq, e.dh3)


def train_learn_add(train: list[tuple[tuple[int, int, int], str]], name: str, x: tuple[int, int, int]) -> str | None:
    """Thêm 1 mẫu vào tập học (sửa tại chỗ) theo giới hạn 6 lớp × 10 mẫu: giống nilm_train_learn_add của bản C.
    Trả None nếu thành công; "PARAM" (tên sai), "RANGE" (đặc trưng ngoài 0…FEAT_MAX), "FULL" (đủ lớp hoặc đủ mẫu).
    PARAM, RANGE và FULL ở bước 3 không đổi tập. FULL ở bước 6 (đủ TRAIN_MAX mẫu) chỉ xảy ra khi bước 4–5 không cắt gì
    (cắt dù 1 mẫu thì còn ≤ 63), nên khi đó tập cũng không đổi."""
    if not (1 <= len(name) < NAME_LEN and all(c in "abcdefghijklmnopqrstuvwxyz0123456789_" for c in name)):
        return "PARAM"
    if any(not 0 <= v <= FEAT_MAX for v in x):
        return "RANGE"
    classes = list(dict.fromkeys(d for _, d in train))      # thứ tự xuất hiện đầu tiên
    if name not in classes and len(classes) >= LEARN_CLS_MAX:
        return "FULL"
    for c in classes:  # mỗi lớp bỏ mẫu cũ nhất tới khi còn ≤ LEARN_PER_CLS
        while sum(1 for _, d in train if d == c) > LEARN_PER_CLS:
            train.pop(next(i for i, (_, d) in enumerate(train) if d == c))
    if sum(1 for _, d in train if d == name) >= LEARN_PER_CLS:
        train.pop(next(i for i, (_, d) in enumerate(train) if d == name))
    if len(train) >= TRAIN_MAX:
        return "FULL"
    train.append((x, name))
    return None


class Knn:
    def __init__(self, weights: tuple[int, ...] = (1, 1, 1)) -> None:
        self.weights = weights
        self.mean: tuple[int, ...] = ()
        self.std: tuple[int, ...] = ()
        self.train: list[tuple[tuple[int, ...], str]] = []   # (z, nhãn)
        self.reject = I32_MAX                                 # ngưỡng chung: 3 × TB khoảng cách mọi cặp cùng lớp
        self.reject_of: dict[str, int] = {}                   # ngưỡng từng lớp: max(3 × TB trong lớp, ngưỡng chung)

    def z(self, x: tuple[int, ...]) -> tuple[int, ...]:
        return tuple(cdiv((v - m) * Z_SCALE, s) for v, m, s in zip(x, self.mean, self.std))

    def dist_z(self, a: tuple[int, ...], b: tuple[int, ...]) -> int:
        return sum(w * (u - v) * (u - v) for w, u, v in zip(self.weights, a, b))

    def fit(self, samples: list[tuple[tuple[int, ...], str]]) -> None:
        """Học: trung bình, độ lệch chuẩn (isqrt, tối thiểu 1), z của từng mẫu, ngưỡng loại bỏ chung và theo lớp.
        Bản C: tổng bình phương độ lệch (phương sai) và tổng khoảng cách phải dùng int64 — ví dụ dữ liệu 14/12:
        (13850 − 4665)² × 63 ≈ 5,3·10⁹ vượt int32. Chưa lớp nào có ≥ 2 mẫu thì không có ngưỡng loại bỏ (I32_MAX)."""
        self.train, self.reject_of, self.mean, self.std = [], {}, (), ()
        self.reject = I32_MAX
        if not samples:
            return
        n, dim = len(samples), len(samples[0][0])
        mean = [cdiv(sum(x[j] for x, _ in samples), n) for j in range(dim)]
        var = [cdiv(sum((x[j] - mean[j]) ** 2 for x, _ in samples), n) for j in range(dim)]
        self.mean = tuple(mean)
        self.std = tuple(max(1, isqrt(v)) for v in var)
        self.train = [(self.z(x), lb) for x, lb in samples]
        tot: dict[str, list[int]] = {}                        # nhãn → [tổng khoảng cách, số cặp] (tổng dùng int64)
        for a in range(len(self.train)):
            for b in range(a + 1, len(self.train)):
                if self.train[a][1] == self.train[b][1]:
                    t = tot.setdefault(self.train[a][1], [0, 0])
                    t[0] += self.dist_z(self.train[a][0], self.train[b][0])
                    t[1] += 1
        total, pairs = sum(t[0] for t in tot.values()), sum(t[1] for t in tot.values())
        if pairs:
            self.reject = REJECT_MULT * cdiv(total, pairs)
        self.reject_of = {lb: self.reject for _, lb in self.train}
        for lb, (t, c) in tot.items():
            self.reject_of[lb] = max(self.reject, REJECT_MULT * cdiv(t, c))

    def classify(self, x: tuple[int, ...]) -> tuple[str | None, int]:
        """(nhãn hoặc None = không xác định, khoảng cách nhỏ nhất).

        Ngưỡng loại bỏ theo lớp của láng giềng (lớp nhiễu như ấm đun, sạc có vùng rộng hơn).
        Chỉ láng giềng trong ngưỡng loại bỏ của lớp nó mới bỏ phiếu (trong k = 3 láng giềng gần nhất): thiết bị vừa học 1–2 lần
        không bị 2 láng giềng xa của lớp khác thắng phiếu. Hòa phiếu → nhãn của láng giềng gần nhất trong nhóm thắng.
        """
        if not self.train:
            return None, 0
        zx = self.z(x)
        d = sorted((self.dist_z(zx, z), i) for i, (z, _) in enumerate(self.train))
        best = d[0][0]
        if best > self.reject_of[self.train[d[0][1]][1]]:
            return None, best
        near = [self.train[i][1] for dist, i in d[:KNN_K] if dist <= self.reject_of[self.train[i][1]]]
        votes: dict[str, int] = {}
        for lb in near:
            votes[lb] = votes.get(lb, 0) + 1
        top = max(votes.values())
        winners = [lb for lb in near if votes[lb] == top]
        return winners[0], best


# ---------------------------------------------------------------- theo dõi thiết bị đang chạy, ghép cặp
TRACK_N = 200               # 20 s sau khi bật: bám theo mức P/Q/h3 (quạt khởi động mạnh rồi giảm)
SMPS_P_PER_H3 = 16          # |ΔP| (dW) ≤ 16·|Δh3| (mA) → nguồn xung (sạc): h3 lớn so với P, công suất đổi theo tải.
                            # Dữ liệu 14/12: sạc ≤ 9,2; ấm đun 69; bàn ủi 72; quạt > 60


def is_variable(e: Event) -> bool:
    """Sự kiện của tải nguồn xung (công suất tự đổi): Δh3 rõ và lớn so với ΔP."""
    return abs(e.dh3) >= EV_MIN_H3 and abs(e.dp) <= SMPS_P_PER_H3 * abs(e.dh3)


@dataclass
class Running:
    p: int
    q: int
    h3: int
    t_on_ms: int
    variable: bool = False  # nguồn xung: dao động được gộp vào, tắt khi h3 về nền


@dataclass
class Decision:
    t_ms: int
    action: str             # "bat" | "tat"
    device: str | None      # None = không xác định
    dp: int
    dq: int
    dh3: int


class Nilm:
    """Ghép kết quả Detector với kNN và danh sách thiết bị đang chạy.

    - Bật: kNN → thêm vào `running`. Nếu kNN ra một thiết bị nguồn xung đang chạy → đó là dao động: gộp vào, không báo.
    - Tắt: chọn thiết bị đang chạy gần nhất (thang z của kNN).
      - Nguồn xung: nếu h3 sau sự kiện vẫn cao hơn nền + các thiết bị còn lại quá OFF_RES_H3 → còn chạy (dao động),
        gộp vào; ngược lại là tắt (không xét ngưỡng loại bỏ vì công suất của nó trôi).
      - Thiết bị khác: khoảng cách ≤ ngưỡng loại bỏ → tắt; không thì "không xác định".
    """

    def __init__(self, knn: Knn) -> None:
        self.knn = knn
        self.det = Detector()
        self.running: dict[str, Running] = {}
        self._track: str | None = None                 # thiết bị vừa bật, đang bám mức
        self._track_base: tuple[int, int, int] = (0, 0, 0)
        self._track_n = 0
        self.base: tuple[int, int, int] | None = None   # mức (P, Q, h3) khi không thiết bị nào chạy

    def _absorb(self, name: str, e: Event) -> None:
        r = self.running[name]
        r.p, r.q, r.h3 = max(0, r.p + e.dp), r.q + e.dq, max(0, r.h3 + e.dh3)

    def _present(self, name: str) -> bool:
        """Nguồn xung `name` còn chạy sau sự kiện: h3 còn cao hơn nền + các thiết bị còn lại quá OFF_RES_H3."""
        if self.base is None:
            return False
        rest = sum(r.h3 for k, r in self.running.items() if k != name)
        return self.det.after[2] - self.base[2] - rest > OFF_RES_H3

    def _nearest(self, x: tuple[int, int, int]) -> tuple[str, int]:
        """Thiết bị đang chạy gần x nhất (chỉ gọi khi running khác rỗng). Bắt đầu từ thiết bị đầu tiên chứ không từ
        I32_MAX: tập học suy biến (std = 1) cho khoảng cách z > I32_MAX, trước đây trả "" rồi văng KeyError."""
        zx = self.knn.z(x)
        best, best_d = "", -1
        for name, r in self.running.items():
            d = self.knn.dist_z(zx, self.knn.z(feat3(r.p, r.q, r.h3)))
            if best_d < 0 or d < best_d:
                best, best_d = name, d
        return best, best_d

    def _idle(self) -> None:
        """Không có sự kiện: cập nhật mức nền và bám mức thiết bị vừa bật."""
        lvl = self.det.level()
        if not self.running and lvl is not None and (
                self.base is None or (abs(lvl[0] - self.base[0]) <= BASE_DRIFT_DW
                                      and abs(lvl[2] - self.base[2]) <= BASE_DRIFT_H3)):
            self.base = lvl
        if self._track is None:
            return
        self._track_n += 1
        if self._track_n > TRACK_N or self._track not in self.running:
            self._track = None
        elif lvl is not None:
            r = self.running[self._track]
            r.p, r.q, r.h3 = (lvl[0] - self._track_base[0], lvl[1] - self._track_base[1],
                              lvl[2] - self._track_base[2])

    def push(self, s: Sample) -> list[Decision]:
        e = self.det.push(s)
        if e is None:
            self._idle()
            return []
        self._track = None
        out = self._event(e)
        if not self.running:
            self.base = self.det.after          # không còn thiết bị đã biết nào chạy: mức sau sự kiện là nền mới
        return out

    def _event(self, e: Event) -> list[Decision]:
        x = features(e)
        turned_on = e.dp > 0 if abs(e.dp) >= EV_MIN_DW else e.dh3 > 0
        if turned_on:
            dev, _ = self.knn.classify(x)
            if dev is not None and dev in self.running and self.running[dev].variable:
                self._absorb(dev, e)
                return []
            if dev is not None:
                self.running[dev] = Running(e.dp, e.dq, e.dh3, e.t_ms, is_variable(e))
                self._track, self._track_base, self._track_n = dev, self.det.before, 0
            return [Decision(e.t_ms, "bat", dev, e.dp, e.dq, e.dh3)]
        if not self.running or not self.knn.train:
            return [Decision(e.t_ms, "tat", None, e.dp, e.dq, e.dh3)]
        name, dist = self._nearest(x)
        if self.running[name].variable:
            if self._present(name):
                self._absorb(name, e)
                return []
        elif dist > self.knn.reject_of.get(name, self.knn.reject):
            return [Decision(e.t_ms, "tat", None, e.dp, e.dq, e.dh3)]
        del self.running[name]
        return [Decision(e.t_ms, "tat", name, e.dp, e.dq, e.dh3)]
