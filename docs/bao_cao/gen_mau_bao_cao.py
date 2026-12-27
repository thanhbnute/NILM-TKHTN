"""Tạo mẫu báo cáo đồ án môn học Thiết kế hệ thống nhúng (NILM) theo kiểu trình bày ĐATN HCMUTE.

Chạy:  py -3.11 -I docs/bao_cao/gen_mau_bao_cao.py
Ra:    docs/bao_cao/Mau_BaoCao_NILM.docx

Thông số trình bày (sửa ở khối CẤU HÌNH bên dưới rồi chạy lại):
- A4, Times New Roman 13, giãn dòng 1,5, căn đều, thụt đầu dòng 1,27 cm.
- Lề trên 2,5 / dưới 2,5 / trái 2,5 / phải 2 cm, số trang góc phải (theo hướng dẫn ĐATN khoa FAE–HCMUTE tìm qua
  kết quả tìm kiếm 18/12/2026; chưa đọc được bản PDF gốc, cần đối chiếu yêu cầu của thầy).
- Phần đầu (nhận xét → danh mục) đánh số trang i, ii, iii…; từ Chương 1 đánh số 1, 2, 3…
- Mục lục, danh mục hình, danh mục bảng là trường (field) của Word: mở file, Word hỏi cập nhật thì chọn Yes,
  hoặc bấm Ctrl+A rồi F9.
- Chữ xám nghiêng trong ngoặc vuông là gợi ý: viết nội dung thật rồi xóa đi.
"""
import os
import sys

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "Mau_BaoCao_NILM.docx")

# ---------------------------------------------------------------- CẤU HÌNH
FONT = "Times New Roman"
BODY_PT = 13
MARGIN_CM = dict(top=2.5, bottom=2.5, left=2.5, right=2.0)
INDENT_CM = 1.27
HEADER_TEXT = "Đồ án môn học Thiết kế hệ thống nhúng – Nhóm 3"
GUIDE_COLOR = RGBColor(0x80, 0x80, 0x80)

COVER = {
    "bo": "BỘ GIÁO DỤC VÀ ĐÀO TẠO",
    "truong": "TRƯỜNG ĐẠI HỌC CÔNG NGHỆ KỸ THUẬT THÀNH PHỐ HỒ CHÍ MINH",
    "khoa": "KHOA ĐIỆN – ĐIỆN TỬ",
    "loai": "BÁO CÁO ĐỒ ÁN MÔN HỌC",
    "mon": "THIẾT KẾ HỆ THỐNG NHÚNG",
    "nganh": "NGÀNH: HỆ THỐNG NHÚNG VÀ IoT",
    "de_tai": "THIẾT BỊ NHẬN DẠNG THIẾT BỊ ĐIỆN TỪ MỘT ĐIỂM ĐO (NILM) VÀ TÍNH TIỀN ĐIỆN THEO TỪNG THIẾT BỊ",
    "gvhd": "PGS.TS Phan Văn Ca",
    "lop": "[Mã lớp học phần]",
    "sv": [("[Họ và tên sinh viên 1]", "[MSSV]"), ("[Họ và tên sinh viên 2]", "[MSSV]"),
           ("[Họ và tên sinh viên 3]", "[MSSV]")],
    "noi_ngay": "Tp. Hồ Chí Minh, tháng 12 năm 2026",
}

ABBR = [
    ("ADC", "Analog-to-Digital Converter – bộ chuyển đổi tương tự sang số"),
    ("CT", "Current Transformer – biến dòng"),
    ("DMA", "Direct Memory Access – truy cập bộ nhớ trực tiếp"),
    ("DSP", "Digital Signal Processing – xử lý tín hiệu số"),
    ("I2C", "Inter-Integrated Circuit – chuẩn giao tiếp nối tiếp 2 dây"),
    ("kNN", "k-Nearest Neighbors – thuật toán k láng giềng gần nhất"),
    ("MCU", "Microcontroller Unit – vi điều khiển"),
    ("NILM", "Non-Intrusive Load Monitoring – giám sát tải không xâm nhập"),
    ("OLED", "Organic Light-Emitting Diode – màn hình điốt phát quang hữu cơ"),
    ("PA", "Phương án"),
    ("PCB", "Printed Circuit Board – mạch in"),
    ("PF", "Power Factor – hệ số công suất"),
    ("RMS", "Root Mean Square – giá trị hiệu dụng"),
    ("RTC", "Real-Time Clock – đồng hồ thời gian thực"),
    ("RTOS", "Real-Time Operating System – hệ điều hành thời gian thực"),
    ("UART", "Universal Asynchronous Receiver-Transmitter – giao tiếp nối tiếp không đồng bộ"),
]

