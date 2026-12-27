"""Dựng báo cáo rút gọn (~20 trang thân bài) từ BaoCao_NILM.docx đã giải nén.

Giữ nguyên: bìa → danh mục từ viết tắt (phần tử 0–83), tài liệu tham khảo và phụ lục (387 → hết).
Thêm phần KẾ HOẠCH VÀ PHÂN CÔNG CÔNG VIỆC trước mục lục (dữ liệu ở ke_hoach.py, Gantt do ve_gantt.py vẽ),
thay cho bảng phân công mẫu.
Thay thân bài cũ (Chương 1 → 9) bằng: Chương 1 Giới thiệu, Chương 2 Cơ sở lý thuyết, Chương 3 Thiết kế hệ thống,
Kết luận. Công thức dùng lại đoạn OMML cũ (chỉ đổi số), hình cũ dùng lại rId, lưu đồ gọn lấy từ thư mục hình.
Dựng lại mục lục, danh mục hình, danh mục bảng; số trang lấy từ tệp do word_bm.ps1 xuất (lần chạy thứ hai).

Chạy: py -3.11 -I dung_bao_cao.py <thư_mục_gốc> <thư_mục_ra> <thư_mục_hình> [so_trang.txt]
"""
import os
import re
import shutil
import sys

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from khung import chu, tach  # noqa: E402

GOC, X, HINH = sys.argv[1:4]
PAGES = {}
if len(sys.argv) > 4 and os.path.exists(sys.argv[4]):
    for line in open(sys.argv[4], encoding="utf-8-sig"):
        parts = line.rstrip("\r\n").split("\t")
        if parts[0] == "#H" and len(parts) >= 3:
            PAGES.setdefault("H:" + parts[2], parts[1])
        elif len(parts) == 2:
            PAGES[parts[0]] = parts[1]


