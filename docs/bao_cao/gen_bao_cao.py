"""Tạo bản nháp báo cáo đồ án (Word) có nội dung, dùng khung định dạng của gen_mau_bao_cao.py.

Chạy:  py -3.11 -I docs/bao_cao/gen_bao_cao.py
Ra:    docs/bao_cao/BaoCao_NILM.docx

- Hình, bảng, công thức tự đánh số theo chương; trong văn bản tham chiếu bằng <<H:nhãn>>, <<T:nhãn>>, <<E:nhãn>>.
- Tài liệu tham khảo viết {khóa} trong văn bản, tự đánh số [n] theo thứ tự trích dẫn lần đầu (chuẩn IEEE).
- Công thức là equation gốc của Word (OMML), sửa được bằng Equation Editor.
- Chỗ chữ xám nghiêng là phần nhóm phải bổ sung (ảnh chụp, số liệu chưa đo, tên thành viên).
- Sau khi mở bằng Word: Ctrl+A rồi F9 để cập nhật mục lục, danh mục hình, danh mục bảng.
Sau khi nhóm đã sửa trực tiếp trong Word thì KHÔNG chạy lại script (sẽ ghi đè).
"""
import os
import re
import sys

import openpyxl
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import gen_mau_bao_cao as g   # noqa: E402
from omml import (ABS, F, INT, PAR, R, SQRT, SUB, SUBSUP, SUM, SUP, T, TXT, omath)  # noqa: E402,F401

OUT = os.path.join(HERE, "BaoCao_NILM.docx")
HINH = os.path.join(HERE, "hinh")

# ---------------------------------------------------------------- tài liệu tham khảo (khóa → mục IEEE)
REFS = {
    "hart": "G. W. Hart, “Nonintrusive appliance load monitoring,” Proc. IEEE, vol. 80, no. 12, pp. 1870–1891, "
            "Dec. 1992.",
    "bg": "Phan Văn Ca, Bài giảng Thiết kế hệ thống nhúng (Lecture 01–10). TP. Hồ Chí Minh: Trường Đại học Công nghệ "
          "Kỹ thuật TP. Hồ Chí Minh, 2026.",
    "ieee1459": "IEEE Standard Definitions for the Measurement of Electric Power Quantities Under Sinusoidal, "
                "Nonsinusoidal, Balanced, or Unbalanced Conditions, IEEE Std 1459-2010, 2010.",
    "oppenheim": "A. V. Oppenheim and R. W. Schafer, Discrete-Time Signal Processing, 3rd ed. Upper Saddle River, NJ, "
                 "USA: Pearson, 2010.",
    "rm0008": "STMicroelectronics, “RM0008 Reference manual: STM32F101xx, STM32F102xx, STM32F103xx, STM32F105xx and "
              "STM32F107xx advanced Arm-based 32-bit MCUs.”",
    "esl": "T. Hastie, R. Tibshirani, and J. Friedman, The Elements of Statistical Learning: Data Mining, Inference, "
           "and Prediction, 2nd ed. New York, NY, USA: Springer, 2009.",
    "freertos": "R. Barry, Mastering the FreeRTOS Real Time Kernel: A Hands-On Tutorial Guide. Real Time Engineers "
                "Ltd., 2016.",
    "ds5319": "STMicroelectronics, “STM32F103x8, STM32F103xB: Medium-density performance line Arm-based 32-bit MCU "
              "with 64 or 128 KB Flash,” Datasheet DS5319.",
    "pzem": "Peacefair, “PZEM-004T V3.0 user manual.”",
    "sct013": "Beijing YaoHuaDechang Electronic Co. (YHDC), “SCT-013 split core current transformer,” datasheet.",
    "nilsson": "J. W. Nilsson and S. A. Riedel, Electric Circuits, 10th ed. Upper Saddle River, NJ, USA: Pearson, 2015.",
    "l78": "STMicroelectronics, “L78: Positive voltage regulator ICs,” Datasheet.",
    "qd2892": "Bộ Công Thương, Quyết định số 2892/QĐ-BCT ngày 31/10/2026 quy định về giá bán điện.",
}

ABBR = sorted(g.ABBR + [
    ("CRC", "Cyclic Redundancy Check – mã kiểm tra dư vòng"),
    ("DFT", "Discrete Fourier Transform – biến đổi Fourier rời rạc"),
    ("FIR", "Finite Impulse Response – bộ lọc đáp ứng xung hữu hạn"),
    ("FPU", "Floating-Point Unit – bộ tính số thực"),
    ("IIR", "Infinite Impulse Response – bộ lọc đáp ứng xung vô hạn"),
    ("IWDG", "Independent Watchdog – bộ giám sát độc lập của STM32"),
    ("MOV", "Metal Oxide Varistor – điện trở phi tuyến chống quá áp"),
], key=lambda r: r[0].lower())

# ---------------------------------------------------------------- nội dung
# Mỗi chương: (tiêu đề, [khối]). Khối: ("h2", t) ("h3", t) ("p", t) ("b", [t]) ("n", [t]) ("todo", t)
# ("eq", nhãn, công thức) ("tab", nhãn, tên, tiêu đề cột, độ rộng cm, hàng) ("img", nhãn, đường dẫn, rộng cm, tên)

E1 = [R("P"), PAR("t"), T(" = "), SUM([R("i"), T("=1")], "n", [SUB("a", "i"), PAR("t"), SUB("P", "i")]), T(" + "),
      R("e"), PAR("t")]
E_VRMS = [R("V"), T(" = "), SQRT([F("1", "T"), INT("0", "T", [SUP("v", "2"), PAR("t"), T(" d"), R("t")])]),
          T(",   "), R("I"), T(" = "), SQRT([F("1", "T"), INT("0", "T", [SUP("i", "2"), PAR("t"), T(" d"), R("t")])])]
E_P = [R("P"), T(" = "), F("1", "T"), INT("0", "T", [R("v"), PAR("t"), R(" i"), PAR("t"), T(" d"), R("t")])]
E_SIN = [R("P"), T(" = "), R("VI"), T(" cos "), R("θ"), T(",   "), R("Q"), T(" = "), R("VI"), T(" sin "), R("θ"),
         T(",   "), R("S"), T(" = "), R("VI"), T(",   "), T("PF = "), F("P", "S")]
E_NONSIN = [SUP("S", "2"), T(" = "), SUP("P", "2"), T(" + "), SUP("N", "2"), T(",   "), SUB("Q", "1"), T(" = "),
            SUB("V", "1"), SUB("I", "1"), T(" sin "), SUB("θ", "1")]
E_DISC = [R("V"), T(" = "), SQRT([F("1", "N"), SUM([R("n"), T("=0")], [R("N"), T("−1")], [SUP("v", "2"), T("["),
                                                                                         R("n"), T("]")])]),
          T(",   "), R("P"), T(" = "), F("1", "N"), SUM([R("n"), T("=0")], [R("N"), T("−1")],
                                                       [R("v"), T("["), R("n"), T("] "), R("i"), T("["), R("n"),
                                                        T("]")])]
E_QD = [SUB("Q", "d"), T(" = "), F("1", "N"), SUM([R("n"), T("=0")], [R("N"), T("−1")],
                                                 [R("v"), T("["), R("n"), T(" − "), F("N", "4"), T("] "), R("i"),
                                                  T("["), R("n"), T("]")])]
E_QTAU = [F("1", "T"), INT("0", "T", [R("v"), PAR([R("t"), T(" − "), R("τ")]), R(" i"), PAR("t"), T(" d"), R("t")]),
          T(" = "), R("VI"), T(" cos"), PAR([R("ωτ"), T(" − "), R("θ")])]
E_QF = [R("Q"), T(" ≈ "), SUB("Q", "d"), T(" + "), F([T("π"), PAR([R("f"), T(" − 50")])], T("100")), R(" P")]
E_NYQ = [SUB("f", "s"), T(" > 2"), SUB("f", "max")]
E_DFT = [R("X"), T("["), R("k"), T("] = "), SUM([R("n"), T("=0")], [R("N"), T("−1")],
                                               [R("x"), T("["), R("n"), T("] "),
                                                SUP("e", [T("−j"), F([T("2π"), R("kn")], "N")])])]
E_G1 = [R("s"), T("["), R("n"), T("] = "), R("x"), T("["), R("n"), T("] + 2 cos"), PAR(SUB("ω", "k")), R(" s"),
        T("["), R("n"), T("−1] − "), R("s"), T("["), R("n"), T("−2],   "), SUB("ω", "k"), T(" = "),
        F([T("2π"), R("k")], "N")]
E_G2 = [SUP(ABS([R("X"), T("["), R("k"), T("]")]), "2"), T(" = "), SUP("s", "2"), T("["), R("N"), T("−1] + "),
        SUP("s", "2"), T("["), R("N"), T("−2] − 2 cos"), PAR(SUB("ω", "k")), R(" s"), T("["), R("N"), T("−1] "),
        R("s"), T("["), R("N"), T("−2]")]
E_G3 = [SUB("I", "k"), T(" = "), F([SQRT("2"), ABS([R("X"), T("["), R("k"), T("]")])], "N")]
E_Z = [SUB("z", "j"), T(" = "), F([SUB("x", "j"), T(" − "), SUB("μ", "j")], SUB("σ", "j"))]
E_D = [R("d"), PAR([R("a"), T(", "), R("b")]), T(" = "),
       SQRT(SUM([R("j"), T("=1")], "3", SUP(PAR([SUB("z", [R("a"), T(","), R("j")]), T(" − "),
                                                  SUB("z", [R("b"), T(","), R("j")])]), "2")))]
E_CT = [SUB("I", "s"), T(" = "), F(SUB("I", "p"), SUB("N", "ct")), T(",   "), SUB("V", "b"), T(" = "),
        SUB("I", "s"), SUB("R", "b")]
E_DIV = [SUB("V", "a"), T(" = "), SUB("V", "s"), F(SUB("R", "2"), [SUB("R", "1"), T(" + "), SUB("R", "2")])]
E_RC = [SUB("f", "c"), T(" = "), F("1", [T("2π"), R("RC")])]
E_LSB = [T("1 LSB = "), F(SUB("V", "REF"), SUP(T("2"), T("12"))), T(" = "), F(T("3,3 V"), T("4096")),
         T(" ≈ 0,806 mV")]
E_RIP = [R("Δ"), R("V"), T(" = "), F(R("I"), [T("2"), R("f"), R("C")])]
E_HOLD = [SUB("t", TXT("giữ")), T(" = "), F([R("C"), R("Δ"), R("V")], R("I"))]
E_TJ = [SUB("T", "j"), T(" = "), SUB("T", "a"), T(" + "), SUB("P", "D"),
        PAR([SUB("θ", "JC"), T(" + "), SUB("θ", "CS"), T(" + "), SUB("θ", "SA")]), T(",   "), SUB("P", "D"),
        T(" = "), PAR([SUB("V", "in"), T(" − 5 V")]), R("I")]
E_DELTA = [R("Δ"), R("P"), T(" = med"), PAR(SUB("P", TXT("sau"))), T(" − med"), PAR(SUB("P", TXT("trước")))]
E_ALLOC = [SUBSUP("P", "i", "'"), T(" = "), SUB("P", "i"), TXT(" khi "), R("S"), T(" ≤ "), R("P"), T(";   "),
           SUBSUP("P", "i", "'"), T(" = "), SUB("P", "i"), F(R("P"), R("S")), TXT(" khi "), R("S"), T(" > "), R("P"),
           T(",   "), R("S"), T(" = "), SUM("i", "", SUB("P", "i"))]
E_ENERGY = [SUB("E", "i"), T(" = "), SUM("k", "", [SUBSUP("P", [R("i"), T(","), R("k")], "'"), R("Δ"),
                                                   SUB("t", "k")]),
            T(",   "), SUB("E", TXT("Khác")), T(" = "), SUB("E", TXT("tổng")), T(" − "), SUM("i", "", SUB("E", "i"))]
E_COST = [R("C"), T(" = "), PAR([T("1 + VAT")]), SUM([R("b"), T("=1")], "5",
                                                       [SUB("g", "b"), T(" · min"),
                                                        PAR([T("max"), PAR([R("E"), T(" − "), SUB("L", [R("b"),
                                                                                                         T("−1")]),
                                                                            T(", 0")]),
                                                             T(", "), SUB("L", "b"), T(" − "),
                                                             SUB("L", [R("b"), T("−1")])])])]
E_SHARE = [SUB("C", "i"), T(" = "), R("C"), F(SUB("E", "i"), SUB("E", TXT("tổng")))]
E_PHASE = [R("v'"), T("["), R("n"), T("] = "), R("v"), T("["), R("n"), T("−1] + "), R("k"),
           PAR([R("v"), T("["), R("n"), T("] − "), R("v"), T("["), R("n"), T("−1]")])]
