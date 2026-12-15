"""Thử phần logic của nilm_uart (Link, replay, fuzz) với một mạch giả chạy dsp_ref — không cần cổng COM."""
import datetime
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import dsp_ref as d  # noqa: E402
import nilm_proto as p  # noqa: E402
import nilm_uart as u  # noqa: E402


class FakeDevice:
    """Giả firmware: trả lời "ver", "cal", xử lý REPLAY_IN bằng dsp_ref. corrupt=True làm sai 1 trường."""

    def __init__(self, corrupt=False):
        self.out = bytearray()
        self.parser = p.StreamParser()
        self.cal = d.Calib()
        self.state = d.FrameState()
        self.corrupt = corrupt
        self.timeout = 0.01
        self.last_write = 0.0

    @property
    def in_waiting(self):
        return len(self.out)

    def read(self, n=1):
        b = bytes(self.out[:n])
        del self.out[:n]
        return b

    def write(self, data):
        now = time.monotonic()
        if now - self.last_write > 0.05:            # như firmware: bỏ khung dở dang sau COMM_RX_TIMEOUT_MS
            self.parser.reset()
        self.last_write = now
        for ev in self.parser.feed(data):
            if ev[0] == "text":
                self.line(ev[1].strip())
            elif ev[1] == p.T_REPLAY_IN:
                self.replay(ev[2], ev[3])
        return len(data)

    def line(self, s):
        if not s:
            return
        if s == "ver":
            self.out += b"OK ver 1.0.0 fake\r\n"
        elif s == "cal":
            c = self.cal
            self.out += f"OK cal kv={c.kv_uV} ki={c.ki_uA} k={c.phase_k_q14} default=1 load=EMPTY seq=0\r\n".encode()
        else:
            self.out += b"ERR 1 PARAM\r\n"

    def replay(self, seq, payload):
        if seq == 0:
            self.state = d.FrameState()
        o = d.frame_process(self.state, p.unpack_capture(payload), self.cal.phase_k_q14)
        m = d.calib_apply(o, self.cal)
        m.update(t_ms=seq * 20, seq=seq, src=0)
        if self.corrupt and seq == 2:
            m["p_dW"] += 1
        self.out += p.make_frame(p.T_REPLAY_OUT, p.pack_replay_out(o, m), seq)


class TestLink(unittest.TestCase):
    def test_command_reply(self):
        link = u.Link(FakeDevice())
        self.assertEqual(link.command("ver", timeout=0.5), "OK ver 1.0.0 fake")
        self.assertEqual(link.command("xyz", timeout=0.5), "ERR 1 PARAM")

    def test_read_calib(self):
        c = u.read_calib(u.Link(FakeDevice()))
        self.assertEqual((c.kv_uV, c.ki_uA, c.phase_k_q14), (257813, 8952, 27264))

    def test_replay_all_cases_match(self):
        n, bad, _ = u.replay_cases(u.Link(FakeDevice()), d.vector_cases()[:3])
        self.assertGreater(n, 20)
        self.assertEqual(bad, 0)

    def test_replay_detects_mismatch(self):
        n, bad, detail = u.replay_cases(u.Link(FakeDevice(corrupt=True)), d.vector_cases()[:1])
        self.assertEqual(bad, 1)
        self.assertIn("p_dW", detail[0])

    def test_fuzz_then_ver_ok(self):
        ok, sent = u.fuzz(u.Link(FakeDevice()), rounds=20, seed=1)
        self.assertTrue(ok)
        self.assertGreater(sent, 0)


class ScriptLink:
    """Link giả cho set_time: ghi các dòng đã gửi, trả lời dựng sẵn theo dòng lệnh."""

    def __init__(self, replies):
        self.replies = replies
        self.sent = []

    def command(self, line, timeout=1.0):
        self.sent.append(line)
        return self.replies.get(line)


class TestSetTime(unittest.TestCase):
    def test_set_time_sends_pc_clock_and_checks_readback(self):
        link = ScriptLink({"time 2026-12-15 08:30:05": "OK time set",
                           "time": "OK time 2026-12-15 08:30:07 rtc=RUN"})
        sleeps = []
        now = datetime.datetime(2026, 12, 15, 8, 30, 5)
        ok, reply = u.set_time(link, now, sleep=sleeps.append)
        self.assertTrue(ok)
        self.assertIn("08:30:07", reply)
        self.assertEqual(link.sent, ["time 2026-12-15 08:30:05", "time"])
        self.assertEqual(sleeps, [1.5])

    def test_set_time_stops_on_err(self):
        link = ScriptLink({"time 2026-12-15 08:30:05": "ERR 9 STATE"})
        sleeps = []
        ok, reply = u.set_time(link, datetime.datetime(2026, 12, 15, 8, 30, 5), sleep=sleeps.append)
        self.assertEqual((ok, reply), (False, "ERR 9 STATE"))
        self.assertEqual(len(link.sent), 1)
        self.assertEqual(sleeps, [])


if __name__ == "__main__":
    unittest.main()
