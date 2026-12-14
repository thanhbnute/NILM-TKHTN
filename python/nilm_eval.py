"""nilm_eval.py — Chạy nilm_ref.py trên dữ liệu thật: đọc nhãn, đánh giá, sinh vector cho C, chạy trực tiếp qua UART.

Cách dùng:
  py -3.11 -I python/nilm_eval.py eval data/raw/2026-12-14
  py -3.11 -I python/nilm_eval.py vectors data/raw/2026-12-14 build/host/nilm_vectors.txt [--files a.csv,b.csv]
  py -3.11 -I python/nilm_eval.py live --port COM8 [--seconds 30]   (học từ toàn bộ dữ liệu 14/12, in từng quyết định)
  py -3.11 -I python/nilm_eval.py upload --port COM8 [--data D] [--save]   (nạp tập học vào mạch, so CRC)
  py -3.11 -I python/nilm_eval.py board --port COM8 --seconds 600 --out data/raw/<ngày>/thu1   (ghi phiên thử)
  py -3.11 -I python/nilm_eval.py score kich_ban.txt data/raw/<ngày>/thu1/su_kien.csv      (chấm theo kịch bản)
"""
from __future__ import annotations

import argparse
import csv
import random
import re
import struct
import sys
import time
from collections import deque
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nilm_proto as proto  # noqa: E402
import nilm_ref as n  # noqa: E402

MATCH_MS = 2000             # sự kiện phát hiện khớp nhãn nếu lệch ≤ 2 s
DEFAULT_DATA = Path(__file__).resolve().parents[1] / "data" / "raw" / "2026-12-14"


@dataclass
class Label:
    file: str       # tên file CSV trong cùng thư mục với nhan.csv
    t_ms: int       # thời điểm theo cột host_s của file đó, ms
    device: str     # am_dun | ban_ui | quat_so3 | quat_so1 | sac_laptop
    action: str     # bat | tat


def load_labels(path: Path) -> list[Label]:
    """Đọc nhan.csv (file,t_s,thiet_bi,hanh_dong)."""
    out: list[Label] = []
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            out.append(Label(row["file"], round(float(row["t_s"]) * 1000), row["thiet_bi"], row["hanh_dong"]))
    return out


def iter_frames(path: Path):
    """Khung MeasFrame từ CSV; t_ms đổi sang trục host_s (ms) để so với nhãn. Bỏ dòng hỏng (dòng cuối đang ghi dở)."""
    t0 = None
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            try:
                t = int(row["t_ms"])
                if t0 is None:
                    t0 = t - round(float(row["host_s"]) * 1000)
                for k in ("p_dW", "q_dvar", "h3_mA", "i_mA", "f_cHz", "seq", "flags"):
                    int(row[k])
            except (TypeError, ValueError, KeyError):
                continue
            row["t_ms"] = t - t0
            yield row


def run_frames(frames, nilm: n.Nilm, on_decision=None) -> list[n.Decision]:
    """Khung MeasFrame (dict) → Decimator → Nilm. on_decision(d, nilm) gọi ngay khi có quyết định."""
    dec = n.Decimator()
    out: list[n.Decision] = []
    for f in frames:
        smp = dec.push(f)
        if smp is None:
            continue
        for d in nilm.push(smp):
            out.append(d)
            if on_decision is not None:
                on_decision(d, nilm)
    return out


def run_file(path: Path, nilm: n.Nilm) -> list[n.Decision]:
    return run_frames(iter_frames(path), nilm)


def match(labels: list[Label], decs: list[n.Decision]):
    """Ghép nhãn ↔ quyết định cùng hành động, lệch ≤ MATCH_MS, mỗi quyết định dùng 1 lần.
    Trả (list[(Label, Decision | None)], list[Decision] không khớp nhãn nào)."""
    used: set[int] = set()
    pairs = []
    for lb in sorted(labels, key=lambda x: x.t_ms):
        best, best_dt = None, MATCH_MS + 1
        for i, d in enumerate(decs):
            dt = abs(d.t_ms - lb.t_ms)
            if i not in used and d.action == lb.action and dt < best_dt:
                best, best_dt = i, dt
        if best is not None:
            used.add(best)
        pairs.append((lb, decs[best] if best is not None else None))
    return pairs, [d for i, d in enumerate(decs) if i not in used]