# Bảng yêu cầu chức năng ở đầu mục 3.1 (theo docs/00 B2, đã cập nhật theo bản firmware v1.2)
FR_TABLE = [
    ("FR1", "Đo các đại lượng điện", "Đo Vrms, Irms, P, Q, PF, f của tổng tải, cập nhật mỗi 1 s"),
    ("FR2", "Phát hiện sự kiện", "Phát hiện thiết bị bật/tắt, chỉ xét thiết bị ≥ 20 W"),
    ("FR3", "Nhận dạng thiết bị", "Nhận dạng thiết bị đã học bằng kNN; báo \u201ckhông xác định\u201d khi không khớp"),
    ("FR4", "Học thiết bị mới", "Học bằng 2 nút: chọn tên, bật thiết bị để lấy mẫu, tự lưu; tối đa 6 thiết bị × 10 mẫu"),
    ("FR5", "Tính điện năng và tiền điện", "Cộng kWh cho từng thiết bị và phần \u201cKhác\u201d; tính tiền theo biểu giá "
                                           "5 bậc, VAT 8 %"),
    ("FR6", "Hiển thị và thao tác", "OLED nhiều trang (tổng, thiết bị, chẩn đoán, hệ thống); bấm hoặc giữ nút để đổi "
                                    "trang, học, xóa kWh, xóa tập học"),
    ("FR7", "Lưu dữ liệu khi mất điện", "Lưu kWh và tập học vào flash nội; RTC giữ giờ bằng pin CR2032"),
    ("FR8", "Giao tiếp máy tính", "Nhận lệnh và xuất dữ liệu đo qua UART để thu dữ liệu, cài giờ, nạp tập học"),
    ("FR9", "Đọc đồng hồ chuẩn PZEM", "Đọc PZEM-004T qua Modbus-RTU để hiệu chuẩn và làm phương án dự phòng"),
]

# Bảng yêu cầu phi chức năng (docs/00 B2), cũng ở mục 3.1
NFR_TABLE = [
    ("NFR1", "Sai số công suất P so với PZEM (tải ≥ 100 W)", "≤ 5 % (Mốc 1)"),
    ("NFR2", "Sai số Vrms; sai số Irms khi I ≥ 0,5 A", "≤ 2 %; ≤ 3 %"),
    ("NFR3", "Tỉ lệ nhận dạng đúng (5 thiết bị, ≥ 20 sự kiện)", "≥ 80 % (Mốc 2)"),
    ("NFR4", "Phát hiện sự kiện; báo sai", "≥ 95 %; ≤ 1 lần/giờ"),
    ("NFR5", "Độ trễ hiển thị sau khi tải ổn định", "≤ 3 s"),
    ("NFR6", "Dải đo", "0–10 A, 180–250 V"),
    ("NFR7", "An toàn điện", "Có cầu chì; cách ly cao áp – hạ áp ≥ 6 mm trên mạch in; có vỏ che phần 220 V"),
    ("NFR8", "Chi phí vật tư 1 bộ (không tính dụng cụ)", "≤ 700.000 đ"),
    ("NFR9", "Mạch in", "1 mặt, linh kiện xuyên lỗ, làm thủ công, ≤ 150 × 100 mm"),
    ("NFR10", "Công suất tự tiêu thụ", "≤ 2 W"),
    ("NFR11", "Thời hạn hoàn thành", "22/12/2026"),
    ("NFR12", "Điện năng bị mất khi mất điện đột ngột", "≤ 10 phút tích lũy"),
]