E_PHASE2 = [R("H"), PAR(SUP("e", [T("j"), R("ω")])), T(" = "), R("k"), T(" + "), PAR([T("1 − "), R("k")]),
            SUP("e", [T("−j"), R("ω")]), T(",   "), R("ω"), T(" = "), F([T("2π · 50"), ], T("3200"))]

CHAPTERS = [
    ("GIỚI THIỆU", [
        ("h2", "Đặt vấn đề"),
        ("p", "Hóa đơn tiền điện của hộ gia đình chỉ cho biết tổng điện năng cả tháng. Người dùng không biết thiết bị "
              "nào tốn điện nhất, còn phòng trọ ở ghép thì không có cơ sở để chia tiền theo mức sử dụng. Gắn đồng hồ "
              "riêng cho từng thiết bị thì tốn kém và bất tiện."),
        ("p", "Giám sát tải không xâm nhập (NILM) giải quyết bài toán này bằng cách đo tại một điểm duy nhất rồi tách "
              "tổng tiêu thụ thành từng thiết bị {hart}. Mỗi thiết bị khi bật hoặc tắt làm công suất tổng thay đổi "
              "một bước có dấu hiệu riêng. Nhận ra dấu hiệu đó là biết thiết bị nào vừa đổi trạng thái."),
        ("p", "Đề tài đặt toàn bộ phần xử lý trên một vi điều khiển giá rẻ, không cần Internet: người dùng cắm ổ điện "
              "qua thiết bị và đọc kết quả ngay trên màn hình."),
        ("h2", "Mục tiêu và phạm vi đề tài"),
        ("p", "Mục tiêu là chế tạo một thiết bị đặt ở đầu nguồn ổ cắm kéo dài, có các chức năng sau:"),
        ("n", ["Đo điện áp, dòng điện, công suất tác dụng P, công suất phản kháng Q, hệ số công suất và tần số của "
               "tổng tải.",
               "Phát hiện thiết bị bật/tắt và nhận dạng thiết bị bằng thuật toán k láng giềng gần nhất (kNN).",
               "Cộng điện năng và tiền điện cho từng thiết bị theo biểu giá điện sinh hoạt 5 bậc, VAT 8 %.",
               "Cho người dùng học thiết bị mới ngay trên máy bằng 2 nút và màn hình OLED.",
               "Giữ số liệu khi mất điện."]),
        ("p", "Phạm vi và ràng buộc:"),
        ("b", ["Một pha 220 V, dòng tổng đến 10 A; xét thiết bị có bước công suất từ khoảng 20 W.",
               "Tối đa 6 thiết bị học bằng nút, mỗi thiết bị 10 mẫu.",
               "Theo yêu cầu của giảng viên hướng dẫn: hạn chế dùng module, tối ưu chi phí; mạch in 1 mặt làm thủ "
               "công, linh kiện xuyên lỗ là chính.",
               "Quy trình thiết kế top-down 7 bước và mô hình phát triển xoắn ốc 3 vòng {bg}.",
               "Không nhận dạng tổ hợp nhiều thiết bị bật cùng một lúc; không dùng Wi-Fi."]),
        ("h2", "Bố cục báo cáo"),
        ("b", ["Chương 2 trình bày cơ sở lý thuyết: NILM, công thức đo công suất, lấy mẫu tín hiệu, kNN và FreeRTOS.",
               "Chương 3 phân tích yêu cầu chức năng và phi chức năng.",
               "Chương 4 so sánh các phương án và chọn thiết bị.",
               "Chương 5 trình bày thiết kế phần cứng và mô phỏng kiểm tra.",
               "Chương 6 trình bày thuật toán nhận dạng, cách tính điện năng và tiền điện.",
               "Chương 7 trình bày firmware.",
               "Chương 8 trình bày kết quả đo kiểm trên mạch thật.",
               "Chương 9 kết luận và nêu hướng phát triển."]),
    ]),
    ("CƠ SỞ LÝ THUYẾT", [
        ("h2", "Giám sát tải không xâm nhập (NILM)"),
        ("p", "Hart {hart} mô hình công suất tổng tại điểm đo là tổng công suất của các thiết bị đang bật:"),
        ("eq", "hart", E1),
        ("p", "Trong đó a_i(t) ∈ {0, 1} là trạng thái của thiết bị i, P_i là công suất của thiết bị i khi bật, e(t) là "
              "nhiễu. Phương pháp dựa trên sự kiện của Hart không tìm trực tiếp các a_i(t) mà phát hiện những bước "
              "nhảy của công suất tổng, rồi gán mỗi bước cho một thiết bị dựa vào vị trí của bước đó trên mặt phẳng "
              "(ΔP, ΔQ) {hart}. Thiết bị loại bật/tắt cho các bước gần như cố định nên dễ nhận dạng nhất; đề tài giới "
              "hạn ở loại thiết bị này và bổ sung đặc trưng dòng hài bậc 3 (mục 6.1)."),
        ("h2", "Đo công suất điện xoay chiều"),
        ("p", "Các đại lượng điện được định nghĩa theo IEEE Std 1459-2010 {ieee1459}. Với điện áp v(t) và dòng điện "
              "i(t) tuần hoàn chu kỳ T, giá trị hiệu dụng và công suất tác dụng là:"),
        ("eq", "rms", E_VRMS),
        ("eq", "p", E_P),
        ("p", "Khi điện áp và dòng điện đều hình sin, lệch pha θ, các công suất còn lại là {ieee1459}:"),
        ("eq", "sin", E_SIN),
        ("p", "Khi dòng điện méo dạng (ví dụ bộ sạc laptop dùng nguồn xung), IEEE Std 1459-2010 tách công suất biểu "
              "kiến S thành công suất tác dụng P và công suất không tác dụng N, đồng thời định nghĩa công suất phản "
              "kháng của thành phần cơ bản Q₁ {ieee1459}:"),
        ("eq", "nonsin", E_NONSIN),
        ("p", "N gồm cả Q₁ và phần do méo dạng sóng, nên với tải phi tuyến N lớn hơn Q₁. PZEM-004T không trả về Q; "
              "firmware tính Q phía PZEM bằng √((V·I)² − P²) từ V, I, P mà PZEM trả về, tức chính là N. Mạch của đề "
              "tài tính Q₁. Đây là lý do Q của hai bên lệch nhau với sạc laptop (mục 8.2)."),
        ("p", "Trên vi điều khiển, tích phân được thay bằng tổng trên N mẫu lấy đều trong một chu kỳ:"),
        ("eq", "disc", E_DISC),
        ("p", "Nếu tín hiệu chỉ chứa các hài có bậc nhỏ hơn N/2 và N mẫu phủ đúng một chu kỳ, các tổng ở "
              "(<<E:disc>>) bằng đúng tích phân ở (<<E:rms>>) và (<<E:p>>), do tính trực giao của các hàm mũ phức rời "
              "rạc {oppenheim}. Đề tài dùng N = 64 mẫu trong 20 ms, nên điều kiện này đúng tới hài bậc 31. Khi tần số "
              "lưới lệch khỏi 50 Hz, 64 mẫu không phủ đúng một chu kỳ và sai số tăng nhẹ."),
        ("p", "Công suất phản kháng được tính bằng cách nhân dòng điện với điện áp trễ một phần tư chu kỳ:"),
        ("eq", "qd", E_QD),
        ("p", "Chứng minh: đặt v(t) = √2·V·cos ωt và i(t) = √2·I·cos(ωt − θ). Áp dụng cos a·cos b = ½[cos(a − b) + "
              "cos(a + b)] rồi lấy trung bình trên một chu kỳ (số hạng tần số 2ω có trung bình bằng 0), ta được:"),
        ("eq", "qtau", E_QTAU),
        ("p", "Với ωτ = π/2 (τ = T/4 = 5 ms, tức 16 mẫu ở 3.200 Hz), vế phải bằng V·I·cos(π/2 − θ) = V·I·sin θ = Q. "
              "Với tải méo dạng, các hài cũng bị trễ T/4 nhưng không phải 90° ở tần số của chúng, nên Q_d xấp xỉ Q₁ "
              "cộng các số hạng hài nhỏ."),
        ("p", "Khi tần số lưới là f ≠ 50 Hz, trễ 16 mẫu ứng với ωτ = π/2 + δ, với δ = π(f − 50)/100. Khai triển "
              "cos(π/2 + δ − θ) = sin θ·cos δ − cos θ·sin δ ≈ sin θ − δ·cos θ khi δ nhỏ, nên Q_d ≈ Q − δ·P. Hiệu chỉnh "
              "ngược lại:"),
        ("eq", "qf", E_QF),
        ("p", "Ví dụ ở f = 50,2 Hz, δ ≈ 0,0063 rad; với tải 1.400 W, sai số chưa hiệu chỉnh khoảng 8,8 var. Firmware "
              "dùng (<<E:qf>>) trước khi đưa Q vào thuật toán nhận dạng (mục 6.1)."),
        ("h2", "Lấy mẫu tín hiệu và bộ chuyển đổi ADC"),
        ("p", "Theo định lý lấy mẫu {oppenheim}, tín hiệu có thành phần tần số cao nhất f_max chỉ được biểu diễn đúng "
              "khi tần số lấy mẫu thỏa:"),
        ("eq", "nyq", E_NYQ),
        ("p", "Thành phần trên f_s/2 sẽ chồng phổ (aliasing) xuống dải thấp và không tách ra được sau khi đã lấy mẫu, "
              "nên phải có bộ lọc thông thấp tương tự đặt trước ADC {oppenheim}. Đề tài lấy mẫu 3.200 Hz cho mỗi "
              "kênh, giới hạn Nyquist là 1.600 Hz."),
        ("p", "STM32F103 có 2 bộ ADC 12 bit. Ở chế độ dual regular simultaneous, ADC1 và ADC2 lấy mẫu cùng một thời "
              "điểm khi được một bộ định thời kích, và DMA chép kết quả vào RAM mà CPU không phải can thiệp {rm0008}. "
              "Lấy mẫu đồng thời giúp điện áp và dòng điện không bị lệch pha do thời điểm lấy mẫu khác nhau."),
        ("p", "Biên độ dòng hài bậc k được tính bằng thuật toán Goertzel {oppenheim}. Biến đổi Fourier rời rạc (DFT) "
              "tại một bin k là:"),
        ("eq", "dft", E_DFT),
        ("p", "Thuật toán Goertzel tính đúng một bin bằng bộ lọc đệ quy bậc 2, mỗi mẫu chỉ tốn một phép nhân, thay vì "
              "tính cả N bin như FFT {oppenheim}:"),
        ("eq", "g1", E_G1),
        ("eq", "g2", E_G2),
        ("p", "Với tín hiệu x[n] = A·cos(ω_k·n + φ), |X[k]| = A·N/2, nên giá trị hiệu dụng của hài bậc k là:"),
        ("eq", "g3", E_G3),
        ("p", "Với N = 64 mẫu trong một chu kỳ 50 Hz, bin k = 3 ứng với 150 Hz (hài bậc 3) và k = 5 ứng với 250 Hz "
              "(hài bậc 5)."),
        ("p", "Lõi Cortex-M3 của STM32F103 không có bộ tính số thực (FPU), nên mọi phép tính trong firmware dùng số "
              "nguyên có dấu phẩy cố định (fixed-point): giá trị thực được nhân với 2^q rồi làm tròn, ví dụ dạng Q4 "
              "là nhân 16, Q14 là nhân 16.384."),
        ("h2", "Thuật toán k láng giềng gần nhất (kNN)"),
        ("p", "kNN phân lớp một mẫu mới bằng cách tìm k mẫu gần nó nhất trong tập học rồi bỏ phiếu theo đa số "
              "{esl}. Vì các đặc trưng có đơn vị và độ lớn khác nhau (ΔP tính bằng W, có thể tới hàng nghìn; Δh3 tính "
              "bằng mA), mỗi đặc trưng được chuẩn hóa về trung bình 0, độ lệch chuẩn 1 trước khi tính khoảng cách "
              "{esl}:"),
        ("eq", "z", E_Z),
        ("eq", "d", E_D),
        ("p", "Trong đó μ_j và σ_j là trung bình và độ lệch chuẩn của đặc trưng j trên tập học. kNN không cần huấn "
              "luyện: \"học\" chỉ là thêm mẫu vào tập và tính lại μ, σ, nên học thêm thiết bị ngay trên vi điều khiển "
              "được. Chọn k lẻ (k = 3) để tránh hòa phiếu giữa 2 lớp. kNN luôn trả về một lớp, kể cả với thiết bị "
              "chưa từng học; ngưỡng loại bỏ để báo \"không xác định\" là lựa chọn thiết kế của nhóm, trình bày ở "
              "mục 6.2."),
        ("h2", "Hệ điều hành thời gian thực FreeRTOS"),
        ("p", "FreeRTOS chia chương trình thành các tác vụ (task) độc lập, mỗi tác vụ có ngăn xếp và mức ưu tiên "
              "riêng {freertos}. Bộ lập lịch luôn chạy tác vụ sẵn sàng có ưu tiên cao nhất và chiếm quyền "
              "(preemptive) khi một tác vụ ưu tiên cao hơn sẵn sàng. Các tác vụ trao dữ liệu qua hàng đợi (queue) và "
              "bảo vệ dữ liệu dùng chung bằng mutex; mutex của FreeRTOS có cơ chế kế thừa ưu tiên để hạn chế đảo "
              "ưu tiên {freertos}."),
        ("p", "Theo bài giảng {bg}, mỗi chức năng có chu kỳ và hạn chót khác nhau được tách thành một tác vụ, với ưu "
              "tiên cao cho phần có hạn chót ngắn (lấy mẫu 20 ms) và ưu tiên thấp cho phần chậm (màn hình, ghi "
              "flash). Bảng tác vụ của đề tài ở mục 7.1."),
    ]),
    ("PHÂN TÍCH YÊU CẦU", [
        ("h2", "Yêu cầu chức năng và phi chức năng"),
        ("p", "Yêu cầu được rút ra từ danh sách các bên liên quan: hộ gia đình muốn biết thiết bị nào tốn điện, phòng "
              "trọ muốn chia tiền theo thiết bị, giảng viên đặt ràng buộc về quy trình và chi phí, nhóm sinh viên chỉ "
              "có 3 tuần và đồng hồ vạn năng. <<T:fr>> liệt kê các chức năng, <<T:nfr>> liệt kê các chỉ tiêu phi "
              "chức năng."),
        ("tab", "fr", "Các yêu cầu chức năng của hệ thống", ("Mã", "Chức năng", "Mô tả ngắn"), (1.6, 4.4, 10.5),
         g.FR_TABLE),
        ("tab", "nfr", "Các yêu cầu phi chức năng của hệ thống", ("Mã", "Yêu cầu", "Chỉ tiêu"), (1.8, 7.2, 7.5),
         g.NFR_TABLE),
        ("p", "Các chức năng nối với nhau thành một chuỗi xử lý. FR1 đo các đại lượng điện mỗi chu kỳ 20 ms. FR2 "
              "theo dõi chuỗi số đo đó để phát hiện bước nhảy công suất. FR3 nhận dạng thiết bị gây ra bước nhảy, "
              "dựa trên tập học do FR4 bổ sung. FR5 dùng kết quả nhận dạng để chia điện năng đo được cho từng thiết "
              "bị và tính tiền. FR6 hiển thị kết quả và nhận thao tác của người dùng. FR7 giữ kết quả của FR4 và FR5 "
              "khi mất điện. FR8 và FR9 phục vụ phát triển và hiệu chuẩn: thu dữ liệu thô về máy tính, nạp tập học, "
              "đọc đồng hồ chuẩn PZEM."),
        ("p", "Các chỉ tiêu phi chức năng chia thành 3 nhóm. Nhóm ràng buộc phần cứng gồm độ chính xác đo (NFR1, "
              "NFR2), dải đo (NFR6), an toàn (NFR7) và mạch in (NFR9). Nhóm ràng buộc thuật toán gồm độ đúng nhận dạng "
              "(NFR3), khả năng phát hiện sự kiện (NFR4) và độ trễ hiển thị (NFR5). Nhóm ràng buộc dự án gồm chi phí "
              "(NFR8), công suất tự tiêu thụ (NFR10), thời hạn (NFR11) và điện năng mất khi mất điện (NFR12). Mỗi "
              "chỉ tiêu được kiểm lại ở mục 8.5."),
        ("h2", "Phân tích chức năng"),
        ("p", "Mỗi chức năng có yêu cầu thời gian khác nhau, quyết định cách chia tác vụ ở chương 7. <<T:timing>> "
              "tóm tắt."),
        ("tab", "timing", "Yêu cầu thời gian của các khối chức năng",
         ("Khối chức năng", "Chu kỳ / hạn chót", "Hậu quả nếu trễ"), (5.0, 4.5, 7.0),
         [("Lấy mẫu và xử lý 1 khung (FR1)", "20 ms, cứng", "Mất khung đo, sai điện năng"),
          ("Phát hiện sự kiện, nhận dạng, cộng kWh (FR2, FR3, FR5)", "100 ms (mẫu 10 Hz)", "Trễ hiển thị, không mất "
                                                                                           "dữ liệu nếu có hàng đợi"),
          ("Màn hình và nút (FR6)", "200 ms; 50 ms khi đang giữ nút", "Giao diện chậm"),
          ("Đọc PZEM (FR9)", "1 s", "Thiếu số so sánh"),
          ("Lưu kWh (FR7)", "10 phút; ghi khẩn khi mất điện", "Mất tối đa 10 phút điện năng"),
          ("Ghi khẩn khi mất điện (FR7)", "Xong trước khi tụ nguồn cạn (≥ 44 ms)", "Mất số liệu từ lần lưu trước")]),
        ("p", "Giao diện dùng 2 nút Học và Chọn. Thao tác phải phân biệt được bấm nhanh và giữ lâu, và không được xóa "
              "dữ liệu chỉ vì bấm nhầm một lần: mọi thao tác xóa phải giữ đủ 5 s, có đếm ngược trên OLED, thả tay "
              "sớm thì hủy. <<T:btn>> là bảng thao tác."),
        ("tab", "btn", "Thao tác 2 nút", ("Thao tác", "Kết quả"), (6.5, 10.0),
         [("Bấm nhanh Chọn", "Sang trang kế tiếp"),
          ("Bấm nhanh Học", "Vào màn CHỌN TÊN để học thiết bị"),
          ("Giữ Chọn 5 s", "Xóa kWh, bắt đầu kỳ mới"),
          ("Giữ cả 2 nút 5 s", "Xóa toàn bộ tập học"),
          ("Thả tay trước 5 s", "Hủy, không thay đổi gì")]),
    ]),
    ("LỰA CHỌN GIẢI PHÁP VÀ THIẾT BỊ", [
        ("h2", "Lựa chọn phương án đo"),
        ("p", "Bốn phương án đo được chấm theo 6 tiêu chí có trọng số (tổng 100), mỗi tiêu chí từ 1 đến 5 điểm. Tiêu "
              "chí nặng nhất là dữ liệu cho NILM (25), vì thuật toán cần P, Q có dấu và dòng hài, và an toàn (20). "
              "Kết quả ở <<T:k1>>."),
        ("tab", "k1", "Ma trận quyết định chọn phương án đo",
         ("Phương án", "NILM 25", "Chính xác 15", "An toàn 20", "Chi phí 10", "Ràng buộc 15", "Khả thi 15", "Tổng"),
         (4.6, 1.5, 1.7, 1.6, 1.6, 1.8, 1.6, 2.1),
         [("CT SCT-013 + biến áp + ADC STM32", "5", "4", "5", "4", "5", "3", "445 (89 %)"),
          ("Module PZEM-004T v3", "1", "5", "4", "3", "1", "5", "300 (60 %)"),
          ("ACS712 + phân áp trực tiếp", "4", "2", "1", "5", "3", "3", "290 (58 %)"),
          ("IC đo điện năng HLW8032", "2", "4", "2", "4", "3", "2", "265 (53 %)")]),
        ("p", "Phương án ACS712 kèm phân áp trực tiếp đặt vi điều khiển ở điện thế lưới nên bị loại vì không an "
              "toàn. PZEM-004T có độ chính xác cao nhất nhưng chỉ trả V, I, P, hệ số công suất, tần số và điện năng "
              "khoảng 1 lần mỗi giây, không có dạng sóng, không có Q và dòng hài {pzem}, nên không đủ dữ liệu cho "
              "NILM. Nhóm chọn phương án "
              "chính là biến dòng, biến áp và ADC của STM32, đồng thời mua PZEM-004T ngay từ đầu để làm phương án "
              "dự phòng và đồng hồ chuẩn khi hiệu chuẩn. Một mạch in chung có sẵn cổng cắm PZEM, và firmware dùng "
              "chung một cấu trúc khung đo (MeasFrame) cho cả hai nguồn số liệu."),
        ("h2", "Lựa chọn các khối chức năng còn lại"),
        ("tab", "khac", "Lựa chọn các khối còn lại", ("Khối", "Phương án xét", "Chọn", "Lý do"),
         (2.3, 4.2, 3.8, 6.2),
         [("Đo áp", "Biến áp; ZMPT101B (module); phân áp trực tiếp", "Biến áp 9 VAC chạy không tải",
           "Cách ly, xuyên lỗ, không phải module"),
          ("Nguồn", "Biến áp + 7805; HLK-PM01 (module); nguồn tụ", "Biến áp + cầu diode + L7805",
           "Nguồn tụ không cách ly; HLK là module"),
          ("Hiển thị", "OLED SSD1306 I2C; LCD1602; LED 7 đoạn", "OLED 0,96\"", "Chỉ 2 dây, vẽ được đồ họa, 3,3 V"),
          ("Lưu trữ", "Flash nội; EEPROM; thẻ SD", "Flash nội (4 trang cuối)", "Không tốn thêm linh kiện"),
          ("Đồng hồ", "RTC nội + VBAT; DS3231", "RTC nội + pin CR2032", "Blue Pill có sẵn thạch anh 32,768 kHz"),
          ("Phần mềm", "FreeRTOS; vòng lặp + ngắt", "FreeRTOS", "Các chức năng có chu kỳ khác nhau"),
          ("Thuật toán", "kNN; cây quyết định; mạng nơ-ron", "kNN + ngưỡng loại bỏ",
           "Học thêm thiết bị ngay trên máy, không cần FPU"),
          ("Kênh ra PC", "USART1 + bộ chuyển USB-UART; USB CDC", "USART1", "Đơn giản, chắc chắn")]),
        ("p", "Hai biến áp được dùng riêng: T1 chỉ để đo áp, chạy không tải; T2 cấp nguồn. Nếu lấy nguồn từ chính cuộn "
              "đo, dòng tải của mạch làm sụt áp và méo dạng sóng ở cuộn đo, gây sai số tương quan với chính dòng tiêu "
              "thụ. Mô phỏng ở mục 5.5 cho thấy cùng loại biến áp, T1 không tải ra 11,0 V còn T2 có tải 100 mA chỉ "
              "còn 9,94 V."),
        ("h2", "Lựa chọn vi điều khiển và thư viện phần mềm"),
        ("p", "Theo quy trình {bg}, nhu cầu vào/ra và bộ nhớ được xác định trước, sau đó mới chọn vi điều khiển. Tiêu "
              "chí quan trọng nhất là có 2 ADC lấy mẫu đồng thời. Kết quả chấm ở <<T:mcu>>."),
        ("tab", "mcu", "Ma trận chọn vi điều khiển",
         ("MCU", "ADC đồng thời 25", "Bộ nhớ 15", "RTC 10", "Chân 5 V, UART 10", "Giá 15", "Công cụ 15",
          "Cộng đồng 10", "Tổng"),
         (3.4, 1.6, 1.4, 1.2, 1.9, 1.2, 1.5, 1.7, 2.6),
         [("STM32F103C8T6 (Blue Pill)", "5", "4", "5", "5", "5", "5", "5", "485 (97 %)"),
          ("STM32F401 (Black Pill)", "3", "5", "5", "5", "3", "5", "4", "410 (82 %)"),
          ("ESP32", "2", "5", "3", "1", "4", "3", "5", "320 (64 %)"),
          ("RP2040 (Pico)", "2", "5", "2", "1", "4", "3", "4", "300 (60 %)"),
          ("ATmega328P (Nano)", "2", "1", "1", "5", "4", "4", "5", "295 (59 %)")]),
        ("p", "STM32F103C8T6 có lõi Cortex-M3 72 MHz, 64 KB flash, 20 KB RAM, 2 ADC 12 bit, RTC có chân VBAT và các "
              "chân chịu được 5 V {ds5319}. Chân chịu 5 V cần cho cổng PZEM vì PZEM dùng mức logic 5 V. STM32F401 chỉ "
              "có 1 ADC; ESP32 có ADC phi tuyến và chân không chịu 5 V; RP2040 quét các kênh lần lượt và RTC không có "
              "VBAT; ATmega328P chỉ có 2 KB RAM và ADC 10 bit."),
        ("p", "Thư viện và công cụ: STM32CubeMX 6.19 sinh mã khởi tạo, thư viện HAL/LL của ST, FreeRTOS qua lớp "
              "CMSIS-RTOS v2, driver OLED SSD1306 rút gọn từ thư viện mã nguồn mở stm32-ssd1306, biên dịch bằng "
              "arm-none-eabi-gcc 14.3 và CMake. Phần đo, xử lý tín hiệu, NILM, giao thức Modbus-RTU cho PZEM và giao "
              "thức UART với máy tính do nhóm tự viết."),
    ]),
    ("THIẾT KẾ PHẦN CỨNG", [
        ("h2", "Sơ đồ khối phần cứng"),
        ("img", "khoi", os.path.join(HINH, "so_do_khoi_phan_cung.png"), 16.0, "Sơ đồ khối phần cứng"),
        ("p", "<<H:khoi>> là sơ đồ khối. Phần 220 V (ổ cắm, cầu chì, MOV, cuộn sơ cấp hai biến áp) nằm ở một vùng "
              "riêng trên mạch in, cách phần hạ áp ít nhất 6 mm. Biến dòng kẹp quanh dây pha của tải nên không có "
              "tiếp xúc điện với lưới. Vi điều khiển chỉ nhận tín hiệu đã cách ly qua biến áp T1 và biến dòng."),
        ("h2", "Mạch đo điện áp và dòng điện"),
        ("h3", "Kênh dòng"),
        ("p", "Biến dòng SCT-013-000 có tỉ số danh định 100 A : 50 mA (2000 vòng) {sct013}; nơi bán ghi 1:1800. Dòng "
              "thứ cấp chảy qua điện trở burden tạo điện áp tỉ lệ {nilsson}:"),
        ("eq", "ct", E_CT),
        ("p", "Ở 10 A với tỉ số 1:1800, I_s = 5,56 mA, trên burden 180 Ω cho 1,0 V hiệu dụng, đỉnh 1,41 V. Tín hiệu "
              "được cộng vào điểm offset VMID_I ≈ 1,65 V nên dao động trong khoảng 0,24–3,06 V, nằm trong dải 0–3,3 V "
              "của ADC. Burden 180 Ω được chọn thay cho 200 Ω để còn khoảng dự trữ nếu tỉ số thật là 1:1800. Biến dòng "
              "cắm vào jack 3,5 mm PJ-307 hàn trên mạch."),
        ("h3", "Kênh áp"),
        ("p", "Biến áp T1 220 V/9 V chạy không tải nên điện áp thứ cấp cao hơn định mức, khoảng 11 V (mô phỏng mục "
              "5.5). Bộ phân áp R1 = 180 kΩ, R2 = 12 kΩ hạ xuống {nilsson}:"),
        ("eq", "div", E_DIV),
        ("p", "Hệ số chia là 12/192 = 0,0625. Với 11 V hiệu dụng, đầu vào ADC dao động ±0,97 V quanh điểm offset "
              "VMID_V; khi lưới lên 250 V (thứ cấp khoảng 12,5 V), biên độ là ±1,10 V, vẫn trong dải ADC."),
        ("h3", "Điểm offset, lọc chống chồng phổ và bảo vệ ADC"),
        ("p", "Mỗi kênh có điểm offset riêng (VMID_V, VMID_I), mỗi điểm gồm 2 điện trở 10 kΩ và tụ 100 µF. Không dùng "
              "chung một điểm offset, vì trở kháng của điểm chung ở 50 Hz làm tín hiệu kênh áp lọt sang kênh dòng, "
              "sinh công suất giả khoảng 6 W."),
        ("p", "Mỗi kênh có bộ lọc RC thông thấp làm bộ lọc chống chồng phổ (mục 2.3), tần số cắt {nilsson}:"),
        ("eq", "rc", E_RC),
        ("p", "Kênh áp dùng điện trở Thevenin của bộ phân áp (11,25 kΩ) với tụ 10 nF, f_c ≈ 1.415 Hz; kênh dòng dùng "
              "10 kΩ với 10 nF, f_c ≈ 1.592 Hz. Cả hai đều dưới giới hạn Nyquist 1.600 Hz. Tụ 10 nF dùng loại film "
              "polyester ±5 % để hai kênh lệch pha ít và ít trôi theo nhiệt. Theo mô phỏng, hai bộ lọc làm hai kênh "
              "lệch pha 0,34°, còn biến áp T1 gây lệch khoảng 3°; biến dòng cũng gây lệch pha nhưng không có mô "
              "hình để mô phỏng. Tổng độ lệch pha được bù bằng phần mềm, hệ số bù hiệu chuẩn trên mạch thật bằng "
              "PZEM (mục 7.2)."),
        ("p", "Bảo vệ chân ADC chủ yếu nhờ điện trở nối tiếp (180 kΩ ở kênh áp, 10 kΩ ở kênh dòng) giữ dòng lỗi dưới "
              "khoảng 2 mA, thấp hơn mức 5 mA chân STM32 chịu được {ds5319}. Diode 1N4148 nối về 3,3 V và GND là bảo "
              "vệ phụ. Độ phân giải của ADC 12 bit với điện áp tham chiếu 3,3 V {rm0008}:"),
        ("eq", "lsb", E_LSB),
        ("h2", "Khối nguồn"),
        ("p", "Khối nguồn được thiết kế sau cùng, khi đã biết hết tải {bg}. Tổng dòng tiêu thụ ước tính khoảng 50 mA, "
              "lớn nhất khoảng 83 mA (vi điều khiển, OLED, phía TTL của PZEM); khối nguồn được thiết kế cho 100 mA. "
              "Biến áp T2 qua cầu 4 diode 1N4007, tụ lọc 2200 µF/25 V và ổn áp L7805 tạo 5 V cho Blue Pill; ổn áp "
              "3,3 V có sẵn trên Blue Pill. Độ gợn điện áp sau tụ lọc của chỉnh lưu toàn sóng, suy từ quan hệ dòng – "
              "áp của tụ trong nửa chu kỳ xả {nilsson}:"),
        ("eq", "rip", E_RIP),
        ("p", "Với I = 0,1 A, f = 50 Hz, C = 2200 µF, ΔV = 0,45 V. Khi mất điện, tụ 2200 µF tiếp tục nuôi mạch trong "
              "thời gian:"),
        ("eq", "hold", E_HOLD),
        ("p", "Lấy trường hợp xấu (C còn 80 % định mức, ΔV = 2,5 V từ lúc mất điện tới khi L7805 hết ổn áp, I = 0,1 A) "
              "được t_giữ ≥ 44 ms. Mô phỏng với tụ đủ 2200 µF cho 54–60 ms ở lưới 198 V. Thời gian này đủ để firmware "
              "ghi khẩn số liệu kWh (khoảng 2 ms, mục 7.4). Nhiệt độ mối nối của L7805 {l78}:"),
        ("eq", "tj", E_TJ),
        ("tab", "nguon", "Tính toán khối nguồn", ("Đại lượng", "Giá trị"), (8.0, 8.5),
         [("Điện áp đỉnh sau cầu (Vsec 10–12,5 V)", "13,1–16,0 V"),
          ("Gợn ở 100 Hz, tải 100 mA", "0,45 V"),
          ("Vin nhỏ nhất của L7805 khi lưới thấp 10 %", "≈ 9,3 V (cần ≥ 7 V)"),
          ("Điện áp tụ lúc không tải, lưới cao", "≈ 18,1 V (< 25 V định mức)"),
          ("Công suất tiêu tán trên L7805", "0,40 W (điển hình) đến 1,08 W (xấu nhất)"),
          ("Tj của L7805 có tản nhôm (θ_SA ≈ 30 °C/W, ước lượng)", "50 °C (Ta 35 °C) đến 84 °C (Ta 45 °C), chưa đo"),
          ("Thời gian giữ nguồn khi mất điện", "≥ 44 ms (tính), 54–60 ms (mô phỏng, lưới 198 V)")]),
        ("p", "Phía sơ cấp có cầu chì 0,2 A tác động nhanh và varistor 07D471K. Phân tích I²t dòng khởi động của hai "
              "biến áp nhỏ cho thấy cầu chì 0,2 A loại nhanh không đứt khi cắm điện; mô phỏng ở mục 5.5 xác nhận "
              "điều này."),
        ("h2", "Thiết kế mạch in"),
        ("p", "Mạch in được vẽ bằng KiCad 10, kích thước 145 × 98 mm, một lớp đồng, linh kiện xuyên lỗ, không có dây "
              "nối (jumper). Phần 220 V được gom về một vùng, có luật DRC riêng giữ khoảng cách tới phần hạ áp ≥ 6 mm. "
              "Blue Pill cắm trên hàng rào cái để thay được; OLED nối bằng dây dupont vào header 4 chân vì mỗi loại "
              "module xếp chân khác nhau."),
        ("img", "pcb", os.path.join(ROOT, "hardware", "NILM_Board", "output", "pcb_preview.png"), 15.0,
         "Mạch in NILM (ảnh xuất từ KiCad)"),
        ("todo", "Chèn thêm ảnh mạch in sau khi ăn mòn và ảnh mạch đã hàn linh kiện."),
        ("h2", "Mô phỏng kiểm tra thiết kế"),
        ("p", "Trước khi làm mạch in, phần tương tự được mô phỏng bằng ngspice (16/16 phép thử đạt) và Proteus 8.15 "
              "để kiểm giá trị linh kiện. Mô phỏng chỉ dùng để chọn linh kiện; kết luận cuối dựa trên số đo thật ở "
              "chương 8. <<T:sim>> là các kết quả chính của Proteus (lưới 220 V, 50 Hz)."),
        ("tab", "sim", "Kết quả mô phỏng Proteus", ("Phép thử", "Kết quả", "Kỳ vọng", "Đạt"), (6.0, 4.0, 4.5, 2.0),
         [("Thứ cấp T1 (không tải)", "11,0 V RMS", "10,96 V", "Đạt"),
          ("Thứ cấp T2 (tải 100 mA)", "9,94 V RMS", "9–10 V", "Đạt"),
          ("Ngõ ra 5 V", "5,00 V", "5,0 V", "Đạt"),
          ("Cầu chì 0,2 A khi cắm điện", "Không đứt", "Không đứt", "Đạt"),
          ("ADC_V, lưới 220 V", "0,5–2,55 V", "0,54–2,48 V", "Đạt"),
          ("ADC_I, dòng 10 A", "0,38–2,92 V", "0,378–2,922 V", "Đạt"),
          ("ADC_I, quá tải 100 A", "Kẹp ở 3,95 / −0,63 V", "3,91 / −0,61 V", "Đạt"),
          ("ADC_V, lưới 198 V", "0,62–2,40 V", "0,64–2,38 V", "Đạt")]),
    ]),
    ("THIẾT KẾ THUẬT TOÁN NHẬN DẠNG THIẾT BỊ", [
        ("p", "Thuật toán được viết và tinh chỉnh bằng Python trên dữ liệu thật thu qua UART trước, rồi mới chuyển "
              "sang C. Mô hình Python là đặc tả thực thi được {bg}: bản C trên vi điều khiển phải cho kết quả giống "
              "từng bit với mô hình Python trên cùng dữ liệu (mục 7.3)."),
        ("h2", "Phát hiện sự kiện và trích đặc trưng"),
        ("p", "Mỗi 5 khung đo 20 ms được lấy trung bình thành 1 mẫu (P, Q, h3) ở 10 Hz; Q đã hiệu chỉnh theo tần số "
              "lưới bằng (<<E:qf>>). Bộ phát hiện sự kiện là một máy trạng thái 2 trạng thái:"),
        ("b", ["ỔN ĐỊNH: giữ trung vị P, Q, h3 của 1 s gần nhất (10 mẫu). Khi một mẫu lệch khỏi trung vị quá 15 W, "
               "hoặc dòng hài bậc 3 lệch quá 20 mA, chuyển sang QUÁ ĐỘ.",
               "QUÁ ĐỘ: chờ tới khi P trong 1 s dao động không quá 10 W, rồi lấy trung vị 1 s mới. Nếu sau 5 s vẫn chưa "
               "ổn định thì vẫn xác nhận sự kiện nhưng đánh dấu chưa ổn định."]),
        ("p", "Đặc trưng của sự kiện là hiệu trung vị sau và trước (tương tự cho ΔQ, Δh3):"),
        ("eq", "delta", E_DELTA),
        ("p", "So trung vị của hai đoạn ổn định thay vì so 2 mẫu kề nhau giúp bỏ qua dòng khởi động và nhiễu ngắn. Sự "
              "kiện được chấp nhận khi |ΔP| ≥ 20 W hoặc |Δh3| ≥ 25 mA. Điều kiện theo h3 được thêm vì bộ sạc laptop "
              "có ΔP chỉ 12–53 W, nhiều lúc dưới 20 W, nhưng dòng hài bậc 3 luôn ≥ 36 mA khi cắm. Dấu của ΔP (hoặc "
              "của Δh3 khi |ΔP| < 20 W) cho biết là sự kiện bật hay tắt."),
        ("tab", "nguong", "Các ngưỡng của bộ phát hiện sự kiện", ("Thông số", "Giá trị"), (9.0, 7.5),
         [("Tần số mẫu cho NILM", "10 Hz (trung bình 5 khung 20 ms)"),
          ("Cửa sổ trung vị", "1 s (10 mẫu)"),
          ("Ngưỡng vào QUÁ ĐỘ", "|P − trung vị| > 15 W hoặc |h3 − trung vị| > 20 mA"),
          ("Điều kiện ổn định", "max − min của P trong 1 s ≤ 10 W"),
          ("Thời gian QUÁ ĐỘ tối đa", "5 s"),
          ("Ngưỡng sự kiện", "|ΔP| ≥ 20 W hoặc |Δh3| ≥ 25 mA")]),
        ("h2", "Phân loại kNN và học thiết bị mới"),
        ("p", "Vector đặc trưng là (|ΔP|, |ΔQ|, |Δh3|); sự kiện tắt dùng trị tuyệt đối nên học một lần bật là nhận "
              "được cả lúc tắt. Mỗi đặc trưng được chuẩn hóa z-score theo (<<E:z>>), nhân 256 để giữ số nguyên, rồi "
              "kNN với k = 3 dùng bình phương khoảng cách (<<E:d>>)."),
        ("p", "Ngưỡng loại bỏ: với mỗi lớp, nhóm tính khoảng cách trung bình giữa các mẫu trong lớp đó; nếu khoảng "
              "cách từ sự kiện tới láng giềng gần nhất lớn hơn 3 lần giá trị này thì báo \"không xác định\" và cộng "
              "điện năng vào phần \"Khác\". Hệ số 3 là lựa chọn của nhóm, chỉnh trên dữ liệu thu ngày 14/12/2026."),
        ("p", "Ngoài việc gán lớp cho từng sự kiện, bộ nhận dạng còn giữ danh sách thiết bị đang chạy và mức công suất "
              "của mỗi thiết bị (bám mức trong 20 s đầu sau khi bật), dùng cho việc chia điện năng ở mục 6.3. Thiết "
              "bị nguồn xung, như sạc laptop, có công suất thay đổi theo tải; nhóm nhận ra loại này khi |ΔP| ≤ 1,6 W "
              "cho mỗi mA của |Δh3|."),
        ("p", "Học bằng nút (FR4): bấm Học, chọn tên trong danh sách 10 tên có sẵn (quat, sac_laptop, am_dun, ban_ui, "
              "den, tu_lanh, noi_com, may_say_toc, tivi, may_bom) hoặc tên tự đặt tb<n>, rồi bật thiết bị; sự kiện bật "
              "kế tiếp thành một mẫu học. Mỗi lần bấm Học lấy thêm một mẫu, bấm Chọn để kết thúc và lưu vào flash. "
              "Giới hạn là 6 thiết bị, mỗi thiết bị giữ 10 mẫu mới nhất: mẫu mới thay mẫu cũ nhất của chính thiết bị "
              "đó, nên tập học không bao giờ đầy. Kiểm chéo trên dữ liệu 14/12 cho thấy giữ toàn bộ, giữ 10 hay giữ 8 "
              "mẫu mỗi thiết bị đều cho cùng độ đúng 100 %."),
        ("h2", "Tính điện năng và tiền điện"),
        ("p", "Điện năng tổng được cộng mỗi khung 20 ms từ công suất đo được. Điện năng của từng thiết bị lấy theo mức "
              "công suất của thiết bị đó khi đang chạy. Nếu tổng mức của các thiết bị đang chạy S vượt công suất đo "
              "P, các mức được co theo tỉ lệ để không vượt P:"),
        ("eq", "alloc", E_ALLOC),
        ("eq", "energy", E_ENERGY),
        ("p", "Trong đó Δt_k là khoảng thời gian giữa 2 khung (kẹp tối đa 2 s khi mất khung). Phần \"Khác\" là điện "
              "năng chưa nhận dạng được, nên tổng các thiết bị và \"Khác\" luôn bằng điện năng tổng đo được."),
        ("p", "Tiền điện tính theo biểu giá bán lẻ điện sinh hoạt 5 bậc áp dụng từ 1/11/2026 {qd2892}, cộng VAT 8 %:"),
        ("eq", "cost", E_COST),
        ("p", "Trong đó E là điện năng trong tháng (kWh), g_b là đơn giá bậc b, L_b là mốc trên của bậc b (L₀ = 0, "
              "L₅ = ∞). Ví dụ 100 kWh nằm trọn bậc 1: C = 1,08 × 100 × 1.901 = 205.308 đồng. Tiền của từng thiết bị "
              "chia theo tỉ lệ điện năng:"),
        ("eq", "share", E_SHARE),
        ("tab", "gia", "Biểu giá bán lẻ điện sinh hoạt từ 1/11/2026 (chưa VAT)", ("Bậc", "Mức sử dụng (kWh/tháng)",
                                                                              "Đơn giá (đồng/kWh)"),
         (3.0, 7.0, 6.5),
         [("1", "0–100", "1.901"), ("2", "101–200", "2.289"), ("3", "201–400", "2.894"), ("4", "401–700", "3.456"),
          ("5", "Trên 700", "3.844")]),
        ("h2", "Đánh giá thuật toán trên dữ liệu thu"),
        ("p", "Dữ liệu ngày 14/12/2026 gồm 8 phiên ghi, 128 sự kiện có nhãn của 5 thiết bị: ấm đun (am_dun), bàn ủi "
              "(ban_ui), quạt số 1 (quat_so1), quạt số 3 (quat_so3) và sạc laptop (sac_laptop). Đánh giá theo cách "
              "bỏ-một-phiên: học trên các phiên còn lại rồi chạy phiên bị bỏ ra."),
        ("tab", "eval", "Kết quả trên dữ liệu 14/12/2026", ("Thiết bị", "Sự kiện có nhãn", "Nhận đúng"),
         (6.0, 5.0, 5.5),
         [("am_dun", "26", "26"), ("ban_ui", "22", "22"), ("quat_so1", "26", "26"), ("quat_so3", "32", "32"),
          ("sac_laptop", "22", "22"), ("Tổng", "128", "128 (100 %), 0 sự kiện giả")]),
        ("p", "Nhận dạng riêng các sự kiện bật theo cách bỏ-một-sự-kiện cũng đạt 63/63. Phiên bản đầu (chỉ dùng ngưỡng "
              "ΔP) phát hiện 104/118 sự kiện, phần sót hầu hết là sạc laptop; sau khi "
              "thêm điều kiện theo h3, kết quả đạt 128/128. Lưu ý: các ngưỡng h3 được chọn khi nhìn chính bộ dữ liệu "
              "này, nên con số 100 % là lạc quan; độ đúng thật phải đo bằng phiên thử mới trên mạch (mục 8.3)."),
    ]),
    ("THIẾT KẾ FIRMWARE", [
        ("h2", "Kiến trúc phần mềm và các tác vụ"),
        ("p", "Mã do nhóm viết nằm trong thư mục App/, chia thành các lớp: config (hằng số, bảng tác vụ), common (kiểu "
              "dữ liệu và tiện ích dùng chung), bsp (điều khiển ngoại vi), devices (OLED, PZEM), dsp (xử lý tín hiệu), "
              "nilm (thuật toán), services (vòng lặp các tác vụ) và app (khởi động, giám sát). Lớp trên chỉ gọi lớp "
              "dưới. Mã do CubeMX sinh chỉ được sửa trong các vùng USER CODE để sinh lại không mất. Nhóm đặt 34 quy "
              "tắc viết firmware (docs/04), phần lớn được kiểm tự động mỗi lần build, và một tài liệu bàn giao "
              "(BAN_GIAO.md) sinh tự động từ chú thích đầu mỗi file."),
        ("img", "fw", os.path.join(HINH, "so_do_firmware.png"), 16.0, "Các tác vụ FreeRTOS và luồng dữ liệu"),
        ("p", "<<H:fw>> và <<T:task>> là 7 tác vụ FreeRTOS. Ngăn xếp còn trống đọc trên mạch thật bằng lệnh stat stk; "
              "mọi tác vụ còn trống ít nhất 29 %."),
        ("tab", "task", "Các tác vụ FreeRTOS", ("Tác vụ", "Ưu tiên", "Chu kỳ", "Ngăn xếp (B)", "Còn trống (B)"),
         (2.8, 2.6, 5.6, 2.6, 2.9),
         [("T_Super", "High", "500 ms, kiểm nhịp sống, nạp watchdog", "384", "240"),
          ("T_Measure", "AboveNormal", "20 ms, xử lý 1 khung đo", "768", "344"),
          ("T_Comm", "Normal", "Theo lệnh UART", "896", "336"),
          ("T_NILM", "Normal", "Mỗi khung đo (gom 10 Hz)", "768", "260"),
          ("T_Pzem", "BelowNormal", "1 s, khi bật pzem on", "512", "304"),
          ("T_UI", "Low", "200 ms; 50 ms khi giữ nút", "768", "256"),
          ("T_Storage", "Low", "10 phút hoặc khi mất điện", "512", "152")]),
        ("p", "T_Super có ưu tiên cao nhất, mỗi 500 ms kiểm xem mọi tác vụ có báo \"còn sống\" không, chỉ khi tất cả "
              "còn chạy mới nạp watchdog độc lập IWDG (khoảng 2 s). Một tác vụ bị treo làm vi điều khiển tự khởi động "
              "lại, và nguyên nhân được ghi vào thanh ghi backup để đọc sau."),
        ("h2", "Lấy mẫu và xử lý tín hiệu"),
        ("p", "TIM3 phát xung TRGO 3.200 Hz kích ADC1 (điện áp, PA0) và ADC2 (dòng điện, PA1) ở chế độ dual regular "
              "simultaneous, thời gian lấy mẫu 71,5 chu kỳ {rm0008}. DMA1 kênh 1 chép từng cặp mẫu (32 bit) vào bộ đệm "
              "vòng 2 × 64 cặp; ngắt nửa bộ đệm và đầy bộ đệm xảy ra mỗi 20 ms và đánh thức T_Measure xử lý nửa vừa "
              "đầy trong khi DMA ghi nửa kia."),
        ("p", "Mỗi khung 64 cặp mẫu được xử lý trong một vòng lặp: trừ offset (ước lượng bằng bộ lọc IIR trên trung "
              "bình mỗi khung), bù pha, cộng dồn Σv², Σi², Σv·i và Σv[n−16]·i[n] theo (<<E:disc>>) và (<<E:qd>>), dò "
              "điểm cắt 0 của điện áp để đo tần số, và chạy Goertzel bin 3, 5 theo (<<E:g1>>)–(<<E:g3>>). Bù pha "
              "(PHASECAL) dời điện áp một phần nhỏ của chu kỳ lấy mẫu bằng nội suy tuyến tính:"),
        ("eq", "phase", E_PHASE),
        ("p", "Đây là bộ lọc FIR 2 hệ số, đáp ứng tần số {oppenheim}:"),
        ("eq", "phase2", E_PHASE2),
        ("p", "k = 1 giữ nguyên; k < 1 làm trễ điện áp; k > 1 ngoại suy, làm sớm điện áp. Một mẫu ứng với 5,625° ở "
              "50 Hz. Hệ số k bù tổng độ lệch pha của biến áp T1, biến dòng và hai bộ lọc RC, được hiệu chuẩn trên "
              "mạch thật bằng PZEM: k = 27.264/16.384 ≈ 1,66, tức điện áp được dời sớm khoảng 0,66 mẫu (≈ 3,7°). "
              "Kết quả mỗi khung được đổi sang đơn vị vật lý bằng 3 hệ số hiệu chuẩn (kv, ki, k) "
              "và đóng thành cấu trúc MeasFrame (mV, mA, 0,1 W, 0,1 var, 0,01 Hz). Xử lý một khung mất khoảng "
              "28.800 chu kỳ máy, tức 0,4 ms trong 20 ms (2 % CPU)."),
        ("h2", "Hiện thực thuật toán trên vi điều khiển"),
        ("p", "Mọi phép tính dùng số nguyên: mẫu sau khi trừ offset ở dạng Q4, hệ số Goertzel và bù pha ở dạng Q14, "
              "tổng tích lũy dùng số 64 bit để không tràn, căn bậc hai dùng hàm căn nguyên 64 bit tự viết. Với mỗi "
              "khối (DSP, phát hiện sự kiện, kNN, điện năng, tiền điện) có một mô hình Python tương ứng "
              "(python/dsp_ref.py, nilm_ref.py, energy_ref.py). Mô hình Python sinh bộ vector kiểm tra; chương trình "
              "kiểm tra trên PC biên dịch chính mã C của firmware bằng GCC và so từng bit với các vector đó. Bộ kiểm "
              "tra hiện có 119 phép thử, tất cả đạt."),
        ("p", "Bộ nhớ là ràng buộc lớn nhất: firmware dùng 61.244 / 61.440 B flash (4 KB cuối dành cho lưu trữ) và "
              "19.120 / 19.456 B RAM. Để vừa flash, các font chữ của OLED được cắt chỉ còn những ký tự thật sự dùng."),
        ("h2", "Lưu trữ dữ liệu"),
        ("p", "Dữ liệu lưu trong 4 trang flash cuối (mỗi trang 1 KB) theo <<T:flash>>. Chỉ T_Storage được xóa và ghi "
              "flash; các tác vụ khác gửi yêu cầu qua T_Storage. Mỗi bản ghi có số thứ tự và mã CRC-16, nên một bản "
              "ghi dở do mất điện bị bỏ qua khi đọc lại."),
        ("tab", "flash", "Phân bổ flash lưu trữ", ("Trang", "Địa chỉ", "Nội dung"), (2.0, 3.5, 11.0),
         [("60, 61", "0x0800F000, 0x0800F400", "Hệ số hiệu chuẩn, 2 bản A/B ghi luân phiên"),
          ("62", "0x0800F800", "Tập học NILM (612 B)"),
          ("63", "0x0800FC00", "Nhật ký kWh: 16 ô × 64 B ghi tuần tự, ô cuối dành cho ghi khẩn")]),
        ("p", "Bản ghi kWh (tổng tháng, hôm nay, từng thiết bị, số lần bật, kỳ) được ghi mỗi 10 phút vào ô kế tiếp; "
              "trang chỉ bị xóa khi đầy 15 ô, nên tuổi thọ flash khoảng 2,85 năm. Khi điện áp lưới mất (dưới 110 V "
              "sau khi đã ổn định trên 176 V), T_Measure phát hiện trong 1 khung 20 ms và T_Storage ghi khẩn bản ghi "
              "64 B vào ô đã xóa sẵn trong khoảng 2 ms, trong lúc tụ 2200 µF còn giữ nguồn (mục 5.3). RTC chạy bằng "
              "thạch anh 32,768 kHz và pin CR2032 nên giữ đúng ngày giờ để sang ngày, sang tháng."),
        ("h2", "Giao diện người dùng"),
        ("p", "OLED 128 × 64 có 4 trang, đổi bằng bấm nhanh Chọn:"),
        ("b", ["TỔNG: công suất tổng (chữ lớn), điện áp, dòng điện, hệ số công suất, điện năng hôm nay, điện năng và "
               "tiền điện trong tháng.",
               "THIẾT BỊ: từng thiết bị đã học và phần \"Khác\": trạng thái bật/tắt, công suất, điện năng, tiền, tỉ lệ "
               "phần trăm.",
               "CHẨN ĐOÁN: so sánh số đo của mạch (PA) với PZEM và sai lệch phần trăm (khi bật PZEM).",
               "HỆ THỐNG: phiên bản firmware, thời gian chạy, nguyên nhân khởi động lại và tình trạng lỗi."]),
        ("img", "oled_cd", os.path.join(HINH, "oled_chan_doan.png"), 12.0,
         "Trang CHẨN ĐOÁN (ảnh mô phỏng theo firmware v1.2)"),
        ("img", "oled_ht", os.path.join(HINH, "oled_he_thong.png"), 12.0,
         "Trang HỆ THỐNG (ảnh mô phỏng theo firmware v1.2)"),
        ("todo", "Chèn ảnh chụp OLED thật: trang TỔNG, THIẾT BỊ, màn CHỌN TÊN, LẤY MẪU, thanh đếm ngược khi giữ nút."),
        ("p", "Thao tác nút theo <<T:btn>>. Nút được đọc bằng ngắt cạnh kết hợp kiểm định kỳ: bấm nhanh là thả tay "
              "trước 1 s; giữ bắt đầu đếm ngược sau 1 s và thực hiện ở 5 s, đếm ngược hiện ở dòng cuối OLED. Thao tác "
              "xóa chỉ được thực hiện khi OLED đang hoạt động bình thường, để người dùng luôn thấy đồng hồ đếm ngược "
              "trước khi dữ liệu bị xóa. Màn LẤY MẪU tự thoát sau 90 s nếu không có thao tác."),
    ]),
    ("KẾT QUẢ THỰC NGHIỆM", [
        ("h2", "Sản phẩm sau thi công"),
        ("todo", "Chèn ảnh: mạch đã hàn, mạch đặt trong hộp, toàn bộ thiết bị khi đo (ổ cắm kéo dài, biến dòng, OLED, "
                 "PZEM). Mô tả ngắn cách lắp và những chỗ sửa so với bản vẽ (nếu có)."),
        ("h2", "Độ chính xác đo"),
        ("p", "Mạch được so với đồng hồ PZEM-004T v3 {pzem} trên 3 loại tải ngày 18/12/2026 (firmware 1.2.0, hệ số "
              "hiệu chuẩn kv = 288.215, ki = 8.866, k = 27.264). Mỗi lần đo lấy trung bình các khung 20 ms của mạch và "
              "các mẫu 1 s của PZEM trong cùng khoảng thời gian."),
        ("tab", "moc1", "So sánh số đo của mạch với PZEM-004T",
         ("Tải", "Thời gian", "P mạch (W)", "P PZEM (W)", "Lệch P", "Lệch V", "Lệch I", "PF mạch / PZEM"),
         (3.4, 1.6, 1.8, 1.8, 1.7, 1.7, 1.7, 2.8),
         [("Ấm đun (điện trở)", "30 s", "1404,26", "1409,17", "−0,35 %", "−0,45 %", "+0,07 %", "0,999 / 1,000"),
          ("Quạt (cảm)", "30 s", "27,10", "27,56", "−1,67 %", "−0,49 %", "+0,15 %", "0,794 / 0,807"),
          ("Sạc laptop (phi tuyến)", "120 s", "15,46", "15,93", "−2,96 %", "−0,48 %", "−4,27 %", "0,530 / 0,525"),
          ("Sạc laptop + quạt", "30 s", "41,25", "42,18", "−2,20 %", "−0,44 %", "−2,33 %", "0,808 / 0,804")]),
        ("p", "Công suất P lệch từ −0,35 % đến −2,96 %, đạt chỉ tiêu ≤ 5 % của NFR1 với cả 3 loại tải. Điện áp lệch "
              "khoảng −0,5 %, đạt NFR2. Dòng của sạc laptop lệch −4,27 %; ở mức 0,13 A, dòng này chỉ bằng khoảng 1,3 % "
              "dải đo 10 A và nằm ngoài điều kiện I ≥ 0,5 A của NFR2. Sạc laptop đo 30 s cho P lệch −5,06 % vì công "
              "suất sạc dao động mạnh (độ lệch chuẩn khoảng 6–10 W trên mức trung bình 15–20 W); đo 120 s cho kết quả "
              "ổn định −2,96 %."),
        ("p", "Q của quạt khớp với PZEM (20,26 var so với 20,09 var, +0,8 %). Với sạc laptop, Q của mạch (1,1 var) "
              "khác xa PZEM (25,5 var) vì Q phía PZEM được tính bằng √((V·I)² − P²), tức là công suất không tác dụng N "
              "gồm cả phần méo dạng sóng, còn mạch tính Q₁ của thành phần cơ bản (mục 2.2). Với ấm đun, Q thật gần 0 (PF = 1,000); PZEM ra 48 var do làm tròn "
              "khi lấy căn của S² − P², còn mạch ra −4 var (0,3 % của P)."),
        ("p", "Điện năng: từ 22:37 ngày 15/12 đến 02:07 ngày 16/12/2026 (3,5 giờ, tải quạt và sạc laptop khoảng "
              "40–46 W), mạch cộng được 147 Wh, PZEM 148 Wh, lệch −0,7 % (độ phân giải 1 Wh mỗi bên, tương đương "
              "khoảng ±1,4 %)."),
        ("h2", "Độ chính xác nhận dạng"),
        ("p", "Trên dữ liệu thu ngày 14/12/2026, mô hình và bản C cho kết quả giống nhau từng bit và nhận đúng 128/128 "
              "sự kiện (<<T:eval>>). Trên mạch thật, nhóm đã học bằng nút và thử bật/tắt 3 thiết bị, mạch nhận đúng cả 3."),
        ("todo", "Phiên thử Mốc 2: 5 thiết bị, mỗi thiết bị 2 lần bật/tắt theo kịch bản, ghi lại bằng nilm_eval.py "
                 "board rồi chấm bằng score. Điền bảng ma trận nhầm lẫn (thiết bị thật × thiết bị mạch nhận) và tỉ lệ "
                 "đúng so với chỉ tiêu ≥ 80 % (NFR3)."),
        ("h2", "Độ ổn định khi vận hành"),
        ("p", "Các bộ đếm đọc bằng lệnh stat sau 8.911 s (khoảng 2,5 giờ) chạy liên tục ngày 18/12/2026:"),
        ("tab", "stat", "Bộ đếm trạng thái sau 2,5 giờ chạy", ("Bộ đếm", "Giá trị", "Ý nghĩa"), (4.0, 3.0, 9.5),
         [("Khung đo đã xử lý", "445.560", "Đúng 50 khung/s × 8.911 s"),
          ("Lỗi ADC, khung bị bỏ", "0, 0", "Không mất khung đo"),
          ("Lỗi watchdog", "0", "Không tác vụ nào treo"),
          ("Chu kỳ xử lý lớn nhất / khung", "28.765 chu kỳ", "0,40 ms / 20 ms (2 % CPU)")]),
        ("p", "Thử mất điện ngày 15/12/2026: rút phích cắm khi đang chạy rồi cắm lại 4 lần; 3 lần ghi khẩn đúng, 1 lần "
              "không ghi khẩn và chưa rõ nguyên nhân (bộ đếm lỗi nằm trong RAM nên mất sau khi khởi động lại). Lần đó "
              "điện năng vẫn được giữ tới lần lưu định kỳ gần nhất. Các lần thử sau đó của nhóm đều giữ đúng số kWh. "
              "Thử các thao tác nút trên mạch: giữ Chọn 3 s rồi thả không xóa; giữ đủ 5 s thì kWh về 0 và sang kỳ mới; "
              "giữ 2 nút 5 s xóa tập học; bấm nhanh liên tục không bị tính thành giữ; màn LẤY MẪU tự thoát sau 90 s; "
              "tập học còn nguyên sau khi khởi động lại."),
        ("h2", "Đánh giá theo yêu cầu"),
        ("tab", "dg", "Đánh giá theo các yêu cầu", ("Mã", "Chỉ tiêu", "Kết quả", "Đánh giá"), (1.6, 5.0, 7.4, 2.5),
         [("FR1–FR2", "Đo, phát hiện sự kiện", "Bảng 8.1; 128/128 sự kiện trên dữ liệu 14/12", "Đạt"),
          ("FR3", "Nhận dạng bằng kNN", "128/128 trên dữ liệu; 3/3 thiết bị thử trên mạch", "Đạt"),
          ("FR4", "Học bằng nút", "Thử trên mạch 18/12/2026", "Đạt"),
          ("FR5", "kWh, tiền điện", "kWh lệch −0,7 % so với PZEM", "Đạt"),
          ("FR6–FR9", "Hiển thị, lưu, UART, PZEM", "Thử trên mạch", "Đạt"),
          ("NFR1", "P ≤ 5 %", "−0,35 % đến −2,96 %", "Đạt"),
          ("NFR2", "V ≤ 2 %; I ≤ 3 % khi I ≥ 0,5 A", "V −0,5 %; I +0,07 % ở 6,4 A", "Đạt"),
          ("NFR3", "Nhận dạng đúng ≥ 80 %", "[cần điền sau phiên Mốc 2]", "[cần điền]"),
          ("NFR4", "Phát hiện ≥ 95 %; báo sai ≤ 1 lần/giờ", "Dữ liệu 14/12: 100 %, 0 sự kiện giả. Trên mạch 15/12: "
                   "sạc laptop bị báo bật lặp lại khi chạy cùng quạt", "[cần kiểm lại trên mạch]"),
          ("NFR6", "0–10 A, 180–250 V", "Mô phỏng 10 A, 198 V; đo thật tới 6,4 A", "Đạt"),
          ("NFR7", "An toàn điện", "Cầu chì, MOV, cách ly ≥ 6 mm; vỏ che: [cần điền]", "[cần điền]"),
          ("NFR8", "Chi phí ≤ 700.000 đ", "518.984 đ một bộ", "Đạt"),
          ("NFR9", "Mạch in 1 mặt ≤ 150 × 100 mm", "145 × 98 mm, 1 mặt, xuyên lỗ", "Đạt"),
          ("NFR10", "Tự tiêu thụ ≤ 2 W", "[cần đo]", "[cần điền]"),
          ("NFR12", "Mất ≤ 10 phút điện năng", "Lưu mỗi 10 phút; ghi khẩn đúng 3/4 lần thử 15/12", "Đạt")]),
    ]),
    ("KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN", [
        ("h2", "Kết luận"),
        ("p", "Nhóm đã hoàn thành một thiết bị NILM chạy độc lập trên STM32F103C8T6: đo các đại lượng điện, phát hiện "
              "và nhận dạng thiết bị bằng kNN, học thiết bị mới bằng 2 nút, cộng điện năng và tiền điện cho từng "
              "thiết bị, giữ số liệu khi mất điện. Độ chính xác đo đạt chỉ tiêu với cả tải điện trở, tải cảm và tải "
              "phi tuyến (P lệch ≤ 2,96 %, điện năng lệch −0,7 %). Thuật toán nhận đúng 128/128 sự kiện trên dữ liệu "
              "thu, bản C trên vi điều khiển khớp từng bit với mô hình Python."),
        ("p", "Các hạn chế còn lại:"),
        ("b", ["Bộ nhớ flash đã dùng gần hết (còn khoảng 200 B), nên không thêm được tính năng như xóa riêng từng "
               "thiết bị hay đếm lỗi thao tác nút.",
               "Không tách được nhiều thiết bị bật cùng một lúc; thiết bị công suất nhỏ hơn khoảng 20 W và không có "
               "dòng hài rõ thì không phát hiện được.",
               "Q của tải phi tuyến chỉ là thành phần cơ bản, khác cách tính của PZEM.",
               "Ghi khẩn khi mất điện có 1/4 lần thử không chạy, chưa tìm ra nguyên nhân; số liệu lúc đó chỉ mất "
               "phần từ lần lưu định kỳ gần nhất (tối đa 10 phút).",
               "Ngày 15/12/2026, khi sạc laptop chạy cùng quạt, mạch báo sạc laptop bật lặp lại khoảng 15–20 s một "
               "lần (không làm sai tổng kWh). Cần kiểm lại sau các bản sửa ngày 16–18/12.",
               "Độ đúng nhận dạng mới đo trên dữ liệu đã dùng để chỉnh ngưỡng; cần thêm phiên thử với thiết bị lạ và "
               "nhiều thiết bị chạy chồng nhau."]),
        ("h2", "Hướng phát triển"),
        ("b", ["Chuyển sang vi điều khiển nhiều flash hơn (ví dụ STM32F103CB 128 KB, cùng chân) để thêm tính năng "
               "quản lý từng thiết bị.",
               "Thêm đặc trưng quá độ (dòng khởi động, thời gian khởi động) và hài bậc 5 để phân biệt các thiết bị có "
               "ΔP gần nhau.",
               "Nhận dạng thiết bị nhiều trạng thái (quạt nhiều số, máy giặt) bằng mô hình máy trạng thái.",
               "Thêm kết nối không dây để xem lịch sử tiêu thụ trên điện thoại."]),
    ]),
]