@dataclass
class Report:
    n_labels: int
    n_detected: int                         # nhãn có sự kiện cùng hướng trong ±2 s (chỉ bộ phát hiện)
    n_false: int                            # quyết định không khớp nhãn nào (lượt chạy có mô hình, bỏ một file ra)
    acc_on: float                           # sự kiện bật, bỏ một sự kiện ra
    acc_off: float                          # sự kiện tắt đã phát hiện, ghép đúng thiết bị (bỏ một file ra)
    confusion: dict[str, dict[str, int]]    # bật, bỏ một sự kiện ra: thật → đoán ("?" = không xác định)
    acc_e2e: float = 0.0                    # đầu-cuối, bỏ một file ra: quyết định đúng / tổng số nhãn (sót = sai)
    per_device: dict[str, tuple[int, int]] = field(default_factory=dict)   # thiết bị → (đúng, tổng) đầu-cuối
    false_events: list[tuple[str, int, str, str | None, int]] = field(default_factory=list)  # file, t, hướng, đoán, dp
    e2e_errors: list[tuple[str, int, str, str | None, str | None]] = field(default_factory=list)  # file, t, hướng, mong, ra


def training_set(data_dir: Path):
    """Chạy bộ phát hiện (mô hình rỗng) trên từng file, ghép với nhãn.
    Trả (nhãn theo file, (cặp, quyết định thừa) theo file, đặc trưng sự kiện bật đã khớp nhãn theo file)."""
    labels = load_labels(data_dir / "nhan.csv")
    by_file: dict[str, list[Label]] = defaultdict(list)
    for lb in labels:
        by_file[lb.file].append(lb)
    det, train = {}, {}
    for fname in sorted(by_file):
        decs = run_file(data_dir / fname, n.Nilm(n.Knn()))
        pairs, false = match(by_file[fname], decs)
        det[fname] = (pairs, false)
        train[fname] = [(n.features(d), lb.device) for lb, d in pairs if d is not None and lb.action == "bat"]
    return by_file, det, train


def expected(pairs) -> list[str | None]:
    """Thiết bị mong đợi cho từng nhãn: bật → thiết bị đó; tắt → thiết bị đó nếu đã thấy nó bật trong file,
    ngược lại None (thiết bị chạy sẵn trước khi ghi, mạch không biết nó)."""
    seen, out = set(), []
    for lb, _ in pairs:
        if lb.action == "bat":
            seen.add(lb.device)
            out.append(lb.device)
        else:
            out.append(lb.device if lb.device in seen else None)
    return out


def evaluate(data_dir: Path) -> Report:
    by_file, det, train_by_file = training_set(data_dir)
    train = [t for f in sorted(train_by_file) for t in train_by_file[f]]
    n_labels = sum(len(v) for v in by_file.values())
    n_detected = sum(1 for pairs, _ in det.values() for _, d in pairs if d is not None)

    confusion: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    ok_on = 0
    for i, (x, dev) in enumerate(train):
        k = n.Knn()
        k.fit(train[:i] + train[i + 1:])
        got, _ = k.classify(x)
        confusion[dev][got or "?"] += 1
        ok_on += got == dev

    ok_all = ok_off = tot_off = 0
    per_device: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    false_events, e2e_errors = [], []
    for fname in sorted(by_file):
        k = n.Knn()
        k.fit([t for f, ts in train_by_file.items() if f != fname for t in ts])
        pairs, false = match(by_file[fname], run_file(data_dir / fname, n.Nilm(k)))
        false_events += [(fname, d.t_ms, d.action, d.device, d.dp) for d in false]
        for (lb, d), want in zip(pairs, expected(pairs)):
            ok = d is not None and d.device == want
            ok_all += ok
            per_device[lb.device][0] += ok
            per_device[lb.device][1] += 1
            if lb.action == "tat" and d is not None:
                tot_off += 1
                ok_off += ok
            if not ok:
                e2e_errors.append((fname, lb.t_ms, lb.action, want, "<sot>" if d is None else d.device))
    return Report(n_labels, n_detected, len(false_events), ok_on / max(1, len(train)), ok_off / max(1, tot_off),
                  {a: dict(b) for a, b in confusion.items()}, ok_all / max(1, n_labels),
                  {a: (b[0], b[1]) for a, b in per_device.items()}, false_events, e2e_errors)