# (tiêu đề chương, [(mục cấp 2, [mục cấp 3...], gợi ý)])
CHAPTERS = [
    ("GIỚI THIỆU", [
        ("Đặt vấn đề", [], "Vì sao cần biết từng thiết bị dùng bao nhiêu điện; NILM là gì (đo ở 1 điểm, suy ra từng tải)."),
        ("Mục tiêu và phạm vi đề tài", [],
         "Thiết bị gắn đầu ổ cắm kéo dài: đo V, I, phát hiện bật/tắt, nhận dạng bằng kNN, cộng kWh và tiền điện 5 bậc "
         "cho từng thiết bị; mọi xử lý trên MCU, không Wi-Fi. Phạm vi: tải ≥ 20 W, tối đa 6 thiết bị, dòng đến 10 A. "
         "Ràng buộc của thầy: ít module, mạch in 1 mặt làm tay, linh kiện xuyên lỗ, thiết kế top-down."),
        ("Bố cục báo cáo", [], "Tóm tắt nội dung từng chương trong 1–2 câu."),
    ]),
    ("CƠ SỞ LÝ THUYẾT", [
        ("Giám sát tải không xâm nhập (NILM)", [],
         "Hart 1992 [1]: đo một điểm rồi tách tải; phương pháp dựa trên sự kiện bật/tắt; đặc trưng ΔP, ΔQ, hài."),
        ("Đo công suất điện xoay chiều", [],
         "Vrms = √(Σv²/N), P = Σv·i/N, Q bằng v trễ 1/4 chu kỳ, S, PF = P/S; sóng hài và thuật toán Goertzel."),
        ("Lấy mẫu tín hiệu và bộ chuyển đổi ADC", [],
         "Định lý lấy mẫu, chồng phổ, lọc chống chồng phổ; ADC STM32 lấy mẫu đồng thời 2 kênh [4]; số học "
         "fixed-point trên MCU không có FPU."),
        ("Thuật toán k láng giềng gần nhất (kNN)", [], "Khoảng cách, chuẩn hóa đặc trưng, bỏ phiếu, ngưỡng loại bỏ."),
        ("Hệ điều hành thời gian thực FreeRTOS", [],
         "Tác vụ, mức ưu tiên, lập lịch, đồng bộ giữa các tác vụ (Lecture 10)."),
    ]),
    ("PHÂN TÍCH YÊU CẦU", [
        ("Yêu cầu chức năng và phi chức năng", [],
         "Sau hai bảng, phân tích thành đoạn văn liền mạch: đầu vào, xử lý, đầu ra của từng chức năng; quan hệ giữa các "
         "chức năng (FR1 → FR2 → FR3 → FR5, FR4 bổ sung tập học cho FR3, FR7 giữ kết quả của FR4 và FR5); chức năng "
         "nào cho người dùng, chức năng nào cho phát triển và hiệu chuẩn (FR8, FR9). Với yêu cầu phi chức năng: chỉ "
         "tiêu nào ràng buộc phần cứng (NFR1, 2, 6, 7, 9), thuật toán (NFR3, 4, 5), dự án (NFR8, 11); mỗi chỉ tiêu được "
         "kiểm ở chương Kết quả thực nghiệm. Nguồn: docs/00 mục B2.",
         [("Các yêu cầu chức năng của hệ thống", ("Mã", "Chức năng", "Mô tả ngắn"), (1.6, 4.4, 10.5), FR_TABLE),
          ("Các yêu cầu phi chức năng của hệ thống", ("Mã", "Yêu cầu", "Chỉ tiêu"), (1.8, 7.2, 7.5), NFR_TABLE)]),
        ("Phân tích chức năng", [],
         "Sơ đồ khối chức năng và máy trạng thái giao diện (nút Học/Chọn). Nguồn: docs/00 mục B3, spec học bằng nút."),
    ]),
    ("LỰA CHỌN GIẢI PHÁP VÀ THIẾT BỊ", [
        ("Lựa chọn phương án đo", [],
         "Ma trận quyết định 6 tiêu chí có trọng số: CT + biến áp + ADC 89 %, PZEM 60 %, ACS712 58 %, HLW8032 53 %. "
         "Chiến lược 2 phương án: tự thiết kế mạch đo, PZEM-004T làm dự phòng và đồng hồ chuẩn. Nguồn: docs/00 B4.1."),
        ("Lựa chọn các khối chức năng còn lại", [],
         "Đo áp, nguồn, hiển thị, lưu trữ, đồng hồ, hệ điều hành, thuật toán, giao tiếp PC. Nguồn: docs/00 B4.2."),
        ("Lựa chọn vi điều khiển và thư viện phần mềm", [],
         "Đếm chân IO, ước RAM/flash trước rồi chọn STM32F103C8T6; HAL, FreeRTOS, stm32-ssd1306. Nguồn: docs/00 B5, B6."),
    ]),
    ("THIẾT KẾ PHẦN CỨNG", [
        ("Sơ đồ khối phần cứng", [], ""),
        ("Mạch đo điện áp và dòng điện", [],
         "Biến áp T1 9 VAC, phân áp 180 kΩ/12 kΩ, VMID_V; SCT-013-000, burden 180 Ω, VMID_I; lọc RC chống chồng phổ "
         "và bảo vệ chân ADC."),
        ("Khối nguồn", [], "Biến áp T2 → cầu 1N4007 → 2200 µF → L7805; cầu chì, MOV; thời gian giữ nguồn ≥ 44 ms."),
        ("Thiết kế mạch in", [], "KiCad, 145 × 98 mm, 1 mặt; cách ly cao áp – hạ áp ≥ 6 mm. "
                                 "Ảnh: hardware/NILM_Board/output/pcb_preview.png."),
        ("Mô phỏng kiểm tra thiết kế", [],
         "ngspice, Proteus: dùng để chọn linh kiện trước khi làm mạch; kết luận cuối dựa trên số đo thật ở chương "
         "Kết quả. Nguồn: sim/ket_qua/README.md."),
    ]),
    ("THIẾT KẾ THUẬT TOÁN NHẬN DẠNG THIẾT BỊ", [
        ("Phát hiện sự kiện và trích đặc trưng", [], "So trung vị đoạn ổn định trước/sau, ngưỡng 20 W; ΔP, ΔQ, chuẩn hóa."),
        ("Phân loại kNN và học thiết bị mới", [],
         "k = 3, ngưỡng loại bỏ = 3 × khoảng cách trung bình trong lớp; học 6 thiết bị × 10 mẫu, mẫu mới thay mẫu cũ."),
        ("Tính điện năng và tiền điện", [], "Ghép cặp bật–tắt, cộng kWh từng thiết bị; biểu giá 5 bậc từ 1/11/2026, VAT 8 %."),
        ("Đánh giá thuật toán trên dữ liệu thu", [],
         "Mô hình Python (python/nilm_ref.py, nilm_eval.py) chạy trên dữ liệu thu qua UART trước khi viết C."),
    ]),
    ("THIẾT KẾ FIRMWARE", [
        ("Kiến trúc phần mềm và các tác vụ", [],
         "Các lớp bsp/dev/dsp/nilm/services/app (docs/04); bảng task FreeRTOS: ưu tiên, chu kỳ, ngăn xếp."),
        ("Lấy mẫu và xử lý tín hiệu", [], "TIM3 3.200 Hz kích ADC kép, DMA vòng 2 × 64 cặp; ΣV², ΣI², ΣV·I mỗi 20 ms."),
        ("Hiện thực thuật toán trên vi điều khiển", [], "Fixed-point, khớp từng bit với mô hình Python."),
        ("Lưu trữ dữ liệu", [], "4 trang flash cuối: hiệu chuẩn, tập học, nhật ký kWh; ghi khẩn khi mất điện."),
        ("Giao diện người dùng", [], "Các trang OLED, học và xóa bằng 2 nút. Ảnh: docs/oled/."),
    ]),
    ("KẾT QUẢ THỰC NGHIỆM", [
        ("Sản phẩm sau thi công", [], "Ảnh mạch thật, hộp, cách lắp."),
        ("Độ chính xác đo", [], "P, V, I, PF so với PZEM với tải điện trở, quạt, sạc laptop; kWh lệch −0,7 % so với PZEM."),
        ("Độ chính xác nhận dạng", [], "Ma trận nhầm lẫn trên bộ thử 5 thiết bị."),
        ("Độ ổn định khi vận hành", [], "Trang HỆ THỐNG: khung mất, lỗi, reset; thử mất điện."),
        ("Đánh giá theo yêu cầu", [], "Bảng FR/NFR: chỉ tiêu, kết quả đo, đạt/không đạt."),
    ]),
    ("KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN", [
        ("Kết luận", [], "Kết quả đạt được so với mục tiêu ở 1.2, kèm hạn chế (flash gần đầy, chưa xóa riêng từng "
                         "thiết bị, Q lệch theo tần số lưới)."),
        ("Hướng phát triển", [], ""),
    ]),
]

