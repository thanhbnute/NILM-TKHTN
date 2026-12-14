"""Test cho tools/size_report.py (quy tắc C4, B2, C1 kiểm trên ELF).

Chạy: py -3.11 -I -m unittest discover -s firmware/NILM_FW/tools/tests
Mẫu OBJDUMP lấy từ build Debug thật ngày 12/12/2026 (linker báo FLASH 17712 B, RAM 5168 B).
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import size_report as sr  # noqa: E402

OBJDUMP = """\
build/Debug/NILM_FW.elf:     file format elf32-littlearm

Sections:
Idx Name          Size      VMA       LMA       File off  Algn
  0 .isr_vector   0000010c  08000000  08000000  00001000  2**0
                  CONTENTS, ALLOC, LOAD, READONLY, DATA
  1 .text         00004278  08000110  08000110  00001110  2**4
                  CONTENTS, ALLOC, LOAD, READONLY, CODE
  2 .rodata       00000190  08004388  08004388  00005388  2**2
                  CONTENTS, ALLOC, LOAD, READONLY, DATA
  3 .ARM.extab    00000000  08004518  08004518  00006010  2**0
                  CONTENTS, READONLY
  4 .ARM          00000000  08004518  08004518  00006010  2**0
                  CONTENTS, READONLY
  5 .preinit_array 00000000  08004518  08004518  00006010  2**0
                  CONTENTS, ALLOC, LOAD, DATA
  6 .init_array   00000004  08004518  08004518  00005518  2**2
                  CONTENTS, ALLOC, LOAD, READONLY, DATA
  7 .fini_array   00000004  0800451c  0800451c  0000551c  2**2
                  CONTENTS, ALLOC, LOAD, READONLY, DATA
  8 .data         00000010  20000000  08004520  00006000  2**2
                  CONTENTS, ALLOC, LOAD, DATA
  9 .tdata        00000000  20000010  20000010  00006010  2**2
                  CONTENTS, ALLOC, LOAD, DATA, THREAD_LOCAL
 10 .tbss         00000000  20000010  20000010  00000000  2**2
                  ALLOC, THREAD_LOCAL
 11 .bss          00001020  20000010  08004530  00006010  2**2
                  ALLOC
 12 ._user_heap_stack 00000400  20001030  08004530  00006030  2**0
                  ALLOC
 13 .ARM.attributes 00000029  00000000  00000000  00006010  2**0
                  CONTENTS, READONLY
 14 .debug_info   000249fb  00000000  00000000  0000607c  2**0
                  CONTENTS, READONLY, DEBUGGING, OCTETS
"""

NM = """\
20001030 B __bss_end__
08000110 t __do_global_dtors_aux
0800017e T app_main_on_malloc_failed
08000200 T pvPortMalloc
         w __deregister_frame_info
         U free
         w malloc
"""


def secs(text=OBJDUMP):
    return sr.parse_sections(text)


class TestParse(unittest.TestCase):
    def test_long_section_names_and_flags(self):
        s = {x.name: x for x in secs()}
        self.assertIn(".preinit_array", s)
        self.assertIn("._user_heap_stack", s)
        self.assertEqual(s["._user_heap_stack"].size, 0x400)
        self.assertEqual(s[".data"].lma, 0x08004520)
        self.assertIn("LOAD", s[".data"].flags)
        self.assertNotIn("LOAD", s[".bss"].flags)

    def test_symbols_only_defined(self):
        names = sr.parse_symbols(NM)
        self.assertIn("app_main_on_malloc_failed", names)
        self.assertNotIn("malloc", names)       # w không địa chỉ = chưa được link vào
        self.assertNotIn("free", names)


class TestUsage(unittest.TestCase):
    def test_matches_linker_report(self):
        # .bss có LMA trong vùng flash nhưng không có LOAD: không được tính vào flash.
        u = sr.usage(secs())
        self.assertEqual(u.flash_used, 17712)
        self.assertEqual(u.flash_end, 0x08004530)
        self.assertEqual(u.ram_used, 5168)

    def test_clean_image_passes(self):
        self.assertEqual(sr.check(secs(), sr.parse_symbols(NM)), [])

    def test_flash_over_60k_fails(self):
        # giới hạn nâng 14/12/2026 (NILM v2, người dùng duyệt): 60 KB = 61440 B
        big = OBJDUMP.replace("1 .text         00004278", "1 .text         0000f000")
        probs = sr.check(secs(big), set())
        self.assertTrue(any(p.startswith("C4") and "61440" in p for p in probs), probs)

    def test_section_in_storage_pages_fails(self):
        extra = OBJDUMP + (" 15 .calib        00000010  0800f000  0800f000  00007000  2**2\n"
                           "                  CONTENTS, ALLOC, LOAD, READONLY, DATA\n")
        probs = sr.check(secs(extra), set())
        self.assertTrue(any(p.startswith("C4") and "0x0800F000" in p for p in probs), probs)

    def test_ram_over_19k_fails(self):
        # giới hạn nâng 14/12/2026 (NILM v2, người dùng duyệt): 19 KB = 19456 B
        big = OBJDUMP.replace("11 .bss          00001020", "11 .bss          00004c00")
        probs = sr.check(secs(big), set())
        self.assertTrue(any(p.startswith("C4") and "19456" in p for p in probs), probs)


class TestSymbols(unittest.TestCase):
    def test_float_helpers_fail(self):
        probs = sr.check(secs(), {"__aeabi_fadd", "__aeabi_i2d", "__aeabi_d2iz"})
        self.assertEqual(sum(p.startswith("B2") for p in probs), 3, probs)

    def test_integer_helpers_allowed(self):
        ok = {"__aeabi_idiv0", "__aeabi_ldiv0", "__aeabi_uidiv", "__aeabi_ldivmod", "__aeabi_llsl",
              "__aeabi_lmul", "__aeabi_memcpy", "__aeabi_uldivmod"}
        self.assertEqual(sr.check(secs(), ok), [])

    def test_malloc_family_fails(self):
        probs = sr.check(secs(), {"malloc", "_malloc_r", "calloc"})
        self.assertEqual(sum(p.startswith("C1") for p in probs), 3, probs)

    def test_malloc_lookalikes_allowed(self):
        ok = {"app_main_on_malloc_failed", "vApplicationMallocFailedHook", "pvPortMalloc"}
        self.assertEqual(sr.check(secs(), ok), [])


if __name__ == "__main__":
    unittest.main()
