"""Chạy toàn bộ quy trình tạo mạch NILM_Board và xuất file chế tạo. Dừng ngay khi một bước báo lỗi.

Chạy bằng python của KiCad (có module pcbnew), từ thư mục hardware\\NILM_Board:
    E:\\Kicad\\bin\\python.exe scripts\\build_all.py

Các bước:
 1. gen_lib.py      thư viện ký hiệu + footprint (lib/)
 2. gen_sch.py      schematic + file dự án (.kicad_pro, .kicad_dru)
 3. kicad-cli       nâng định dạng schematic, ERC (phải 0 lỗi), xuất netlist
 4. check_netlist   so netlist với bảng nối dây trong gen_sch.py (phải 0 lỗi)
 5. gen_pcb.py      đặt linh kiện, đi dây, đổ đồng, lưu NILM_Board.kicad_pcb
 6. kicad-cli DRC   đổ lại vùng đồng đúng luật, lưu mạch; phải 0 vi phạm, 0 chân chưa nối, 0 lệch schematic
 7. xuất file       output/fab/: bản in ủi B.Cu 1:1, sơ đồ lắp ráp, schematic PDF, Gerber + khoan, ảnh 3D
CẢNH BÁO: bước 2 và 5 GHI ĐÈ schematic và mạch in; mọi chỉnh tay trong KiCad sẽ mất, trừ phần đã chép vào script
(dây 220 V vẽ tay nằm ở USER_HV_TRACKS, vị trí ở PLACE, chữ lụa ở REF_POS trong gen_pcb.py). Đóng KiCad trước khi chạy.
CẢNH BÁO 10/12/2026: schematic và mạch in hiện có chỉnh tay chưa chép vào script (dây 220 V rộng 2,5 mm, J2 jack
PJ-307, J7 dời chỗ; xem đầu gen_pcb.py). Chạy script lúc này sẽ XOÁ các chỉnh tay đó. Bản lưu trước khi đổi J1 sang
ổ C8: backup/2026-12-10_truoc-doi-J1-C8/.
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
OUT = ROOT / "output"
FAB = OUT / "fab"
KICAD_CLI = Path(r"E:\Kicad\bin\kicad-cli.exe")
SCH = "NILM_Board.kicad_sch"
PCB = "NILM_Board.kicad_pcb"
sys.stdout.reconfigure(encoding="utf-8")


def run(title, args, check_text=None):
    print(f"== {title}")
    r = subprocess.run([str(a) for a in args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    tail = [ln for ln in out.strip().splitlines() if ln.strip()][-4:]
    for ln in tail:
        print("   ", ln)
    if r.returncode != 0:
        raise SystemExit(f"LỖI ở bước: {title} (mã {r.returncode})")
    if check_text:
        for bad in check_text:
            if bad in out:
                raise SystemExit(f"LỖI ở bước: {title}: '{bad}'")
    return out


def cli(*args):
    return [KICAD_CLI, *args]


def main():
    py = sys.executable
    OUT.mkdir(exist_ok=True)
    run("1. thư viện", [py, SCRIPTS / "gen_lib.py"])
    run("2. schematic", [py, SCRIPTS / "gen_sch.py"])
    run("3a. nâng định dạng schematic", cli("sch", "upgrade", SCH))
    run("3b. ERC", cli("sch", "erc", "--severity-all", "--exit-code-violations", "-o", OUT / "erc.rpt", SCH))
    run("3c. xuất netlist", cli("sch", "export", "netlist", "--format", "kicadxml", "-o", OUT / "NILM_Board.xml", SCH))
    out = run("4. kiểm netlist", [py, SCRIPTS / "check_netlist.py"])
    if " 0 lỗi" not in out:
        raise SystemExit("LỖI: netlist không khớp bảng nối dây")
    out = run("5. mạch in", [py, SCRIPTS / "gen_pcb.py"])
    if "lỗi: []" not in out:
        raise SystemExit("LỖI: còn net chưa đi dây được")
    run("6. DRC", cli("pcb", "drc", "--schematic-parity", "--severity-all", "--refill-zones", "--save-board",
                     "--exit-code-violations", "-o", OUT / "drc.rpt", PCB))

    if FAB.exists():
        shutil.rmtree(FAB)
    (FAB / "gerber").mkdir(parents=True)
    shutil.copy(OUT / "jumpers.txt", FAB / "DayNoi_W.txt")
    run("7a. bản in ủi B.Cu (1:1, KHÔNG lật, đen trắng, chấm tâm lỗ khoan)",
        cli("pcb", "export", "pdf", "--mode-single", "--layers", "B.Cu,Edge.Cuts", "--black-and-white",
            "--drill-shape-opt", "1", "--scale", "1", "-o", FAB / "NILM_InUi_BCu_1-1.pdf", PCB))
    run("7b. sơ đồ lắp ráp mặt trên (lụa + dây nối F.Cu)",
        cli("pcb", "export", "pdf", "--mode-single", "--layers", "F.Cu,F.SilkS,F.Fab,Edge.Cuts",
            "--drill-shape-opt", "2", "--scale", "0", "-o", FAB / "NILM_LapRap_MatTren.pdf", PCB))
    run("7c. schematic PDF", cli("sch", "export", "pdf", "-o", FAB / "NILM_Schematic.pdf", SCH))
    run("7d. Gerber", cli("pcb", "export", "gerbers", "--layers", "B.Cu,F.Cu,F.SilkS,B.Mask,F.Mask,Edge.Cuts",
                          "-o", FAB / "gerber", PCB))
    run("7e. file khoan + bảng thống kê lỗ",
        cli("pcb", "export", "drill", "--format", "excellon", "--excellon-units", "mm", "--generate-map",
            "--map-format", "pdf", "--generate-report", "--report-path", FAB / "gerber" / "drill_report.txt",
            "-o", FAB / "gerber", PCB))
    for side in ("top", "bottom"):
        run(f"7f. ảnh 3D mặt {side}", cli("pcb", "render", "--side", side, "-w", "1600", "-h", "1100",
                                         "--background", "opaque", "-o", FAB / f"render_{side}.png", PCB))
    print("XONG. File chế tạo ở", FAB)


if __name__ == "__main__":
    main()
