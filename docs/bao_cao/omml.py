"""Dựng công thức Word (OMML) từ vài hàm nhỏ, không cần pandoc hay LaTeX.

Mỗi hàm trả chuỗi XML OMML. Tham số là chuỗi (biến, in nghiêng) hoặc list các mảnh đã dựng.
    R("x")        biến in nghiêng           T("sin")      chữ đứng (hàm, số, đơn vị)    TXT("tổng")   chữ tiếng Việt trong công thức
    F(a, b)       phân số a/b                SUB(a, b)     a chỉ số dưới b
    SUP(a, b)     a mũ b                     SUBSUP(a,b,c) a dưới b trên c
    SQRT(a)       căn bậc hai                SUM(lo,hi,a)  tổng có cận
    INT(lo,hi,a)  tích phân có cận           PAR(a)        (a)
    ABS(a)        |a|
"""
from xml.sax.saxutils import escape

M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_FONT = '<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/></w:rPr>'


def _x(a):
    """Chuỗi thường → biến in nghiêng; mảnh OMML đã dựng (bắt đầu bằng "<m:") → giữ nguyên; list → nối từng phần."""
    if isinstance(a, str):
        return a if a.startswith("<m:") else R(a)
    return "".join(_x(i) for i in a)


def R(t):
    return f'<m:r>{_FONT}<m:t xml:space="preserve">{escape(t)}</m:t></m:r>'


def T(t):
    return f'<m:r><m:rPr><m:sty m:val="p"/></m:rPr>{_FONT}<m:t xml:space="preserve">{escape(t)}</m:t></m:r>'


def TXT(t):
    """Chữ thường đứng (Times New Roman), dùng cho chữ tiếng Việt trong công thức: giữ dấu và khoảng trắng."""
    return ('<m:r><m:rPr><m:nor/></m:rPr><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/>'
            f'</w:rPr><m:t xml:space="preserve">{escape(t)}</m:t></m:r>')


def F(a, b):
    return f"<m:f><m:num>{_x(a)}</m:num><m:den>{_x(b)}</m:den></m:f>"


def SUB(a, b):
    return f"<m:sSub><m:e>{_x(a)}</m:e><m:sub>{_x(b)}</m:sub></m:sSub>"


def SUP(a, b):
    return f"<m:sSup><m:e>{_x(a)}</m:e><m:sup>{_x(b)}</m:sup></m:sSup>"


def SUBSUP(a, b, c):
    return f"<m:sSubSup><m:e>{_x(a)}</m:e><m:sub>{_x(b)}</m:sub><m:sup>{_x(c)}</m:sup></m:sSubSup>"


def SQRT(a):
    return f'<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/><m:e>{_x(a)}</m:e></m:rad>'


def _nary(ch, loc, lo, hi, a):
    hide = '<m:supHide m:val="1"/>' if hi == "" else ""   # cận trên rỗng: ẩn ô trống
    return (f'<m:nary><m:naryPr><m:chr m:val="{ch}"/><m:limLoc m:val="{loc}"/>{hide}</m:naryPr>'
            f"<m:sub>{_x(lo)}</m:sub><m:sup>{_x(hi) if hi != '' else ''}</m:sup><m:e>{_x(a)}</m:e></m:nary>")


def SUM(lo, hi, a):
    return _nary("∑", "undOvr", lo, hi, a)


def INT(lo, hi, a):
    return _nary("∫", "subSup", lo, hi, a)


def _d(a, beg, end):
    return (f'<m:d><m:dPr><m:begChr m:val="{escape(beg)}"/><m:endChr m:val="{escape(end)}"/></m:dPr>'
            f"<m:e>{_x(a)}</m:e></m:d>")


def PAR(a):
    return _d(a, "(", ")")


def ABS(a):
    return _d(a, "|", "|")


def omath(parts):
    """Phần tử <m:oMath> hoàn chỉnh (chuỗi XML có khai báo namespace)."""
    return f'<m:oMath xmlns:m="{M}" xmlns:w="{W}">{_x(parts)}</m:oMath>'