# ---------------------------------------------------------------- đánh số, trích dẫn
def number_labels():
    """Lượt 1: gán số Hình/Bảng/Công thức theo chương và số tài liệu theo thứ tự trích dẫn lần đầu."""
    lab = {}
    order = []

    def scan(text):
        for k in re.findall(r"\{(\w+)\}", text):
            if k not in REFS:
                raise KeyError(f"chưa có tài liệu {k}")
            if k not in order:
                order.append(k)

    for ci, (_, blocks) in enumerate(CHAPTERS, 1):
        n = {"H": 0, "T": 0, "E": 0}
        for b in blocks:
            kind = b[0]
            if kind in ("p", "todo", "h2", "h3"):
                scan(b[1])
            elif kind in ("b", "n"):
                for t in b[1]:
                    scan(t)
            elif kind == "tab":
                scan(b[2])
                for row in b[5]:
                    for c in row:
                        scan(c)
            if kind in ("img", "tab", "eq"):
                key = {"img": "H", "tab": "T", "eq": "E"}[kind]
                n[key] += 1
                lab[f"{key}:{b[1]}"] = f"{ci}.{n[key]}"
    return lab, {k: i + 1 for i, k in enumerate(order)}


def fill(text, lab, cite):
    def rep_lab(m):
        k = m.group(1)
        if k not in lab:
            raise KeyError(f"không có nhãn {k}")
        word = {"H": "Hình", "T": "Bảng", "E": ""}[k[0]]
        return f"{word} {lab[k]}".strip() if k[0] != "E" else lab[k]
    text = re.sub(r"<<([HTE]:\w+)>>", rep_lab, text)
    return re.sub(r"\{(\w+)\}", lambda m: f"[{cite[m.group(1)]}]", text)


