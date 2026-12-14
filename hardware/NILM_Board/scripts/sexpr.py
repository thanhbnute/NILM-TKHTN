"""Bộ đọc/ghi S-expression tối giản cho file KiCad (.kicad_sym, .kicad_sch, .kicad_mod)."""
import re
import uuid as _uuid


class Q(str):
    """Chuỗi có ngoặc kép trong file KiCad."""


_TOKEN = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))', re.S)


def parse(text):
    stack = [[]]
    pos = 0
    n = len(text)
    while pos < n:
        m = _TOKEN.match(text, pos)
        if not m:
            if text[pos:].strip() == "":
                break
            raise ValueError(f"lỗi cú pháp ở vị trí {pos}: {text[pos:pos + 40]!r}")
        pos = m.end()
        if m.group(1):
            stack.append([])
        elif m.group(2):
            done = stack.pop()
            stack[-1].append(done)
        elif m.group(3) is not None:
            s = m.group(3).replace('\\"', '"').replace("\\n", "\n").replace("\\\\", "\\")
            stack[-1].append(Q(s))
        else:
            stack[-1].append(m.group(4))
    return stack[0][0] if len(stack[0]) == 1 else stack[0]


def _atom(x):
    if isinstance(x, Q):
        return '"' + x.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, float):
        s = f"{x:.4f}".rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    return str(x)


def dumps(node, indent=0):
    """Ghi lại theo kiểu KiCad: danh sách ngắn trên 1 dòng, danh sách có con lồng thì xuống dòng."""
    if not isinstance(node, list):
        return _atom(node)
    if not any(isinstance(c, list) for c in node):
        return "(" + " ".join(_atom(c) for c in node) + ")"
    pad = "\t" * (indent + 1)
    head = []
    rest = []
    for c in node:
        if isinstance(c, list) or rest:
            rest.append(c)
        else:
            head.append(c)
    out = "(" + " ".join(_atom(c) for c in head)
    for c in rest:
        if isinstance(c, list) and _flat_short(c):
            out += "\n" + pad + dumps(c, indent + 1)
        else:
            out += "\n" + pad + dumps(c, indent + 1)
    out += "\n" + "\t" * indent + ")"
    return out


def _flat_short(node):
    return not any(isinstance(c, list) for c in node)


def find(node, key):
    """Phần tử con đầu tiên có tên key."""
    for c in node:
        if isinstance(c, list) and c and c[0] == key:
            return c
    return None


def find_all(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def new_uuid():
    return Q(str(_uuid.uuid4()))
