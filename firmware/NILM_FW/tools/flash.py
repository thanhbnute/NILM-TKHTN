"""flash.py — Nạp firmware qua ST-Link V2 (SWD) bằng STM32_Programmer_CLI, có kiểm chip trước.

Bước 1 luôn chạy: kết nối SWD, đọc Device ID. Chỉ nạp khi ID = 0x410 (STM32F103 medium-density) VÀ có --yes;
không có --yes thì chỉ in chip và file sẽ nạp (chạy thử). Nạp xong thì kiểm lại (-v) rồi reset (-rst).

Chạy: py -3.11 -I firmware/NILM_FW/tools/flash.py [--elf build/Release/NILM_FW.elf] [--yes]
Tìm STM32_Programmer_CLI: biến NILM_PROGRAMMER → plugin cubeprogrammer của STM32CubeIDE → STM32CubeProgrammer
→ PATH.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import toolchain  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CHIP_ID_F103_MD = 0x410
EXE = f"STM32_Programmer_CLI{toolchain.EXE}"


def find_programmer() -> Path:
    val = os.environ.get("NILM_PROGRAMMER")
    if val:
        p = Path(val)
        if p.is_file():
            return p
        raise toolchain.ToolError(f"NILM_PROGRAMMER={val} không phải file {EXE}")
    pats = toolchain._cubeide_globs("com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.*/tools/bin")
    best = toolchain._pick(pats, EXE)
    if best:
        return best / EXE
    for d in toolchain._drives():
        for sub in ("Program Files/STMicroelectronics/STM32Cube/STM32CubeProgrammer/bin",
                    "STMicroelectronics/STM32Cube/STM32CubeProgrammer/bin"):
            c = Path(f"{d}/{sub}/{EXE}")
            if c.is_file():
                return c
    w = shutil.which("STM32_Programmer_CLI")
    if w:
        return Path(w)
    raise toolchain.ToolError(f"không tìm thấy {EXE}: cài STM32CubeIDE hoặc đặt NILM_PROGRAMMER=<đường dẫn>")


def parse_chip_id(text: str) -> int | None:
    m = re.search(r"Device ID\s*:\s*0x([0-9A-Fa-f]+)", text)
    return int(m.group(1), 16) if m else None


def decide(chip_id: int | None, yes: bool) -> str:
    """'flash' khi đúng chip và có --yes; 'dry' khi đúng chip mà chưa có --yes; 'refuse' khi khác."""
    if chip_id != CHIP_ID_F103_MD:
        return "refuse"
    return "flash" if yes else "dry"


def connect_cmd(prog: Path) -> list[str]:
    return [str(prog), "-c", "port=SWD"]


def flash_cmd(prog: Path, elf: Path) -> list[str]:
    return [str(prog), "-c", "port=SWD", "-w", str(elf), "-v", "-rst"]


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Nạp firmware NILM qua ST-Link (đọc chip ID trước).")
    ap.add_argument("--elf", type=Path, default=ROOT / "build" / "Release" / "NILM_FW.elf")
    ap.add_argument("--yes", action="store_true", help="thật sự nạp (không có thì chỉ đọc chip ID)")
    a = ap.parse_args(argv)
    if not a.elf.is_file():
        print(f"flash: chưa có {a.elf} (chạy build.py trước)")
        return 2
    try:
        prog = find_programmer()
    except toolchain.ToolError as e:
        print(f"flash: {e}")
        return 2
    r = subprocess.run(connect_cmd(prog), capture_output=True, text=True, errors="replace")
    chip = parse_chip_id(r.stdout + r.stderr)
    print(f"flash: chip ID = {('0x%03X' % chip) if chip is not None else 'không đọc được'}")
    what = decide(chip, a.yes)
    if what == "refuse":
        print("flash: KHÔNG nạp — chip không phải STM32F103 medium-density (0x410) hoặc chưa kết nối ST-Link")
        tail = (r.stdout + r.stderr).strip().splitlines()[-5:]
        for ln in tail:
            print("   ", ln)
        return 1
    if what == "dry":
        print(f"flash: đúng chip. Sẽ nạp {a.elf} — thêm --yes để nạp thật")
        return 0
    print(f"flash: nạp {a.elf} …")
    r = subprocess.run(flash_cmd(prog, a.elf), text=True, errors="replace")
    print("flash: " + ("xong (đã kiểm lại và reset)" if r.returncode == 0 else f"LỖI (mã {r.returncode})"))
    return 0 if r.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