# ---------------------------------------------------------------- dựng văn bản
# Ký hiệu toán trong câu văn: viết "Q_d" trong nội dung, in ra Q với d là chỉ số dưới. Chỉ đổi các ký hiệu trong
# danh sách này, để tên thiết bị và tên task (am_dun, T_UI, VMID_V…) giữ nguyên dấu gạch dưới.
MATH_SUB = ["a_i", "P_i", "Q_d", "f_max", "f_s", "f_c", "ω_k", "μ_j", "σ_j", "I_s", "t_giữ", "Δt_k", "g_b", "L_b",
            "θ_SA"]
MATH_SUP = ["2^q"]
_MATH_RE = re.compile(r"(?<![A-Za-z0-9_])(" + "|".join(re.escape(x) for x in MATH_SUB + MATH_SUP)
                      + r")(?![A-Za-z0-9_])")


def add_rich(par, text, size=None, bold=None):
    """Thêm text vào đoạn; các ký hiệu trong MATH_SUB/MATH_SUP thành chỉ số dưới/trên thật."""
    runs = []
    pos = 0
    for m in _MATH_RE.finditer(text):
        if m.start() > pos:
            runs.append((text[pos:m.start()], None))
        tok = m.group(1)
        sep = "^" if "^" in tok else "_"
        base, idx = tok.split(sep, 1)
        runs += [(base, None), (idx, "sup" if sep == "^" else "sub")]
        pos = m.end()
    if pos < len(text):
        runs.append((text[pos:], None))
    for t, kind in runs:
        r = par.add_run(t)
        if size or bold is not None:
            g.set_font(r.font, size, bold=bold)
        if kind == "sub":
            r.font.subscript = True
        elif kind == "sup":
            r.font.superscript = True
    return par


