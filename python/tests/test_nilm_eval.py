"""nilm_eval.py: nhãn dữ liệu thật, đánh giá, vector cho C."""
import sys
import unittest
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "python"))

import nilm_eval as ev  # noqa: E402

DATA = ROOT / "data" / "raw" / "2026-12-14"
DEVICES = {"am_dun", "ban_ui", "quat_so3", "quat_so1", "sac_laptop"}
STARTS_RUNNING = {"p5_ket_hop.csv", "p6_quat_so3_kiemlai.csv", "p7_quat_chu_ky_dai.csv", "p8_banui_treo.csv"}


class TestLabels(unittest.TestCase):
    def test_labels_alternate(self):
        labels = ev.load_labels(DATA / "nhan.csv")
        self.assertGreater(len(labels), 0)
        seq = defaultdict(list)
        for lb in sorted(labels, key=lambda x: (x.file, x.t_ms)):
            self.assertIn(lb.device, DEVICES)
            self.assertIn(lb.action, ("bat", "tat"))
            self.assertTrue((DATA / lb.file).exists(), lb.file)
            seq[(lb.file, lb.device)].append(lb.action)
        for (f, d), acts in seq.items():
            want = "tat" if (f in STARTS_RUNNING and acts[0] == "tat") else "bat"
            self.assertEqual(acts[0], want, (f, d))
            for a, b in zip(acts, acts[1:]):
                self.assertNotEqual(a, b, (f, d, acts))
        n_iron_on = sum(1 for lb in labels if lb.device == "ban_ui" and lb.action == "bat")
        self.assertGreaterEqual(n_iron_on, 5)


def write_csv(path, rows):
    cols = "host_s,t_ms,v_mV,i_mA,p_dW,q_dvar,pf_x1000,f_cHz,h3_mA,h5_mA,seq,src,flags"
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(cols + "\n")
        for seq, p in rows:
            fh.write(f"{seq * 0.02:.3f},{seq * 20},220000,{p // 22},{p},0,1000,5000,0,0,{seq & 0xFFFF},0,1\n")


class TestEval(unittest.TestCase):
    def test_run_file_counts_lost_frames(self):
        import tempfile
        import nilm_ref as n
        rows = [(s, 0) for s in range(0, 300)] + [(s, 10000) for s in range(300, 900) if s % 37 != 0]
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "x.csv"
            write_csv(f, rows)
            k = n.Knn()
            k.fit([((10000, 0, 0), "am_dun"), ((9900, 0, 0), "am_dun"), ((300, 200, 5), "quat_so3"),
                   ((310, 210, 5), "quat_so3")])
            dec = ev.run_file(f, n.Nilm(k))
        self.assertEqual([(x.action, x.device) for x in dec], [("bat", "am_dun")])
        self.assertLessEqual(abs(dec[0].t_ms - 6000), 300)

    def test_evaluate_synthetic_dir(self):
        import tempfile
        # (P dW, Q dvar, h3 mA) cho từng khung; mỗi file: ấm 3 lần, quạt 3 lần, cuối file quạt "chạy sẵn" tắt
        kettle, fan = (13850, 10, 200), (330, 207, 5)

        def make(path, offset):
            rows, labels, seq = [], [], 0
            plan = [(None, 10)]
            for _ in range(3):
                plan += [(kettle, 10), (None, 10), (fan, 10), (None, 10)]
            for load, sec in plan:
                if load is not None:
                    dev = "am_dun" if load is kettle else "quat_so3"
                    labels.append((seq * 0.02, dev, "bat"))
                    labels.append(((seq + sec * 50) * 0.02, dev, "tat"))
                for _ in range(sec * 50):
                    p, q, h3 = (18 + load[0], 30 + load[1], 4 + load[2]) if load else (18, 30, 4)
                    rows.append((seq, p + (seq * 7 + offset) % 5, q, h3))
                    seq += 1
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write("host_s,t_ms,v_mV,i_mA,p_dW,q_dvar,pf_x1000,f_cHz,h3_mA,h5_mA,seq,src,flags\n")
                for sq, p, q, h3 in rows:
                    fh.write(f"{sq * 0.02:.3f},{1000 + sq * 20},220000,{p // 22},{p},{q},900,5000,{h3},0,{sq},0,1\n")
            return labels

        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            out = ["file,t_s,thiet_bi,hanh_dong"]
            for name, off in (("a.csv", 0), ("b.csv", 3)):
                out += [f"{name},{t:.1f},{dev},{act}" for t, dev, act in make(d / name, off)]
            (d / "nhan.csv").write_text("\n".join(out) + "\n", encoding="utf-8")
            r = ev.evaluate(d)
        self.assertEqual((r.n_labels, r.n_detected, r.n_false), (24, 24, 0))
        self.assertEqual(r.acc_on, 1.0)
        self.assertEqual(r.acc_e2e, 1.0)
        self.assertEqual(r.per_device["am_dun"], (12, 12))

    def test_eval_real_data_meets_milestone(self):
        r = ev.evaluate(DATA)
        print("\n" + ev.format_report(r))
        self.assertGreaterEqual(r.acc_on, 0.80)
        self.assertGreaterEqual(r.n_detected / r.n_labels, 0.95)
        self.assertLessEqual(r.n_false, 3)


