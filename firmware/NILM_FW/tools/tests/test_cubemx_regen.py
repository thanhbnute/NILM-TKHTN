"""Test cho tools/cubemx_regen.py (sinh lại code CubeMX an toàn).

Chạy: py -3.11 -I -m unittest discover -s firmware/NILM_FW/tools/tests
Phần chạy CubeMX thật không test ở đây (cần javaw ~40 s); chỉ test phần quyết định: script, đọc log, sao lưu.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cubemx_regen as cg  # noqa: E402

# Rút từ nhật ký thật 12/12/2026: CubeMX in "OK" sau MỖI lệnh, nên "OK" phải nằm sau "project generate".
LOG_OK = """\
config load E:/x/NILM_FW/NILM_FW.ioc
2026-12-12 02:29:50,659 [INFO] ImportTextPane:234 - (OptionalMessage_ERROR) IP (DMA) : Parameter (Mode) has Id (ADC1) currently not set
2026-12-12 02:29:50,672 [INFO] ImportTextPane:234 - (OptionalMessage_ERROR) IP (RCC) : Invalid parameter (FamilyName)
OK
project generate
2026-12-12 02:29:57,802 [INFO] CodeEngine:321 - Generated code: E:\\x\\Core\\Src\\gpio.c
OK
exit
Bye bye
"""
CORE_FILES = ("main.c", "freertos.c", "sysmem.c", "syscalls.c")


class TestScript(unittest.TestCase):
    def test_only_load_generate_exit(self):
        s = cg.make_script(Path("E:/x/NILM_FW/NILM_FW.ioc"))
        self.assertEqual(s.splitlines(), ["config load E:/x/NILM_FW/NILM_FW.ioc", "project generate", "exit"])

    def test_no_project_path_lines(self):
        # "project path/name/toolchain" + MainLocation=Core/Src → đường dẫn tuyệt đối, thiếu sysmem.c (12/12/2026).
        s = cg.make_script(Path("E:/x/NILM_FW/NILM_FW.ioc"))
        for bad in ("project path", "project name", "project toolchain"):
            self.assertNotIn(bad, s)


class TestScanLog(unittest.TestCase):
    def test_clean_log(self):
        done, errs = cg.scan_log(LOG_OK)
        self.assertTrue(done)
        self.assertEqual(errs, [])           # OptionalMessage_ERROR là thông báo nhập .ioc, vô hại

    def test_not_finished(self):
        done, _ = cg.scan_log(LOG_OK.replace("Bye bye\n", ""))
        self.assertFalse(done)

    def test_exception_is_error(self):
        log = LOG_OK.replace("OK\nexit", "java.io.FileNotFoundException: E:\\x\\Core\\Src\\Core\\Src\\sysmem.c\nOK\nexit")
        _, errs = cg.scan_log(log)
        self.assertEqual(len(errs), 1)
        self.assertIn("FileNotFoundException", errs[0])

    def test_ko_is_error(self):
        _, errs = cg.scan_log(LOG_OK.replace("OK\nexit", "KO\nexit"))
        self.assertTrue(errs)

    def test_missing_ok_after_generate_is_error(self):
        _, errs = cg.scan_log(LOG_OK.replace("OK\nexit", "exit"))     # còn "OK" của config load
        self.assertTrue(errs)


def make_tree(fw: Path, cmake_lines: list[str], files=CORE_FILES) -> None:
    (fw / "Core/Src").mkdir(parents=True)
    for f in files:
        (fw / "Core/Src" / f).write_text("/* x */\n", encoding="utf-8")
    (fw / "cmake/stm32cubemx").mkdir(parents=True)
    (fw / "cmake/stm32cubemx/CMakeLists.txt").write_text("\n".join(cmake_lines) + "\n", encoding="utf-8")


REL = ["set(MX_Application_Src"] + [f"    ${{CMAKE_CURRENT_SOURCE_DIR}}/../../Core/Src/{f}" for f in CORE_FILES] + [")"]


class TestGeneratedTree(unittest.TestCase):
    def test_good_tree(self):
        with tempfile.TemporaryDirectory() as d:
            make_tree(Path(d), REL)
            self.assertEqual(cg.check_generated_tree(Path(d)), [])

    def test_missing_sysmem(self):
        with tempfile.TemporaryDirectory() as d:
            make_tree(Path(d), [ln for ln in REL if "sysmem" not in ln], files=("main.c", "freertos.c", "syscalls.c"))
            errs = cg.check_generated_tree(Path(d))
            self.assertTrue(any("sysmem.c" in e for e in errs), errs)

    def test_absolute_path_in_cmake(self):
        with tempfile.TemporaryDirectory() as d:
            make_tree(Path(d), REL + ["    E:/TK-HTN/Project-TKHTN/firmware/NILM_FW/Core/Src/gpio.c"])
            errs = cg.check_generated_tree(Path(d))
            self.assertTrue(any("tuyệt đối" in e for e in errs), errs)


class TestBackup(unittest.TestCase):
    def test_copies_project_but_not_build(self):
        with tempfile.TemporaryDirectory() as d:
            fw = Path(d)
            (fw / "Core/Src").mkdir(parents=True)
            (fw / "Core/Src/main.c").write_text("x", encoding="utf-8")
            (fw / "NILM_FW.ioc").write_text("ioc", encoding="utf-8")
            (fw / "build/Debug").mkdir(parents=True)
            (fw / "build/Debug/big.obj").write_text("o", encoding="utf-8")
            dst = cg.backup(fw, "20261212_0900")
            self.assertEqual(dst, fw / "backup" / "cubemx_20261212_0900")
            self.assertTrue((dst / "Core/Src/main.c").is_file())
            self.assertTrue((dst / "NILM_FW.ioc").is_file())
            self.assertFalse((dst / "build").exists())
            self.assertFalse((dst / "backup").exists())


if __name__ == "__main__":
    unittest.main()
