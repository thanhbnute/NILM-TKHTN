"""host_test.py — Biên dịch và chạy test C trên PC (MSYS2 GCC) cho phần C thuần của App/.

  py -3.11 -I firmware/NILM_FW/tools/host_test.py

Phần được thử: App/common, App/dsp, App/nilm, App/devices (dev_ssd1306 với bsp_i2c giả, dev_pzem), font third_party.
Các bước:
  1. Nếu có python/dsp_ref.py: sinh build/host/dsp_vectors.txt (vector so khớp từng bit, Task 4).
     Nếu có python/energy_ref.py: sinh build/host/energy_vectors.txt (lịch, kWh, tiền; firmware v1.1).
     Nếu có python/nilm_eval.py và data/raw/2026-12-14/nhan.csv: sinh build/host/nilm_vectors.txt (~5 s,
     tự kiểm lại bằng nilm_ref.py) cho test_nilm_vectors.c.
  2. Quét tests/host/test_*.c lấy các dòng TEST(tên) → sinh build/host/test_list.inc cho test_main.c.
  3. gcc -Wall -Wextra -Werror -Wconversion -Wsign-conversion -fsanitize=undefined (bẫy, không cần thư viện).
  4. Chạy build/host/host_test.exe trong build/host. Kỳ vọng: dòng cuối "ALL PASS", mã thoát 0.
Mã thoát: 0 = ALL PASS, 1 = test hỏng hoặc lỗi biên dịch, 2 = thiếu công cụ.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # "py -I" không tự thêm thư mục của script
import toolchain  # noqa: E402

FW = Path(__file__).resolve().parents[1]
ROOT = FW.parents[1]
APP = FW / "App"
TESTS = FW / "tests" / "host"
OUT = FW / "build" / "host"
FLAGS = ["-std=gnu11", "-O1", "-g", "-Wall", "-Wextra", "-Werror", "-Wconversion", "-Wsign-conversion",
         "-Wshadow", "-Wno-unused-function", "-fsanitize=undefined", "-fsanitize-undefined-trap-on-error",
         "-DHOST_TEST", "-DSSD1306_INCLUDE_FONT_11x18", "-DSSD1306_INCLUDE_FONT_7x10"]
INCLUDES = ["config", "common", "dsp", "nilm", "devices", "bsp", "third_party/ssd1306_fonts"]
# Nguồn App/ đem thử: mọi .c của common, dsp, nilm; hai driver thiết bị; font.
APP_SOURCES = ["common/*.c", "dsp/*.c", "nilm/*.c", "devices/dev_ssd1306.c", "devices/dev_font11.c", "devices/dev_font7.c",
               "devices/dev_pzem.c", "third_party/ssd1306_fonts/ssd1306_fonts.c"]
TEST_RE = re.compile(r"^TEST\((\w+)\)", re.M)


def gen_test_list(test_files: list[Path]) -> Path:
    names: list[str] = []
    for p in test_files:
        names += TEST_RE.findall(p.read_text(encoding="utf-8"))
    lines = ["/* Sinh bởi tools/host_test.py — không sửa tay */"]
    lines += [f"void test_{n}(void);" for n in names]
    lines.append("static const test_entry_t TESTS[] = {")
    lines += [f'    {{"{n}", test_{n}}},' for n in names]
    lines.append("};")
    out = OUT / "test_list.inc"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    try:
        gcc = toolchain.find_host_gcc()
    except toolchain.ToolError as e:
        print(f"host_test: {e}")
        return 2
    OUT.mkdir(parents=True, exist_ok=True)
    ref = ROOT / "python" / "dsp_ref.py"
    if ref.is_file():
        r = subprocess.run([sys.executable, "-I", str(ref), "--vectors", str(OUT / "dsp_vectors.txt")])
        if r.returncode != 0:
            print("host_test: dsp_ref.py --vectors lỗi")
            return 1
    eref = ROOT / "python" / "energy_ref.py"
    if eref.is_file():
        r = subprocess.run([sys.executable, "-I", str(eref), "--vectors", str(OUT / "energy_vectors.txt")])
        if r.returncode != 0:
            print("host_test: energy_ref.py --vectors lỗi")
            return 1
    nilm_eval = ROOT / "python" / "nilm_eval.py"
    nilm_data = ROOT / "data" / "raw" / "2026-12-14"
    if nilm_eval.is_file() and (nilm_data / "nhan.csv").is_file():
        r = subprocess.run([sys.executable, "-I", str(nilm_eval), "vectors", str(nilm_data),
                            str(OUT / "nilm_vectors.txt")])
        if r.returncode != 0:
            print("host_test: nilm_eval.py vectors lỗi")
            return 1
    srcs: list[Path] = []
    for pat in APP_SOURCES:
        srcs += sorted(APP.glob(pat))
    tfiles = sorted(TESTS.glob("test_*.c"))
    gen_test_list(tfiles)
    srcs += sorted(TESTS.glob("*.c"))
    exe = OUT / "host_test.exe"
    cmd = [str(gcc), *FLAGS, *[f"-I{APP / d}" for d in INCLUDES], f"-I{TESTS}", f"-I{OUT}",
           *[str(s) for s in srcs], "-o", str(exe), "-lm"]
    print(f"gcc: {gcc}\nbiên dịch {len(srcs)} file ({len(tfiles)} file test)")
    env = None
    if sys.platform == "win32":                     # gcc MSYS2 cần DLL của chính nó trong PATH
        import os
        env = dict(os.environ)
        env["PATH"] = str(gcc.parent) + os.pathsep + env.get("PATH", "")
    r = subprocess.run(cmd, env=env)
    if r.returncode != 0:
        print("host_test: LỖI BIÊN DỊCH")
        return 1
    r = subprocess.run([str(exe)], cwd=OUT, env=env, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    sys.stdout.write(r.stdout)
    sys.stdout.write(r.stderr)
    lines = r.stdout.strip().splitlines()
    ok = r.returncode == 0 and bool(lines) and lines[-1].strip() == "ALL PASS"
    if not ok:
        print(f"host_test: HỎNG (mã thoát {r.returncode}"
              + (", có thể do bẫy -fsanitize=undefined)" if r.returncode not in (0, 1) else ")"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