def format_report(r: Report) -> str:
    lines = [f"nhan {r.n_labels}  phat hien {r.n_detected} ({r.n_detected / max(1, r.n_labels):.1%})  "
             f"su kien gia {r.n_false}",
             f"acc_on (bo mot su kien ra) {r.acc_on:.1%}   acc_off (bo mot file ra) {r.acc_off:.1%}",
             f"dau-cuoi (bo mot file ra, sot = sai) {r.acc_e2e:.1%}",
             "theo thiet bi (dau-cuoi): " + "  ".join(f"{d} {a}/{b}" for d, (a, b) in sorted(r.per_device.items())),
             "nham lan su kien bat (that -> doan):"]
    for dev in sorted(r.confusion):
        lines.append(f"  {dev:11s} " + "  ".join(f"{g}:{c}" for g, c in sorted(r.confusion[dev].items())))
    for f, t, act, got, dp in r.false_events:
        lines.append(f"  gia: {f} t={t / 1000:.1f}s {act} {got} dp={dp / 10:+.1f}W")
    for f, t, act, want, got in r.e2e_errors:
        lines.append(f"  sai: {f} t={t / 1000:.1f}s {act} mong {want} -> {got}")
    return "\n".join(lines)


# ---------------------------------------------------------------- vector cho bản C
VEC_CONSTS = ("DEC_N", "WIN_N", "EV_TRIG_DW", "EV_MIN_DW", "EV_STABLE_RANGE_DW", "EV_TIMEOUT_N", "EV_TRIG_H3",
              "EV_MIN_H3", "OFF_RES_H3", "BASE_DRIFT_DW", "BASE_DRIFT_H3", "KNN_K", "Z_SCALE", "REJECT_MULT",
              "TRACK_N", "SMPS_P_PER_H3", "Q_FCORR_K", "F_MIN_CHZ", "F_MAX_CHZ", "FLAG_VALID",
              "FEAT_MAX", "TRAIN_MAX", "CLASS_MAX", "NAME_LEN")
FRAME_KEYS = ("seq", "t_ms", "p_dW", "q_dvar", "h3_mA", "i_mA", "f_cHz", "flags")


def synthetic_frames() -> list[dict]:
    """Khung tổng hợp cho Decimator: seq quay vòng 65535→0, seq nhảy cóc, khung lỗi, f ngoài dải, f < 50 Hz
    (chia số âm làm tròn về 0), P âm, P lớn ở biên f (tích hiệu chỉnh Q vượt int32 nếu không dùng int64)."""
    rnd = random.Random(5)
    out, seq, t = [], 65530, 0
    for k in range(200):
        seq = (seq + (2 if k in (37, 120) else 1)) & 0xFFFF
        t += 20
        p = 48000 if 150 <= k < 160 else rnd.randint(-50, 24000)
        f_chz = 0 if k in (80, 81) else (5200 if 150 <= k < 155 else rnd.randint(4985, 5015))
        out.append({"seq": seq, "t_ms": t, "p_dW": p, "q_dvar": rnd.randint(-3000, 3000), "h3_mA": rnd.randint(0, 400),
                    "i_mA": rnd.randint(0, 10000), "f_cHz": f_chz, "flags": 0 if k in (55, 56, 140) else 1})
    return out


def fitted_knn(data_dir: Path) -> tuple[n.Knn, list]:
    """kNN học trên mọi sự kiện bật đã khớp nhãn của thư mục dữ liệu."""
    _, _, train_by_file = training_set(data_dir)
    train = [t for f in sorted(train_by_file) for t in train_by_file[f]]
    k = n.Knn()
    k.fit(train)
    return k, train


NAME_RE = re.compile(r"[a-z0-9_]{1,%d}" % (n.NAME_LEN - 1))