def para_text(doc, text, style=None):
    par = doc.add_paragraph(style=style)
    return add_rich(par, text)


def bullets(doc, items, numbered=False):
    for i, t in enumerate(items, 1):
        par = doc.add_paragraph()
        pf = par.paragraph_format
        pf.left_indent = Cm(1.0)
        pf.first_line_indent = Cm(-0.6)
        pf.space_after = Pt(3)
        add_rich(par, (f"{i}." if numbered else "–") + " " * 2 + t)


def equation(doc, parts, num):
    par = doc.add_paragraph()
    pf = par.paragraph_format
    pf.first_line_indent = Cm(0)
    pf.keep_together = True
    tabs = pf.tab_stops
    tabs.add_tab_stop(Cm(8.25), WD_TAB_ALIGNMENT.CENTER)
    tabs.add_tab_stop(Cm(16.5), WD_TAB_ALIGNMENT.RIGHT)
    par.add_run("\t")
    par._p.append(parse_xml(omath(parts)))
    par.add_run(f"\t({num})")


def table(doc, num, title, header, widths, rows):
    cap = para_text(doc, f"Bảng {num} {title}", style="Chu thich bang")
    cap.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(header), style="Table Grid")
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for vals, bold in [(header, True)] + [(r, False) for r in rows]:
        cells = t.rows[0].cells if bold else t.add_row().cells
        for c, txt, w in zip(cells, vals, widths):
            c.width = Cm(w)
            cp = c.paragraphs[0]
            cp.paragraph_format.first_line_indent = Cm(0)
            cp.paragraph_format.space_after = Pt(0)
            cp.paragraph_format.line_spacing = 1.15
            cp.alignment = WD_ALIGN_PARAGRAPH.CENTER if bold else WD_ALIGN_PARAGRAPH.LEFT
            add_rich(cp, txt, 11, bold)
    # không cắt một hàng qua 2 trang; lặp dòng tiêu đề khi bảng sang trang
    for row in t.rows:
        cs = OxmlElement("w:cantSplit")
        cs.set(qn("w:val"), "true")
        row._tr.get_or_add_trPr().append(cs)
    trpr = t.rows[0]._tr.get_or_add_trPr()
    h = OxmlElement("w:tblHeader")
    h.set(qn("w:val"), "true")
    trpr.append(h)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(0)


