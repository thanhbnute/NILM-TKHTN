"""size_report.py — Kiểm image firmware trên ELF đã link (quy tắc C4, B2, C1 trong docs/04).

  py -3.11 -I firmware/NILM_FW/tools/size_report.py firmware/NILM_FW/build/Debug/NILM_FW.elf

Kiểm:
  C4  flash dùng ≤ 61.440 B (60 KB) và image kết thúc trước 0x0800F000 (4 trang cuối để lưu dữ liệu);
      RAM tĩnh (.data + .bss + vùng heap/MSP dự trữ) ≤ 19.456 B (19 KB).
      Nâng từ 56 KB / 16 KB ngày 14/12/2026 cho NILM v2 (người dùng duyệt); vượt nữa phải hỏi lại.
  B2  không có hàm giả lập số thực (__aeabi_f*, __aeabi_d*, __aeabi_i2f…): dấu hiệu có float/double trong code.
  C1  không có malloc/calloc/realloc/free của thư viện C (pvPortMalloc của FreeRTOS thì được: chỉ defaultTask dùng).

Mã thoát: 0 = PASS, 1 = vi phạm, 2 = không chạy được objdump/nm.
Flash tính theo địa chỉ cuối của các section có cờ LOAD (gồm cả giá trị đầu của .data); .bss có LMA trong
vùng flash nhưng không có LOAD nên không tính. Kết quả khớp dòng "Memory region" của linker.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # "py -I" không tự thêm thư mục của script
import toolchain  # noqa: E402

FLASH_BASE = 0x0800_0000
FLASH_TOP = 0x0802_0000          # cửa sổ địa chỉ coi là flash (C8 ghi 64 KB, nhiều chip thật có 128 KB)
STORAGE_START = 0x0800_F000      # trang 60–63: hiệu chuẩn A/B + để dành v2 (plan, Ràng buộc chung)
FLASH_LIMIT_B = 61_440           # 60 KB (nâng 14/12/2026, NILM v2)
RAM_BASE = 0x2000_0000
RAM_TOP = 0x2001_0000
RAM_LIMIT_B = 19_456             # 19 KB trên 20 KB (nâng 14/12/2026, NILM v2)

FLOAT_RE = re.compile(r"^__aeabi_(?:[fd]\w*|u?[il]2[fd]|h2f\w*)$")
MALLOC_NAMES = frozenset({"malloc", "_malloc_r", "calloc", "_calloc_r", "realloc", "_realloc_r",
                          "free", "_free_r"})

SECTION_RE = re.compile(r"^\s*\d+\s+(\S+)\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+[0-9a-fA-F]+\s+2\*\*\d+\s*$")


@dataclass(frozen=True)
class Section:
    name: str
    size: int
    vma: int
    lma: int
    flags: frozenset


@dataclass
class Usage:
    flash_used: int
    flash_end: int
    ram_used: int
    ram_parts: dict = field(default_factory=dict)


def parse_sections(text: str) -> list[Section]:
    """Đọc bảng section của `objdump -h` (mỗi section 2 dòng: số liệu rồi cờ)."""
    out: list[Section] = []
    lines = text.splitlines()
    for k, ln in enumerate(lines):
        m = SECTION_RE.match(ln)
        if not m:
            continue
        flags = lines[k + 1] if k + 1 < len(lines) else ""
        out.append(Section(m.group(1), int(m.group(2), 16), int(m.group(3), 16), int(m.group(4), 16),
                           frozenset(f.strip() for f in flags.split(",") if f.strip())))
    return out


def parse_symbols(text: str) -> set[str]:
    """Tên các ký hiệu ĐÃ ĐỊNH NGHĨA trong `nm` (bỏ dòng U/w không có địa chỉ)."""
    names: set[str] = set()
    for ln in text.splitlines():
        parts = ln.split()
        if len(parts) == 3 and re.fullmatch(r"[0-9a-fA-F]+", parts[0]):
            names.add(parts[2])
    return names


def usage(sections: list[Section]) -> Usage:
    flash = [s for s in sections if s.size and {"ALLOC", "LOAD"} <= s.flags and FLASH_BASE <= s.lma < FLASH_TOP]
    ram = [s for s in sections if s.size and "ALLOC" in s.flags and RAM_BASE <= s.vma < RAM_TOP]
    flash_end = max((s.lma + s.size for s in flash), default=FLASH_BASE)
    ram_end = max((s.vma + s.size for s in ram), default=RAM_BASE)
    return Usage(flash_end - FLASH_BASE, flash_end, ram_end - RAM_BASE, {s.name: s.size for s in ram})


def check(sections: list[Section], symbols: set[str]) -> list[str]:
    """Danh sách vi phạm, mỗi dòng bắt đầu bằng mã quy tắc. Rỗng = PASS."""
    u = usage(sections)
    probs: list[str] = []
    if u.flash_used > FLASH_LIMIT_B:
        probs.append(f"C4 flash dùng {u.flash_used} B > {FLASH_LIMIT_B} B (60 KB)")
    if u.flash_end > STORAGE_START:
        probs.append(f"C4 image kết thúc ở 0x{u.flash_end:08X}, lấn vào vùng lưu trữ từ 0x{STORAGE_START:08X}")
    if u.ram_used > RAM_LIMIT_B:
        probs.append(f"C4 RAM tĩnh {u.ram_used} B > {RAM_LIMIT_B} B (19 KB)")
    for name in sorted(symbols):
        if FLOAT_RE.match(name):
            probs.append(f"B2 ELF có {name}: có phép float/double ở đâu đó (tìm bằng arm-none-eabi-nm/objdump)")
        if name in MALLOC_NAMES:
            probs.append(f"C1 ELF có {name}: có cấp phát động")
    return probs


def report(elf: Path, u: Usage, probs: list[str]) -> str:
    parts = ", ".join(f"{n} {s}" for n, s in u.ram_parts.items())
    lines = [
        f"size_report: {elf}",
        f"  Flash: {u.flash_used:6d} / {FLASH_LIMIT_B} B ({100 * u.flash_used / FLASH_LIMIT_B:4.1f} %),"
        f" kết thúc 0x{u.flash_end:08X} (vùng lưu trữ từ 0x{STORAGE_START:08X})",
        f"  RAM  : {u.ram_used:6d} / {RAM_LIMIT_B} B ({100 * u.ram_used / RAM_LIMIT_B:4.1f} %): {parts}",
    ]
    lines += [f"  {p}" for p in probs]
    lines.append("FAIL" if probs else "PASS")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Kiểm kích thước và ký hiệu cấm trong ELF (C4, B2, C1).")
    ap.add_argument("elf", type=Path)
    ap.add_argument("--arm-bin", type=Path, help="thư mục arm-none-eabi-* (mặc định: tự tìm, xem toolchain.py)")
    a = ap.parse_args(argv)
    try:
        arm_bin = a.arm_bin or toolchain.find_arm_bin()
        sec = subprocess.run([str(toolchain.arm_tool(arm_bin, "objdump")), "-h", str(a.elf)],
                             capture_output=True, text=True, check=True).stdout
        sym = subprocess.run([str(toolchain.arm_tool(arm_bin, "nm")), str(a.elf)],
                             capture_output=True, text=True, check=True).stdout
    except (toolchain.ToolError, OSError, subprocess.CalledProcessError) as e:
        print(f"size_report: không đọc được {a.elf}: {e}")
        return 2
    sections = parse_sections(sec)
    probs = check(sections, parse_symbols(sym))
    print(report(a.elf, usage(sections), probs))
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