def train_bytes(train: list[tuple[tuple[int, int, int], str]]) -> bytes:
    """Ảnh 612 B của nilm_train_t (bản C, little-endian): n u8 | n_cls u8 | 0 u16 | CLASS_MAX × tên NAME_LEN B (đệm 0,
    lớp theo thứ tự xuất hiện) | TRAIN_MAX × {dp u16, dq u16, dh3 u16, cls u8, 0 u8}; chỗ chưa dùng toàn 0.
    ValueError nếu quá TRAIN_MAX mẫu hoặc CLASS_MAX lớp, tên sai luật [a-z0-9_]{1,11}, đặc trưng ngoài 0…FEAT_MAX."""
    names: list[str] = []
    for _, lb in train:
        if lb not in names:
            names.append(lb)
    if len(train) > n.TRAIN_MAX or len(names) > n.CLASS_MAX:
        raise ValueError(f"tập học {len(train)} mẫu / {len(names)} lớp vượt {n.TRAIN_MAX} / {n.CLASS_MAX}")
    out = bytearray(4 + n.CLASS_MAX * n.NAME_LEN + n.TRAIN_MAX * 8)
    struct.pack_into("<BBH", out, 0, len(train), len(names), 0)
    for i, nm in enumerate(names):
        if not NAME_RE.fullmatch(nm):
            raise ValueError(f"tên lớp sai luật: {nm!r}")
        out[4 + i * n.NAME_LEN:4 + i * n.NAME_LEN + len(nm)] = nm.encode("ascii")
    base = 4 + n.CLASS_MAX * n.NAME_LEN
    for i, (x, lb) in enumerate(train):
        if any(not 0 <= v <= n.FEAT_MAX for v in x):
            raise ValueError(f"đặc trưng ngoài 0…{n.FEAT_MAX}: {x}")
        struct.pack_into("<HHHBB", out, base + 8 * i, x[0], x[1], x[2], names.index(lb), 0)
    return bytes(out)


def train_crc(train: list[tuple[tuple[int, int, int], str]]) -> int:
    """CRC16-MODBUS của train_bytes: so với crc=0x… mà lệnh `nilm` của mạch in ra."""
    return proto.crc16_modbus(train_bytes(train))


def _s_line(smp: n.Sample) -> str:
    return f"{smp.t_ms} {smp.p} {smp.q} {smp.h3} {smp.i}"


def _e_line(d: n.Decision) -> str:
    return f"{d.t_ms} {d.action} {d.device or '-'} {d.dp} {d.dq} {d.dh3}"


def write_vectors(data_dir: Path, out: Path, files: list[str] | None = None) -> dict[str, int]:
    """Ghi vector: hằng số, tập học và kết quả fit, Decimator (khung tổng hợp + khung thật của file đầu),
    rồi với mỗi file: mẫu 10 Hz vào Nilm và quyết định mong đợi. Trả số dòng mỗi loại."""
    k, train = fitted_knn(data_dir)
    names = files or sorted({lb.file for lb in load_labels(data_dir / "nhan.csv")})
    lines = [
        "# nilm_vectors v1 — sinh bởi python/nilm_eval.py vectors; đọc bởi test C của App/nilm",
        "# c <tên> <giá trị>: hằng số | k <dp> <dq> <dh3> <nhãn>: tập học | n <mean×3> <std×3> <w×3> <reject chung>",
        "# r <nhãn> <reject của lớp> | g <tên>: nhóm khung, Decimator mới | f " + " ".join(FRAME_KEYS),
        "# d <t_ms> <p> <q> <h3> <i>: mẫu Decimator mong đợi | b <file>: Nilm mới (học từ các dòng k)",
        "# s <t_ms> <p> <q> <h3> <i>: mẫu vào Nilm | e <t_ms> <bat|tat> <thiết bị|-> <dp> <dq> <dh3>: quyết định"
        " mong đợi, ngay sau dòng s gây ra nó",
    ]
    lines += [f"c {c} {getattr(n, c)}" for c in VEC_CONSTS]
    lines += [f"k {x[0]} {x[1]} {x[2]} {lb}" for x, lb in train]
    lines.append("n " + " ".join(map(str, (*k.mean, *k.std, *k.weights, k.reject))))
    lines += [f"r {lb} {k.reject_of[lb]}" for lb in sorted(k.reject_of)]
    cnt = {"k": len(train), "f": 0, "d": 0, "s": 0, "e": 0}
    for gname, frames in (("tong_hop", synthetic_frames()), (names[0], list(iter_frames(data_dir / names[0])))):
        lines.append(f"g {gname}")
        dec = n.Decimator()
        for f in frames:
            lines.append("f " + " ".join(str(int(f[key])) for key in FRAME_KEYS))
            cnt["f"] += 1
            smp = dec.push(f)
            if smp is not None:
                lines.append("d " + _s_line(smp))
                cnt["d"] += 1
    for fname in names:
        lines.append(f"b {fname}")
        nilm, dec = n.Nilm(k), n.Decimator()
        for f in iter_frames(data_dir / fname):
            smp = dec.push(f)
            if smp is None:
                continue
            lines.append("s " + _s_line(smp))
            cnt["s"] += 1
            for d in nilm.push(smp):
                lines.append("e " + _e_line(d))
                cnt["e"] += 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return cnt