def image(doc, num, path, width, title):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.first_line_indent = Cm(0)
    par.paragraph_format.keep_with_next = True
    par.add_run().add_picture(path, width=Cm(width))
    para_text(doc, f"Hình {num} {title}", style="Chu thich hinh")


def todo(doc, text):
    para_text(doc, f"[Cần bổ sung: {text}]", style="Goi y")


def body(doc, lab, cite):
    for ci, (title, blocks) in enumerate(CHAPTERS, 1):
        doc.add_paragraph(f"CHƯƠNG {ci}. {title}", style="Heading 1")
        n2 = n3 = 0
        for b in blocks:
            kind = b[0]
            if kind == "h2":
                n2 += 1
                n3 = 0
                doc.add_paragraph(f"{ci}.{n2} {b[1]}", style="Heading 2")
            elif kind == "h3":
                n3 += 1
                doc.add_paragraph(f"{ci}.{n2}.{n3} {b[1]}", style="Heading 3")
            elif kind == "p":
                para_text(doc, fill(b[1], lab, cite))
            elif kind in ("b", "n"):
                bullets(doc, [fill(t, lab, cite) for t in b[1]], numbered=(kind == "n"))
            elif kind == "todo":
                todo(doc, fill(b[1], lab, cite))
            elif kind == "eq":
                equation(doc, b[2], lab[f"E:{b[1]}"])
            elif kind == "tab":
                rows = [tuple(fill(c, lab, cite) for c in r) for r in b[5]]
                table(doc, lab[f"T:{b[1]}"], fill(b[2], lab, cite), b[3], b[4], rows)
            elif kind == "img":
                image(doc, lab[f"H:{b[1]}"], b[2], b[3], b[4])
            else:
                raise ValueError(kind)