REFS = [
    "G. W. Hart, “Nonintrusive appliance load monitoring,” Proc. IEEE, vol. 80, no. 12, pp. 1870–1891, Dec. 1992.",
    "STMicroelectronics, “STM32F103x8, STM32F103xB datasheet,” DS5319 Rev 20.",
    "STMicroelectronics, “RM0008 Reference manual STM32F101xx, STM32F102xx, STM32F103xx, STM32F105xx and "
    "STM32F107xx advanced Arm-based 32-bit MCUs.”",
    "STMicroelectronics, “AN3116 STM32's ADC modes and their applications,” Rev 1.",
    "OpenEnergyMonitor, “CT Sensors – Interfacing with an Arduino.” [Online]. Available: "
    "https://docs.openenergymonitor.org/electricity-monitoring/ct-sensors/interface-with-arduino.html",
    "Peacefair, “PZEM-004T V3.0 User Manual.”",
    "Phan Văn Ca, Bài giảng Thiết kế hệ thống nhúng, Lecture 01–10, Trường ĐH Công nghệ Kỹ thuật TP.HCM.",
    "[Bổ sung từ docs/00 mục 10: mỗi tài liệu một dòng, đánh số theo thứ tự trích dẫn lần đầu.]",
]

APPENDICES = [
    ("PHỤ LỤC A. DANH SÁCH LINH KIỆN VÀ CHI PHÍ", "bom/BOM_NILM.xlsx (tạo bằng bom/build_bom.py)."),
    ("PHỤ LỤC B. SƠ ĐỒ NGUYÊN LÝ VÀ MẠCH IN", "Xuất từ hardware/NILM_Board (KiCad)."),
    ("PHỤ LỤC C. MÃ NGUỒN CHÍNH", "Trích các hàm quan trọng; mô tả cấu trúc thư mục firmware/NILM_FW/App/."),
    ("PHỤ LỤC D. HƯỚNG DẪN SỬ DỤNG", "Cắm điện, đọc các trang OLED, học thiết bị bằng nút, xóa kWh/tập học, lệnh UART."),
]


# ---------------------------------------------------------------- tiện ích XML
def set_font(run_or_style_font, size=None, bold=None, italic=None, color=None):
    f = run_or_style_font
    f.name = FONT
    if size is not None:
        f.size = Pt(size)
    if bold is not None:
        f.bold = bold
    if italic is not None:
        f.italic = italic
    if color is not None:
        f.color.rgb = color


def east_asia(rpr_parent):
    """Gán Times New Roman cho cả eastAsia/cs để chữ tiếng Việt không đổi font."""
    rpr = rpr_parent.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for k in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(k), FONT)


def add_field(par, instr, placeholder):
    """Chèn trường Word (TOC, PAGE…) vào đoạn."""
    def fc(t):
        e = OxmlElement("w:fldChar")
        e.set(qn("w:fldCharType"), t)
        return e
    r1 = par.add_run()
    r1._r.append(fc("begin"))
    r2 = par.add_run()
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = f" {instr} "
    r2._r.append(it)
    r3 = par.add_run()
    r3._r.append(fc("separate"))
    par.add_run(placeholder)
    r5 = par.add_run()
    r5._r.append(fc("end"))


