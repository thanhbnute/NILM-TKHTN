"""Test cho tools/flash.py: đọc chip ID từ STM32_Programmer_CLI, chỉ nạp khi đúng 0x410 và có --yes.

Không nói chuyện với ST-Link: chỉ thử phần phân tích và quyết định.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import flash  # noqa: E402

CONNECT_OK = """\
      -------------------------------------------------------------------
                        STM32CubeProgrammer v2.20.0
      -------------------------------------------------------------------

ST-LINK SN  : 0670FF485550755187173225
ST-LINK FW  : V2J45S7
Board       : --
Voltage     : 3.24V
SWD freq    : 4000 KHz
Connect mode: Normal
Reset mode  : Software reset
Device ID   : 0x410
Revision ID : Rev X
Device name : STM32F101/F102/F103 Medium-density
Flash size  : 64 KBytes
"""

CONNECT_FAIL = "Error: No STM32 target found! If your product embeds Debug Authentication, please perform a discovery"


class TestFlash(unittest.TestCase):
    def test_parse_chip_id(self):
        self.assertEqual(flash.parse_chip_id(CONNECT_OK), 0x410)
        self.assertIsNone(flash.parse_chip_id(CONNECT_FAIL))

    def test_decide(self):
        self.assertEqual(flash.decide(0x410, yes=True), "flash")
        self.assertEqual(flash.decide(0x410, yes=False), "dry")
        self.assertEqual(flash.decide(0x412, yes=True), "refuse")
        self.assertEqual(flash.decide(None, yes=True), "refuse")

    def test_programmer_from_env(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / "STM32_Programmer_CLI.exe"
            exe.write_bytes(b"")
            with mock.patch.dict(os.environ, {"NILM_PROGRAMMER": str(exe)}):
                self.assertEqual(flash.find_programmer(), exe)

    def test_flash_command_verifies_and_resets(self):
        cmd = flash.flash_cmd(Path("p.exe"), Path("a.elf"))
        self.assertEqual(cmd[:3], ["p.exe", "-c", "port=SWD"])
        self.assertIn("-w", cmd)
        self.assertIn("-v", cmd)
        self.assertIn("-rst", cmd)


if __name__ == "__main__":
    unittest.main()
