"""So netlist KiCad xuất ra (output/NILM_Board.net, dạng kicadxml) với bảng nối dây trong gen_sch.py.

Chạy: E:\\Kicad\\bin\\kicad-cli.exe sch export netlist --format kicadxml -o output\\NILM_Board.xml NILM_Board.kicad_sch
      py -3.11 scripts\\check_netlist.py
"""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.stdout.reconfigure(encoding="utf-8")
import gen_sch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main():
    tree = ET.parse(ROOT / "output" / "NILM_Board.xml")
    got = {}
    names = {}
    for net in tree.getroot().iter("net"):
        name = net.get("name")
        for node in net.iter("node"):
            got[(node.get("ref"), node.get("pin"))] = name
            names.setdefault(name, []).append(f'{node.get("ref")}.{node.get("pin")}')
    errors = 0
    for c in gen_sch.C:
        for pin, net in c["pins"].items():
            have = got.get((c["ref"], pin))
            ok = have is not None and have.lstrip("/") == net
            if not ok:
                errors += 1
                print(f"SAI  {c['ref']}.{pin}: muốn {net}, có {have}")
    planned = {(c["ref"], p) for c in gen_sch.C for p in c["pins"]}
    for key, name in got.items():
        if key not in planned and not name.startswith("unconnected-"):
            errors += 1
            print(f"THỪA {key[0]}.{key[1]} nằm trong net {name}")
    comps = {c.get("ref"): c for c in tree.getroot().iter("comp")}
    for c in gen_sch.C:
        fp = comps[c["ref"]].findtext("footprint") if c["ref"] in comps else None
        if (fp or "") != c["fp"]:
            errors += 1
            print(f"FOOTPRINT {c['ref']}: muốn {c['fp']}, có {fp}")
    real = {n: v for n, v in names.items() if not n.startswith("unconnected-")}
    print(f"{len(comps)} linh kiện, {len(real)} net có tên, {errors} lỗi")
    for n in sorted(real):
        print(f"  {n:12s} {' '.join(sorted(real[n]))}")
    return errors


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