def sect_extra(section, borders=False, pgnum_fmt=None, start=None):
    sp = section._sectPr
    anchor = sp.find(qn("w:cols"))
    if borders:
        b = OxmlElement("w:pgBorders")
        b.set(qn("w:offsetFrom"), "page")
        for side in ("top", "left", "bottom", "right"):
            e = OxmlElement(f"w:{side}")
            e.set(qn("w:val"), "thinThickSmallGap")
            e.set(qn("w:sz"), "24")
            e.set(qn("w:space"), "24")
            e.set(qn("w:color"), "auto")
            b.append(e)
        anchor.addprevious(b)
    if pgnum_fmt:
        n = OxmlElement("w:pgNumType")
        n.set(qn("w:fmt"), pgnum_fmt)
        if start is not None:
            n.set(qn("w:start"), str(start))
        anchor.addprevious(n)


def para_border_bottom(par):
    ppr = par._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    bot = OxmlElement("w:bottom")
    for k, v in (("w:val", "single"), ("w:sz", "6"), ("w:space", "1"), ("w:color", "auto")):
        bot.set(qn(k), v)
    bdr.append(bot)
    # pBdr phải đứng trước shd/tabs/spacing/ind/jc… theo thứ tự lược đồ của pPr
    later = {qn(f"w:{t}") for t in ("shd", "tabs", "suppressAutoHyphens", "kinsoku", "wordWrap", "overflowPunct",
                                     "topLinePunct", "autoSpaceDE", "autoSpaceDN", "bidi", "adjustRightInd",
                                     "snapToGrid", "spacing", "ind", "contextualSpacing", "mirrorIndents",
                                     "suppressOverlap", "jc", "textDirection", "textAlignment", "textboxTightWrap",
                                     "outlineLvl", "divId", "cnfStyle", "rPr", "sectPr", "pPrChange")}
    nxt = next((c for c in ppr if c.tag in later), None)
    if nxt is None:
        ppr.append(bdr)
    else:
        nxt.addprevious(bdr)


def outline_level(style, lvl):
    ppr = style.element.get_or_add_pPr()
    o = OxmlElement("w:outlineLvl")
    o.set(qn("w:val"), str(lvl))
    ppr.append(o)


# ---------------------------------------------------------------- kiểu chữ
def setup_styles(doc):
    st = doc.styles
    normal = st["Normal"]
    set_font(normal.font, BODY_PT)
    east_asia(normal.element)
    pf = normal.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(6)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.first_line_indent = Cm(INDENT_CM)

    spec = {  # tên: (cỡ, đậm, nghiêng, căn, trước, sau, ngắt trang)
        "Heading 1": (14, True, False, WD_ALIGN_PARAGRAPH.CENTER, 0, 18, True),
        "Heading 2": (13, True, False, WD_ALIGN_PARAGRAPH.LEFT, 12, 6, False),
        "Heading 3": (13, True, True, WD_ALIGN_PARAGRAPH.LEFT, 6, 6, False),
    }
    for name, (sz, b, i, al, before, after, pb) in spec.items():
        s = st[name]
        set_font(s.font, sz, b, i, RGBColor(0, 0, 0))
        east_asia(s.element)
        p = s.paragraph_format
        p.alignment = al
        p.space_before = Pt(before)
        p.space_after = Pt(after)
        p.first_line_indent = Cm(0)
        p.line_spacing = 1.5
        p.keep_with_next = True
        p.page_break_before = pb

    # tiêu đề phần đầu (Lời cảm ơn, Mục lục…): như Heading 1 nhưng là kiểu riêng, vẫn vào mục lục (cấp 1)
    fm = st.add_style("Tieu de phan dau", WD_STYLE_TYPE.PARAGRAPH)
    fm.base_style = st["Normal"]
    set_font(fm.font, 14, True, False)
    fm.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fm.paragraph_format.first_line_indent = Cm(0)
    fm.paragraph_format.space_after = Pt(18)
    fm.paragraph_format.page_break_before = True
    fm.paragraph_format.keep_with_next = True
    outline_level(fm, 0)

    for name in ("Chu thich hinh", "Chu thich bang"):
        c = st.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        c.base_style = st["Normal"]
        set_font(c.font, 12, False, True)
        c.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        c.paragraph_format.first_line_indent = Cm(0)
        c.paragraph_format.space_before = Pt(3)
        c.paragraph_format.space_after = Pt(9)
        c.paragraph_format.line_spacing = 1.15

    g = st.add_style("Goi y", WD_STYLE_TYPE.PARAGRAPH)
    g.base_style = st["Normal"]
    set_font(g.font, 12, False, True, GUIDE_COLOR)

    for name in ("TOC 1", "TOC 2", "TOC 3"):
        try:
            t = st[name]
        except KeyError:
            t = st.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        t.base_style = st["Normal"]
        t.paragraph_format.first_line_indent = Cm(0)
        t.paragraph_format.space_after = Pt(0)
        t.paragraph_format.left_indent = Cm({"TOC 1": 0, "TOC 2": 0.6, "TOC 3": 1.2}[name])


