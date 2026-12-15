"""nilm_uart — Công cụ PC nói chuyện với firmware NILM qua UART (USB-UART nối PA9/PA10).

Lệnh con:
  ports                      liệt kê cổng COM
  cmd "<lệnh>" [...]         gửi từng dòng lệnh, in dòng trả lời (vd: cmd ver stat "cal")
  stream [--seconds N]       bật luồng MeasFrame, in/ghi CSV, đếm khung mất
  capture [--csv F] [--png F] chụp 8 khung mẫu thô (lệnh "cap"), ghi CSV, vẽ dạng sóng (thay oscilloscope)
  replay [--case TÊN]        gửi các khung thử của dsp_ref.py, so từng bit kết quả của mạch với Python
  fuzz [--rounds N]          gửi rác (byte ngẫu nhiên, dòng dài, khung hỏng), rồi kiểm "ver" vẫn trả lời
  time                       đặt giờ mạch theo đồng hồ PC, đọc lại; mã thoát 0 nếu lệch ≤ 2 s, 1 nếu sai

Ví dụ: py -3.11 -I python/nilm_uart.py -p COM5 cmd ver "stat stk"
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime
import random
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dsp_ref  # noqa: E402
import nilm_proto as proto  # noqa: E402

RX_IDLE_RESET_S = 0.1     # > COMM_RX_TIMEOUT_MS (50 ms): mạch đã bỏ khung dở dang
CAPTURE_FRAMES = 8


class Link:
    """Bọc một cổng nối tiếp (hoặc đối tượng giả có read/write/in_waiting) thành luồng sự kiện."""

    def __init__(self, ser) -> None:
        self.ser = ser
        self.parser = proto.StreamParser()
        self.events: collections.deque = collections.deque()

    def write(self, data: bytes) -> None:
        self.ser.write(data)

    def send_frame(self, type_: int, payload: bytes, seq: int) -> None:
        self.write(proto.make_frame(type_, payload, seq))

    def next_event(self, timeout: float):
        end = time.monotonic() + timeout
        while not self.events:
            n = self.ser.in_waiting
            data = self.ser.read(n if n else 1)
            if data:
                self.events.extend(self.parser.feed(data))
            elif time.monotonic() >= end:
                return None
        return self.events.popleft()

    def wait_for(self, pred, timeout: float):
        """Sự kiện đầu tiên thỏa pred trong hạn timeout (bỏ các sự kiện khác), hoặc None."""
        end = time.monotonic() + timeout
        while True:
            left = end - time.monotonic()
            if left <= 0:
                return None
            ev = self.next_event(left)
            if ev is None:
                return None
            if pred(ev):
                return ev

    def drain(self, seconds: float) -> int:
        """Đọc bỏ mọi thứ trong seconds giây; trả số sự kiện đã bỏ."""
        n = 0
        while self.next_event(seconds) is not None:
            n += 1
        return n

    def command(self, line: str, timeout: float = 1.0) -> str | None:
        """Gửi 1 dòng lệnh, trả dòng "OK …"/"ERR …" đầu tiên, hoặc None nếu quá hạn."""
        self.write((line + "\r\n").encode("ascii"))
        ev = self.wait_for(lambda e: e[0] == "text" and (e[1].startswith("OK ") or e[1].startswith("ERR ")),
                           timeout)
        return ev[1] if ev else None


def read_calib(link: Link) -> dsp_ref.Calib:
    """Đọc hiệu chuẩn đang dùng trên mạch (lệnh "cal")."""
    r = link.command("cal")
    m = re.search(r"kv=(-?\d+) ki=(-?\d+) k=(-?\d+)", r or "")
    if not m:
        raise RuntimeError(f'không đọc được hiệu chuẩn, mạch trả: {r!r}')
    return dsp_ref.Calib(kv_uV=int(m.group(1)), ki_uA=int(m.group(2)), phase_k_q14=int(m.group(3)))


def replay_cases(link: Link, cases, calib: dsp_ref.Calib | None = None, timeout: float = 1.0):
    """Gửi từng khung của các ca (tên, _, khung) và so kết quả mạch với dsp_ref theo hiệu chuẩn của mạch.

    Trả (số khung, số khung lệch, danh sách mô tả lệch)."""
    if calib is None:
        calib = read_calib(link)
    n = bad = 0
    detail = []
    for name, _case_calib, frames in cases:
        st = dsp_ref.FrameState()
        for seq, fr in enumerate(frames):
            link.send_frame(proto.T_REPLAY_IN, proto.pack_replay_in(fr), seq)
            ref_o = dsp_ref.frame_process(st, fr, calib.phase_k_q14)
            ref_m = dsp_ref.calib_apply(ref_o, calib)
            ref_m.update(t_ms=seq * 20, seq=seq, src=dsp_ref.MEAS_SRC_ADC)
            n += 1
            ev = link.wait_for(lambda e, s=seq: e[0] == "frame" and e[1] == proto.T_REPLAY_OUT and e[2] == s,
                               timeout)
            if ev is None:
                bad += 1
                detail.append(f"{name}#{seq}: không có trả lời")
                continue
            dev_o, dev_m = proto.unpack_replay_out(ev[3])
            diffs = []
            for k in proto.REPLAY_OUT_KEYS + ("clipped", "settled"):
                want = int(getattr(ref_o, k))
                if dev_o[k] != want:
                    diffs.append(f"{k} mạch={dev_o[k]} py={want}")
            for k in proto.MEAS_KEYS:
                if dev_m[k] != ref_m[k]:
                    diffs.append(f"{k} mạch={dev_m[k]} py={ref_m[k]}")
            if diffs:
                bad += 1
                detail.append(f"{name}#{seq}: " + ", ".join(diffs))
    return n, bad, detail


def fuzz(link: Link, rounds: int = 200, seed: int | None = None):
    """Gửi rác nhiều kiểu rồi kiểm mạch vẫn trả lời "ver". Trả (đạt?, số byte rác đã gửi).

    Rác không chứa CR/LF ngoài các dòng mở đầu bằng "~", nên không thể vô tình thành lệnh thật (reset, test…)."""
    rnd = random.Random(seed)
    sent = 0
    link.write(b"~")
    for _ in range(rounds):
        kind = rnd.randrange(6)
        if kind == 0:                                  # byte ngẫu nhiên, không có CR/LF
            data = bytes(b for b in rnd.randbytes(rnd.randrange(1, 80)) if b not in (0x0A, 0x0D))
        elif kind == 1:                                # dòng rác, có dòng dài hơn 64 ký tự
            data = ("~" + "".join(chr(rnd.randrange(0x20, 0x7F)) for _ in range(rnd.randrange(0, 120)))
                    + "\r\n").encode("ascii")
        elif kind == 2:                                # len > 256
            data = bytes([0xA5, 0x5A, rnd.randrange(256), 0x01, rnd.randrange(1, 256)])
        elif kind == 3:                                # khung đứt giữa chừng
            data = proto.make_frame(proto.T_REPLAY_IN, rnd.randbytes(256), 0)[:rnd.randrange(3, 200)]
        elif kind == 4:                                # sai CRC
            f = bytearray(proto.make_frame(rnd.randrange(1, 5), rnd.randbytes(rnd.randrange(0, 40)), 1))
            f[-1] ^= 0x5A
            data = bytes(f)
        else:                                          # đúng CRC nhưng kiểu lạ / REPLAY_IN sai độ dài
            data = proto.make_frame(rnd.choice([0, 3, 9, 255]), rnd.randbytes(rnd.randrange(0, 40)), 2)
        link.write(data)
        sent += len(data)
    time.sleep(RX_IDLE_RESET_S)
    link.write(b"~\r\n")
    link.drain(0.3)
    r = link.command("ver", timeout=1.0)
    return (r is not None and r.startswith("OK ver")), sent


def set_time(link, now: datetime.datetime, wait_s: float = 1.5, sleep=time.sleep) -> tuple[bool, str]:
    """Đặt giờ mạch = now (chính xác tới giây), chờ wait_s rồi đọc lại; đúng khi lệch ≤ 2 s so với now + wait_s.
    Trả (đúng, dòng trả lời cuối); mạch không nhận lệnh đặt thì trả (False, trả lời) ngay, không chờ."""
    r = link.command("time " + now.strftime("%Y-%m-%d %H:%M:%S")) or "(không trả lời)"
    if not r.startswith("OK time set"):
        return False, r
    sleep(wait_s)
    r = link.command("time") or "(không trả lời)"
    m = re.search(r"OK time (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) ", r)
    if not m:
        return False, r
    got = datetime.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")
    want = now + datetime.timedelta(seconds=wait_s)
    return abs((got - want).total_seconds()) <= 2.0, r


# ---------------------------------------------------------------- lệnh con (cần cổng thật)

def open_port(port: str, baud: int):
    import serial                                       # pyserial; chỉ cần khi nói chuyện với mạch thật
    return serial.Serial(port, baud, timeout=0.05)


def do_ports(_a) -> int:
    from serial.tools import list_ports
    for p in list_ports.comports():
        print(f"{p.device:8s} {p.description}")
    return 0


def do_cmd(a, link: Link) -> int:
    rc = 0
    for line in a.lines:
        r = link.command(line, timeout=a.timeout)
        print(r if r is not None else f"(không trả lời: {line})")
        rc |= 0 if (r or "").startswith("OK ") else 1
    return rc


def do_time(_a, link: Link) -> int:
    ok, r = set_time(link, datetime.datetime.now().replace(microsecond=0))
    print(r)
    return 0 if ok else 1


def do_stream(a, link: Link) -> int:
    if not (link.command("stream on") or "").startswith("OK "):
        print("mạch không nhận lệnh stream on")
        return 1
    rows, lost, last = [], 0, None
    end = time.monotonic() + a.seconds
    try:
        while time.monotonic() < end:
            ev = link.wait_for(lambda e: e[0] == "frame" and e[1] == proto.T_MEAS, end - time.monotonic())
            if ev is None:
                break
            m = proto.unpack_meas(ev[3])
            if last is not None:
                lost += (m["seq"] - last - 1) & 0xFFFF
            last = m["seq"]
            rows.append(m)
            if not a.quiet:
                print(f'{m["seq"]:5d} V={m["v_mV"] / 1000:7.2f} I={m["i_mA"] / 1000:6.3f} P={m["p_dW"] / 10:8.1f} '
                      f'Q={m["q_dvar"] / 10:8.1f} PF={m["pf_x1000"] / 1000:.3f} f={m["f_cHz"] / 100:.2f} '
                      f'fl={m["flags"]:#04x}')
    finally:
        link.command("stream off")
    if a.csv and rows:
        with open(a.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=proto.MEAS_KEYS)
            w.writeheader()
            w.writerows(rows)
    print(f"{len(rows)} khung, mất {lost} (theo seq), crc lỗi {link.parser.crc_errors}")
    return 0 if rows and lost == 0 else 1


def do_capture(a, link: Link) -> int:
    r = link.command("cap")
    if not (r or "").startswith("OK "):
        print(f"mạch trả: {r}")
        return 1
    parts = {}
    end = time.monotonic() + a.timeout
    while len(parts) < CAPTURE_FRAMES and time.monotonic() < end:
        ev = link.wait_for(lambda e: e[0] == "frame" and e[1] == proto.T_CAPTURE, end - time.monotonic())
        if ev is None:
            break
        parts[ev[2]] = proto.unpack_capture(ev[3])
    if len(parts) < CAPTURE_FRAMES:
        print(f"chỉ nhận {len(parts)}/{CAPTURE_FRAMES} khung CAPTURE")
        return 1
    pairs = [w for k in sorted(parts) for w in parts[k]]
    v = [w & 0x0FFF for w in pairs]
    i = [(w >> 16) & 0x0FFF for w in pairs]
    with open(a.csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["n", "v_raw", "i_raw"])
        w.writerows(zip(range(len(v)), v, i))
    print(f"{len(v)} mẫu → {a.csv}; V {min(v)}..{max(v)}, I {min(i)}..{max(i)} LSB")
    if a.png:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        t = [k / dsp_ref.MEAS_FS_HZ * 1000 for k in range(len(v))]
        fig, ax = plt.subplots(2, 1, sharex=True, figsize=(9, 5))
        ax[0].plot(t, v)
        ax[0].set_ylabel("ADC áp (LSB)")
        ax[1].plot(t, i, color="tab:orange")
        ax[1].set_ylabel("ADC dòng (LSB)")
        ax[1].set_xlabel("t (ms)")
        fig.tight_layout()
        fig.savefig(a.png, dpi=110)
        print(f"hình → {a.png}")
    return 0


def do_replay(a, link: Link) -> int:
    cases = [c for c in dsp_ref.vector_cases() if a.case in (None, c[0])]
    if not cases:
        print(f"không có ca {a.case}; có: {', '.join(c[0] for c in dsp_ref.vector_cases())}")
        return 1
    n, bad, detail = replay_cases(link, cases)
    for line in detail[:20]:
        print(line)
    print(f"replay: {n} khung, {bad} khung lệch")
    return 0 if bad == 0 else 1


def do_fuzz(a, link: Link) -> int:
    ok, sent = fuzz(link, a.rounds, a.seed)
    print(f"fuzz: {sent} byte rác; sau đó 'ver' {'vẫn trả lời' if ok else 'KHÔNG trả lời'}")
    st = link.command("stat")
    if st:
        print(st)
    return 0 if ok else 1


def main(argv=None) -> int:
    for st in (sys.stdout, sys.stderr):                # cửa sổ Windows mặc định cp1252
        try:
            st.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("-p", "--port", help="cổng COM, vd COM5")
    ap.add_argument("-b", "--baud", type=int, default=115200)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ports")
    p = sub.add_parser("cmd")
    p.add_argument("lines", nargs="+")
    p.add_argument("--timeout", type=float, default=1.0)
    p = sub.add_parser("stream")
    p.add_argument("--seconds", type=float, default=5.0)
    p.add_argument("--csv")
    p.add_argument("--quiet", action="store_true")
    p = sub.add_parser("capture")
    p.add_argument("--csv", default="capture.csv")
    p.add_argument("--png")
    p.add_argument("--timeout", type=float, default=3.0)
    p = sub.add_parser("replay")
    p.add_argument("--case")
    p = sub.add_parser("fuzz")
    p.add_argument("--rounds", type=int, default=200)
    p.add_argument("--seed", type=int)
    sub.add_parser("time")
    a = ap.parse_args(argv)
    if a.cmd == "ports":
        return do_ports(a)
    if not a.port:
        ap.error("cần -p COMx (xem lệnh 'ports')")
    ser = open_port(a.port, a.baud)
    try:
        link = Link(ser)
        link.drain(0.1)
        return {"cmd": do_cmd, "stream": do_stream, "capture": do_capture, "replay": do_replay,
                "fuzz": do_fuzz, "time": do_time}[a.cmd](a, link)
    finally:
        ser.close()


if __name__ == "__main__":
    sys.exit(main())
