"""Tách document.xml thành các phần tử cấp 1 của <w:body> (p, tbl, sdt, bookmark, sectPr)."""
import re

PAT = re.compile(r'<w:(p|tbl|sdt|bookmarkStart|bookmarkEnd|sectPr)[ >/]')


def tach(d):
    b0 = d.index("<w:body>") + 8
    b1 = d.rindex("</w:body>")
    body = d[b0:b1]
    pos, out = 0, []
    while pos < len(body):
        m = PAT.search(body, pos)
        if not m:
            break
        tag, s = m.group(1), m.start()
        if tag in ("bookmarkStart", "bookmarkEnd"):
            e = body.index(">", s) + 1
        elif tag == "sectPr":
            e = body.index("</w:sectPr>", s) + 11
        else:
            ot, ct = f"<w:{tag}", f"</w:{tag}>"
            k, n = s + 1, 1
            while n:
                a, b = body.find(ot, k), body.find(ct, k)
                while a != -1 and body[a + len(ot)] not in " >":
                    a = body.find(ot, a + 1)
                if a != -1 and a < b:
                    n, k = n + 1, a + 1
                else:
                    n, k = n - 1, b + 1
            e = k - 1 + len(ct)
        assert body[pos:s].strip() == "", (pos, s, body[pos:s][:200])
        out.append(body[s:e])
        pos = e
    assert body[pos:].strip() == ""
    return d[:b0], out, d[b1:]


def chu(x):
    return "".join(re.findall(r'<w:t(?: [^>]*)?>([^<]*)</w:t>', x))