# ---------------------------------------------------------------- các khối nội dung
def p(doc, text="", style=None, align=None, size=None, bold=None, italic=None, indent0=False, after=None):
    par = doc.add_paragraph(style=style)
    if text:
        r = par.add_run(text)
        if size or bold is not None or italic is not None:
            set_font(r.font, size, bold, italic)
    if align is not None:
        par.alignment = align
    if indent0:
        par.paragraph_format.first_line_indent = Cm(0)
    if after is not None:
        par.paragraph_format.space_after = Pt(after)
    return par


def guide(doc, text):
    return p(doc, f"[Gợi ý: {text}]", style="Goi y")


def cover(doc):
    C = WD_ALIGN_PARAGRAPH.CENTER
    for k, sz in (("bo", 13), ("truong", 13), ("khoa", 13)):
        p(doc, COVER[k], align=C, size=sz, bold=True, indent0=True, after=0)
    p(doc, "", indent0=True)
    p(doc, "[LOGO TRƯỜNG – chèn ảnh logo, rộng khoảng 4 cm]", align=C, italic=True, indent0=True, size=12)
    for _ in range(2):
        p(doc, "", indent0=True)
    p(doc, COVER["loai"], align=C, size=18, bold=True, indent0=True, after=0)
    p(doc, COVER["mon"], align=C, size=16, bold=True, indent0=True, after=0)
    p(doc, COVER["nganh"], align=C, size=13, bold=True, indent0=True)
    p(doc, "", indent0=True)
    p(doc, "ĐỀ TÀI:", align=C, size=14, bold=True, indent0=True, after=0)
    p(doc, COVER["de_tai"], align=C, size=16, bold=True, indent0=True)
    for _ in range(2):
        p(doc, "", indent0=True)

    t = doc.add_table(rows=0, cols=3)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    rows = [("GVHD:", COVER["gvhd"], ""), ("Lớp:", COVER["lop"], ""), ("SVTH (Nhóm 3):", "Họ và tên", "MSSV")]
    rows += [("", n, m) for n, m in COVER["sv"]]
    for a, b, c in rows:
        cells = t.add_row().cells
        for cell, txt, w in zip(cells, (a, b, c), (4.0, 7.0, 3.0)):
            cell.width = Cm(w)
            cp = cell.paragraphs[0]
            cp.paragraph_format.first_line_indent = Cm(0)
            cp.paragraph_format.space_after = Pt(0)
            r = cp.add_run(txt)
            set_font(r.font, 13, bold=(txt in ("GVHD:", "Lớp:", "SVTH (Nhóm 3):", "Họ và tên", "MSSV")))
    for _ in range(3):
        p(doc, "", indent0=True)
    p(doc, COVER["noi_ngay"], align=C, size=13, bold=True, indent0=True, after=0)


def front_matter(doc):
    p(doc, "NHẬN XÉT CỦA GIẢNG VIÊN HƯỚNG DẪN", style="Tieu de phan dau")
    for _ in range(12):
        p(doc, "." * 110, indent0=True, after=0)
    p(doc, "Điểm: ……………  (Bằng chữ: ……………………………)", indent0=True)
    p(doc, "Tp. Hồ Chí Minh, ngày …… tháng 12 năm 2026", align=WD_ALIGN_PARAGRAPH.RIGHT, italic=True, indent0=True,
      after=0)
    p(doc, "Giảng viên hướng dẫn", align=WD_ALIGN_PARAGRAPH.RIGHT, bold=True, indent0=True, after=0)
    p(doc, "(Ký và ghi rõ họ tên)", align=WD_ALIGN_PARAGRAPH.RIGHT, italic=True, indent0=True)

    p(doc, "LỜI CẢM ƠN", style="Tieu de phan dau")
    guide(doc, "Nửa trang: cảm ơn thầy hướng dẫn, khoa, các bạn hỗ trợ.")

    p(doc, "TÓM TẮT", style="Tieu de phan dau")
    guide(doc, "200–300 chữ: bài toán, giải pháp (phần cứng, firmware, thuật toán), kết quả chính có số liệu "
               "(P lệch …% so với PZEM, kWh lệch −0,7 %, nhận dạng đúng …%), kết luận.")
    p(doc, "Từ khóa: NILM, STM32, kNN, đo điện năng, FreeRTOS.", italic=True, indent0=True)

    p(doc, "MỤC LỤC", style="Tieu de phan dau")
    add_field(p(doc, indent0=True), 'TOC \\o "1-2" \\h \\z \\u',
              "[Bấm chuột phải → Update Field để tạo mục lục]")

    p(doc, "DANH MỤC HÌNH ẢNH", style="Tieu de phan dau")
    add_field(p(doc, indent0=True), 'TOC \\h \\z \\t "Chu thich hinh,1"',
              "[Bấm chuột phải → Update Field để tạo danh mục hình]")

    p(doc, "DANH MỤC BẢNG", style="Tieu de phan dau")
    add_field(p(doc, indent0=True), 'TOC \\h \\z \\t "Chu thich bang,1"',
              "[Bấm chuột phải → Update Field để tạo danh mục bảng]")

    p(doc, "DANH MỤC TỪ VIẾT TẮT", style="Tieu de phan dau")
    t = doc.add_table(rows=1, cols=2, style="Table Grid")
    hdr = ("Từ viết tắt", "Ý nghĩa")
    for c, txt in zip(t.rows[0].cells, hdr):
        r = c.paragraphs[0].add_run(txt)
        set_font(r.font, 13, bold=True)
    for a, b in ABBR:
        cells = t.add_row().cells
        cells[0].paragraphs[0].add_run(a)
        cells[1].paragraphs[0].add_run(b)
    for row in t.rows:
        row.cells[0].width, row.cells[1].width = Cm(3.0), Cm(13.0)
        for c in row.cells:
            c.paragraphs[0].paragraph_format.first_line_indent = Cm(0)
            c.paragraphs[0].paragraph_format.space_after = Pt(0)

    p(doc, "BẢNG PHÂN CÔNG CÔNG VIỆC", style="Tieu de phan dau")
    t = doc.add_table(rows=1, cols=4, style="Table Grid")
    for c, txt in zip(t.rows[0].cells, ("Thành viên", "MSSV", "Công việc phụ trách", "Mức độ hoàn thành")):
        r = c.paragraphs[0].add_run(txt)
        set_font(r.font, 13, bold=True)
    for n, m in COVER["sv"]:
        cells = t.add_row().cells
        for c, txt in zip(cells, (n, m, "[…]", "[…%]")):
            c.paragraphs[0].add_run(txt)
    for row in t.rows:
        for c in row.cells:
            c.paragraphs[0].paragraph_format.first_line_indent = Cm(0)
            c.paragraphs[0].paragraph_format.space_after = Pt(0)