def check_vectors(path: Path) -> list[str]:
    """Đọc lại file vector, chạy lại bằng nilm_ref (đúng như bản C sẽ làm), trả danh sách chỗ lệch ([] = khớp)."""
    errs: list[str] = []
    train: list = []
    n_line, r_lines = None, {}
    state: dict = {"knn": None, "dec": None, "nilm": None}
    got_d: deque = deque()
    got_e: deque = deque()

    def knn_for(no: int) -> n.Knn:
        if state["knn"] is None:
            k = n.Knn()
            k.fit(train)
            fit = " ".join(map(str, (*k.mean, *k.std, *k.weights, k.reject)))
            if fit != n_line:
                errs.append(f"dòng {no}: fit ra n {fit}, file ghi n {n_line}")
            if {lb: str(v) for lb, v in k.reject_of.items()} != r_lines:
                errs.append(f"dòng {no}: reject theo lớp {k.reject_of} khác file {r_lines}")
            state["knn"] = k
        return state["knn"]

    def flush(no: int) -> None:
        for q, what in ((got_d, "d"), (got_e, "e")):
            while q:
                errs.append(f"trước dòng {no}: thừa {what} {q.popleft()}")

    lines = path.read_text(encoding="utf-8").splitlines()
    for no, ln in enumerate(lines, 1):
        if not ln or ln.startswith("#"):
            continue
        tag, *a = ln.split()
        if tag == "c":
            if getattr(n, a[0], None) != int(a[1]):
                errs.append(f"dòng {no}: hằng số {a[0]} = {getattr(n, a[0], None)}, file ghi {a[1]}")
        elif tag == "k":
            train.append(((int(a[0]), int(a[1]), int(a[2])), a[3]))
        elif tag == "n":
            n_line = " ".join(a)
        elif tag == "r":
            r_lines[a[0]] = a[1]
        elif tag == "g":
            flush(no)
            state["dec"] = n.Decimator()
        elif tag == "f":
            smp = state["dec"].push(dict(zip(FRAME_KEYS, map(int, a))))
            if smp is not None:
                got_d.append(_s_line(smp))
        elif tag == "d":
            want, got = " ".join(a), (got_d.popleft() if got_d else "<không có>")
            if got != want:
                errs.append(f"dòng {no}: Decimator ra {got}, mong {want}")
        elif tag == "b":
            flush(no)
            state["nilm"] = n.Nilm(knn_for(no))
        elif tag == "s":
            t, p, q, h3, i = map(int, a)
            got_e.extend(_e_line(d) for d in state["nilm"].push(n.Sample(t, p, q, h3, i)))
        elif tag == "e":
            want, got = " ".join(a), (got_e.popleft() if got_e else "<không có>")
            if got != want:
                errs.append(f"dòng {no}: Nilm ra {got}, mong {want}")
        else:
            errs.append(f"dòng {no}: thẻ lạ {tag!r}")
    flush(len(lines) + 1)
    return errs


# ---------------------------------------------------------------- chạy trực tiếp qua UART
def fmt_decision(d: n.Decision) -> str:
    act = "BẬT" if d.action == "bat" else "TẮT"
    return (f"{act} {d.device or 'không xác định':14s} ΔP {d.dp / 10:+8.1f} W  ΔQ {d.dq / 10:+6.1f} var  "
            f"Δh3 {d.dh3:+4d} mA")


def serial_frames(ser, seconds: float, stats: dict, status=None):
    """Khung MeasFrame từ cổng nối tiếp trong `seconds` giây (đã bật stream). Đếm khung, khung mất, lỗi CRC vào
    stats; status(m) gọi mỗi 5 s với khung mới nhất."""
    import nilm_proto as proto
    par = proto.StreamParser()
    t0 = t_status = time.time()
    last_seq = None
    while time.time() - t0 < seconds:
        for evt in par.feed(ser.read(4096)):
            if evt[0] != "frame" or evt[1] != proto.T_MEAS:
                continue
            m = proto.unpack_meas(evt[3])
            if last_seq is not None:
                stats["lost"] += (m["seq"] - last_seq - 1) & 0xFFFF
            last_seq = m["seq"]
            stats["frames"] += 1
            stats["crc"] = par.crc_errors
            if status is not None and time.time() - t_status >= 5:
                t_status = time.time()
                status(m)
            yield m


