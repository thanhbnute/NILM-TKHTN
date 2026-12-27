"""Sửa công thức tích phân/tổng (∫, ∑) bị Google Docs làm hỏng khi lưu file .docx.

Lỗi: Google Docs lưu phần tử n-ary (m:nary) mà không có ô thân <m:e>; phần thân (vd "v(t) i(t) dt") bị đặt
ngay sau dấu ∫/∑. Word hiện một ô chấm chấm trống sau dấu ∫/∑ (ô trống không in ra PDF nên dễ bỏ sót).

Cách sửa: với mỗi m:nary thiếu <m:e>, chuyển các phần tử đứng sau nó (cùng cấp) vào một <m:e> mới, dừng ở dấu
",", "=", "+", "−", "≈" đầu tiên nằm ngoài ngoặc [ ] ( ) viết dạng chữ. Ví dụ: "∫ v(t) i(t) dt" → thân là cả cụm;
"∑ aᵢ(t) Pᵢ + e(t)" → thân là "aᵢ(t) Pᵢ"; "∫ v(t − τ) i(t) dt = VI cos(ωτ − θ)" → thân dừng trước "=".

Chạy:  py -3.11 -I docs/bao_cao/sua_cong_thuc.py <vào.docx> <ra.docx>
In ra từng công thức đã sửa, thân đặt trong { }. Đọc lại bản in ra rồi mở file trong Word để kiểm.
"""
import copy
import re
import sys
import zipfile

from lxml import etree

M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"m": M, "w": W}
TERM = ",=+−≈"


def _ln(el):
    return etree.QName(el).localname if isinstance(el.tag, str) else ""


def _show(el):
    """Dạng chữ của công thức, thân n-ary đặt trong { }."""
    out = []
    for node in el:
        k = _ln(node)
        if k == "r":
            out.append("".join(node.itertext()))
        elif k == "nary":
            chr_el = node.find("m:naryPr/m:chr", NS)
            out.append(chr_el.get(f"{{{M}}}val") if chr_el is not None else "∫")
            e = node.find("m:e", NS)
            out.append("{" + (_show(e) if e is not None else "") + "}")
        elif k in ("naryPr", "rPr", "ctrlPr", "fPr", "dPr", "radPr", "sSubPr", "sSupPr", "sSubSupPr", "funcPr"):
            continue
        else:
            out.append(_show(node) if len(node) else "".join(node.itertext()))
    return "".join(out)


def _fix_nary(nary):
    parent = nary.getparent()
    sibs = list(parent)[parent.index(nary) + 1:]
    body, depth = [], 0
    for s in sibs:
        if _ln(s) != "r":
            body.append(s)
            continue
        t = s.find("m:t", NS)
        if t is None:
            body.append(s)
            continue
        txt = t.text or ""
        cut = None
        for i, ch in enumerate(txt):
            if ch in "[(":
                depth += 1
            elif ch in "])":
                depth -= 1
            elif depth <= 0 and ch in TERM:
                cut = i
                break
        if cut is None:
            body.append(s)
            continue
        head = txt[:cut].rstrip()
        if head.strip():
            new = copy.deepcopy(s)
            new.find("m:t", NS).text = head
            s.addprevious(new)
            body.append(new)
            t.text = txt[len(head):]
        break
    if not body:
        return False
    e = etree.SubElement(nary, f"{{{M}}}e")
    for b in body:
        e.append(b)          # lxml: append chuyển phần tử khỏi chỗ cũ
    return True


def fix_xml(doc):
    """Trả về (document.xml đã sửa, danh sách công thức đã sửa dạng chữ)."""
    report = []

    def one(m):
        root = etree.fromstring(f'<root xmlns:m="{M}" xmlns:w="{W}">{m.group(0)}</root>')
        n = 0
        for nary in list(root.iter(f"{{{M}}}nary")):
            if nary.find("m:e", NS) is None and _fix_nary(nary):
                n += 1
        if not n:
            return m.group(0)
        report.append(_show(root[0]))
        s = etree.tostring(root, encoding="unicode")
        return s[s.index(">") + 1:s.rindex("</root>")]

    out = re.sub(r"<m:oMath>.*?</m:oMath>", one, doc, flags=re.S)
    return out, report


def main():
    src, dst = sys.argv[1], sys.argv[2]
    zin = zipfile.ZipFile(src)
    doc = zin.read("word/document.xml").decode("utf-8")
    new, report = fix_xml(doc)
    sys.stdout.reconfigure(encoding="utf-8")
    for r in report:
        print("  " + r)
    print(f"đã sửa {len(report)} công thức")
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = new.encode("utf-8") if item.filename == "word/document.xml" else zin.read(item.filename)
            zout.writestr(item, data)


if __name__ == "__main__":
    main()