def sample_blocks(doc, ch):
    """Mẫu cách trình bày hình, bảng, công thức, trích dẫn (đặt ở chương đầu)."""
    p(doc, "Mẫu trình bày (xóa sau khi đã viết):", bold=True, indent0=True)
    p(doc, "Đoạn văn: Times New Roman 13, giãn dòng 1,5, căn đều, thụt đầu dòng 1,27 cm. Trích dẫn tài liệu theo kiểu "
           "IEEE bằng số trong ngoặc vuông, ví dụ phương pháp NILM do Hart đề xuất [1].")
    fig = p(doc, "[Chèn hình ở đây, căn giữa, rộng tối đa 16 cm]", align=WD_ALIGN_PARAGRAPH.CENTER, italic=True,
            indent0=True)
    fig.paragraph_format.keep_with_next = True
    p(doc, f"Hình {ch}.1 Tên hình đặt dưới hình (nguồn: nhóm tự vẽ hoặc [n])", style="Chu thich hinh")
    p(doc, f"Bảng {ch}.1 Tên bảng đặt trên bảng", style="Chu thich bang").paragraph_format.keep_with_next = True
    t = doc.add_table(rows=3, cols=3, style="Table Grid")
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(t.rows):
        for j, c in enumerate(row.cells):
            r = c.paragraphs[0].add_run(("Cột 1", "Cột 2", "Cột 3")[j] if i == 0 else "…")
            set_font(r.font, 12, bold=(i == 0))
            c.paragraphs[0].paragraph_format.first_line_indent = Cm(0)
            c.paragraphs[0].paragraph_format.space_after = Pt(0)
            c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    p(doc, "", indent0=True)
    eq = p(doc, indent0=True)
    tabs = eq.paragraph_format.tab_stops
    tabs.add_tab_stop(Cm(8.25), WD_TAB_ALIGNMENT.CENTER)
    tabs.add_tab_stop(Cm(16.5), WD_TAB_ALIGNMENT.RIGHT)
    r = eq.add_run("\tP = (1/N)·Σ v[n]·i[n]\t")
    r.italic = True
    eq.add_run(f"({ch}.1)")
    p(doc, f"Công thức đánh số theo chương ({ch}.1), căn phải; chèn công thức thật bằng Insert → Equation.", style="Goi y")


def section_table(doc, num, title, header, widths, rows):
    """Bảng có tên phía trên, dòng tiêu đề đậm, cỡ chữ 12."""
    cap = p(doc, f"Bảng {num} {title}", style="Chu thich bang")
    cap.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(header), style="Table Grid")
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for row_vals, bold in [(header, True)] + [(r, False) for r in rows]:
        cells = t.rows[0].cells if bold else t.add_row().cells
        for c, txt, w in zip(cells, row_vals, widths):
            c.width = Cm(w)
            cp = c.paragraphs[0]
            cp.paragraph_format.first_line_indent = Cm(0)
            cp.paragraph_format.space_after = Pt(0)
            cp.paragraph_format.line_spacing = 1.15
            cp.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = cp.add_run(txt)
            set_font(r.font, 12, bold=bold)
    p(doc, "", indent0=True, after=0)


