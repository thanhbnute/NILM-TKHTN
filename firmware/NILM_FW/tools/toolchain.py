"""toolchain.py — Tìm công cụ build trên máy. Dùng chung cho build.py, size_report.py, flash.py, host_test.py.

Mỗi công cụ tìm theo thứ tự: biến môi trường → PATH → thư mục cài đặt quen thuộc (mới nhất trước).

  NILM_ARM_BIN  : thư mục chứa arm-none-eabi-gcc  (mặc định: plugin gnu-tools-for-stm32 của STM32CubeIDE)
  NILM_CMAKE    : đường dẫn cmake                  (mặc định: plugin cmake của STM32CubeIDE, rồi PlatformIO)
  NILM_NINJA    : đường dẫn ninja                  (mặc định: plugin ninja của STM32CubeIDE, rồi PlatformIO)
  NILM_HOST_GCC : đường dẫn gcc chạy trên PC      (mặc định: MSYS2 ucrt64)

Đặt biến môi trường sai (thư mục không có công cụ) là lỗi: không lặng lẽ chuyển sang một bản khác.
"""
from __future__ import annotations

import glob
import os
import re
import shutil
from pathlib import Path

EXE = ".exe" if os.name == "nt" else ""
CUBEIDE_PLUGINS = ("{d}/ST/STM32CubeIDE_*/STM32CubeIDE/plugins",
                   "{d}/STMicroelectronics/STM32Cube/ST/STM32CubeIDE_*/STM32CubeIDE/plugins")


class ToolError(RuntimeError):
    """Không tìm thấy công cụ, hoặc biến môi trường trỏ sai chỗ."""


def _natural_key(p: Path) -> list:
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", p.as_posix())]


def newest(paths: list[Path]) -> Path | None:
    """Đường dẫn có số phiên bản lớn nhất (so số theo giá trị: 14.3 > 9.3)."""
    return max(paths, key=_natural_key) if paths else None


def _drives() -> list[str]:
    return [f"{d}:" for d in "CDEFGH"] if os.name == "nt" else [""]


def _cubeide_globs(tail: str) -> list[str]:
    return [base.format(d=d) + "/" + tail for d in _drives() for base in CUBEIDE_PLUGINS]


def _pick(patterns: list[str], exe_rel: str) -> Path | None:
    found: list[Path] = []
    for pat in patterns:
        found += [Path(x) for x in glob.glob(pat)]
    return newest([p for p in found if (p / exe_rel).is_file()])


def _from_env_file(var: str, exe: str) -> Path | None:
    val = os.environ.get(var)
    if not val:
        return None
    p = Path(val)
    if p.is_file():
        return p
    raise ToolError(f"{var}={val} không phải file {exe}{EXE}")


def find_arm_bin() -> Path:
    """Thư mục chứa arm-none-eabi-gcc (và objdump, nm, objcopy cùng bộ)."""
    gcc = f"arm-none-eabi-gcc{EXE}"
    val = os.environ.get("NILM_ARM_BIN")
    if val:
        if (Path(val) / gcc).is_file():
            return Path(val)
        raise ToolError(f"NILM_ARM_BIN={val} không chứa {gcc}")
    w = shutil.which("arm-none-eabi-gcc")
    if w:
        return Path(w).parent
    pats = _cubeide_globs("com.st.stm32cube.ide.mcu.externaltools.gnu-tools-for-stm32.*/tools/bin")
    pats += [f"{d}/ST/STM32CubeCLT_*/GNU-tools-for-STM32/bin" for d in _drives()]
    la = os.environ.get("LOCALAPPDATA")
    if la:
        pats.append(f"{la}/stm32cube/bundles/gnu-tools-for-stm32/*/bin")
    best = _pick(pats, gcc)
    if best:
        return best
    raise ToolError(f"không tìm thấy {gcc}: cài STM32CubeIDE hoặc đặt NILM_ARM_BIN=<thư mục bin>")


def find_cmake() -> Path:
    exe = f"cmake{EXE}"
    p = _from_env_file("NILM_CMAKE", "cmake") or (Path(shutil.which("cmake")) if shutil.which("cmake") else None)
    if p:
        return p
    pats = _cubeide_globs("com.st.stm32cube.ide.mcu.externaltools.cmake.*/tools/bin")
    pats += [f"{d}/PlatformIO/core/packages/tool-cmake/bin" for d in _drives()]
    pats += [str(Path.home() / ".platformio/packages/tool-cmake/bin")]
    pats += [f"{d}/Program Files/CMake/bin" for d in _drives()]
    best = _pick(pats, exe)
    if best:
        return best / exe
    raise ToolError("không tìm thấy cmake: cài STM32CubeIDE hoặc đặt NILM_CMAKE=<đường dẫn cmake>")


def find_ninja() -> Path:
    exe = f"ninja{EXE}"
    p = _from_env_file("NILM_NINJA", "ninja") or (Path(shutil.which("ninja")) if shutil.which("ninja") else None)
    if p:
        return p
    pats = _cubeide_globs("com.st.stm32cube.ide.mcu.externaltools.ninja.*/tools/bin")
    pats += [f"{d}/PlatformIO/core/packages/tool-ninja" for d in _drives()]
    pats += [str(Path.home() / ".platformio/packages/tool-ninja")]
    best = _pick(pats, exe)
    if best:
        return best / exe
    raise ToolError("không tìm thấy ninja: cài STM32CubeIDE hoặc đặt NILM_NINJA=<đường dẫn ninja>")


def find_host_gcc() -> Path:
    """gcc chạy trên PC cho test C (host_test.py). Không dùng bản trong PATH nếu đó là arm-none-eabi."""
    p = _from_env_file("NILM_HOST_GCC", "gcc")
    if p:
        return p
    for d in _drives():
        for sub in ("msys64/ucrt64/bin", "msys64/mingw64/bin"):
            c = Path(f"{d}/{sub}/gcc{EXE}")
            if c.is_file():
                return c
    w = shutil.which("gcc")
    if w:
        return Path(w)
    raise ToolError("không tìm thấy gcc cho PC: cài MSYS2 (ucrt64) hoặc đặt NILM_HOST_GCC=<đường dẫn gcc>")


def find_cubemx() -> Path:
    """STM32CubeMX (dùng cho cubemx_regen.py)."""
    exe = f"STM32CubeMX{EXE}"
    p = _from_env_file("NILM_CUBEMX", "STM32CubeMX")
    if p:
        return p
    for d in _drives():
        for sub in ("STMicroelectronics/STM32Cube/STM32CubeMX", "Program Files/STMicroelectronics/STM32Cube/STM32CubeMX",
                    "ST/STM32CubeMX"):
            c = Path(f"{d}/{sub}/{exe}")
            if c.is_file():
                return c
    raise ToolError(f"không tìm thấy {exe}: cài STM32CubeMX 6.19 hoặc đặt NILM_CUBEMX=<đường dẫn {exe}>")


def arm_tool(arm_bin: Path, name: str) -> Path:
    """Đường dẫn một công cụ trong bộ ARM, ví dụ arm_tool(bin, "objdump")."""
    return Path(arm_bin) / f"arm-none-eabi-{name}{EXE}"