def references(doc, cite):
    p = para_text(doc, "TÀI LIỆU THAM KHẢO", style="Tieu de phan dau")
    p.paragraph_format.keep_with_next = True
    for k, n in sorted(cite.items(), key=lambda kv: kv[1]):
        par = para_text(doc, f"[{n}]\t{REFS[k]}")
        pf = par.paragraph_format
        pf.left_indent = Cm(1.0)
        pf.first_line_indent = Cm(-1.0)
        pf.space_after = Pt(3)
        pf.tab_stops.add_tab_stop(Cm(1.0))
        par.alignment = WD_ALIGN_PARAGRAPH.LEFT


def bom_rows():
    wb = openpyxl.load_workbook(os.path.join(ROOT, "bom", "BOM_NILM.xlsx"))
    ws = wb["PA_Chinh"]
    rows, tot = [], 0
    for r in range(5, ws.max_row + 1):
        sl, gia = ws.cell(r, 6).value, ws.cell(r, 9).value
        if not isinstance(sl, (int, float)) or not isinstance(gia, (int, float)) or sl <= 0:
            continue
        cost = sl * gia
        tot += cost
        rows.append((str(len(rows) + 1), str(ws.cell(r, 2).value or ""), str(ws.cell(r, 3).value or ""),
                     f"{sl:g}", f"{gia:,.0f}".replace(",", "."), f"{cost:,.0f}".replace(",", ".")))
    rows.append(("", "", "Tổng chi phí vật tư 1 bộ", "", "", f"{tot:,.0f}".replace(",", ".")))
    return rows