def live(port: str, seconds: float, data_dir: Path = DEFAULT_DATA, baud: int = 115200) -> int:
    """Học từ dữ liệu 14/12, bật stream của mạch, in từng quyết định và trạng thái mỗi 5 s."""
    import serial                                       # pyserial
    k, train = fitted_knn(data_dir)
    counts: dict[str, int] = defaultdict(int)
    for _, lb in train:
        counts[lb] += 1
    print(f"học từ {len(train)} sự kiện bật: " + ", ".join(f"{a} {b}" for a, b in sorted(counts.items())))
    nilm = n.Nilm(k)
    stats = {"frames": 0, "lost": 0, "crc": 0}
    t0 = time.time()

    def status(m: dict) -> None:
        run = ", ".join(f"{a} {r.p / 10:.0f} W" for a, r in nilm.running.items()) or "không có"
        print(f"{time.time() - t0:7.1f} s  P {m['p_dW'] / 10:7.1f} W  Q {m['q_dvar'] / 10:+6.1f} var  "
              f"h3 {m['h3_mA']:3d} mA | đang chạy: {run}", flush=True)

    def show(d: n.Decision, _nilm: n.Nilm) -> None:
        print(f"{time.time() - t0:7.1f} s  {fmt_decision(d)}", flush=True)

    ser = serial.Serial(port, baud, timeout=0.05)
    try:
        time.sleep(0.2)
        ser.reset_input_buffer()
        ser.write(b"stream off\r\n")
        time.sleep(0.3)
        ser.reset_input_buffer()
        ser.write(b"stream on\r\n")
        run_frames(serial_frames(ser, seconds, stats, status), nilm, show)
    finally:
        ser.write(b"stream off\r\n")
        time.sleep(0.2)
        ser.close()
    print(f"{stats['frames']} khung, mất {stats['lost']}, lỗi CRC {stats['crc']}")
    return 0


# ---------------------------------------------------------------- nạp tập học, ghi phiên thử trên mạch, chấm điểm
def upload(link, train: list[tuple[tuple[int, int, int], str]], save: bool) -> int:
    """Nạp tập học vào mạch: "nilm clr" → mỗi mẫu "nilm add <tên> <dp> <dq> <dh3>" (dừng ở trả lời không phải OK)
    → "nilm" lấy crc= so với train_crc(train) → "nilm save" nếu save. link có command(line) -> str | None.
    Trả 0 khi CRC khớp (và lưu được nếu save), 1 nếu không."""
    want = train_crc(train)                             # ValueError ngay nếu tập học sai luật
    lines = ["nilm clr"] + [f"nilm add {lb} {x[0]} {x[1]} {x[2]}" for x, lb in train]
    for line in lines:
        r = link.command(line)
        if r is None or not r.startswith("OK "):
            print(f"{line!r} → {r!r}")
            return 1
    r = link.command("nilm")
    m = re.search(r"crc=0x([0-9A-Fa-f]+)", r or "")
    got = int(m.group(1), 16) if m else None
    if got != want:
        print(f"CRC lệch: mạch {r!r}, PC 0x{want:04X}")
        return 1
    print(f"đã nạp {len(train)} mẫu, CRC 0x{want:04X} khớp")
    if save:
        r = link.command("nilm save")
        if r is None or not r.startswith("OK "):
            print(f"'nilm save' → {r!r}")
            return 1
        print("đã xếp lệnh lưu flash; kiểm: lệnh stat (st_err không tăng) hoặc reset rồi lệnh nilm (load=OK)")
    return 0


def lcs_pairs(a: list, b: list) -> list[tuple[int, int]]:
    """Các cặp chỉ số (i, j) của một dãy con chung dài nhất giữa a và b (theo thứ tự)."""
    L = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) - 1, -1, -1):
        for j in range(len(b) - 1, -1, -1):
            L[i][j] = L[i + 1][j + 1] + 1 if a[i] == b[j] else max(L[i + 1][j], L[i][j + 1])
    out, i, j = [], 0, 0
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            out.append((i, j))
            i, j = i + 1, j + 1
        elif L[i + 1][j] >= L[i][j + 1]:
            i += 1
        else:
            j += 1
    return out


