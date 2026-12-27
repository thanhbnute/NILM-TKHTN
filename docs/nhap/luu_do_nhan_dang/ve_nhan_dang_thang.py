"""Bản nháp: lưu đồ nhận dạng (thay g3_7_nhan_dang.png) vẽ thẳng từ trên xuống, không dùng vòng tròn nối U, G.

Logic và chữ trong khối giữ đúng hinh_nhan_dang() của ve_luu_do_gon.py (khớp nilm_core.c core_on/core_off),
chỉ đổi cách xếp và đường nối:
- nhánh học đi bên trái nhánh BẬT, các lối ra "Không xác định" của cả hai nhánh gom vào MỘT khối ở giữa;
- "Gộp vào mức nguồn xung" vẽ 2 khối (mỗi nhánh một khối), vì gom về một khối thì bắt buộc có đường cắt nhau.

Chạy:  py -3.11 -I ve_nhan_dang_thang.py      (PNG 200 dpi ghi cạnh file này)
"""
import os
import sys

SRC = r"E:\TK-HTN\Project-TKHTN\docs\bao_cao\ban_20trang"
sys.path.insert(0, SRC)
import ve_luu_do as V           # noqa: E402
import ve_luu_do_gon as G       # noqa: E402  (đặt V.FS = 8.0, lớp Flow có chữ Đúng/Sai sát đỉnh)

V.OUT = os.path.dirname(os.path.abspath(__file__))


def hinh_nhan_dang_thang(name="g3_7_nhan_dang_thang.png"):
    W, H = 6.75, 7.95
    f = G.Flow(W, H)
    A, B = 2.05, 5.1               # cột nhánh BẬT, nhánh TẮT
    C = (A + B) / 2                # cột Bắt đầu
    XL = 0.7                       # cột khối học
    XU = 3.85                      # đường gom "Không xác định", khối U và Kết thúc
    XGA = 3.15                     # khối Gộp của nhánh BẬT

    def Y(t):                      # t: khoảng cách từ mép trên (inch)
        return H - t

    f.node("s", "term", C, Y(0.25), "Bắt đầu: có sự kiện, x = (|ΔP|, |ΔQ|, |Δh3|)", w=2.4, h=0.38)
    f.node("d0", "dec", C, Y(0.93), "Sự kiện BẬT?", w=1.6, h=0.48)
    # nhánh BẬT
    f.node("dl", "dec", A, Y(1.71), "Đang chờ\nmẫu học?", w=1.1, h=0.66)
    f.node("lb", "proc", XL, Y(2.625), "Thêm x vào tập học\n(tên đang học),\ntính lại kNN", w=1.19, h=0.55)
    f.node("a1", "proc", A, Y(2.625), "kNN (k = 3) trên\nz = (x − μ)/σ → lớp c", w=1.24, h=0.42)
    f.node("a2", "dec", A, Y(3.675), "Mẫu gần nhất trong\nngưỡng loại bỏ?", w=1.9, h=0.68)
    f.node("a4", "dec", A, Y(4.925), "c là nguồn xung\nđang chạy?", w=1.58, h=0.68)
    f.node("a5", "proc", A, Y(5.975), "Thêm c vào danh\nsách đang chạy;\nbáo c BẬT", w=1.07, h=0.55)
    f.node("ga", "proc", XGA, Y(6.825), "Gộp vào mức\nnguồn xung,\nkhông báo", w=0.9, h=0.55)
    # nhánh TẮT
    f.node("b1", "dec", B, Y(1.71), "Có thiết bị\nđang chạy?", w=1.18, h=0.68)
    f.node("b2", "proc", B, Y(2.625), "Chọn thiết bị r đang\nchạy gần x nhất", w=1.18, h=0.42)
    f.node("b3", "dec", B, Y(3.675), "r là nguồn xung\nvà h3 còn lại\nvẫn cao?", w=1.52, h=0.95)
    f.node("b4", "dec", B, Y(4.925), "r là nguồn xung\nhoặc khoảng cách\n≤ ngưỡng?", w=1.79, h=0.95)
    f.node("b5", "proc", B, Y(5.975), "Xóa r khỏi danh\nsách đang chạy;\nbáo r TẮT", w=1.03, h=0.55)
    XGB = f.p("b3", "r")[0] + 0.32
    f.node("gb", "proc", XGB, Y(6.825), "Gộp vào mức\nnguồn xung,\nkhông báo", w=0.9, h=0.55)
    # chung
    f.node("u", "proc", XU, Y(5.975), "Không xác định:\nđiện năng vào\nphần \"Khác\"", w=1.02, h=0.55)
    f.node("e", "term", XU, Y(7.7), "Kết thúc", w=1.05, h=0.36)

    f.line([f.p("s", "b"), f.p("d0", "t")])
    l0 = f.p("d0", "l")
    f.yes([l0, (A, l0[1]), f.p("dl", "t")], side="l")
    r0 = f.p("d0", "r")
    f.no([r0, (B, r0[1]), f.p("b1", "t")])

    # nhánh BẬT
    ll = f.p("dl", "l")
    f.yes([ll, (XL, ll[1]), f.p("lb", "t")])
    f.no([f.p("dl", "b"), f.p("a1", "t")])
    yb5 = f.p("a5", "l")
    f.line([f.p("lb", "b"), (XL, yb5[1]), yb5])
    f.line([f.p("a1", "b"), f.p("a2", "t")])
    f.yes([f.p("a2", "b"), f.p("a4", "t")])
    r2 = f.p("a2", "r")
    f.no([r2, (XU, r2[1])], arrow=False)
    f.dot(XU, r2[1])
    f.no([f.p("a4", "b"), f.p("a5", "t")])
    r4 = f.p("a4", "r")
    f.yes([r4, (XGA, r4[1]), f.p("ga", "t")])

    # nhánh TẮT
    f.yes([f.p("b1", "b"), f.p("b2", "t")])
    l1 = f.p("b1", "l")
    f.no([l1, (XU, l1[1]), f.p("u", "t")])
    f.line([f.p("b2", "b"), f.p("b3", "t")])
    f.no([f.p("b3", "b"), f.p("b4", "t")])
    r3 = f.p("b3", "r")
    f.yes([r3, (XGB, r3[1]), f.p("gb", "t")])
    f.yes([f.p("b4", "b"), f.p("b5", "t")])
    l4 = f.p("b4", "l")
    f.no([l4, (XU, l4[1])], arrow=False)
    f.dot(XU, l4[1])

    # gom về Kết thúc
    BY = Y(7.3)
    f.line([f.p("a5", "b"), (A, BY), (XGB, BY), f.p("gb", "b")], arrow=False)
    for k, x in (("ga", XGA), ("b5", B)):
        f.line([f.p(k, "b"), (x, BY)], arrow=False)
        f.dot(x, BY)
    f.line([f.p("u", "b"), f.p("e", "t")])
    f.dot(XU, BY)
    f.save(name)


if __name__ == "__main__":
    hinh_nhan_dang_thang()