def body(doc):
    for ci, (title, secs) in enumerate(CHAPTERS, 1):
        doc.add_paragraph(f"CHƯƠNG {ci}. {title}", style="Heading 1")
        n_tab = 1 if ci == 1 else 0   # chương 1 đã có Bảng 1.1 mẫu
        for si, sec in enumerate(secs, 1):
            name, subs, hint = sec[:3]
            doc.add_paragraph(f"{ci}.{si} {name}", style="Heading 2")
            for tb in (sec[3] if len(sec) > 3 else []):
                n_tab += 1
                section_table(doc, f"{ci}.{n_tab}", *tb)
            if hint:
                guide(doc, hint)
            for ki, sub in enumerate(subs, 1):
                doc.add_paragraph(f"{ci}.{si}.{ki} {sub}", style="Heading 3")
                guide(doc, "…")
        if ci == 1:
            sample_blocks(doc, ci)

    p(doc, "TÀI LIỆU THAM KHẢO", style="Tieu de phan dau")
    for i, ref in enumerate(REFS, 1):
        par = p(doc, f"[{i}]\t{ref}", indent0=True, after=3)
        par.paragraph_format.left_indent = Cm(1.0)
        par.paragraph_format.first_line_indent = Cm(-1.0)
        par.paragraph_format.tab_stops.add_tab_stop(Cm(1.0))
        par.alignment = WD_ALIGN_PARAGRAPH.LEFT

    for title, hint in APPENDICES:
        p(doc, title, style="Tieu de phan dau")
        guide(doc, hint)


def header_footer(section, with_header):
    section.header.is_linked_to_previous = False
    section.footer.is_linked_to_previous = False
    hp = section.header.paragraphs[0]
    hp.text = ""
    if with_header:
        r = hp.add_run(HEADER_TEXT)
        set_font(r.font, 11, italic=True)
        hp.paragraph_format.first_line_indent = Cm(0)
        para_border_bottom(hp)
    fp = section.footer.paragraphs[0]
    fp.text = ""
    fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    fp.paragraph_format.first_line_indent = Cm(0)
    add_field(fp, "PAGE", "1")


def main():
    doc = Document()
    setup_styles(doc)
    s0 = doc.sections[0]
    s0.page_width, s0.page_height = Cm(21.0), Cm(29.7)
    for k, v in MARGIN_CM.items():
        setattr(s0, f"{k}_margin", Cm(v))
    s0.header_distance = s0.footer_distance = Cm(1.25)

    # Nội dung trước, thuộc tính từng section sau: add_section chép sectPr đang có sang section trước,
    # nên gán viền/số trang trước khi thêm section sẽ lan sang các section khác.
    cover(doc)
    doc.add_section(WD_SECTION.NEW_PAGE)
    front_matter(doc)
    doc.add_section(WD_SECTION.NEW_PAGE)
    body(doc)

    s_cover, s_front, s_body = doc.sections
    sect_extra(s_cover, borders=True)
    sect_extra(s_front, pgnum_fmt="lowerRoman", start=1)
    sect_extra(s_body, pgnum_fmt="decimal", start=1)
    header_footer(s_front, with_header=False)
    header_footer(s_body, with_header=True)

    # phần đầu và chương 1 đã bắt đầu trang mới nhờ ngắt section: bỏ ngắt trang thừa ở tiêu đề đầu mỗi phần
    for par in doc.paragraphs:
        if par.text in ("NHẬN XÉT CỦA GIẢNG VIÊN HƯỚNG DẪN", f"CHƯƠNG 1. {CHAPTERS[0][0]}"):
            par.paragraph_format.page_break_before = False

    st_el = doc.settings.element
    zoom = st_el.find(qn("w:zoom"))
    if zoom is not None and zoom.get(qn("w:percent")) is None:
        zoom.set(qn("w:percent"), "100")
    upd = OxmlElement("w:updateFields")   # Word hỏi cập nhật mục lục khi mở file
    upd.set(qn("w:val"), "true")
    after = {qn(f"w:{t}") for t in ("hdrShapeDefaults", "footnotePr", "endnotePr", "compat", "docVars", "rsids",
                                     "mathPr", "attachedSchema", "themeFontLang", "clrSchemeMapping",
                                     "doNotIncludeSubdocsInStats", "doNotAutoCompressPictures", "forceUpgrade",
                                     "captions", "readModeInkLockDown", "smartTagType", "schemaLibrary",
                                     "shapeDefaults", "doNotEmbedSmartTags", "decimalSymbol", "listSeparator")}
    nxt = next((c for c in st_el if c.tag in after), None)
    if nxt is None:
        st_el.append(upd)
    else:
        nxt.addprevious(upd)
    core = doc.core_properties
    core.title = "Báo cáo đồ án môn học Thiết kế hệ thống nhúng – NILM"
    core.author = "Nhóm 3"
    doc.save(OUT)
    sys.stdout.reconfigure(encoding="utf-8")
    print("Đã ghi", OUT)


if __name__ == "__main__":
    main()