def la_ma(n):
    """Số trang phần đầu (trước Chương 1) in bằng số La Mã thường."""
    out = ""
    for v, c in ((10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
        while n >= v:
            out, n = out + c, n - v
    return out


for _k in list(PAGES):
    if "_KH_" in _k and PAGES[_k].isdigit():
        PAGES[_k] = la_ma(int(PAGES[_k]))

if os.path.exists(X):
    shutil.rmtree(X)
shutil.copytree(GOC, X)
DOC = os.path.join(X, "word", "document.xml")
RELS = os.path.join(X, "word", "_rels", "document.xml.rels")
d = open(DOC, encoding="utf-8").read()
rels = open(RELS, encoding="utf-8").read()
HEAD, E, TAIL = tach(d)
assert chu(E[87]) == "CHƯƠNG 1. GIỚI THIỆU" and chu(E[387]) == "TÀI LIỆU THAM KHẢO", "sai bố cục tài liệu gốc"
assert chu(E[44]) == "MỤC LỤC" and chu(E[46]) == "DANH MỤC HÌNH ẢNH" and chu(E[61]) == "DANH MỤC BẢNG"

# ------------------------------------------------------------------------------------------------ tiện ích
_pid = [0x6A000001]


def pid():
    v = "%08X" % _pid[0]
    _pid[0] += 1
    return v


def set_pid(x):
    return re.sub(r'w14:paraId="[0-9A-F]+"', lambda m: f'w14:paraId="{pid()}"', x)


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def set_text(p, text):
    assert p.count('<w:t xml:space="preserve">') == 1, p[:300]
    return re.sub(r'(<w:t xml:space="preserve">)[^<]*(</w:t>)', lambda m: m.group(1) + esc(text) + m.group(2), p)


P_OPEN = ('<w:p w:rsidR="00000000" w:rsidDel="00000000" w:rsidP="00000000" w:rsidRDefault="00000000" '
          'w:rsidRPr="00000000" w14:paraId="{}">')


def runs(text, rpr=""):
    """Chữ thường; _{...} là chỉ số dưới, ^{...} là chỉ số trên."""
    out, pos = [], 0
    for m in re.finditer(r'([_^])\{([^}]*)\}', text):
        if m.start() > pos:
            out.append(("", text[pos:m.start()]))
        out.append(("subscript" if m.group(1) == "_" else "superscript", m.group(2)))
        pos = m.end()
    if pos < len(text):
        out.append(("", text[pos:]))
    xml = []
    for va, t in out:
        v = rpr + (f'<w:vertAlign w:val="{va}"/>' if va else "")
        xml.append(f'<w:r><w:rPr>{v}<w:rtl w:val="0"/></w:rPr><w:t xml:space="preserve">{esc(t)}</w:t></w:r>')
    return "".join(xml)


def para(text, ppr='<w:pPr><w:rPr/></w:pPr>', rpr=""):
    return P_OPEN.format(pid()) + ppr + runs(text, rpr) + "</w:p>"


def body(text):
    return para(text)


def item(text):
    return para("–  " + text, '<w:pPr><w:spacing w:after="60" w:lineRule="auto"/>'
                               '<w:ind w:left="567" w:hanging="340"/><w:rPr/></w:pPr>')


HEADS = []
_bm = [1000]


def heading(level, text, first=False):
    _bm[0] += 1
    bm = f"_heading=h.bc20n{_bm[0]}"
    style = {1: "Heading1", 2: "Heading2", 3: "Heading3"}[level]
    pb = '<w:pageBreakBefore w:val="0"/>' if first else ""
    HEADS.append((level, text, bm))
    return (P_OPEN.format(pid()) + f'<w:pPr><w:pStyle w:val="{style}"/>{pb}<w:rPr/></w:pPr>'
            f'<w:bookmarkStart w:colFirst="0" w:colLast="0" w:name="{bm}" w:id="{_bm[0]}"/>'
            f'<w:bookmarkEnd w:id="{_bm[0]}"/>' + runs(text) + "</w:p>")


CAPS = []
_cb = [1200]


def caption(text, table=False):
    m = re.match(r'(Hình|Bảng) (\w+)\.(\d+) ', text)
    assert m and (m.group(1) == "Bảng") == table, text
    kind = "bang" if table else "hinh"
    name = f"_dm_{kind}_{m.group(2)}_{m.group(3)}"
    assert name not in [c[2] for c in CAPS], name
    _cb[0] += 1
    p = set_pid(E[164] if table else E[184])
    p, n = re.subn(r'w:name="_dm_[^"]+" w:id="\d+"', f'w:name="{name}" w:id="{_cb[0]}"', p)
    assert n == 1
    p = re.sub(r'<w:bookmarkEnd w:id="\d+"/>', f'<w:bookmarkEnd w:id="{_cb[0]}"/>', p)
    CAPS.append((kind, text, name))
    return set_text(p, text)


_doc = [300]
_rid = [0]


def img_rid(rid, media, w_cm, h_cm):
    _doc[0] += 1
    cx, cy = int(round(w_cm * 360000)), int(round(h_cm * 360000))
    p = set_pid(E[183])
    p = re.sub(r'<wp:extent cx="\d+" cy="\d+"/>', f'<wp:extent cx="{cx}" cy="{cy}"/>', p)
    p = re.sub(r'<a:ext cx="\d+" cy="\d+"/>', f'<a:ext cx="{cx}" cy="{cy}"/>', p)
    p = re.sub(r'<wp:docPr id="\d+" name="[^"]*"/>', f'<wp:docPr id="{_doc[0]}" name="{media}"/>', p)
    p = re.sub(r'<pic:cNvPr id="0" name="[^"]*"/>', f'<pic:cNvPr id="0" name="{media}"/>', p)
    p = re.sub(r'r:embed="[^"]+"', f'r:embed="{rid}"', p)
    print(f"  hình {media}: {w_cm:.1f} x {h_cm:.1f} cm")
    return p


def img_old(idx, w_cm):
    s = E[idx]
    rid = re.search(r'r:embed="([^"]+)"', s).group(1)
    cx, cy = map(int, re.search(r'<wp:extent cx="(\d+)" cy="(\d+)"/>', s).groups())
    name = re.search(r'name="([^"]+)"', re.search(r'<wp:docPr [^>]*/>', s).group(0)).group(1)
    return img_rid(rid, name, w_cm, w_cm * cy / cx)


def img_new(fname, max_w=16.0):
    global rels
    src = os.path.join(HINH, fname)
    shutil.copyfile(src, os.path.join(X, "word", "media", fname))
    _rid[0] += 1
    rid = f"rIdBc{_rid[0]}"
    assert rid not in rels
    rels = rels.replace("</Relationships>",
                        f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                        f'relationships/image" Target="media/{fname}"/></Relationships>')
    wpx, hpx = Image.open(src).size
    w_cm, h_cm = wpx / 200 * 2.54, hpx / 200 * 2.54
    k = min(max_w / w_cm, 1.0)
    return img_rid(rid, fname, w_cm * k, h_cm * k)


def eq(idx, old, new):
    p = set_pid(E[idx])
    tags = re.findall(r'<w:t xml:space="preserve">\((\d+\.\d+)\)</w:t>', p)
    assert tags == [old], (idx, tags, old)
    return p.replace(f'<w:t xml:space="preserve">({old})</w:t>', f'<w:t xml:space="preserve">({new})</w:t>')


def eq2(i1, old1, i2, old2, new):
    """Gộp công thức i2 vào cùng dòng với i1 (cách nhau dấu phẩy), một số thứ tự."""
    p = eq(i1, old1, new)
    q = E[i2]
    assert re.findall(r'<w:t xml:space="preserve">\((\d+\.\d+)\)</w:t>', q) == [old2]
    m = re.search(r'<m:oMath>.*</m:oMath>', q, re.S)
    sep = ('<w:r><w:rPr><w:rFonts w:ascii="Cambria Math" w:cs="Cambria Math" w:eastAsia="Cambria Math" '
           'w:hAnsi="Cambria Math"/><w:rtl w:val="0"/></w:rPr><w:t xml:space="preserve">,    </w:t></w:r>')
    k = p.rindex("</m:oMath>") + len("</m:oMath>")
    return p[:k] + sep + m.group(0) + p[k:]


def ph(text):
    return set_text(set_pid(E[244]), text)


def empty():
    return set_pid(E[166])


TBLPR = re.search(r'<w:tblPr>.*?</w:tblPr>', E[165], re.S).group(0)
FONT = ('<w:rFonts w:ascii="Times New Roman" w:cs="Times New Roman" w:eastAsia="Times New Roman" '
        'w:hAnsi="Times New Roman"/>')


def cell_p(text, header, align, keep=False, sz=22):
    rpr = FONT + ('<w:b w:val="1"/><w:bCs w:val="1"/>' if header else '<w:b w:val="0"/><w:bCs w:val="0"/>')
    rpr += f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>'
    ppr = ('<w:pPr>' + ('<w:keepNext w:val="1"/>' if keep else '') + '<w:keepLines w:val="0"/><w:widowControl w:val="0"/><w:spacing w:after="0" w:line="276" '
           f'w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="{align}"/><w:rPr/></w:pPr>')
    return P_OPEN.format(pid()) + ppr + runs(text, rpr) + "</w:p>"


def table(widths, header, rows, align=None, keep=False, sz=22, bold_rows=(), shade_rows=()):
    """Ô là chuỗi hoặc (chuỗi, số cột gộp); bold_rows, shade_rows là chỉ số hàng dữ liệu."""
    assert abs(sum(widths) - 9354) <= 1, sum(widths)
    align = align or ["left"] * len(widths)

    def tc(w, text, hd, al, kp=False, span=1, shade=False):
        pr = f'<w:tcW w:w="{w}" w:type="dxa"/>' + (f'<w:gridSpan w:val="{span}"/>' if span > 1 else "")
        pr += '<w:shd w:val="clear" w:color="auto" w:fill="EDEDED"/>' if shade else ""
        return f'<w:tc><w:tcPr>{pr}</w:tcPr>{cell_p(text, hd, al, kp, sz)}</w:tc>'

    def row_cells(r, hd, kp, shade, center=False):
        out, ci = [], 0
        for c in r:
            t, span = c if isinstance(c, tuple) else (c, 1)
            out.append(tc(sum(widths[ci:ci + span]), t, hd, "center" if center else align[ci], kp, span, shade))
            ci += span
        assert ci == len(widths), r
        return "".join(out)

    out = ["<w:tbl>", TBLPR, "<w:tblGrid>" + "".join(f'<w:gridCol w:w="{w}"/>' for w in widths) + "</w:tblGrid>"]
    out.append('<w:tr><w:trPr><w:cantSplit w:val="1"/><w:tblHeader w:val="1"/></w:trPr>'
               + row_cells(header, True, keep, False, True) + "</w:tr>")
    for j, r in enumerate(rows):
        kp = keep and j < len(rows) - 1
        out.append('<w:tr><w:trPr><w:cantSplit w:val="1"/></w:trPr>'
                   + row_cells(r, j in bold_rows, kp, j in shade_rows) + "</w:tr>")
    out.append("</w:tbl>")
    return "".join(out)


def tbl(cap, widths, header, rows, align=None, keep=False, **kw):
    return [caption(cap, table=True), table(widths, header, rows, align, keep, **kw), empty()]


def khung_anh(text, h_cm=6.5, w=8504):
    """Khung nét đứt để nhóm dán ảnh vào (1 ô bảng, cao cố định)."""
    rpr = '<w:i w:val="1"/><w:iCs w:val="1"/><w:color w:val="808080"/><w:sz w:val="24"/><w:szCs w:val="24"/>'
    p = para(text, '<w:pPr><w:keepNext w:val="1"/><w:spacing w:after="0" w:line="276" w:lineRule="auto"/>'
                   '<w:ind w:firstLine="0"/><w:jc w:val="center"/><w:rPr/></w:pPr>', rpr)
    bd = "".join(f'<w:{s} w:val="dashed" w:sz="6" w:space="0" w:color="808080"/>'
                 for s in ("top", "left", "bottom", "right"))
    tp = (f'<w:tblPr><w:tblW w:w="{w}" w:type="dxa"/><w:jc w:val="center"/><w:tblBorders>{bd}</w:tblBorders>'
          '<w:tblLayout w:type="fixed"/><w:tblLook w:val="0000"/></w:tblPr>')
    return (f'<w:tbl>{tp}<w:tblGrid><w:gridCol w:w="{w}"/></w:tblGrid><w:tr><w:trPr><w:cantSplit w:val="1"/>'
            f'<w:trHeight w:val="{int(h_cm * 567)}" w:hRule="exact"/></w:trPr><w:tc><w:tcPr><w:tcW w:w="{w}" '
            f'w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>{p}</w:tc></w:tr></w:tbl>')


# ------------------------------------------------------------------------------------------------ kế hoạch
import ke_hoach as KHD  # noqa: E402

assert chu(E[84]) == "BẢNG PHÂN CÔNG CÔNG VIỆC" and "<w:sectPr>" in E[86]


def tieu_de_nho(text):
    return para(text, '<w:pPr><w:keepNext w:val="1"/><w:spacing w:before="120" w:after="60"/>'
                      '<w:ind w:firstLine="0"/><w:rPr/></w:pPr>', '<w:b w:val="1"/><w:bCs w:val="1"/>')


KH = [set_text(set_pid(E[84]), "KẾ HOẠCH VÀ PHÂN CÔNG CÔNG VIỆC")]
k = KH.append
k(body("Nhóm có 3 thành viên; mỗi người phụ trách chính một phần và hỗ trợ ở các việc ghép (Bảng KH.1). Trong báo cáo, "
       "thành viên được gọi theo vai trò TV1, TV2, TV3."))
KH += tbl("Bảng KH.1 Vai trò và phân công", [1800, 1900, 4454, 1200],
          ["Vai trò", "Thành viên", "Phụ trách chính", "Mức độ hoàn thành"], [
    ["TV1 – Phần cứng", "[điền tên]", "Mua linh kiện, mô phỏng, mạch đo trên breadboard, vẽ và làm mạch in, an toàn "
                                      "điện, hiệu chuẩn, vỏ hộp", "[…%]"],
    ["TV2 – Firmware", "[điền tên]", "Cấu hình ngoại vi, lấy mẫu và tính toán, FreeRTOS, OLED và nút, lưu flash, đồng "
                                     "hồ thời gian thực, driver PZEM, chuyển thuật toán sang C", "[…%]"],
    ["TV3 – Thuật toán, báo cáo", "[điền tên]", "Công cụ Python thu dữ liệu và so với PZEM, thu dữ liệu thiết bị, phát "
                                                "hiện sự kiện, kNN, biểu giá, báo cáo, slide, video", "[…%]"],
], ["left", "center", "left", "center"])

k(tieu_de_nho("1. Quy ước làm việc nhóm"))
k(body("Để 3 người làm song song mà khi ghép lại không vỡ, nhóm thống nhất các quy ước ở Bảng KH.2 từ ngày 5/12 "
       "(việc 1.2.3)."))
KH += tbl("Bảng KH.2 Quy ước làm việc nhóm", [2200, 7154], ["Quy ước", "Nội dung"], [
    ["Giao diện chung MeasFrame", "Phần đo (mạch tự làm hoặc PZEM) chỉ có nhiệm vụ trả về khung đo MeasFrame mỗi "
                                  "20 ms; phần nhận dạng chỉ đọc MeasFrame. Nhờ ranh giới này phần cứng, firmware và "
                                  "thuật toán làm song song, và đổi nguồn số liệu không phải sửa phần nhận dạng."],
    ["Mã dùng chung", "Chức năng FR1–FR9, thông số NFR1–NFR11, ràng buộc RB1–RB4 và ID công việc 3 cấp (Bảng KH.3) "
                      "dùng thống nhất trong tài liệu, nhật ký và báo cáo; mỗi phép thử ghi rõ nó kiểm mã nào."],
    ["Python trước, C sau", "Thuật toán được viết và chỉnh trên Python với dữ liệu thật; bản C trên vi điều khiển phải "
                            "cho kết quả khớp từng bit với vector kiểm tra do mô hình Python sinh ra."],
    ["Quản lý mã nguồn", "Một kho git chung; mỗi đợt tính năng làm trên nhánh riêng, commit sau mỗi buổi, thông điệp "
                         "ghi đợt và số việc (ví dụ nilm-c T3); chỉ gộp vào nhánh chính khi biên dịch sạch và đạt "
                         "toàn bộ phép thử trên máy tính."],
    ["Quy tắc firmware", "34 quy tắc chung: chia lớp, lớp trên chỉ gọi lớp dưới; tên biến kèm đơn vị; mã do CubeMX "
                         "sinh chỉ sửa trong vùng USER CODE. Công cụ build tự kiểm quy tắc, biên dịch, báo dung lượng "
                         "flash, RAM và sinh tài liệu bàn giao."],
    ["Tệp sinh bằng script", "BOM và hình vẽ được tạo bằng script; muốn sửa thì sửa script rồi chạy lại, không sửa "
                             "tay tệp kết quả, để ai chạy lại cũng ra cùng một kết quả."],
    ["An toàn điện", "Không đưa 220 V lên breadboard (vòng 1 dùng hộp biến áp, chỉ đưa 9 VAC ra ngoài); lần đầu cấp "
                     "220 V cho mỗi mạch phải có ít nhất 2 người; không cắm cùng lúc các tải có tổng dòng trên 10 A."],
    ["Họp và mốc kiểm tra", "Họp 15 phút mỗi tối: đã xong gì, mai làm gì, đang vướng gì. Mốc 1 (8/12, P lệch ≤ 5 % "
                            "so với PZEM) quyết định giữ phương án tự làm mạch đo hay chuyển sang PZEM; Mốc 2 (15/12, "
                            "nhận dạng đúng ≥ 80 % trên 5 thiết bị) quyết định giữ hay thu hẹp phạm vi."],
    ["Định nghĩa “xong”", "Một việc chỉ được tính là xong khi đạt checkpoint ghi trong Bảng KH.3 và có bằng chứng (số "
                          "đo, kết quả phép thử, ảnh) lưu trong kho."],
])

k(tieu_de_nho("2. Khung thời gian"))
k(body("Đề tài kéo dài từ 2/12 đến hạn nộp 22/12/2026, chia theo mô hình xoắn ốc 3 vòng [2]: vòng 1 (2–8/12) dựng mô "
       "hình trên breadboard để chứng minh đo đúng, kết thúc ở Mốc 1; vòng 2 (9–15/12) làm mạch in và chạy nhận dạng "
       "trên vi điều khiển, kết thúc ở Mốc 2; vòng 3 (16–22/12) đo kiểm, hoàn thiện và viết báo cáo, có 2 ngày dự "
       "phòng. Đầu mỗi vòng cả nhóm chốt các việc của vòng đó và người làm; việc phụ thuộc việc khác chỉ bắt đầu khi "
       "việc trước đã đạt checkpoint, các việc độc lập chạy song song (ví dụ 2.1 phần cứng, 3.1 firmware và 4.1 công "
       "cụ Python cùng bắt đầu ngày 5/12)."))
k(body("Tiến độ thực tế: vòng 1 và Mốc 1 đúng hạn. Vòng 2 trễ 1 ngày ở khâu làm mạch in và khâu chuyển thuật toán sang "
       "C. Ở vòng 3 nhóm thêm tính năng học bằng nút, làm hết bộ nhớ flash và phải cắt bớt font chữ; phiên thử Mốc 2 "
       "và vỏ hộp vì vậy dời sang sau hạn nộp (phần gạch chéo trên Hình KH.1)."))

k(tieu_de_nho("3. Bảng công việc"))
k(body("Bảng KH.3 chia công việc theo 3 cấp: cấp 1 là phần lớn, cấp 2 là nhóm việc, cấp 3 là việc giao cho một người "
       "hoặc một cặp. Cột “Việc trước” ghi các việc phải đạt checkpoint trước khi bắt đầu. Ngày ghi theo thực tế (sau "
       "24/12 là dự kiến); việc lệch kế hoạch có ghi ngày kế hoạch (KH) và lý do."))


def _span(vs):
    return (min(v[8][0] for v in vs), max(v[8][1] for v in vs))


kh_rows, kh_bold, kh_shade = [], set(), set()
for g in ["1", "2", "3", "4", "5"]:
    vg = [v for v in KHD.VIEC if v[0][0] == g]
    kh_bold.add(len(kh_rows))
    kh_shade.add(len(kh_rows))
    tv = "Cả nhóm" if g in ("1", "5") else {"2": "TV1", "3": "TV2", "4": "TV3"}[g]
    kh_rows.append([g, (KHD.NHOM[g], 3), KHD.ngay(_span(vg)), (tv, 2)])
    for g2 in sorted({v[0][:3] for v in vg}):
        v2 = [v for v in vg if v[0][:3] == g2]
        kh_bold.add(len(kh_rows))
        kh_rows.append([g2, (KHD.NHOM[g2], 3), KHD.ngay(_span(v2)), ("", 2)])
        for v in v2:
            d = KHD.ngay(v[8]) + ("" if v[8] == v[7] else f" (KH {KHD.ngay(v[7])})")
            lam = v[3] + (f" ({v[9]})" if v[9] else "")
            kh_rows.append([v[0], v[2], lam, v[4], d, v[5], ", ".join(v[6]) or "–"])
KH += tbl("Bảng KH.3 Bảng công việc", [700, 1650, 2750, 1750, 1000, 750, 754],
          ["ID", "Công việc", "Cần làm gì", "Checkpoint", "Ngày", "Thực hiện", "Việc trước"], kh_rows,
          ["left", "left", "left", "left", "center", "center", "center"], sz=20, bold_rows=kh_bold,
          shade_rows=kh_shade)

k(tieu_de_nho("4. Biểu đồ Gantt"))
k(body("Hình KH.1 vẽ Bảng KH.3 theo thời gian: thanh xám là kế hoạch, thanh màu là thực tế theo người làm, phần gạch "
       "chéo là trễ hoặc dự kiến; mũi tên nối việc trước với việc sau, nên các việc nối tiếp xếp nối đuôi nhau còn các "
       "việc độc lập nằm song song."))
k(img_new("gantt.png", max_w=16.0))
k(caption("Hình KH.1 Biểu đồ Gantt của đề tài"))

# ------------------------------------------------------------------------------------------------ nội dung
B = []
a = B.append

# ============================ CHƯƠNG 1
a(heading(1, "CHƯƠNG 1. GIỚI THIỆU", first=True))
a(heading(2, "1.1 Đặt vấn đề"))
a(body("Hóa đơn tiền điện của hộ gia đình chỉ cho biết tổng điện năng cả tháng. Người dùng không biết thiết bị nào "
       "tốn điện nhất, còn phòng trọ ở ghép không có cơ sở để chia tiền theo mức sử dụng. Gắn đồng hồ riêng cho từng "
       "thiết bị thì tốn kém và bất tiện."))
a(body("Giám sát tải không xâm nhập (NILM) giải quyết bài toán này bằng cách đo tại một điểm duy nhất rồi tách tổng "
       "tiêu thụ thành từng thiết bị [1]. Mỗi thiết bị khi bật hoặc tắt làm công suất tổng thay đổi một bước có dấu "
       "hiệu riêng; nhận ra dấu hiệu đó là biết thiết bị nào vừa đổi trạng thái. Đề tài đặt toàn bộ phần xử lý trên "
       "một vi điều khiển giá rẻ, không cần Internet: người dùng cắm ổ điện qua thiết bị và đọc kết quả ngay trên "
       "màn hình."))
a(heading(2, "1.2 Mục tiêu và phạm vi"))
a(body("Mục tiêu là chế tạo một thiết bị đặt ở đầu nguồn ổ cắm kéo dài: đo điện áp và dòng điện tại một điểm, nhận ra "
       "thiết bị nào vừa bật hoặc tắt, rồi cộng điện năng và tiền điện riêng cho từng thiết bị. Người dùng học thiết bị "
       "mới ngay trên máy bằng 2 nút và màn hình OLED. Các chức năng cụ thể được định nghĩa ở mục 3.1."))
a(body("Phạm vi: lưới một pha 220 V, dòng tổng đến 10 A; chỉ xét thiết bị loại bật/tắt có bước công suất từ khoảng "
       "20 W; không nhận dạng tổ hợp nhiều thiết bị bật cùng một lúc; tối đa 6 thiết bị học bằng nút, mỗi thiết bị "
       "10 mẫu."))
a(heading(2, "1.3 Ràng buộc và thông số thiết kế"))
a(body("Giảng viên hướng dẫn đặt các ràng buộc sau:"))
a(item("RB1: hạn chế dùng module, tối ưu chi phí và tính đơn dụng."))
a(item("RB2: mạch in 1 mặt làm thủ công, linh kiện xuyên lỗ là chính."))
a(item("RB3: mọi xử lý chạy trên vi điều khiển, không dùng Wi-Fi; giao diện gồm màn hình OLED và 2 nút."))
a(item("RB4: thiết kế theo quy trình từ trên xuống (top-down) 7 bước, phát triển theo mô hình xoắn ốc 3 vòng [2]."))
a(body("Từ nhu cầu của người dùng (biết thiết bị nào tốn điện, chia tiền điện theo thiết bị) và các ràng buộc trên, "
       "nhóm đặt các thông số thiết kế ở Bảng 1.1. Mục 3.4 đánh giá kết quả theo từng thông số và từng ràng buộc."))
B += tbl("Bảng 1.1 Các thông số thiết kế", [1050, 5304, 3000], ["Mã", "Thông số", "Chỉ tiêu"], [
    ["NFR1", "Sai số công suất P so với đồng hồ chuẩn PZEM-004T (tải ≥ 100 W)", "≤ 5 %"],
    ["NFR2", "Sai số V_{rms}; sai số I_{rms} khi I ≥ 0,5 A", "≤ 2 %; ≤ 3 %"],
    ["NFR3", "Tỉ lệ nhận dạng đúng (5 thiết bị, ≥ 20 sự kiện)", "≥ 80 %"],
    ["NFR4", "Tỉ lệ phát hiện sự kiện; số lần báo sai", "≥ 95 %; ≤ 1 lần/giờ"],
    ["NFR5", "Độ trễ hiển thị sau khi tải ổn định", "≤ 3 s"],
    ["NFR6", "Dải đo", "0–10 A, 180–250 V"],
    ["NFR7", "An toàn điện", "Có cầu chì; cách ly cao áp – hạ áp ≥ 6 mm trên mạch in; có vỏ che phần 220 V"],
    ["NFR8", "Chi phí vật tư 1 bộ (không tính dụng cụ)", "≤ 700.000 đ"],
    ["NFR9", "Mạch in", "1 mặt, xuyên lỗ, làm thủ công, ≤ 150 × 100 mm"],
    ["NFR10", "Công suất tự tiêu thụ", "≤ 2 W"],
    ["NFR11", "Điện năng bị mất khi mất điện đột ngột", "≤ 10 phút tích lũy"],
], ["center", "left", "left"])
a(heading(2, "1.4 Bố cục báo cáo"))
a(body("Phần Kế hoạch và phân công công việc ở đầu báo cáo trình bày quy ước làm việc của nhóm, bảng công việc "
       "và tiến độ. Chương 2 tóm tắt cơ sở lý thuyết: NILM, cách đo công suất trên tín hiệu lấy mẫu, thuật toán kNN và FreeRTOS. "
       "Chương 3 định nghĩa các chức năng của hệ thống, trình bày phần cứng theo từng khối (nguồn, đo điện áp, đo dòng "
       "điện, xử lý trung tâm, giao tiếp) và firmware, rồi đánh giá mức đáp ứng các thông số ở Bảng 1.1. Phần kết luận tóm tắt kết quả, hạn chế và hướng "
       "phát triển."))

# ============================ CHƯƠNG 2
a(heading(1, "CHƯƠNG 2. CƠ SỞ LÝ THUYẾT"))
a(heading(2, "2.1 Giám sát tải không xâm nhập (NILM)"))
a(body("Hart [1] mô hình công suất tổng là tổng công suất của các thiết bị đang bật:"))
a(eq(117, "2.1", "2.1"))
a(body("Trong đó a_{i}(t) ∈ {0, 1} là trạng thái của thiết bị i, P_{i} là công suất của thiết bị i khi bật, e(t) là "
       "nhiễu. Phương pháp dựa trên sự kiện [1] phát hiện các bước nhảy của công suất tổng rồi gán mỗi bước cho một "
       "thiết bị theo vị trí của bước đó trên mặt phẳng (ΔP, ΔQ); đề tài áp dụng cách này cho thiết bị bật/tắt và thêm "
       "đặc trưng dòng hài bậc 3 để phân biệt tải phi tuyến."))
a(heading(2, "2.2 Đo công suất trên tín hiệu lấy mẫu"))
a(body("Theo IEEE Std 1459-2010 [3], với v(t), i(t) tuần hoàn chu kỳ T, giá trị hiệu dụng và công suất tác dụng là:"))
a(eq2(121, "2.2", 122, "2.3", "2.2"))
a(body("Khi v(t), i(t) hình sin lệch pha θ: P = V·I·cos θ, Q = V·I·sin θ, S = V·I, PF = P/S. Khi dòng điện méo dạng, "
       "S^{2} = P^{2} + N^{2}, với công suất không tác dụng N gồm công suất phản kháng của thành phần cơ bản Q_{1} và "
       "phần do méo dạng sóng [3]; mạch của đề tài tính Q_{1}. Trên vi điều khiển, tích phân được thay bằng tổng trên N "
       "mẫu của một chu kỳ:"))
a(eq(129, "2.6", "2.3"))
a(body("Khi N mẫu phủ đúng một chu kỳ và tín hiệu không có hài bậc từ N/2 trở lên, (2.3) cho đúng giá trị của (2.2) "
       "nhờ tính trực giao của các hàm mũ phức rời rạc [4]. Với N = 64 mẫu trong 20 ms (3.200 mẫu/s), điều kiện này "
       "đúng tới hài bậc 31; thành phần trên 1.600 Hz phải được chặn bằng bộ lọc tương tự trước ADC để không chồng phổ "
       "[4]. STM32F103 có 2 bộ ADC 12 bit lấy mẫu đồng thời theo xung kích của bộ định thời, DMA chép kết quả vào RAM "
       "mà CPU không phải can thiệp [5]."))
a(body("Công suất phản kháng được tính từ dòng điện và điện áp trễ một phần tư chu kỳ:"))
a(eq(132, "2.7", "2.4"))
a(body("Chứng minh: với v(t) = √2·V·cos ωt, i(t) = √2·I·cos(ωt − θ), dùng cos a·cos b = ½[cos(a − b) + cos(a + b)] "
       "rồi lấy trung bình trên một chu kỳ (số hạng 2ω bằng 0):"))
a(eq(134, "2.8", "2.5"))
a(body("Với τ = T/4 = 5 ms (16 mẫu), ωτ = π/2 nên vế phải bằng V·I·sin θ = Q; với tải méo dạng, Q_{d} xấp xỉ Q_{1}. "
       "Khi tần số lưới lệch khỏi 50 Hz, firmware hiệu chỉnh Q theo tần số đo được. Biên độ dòng hài bậc k được tính "
       "bằng thuật toán Goertzel, bộ lọc đệ quy bậc 2 chỉ tính một điểm k của biến đổi Fourier rời rạc [4]:"))
a(eq(147, "2.12", "2.6"))
a(eq(148, "2.13", "2.7"))
a(body("Giá trị hiệu dụng của hài bậc k là I_{k} = √2·|X[k]|/N (N = 64: k = 3 ứng với 150 Hz, k = 5 ứng với 250 Hz)."))
a(heading(2, "2.3 Thuật toán k láng giềng gần nhất (kNN)"))
a(body("kNN phân lớp một mẫu theo đa số phiếu của k mẫu gần nhất trong tập học [6]. Các đặc trưng khác đơn vị (ΔP tính "
       "bằng W, Δh3 tính bằng mA) nên được chuẩn hóa về trung bình 0, độ lệch chuẩn 1 trước khi tính khoảng cách Euclid "
       "[6]:"))
a(eq2(155, "2.15", 156, "2.16", "2.8"))
a(body("Trong đó μ_{j}, σ_{j} là trung bình và độ lệch chuẩn của đặc trưng j trên tập học. Học chỉ là thêm mẫu và tính "
       "lại μ, σ nên làm được ngay trên vi điều khiển; chọn k = 3 (lẻ) để tránh hòa phiếu. Vì kNN luôn trả về một lớp, "
       "đề tài thêm ngưỡng loại bỏ (mục 3.3.2)."))
a(heading(2, "2.4 Hệ điều hành thời gian thực FreeRTOS"))
a(body("FreeRTOS chia chương trình thành các tác vụ có ngăn xếp và mức ưu tiên riêng; bộ lập lịch luôn chạy tác vụ sẵn "
       "sàng có ưu tiên cao nhất, các tác vụ trao dữ liệu qua hàng đợi và bảo vệ dữ liệu dùng chung bằng mutex [7]. Theo "
       "bài giảng [2], hạn chót càng ngắn thì tác vụ càng được ưu tiên cao."))

# ============================ CHƯƠNG 3
a(heading(1, "CHƯƠNG 3. THIẾT KẾ HỆ THỐNG"))
a(heading(2, "3.1 Định nghĩa các chức năng của hệ thống"))
a(body("Từ nhu cầu ở mục 1.1, hệ thống cần 9 chức năng ở Bảng 3.1. FR1–FR5 là chuỗi xử lý chính: đo mỗi chu kỳ 20 ms, "
       "phát hiện bước nhảy công suất, nhận dạng thiết bị gây ra bước nhảy dựa trên tập học do FR4 bổ sung, rồi chia "
       "điện năng và tiền điện cho từng thiết bị. FR6, FR7 phục vụ người dùng; FR8, FR9 phục vụ phát triển và hiệu "
       "chuẩn."))
B += tbl("Bảng 3.1 Các chức năng của hệ thống", [800, 2300, 6254], ["Mã", "Chức năng", "Mô tả"], [
    ["FR1", "Đo các đại lượng điện", "Đo V_{rms}, I_{rms}, P, Q, PF, f của tổng tải, cập nhật mỗi 1 s"],
    ["FR2", "Phát hiện sự kiện", "Phát hiện thiết bị bật/tắt, chỉ xét thiết bị ≥ 20 W"],
    ["FR3", "Nhận dạng thiết bị", "Nhận dạng thiết bị đã học bằng kNN; báo “không xác định” khi không khớp"],
    ["FR4", "Học thiết bị mới", "Học bằng 2 nút: chọn tên, bật thiết bị để lấy mẫu, tự lưu; tối đa 6 thiết bị × "
                                "10 mẫu"],
    ["FR5", "Tính điện năng và tiền điện", "Cộng kWh cho từng thiết bị và phần “Khác”; tính tiền theo biểu giá 5 "
                                           "bậc, VAT 8 %"],
    ["FR6", "Hiển thị và thao tác", "OLED nhiều trang; bấm hoặc giữ nút để đổi trang, học, xóa kWh, xóa tập học"],
    ["FR7", "Lưu dữ liệu khi mất điện", "Lưu kWh và tập học vào flash nội; đồng hồ thời gian thực giữ giờ bằng pin"],
    ["FR8", "Giao tiếp máy tính", "Nhận lệnh và xuất dữ liệu đo qua UART để thu dữ liệu, cài giờ, nạp tập học"],
    ["FR9", "Đọc đồng hồ chuẩn PZEM", "Đọc PZEM-004T qua Modbus-RTU để hiệu chuẩn và làm phương án dự phòng"],
], ["center", "left", "left"])
a(body("Từ các chức năng trên, hệ thống được chia thành các khối ở Hình 3.1; ở bước này mỗi khối chỉ được xác định bằng "
       "chức năng, đầu vào và đầu ra, chưa gắn với linh kiện cụ thể."))
a(body("Điện áp lưới cấp cho khối nguồn và khối đo điện áp; dòng điện của tải đi qua khối đo dòng điện. Hai khối đo đưa "
       "tín hiệu đã hạ về dải vào ADC tới khối xử lý trung tâm; khối này hiển thị kết quả, nhận thao tác từ 2 nút, ghi "
       "dữ liệu vào khối lưu trữ và trao đổi với máy tính. Khối đồng hồ chuẩn chỉ cắm vào khi hiệu chuẩn hoặc khi dùng "
       "phương án dự phòng. Bảng 3.2 tóm tắt chức năng và yêu cầu của từng khối."))
a(img_old(183, 14.5))
a(caption("Hình 3.1 Sơ đồ khối tổng quát của hệ thống"))
B += tbl("Bảng 3.2 Chức năng các khối của hệ thống", [2300, 5254, 1800], ["Khối", "Chức năng", "Yêu cầu"], [
    ["Khối nguồn", "Lấy điện từ lưới 220 V, cách ly và ổn áp cho các khối hạ áp; giữ nguồn đủ lâu khi mất điện để "
                   "ghi khẩn dữ liệu", "FR7, NFR7, NFR10"],
    ["Khối đo điện áp", "Hạ áp và cách ly điện áp lưới, đưa về dải vào ADC, lọc chống chồng phổ",
     "FR1, NFR2, NFR6, NFR7"],
    ["Khối đo dòng điện", "Biến dòng tải thành điện áp trong dải vào ADC, lọc chống chồng phổ",
     "FR1, NFR1, NFR2, NFR6"],
    ["Khối xử lý trung tâm", "Lấy mẫu đồng thời 2 kênh; tính V, I, P, Q, PF, f và dòng hài; phát hiện sự kiện, nhận "
                             "dạng và học thiết bị; cộng điện năng và tiền điện", "FR1–FR5, NFR1, NFR3–NFR5"],
    ["Khối hiển thị", "Hiện số đo, điện năng, tiền điện, trạng thái từng thiết bị và thông báo", "FR6"],
    ["Khối nút nhấn", "Đổi trang, học thiết bị, xóa điện năng và tập học", "FR4, FR6"],
    ["Khối lưu trữ và đồng hồ thời gian thực", "Lưu hệ số hiệu chuẩn, tập học và điện năng; giữ ngày giờ khi mất "
                                               "điện để chia điện năng theo ngày, theo tháng", "FR5, FR7, NFR11"],
    ["Khối giao tiếp máy tính", "Nhận lệnh, gửi dữ liệu đo để thu thập, hiệu chuẩn và cài giờ", "FR8"],
    ["Khối đồng hồ chuẩn (tùy chọn)", "Đo đối chiếu để hiệu chuẩn; làm nguồn số đo cho phương án dự phòng",
     "FR9, NFR1"],
])

a(heading(2, "3.2 Triển khai phần cứng theo từng khối"))
a(body("Mỗi khối ở Hình 3.1 được hiện thực thành một mạch riêng. Sơ đồ nguyên lý toàn mạch vẽ bằng KiCad 10 (Phụ lục B, "
       "Hình B.1) chia thành 5 vùng: A là khối nguồn và phần 220 V, B là khối đo điện áp, C là khối đo dòng điện, D là "
       "khối xử lý trung tâm, E là khối giao tiếp và nút nhấn. Mỗi mục dưới đây nêu chức năng của khối, linh kiện được "
       "chọn, sơ đồ mạch và tính toán. Theo quy trình top-down, khối nguồn được tính sau cùng, khi đã biết tải của các "
       "khối khác [2], nhưng được trình bày trước vì toàn bộ phần 220 V nằm trong khối này."))
a(body("Về an toàn, phần 220 V (ổ cắm, cầu chì, varistor, cuộn sơ cấp của hai biến áp) nằm ở một vùng riêng, cách mọi "
       "đường đồng hạ áp ít nhất 6 mm. Vi điều khiển chỉ nhận tín hiệu đã cách ly qua biến áp đo T1 và biến dòng. Hai "
       "biến áp cùng loại nhưng tách vai trò: T1 chỉ để đo và chạy không tải, T2 cấp nguồn, để dòng tải của mạch không "
       "làm méo dạng sóng điện áp đo."))

a(heading(3, "3.2.1 Khối nguồn"))
a(body("Khối nguồn lấy điện từ lưới, cách ly và tạo 5 V cho Blue Pill; mạch ổn áp 3,3 V có sẵn trên Blue Pill cấp tiếp "
       "cho vi điều khiển và các điểm offset của mạch đo. Khối còn phải giữ nguồn đủ lâu sau khi mất điện để firmware "
       "ghi khẩn điện năng (FR7, NFR7, NFR10)."))
a(body("Điện lưới vào qua ổ cắm nguồn hình số 8 (loại C8) hàn trên mạch in, nhận dây nguồn đầu C7 bán sẵn. Cầu chì F1 "
       "0,2 A tác động nhanh, cỡ 5 × 20 mm, đặt trước mọi linh kiện; dòng sơ cấp định mức của mỗi biến áp chỉ khoảng "
       "8 mA nên cầu chì 0,2 A vẫn chịu được dòng khởi động của biến áp (mô phỏng không làm đứt cầu chì). Varistor RV1 "
       "07D471K (đường kính 7 mm, điện áp ngưỡng 470 V) mắc sau cầu chì để hấp thụ xung quá áp; nếu varistor bị đánh "
       "thủng, cầu chì đứt và tách mạch khỏi lưới. Hàng kẹp J3 đưa 220 V ra để cấp nguồn cho PZEM-004T khi hiệu chuẩn."))
a(body("Biến áp T2 220 V/9 V 200 mA loại chân hàn mạch in cách ly toàn bộ mạch với lưới. Điện áp 9 V đủ để L7805 còn "
       "ổn áp khi lưới thấp 10 % mà không quá cao làm L7805 nóng; dòng 200 mA dư cho tải thiết kế 100 mA. Cầu chỉnh lưu "
       "gồm 4 diode 1N4007 (1 A, 1000 V), rẻ và xuyên lỗ. Tụ lọc C1 2200 µF/25 V vừa giảm gợn vừa trữ năng lượng khi "
       "mất điện; điện áp đỉnh lúc không tải khoảng 15 V nên định mức 25 V còn dư. U1 là L7805CV vỏ TO-220 (5 V, tối đa "
       "1,5 A) có tản nhôm kẹp; tụ 100 nF C5, C6 đặt sát chân vào và ra để chống dao động, tụ C2 100 µF ở ngõ ra đỡ các "
       "xung dòng của Blue Pill và OLED. Hình 3.2 là sơ đồ mạch vùng A, gồm cả cuộn sơ cấp của biến áp đo T1."))
a(img_new("k_a_nguon.png", max_w=12.5))
a(caption("Hình 3.2 Sơ đồ mạch khối nguồn và phần 220 V (vùng A)"))
a(body("Tổng dòng của các khối hạ áp ước tính khoảng 50 mA, lớn nhất khoảng 83 mA, nên khối nguồn được thiết kế cho "
       "100 mA. Độ gợn của chỉnh lưu toàn sóng và thời gian tụ còn nuôi mạch khi mất điện là [11]:"))
a(eq(231, "5.5", "3.1"))
a(eq(233, "5.6", "3.2"))
a(body("Với I = 0,1 A, C = 2200 µF, ΔV = 0,45 V. Trường hợp xấu (C còn 80 % định mức, ΔV = 2,5 V tới khi L7805 hết ổn "
       "áp) cho t_{giữ} ≥ 44 ms, đủ để firmware ghi khẩn điện năng (khoảng 2 ms); mô phỏng với tụ đủ 2200 µF cho 54–60 "
       "ms ở lưới 198 V. Điện áp vào L7805 nhỏ nhất khoảng 9,3 V khi lưới thấp 10 % (cần ≥ 7 V); L7805 tiêu tán "
       "0,40–1,08 W nên cần tản nhôm kẹp [12]."))

a(heading(3, "3.2.2 Khối đo điện áp"))
a(body("Khối đo điện áp hạ điện áp lưới xuống, cách ly và cộng thêm mức offset khoảng 1,65 V để dạng sóng nằm trọn trong "
       "dải 0–3,3 V của ADC1 (chân PA0), đồng thời lọc chống chồng phổ (FR1, NFR2, NFR6)."))
a(body("Biến áp T1 cùng loại với T2 để chỉ phải mua một mã linh kiện; một đầu cuộn thứ cấp nối GND. T1 chỉ nối với bộ "
       "phân áp có dòng khoảng 57 µA, gần như không tải, nên điện áp thứ cấp khoảng 11 V và dạng sóng ít méo. Bộ phân áp "
       "gồm R1 180 kΩ và R2 12 kΩ sai số 1 %; R1 lớn vừa không làm T1 mang tải vừa giới hạn dòng vào chân ADC khi có quá "
       "áp. Điểm offset VMID_V tạo bằng hai điện trở 10 kΩ 1 % (R5, R6) chia đôi nguồn 3,3 V, tụ C3 100 µF giữ điểm này "
       "đứng yên theo tín hiệu. Vì VMID_V và điện áp tham chiếu của ADC lấy từ cùng nguồn 3,3 V nên khi nguồn trôi, giá "
       "trị offset tính bằng mã ADC gần như không đổi. Tụ lọc C9 10 nF là tụ film polyester ±5 % (mã 2A103J) thay vì tụ "
       "gốm để hai kênh lệch pha ít và ít trôi theo nhiệt. Hai diode 1N4148 (D5, D6) nối về 3,3 V và GND là bảo vệ phụ "
       "cho chân ADC. Sơ đồ mạch ở Hình 3.3."))
a(img_new("k_b_do_ap.png", max_w=14.5))
a(caption("Hình 3.3 Sơ đồ mạch khối đo điện áp (vùng B)"))
a(body("Bộ phân áp R_{1} = 180 kΩ, R_{2} = 12 kΩ hạ điện áp thứ cấp xuống [11]:"))
a(eq(220, "5.2", "3.3"))
a(body("Hệ số chia là 0,0625: với 11 V hiệu dụng, đầu vào ADC dao động ±0,97 V quanh VMID_V, khi lưới lên 250 V là "
       "±1,10 V, tức trong khoảng 0,55–2,75 V, còn cách xa hai đầu dải ADC. Bộ lọc RC chống chồng phổ có tần số cắt [11]:"))
a(eq(225, "5.3", "3.4"))
a(body("Điện trở của bộ lọc kênh áp là điện trở Thevenin của bộ phân áp (R1 song song R2, 11,25 kΩ), với C9 10 nF cho "
       "f_{c} ≈ 1.415 Hz, dưới tần số Nyquist 1.600 Hz của tốc độ lấy mẫu 3.200 Hz. Độ lệch pha giữa hai kênh, chủ yếu "
       "do T1 (khoảng 3,3° theo mô phỏng), được bù bằng phần mềm (mục 3.3.1). Chân ADC được bảo vệ chủ yếu nhờ R1 "
       "180 kΩ giữ dòng lỗi dưới khoảng 2 mA, thấp hơn mức 5 mA chân STM32 chịu được [9]."))

a(heading(3, "3.2.3 Khối đo dòng điện"))
a(body("Khối đo dòng biến dòng điện của tải (0–10 A) thành điện áp dao động quanh mức offset khoảng 1,65 V cho ADC2 "
       "(chân PA1) (FR1, NFR1, NFR6)."))
a(body("Cảm biến là biến dòng kẹp SCT-013-000 (100 A : 50 mA, 2000 vòng) [10]: kẹp quanh dây pha của ổ cắm kéo dài nên "
       "không phải cắt dây và không tiếp xúc điện với lưới. Loại 000 cho ra dòng điện, không có điện trở burden bên "
       "trong, nên nhóm tự chọn burden cho dải đo 10 A thay vì dải 100 A của nhà sản xuất. Đầu cắm 3,5 mm của biến dòng "
       "cắm vào jack PJ-307 (J2) hàn ở mép mạch: đầu mũi nối CT_P, thân nối VMID_I. Điện trở burden R3 180 Ω 1 % loại "
       "1/2 W: ở 10 A công suất trên R3 chỉ khoảng 6 mW, nhưng định mức 1/2 W chịu được cả khi dòng tải lên khoảng 90 A "
       "(0,45 W). Điểm offset VMID_I riêng gồm R7, R8 10 kΩ 1 % và tụ C4 100 µF; nếu dùng chung một điểm offset với kênh "
       "áp, tín hiệu áp lọt sang kênh dòng và sinh công suất giả khoảng 6 W. Bộ lọc gồm R4 10 kΩ và C10 10 nF film cùng "
       "loại với C9; hai diode 1N4148 (D7, D8) là bảo vệ phụ. Sơ đồ mạch ở Hình 3.4."))
a(img_new("k_c_do_dong.png", max_w=14.5))
a(caption("Hình 3.4 Sơ đồ mạch khối đo dòng điện (vùng C)"))
a(body("Dòng thứ cấp chảy qua điện trở burden tạo điện áp tỉ lệ với dòng tải [11]:"))
a(eq(216, "5.1", "3.5"))
a(body("Nơi bán ghi tỉ số 1:1800 thay cho 1:2000 danh định. Ở 10 A với tỉ số 1:1800, I_{s} = 5,56 mA, trên burden "
       "180 Ω cho 1,0 V hiệu dụng, đỉnh 1,41 V; cộng với VMID_I, tín hiệu dao động trong 0,24–3,06 V, nằm trong dải "
       "0–3,3 V của ADC. Burden 180 Ω được chọn thay cho 200 Ω để còn dự trữ nếu tỉ số thật là 1:1800; với tỉ số 1:2000, "
       "mô phỏng cho tín hiệu ở 10 A trong 0,38–2,92 V. Bộ lọc kênh dòng có f_{c} ≈ 1.592 Hz theo (3.4), gần bằng kênh "
       "áp; R4 10 kΩ giữ dòng lỗi vào chân ADC ở mức an toàn."))

a(heading(3, "3.2.4 Khối xử lý trung tâm"))
a(body("Khối xử lý lấy mẫu hai kênh, tính các đại lượng điện, phát hiện, nhận dạng và học thiết bị, cộng điện năng và "
       "tiền điện, lưu dữ liệu vào flash và giữ ngày giờ khi mất điện (FR1–FR5, FR7)."))
a(body("Vi điều khiển là STM32F103C8T6 (Cortex-M3 72 MHz, 64 KB flash, 20 KB RAM) trên board Blue Pill, cắm vào hàng "
       "rào cái trên mạch in để thay được, nạp bằng ST-Link V2 qua SWD. Chip có 2 bộ ADC 12 bit chạy được chế độ lấy mẫu "
       "đồng thời, nên điện áp và dòng điện được lấy ở cùng một thời điểm, không bị lệch pha do lấy mẫu lần lượt [5]; "
       "khối RTC có chân VBAT riêng và Blue Pill có sẵn thạch anh 32,768 kHz; USART3 nằm trên các chân chịu được 5 V để "
       "nối PZEM-004T [9]. Chip không có bộ tính số thực nên firmware tính bằng số nguyên dấu phẩy cố định (mục 3.3.1). "
       "Blue Pill là một trong hai module của mạch (cùng với OLED), đúng ràng buộc RB1."))
a(body("Pin CR2032 trên đế xuyên lỗ BT1 nối vào chân VBAT để nuôi RTC khi mất điện; miền VBAT chỉ tiêu thụ cỡ µA nên một "
       "viên pin dùng được nhiều năm, đủ để giữ ngày giờ khi chia điện năng theo ngày và theo tháng. Bảng 3.3 là phân bổ "
       "chân; các chân được chọn theo ngoại vi cố định của chip, chân không dùng để trống. Hình 3.5 là sơ đồ mạch vùng D "
       "và E."))
B += tbl("Bảng 3.3 Phân bổ chân của STM32F103C8T6", [1700, 3000, 4654], ["Chân", "Chức năng", "Ghi chú"], [
    ["PA0", "ADC1, kênh điện áp", "Lấy mẫu đồng thời với ADC2, kích bằng TIM3 ở 3.200 Hz"],
    ["PA1", "ADC2, kênh dòng điện", "DMA chép từng cặp mẫu vào bộ đệm vòng"],
    ["PB6, PB7", "I2C1 (SCL, SDA)", "OLED SSD1306"],
    ["PA9, PA10", "USART1 (TX, RX)", "Máy tính, 115200 baud"],
    ["PB10, PB11", "USART3 (TX, RX)", "PZEM-004T; chân chịu 5 V, TX để cực máng hở"],
    ["PB12, PB13", "Nút Học, nút Chọn", "Ngắt ngoài, điện trở kéo lên bên trong chip"],
    ["PC13", "LED trạng thái", "Có sẵn trên Blue Pill"],
    ["PA13, PA14", "SWD", "Nạp và gỡ lỗi bằng ST-Link V2"],
    ["VBAT", "Pin CR2032", "Nuôi RTC khi mất điện"],
], ["center", "left", "left"], keep=True)
a(img_new("k_de_xu_ly_giao_tiep.png", max_w=12.0))
a(caption("Hình 3.5 Sơ đồ mạch khối xử lý trung tâm, giao tiếp và nút nhấn (vùng D, E)"))

a(heading(3, "3.2.5 Khối hiển thị, nút nhấn và giao tiếp"))
a(body("Khối này gồm các thành phần người dùng và máy tính dùng để tương tác với thiết bị (FR4, FR6, FR8, FR9), nằm ở "
       "vùng E của Hình 3.5."))
a(body("Màn hình là OLED SSD1306 0,96 inch, 128 × 64 điểm, giao tiếp I2C chỉ cần 2 dây tín hiệu, chạy ở 3,3 V và vẽ "
       "được chữ, số cỡ lớn và đồ họa đơn giản. Module OLED được nối bằng dây dupont vào header 4 chân J7 (3,3 V, GND, "
       "SCL, SDA), vì mỗi loại module bán trên thị trường xếp chân một kiểu."))
a(body("Hai nút nhấn xuyên lỗ: SW1 (Học) nối PB12, SW2 (Chọn) nối PB13, đầu kia nối GND; chân vi điều khiển dùng điện "
       "trở kéo lên bên trong. Tụ C7, C8 100 nF mắc song song với nút để lọc dội phím bằng phần cứng, firmware lọc thêm "
       "20 ms. Header J6 3 chân (GND, TX, RX) nối USART1 với bộ chuyển USB–UART để nhận lệnh và xuất dữ liệu đo. Header "
       "J5 4 chân (5 V, TX, RX, GND) nối USART3 với PZEM-004T; PZEM lấy nguồn 220 V qua hàng kẹp J3 ở khối nguồn và chỉ "
       "được cắm khi hiệu chuẩn hoặc khi dùng phương án dự phòng."))

a(heading(3, "3.2.6 Mạch in"))
a(body("Mạch in được vẽ bằng KiCad 10, kích thước 145 × 98 mm, một lớp đồng, linh kiện xuyên lỗ, không có dây nối, làm "
       "thủ công bằng phương pháp ủi (Hình 3.6). Hai biến áp và phần 220 V nằm ở nửa trái, khối nguồn ở mép dưới, Blue "
       "Pill ở bên phải, mạch đo áp và đo dòng ở giữa. Phần 220 V có luật DRC riêng giữ khoảng cách ≥ 6 mm với phần hạ "
       "áp; đường 220 V và đường nguồn được vẽ rộng hơn đường tín hiệu. Mạch tương tự được mô phỏng bằng ngspice "
       "(16/16 phép thử đạt) và Proteus 8.15 trước khi làm mạch."))
a(img_new("mach_in_2_hinh.png", max_w=16.0))
a(caption("Hình 3.6 Mạch in: (a) lớp đồng nhìn từ mặt hàn, (b) ảnh 3D mặt linh kiện (KiCad 10)"))

a(heading(2, "3.3 Triển khai firmware"))
a(heading(3, "3.3.1 Kiến trúc firmware và lấy mẫu tín hiệu"))
a(body("Mã do nhóm viết nằm trong thư mục App/, chia thành các lớp config, common, bsp (điều khiển ngoại vi), devices "
       "(OLED, PZEM), dsp, nilm, services (các tác vụ) và app (khởi động, giám sát); lớp trên chỉ gọi lớp dưới, mã do "
       "STM32CubeMX sinh chỉ được sửa trong các vùng USER CODE. Ngoài HAL/LL của ST, FreeRTOS (CMSIS-RTOS v2) và driver "
       "OLED rút gọn từ stm32-ssd1306, phần đo, NILM, Modbus-RTU cho PZEM và giao thức UART do nhóm tự viết."))
a(body("Hình 3.7 là kiến trúc firmware ở mức tác vụ: ngắt DMA đánh thức T_Measure; T_Measure đưa khung đo vào hàng đợi "
       "cho T_NILM và gửi bản sao cho T_Comm; T_NILM cập nhật tập học và điện năng trong vùng dữ liệu chung có khóa "
       "mutex, nơi T_UI đọc để hiển thị và T_Storage đọc để ghi flash; T_Super giám sát tất cả các tác vụ."))
a(img_old(300, 14.5))
a(caption("Hình 3.7 Kiến trúc firmware: các tác vụ FreeRTOS và luồng dữ liệu"))
a(body("Firmware có 7 tác vụ FreeRTOS (Bảng 3.4). T_Super có ưu tiên cao nhất, mỗi 500 ms kiểm xem mọi tác vụ có báo "
       "“còn sống” không và chỉ khi tất cả còn chạy mới nạp watchdog độc lập (khoảng 2 s), nên một tác vụ bị treo làm vi "
       "điều khiển tự khởi động lại. Ngăn xếp còn trống đọc trên mạch bằng lệnh stat stk; mọi tác vụ còn trống ít nhất "
       "29 %."))
B += tbl("Bảng 3.4 Các tác vụ FreeRTOS", [1500, 1500, 3354, 1500, 1500],
         ["Tác vụ", "Ưu tiên", "Chu kỳ, việc chính", "Ngăn xếp (B)", "Còn trống (B)"], [
    ["T_Super", "High", "500 ms, kiểm nhịp sống, nạp watchdog", "384", "240"],
    ["T_Measure", "AboveNormal", "20 ms, xử lý 1 khung đo", "768", "344"],
    ["T_Comm", "Normal", "Theo lệnh UART", "896", "336"],
    ["T_NILM", "Normal", "Mỗi khung đo (gom 10 Hz)", "768", "260"],
    ["T_Pzem", "BelowNormal", "1 s, khi bật pzem on", "512", "304"],
    ["T_UI", "Low", "200 ms; 50 ms khi giữ nút", "768", "256"],
    ["T_Storage", "Low", "10 phút hoặc khi mất điện", "512", "152"],
], ["left", "left", "left", "center", "center"])
a(body("Lấy mẫu: TIM3 phát xung 3.200 Hz kích ADC1 (điện áp, PA0) và ADC2 (dòng điện, PA1) lấy mẫu đồng thời, thời "
       "gian lấy mẫu 71,5 chu kỳ [5]. DMA chép từng cặp mẫu vào bộ đệm vòng 2 × 64 cặp; ngắt nửa và đầy bộ đệm mỗi "
       "20 ms đánh thức T_Measure xử lý nửa vừa đầy trong khi DMA ghi nửa kia. Mỗi khung 64 cặp mẫu được trừ offset, bù "
       "pha, cộng dồn Σv², Σi², Σv·i và Σv[n−16]·i[n] theo (2.3), (2.4), dò điểm cắt 0 để đo tần số và chạy Goertzel "
       "k = 3, 5 theo (2.6), (2.7). Bù pha (PHASECAL) dời điện áp một phần của chu kỳ lấy mẫu bằng nội suy tuyến tính:"))
a(eq(313, "7.1", "3.6"))
a(body("k = 1 giữ nguyên, k > 1 làm sớm điện áp; một mẫu ứng với 5,625° ở 50 Hz. Hệ số k bù tổng độ lệch pha của T1, "
       "biến dòng và hai bộ lọc RC, được hiệu chuẩn trên mạch bằng PZEM: k = 27.264/16.384 ≈ 1,66 (điện áp sớm khoảng "
       "0,66 mẫu, ≈ 3,7°). Cortex-M3 không có bộ tính số thực nên mọi phép tính dùng số nguyên dấu phẩy cố định (ví dụ "
       "dạng Q14 là nhân 16.384), tổng tích lũy 64 bit. Kết quả mỗi khung được nhân 3 hệ số hiệu chuẩn rồi đóng thành "
       "khung MeasFrame."))
a(body("Thuật toán được viết và tinh chỉnh bằng Python trên dữ liệu thật trước, rồi mới chuyển sang C; mô hình Python "
       "là đặc tả thực thi được [2]. Mô hình sinh bộ vector kiểm tra cho từng khối, và chương trình kiểm tra trên máy "
       "tính biên dịch chính mã C của firmware để so từng bit với các vector đó."))
a(body("Hình 3.8 là lưu đồ chương trình chính; phần dữ liệu flash nào sai CRC thì dùng giá trị mặc định để máy vẫn chạy."))
a(img_new("g3_5_chuong_trinh_chinh.png"))
a(caption("Hình 3.8 Lưu đồ chương trình chính"))

a(heading(3, "3.3.2 Nhận dạng thiết bị và tính tiền điện"))
a(body("Mỗi 5 khung đo được lấy trung bình thành 1 mẫu (P, Q, h3) ở 10 Hz. Bộ phát hiện sự kiện là máy trạng thái 2 "
       "trạng thái (Hình 3.9). Ở trạng thái ỔN ĐỊNH, bộ phát hiện giữ trung vị của 1 s gần nhất; khi một mẫu lệch khỏi "
       "trung vị quá 15 W hoặc dòng hài bậc 3 lệch quá 20 mA, nó chuyển sang QUÁ ĐỘ, chờ tới khi P trong 1 s dao động "
       "không quá 10 W (hoặc đã quá 5 s) rồi lấy trung vị mới. Đặc trưng của sự kiện là hiệu trung vị sau và trước "
       "(tương tự cho ΔQ, Δh3):"))
a(eq(257, "6.1", "3.7"))
a(body("So trung vị của hai đoạn ổn định thay vì 2 mẫu kề nhau giúp bỏ qua dòng khởi động và nhiễu ngắn. Sự kiện được "
       "chấp nhận khi |ΔP| ≥ 20 W hoặc |Δh3| ≥ 25 mA; điều kiện theo h3 được thêm vì bộ sạc laptop có ΔP chỉ 12–53 W "
       "nhưng dòng hài bậc 3 luôn ≥ 36 mA khi cắm."))
a(img_new("g3_6_phat_hien_su_kien.png"))
a(caption("Hình 3.9 Lưu đồ phát hiện sự kiện"))
a(body("Vector đặc trưng là (|ΔP|, |ΔQ|, |Δh3|), nên học một lần bật là nhận được cả lúc tắt. Mỗi đặc trưng được chuẩn "
       "hóa rồi phân lớp bằng kNN với k = 3 theo (2.8). Ngưỡng loại bỏ: với mỗi lớp, nhóm tính khoảng cách "
       "trung bình giữa các mẫu trong lớp; nếu khoảng cách tới láng giềng gần nhất lớn hơn 3 lần giá trị này thì báo "
       "“không xác định” và cộng điện năng vào phần “Khác”."))
a(body("Bộ nhận dạng giữ danh sách thiết bị đang chạy và mức công suất của từng thiết bị (Hình 3.10); sự kiện tắt được "
       "ghép với thiết bị đang chạy gần nhất. Thiết bị nguồn xung như sạc laptop có công suất thay đổi theo tải, được "
       "nhận ra khi |ΔP| ≤ 1,6 W cho mỗi mA của |Δh3|; bước nhảy của một nguồn xung đang chạy chỉ làm đổi mức công suất "
       "của thiết bị đó. Khi người dùng đang học, sự kiện bật kế tiếp được thêm vào tập học thay vì phân loại."))
a(img_new("g3_7_nhan_dang.png"))
a(caption("Hình 3.10 Lưu đồ nhận dạng một sự kiện"))
a(body("Học bằng nút (FR4): bấm Học, chọn một trong 10 tên có sẵn (quat, sac_laptop, am_dun, ban_ui, …) hoặc tên tự đặt "
       "tb<n>, rồi bật thiết bị; mỗi lần bấm Học lấy thêm một mẫu, bấm Chọn để kết thúc và lưu vào flash. Tối đa 6 thiết "
       "bị, mỗi thiết bị giữ 10 mẫu mới nhất (mẫu mới thay mẫu cũ nhất của chính thiết bị đó), nên tập học không bao giờ "
       "đầy."))
a(body("Điện năng tổng được cộng mỗi khung 20 ms từ công suất đo được. Điện năng của mỗi thiết bị lấy theo mức công suất "
       "của nó khi đang chạy; nếu tổng mức S của các thiết bị đang chạy vượt công suất đo P, các mức được co theo tỉ lệ:"))
a(eq(278, "6.2", "3.8"))
a(eq(279, "6.3", "3.9"))
a(body("Trong đó Δt_{k} là khoảng thời gian giữa 2 khung (kẹp tối đa 2 s). Phần “Khác” là điện năng chưa nhận dạng được, "
       "nên tổng các thiết bị và “Khác” luôn bằng điện năng tổng đo được. Mỗi giây chương trình đọc đồng hồ thời gian "
       "thực: sang ngày thì xóa điện năng hôm nay, sang tháng thì bắt đầu kỳ mới (Hình 3.11)."))
a(img_new("g3_8_dien_nang.png"))
a(caption("Hình 3.11 Lưu đồ cộng điện năng mỗi khung đo"))
a(body("Tiền điện tính theo biểu giá bán lẻ điện sinh hoạt 5 bậc áp dụng từ 1/11/2026 (Bảng 3.5) [13], cộng thuế giá trị "
       "gia tăng 8 % theo Nghị quyết 204/2025/QH15, áp dụng đến hết 31/12/2026 [14]:"))
a(eq(285, "6.4", "3.10"))
a(body("Trong đó E là điện năng trong tháng (kWh), g_{b} là đơn giá bậc b, L_{b} là mốc trên của bậc b (L_{0} = 0, "
       "L_{5} = ∞); ví dụ 100 kWh nằm trọn bậc 1: C = 1,08 × 100 × 1.901 = 205.308 đồng. Tiền của từng thiết bị chia "
       "theo tỉ lệ điện năng:"))
a(eq(287, "6.5", "3.11"))
a(body("Bậc giá được tính theo điện năng qua riêng ổ cắm này, trong khi điện lực tính bậc theo công tơ của cả nhà, nên "
       "tiền điện là ước tính. Mức VAT 8 % là hằng số trong firmware; sau 31/12/2026 phải sửa hằng số và nạp lại."))
B += tbl("Bảng 3.5 Biểu giá bán lẻ điện sinh hoạt từ 1/11/2026 (chưa VAT)", [1554, 4200, 3600],
         ["Bậc", "Mức sử dụng (kWh/tháng)", "Đơn giá (đồng/kWh)"], [
    ["1", "0–100", "1.901"], ["2", "101–200", "2.289"], ["3", "201–400", "2.894"], ["4", "401–700", "3.456"],
    ["5", "Trên 700", "3.844"],
], ["center", "center", "center"], keep=True)

a(heading(3, "3.3.3 Lưu trữ và giao diện người dùng"))
a(body("Dữ liệu lưu trong 4 trang flash cuối, mỗi trang 1 KB: trang 60, 61 chứa hệ số hiệu chuẩn (2 bản ghi luân phiên), "
       "trang 62 chứa tập học, trang 63 là nhật ký điện năng 16 ô × 64 B ghi tuần tự. Chỉ T_Storage được ghi flash; mỗi "
       "bản ghi có số thứ tự và mã CRC-16 nên bản ghi dở do mất điện bị bỏ qua khi đọc lại. Điện năng được ghi mỗi "
       "10 phút vào ô kế tiếp, trang chỉ bị xóa khi đầy 15 ô, nên tuổi thọ flash khoảng 2,85 năm. Khi điện áp lưới mất "
       "(dưới 110 V sau khi đã ổn định trên 176 V), T_Measure phát hiện trong 1 khung 20 ms và T_Storage ghi khẩn bản "
       "ghi 64 B vào ô cuối đã xóa sẵn trong khoảng 2 ms, lúc tụ 2200 µF còn giữ nguồn. Đồng hồ thời gian thực chạy bằng "
       "thạch anh 32,768 kHz và pin CR2032 nên giữ đúng ngày giờ."))
a(body("OLED 128 × 64 có 4 trang: TỔNG (công suất, điện áp, dòng điện, hệ số công suất, điện năng, tiền điện), THIẾT BỊ "
       "(trạng thái, công suất, điện năng, tiền của từng thiết bị và phần “Khác”), CHẨN ĐOÁN (so sánh với PZEM khi bật) "
       "và HỆ THỐNG (phiên bản, thời gian chạy, nguyên nhân khởi động lại). Bấm nhanh Chọn để đổi trang, bấm nhanh Học "
       "để vào màn CHỌN TÊN; giữ Chọn 5 s để xóa kWh và bắt đầu kỳ mới, giữ cả 2 nút 5 s để xóa tập học (Phụ lục D). "
       "Mọi thao tác xóa có đếm ngược trên OLED và chỉ thực hiện khi OLED đang chạy bình thường; thả tay trước 5 s thì "
       "hủy, để không mất dữ liệu vì bấm nhầm."))
a(body("Nút được đọc bằng ngắt cạnh kết hợp kiểm định kỳ trong tác vụ T_UI (Hình 3.12): thả tay trước 1 s là bấm nhanh; "
       "giữ quá 1 s thì bắt đầu đếm ngược và thực hiện ở 5 s."))
a(img_new("g3_9_xu_ly_nut.png", max_w=14.8))
a(caption("Hình 3.12 Lưu đồ xử lý nút (tác vụ T_UI)"))

a(heading(2, "3.4 Đánh giá đáp ứng các thông số thiết kế"))
a(body("Mạch được so với đồng hồ PZEM-004T v3 [8] trên 3 loại tải ngày 18/12/2026 (firmware 1.2.0), lấy trung bình các "
       "khung 20 ms của mạch và các mẫu 1 s của PZEM trong cùng khoảng thời gian (Bảng 3.6)."))
B += tbl("Bảng 3.6 So sánh số đo của mạch với PZEM-004T", [1954, 900, 1150, 1150, 1000, 1000, 1000, 1200],
         ["Tải", "Thời gian", "P mạch (W)", "P PZEM (W)", "Lệch P", "Lệch V", "Lệch I", "PF mạch / PZEM"], [
    ["Ấm đun (điện trở)", "30 s", "1404,26", "1409,17", "−0,35 %", "−0,45 %", "+0,07 %", "0,999 / 1,000"],
    ["Quạt (cảm)", "30 s", "27,10", "27,56", "−1,67 %", "−0,49 %", "+0,15 %", "0,794 / 0,807"],
    ["Sạc laptop (phi tuyến)", "120 s", "15,46", "15,93", "−2,96 %", "−0,48 %", "−4,27 %", "0,530 / 0,525"],
    ["Sạc laptop + quạt", "30 s", "41,25", "42,18", "−2,20 %", "−0,44 %", "−2,33 %", "0,808 / 0,804"],
], ["left"] + ["center"] * 7)
a(body("Công suất P lệch từ −0,35 % đến −2,96 %, đạt NFR1 với cả tải điện trở, tải cảm và tải phi tuyến; điện áp lệch "
       "khoảng −0,5 %, đạt NFR2. Dòng của sạc laptop lệch −4,27 % nhưng ở mức 0,13 A, ngoài điều kiện I ≥ 0,5 A của "
       "NFR2. Với sạc laptop, Q của mạch (1,1 var) khác PZEM (25,5 var) vì Q phía PZEM được tính bằng √((V·I)² − P²), "
       "tức công suất không tác dụng N, còn mạch tính Q_{1} (mục 2.2). Điện năng cộng trong 3,5 giờ "
       "(15–16/12/2026, tải 40–46 W) là 147 Wh so với 148 Wh của PZEM, lệch −0,7 %. Hình 3.13 là các màn hình OLED khi thiết bị đang chạy."))
a(khung_anh("[Dán ảnh ghép các màn hình OLED vào khung này: TỔNG, THIẾT BỊ, CHẨN ĐOÁN, HỆ THỐNG, CHỌN TÊN, LẤY MẪU]"))
a(caption("Hình 3.13 Kết quả hiển thị trên OLED"))
a(body("Sau 8.911 s chạy liên tục (18/12/2026), mạch xử lý 445.560 khung, đúng 50 khung/s, không mất khung và không lỗi "
       "watchdog; xử lý một khung lâu nhất 28.765 chu kỳ máy, tức 0,4 ms trong 20 ms (2 % CPU). Firmware dùng 61.244/61.440 B flash và "
       "19.120/19.456 B RAM; 119 phép thử trên máy tính đều đạt. Thử mất điện 4 lần (15/12/2026): 3 lần ghi khẩn đúng, "
       "1 lần không ghi khẩn (điện năng vẫn giữ tới lần lưu định kỳ gần nhất)."))
a(body("Trên dữ liệu thu ngày 14/12/2026 (8 phiên, 128 sự kiện có nhãn của 5 thiết bị), đánh giá bỏ-một-phiên cho "
       "128/128 sự kiện đúng, không có sự kiện giả, bản C giống từng bit với mô hình Python; con số này lạc quan vì các "
       "ngưỡng h3 được chọn trên chính bộ dữ liệu đó. Trên mạch thật, mạch nhận đúng cả 3 thiết bị đã học bằng nút. Khi "
       "chạy dài có sạc laptop (18/12/2026), công suất tổng dao động từ khoảng 37 W lên 50–57 W, dòng hài bậc 3 từ 45 mA "
       "lên 96–126 mA, vượt ngưỡng 25 mA, nên trong 8 giờ mạch ghi khoảng 1.180 sự kiện và phần “Khác” chiếm 81 % điện "
       "năng; tổng điện năng và tiền điện vẫn đúng (291 Wh, 597 đồng theo (3.10)) nhưng NFR4 chưa đạt."))
a(ph("[Cần bổ sung: phiên thử 5 thiết bị, mỗi thiết bị 2 lần bật/tắt, ghi bằng nilm_eval.py board rồi chấm bằng score; "
     "điền ma trận nhầm lẫn và tỉ lệ đúng so với NFR3.]"))
B += tbl("Bảng 3.7 Đánh giá đáp ứng các thông số và ràng buộc thiết kế", [1250, 2600, 3904, 1600],
         ["Mã", "Chỉ tiêu", "Kết quả", "Đánh giá"], [
    ["FR1–FR3", "Đo, phát hiện, nhận dạng", "Bảng 3.6; 128/128 sự kiện (dữ liệu 14/12); 3/3 thiết bị thử trên mạch",
     "Đạt"],
    ["FR4–FR5", "Học bằng nút; kWh, tiền điện", "Thử trên mạch; kWh lệch −0,7 % so với PZEM", "Đạt"],
    ["FR6–FR9", "Hiển thị, lưu, UART, PZEM", "Thử trên mạch", "Đạt"],
    ["NFR1", "P ≤ 5 %", "−0,35 % đến −2,96 %", "Đạt"],
    ["NFR2", "V ≤ 2 %; I ≤ 3 % khi I ≥ 0,5 A", "V −0,5 %; I +0,07 % ở 6,4 A", "Đạt"],
    ["NFR3", "Nhận dạng đúng ≥ 80 %", "[cần điền sau phiên thử 5 thiết bị]", "[cần điền]"],
    ["NFR4", "Phát hiện ≥ 95 %; báo sai ≤ 1 lần/giờ",
     "100 % trên dữ liệu 14/12; khoảng 1.180 sự kiện trong 8 giờ khi có sạc laptop", "Chưa đạt khi có sạc laptop"],
    ["NFR5", "Trễ hiển thị ≤ 3 s", "OLED cập nhật mỗi 200 ms, sự kiện xác nhận sau 1 s ổn định (chưa đo riêng)",
     "Đạt theo thiết kế"],
    ["NFR6", "0–10 A, 180–250 V", "Mô phỏng 10 A, 198 V; đo thật tới 6,4 A", "Đạt"],
    ["NFR7", "An toàn điện", "Cầu chì, MOV, cách ly ≥ 6 mm; vỏ che: [cần điền]", "[cần điền]"],
    ["NFR8", "Chi phí ≤ 700.000 đ", "517.835 đ một bộ (Phụ lục A)", "Đạt"],
    ["NFR9, RB2", "Mạch in 1 mặt, xuyên lỗ, ≤ 150 × 100 mm", "145 × 98 mm, 1 lớp đồng, không dây nối", "Đạt"],
    ["NFR10", "Tự tiêu thụ ≤ 2 W", "[cần đo]", "[cần điền]"],
    ["NFR11", "Mất ≤ 10 phút điện năng", "Lưu mỗi 10 phút; ghi khẩn đúng 3/4 lần thử", "Đạt"],
    ["RB1", "Hạn chế module", "Chỉ dùng module Blue Pill, OLED; PZEM chỉ để hiệu chuẩn, dự phòng", "Đạt"],
    ["RB3", "Xử lý trên vi điều khiển, không Wi-Fi", "Mọi xử lý chạy trên STM32F103C8T6", "Đạt"],
    ["RB4", "Quy trình top-down", "Chức năng (Bảng 3.1) → khối (Hình 3.1) → mạch từng khối (mục 3.2) → "
                                  "firmware (mục 3.3); khối nguồn tính sau cùng", "Đạt"],
], ["left", "left", "left", "left"])
a(body("Hạn chế: độ đúng nhận dạng mới đo trên dữ liệu đã dùng để chỉnh ngưỡng, chưa thử nhiều thiết bị chạy chồng "
       "nhau; không tách được thiết bị bật cùng lúc; thiết bị dưới khoảng 20 W không có dòng hài rõ thì không phát hiện "
       "được; tiền điện là ước tính (mục 3.3.2)."))

# ============================ KẾT LUẬN
a(heading(1, "KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN"))
a(body("Nhóm đã hoàn thành một thiết bị NILM chạy độc lập trên STM32F103C8T6 với đủ 9 chức năng ở Bảng 3.1: đo các đại "
       "lượng điện, phát hiện và nhận dạng thiết bị bằng kNN, học thiết bị mới bằng 2 nút, cộng điện năng và tiền điện "
       "cho từng thiết bị, giữ số liệu khi mất điện. Thiết bị đáp ứng các ràng buộc của giảng viên: mạch đo và nguồn tự "
       "thiết kế trên mạch in 1 mặt xuyên lỗ, mọi xử lý chạy trên vi điều khiển, chi phí vật tư 517.835 đ một bộ. Độ "
       "chính xác đo đạt chỉ tiêu với cả tải điện trở, tải cảm và tải phi tuyến (P lệch ≤ 2,96 %, điện năng lệch "
       "−0,7 %); thuật toán nhận đúng 128/128 sự kiện trên dữ liệu thu và bản C khớp từng bit với mô hình Python."))
a(body("Các việc còn phải làm: phiên thử nhận dạng 5 thiết bị trên mạch (NFR3), giảm sự kiện giả khi có sạc laptop "
       "(NFR4), đo công suất tự tiêu thụ (NFR10) và làm vỏ che phần 220 V (NFR7)."))
a(body("Hướng phát triển:"))
a(item("Chuyển sang vi điều khiển nhiều flash hơn (ví dụ STM32F103CB 128 KB, cùng chân; flash hiện chỉ còn khoảng "
       "200 B) để thêm tính năng quản lý từng thiết bị."))
a(item("Thêm đặc trưng quá độ (dòng khởi động) và hài bậc 5 để phân biệt các thiết bị có ΔP gần nhau; nhận dạng thiết bị "
       "nhiều trạng thái (quạt nhiều số, máy giặt) bằng mô hình máy trạng thái."))
a(item("Thêm kết nối không dây để xem lịch sử tiêu thụ trên điện thoại."))

# ------------------------------------------------------------------------------------------------ phần sau: TLTK, phụ lục
BACK = list(E[387:])
for i, x in enumerate(BACK):
    t = chu(x)
    if x.startswith("<w:p ") and (t == "TÀI LIỆU THAM KHẢO" or t.startswith("PHỤ LỤC ")) and \
            'w:pageBreakBefore w:val="1"' in x:
        _bm[0] += 1
        bm = f"_heading=h.bc20n{_bm[0]}"
        k = x.index("<w:rPr>", x.index("<w:pPr>"))
        assert k < x.index("</w:pPr>")
        x = x[:k] + '<w:outlineLvl w:val="0"/>' + x[k:]
        e = x.index("</w:pPr>") + 8
        x = (x[:e] + f'<w:bookmarkStart w:colFirst="0" w:colLast="0" w:name="{bm}" w:id="{_bm[0]}"/>'
             f'<w:bookmarkEnd w:id="{_bm[0]}"/>' + x[e:])
        HEADS.append((1, t, bm))
        BACK[i] = x
_ib = [i for i, x in enumerate(BACK) if chu(x).startswith("[Cần bổ sung: Mở hardware/NILM_Board")]
assert len(_ib) == 1
BACK[_ib[0]:_ib[0] + 1] = [
    body("Hình B.1 là sơ đồ nguyên lý toàn mạch, chia thành 5 vùng A–E như mục 3.2; mạch in ở Hình 3.6."),
    img_new("pl_b_so_do_nguyen_ly.png", max_w=13.5),
    caption("Hình B.1 Sơ đồ nguyên lý toàn mạch (KiCad 10, khổ A3)"),
]
for x in BACK:
    for name in re.findall(r'w:name="(_dm_bang_[A-Z]_\d+)"', x):
        CAPS.append(("bang", chu(x), name))

# ------------------------------------------------------------------------------------------------ mục lục
TOC = E[45]
TPS = re.findall(r'<w:p [^>]*>.*?</w:p>', TOC, re.S)
T_FIRST = TPS[0]
T_H1 = next(p for p in TPS[1:] if '<w:ind w:firstLine="0"/>' in p)
T_H2 = next(p for p in TPS if '<w:ind w:left="360" w:firstLine="0"/>' in p)
T_H3 = next(p for p in TPS if '<w:ind w:left="720"/>' in p)
assert TPS[-1] not in (T_H1, T_H2, T_H3)
END_RUN = '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
assert TPS[-1].endswith(END_RUN + "</w:p>")


def link_entry(tpl, text, bm, page):
    old = re.search(r'w:anchor="([^"]+)"', tpl).group(1)
    p = set_pid(tpl).replace(f'w:anchor="{old}"', f'w:anchor="{bm}"').replace(f"PAGEREF {old} ", f"PAGEREF {bm} ")
    p, n1 = re.subn(r'(<w:hyperlink [^>]*><w:r><w:rPr>(?:(?!</w:rPr>).)*</w:rPr><w:t xml:space="preserve">)[^<]*'
                    r'(</w:t><w:tab/>)', lambda m: m.group(1) + esc(text) + m.group(2), p, flags=re.S)
    p, n2 = re.subn(r'(<w:fldChar w:fldCharType="separate"/></w:r><w:r><w:rPr>(?:(?!</w:rPr>).)*</w:rPr>'
                    r'<w:t xml:space="preserve">)\d+(</w:t>)', lambda m: m.group(1) + page + m.group(2), p,
                    flags=re.S)
    assert n1 == 1 and n2 == 1, (text, n1, n2)
    return p


toc_ps = []
for j, (lv, text, bm) in enumerate(HEADS):
    tpl = T_FIRST if j == 0 else {1: T_H1, 2: T_H2, 3: T_H3}[lv]
    assert j > 0 or lv == 1
    toc_ps.append(link_entry(tpl, text, bm, PAGES.get("H:" + text, "0")))
toc_ps[-1] = toc_ps[-1][:-len("</w:p>")] + END_RUN + "</w:p>"
i0 = TOC.index(TPS[0])
i1 = TOC.index(TPS[-1]) + len(TPS[-1])
TOC_NEW = TOC[:i0] + "".join(toc_ps) + TOC[i1:]

dm_h = [link_entry(E[47], t, n, PAGES.get(n, "0")) for k, t, n in CAPS if k == "hinh"]
dm_b = [link_entry(E[47], t, n, PAGES.get(n, "0")) for k, t, n in CAPS if k == "bang"]

# ------------------------------------------------------------------------------------------------ từ viết tắt
BO_TVT = {"CT", "DFT", "FIR", "IIR", "IWDG", "MCU", "PA", "PCB"}
THEM_TVT = [
    ("LED", "Light-Emitting Diode – điốt phát quang"),
    ("SWD", "Serial Wire Debug – giao tiếp nạp và gỡ lỗi của lõi ARM"),
    ("USB", "Universal Serial Bus – chuẩn giao tiếp nối tiếp đa năng"),
    ("BOM", "Bill of Materials – danh sách linh kiện và vật tư"),
    ("CPU", "Central Processing Unit – bộ xử lý trung tâm"),
    ("DRC", "Design Rule Check – kiểm tra luật thiết kế mạch in"),
    ("ERC", "Electrical Rule Check – kiểm tra luật điện trên sơ đồ nguyên lý"),
    ("FR", "Functional Requirement – mã chức năng của hệ thống (Bảng 3.1)"),
    ("KH", "Kế hoạch (bảng, hình và cột ngày trong phần Kế hoạch và phân công công việc)"),
    ("NFR", "Non-Functional Requirement – mã thông số thiết kế (Bảng 1.1)"),
    ("RAM", "Random-Access Memory – bộ nhớ truy cập ngẫu nhiên"),
    ("RB", "Ràng buộc thiết kế do giảng viên đặt (mục 1.3)"),
    ("TV", "Thành viên của nhóm (TV1, TV2, TV3)"),
    ("VAT", "Value-Added Tax – thuế giá trị gia tăng"),
]


def tu_viet_tat(tb):
    rows = re.findall(r'<w:tr[ >].*?</w:tr>', tb, re.S)
    head, data = rows[0], rows[1:]
    keep = {}
    for r in data:
        k = chu(re.findall(r'<w:tc>.*?</w:tc>', r, re.S)[0])
        if k not in BO_TVT:
            keep[k] = r
    tpl = data[0]
    for k, v in THEM_TVT:
        assert k not in keep, k
        r = set_pid(tpl)
        ts = re.findall(r'<w:t xml:space="preserve">[^<]*</w:t>', r)
        assert len(ts) == 2, ts
        r = r.replace(ts[0], f'<w:t xml:space="preserve">{esc(k)}</w:t>', 1)
        r = r.replace(ts[1], f'<w:t xml:space="preserve">{esc(v)}</w:t>', 1)
        keep[k] = r
    assert len(keep) == len(data) - len(BO_TVT) + len(THEM_TVT)
    body_rows = [keep[k] for k in sorted(keep, key=str.lower)]
    i0 = tb.index(rows[0])
    i1 = tb.index(rows[-1]) + len(rows[-1])
    return tb[:i0] + head + "".join(body_rows) + tb[i1:]


assert "Analog-to-Digital" in E[83]
TVT = tu_viet_tat(E[83])
_g = '<w:gridCol w:w="4677"/><w:gridCol w:w="4677"/>'
assert TVT.count(_g) == 2
TVT = TVT.replace(_g, '<w:gridCol w:w="1800"/><w:gridCol w:w="7554"/>')

# ------------------------------------------------------------------------------------------------ ghép
DM_BANG = E[61].replace('<w:pageBreakBefore w:val="1"/>', '<w:pageBreakBefore w:val="0"/>', 1).replace('<w:spacing w:after="360" w:before="0"', '<w:spacing w:after="360" w:before="480"', 1)
assert DM_BANG.count('w:before="480"') == 1 and 'w:pageBreakBefore w:val="0"' in DM_BANG
# Lời cảm ơn: nhóm đã xóa dòng nhắc "[nhớ sửa lại nha]" trên bản Word 24/12 09:53
DAU = [e for e in E[:44] if chu(e) != "[nhớ sửa lại nha]"]
assert len(DAU) == 43
SECT_DAU = E[86].replace('<w:pgNumType w:start="1"/>', '<w:pgNumType w:fmt="lowerRoman" w:start="1"/>')
assert 'lowerRoman' in SECT_DAU
OUT = DAU + KH + [E[44], TOC_NEW, E[46]] + dm_h + [DM_BANG] + dm_b + [E[82], TVT, SECT_DAU] + B + BACK
doc = HEAD + "".join(OUT) + TAIL

pids = re.findall(r'w14:paraId="([0-9A-F]+)"', doc)
dup = {p for p in pids if pids.count(p) > 1} if len(pids) != len(set(pids)) else set()
assert not dup, sorted(dup)[:10]
bmids = re.findall(r'<w:bookmarkStart [^>]*w:id="(\d+)"', doc)
assert len(bmids) == len(set(bmids)), "trùng id bookmark"
dps = re.findall(r'<wp:docPr id="(\d+)"', doc)
assert len(dps) == len(set(dps)), "trùng docPr id"
for t in ("CHƯƠNG 4", "CHƯƠNG 5", "mục 6.", "mục 7.", "mục 8.", "Bảng 5.", "Hình 6.", "Hình 7."):
    assert t not in chu("".join(B)), t

# bỏ quan hệ ảnh không còn dùng (và tệp ảnh nếu không tệp .rels nào khác trỏ tới)
used = set(re.findall(r'r:(?:embed|id|link)="([^"]+)"', doc))
other_rels = ""
for root, _, files in os.walk(X):
    for fn in files:
        pth = os.path.join(root, fn)
        if fn.endswith(".rels") and os.path.abspath(pth) != os.path.abspath(RELS):
            other_rels += open(pth, encoding="utf-8").read()
removed = []
for rel in re.findall(r'<Relationship [^>]*/>', rels):
    if 'relationships/image"' not in rel:
        continue
    rid = re.search(r' Id="([^"]+)"', rel).group(1)
    if rid in used:
        continue
    target = re.search(r'Target="([^"]+)"', rel).group(1)
    rels = rels.replace(rel, "")
    fn = os.path.basename(target)
    if fn not in other_rels and f'Target="{target}"' not in rels:
        os.remove(os.path.join(X, "word", target.replace("/", os.sep)))
    removed.append(target)
print("bỏ ảnh không dùng:", removed)

open(DOC, "w", encoding="utf-8", newline="").write(doc)
open(RELS, "w", encoding="utf-8", newline="").write(rels)
print(f"{len(HEADS)} tiêu đề, {sum(c[0] == 'hinh' for c in CAPS)} hình, {sum(c[0] == 'bang' for c in CAPS)} bảng; "
      f"{len(B)} phần tử thân bài;", "có số trang" if PAGES else "số trang tạm = 0")