class TestVectors(unittest.TestCase):
    """Vector cho bản C (App/nilm): ghi, đọc lại, chạy lại phải khớp từng dòng."""

    def test_vectors_roundtrip(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "v.txt"
            stats = ev.write_vectors(DATA, out, files=["p6_quat_so3_kiemlai.csv"])
            self.assertEqual(ev.check_vectors(out), [])
            text = out.read_text(encoding="utf-8")
        self.assertGreater(stats["d"], 1000)            # mẫu Decimator kiểm từ khung thô
        self.assertGreater(stats["k"], 50)              # tập học từ toàn bộ dữ liệu
        e = [ln.split()[2:4] for ln in text.splitlines() if ln.startswith("e ")]
        self.assertEqual(e, [["tat", "-"], ["bat", "quat_so3"]])   # p6: tắt quạt chạy sẵn (không biết), bật lại

    def test_vectors_check_detects_mismatch(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "v.txt"
            ev.write_vectors(DATA, out, files=["p6_quat_so3_kiemlai.csv"])
            lines = out.read_text(encoding="utf-8").splitlines()
            i = next(j for j, ln in enumerate(lines) if ln.startswith("e "))
            parts = lines[i].split()
            parts[4] = str(int(parts[4]) + 1)                       # sửa dp của quyết định đầu tiên
            lines[i] = " ".join(parts)
            j = next(j for j, ln in enumerate(lines) if ln.startswith("d "))
            parts = lines[j].split()
            parts[3] = str(int(parts[3]) - 1)                       # sửa Q của mẫu Decimator đầu tiên
            lines[j] = " ".join(parts)
            out.write_text("\n".join(lines) + "\n", encoding="utf-8")
            errs = ev.check_vectors(out)
        self.assertEqual(len(errs), 2, errs)


class TestTrainBytes(unittest.TestCase):
    def test_train_bytes_layout(self):
        # bố cục nilm_train_t của bản C (612 B); CRC_AB cũng được test C (nilm_train_crc_matches_python) dùng
        import struct
        train = [((100, 2, 3), "a"), ((65535, 0, 7), "b")]
        b = ev.train_bytes(train)
        self.assertEqual(len(b), 612)
        self.assertEqual(b[0:4], bytes([2, 2, 0, 0]))
        self.assertEqual(b[4:16], b"a" + bytes(11))
        self.assertEqual(b[16:28], b"b" + bytes(11))
        self.assertEqual(b[28:100], bytes(72))
        self.assertEqual(struct.unpack_from("<HHHBB", b, 100), (100, 2, 3, 0, 0))
        self.assertEqual(struct.unpack_from("<HHHBB", b, 108), (65535, 0, 7, 1, 0))
        self.assertEqual(b[116:], bytes(496))
        self.assertEqual(ev.train_crc(train), CRC_AB)


class FakeLink:
    """Link giả: ghi lại các dòng lệnh, trả lời dựng sẵn ("nilm" trả crc đã cho)."""

    def __init__(self, crc: int, fail_on: str | None = None) -> None:
        self.lines: list[str] = []
        self.crc = crc
        self.fail_on = fail_on

    def command(self, line: str, timeout: float = 1.0) -> str:
        self.lines.append(line)
        if self.fail_on is not None and line.startswith(self.fail_on):
            return "ERR 8 FULL"
        if line == "nilm":
            return f"OK nilm n=2 cls=2 crc=0x{self.crc:08X} fit=1 run=0 ev=0 unk=0 lock=0 lost=0 learn=- load=OK"
        return "OK " + line


def quiet_upload(link, train, save):
    """upload() in tiếng Việt: gom vào StringIO (console Windows cp1252 không in được)"""
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        return ev.upload(link, train, save=save)


class TestUpload(unittest.TestCase):
    TRAIN = [((100, 2, 3), "a"), ((65535, 0, 7), "b")]

    def test_upload_ok(self):
        link = FakeLink(CRC_AB)
        self.assertEqual(quiet_upload(link, self.TRAIN, save=True), 0)
        self.assertEqual(link.lines, ["nilm clr", "nilm add a 100 2 3", "nilm add b 65535 0 7", "nilm", "nilm save"])

    def test_upload_crc_mismatch(self):
        link = FakeLink(CRC_AB ^ 1)
        self.assertEqual(quiet_upload(link, self.TRAIN, save=True), 1)
        self.assertEqual(link.lines, ["nilm clr", "nilm add a 100 2 3", "nilm add b 65535 0 7", "nilm"])
        link = FakeLink(CRC_AB, fail_on="nilm add b")
        self.assertEqual(quiet_upload(link, self.TRAIN, save=True), 1)
        self.assertEqual(link.lines, ["nilm clr", "nilm add a 100 2 3", "nilm add b 65535 0 7"])


class TestScore(unittest.TestCase):
    def test_score_lcs(self):
        exp = [("bat", "a"), ("tat", "a"), ("bat", "b"), ("tat", "b")]
        got = [("bat", "a"), ("bat", "x"), ("tat", "a"), ("tat", "b")]
        self.assertEqual(ev.score(exp, got), (3, 4))
        self.assertEqual(ev.score(exp, []), (0, 4))
        self.assertEqual(ev.score([], got), (0, 0))


CRC_AB = 0xEF97   # CRC16-MODBUS của train_bytes(train ở trên); test C nilm_train_crc_matches_python dùng lại


if __name__ == "__main__":
    unittest.main()