def score(expected: list[tuple[str, str]], got: list[tuple[str, str]]) -> tuple[int, int]:
    """(số bước đúng, tổng số bước): bước đúng là bước (act, thiết bị) nằm trong dãy con chung dài nhất."""
    return len(lcs_pairs(expected, got)), len(expected)


def pair_events(a: list[tuple], b: list[tuple], tol_ms: int = 1000) -> int:
    """Số cặp sự kiện (t_ms, act, device) của a và b cùng act + device, lệch ≤ tol_ms (ghép tham lam theo thời gian)."""
    used: set[int] = set()
    n_pair = 0
    for t, act, dev in a:
        for j, (t2, act2, dev2) in enumerate(b):
            if j not in used and act2 == act and dev2 == dev and abs(t2 - t) <= tol_ms:
                used.add(j)
                n_pair += 1
                break
    return n_pair


EV_COLS = ("host_s", "t_ms", "nguon", "act", "device", "dp", "dq", "dh3")


def board(port: str, seconds: float, out_dir: Path, data_dir: Path = DEFAULT_DATA, baud: int = 115200) -> int:
    """Ghi một phiên thử: bật stream; ghi out_dir/frames.csv (host_s + MEAS_KEYS, như data/raw) và out_dir/su_kien.csv
    (sự kiện của mạch, nguon=mach, và của mô hình Python học từ data_dir chạy song song, nguon=python); in từng sự
    kiện; cuối in số sự kiện mỗi bên và số cặp khớp (cùng act + thiết bị, lệch ≤ 1000 ms theo t_ms của mạch)."""
    import serial                                       # pyserial
    k, _ = fitted_knn(data_dir)
    nilm = n.Nilm(k)
    out_dir.mkdir(parents=True, exist_ok=True)
    events: list[list] = []
    stats = {"frames": 0, "lost": 0, "crc": 0}
    t0 = time.time()

    def add(src: str, t_ms: int, act: str, device: str | None, dp: int, dq: int, dh3: int) -> None:
        host = time.time() - t0
        events.append([f"{host:.3f}", t_ms, src, act, device or "-", dp, dq, dh3])
        print(f"{host:7.1f} s  {'MẠCH  ' if src == 'mach' else 'PYTHON'} {'BẬT' if act == 'bat' else 'TẮT'} "
              f"{device or 'không xác định':14s} ΔP {dp / 10:+8.1f} W  ΔQ {dq / 10:+6.1f} var  Δh3 {dh3:+4d} mA",
              flush=True)

    ser = serial.Serial(port, baud, timeout=0.05)
    fh = open(out_dir / "frames.csv", "w", newline="", encoding="utf-8")
    w = csv.writer(fh)
    w.writerow(("host_s",) + proto.MEAS_KEYS)

    def frames():
        par = proto.StreamParser()
        last = None
        end = time.time() + seconds
        while time.time() < end:
            for evt in par.feed(ser.read(4096)):
                if evt[0] != "frame":
                    continue
                if evt[1] == proto.T_NILM_EV:
                    e = proto.unpack_nilm_ev(evt[3])
                    add("mach", e["t_ms"], "bat" if e["act"] == 1 else "tat", e["name"] or None,
                        e["dp_dW"], e["dq_dvar"], e["dh3_mA"])
                elif evt[1] == proto.T_MEAS:
                    m = proto.unpack_meas(evt[3])
                    if last is not None:
                        stats["lost"] += (m["seq"] - last - 1) & 0xFFFF
                    last = m["seq"]
                    stats["frames"] += 1
                    w.writerow([f"{time.time() - t0:.3f}"] + [m[c] for c in proto.MEAS_KEYS])
                    yield m
            stats["crc"] = par.crc_errors

    try:
        time.sleep(0.2)
        ser.reset_input_buffer()
        ser.write(b"stream off\r\n")
        time.sleep(0.3)
        ser.reset_input_buffer()
        ser.write(b"stream on\r\n")
        run_frames(frames(), nilm, lambda d, _n: add("python", d.t_ms, d.action, d.device, d.dp, d.dq, d.dh3))
    finally:
        ser.write(b"stream off\r\n")
        time.sleep(0.2)
        ser.close()
        fh.close()
    with open(out_dir / "su_kien.csv", "w", newline="", encoding="utf-8") as f2:
        w2 = csv.writer(f2)
        w2.writerow(EV_COLS)
        w2.writerows(events)
    mach = [(e[1], e[3], e[4]) for e in events if e[2] == "mach"]
    py = [(e[1], e[3], e[4]) for e in events if e[2] == "python"]
    print(f"{stats['frames']} khung, mất {stats['lost']}, lỗi CRC {stats['crc']}; sự kiện: mạch {len(mach)}, "
          f"Python {len(py)}, khớp {pair_events(mach, py)}; ghi {out_dir / 'frames.csv'}, {out_dir / 'su_kien.csv'}")
    return 0