def appendices(doc):
    para_text(doc, "PHỤ LỤC A. DANH SÁCH LINH KIỆN VÀ CHI PHÍ", style="Tieu de phan dau")
    para_text(doc, "Giá tra tại Thegioiic ngày 4/12/2026, tính cho 1 bộ phương án chính (chưa tính số lượng mua tối "
                   "thiểu dư ra). Nguồn: bom/BOM_NILM.xlsx, tạo bằng bom/build_bom.py.")
    table(doc, "A.1", "Danh sách linh kiện 1 bộ", ("STT", "Ký hiệu", "Tên hàng", "SL", "Đơn giá (đ)", "Thành tiền (đ)"),
          (1.0, 2.0, 7.3, 1.0, 2.4, 2.8), bom_rows())

    para_text(doc, "PHỤ LỤC B. SƠ ĐỒ NGUYÊN LÝ VÀ MẠCH IN", style="Tieu de phan dau")
    todo(doc, "Mở hardware/NILM_Board bằng KiCad → File → Plot (PDF) cho sơ đồ nguyên lý và lớp B.Cu, rồi chèn "
              "ảnh vào đây, mỗi trang một hình, xoay ngang nếu cần.")

    para_text(doc, "PHỤ LỤC C. CẤU TRÚC MÃ NGUỒN", style="Tieu de phan dau")
    table(doc, "C.1", "Thư mục firmware/NILM_FW/App", ("Thư mục", "Nội dung"), (3.0, 13.5),
          [("config", "app_config.h (mọi hằng số chỉnh được), app_tasks.h (bảng tác vụ)"),
           ("common", "MeasFrame, CRC-16, giao thức UART, bản ghi flash, xử lý nút, định dạng số"),
           ("bsp", "ADC + DMA + TIM3, UART, I2C, flash, RTC, watchdog, nút và LED, ghi nhận lỗi"),
           ("devices", "Driver OLED SSD1306, font rút gọn, giao thức Modbus-RTU của PZEM-004T"),
           ("dsp", "Offset, bù pha, công suất, tần số, Goertzel, căn nguyên, phát hiện mất điện"),
           ("nilm", "Gom mẫu 10 Hz, phát hiện sự kiện, kNN, tập học, điện năng, tiền điện"),
           ("services", "Vòng lặp các tác vụ: đo, NILM, điện năng, giao diện, lưu trữ, UART, PZEM"),
           ("app", "Khởi động (điểm nối với mã CubeMX), tác vụ giám sát")])
    para_text(doc, "Mô tả chi tiết từng module (vào/ra, nơi gọi, dữ liệu dùng chung, cách thử) nằm trong "
                   "firmware/NILM_FW/BAN_GIAO.md, sinh tự động mỗi lần build. Mô hình Python và công cụ máy tính nằm "
                   "trong thư mục python/.")

    para_text(doc, "PHỤ LỤC D. HƯỚNG DẪN SỬ DỤNG", style="Tieu de phan dau")
    bullets(doc, ["Cắm dây nguồn vào ổ IEC trên thiết bị, cắm ổ cắm kéo dài vào ngõ ra; dây pha của ổ kéo dài phải "
                  "đi qua biến dòng. Màn hình hiện trang TỔNG sau khoảng 1 s.",
                  "Bấm nhanh Chọn để đổi trang: TỔNG → THIẾT BỊ → CHẨN ĐOÁN → HỆ THỐNG.",
                  "Học thiết bị: bấm Học, bấm Chọn để chọn tên, bấm Học để chốt; bật thiết bị và chờ số mẫu tăng; "
                  "tắt rồi bật lại và bấm Học để lấy thêm mẫu (nên lấy 5 mẫu); bấm Chọn để lưu.",
                  "Xóa kWh, bắt đầu kỳ mới: giữ Chọn 5 s. Xóa toàn bộ thiết bị đã học: giữ cả 2 nút 5 s.",
                  "Không cắm cùng lúc các tải có tổng dòng trên 10 A (ví dụ bàn ủi và ấm đun)."])
    table(doc, "D.1", "Các lệnh UART thường dùng (115200 baud)", ("Lệnh", "Tác dụng"), (4.5, 12.0),
          [("help, ver", "Danh sách lệnh; phiên bản firmware"),
           ("meas", "Khung đo mới nhất: V, I, P, Q, PF, f, dòng hài"),
           ("pzem on, pzem off, pzem", "Bật, tắt và đọc đồng hồ PZEM-004T (bật chỉ giữ tới lần khởi động lại)"),
           ("kwh, kwh dev", "Điện năng và tiền tổng; điện năng, số lần bật từng thiết bị"),
           ("kwh save, kwh reset", "Lưu ngay vào flash; xóa điện năng, sang kỳ mới"),
           ("nilm, nilm cls", "Tóm tắt tập học; số mẫu của từng thiết bị"),
           ("nilm clr", "Xóa toàn bộ tập học"),
           ("learn <tên>", "Học thiết bị ở sự kiện bật kế tiếp"),
           ("stat, stat stk", "Bộ đếm lỗi và thời gian xử lý; ngăn xếp còn trống của từng tác vụ"),
           ("cal", "Hệ số hiệu chuẩn đang dùng"),
           ("reset", "Khởi động lại vi điều khiển")])
    para_text(doc, "Gửi lệnh từ máy tính: py -3.11 -I python/nilm_uart.py -p COMx cmd \"<lệnh>\". Đặt giờ RTC theo giờ "
                   "máy tính: py -3.11 -I python/nilm_uart.py -p COMx time.")


def front_matter(doc):
    P = g.p
    P(doc, "NHẬN XÉT CỦA GIẢNG VIÊN HƯỚNG DẪN", style="Tieu de phan dau")
    for _ in range(12):
        P(doc, "." * 110, indent0=True, after=0)
    P(doc, "Điểm: ……………  (Bằng chữ: ……………………………)", indent0=True)
    P(doc, "Tp. Hồ Chí Minh, ngày …… tháng 12 năm 2026", align=WD_ALIGN_PARAGRAPH.RIGHT, italic=True, indent0=True,
      after=0)
    P(doc, "Giảng viên hướng dẫn", align=WD_ALIGN_PARAGRAPH.RIGHT, bold=True, indent0=True, after=0)
    P(doc, "(Ký và ghi rõ họ tên)", align=WD_ALIGN_PARAGRAPH.RIGHT, italic=True, indent0=True)

    P(doc, "LỜI CẢM ƠN", style="Tieu de phan dau")
    para_text(doc, "Nhóm xin chân thành cảm ơn PGS.TS Phan Văn Ca đã hướng dẫn, góp ý về quy trình thiết kế và các "
                   "ràng buộc kỹ thuật trong suốt quá trình thực hiện đồ án. Nhóm cũng cảm ơn Khoa Điện – Điện tử, "
                   "Trường Đại học Công nghệ Kỹ thuật TP. Hồ Chí Minh đã tạo điều kiện để nhóm học tập và thực hiện "
                   "đề tài.")
    todo(doc, "Nhóm sửa lời cảm ơn theo ý mình.")

    P(doc, "TÓM TẮT", style="Tieu de phan dau")
    for t in [
        "Đề tài thiết kế một thiết bị đặt ở đầu ổ cắm kéo dài, đo điện áp và dòng điện tại một điểm, tự nhận ra thiết "
        "bị nào vừa bật hoặc tắt, rồi cộng điện năng và tiền điện riêng cho từng thiết bị. Mọi xử lý chạy trên vi điều "
        "khiển STM32F103C8T6, không cần máy tính hay Wi-Fi.",
        "Mạch đo tự thiết kế dùng biến áp hạ áp cho kênh áp và biến dòng SCT-013-000 cho kênh dòng, lấy mẫu đồng thời "
        "2 kênh ở 3.200 Hz. Mỗi chu kỳ lưới 20 ms, firmware FreeRTOS tính Vrms, Irms, P, Q, hệ số công suất, tần số và "
        "dòng hài bậc 3, 5. Sự kiện bật/tắt được phát hiện bằng trung vị của các đoạn ổn định; thiết bị được nhận "
        "dạng bằng kNN trên vector (ΔP, ΔQ, Δh3). Người dùng học thiết bị mới bằng 2 nút và màn hình OLED, tối đa 6 "
        "thiết bị × 10 mẫu. Tiền điện tính theo biểu giá điện sinh hoạt 5 bậc kèm VAT 8 %.",
        "So với đồng hồ PZEM-004T, công suất P lệch −0,35 % (ấm đun 1,4 kW), −1,67 % (quạt) và −2,96 % (sạc laptop); "
        "điện năng tích lũy lệch −0,7 %. Trên dữ liệu thu của 5 thiết bị (128 sự kiện), thuật toán nhận đúng 128/128 "
        "sự kiện. Firmware dùng 61.244/61.440 B flash và 19.120/19.456 B RAM, phần xử lý mỗi khung 20 ms chiếm "
        "khoảng 2 % CPU."]:
        para_text(doc, t)
    todo(doc, "Thêm tỉ lệ nhận dạng đúng của phiên thử Mốc 2 trên mạch.")
    P(doc, "Từ khóa: NILM, STM32, kNN, đo điện năng, FreeRTOS.", italic=True, indent0=True)

    P(doc, "MỤC LỤC", style="Tieu de phan dau")
    g.add_field(P(doc, indent0=True), 'TOC \\o "1-2" \\h \\z \\u', "[Bấm Ctrl+A rồi F9 để tạo mục lục]")
    P(doc, "DANH MỤC HÌNH ẢNH", style="Tieu de phan dau")
    g.add_field(P(doc, indent0=True), 'TOC \\h \\z \\t "Chu thich hinh,1"', "[Bấm Ctrl+A rồi F9]")
    P(doc, "DANH MỤC BẢNG", style="Tieu de phan dau")
    g.add_field(P(doc, indent0=True), 'TOC \\h \\z \\t "Chu thich bang,1"', "[Bấm Ctrl+A rồi F9]")

    P(doc, "DANH MỤC TỪ VIẾT TẮT", style="Tieu de phan dau")
    t = doc.add_table(rows=1, cols=2, style="Table Grid")
    for c, txt in zip(t.rows[0].cells, ("Từ viết tắt", "Ý nghĩa")):
        g.set_font(c.paragraphs[0].add_run(txt).font, 12, bold=True)
    for a, b in ABBR:
        cells = t.add_row().cells
        cells[0].paragraphs[0].add_run(a)
        cells[1].paragraphs[0].add_run(b)
    for row in t.rows:
        row.cells[0].width, row.cells[1].width = Cm(3.0), Cm(13.5)
        for c in row.cells:
            c.paragraphs[0].paragraph_format.first_line_indent = Cm(0)
            c.paragraphs[0].paragraph_format.space_after = Pt(0)

    P(doc, "BẢNG PHÂN CÔNG CÔNG VIỆC", style="Tieu de phan dau")
    t = doc.add_table(rows=1, cols=4, style="Table Grid")
    for c, txt in zip(t.rows[0].cells, ("Thành viên", "MSSV", "Công việc phụ trách", "Mức độ hoàn thành")):
        g.set_font(c.paragraphs[0].add_run(txt).font, 12, bold=True)
    for n, m in g.COVER["sv"]:
        cells = t.add_row().cells
        for c, txt in zip(cells, (n, m, "[…]", "[…%]")):
            c.paragraphs[0].add_run(txt)
    for row in t.rows:
        for c in row.cells:
            c.paragraphs[0].paragraph_format.first_line_indent = Cm(0)
            c.paragraphs[0].paragraph_format.space_after = Pt(0)


def main():
    lab, cite = number_labels()
    doc = Document()
    g.setup_styles(doc)
    s0 = doc.sections[0]
    s0.page_width, s0.page_height = Cm(21.0), Cm(29.7)
    for k, v in g.MARGIN_CM.items():
        setattr(s0, f"{k}_margin", Cm(v))
    s0.header_distance = s0.footer_distance = Cm(1.25)

    g.cover(doc)
    doc.add_section(WD_SECTION.NEW_PAGE)
    front_matter(doc)
    doc.add_section(WD_SECTION.NEW_PAGE)
    body(doc, lab, cite)
    references(doc, cite)
    appendices(doc)

    s_cover, s_front, s_body = doc.sections
    g.sect_extra(s_cover, borders=True)
    g.sect_extra(s_front, pgnum_fmt="lowerRoman", start=1)
    g.sect_extra(s_body, pgnum_fmt="decimal", start=1)
    g.header_footer(s_front, with_header=False)
    g.header_footer(s_body, with_header=True)
    for par in doc.paragraphs:
        if par.text in ("NHẬN XÉT CỦA GIẢNG VIÊN HƯỚNG DẪN", f"CHƯƠNG 1. {CHAPTERS[0][0]}"):
            par.paragraph_format.page_break_before = False

    st_el = doc.settings.element
    zoom = st_el.find(qn("w:zoom"))
    if zoom is not None and zoom.get(qn("w:percent")) is None:
        zoom.set(qn("w:percent"), "100")
    upd = OxmlElement("w:updateFields")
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
    # tự kiểm: mảnh OMML bị bọc nhầm thành chữ sẽ hiện "<m:…" ngay trong công thức
    mt = "{http://schemas.openxmlformats.org/officeDocument/2006/math}t"
    hong = [par.text.strip() for par in doc.paragraphs
            if any("<m:" in (t.text or "") for t in par._p.iter(mt))]
    if hong:
        raise SystemExit("công thức bị lỗi (chưa ghi file): " + ", ".join(hong))
    doc.save(OUT)
    sys.stdout.reconfigure(encoding="utf-8")
    print("Đã ghi", OUT)
    print("Tài liệu tham khảo:", ", ".join(f"[{n}] {k}" for k, n in sorted(cite.items(), key=lambda kv: kv[1])))


if __name__ == "__main__":
    main()
