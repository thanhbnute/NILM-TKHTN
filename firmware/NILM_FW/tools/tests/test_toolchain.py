"""Test cho tools/toolchain.py (tìm công cụ build trên máy).

Chạy: py -3.11 -I -m unittest discover -s firmware/NILM_FW/tools/tests
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import toolchain as tc  # noqa: E402


class TestEnvOverride(unittest.TestCase):
    def test_arm_bin_from_env(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / f"arm-none-eabi-gcc{tc.EXE}").write_bytes(b"")
            with mock.patch.dict(os.environ, {"NILM_ARM_BIN": d}):
                self.assertEqual(tc.find_arm_bin(), Path(d))

    def test_arm_bin_env_wrong_dir_is_error(self):
        # Đặt sai biến môi trường thì báo lỗi, không lặng lẽ dùng một bộ biên dịch khác.
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.dict(os.environ, {"NILM_ARM_BIN": d}):
                with self.assertRaises(tc.ToolError):
                    tc.find_arm_bin()

    def test_cmake_from_env(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / f"cmake{tc.EXE}"
            exe.write_bytes(b"")
            with mock.patch.dict(os.environ, {"NILM_CMAKE": str(exe)}):
                self.assertEqual(tc.find_cmake(), exe)

    def test_cubemx_from_env(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / f"STM32CubeMX{tc.EXE}"
            exe.write_bytes(b"")
            with mock.patch.dict(os.environ, {"NILM_CUBEMX": str(exe)}):
                self.assertEqual(tc.find_cubemx(), exe)


class TestHelpers(unittest.TestCase):
    def test_newest_uses_numeric_order(self):
        a = Path("p/gnu-tools-for-stm32.9.3.rel1/tools/bin")
        b = Path("p/gnu-tools-for-stm32.14.3.rel1/tools/bin")
        self.assertEqual(tc.newest([a, b]), b)
        self.assertIsNone(tc.newest([]))

    def test_arm_tool_path(self):
        self.assertEqual(tc.arm_tool(Path("b"), "objdump"), Path("b") / f"arm-none-eabi-objdump{tc.EXE}")


if __name__ == "__main__":
    unittest.main()