def load_script(path: Path) -> list[tuple[str, str]]:
    """Kịch bản thử: mỗi dòng "bat <tên>" / "tat <tên>"; "#" là chú thích, dòng trống bỏ qua."""
    out = []
    for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) != 2 or parts[0] not in ("bat", "tat"):
            raise ValueError(f"{path}:{no}: cần 'bat <tên>' hoặc 'tat <tên>', gặp {line!r}")
        out.append((parts[0], parts[1]))
    return out


def score_files(script: Path, events_csv: Path) -> int:
    """In điểm của su_kien.csv (chỉ nguon == mach) so với kịch bản."""
    exp = load_script(script)
    with open(events_csv, newline="", encoding="utf-8") as fh:
        got = [(r["act"], r["device"]) for r in csv.DictReader(fh) if r["nguon"] == "mach"]
    pairs = lcs_pairs(exp, got)
    ok, total = len(pairs), len(exp)
    hit = {i for i, _ in pairs}
    print(f"đúng {ok}/{total} ({100.0 * ok / total if total else 0.0:.1f} %), sự kiện thừa {len(got) - ok}")
    for i, (act, dev) in enumerate(exp):
        if i not in hit:
            print(f"  sót bước {i + 1}: {act} {dev}")
    return 0


def main(argv: list[str]) -> int:
    for st in (sys.stdout, sys.stderr):                 # cửa sổ Windows mặc định cp1252
        try:
            st.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Đánh giá, sinh vector, chạy trực tiếp cho nilm_ref.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("eval")
    p.add_argument("data_dir", type=Path)
    p = sub.add_parser("vectors")
    p.add_argument("data_dir", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--files", help="các file cách nhau bằng dấu phẩy (mặc định: mọi file có nhãn)")
    p = sub.add_parser("live")
    p.add_argument("--port", required=True)
    p.add_argument("--seconds", type=float, default=30.0)
    p.add_argument("--data", type=Path, default=DEFAULT_DATA)
    p = sub.add_parser("upload")
    p.add_argument("--port", required=True)
    p.add_argument("--data", type=Path, default=DEFAULT_DATA)
    p.add_argument("--save", action="store_true", help="ghi tập học vào flash của mạch (trang 62)")
    p = sub.add_parser("board")
    p.add_argument("--port", required=True)
    p.add_argument("--seconds", type=float, default=600.0)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--data", type=Path, default=DEFAULT_DATA)
    p = sub.add_parser("score")
    p.add_argument("script", type=Path)
    p.add_argument("events", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "eval":
        print(format_report(evaluate(a.data_dir)))
        return 0
    if a.cmd == "vectors":
        cnt = write_vectors(a.data_dir, a.out, a.files.split(",") if a.files else None)
        errs = check_vectors(a.out)
        print(f"{a.out}: " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f"; tự kiểm: {len(errs)} lệch")
        for e in errs[:20]:
            print("  " + e)
        return 1 if errs else 0
    if a.cmd == "upload":
        import serial                                   # pyserial
        from nilm_uart import Link
        _, train = fitted_knn(a.data)
        ser = serial.Serial(a.port, 115200, timeout=0.05)
        try:
            link = Link(ser)
            link.command("stream off")
            link.drain(0.3)
            return upload(link, train, a.save)
        finally:
            ser.close()
    if a.cmd == "board":
        return board(a.port, a.seconds, a.out, a.data)
    if a.cmd == "score":
        return score_files(a.script, a.events)
    return live(a.port, a.seconds, a.data)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
