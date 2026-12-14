"""cubemx_regen.py — Sinh lại code CubeMX từ NILM_FW.ioc mà không làm mất móc USER CODE (quy tắc A1).

  py -3.11 -I firmware/NILM_FW/tools/cubemx_regen.py              sao lưu → sinh lại → cập nhật baseline → kiểm
  py -3.11 -I firmware/NILM_FW/tools/cubemx_regen.py --dry-run    chỉ in việc sẽ làm

Dùng khi đã sửa NILM_FW.ioc (bằng CubeMX GUI hoặc bằng tay) và cần sinh lại Core/. Nếu lỡ bấm "Generate Code"
trong CubeMX GUI thì vẫn chạy script này (sinh lại lần nữa không hại gì) để baseline A1 theo kịp code mới.

Các bước, dừng ở bước đầu tiên lỗi:
  1. Sao lưu cả thư mục firmware (trừ build/, backup/) vào backup/cubemx_<thời gian>/.
  2. Gọi STM32CubeMX -q với script 3 dòng: config load / project generate / exit.
     KHÔNG thêm "project path/name/toolchain": cùng MainLocation=Core/Src, chúng làm CubeMX ghi đường dẫn
     tuyệt đối vào cmake/stm32cubemx/CMakeLists.txt và bỏ sót sysmem.c, syscalls.c (gặp ngày 12/12/2026).
  3. CubeMX trả về ngay rồi chạy nền (~40 s): đợi nhật ký có "Bye bye". Lỗi nếu có Exception/KO/[ERROR] hoặc
     thiếu "OK" sau "project generate". Kiểm thêm kết quả: đủ file Core/Src cần có, CMakeLists không có đường
     dẫn tuyệt đối.
  4. check_rules.write_baseline(update=True): phần ngoài USER CODE theo code mới; nội dung baseline của các
     vùng USER CODE giữ như cũ, nên các móc đã thêm vẫn bị kiểm.
  5. check_rules: A1 (và mọi quy tắc khác) phải sạch.
Hỏng ở bước 3–5: chép lại từ backup/cubemx_<thời gian>/ rồi xem nhật ký backup/cubemx_<thời gian>.log.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # "py -I" không tự thêm thư mục của script
import check_rules  # noqa: E402
import toolchain  # noqa: E402

FW = Path(__file__).resolve().parents[1]
IOC_NAME = "NILM_FW.ioc"
SKIP_DIRS = ("build", "backup")
TIMEOUT_S = 240
# File CubeMX phải sinh và phải có trong cmake/stm32cubemx/CMakeLists.txt (thiếu sysmem/syscalls: lỗi 12/12/2026).
REQUIRED_CORE = ("main.c", "freertos.c", "sysmem.c", "syscalls.c")
ABS_PATH_RE = re.compile(r"(?<![\w$}])[A-Za-z]:[/\\]")


def make_script(ioc: Path) -> str:
    """Script cho STM32CubeMX -q: đúng 3 lệnh."""
    return f"config load {ioc.as_posix()}\nproject generate\nexit\n"


def scan_log(text: str) -> tuple[bool, list[str]]:
    """(đã chạy xong?, danh sách dòng lỗi). Dòng OptionalMessage_ERROR là thông báo nhập .ioc, vô hại."""
    lines = [ln.strip() for ln in text.splitlines()]
    done = "Bye bye" in lines
    errs = [ln for ln in lines if "OptionalMessage" not in ln
            and ("Exception" in ln or ln == "KO" or "[ERROR]" in ln)]
    if done:
        gen = [k for k, ln in enumerate(lines) if ln == "project generate"]
        if not gen or "OK" not in lines[gen[-1] + 1:]:
            errs.append("không thấy 'OK' sau lệnh 'project generate'")
    return done, errs


def check_generated_tree(fw: Path) -> list[str]:
    """Kiểm kết quả sinh: đủ file cần có trong Core/Src, CMakeLists liệt kê chúng bằng đường dẫn tương đối."""
    errs: list[str] = []
    cm = fw / "cmake" / "stm32cubemx" / "CMakeLists.txt"
    text = cm.read_text(encoding="utf-8", errors="replace") if cm.is_file() else ""
    if not text:
        return [f"thiếu {cm.relative_to(fw).as_posix()}"]
    for f in REQUIRED_CORE:
        if not (fw / "Core" / "Src" / f).is_file():
            errs.append(f"CubeMX không sinh Core/Src/{f}")
        if f"/Core/Src/{f}" not in text:
            errs.append(f"cmake/stm32cubemx/CMakeLists.txt không liệt kê Core/Src/{f}")
    for k, ln in enumerate(text.splitlines(), 1):
        if ABS_PATH_RE.search(ln):
            errs.append(f"cmake/stm32cubemx/CMakeLists.txt:{k}: đường dẫn tuyệt đối '{ln.strip()}'")
    return errs


def backup(fw: Path, stamp: str) -> Path:
    """Chép thư mục firmware (trừ build/, backup/) sang backup/cubemx_<stamp>/. Trả về thư mục đích."""
    dst = fw / "backup" / f"cubemx_{stamp}"
    shutil.copytree(fw, dst, ignore=lambda d, names: [n for n in names if Path(d) == fw and n in SKIP_DIRS
                                                      or n == "__pycache__"])
    return dst


def run_cubemx(cubemx: Path, script: Path, log: Path) -> tuple[bool, list[str]]:
    """Chạy CubeMX, đợi tới "Bye bye" hoặc hết TIMEOUT_S. Gộp stdout + stderr vào log."""
    with open(log, "w", encoding="utf-8", errors="replace") as f:
        proc = subprocess.Popen([str(cubemx), "-q", str(script)], cwd=cubemx.parent, stdout=f,
                                stderr=subprocess.STDOUT)
        t0 = time.monotonic()
        done, errs = False, []
        while time.monotonic() - t0 < TIMEOUT_S:
            time.sleep(2)
            done, errs = scan_log(log.read_text(encoding="utf-8", errors="replace"))
            if done:
                break
        if proc.poll() is None and done:
            proc.wait(timeout=30)
    if not done:
        errs.append(f"CubeMX chưa xong sau {TIMEOUT_S} s (không thấy 'Bye bye')")
    return done, errs


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Sinh lại code CubeMX an toàn (sao lưu, kiểm A1).")
    ap.add_argument("--dry-run", action="store_true", help="chỉ in việc sẽ làm")
    a = ap.parse_args(argv)
    ioc = FW / IOC_NAME
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    try:
        cubemx = toolchain.find_cubemx()
    except toolchain.ToolError as e:
        print(f"cubemx_regen: {e}")
        return 2
    print(f"CubeMX : {cubemx}\n.ioc   : {ioc}\nSao lưu: {FW / 'backup' / ('cubemx_' + stamp)}")
    print("Script :\n  " + make_script(ioc).strip().replace("\n", "\n  "))
    if a.dry_run:
        return 0
    dst = backup(FW, stamp)
    print(f"1/5 đã sao lưu vào {dst}")
    script = FW / "backup" / f"cubemx_{stamp}.txt"
    script.write_text(make_script(ioc), encoding="utf-8")
    log = FW / "backup" / f"cubemx_{stamp}.log"
    print(f"2/5 chạy CubeMX (đợi tới {TIMEOUT_S} s), nhật ký: {log}")
    done, errs = run_cubemx(cubemx, script, log)
    errs += check_generated_tree(FW) if done else []
    if errs:
        print("3/5 LỖI khi sinh code:")
        for e in errs:
            print(f"  {e}")
        print(f"Khôi phục: chép lại từ {dst}")
        return 1
    print("3/5 CubeMX sinh xong, đủ file, đường dẫn tương đối")
    print(f"4/5 {check_rules.write_baseline(FW, update=True)} đã cập nhật (giữ baseline các vùng USER CODE)")
    vs = check_rules.check_tree(FW)
    for x in vs:
        print(f"  {x}")
    print(f"5/5 check_rules: {len(vs)} vi phạm")
    if vs:
        print(f"Móc USER CODE bị mất hoặc sai: sửa theo thông báo, hoặc khôi phục từ {dst}")
        return 1
    print("XONG. Chạy tiếp tools/build.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
