"""Thử nilm_proto: CRC, đóng khung, bộ tách luồng trộn text + khung nhị phân, mở payload."""
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import nilm_proto as np_  # noqa: E402


class TestCrc(unittest.TestCase):
    def test_check_value_matches_c(self):
        self.assertEqual(np_.crc16_modbus(b"123456789"), 0x4B37)   # cùng giá trị test_common.c

    def test_empty_is_init(self):
        self.assertEqual(np_.crc16_modbus(b""), 0xFFFF)


class TestFrame(unittest.TestCase):
    def test_make_frame_layout(self):
        f = np_.make_frame(np_.T_REPLAY_IN, b"\x01\x02", 0x0304)
        self.assertEqual(f[:7], bytes([0xA5, 0x5A, 3, 2, 0, 4, 3]))
        crc = np_.crc16_modbus(f[2:9])
        self.assertEqual(f[9:], struct.pack("<H", crc))

    def test_payload_too_long_rejected(self):
        with self.assertRaises(ValueError):
            np_.make_frame(np_.T_MEAS, bytes(257), 0)


class TestParser(unittest.TestCase):
    def mixed(self):
        payload = bytes([0xA5, 0x5A, 0x0A, 0x0D]) + bytes(range(28))   # có A5 5A và \n \r trong payload
        return (b"OK ver 1.0.0\r\n" + np_.make_frame(np_.T_MEAS, payload, 7) + b"ERR 1 PARAM\r\n"
                + np_.make_frame(np_.T_CAPTURE, b"", 8)), payload

    def expected(self, payload):
        return [("text", "OK ver 1.0.0"), ("frame", np_.T_MEAS, 7, payload), ("text", "ERR 1 PARAM"),
                ("frame", np_.T_CAPTURE, 8, b"")]

    def test_whole_stream(self):
        data, payload = self.mixed()
        self.assertEqual(np_.StreamParser().feed(data), self.expected(payload))

    def test_every_split_point(self):
        data, payload = self.mixed()
        for cut in range(len(data) + 1):
            p = np_.StreamParser()
            ev = p.feed(data[:cut]) + p.feed(data[cut:])
            self.assertEqual(ev, self.expected(payload), f"cắt ở {cut}")

    def test_byte_by_byte(self):
        data, payload = self.mixed()
        p = np_.StreamParser()
        ev = []
        for b in data:
            ev += p.feed(bytes([b]))
        self.assertEqual(ev, self.expected(payload))

    def test_bad_crc_counted_then_resync(self):
        good = np_.make_frame(np_.T_MEAS, bytes(32), 1)
        bad = bytearray(good)
        bad[10] ^= 0xFF
        p = np_.StreamParser()
        ev = p.feed(bytes(bad) + b"OK x\r\n" + good)
        self.assertEqual(p.crc_errors, 1)
        self.assertEqual(ev, [("text", "OK x"), ("frame", np_.T_MEAS, 1, bytes(32))])

    def test_len_too_big_counted(self):
        p = np_.StreamParser()
        ev = p.feed(bytes([0xA5, 0x5A, 1, 0x01, 0x02]) + b"OK y\n")
        self.assertEqual(p.len_errors, 1)
        self.assertEqual(ev, [("text", "OK y")])

    def test_a5_a5_resync(self):
        f = np_.make_frame(np_.T_MEAS, b"\x00" * 32, 3)
        ev = np_.StreamParser().feed(b"\xA5" + f)
        self.assertEqual(ev, [("frame", np_.T_MEAS, 3, b"\x00" * 32)])


class TestUnpack(unittest.TestCase):
    def test_unpack_nilm_ev(self):
        # bố cục proto_nilm_ev_t của bản C (32 B): t_ms u32 | act u8 | flags u8 | n_run u8 | rsv u8 | 3 × i32 | tên 12 B
        raw = struct.pack("<IBBBBiii12s", 123456, 1, 3, 2, 0, -14000, 25, -310, b"ban_ui")
        self.assertEqual(len(raw), 32)
        self.assertEqual(struct.calcsize(np_.NILM_EV_FMT), 32)
        self.assertEqual(np_.T_NILM_EV, 5)
        d = np_.unpack_nilm_ev(raw)
        self.assertEqual(d, {"t_ms": 123456, "act": 1, "flags": 3, "n_run": 2, "dp_dW": -14000, "dq_dvar": 25,
                             "dh3_mA": -310, "name": "ban_ui"})
        self.assertEqual(np_.unpack_nilm_ev(raw[:28] + bytes(4))["name"], "ban_ui")
        self.assertEqual(np_.unpack_nilm_ev(raw[:20] + bytes(12))["name"], "")

    def test_unpack_meas(self):
        raw = struct.pack("<IiiiiHHHHHBB", 1000, 230000, 5000, 9200, -6900, 800, 5000, 12, 3, 42, 0, 1)
        m = np_.unpack_meas(raw)
        self.assertEqual(m["t_ms"], 1000)
        self.assertEqual(m["q_dvar"], -6900)
        self.assertEqual(m["seq"], 42)
        self.assertEqual(m["flags"], 1)
        with self.assertRaises(ValueError):
            np_.unpack_meas(raw[:31])

    def test_unpack_replay_out_offsets_match_c(self):
        b = bytearray(84)                      # vị trí giống test dsp_pack_replay_offsets (C)
        b[0:4] = struct.pack("<I", 0x11223344)
        b[8:16] = struct.pack("<q", 0x0102030405060708)
        b[16:24] = struct.pack("<q", -2)
        b[32:34] = struct.pack("<H", 0xABCD)
        b[46:50] = struct.pack("<i", -3)
        b[50] = 0x03
        b[52:56] = struct.pack("<I", 0xA1A2A3A4)
        b[80:82] = struct.pack("<H", 0x1234)
        b[83] = 0x05
        out, m = np_.unpack_replay_out(bytes(b))
        self.assertEqual(out["v_rms_q4"], 0x11223344)
        self.assertEqual(out["p_q8"], 0x0102030405060708)
        self.assertEqual(out["q_q8"], -2)
        self.assertEqual(out["f_cHz"], 0xABCD)
        self.assertEqual(out["off_i_q4"], -3)
        self.assertEqual((out["clipped"], out["settled"]), (1, 1))
        self.assertEqual(m["t_ms"], 0xA1A2A3A4)
        self.assertEqual(m["seq"], 0x1234)
        self.assertEqual(m["flags"], 5)

    def test_replay_in_and_capture_roundtrip(self):
        pairs = [(k * 37) & 0xFFF | (((k * 91) & 0xFFF) << 16) for k in range(64)]
        pl = np_.pack_replay_in(pairs)
        self.assertEqual(len(pl), 256)
        self.assertEqual(struct.unpack("<HH", pl[4:8]), (pairs[1] & 0xFFFF, pairs[1] >> 16))
        self.assertEqual(np_.unpack_capture(pl), pairs)


if __name__ == "__main__":
    unittest.main()
