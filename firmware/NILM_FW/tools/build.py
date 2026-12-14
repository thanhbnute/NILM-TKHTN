"""build.py — Build firmware NILM bằng một lệnh (quy tắc G2, docs/04 mục 7).

  py -3.11 -I firmware/NILM_FW/tools/build.py                   Debug (-Og -g3)
  py -3.11 -I firmware/NILM_FW/tools/build.py --preset Release  Release (-Os)
  py -3.11 -I firmware/NILM_FW/tools/build.py --analyze         thêm -fanalyzer cho App/ (chạy trước khi bàn giao)
  py -3.11 -I firmware/NILM_FW/tools/build.py --clean           xóa build/<preset> rồi build lại từ đầu

Các bước, dừng ở bước đầu tiên lỗi:
  1. check_rules.py              quy tắc máy kiểm trên mã nguồn (A1 so baseline USER CODE, F5 .ioc…)
  2. cmake --preset; build       toolchain ST + Ninja; App/ biên dịch với -Werror
  3. size_report.py              C4 kích thước, B2 float, C1 malloc — đọc trên ELF
  4. check_rules.py --callgraph  C2 không đệ quy — đọc các file .ci của App/
  5. gen_handover.py --build-dir build/<preset>   sinh BAN_GIAO.md (bỏ qua khi chưa có file này)

Nhật ký build đầy đủ: build/<preset>/build.log. Cảnh báo của code CubeMX/HAL/FreeRTOS không chặn build (nhóm
không được sửa các file đó) nhưng được đếm và in ra; cảnh báo trong App/ là lỗi nhờ -Werror.
Tìm công cụ: xem toolchain.py (biến môi trường NILM_ARM_BIN, NILM_CMAKE, NILM_NINJA).
Mã thoát: 0 = xong, 1 = một bước báo lỗi, 2 = thiếu công cụ.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # "py -I" không tự thêm thư mục của script
import toolchain  # noqa: E402

FW = Path(__file__).resolve().parents[1]
TOOLS = FW / "tools"
PY = [sys.executable, "-I"]
ELF_NAME = "NILM_FW.elf"


def run(cmd: list[str], env: dict | None = None, log: Path | None = None) -> int:
    """Chạy lệnh trong thư mục firmware, in đầu ra (và chép vào log nếu có). Trả mã thoát."""
    print("$ " + " ".join(f'"{c}"' if " " in c else c for c in cmd), flush=True)
    if log is None:
        return subprocess.run(cmd, cwd=FW, env=env).returncode
    with open(log, "a", encoding="utf-8") as f:
        p = subprocess.Popen(cmd, cwd=FW, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace")
        assert p.stdout is not None
        for line in p.stdout:
            sys.stdout.write(line)
            f.write(line)
        return p.wait()


def step(title: str) -> None:
    print(f"\n=== {title} ===", flush=True)


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Build firmware NILM (check_rules → cmake → size_report → C2).")
    ap.add_argument("--preset", choices=("Debug", "Release"), default="Debug")
    ap.add_argument("--analyze", action="store_true", help="thêm -fanalyzer cho App/ (chậm)")
    ap.add_argument("--clean", action="store_true", help="xóa build/<preset> trước khi build")
    ap.add_argument("--no-check", action="store_true", help="bỏ bước 1 (chỉ khi đang sửa dở; không dùng để bàn giao)")
    a = ap.parse_args(argv)
    t0 = time.monotonic()

    try:
        arm_bin, cmake, ninja = toolchain.find_arm_bin(), toolchain.find_cmake(), toolchain.find_ninja()
    except toolchain.ToolError as e:
        print(f"build: {e}")
        return 2
    gcc_ver = subprocess.run([str(toolchain.arm_tool(arm_bin, "gcc")), "-dumpversion"],
                             capture_output=True, text=True).stdout.strip()
    print(f"arm-none-eabi-gcc {gcc_ver}: {arm_bin}\ncmake: {cmake}\nninja: {ninja}")
    env = dict(os.environ)
    env["PATH"] = os.pathsep.join([str(arm_bin), str(ninja.parent), str(cmake.parent), env.get("PATH", "")])

    if a.no_check:
        print("\n=== 1/5 check_rules: BỎ QUA (--no-check) ===")
    else:
        step("1/5 check_rules")
        if run(PY + [str(TOOLS / "check_rules.py")]) != 0:
            return fail("check_rules báo vi phạm (sửa theo docs/04, hoặc RULE-OK(ID): lý do)")

    build_dir = FW / "build" / a.preset
    if a.clean and build_dir.exists():
        if build_dir.resolve().parent != (FW / "build").resolve():
            return fail(f"từ chối xóa {build_dir}: không nằm trong {FW / 'build'}")
        shutil.rmtree(build_dir)
        print(f"đã xóa {build_dir}")
    build_dir.mkdir(parents=True, exist_ok=True)
    log = build_dir / "build.log"
    log.write_text("", encoding="utf-8")

    step(f"2/5 cmake {a.preset}{' + -fanalyzer' if a.analyze else ''}")
    cfg = [str(cmake), "--preset", a.preset, f"-DAPP_ANALYZE={'ON' if a.analyze else 'OFF'}",
           f"-DCMAKE_MAKE_PROGRAM={ninja.as_posix()}"]
    if run(cfg, env, log) != 0:
        return fail(f"cmake configure lỗi (xem {log}; thử --clean)")
    if run([str(cmake), "--build", "--preset", a.preset], env, log) != 0:
        return fail(f"biên dịch lỗi (xem {log})")
    warns = sorted({ln.strip() for ln in log.read_text(encoding="utf-8").splitlines() if "warning:" in ln})

    step("3/5 size_report (C4, B2, C1)")
    if run(PY + [str(TOOLS / "size_report.py"), str(build_dir / ELF_NAME), "--arm-bin", str(arm_bin)]) != 0:
        return fail("size_report báo vi phạm")

    step("4/5 check_rules --callgraph (C2)")
    if run(PY + [str(TOOLS / "check_rules.py"), "--callgraph", str(build_dir)]) != 0:
        return fail("có đệ quy trong App/ (C2)")

    gh = TOOLS / "gen_handover.py"
    if gh.is_file():
        step("5/5 gen_handover")
        if run(PY + [str(gh), "--build-dir", str(build_dir)]) != 0:
            return fail("gen_handover lỗi")
    else:
        print("\n=== 5/5 gen_handover: bỏ qua (chưa có tools/gen_handover.py) ===")

    print(f"\nCảnh báo ngoài App/: {len(warns)}" + (" (xem build.log)" if warns else ""))
    for w in warns[:20]:
        print(f"  {w}")
    print(f"BUILD OK ({a.preset}, {time.monotonic() - t0:.0f} s): {build_dir / ELF_NAME}")
    return 0


def fail(msg: str) -> int:
    print(f"\nBUILD LỖI: {msg}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
