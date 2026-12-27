"""Lưu đồ gọn cho báo cáo rút gọn (Hình 3.8–3.12), dùng lớp Flow của ve_luu_do.py.

Logic giữ đúng các lưu đồ đầy đủ trong ve_luu_do.py (firmware v1.2), chỉ gộp bớt nút cho vừa nửa trang:
- chương trình chính: gộp khởi tạo ngoại vi, bỏ dòng khởi động gửi qua UART;
- phát hiện sự kiện: gộp 2 điều kiện kết thúc QUÁ ĐỘ (ổn định 1 s hoặc đã 5 s) vào 1 hình thoi;
- nhận dạng: thêm nhánh học (nilm_core.c core_on: đang chờ mẫu học thì thêm mẫu thay vì phân loại);
- điện năng: gộp phép co mức (S > P) vào 1 khối, gộp kiểm 1 s với đọc RTC;
- xử lý nút: như lưu đồ T_UI đầy đủ, xếp sát lại.

Chạy:  py -3.11 -I ve_luu_do_gon.py [thư_mục_ra]      (cùng thư mục với ve_luu_do.py)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ve_luu_do as V          # noqa: E402

V.FS = 8.0


class Flow(V.Flow):
    """Như ve_luu_do.Flow, nhưng chữ Đúng/Sai trên cạnh đi xuống đặt sát đỉnh hình thoi (khoảng cách nút nhỏ)."""

    def _lab(self, pts, word, side, arrow=True):
        x0, y0 = pts[0]
        x1, y1 = pts[1]
        if abs(x1 - x0) < 1e-6:
            pos = (x0 + 0.06, y0 - 0.12 if y1 < y0 else y0 + 0.03)
            self.line(pts, arrow=arrow, label=word, lpos=pos)
        else:
            pos = (x0 + (0.05 if x1 > x0 else -0.05), y0 + 0.03)
            self.line(pts, arrow=arrow, label=word, lpos=pos, ha="left" if x1 > x0 else "right")


def to_conn(f, key, side, cx, word, t):
    """Đường từ hình thoi ra vòng tròn nối (chữ cái t), chữ Đúng/Sai trên vòng."""
    q = f.p(key, side)
    f.line([q, (cx + (0.13 if side == "l" else -0.13), q[1])])
    f.conn(cx, q[1], t)
    f.ax.text(cx, q[1] + 0.16, word, fontsize=V.FS - 0.5, ha="center", va="bottom", style="italic")


def hinh_chinh():
    """Chương trình chính (main.c, app_main.c)."""
    f = Flow(5.4, 3.95)
    X = 2.2
    f.node("s", "term", X, 3.7, "Bắt đầu: cấp nguồn hoặc reset", w=2.8, h=0.38)
    f.node("p1", "proc", X, 3.1, "Khởi tạo xung nhịp 72 MHz, GPIO, DMA, ADC1, ADC2,\n"
           "TIM3, I2C1, USART1, USART3, RTC và watchdog", w=4.1, h=0.5)
    f.node("p2", "proc", X, 2.48, "Đọc flash: hệ số hiệu chuẩn (trang 60/61),\ntập học (62), nhật ký kWh (63)",
           w=3.6, h=0.5)
    f.node("d1", "dec", X, 1.85, "Đúng CRC?", w=1.7, h=0.52)
    f.node("df", "proc", 4.45, 1.85, "Phần hỏng dùng\ngiá trị mặc định", w=1.55, h=0.5)
    JY = 1.36
    f.node("p4", "proc", X, 0.97, "Tính μ, σ, ngưỡng loại bỏ của kNN; tạo 3 hàng\nđợi, 1 mutex và 7 tác vụ (Bảng 3.4)",
           w=4.0, h=0.5)
    f.node("e", "term", X, 0.33, "Chạy bộ lập lịch FreeRTOS", w=2.8, h=0.38)
    for a, b in (("s", "p1"), ("p1", "p2"), ("p2", "d1"), ("p4", "e")):
        f.line([f.p(a, "b"), f.p(b, "t")])
    f.yes([f.p("d1", "b"), f.p("p4", "t")])
    f.no([f.p("d1", "r"), f.p("df", "l")])
    b = f.p("df", "b")
    f.line([b, (b[0], JY), (X, JY)])
    f.save("g3_5_chuong_trinh_chinh.png")


def hinh_phat_hien():
    """Phát hiện sự kiện (nilm_det.c)."""
    f = Flow(6.62, 4.85)
    X, R, BX = 1.75, 4.9, 3.4
    f.node("s", "term", X, 4.6, "Bắt đầu: có mẫu mới (P, Q, h3)\n10 mẫu/s", w=2.7, h=0.45)
    f.node("d1", "dec", X, 3.95, "Đang ở\nQUÁ ĐỘ?", w=1.6, h=0.6)
    f.node("q1", "proc", X, 3.3, "Thêm mẫu vào vòng 10 mẫu;\nghi bước nhảy lớn nhất", w=2.7, h=0.45)
    f.node("d3", "dec", X, 2.55, "Đủ 10 mẫu và max − min\ncủa P ≤ 10 W, hoặc\nQUÁ ĐỘ đã ≥ 5 s?", w=2.9, h=0.85)
    f.node("q2", "proc", X, 1.7, "ΔP, ΔQ, Δh3 = trung vị sau −\ntrung vị trước; về ỔN ĐỊNH", w=2.8, h=0.48)
    f.node("d5", "dec", X, 0.98, "|ΔP| ≥ 20 W hoặc\n|Δh3| ≥ 25 mA?", w=2.4, h=0.66)
    f.node("o", "io", X, 0.3, "Xuất sự kiện BẬT/TẮT", w=2.3, h=0.4)
    f.node("d2", "dec", R, 3.2, "Đủ 10 mẫu và mẫu lệch\ntrung vị > 15 W (P)\nhoặc > 20 mA (h3)?", w=2.75, h=0.92)
    f.node("s1", "proc", R, 2.25, "Mức trước = trung vị;\nxóa vòng; vào QUÁ ĐỘ", w=2.3, h=0.48)
    f.node("s2", "proc", R, 1.5, "Thêm mẫu vào vòng 10 mẫu", w=2.3, h=0.4)
    f.node("e", "term", R, 0.3, "Kết thúc", w=1.4, h=0.38)
    f.line([f.p("s", "b"), f.p("d1", "t")])
    f.yes([f.p("d1", "b"), f.p("q1", "t")])
    f.no([f.p("d1", "r"), (R, 3.95), f.p("d2", "t")])
    f.line([f.p("q1", "b"), f.p("d3", "t")])
    f.yes([f.p("d3", "b"), f.p("q2", "t")])
    r3 = f.p("d3", "r")
    f.no([r3, (BX, r3[1]), (BX, 0.3)], arrow=False)
    f.line([f.p("q2", "b"), f.p("d5", "t")])
    f.yes([f.p("d5", "b"), f.p("o", "t")])
    r5 = f.p("d5", "r")
    f.no([r5, (BX, r5[1])], arrow=False)
    f.dot(BX, r5[1])
    f.line([f.p("o", "r"), f.p("e", "l")])
    f.dot(BX, 0.3)
    f.yes([f.p("d2", "b"), f.p("s1", "t")])
    f.line([f.p("s1", "b"), f.p("s2", "t")])
    r2 = f.p("d2", "r")
    f.no([r2, (6.4, r2[1]), (6.4, 1.5), f.p("s2", "r")])
    f.line([f.p("s2", "b"), f.p("e", "t")])
    f.save("g3_6_phat_hien_su_kien.png")


def hinh_nhan_dang():
    """Nhận dạng một sự kiện, gồm nhánh học (nilm_core.c, nilm_knn.c)."""
    f = Flow(6.75, 5.65)
    A, C, B = 1.75, 3.5, 5.3
    f.node("s", "term", C, 5.4, "Bắt đầu: có sự kiện, x = (|ΔP|, |ΔQ|, |Δh3|)", w=3.9, h=0.4)
    f.node("d0", "dec", C, 4.8, "Sự kiện BẬT?", w=1.7, h=0.5)
    f.node("dl", "dec", A, 4.1, "Đang chờ\nmẫu học?", w=1.6, h=0.6)
    f.node("lb", "proc", C, 3.35, "Thêm x vào tập học\n(tên đang học),\ntính lại kNN", w=1.55, h=0.62)
    f.node("a1", "proc", A, 3.35, "kNN (k = 3) trên\nz = (x − μ)/σ → lớp c", w=1.85, h=0.48)
    f.node("a2", "dec", A, 2.6, "Mẫu gần nhất trong\nngưỡng loại bỏ?", w=2.1, h=0.66)
    f.node("a4", "dec", A, 1.8, "c là nguồn xung\nđang chạy?", w=1.9, h=0.62)
    f.node("a5", "proc", A, 1.1, "Thêm c vào danh sách\nđang chạy; báo c BẬT", w=2.0, h=0.48)
    f.node("b1", "dec", B, 4.1, "Có thiết bị\nđang chạy?", w=1.7, h=0.6)
    f.node("b2", "proc", B, 3.35, "Chọn thiết bị r đang\nchạy gần x nhất", w=1.85, h=0.48)
    f.node("b3", "dec", B, 2.6, "r là nguồn xung và\nh3 còn lại vẫn cao?", w=1.95, h=0.7)
    f.node("b4", "dec", B, 1.8, "r là nguồn xung hoặc\nkhoảng cách ≤ ngưỡng?", w=2.05, h=0.66)
    f.node("b5", "proc", B, 1.1, "Xóa r khỏi danh sách\nđang chạy; báo r TẮT", w=1.9, h=0.48)
    f.node("u", "proc", A, 0.22, "Không xác định: điện\nnăng vào phần \"Khác\"", w=1.9, h=0.42)
    f.node("g", "proc", B, 0.22, "Gộp vào mức nguồn\nxung, không báo", w=1.75, h=0.42)
    f.node("e", "term", C, 0.22, "Kết thúc", w=1.05, h=0.36)

    f.line([f.p("s", "b"), f.p("d0", "t")])
    l0 = f.p("d0", "l")
    f.yes([l0, (A, l0[1]), f.p("dl", "t")], side="l")
    r0 = f.p("d0", "r")
    f.no([r0, (B, r0[1]), f.p("b1", "t")])
    rl = f.p("dl", "r")
    f.yes([rl, (C, rl[1]), f.p("lb", "t")])
    f.no([f.p("dl", "b"), f.p("a1", "t")])
    f.line([f.p("a1", "b"), f.p("a2", "t")])
    f.yes([f.p("a2", "b"), f.p("a4", "t")])
    f.no([f.p("a4", "b"), f.p("a5", "t")])
    lbb = f.p("lb", "b")
    f.line([lbb, (C, 1.1), f.p("a5", "r")])
    f.yes([f.p("b1", "b"), f.p("b2", "t")])
    f.line([f.p("b2", "b"), f.p("b3", "t")])
    f.no([f.p("b3", "b"), f.p("b4", "t")])
    f.yes([f.p("b4", "b"), f.p("b5", "t")])
    to_conn(f, "a2", "l", 0.25, "Sai", "U")
    to_conn(f, "a4", "l", 0.25, "Đúng", "G")
    to_conn(f, "b1", "r", 6.55, "Sai", "U")
    to_conn(f, "b3", "r", 6.55, "Đúng", "G")
    to_conn(f, "b4", "r", 6.55, "Sai", "U")
    f.conn(0.25, 0.22, "U")
    f.line([(0.38, 0.22), f.p("u", "l")])
    f.conn(6.55, 0.22, "G")
    f.line([(6.42, 0.22), f.p("g", "r")])
    BY = 0.66
    f.line([f.p("a5", "b"), (A, BY), (B, BY), f.p("b5", "b")], arrow=False)
    f.dot(C, BY)
    f.line([(C, BY), f.p("e", "t")])
    f.line([f.p("u", "r"), f.p("e", "l")])
    f.line([f.p("g", "l"), f.p("e", "r")])
    f.ax.set_ylim(-0.05, 5.65)
    f.fig.set_size_inches(6.75, 5.7)
    f.save("g3_7_nhan_dang.png")


def hinh_dien_nang():
    """Cộng điện năng mỗi khung, sang ngày/tháng (nilm_energy.c, svc_energy.c)."""
    f = Flow(5.25, 4.3)
    X, BX = 2.4, 5.05
    f.node("s", "term", X, 4.05, "Bắt đầu: có khung đo 20 ms", w=2.8, h=0.38)
    f.node("p1", "proc", X, 3.42, "$P$ = công suất khung ($P$ = 0 nếu khung lỗi hoặc $P$ < 0);\n"
           "$\\Delta t$ = thời gian từ khung trước (≤ 2 s);  "
           "$E_{\\mathrm{tổng}}$, $E_{\\mathrm{ngày}}$ += $P\\Delta t$", w=4.6, h=0.56)
    f.node("p2", "proc", X, 2.62, "$S$ = tổng $P_i$ của các thiết bị đang chạy; $P^{\\prime}_{i}$ = $P_i$ nếu $S$ ≤ $P$,\n"
           "ngược lại $P^{\\prime}_{i}$ = $P_i \\cdot P / S$;   $E_i$ += $P^{\\prime}_{i}\\Delta t$", w=4.6, h=0.56)
    f.node("d", "dec", X, 1.8, "Đã qua 1 s và RTC báo\nsang ngày hoặc tháng?", w=2.9, h=0.72)
    f.node("p3", "proc", X, 0.95, "Sang tháng: xóa $E_{\\mathrm{tổng}}$, $E_{\\mathrm{ngày}}$, $E_i$ (kỳ mới); "
           "sang ngày:\nxóa $E_{\\mathrm{ngày}}$. Xin T_Storage ghi kWh vào flash", w=4.4, h=0.56)
    f.node("e", "term", X, 0.3, "Kết thúc", w=1.4, h=0.36)
    for a, b in (("s", "p1"), ("p1", "p2"), ("p2", "d"), ("p3", "e")):
        f.line([f.p(a, "b"), f.p(b, "t")])
    f.yes([f.p("d", "b"), f.p("p3", "t")])
    r = f.p("d", "r")
    f.no([r, (BX, r[1]), (BX, 0.3), f.p("e", "r")])
    f.save("g3_8_dien_nang.png")


def hinh_nut():
    """Xử lý nút trong tác vụ T_UI (ui_btn.c, svc_ui.c)."""
    f = Flow(6.5, 5.6)
    X, R, VX = 1.9, 4.8, 6.33
    f.node("s", "term", X, 5.33, "Bắt đầu: T_UI thức (200 ms;\n50 ms khi đang đè nút)", w=2.9, h=0.45)
    f.node("p1", "proc", X, 4.73, "Đọc 2 nút và cờ ngắt\n(chống dội 20 ms)", w=2.5, h=0.45)
    f.node("d1", "dec", X, 4.05, "Đang đè\ncả 2 nút?", w=1.7, h=0.62)
    f.node("b1", "dec", R, 4.05, "Đủ 5 s và OLED đã\nhiện đếm ngược?", w=2.5, h=0.7)
    f.node("b2", "proc", R, 3.27, "Xóa tập học, lưu trang 62;\nbáo \"DA XOA HOC\"", w=2.5, h=0.45)
    f.node("d2", "dec", X, 3.07, "Đè Chọn một\nmình ≥ 1 s?", w=1.9, h=0.65)
    f.node("k1", "dec", R, 2.42, "Đủ 5 s và OLED đã\nhiện đếm ngược?", w=2.5, h=0.7)
    f.node("k2", "proc", R, 1.64, "Xóa kWh, bắt đầu kỳ mới;\nbáo \"DA XOA kWh\"", w=2.5, h=0.45)
    f.node("d3", "dec", X, 2.1, "Vừa nhả 1 nút,\nđè < 1 s?", w=1.9, h=0.65)
    f.node("q", "proc", X, 1.2, "Bấm nhanh Chọn: trang kế, tên kế\nhoặc xong học. Bấm nhanh Học:\n"
           "vào học, chốt tên hoặc thêm mẫu", w=3.1, h=0.62)
    JQ = 0.75
    f.node("dr", "proc", X, 0.42, "Vẽ trang hiện tại lên OLED (kèm\n\"GIU n s: XOA ...\" khi đang giữ)",
           w=3.1, h=0.48)
    f.node("e", "term", R, 0.42, "Kết thúc nhịp", w=1.5, h=0.38)
    f.line([f.p("s", "b"), f.p("p1", "t")])
    f.line([f.p("p1", "b"), f.p("d1", "t")])
    f.yes([f.p("d1", "r"), f.p("b1", "l")])
    f.yes([f.p("b1", "b"), f.p("b2", "t")])
    f.no([f.p("d1", "b"), f.p("d2", "t")])
    r2 = f.p("d2", "r")
    f.yes([r2, (3.3, r2[1]), (3.3, 2.42), f.p("k1", "l")])
    f.yes([f.p("k1", "b"), f.p("k2", "t")])
    f.no([f.p("d2", "b"), f.p("d3", "t")])
    f.yes([f.p("d3", "b"), f.p("q", "t")])
    f.line([f.p("q", "b"), f.p("dr", "t")])
    l3 = f.p("d3", "l")
    f.no([l3, (0.12, l3[1]), (0.12, JQ), (X, JQ)])
    rb = f.p("b1", "r")
    f.no([rb, (VX, rb[1]), (VX, JQ), (X, JQ)])
    for k in ("b2", "k2"):
        q = f.p(k, "r")
        f.line([q, (VX, q[1])], arrow=False)
        f.dot(VX, q[1])
    rk = f.p("k1", "r")
    f.no([rk, (VX, rk[1])], arrow=False)
    f.dot(VX, rk[1])
    f.line([f.p("dr", "r"), f.p("e", "l")])
    f.save("g3_9_xu_ly_nut.png")


def main():
    for fn in (hinh_chinh, hinh_phat_hien, hinh_nhan_dang, hinh_dien_nang, hinh_nut):
        fn()


if __name__ == "__main__":
    main()
