"""gen_handover.py — Sinh BAN_GIAO.md từ chính code (quy tắc A6: tài liệu không lệch code).

Đọc:
  - khối đầu file 7 trường của mọi .h trong App/ (trừ third_party/) → bảng module;
  - nguyên mẫu hàm public kèm chú thích ngay phía trên → danh sách hàm;
  - App/config/app_tasks.h (X-macro) → bảng task;
  - App/config/app_config.h → bảng hằng số;
  - ngoại lệ RULE-OK (check_rules.collect_exceptions);
  - kích thước build gần nhất (objdump -h trên ELF của --build-dir).

Chạy: py -3.11 -I firmware/NILM_FW/tools/gen_handover.py [--build-dir build/Debug] [--out BAN_GIAO.md]
(build.py gọi ở bước 5/5.)
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_rules  # noqa: E402
import size_report  # noqa: E402
import toolchain  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIELDS = check_rules.FIELDS
LAYER_ORDER = {name: k for k, name in enumerate(check_rules.LAYERS)}
ELF_NAME = "NILM_FW.elf"


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def parse_header_block(text: str) -> tuple[str, dict[str, str]]:
    """Khối đầu file: trả (mô tả sau dấu —, {trường: nội dung đã nối dòng})."""
    m = re.match(r"\s*/\*(.*?)\*/", text, re.S)
    if not m:
        return "", {}
    lines = [re.sub(r"^\s*\*?\s?", "", ln) for ln in m.group(1).split("\n")]
    first = lines[0].strip()
    desc = first.split("—", 1)[1].strip() if "—" in first else first
    fields: dict[str, str] = {}
    cur = None
    field_re = re.compile(r"^(" + "|".join(re.escape(f) for f in FIELDS) + r")\s*:\s*(.*)$")
    for ln in lines[1:]:
        fm = field_re.match(ln.strip())
        if fm:
            cur = fm.group(1)
            fields[cur] = fm.group(2).strip()
        elif cur and ln.strip():
            fields[cur] = _norm(fields[cur] + " " + ln.strip())
    return desc, fields


def parse_prototypes(text: str) -> list[tuple[str, str]]:
    """Nguyên mẫu hàm ở mức ngoài cùng của .h: [(chữ ký một dòng, chú thích ngay phía trên)]."""
    lines = text.split("\n")
    out: list[tuple[str, str]] = []
    k = 0
    depth = 0
    in_comment = False
    while k < len(lines):
        ln = lines[k]
        s = ln.strip()
        if in_comment:
            in_comment = "*/" not in s
            k += 1
            continue
        if s.startswith("/*") and "*/" not in s:
            in_comment = True
            k += 1
            continue
        code = re.sub(r"/\*.*?\*/", "", ln)
        if depth == 0 and re.match(r"^[A-Za-z_]", ln) and "(" in code and not re.match(
                r"^(#|typedef\b|static\b|extern\b|struct\b|enum\b|_Static_assert\b|static_assert\b)", s):
            sig = [code.strip()]
            j = k
            while not sig[-1].endswith(";") and not sig[-1].endswith("{") and j + 1 < len(lines):
                j += 1
                sig.append(re.sub(r"/\*.*?\*/", "", lines[j]).strip())
            joined = _norm(" ".join(sig)).replace("( ", "(").replace(" )", ")")
            if joined.endswith(");"):
                out.append((joined, _comment_above(lines, k)))
            k = j + 1
            continue
        depth += code.count("{") - code.count("}")
        k += 1
    return out


def _comment_above(lines: list[str], k: int) -> str:
    j = k - 1
    if j < 0 or not lines[j].strip().endswith("*/"):
        return ""
    buf = [lines[j]]
    while "/*" not in lines[j] and j > 0:
        j -= 1
        buf.insert(0, lines[j])
    body = "\n".join(buf)
    body = body[body.index("/*") + 2: body.rindex("*/")]
    return _norm(" ".join(re.sub(r"^\s*\*?\s?", "", ln) for ln in body.split("\n")))


TASK_RE = re.compile(r'X\(\s*(\w+)\s*,\s*"([^"]+)"\s*,\s*(\w+)\s*,\s*(\w+)\s*,\s*(\d+)U?\s*\)')


def parse_tasks(text: str) -> list[dict]:
    return [{"id": m.group(1), "name": m.group(2), "fn": m.group(3), "prio": m.group(4), "words": int(m.group(5))}
            for m in TASK_RE.finditer(text)]


DEFINE_RE = re.compile(r"^#define\s+(\w+)\s+(.+?)\s*(?:/\*\s*(.*?)\s*\*/)?\s*$")


def parse_constants(text: str) -> list[tuple[str, str, str]]:
    out = []
    for ln in text.split("\n"):
        m = DEFINE_RE.match(ln.strip())
        if m:
            out.append((m.group(1), m.group(2).strip(), (m.group(3) or "").strip()))
    return out


def _cell(s: str) -> str:
    return s.replace("|", "\\|")


def module_headers(root: Path) -> list[Path]:
    app = root / "App"
    hs = [p for p in app.rglob("*.h") if p.relative_to(app).parts[0] in check_rules.LAYERS]
    return sorted(hs, key=lambda p: (LAYER_ORDER[p.relative_to(app).parts[0]], p.name))


def render(root: Path, size_text: str, exceptions: list) -> str:
    """Nội dung BAN_GIAO.md."""
    out = ["# BAN_GIAO — firmware NILM (sinh tự động, không sửa tay)", "",
           "Sinh bởi `tools/gen_handover.py` từ khối đầu file `.h`, `app_tasks.h`, `app_config.h` và kết quả build.",
           "Quy tắc và cách đọc: `docs/04_QuyTac_Firmware.md`.", ""]
    out += ["## 1. Kích thước build gần nhất", "", "```", size_text.strip(), "```", ""]

    heads = module_headers(root)
    out += ["## 2. Bảng module", "", "| Lớp | File | Mô tả | Gọi từ | Dùng chung |", "|---|---|---|---|---|"]
    parsed = []
    for p in heads:
        text = check_rules.read_text(p)
        desc, fields = parse_header_block(text)
        parsed.append((p, text, desc, fields))
        layer = p.relative_to(root / "App").parts[0]
        out.append(f"| {layer} | `{p.name}` | {_cell(desc)} | {_cell(fields.get('Gọi từ', ''))} | "
                   f"{_cell(fields.get('Dùng chung', ''))} |")
    out.append("")

    out += ["## 3. Chi tiết từng module", ""]
    for p, text, desc, fields in parsed:
        out += [f"### `{p.relative_to(root).as_posix()}` — {desc}", ""]
        for f in FIELDS:
            out.append(f"- **{f}:** {fields.get(f, '(thiếu)')}")
        protos = parse_prototypes(text)
        if protos:
            out += ["", "Hàm public:", ""]
            for sig, cmt in protos:
                out.append(f"- `{sig}`" + (f" — {cmt}" if cmt else ""))
        out.append("")

    cfg = root / "App" / "config"
    tasks = parse_tasks(check_rules.read_text(cfg / "app_tasks.h")) if (cfg / "app_tasks.h").is_file() else []
    out += ["## 4. Task (App/config/app_tasks.h)", "",
            "| Task | Hàm vào | Ưu tiên CMSIS | Ngăn xếp (word) | Ngăn xếp (B) |", "|---|---|---|---|---|"]
    for t in tasks:
        out.append(f"| {t['name']} | `{t['fn']}` | {t['prio']} | {t['words']} | {t['words'] * 4} |")
    out += ["", f"Tổng ngăn xếp task: {sum(t['words'] for t in tasks) * 4} B.", ""]

    consts = parse_constants(check_rules.read_text(cfg / "app_config.h")) if (cfg / "app_config.h").is_file() else []
    out += ["## 5. Hằng số (App/config/app_config.h)", "", "| Tên | Giá trị | Ghi chú |", "|---|---|---|"]
    for name, val, cmt in consts:
        if name.endswith("_H"):
            continue
        out.append(f"| `{name}` | `{_cell(val)}` | {_cell(cmt)} |")
    out.append("")

    out += ["## 6. Ngoại lệ RULE-OK", ""]
    if exceptions:
        out += ["| Quy tắc | Vị trí | Lý do |", "|---|---|---|"]
        for v in exceptions:
            out.append(f"| {v.rule} | `{v.path}:{v.line}` | {_cell(v.msg)} |")
    else:
        out.append("Không có ngoại lệ nào.")
    out.append("")
    return "\n".join(out)


def size_text_for(build_dir: Path | None) -> str:
    if build_dir is None:
        return "(không có --build-dir)"
    elf = build_dir / ELF_NAME
    if not elf.is_file():
        return f"(chưa có {elf})"
    try:
        arm_bin = toolchain.find_arm_bin()
        sec = subprocess.run([str(toolchain.arm_tool(arm_bin, "objdump")), "-h", str(elf)],
                             capture_output=True, text=True, check=True).stdout
    except (toolchain.ToolError, OSError, subprocess.CalledProcessError) as e:
        return f"(không đọc được {elf}: {e})"
    u = size_report.usage(size_report.parse_sections(sec))
    return size_report.report(f"{build_dir.name}/{ELF_NAME}", u, [])


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Sinh BAN_GIAO.md từ code App/.")
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--build-dir", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    out = a.out or (a.root / "BAN_GIAO.md")
    md = render(a.root, size_text_for(a.build_dir), check_rules.collect_exceptions(a.root))
    out.write_text(md + "\n", encoding="utf-8", newline="\n")
    print(f"gen_handover: {out} ({len(md.splitlines())} dòng)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
