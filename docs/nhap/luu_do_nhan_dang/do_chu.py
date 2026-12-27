import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "Arial"
fig = plt.figure(figsize=(6, 6), dpi=200)
r = fig.canvas.get_renderer()
T = {
 "s": "Bắt đầu: có sự kiện, x = (|ΔP|, |ΔQ|, |Δh3|)",
 "d0": "Sự kiện BẬT?",
 "dl": "Đang chờ\nmẫu học?",
 "lb3": "Thêm x vào tập học\n(tên đang học),\ntính lại kNN",
 "lb4": "Thêm x vào\ntập học (tên\nđang học),\ntính lại kNN",
 "a1": "kNN (k = 3) trên\nz = (x − μ)/σ → lớp c",
 "a2": "Mẫu gần nhất trong\nngưỡng loại bỏ?",
 "a2_3": "Mẫu gần nhất\ntrong ngưỡng\nloại bỏ?",
 "a4": "c là nguồn xung\nđang chạy?",
 "a5": "Thêm c vào danh sách\nđang chạy; báo c BẬT",
 "a5_3": "Thêm c vào danh\nsách đang chạy;\nbáo c BẬT",
 "b1": "Có thiết bị\nđang chạy?",
 "b2": "Chọn thiết bị r đang\nchạy gần x nhất",
 "b2_3": "Chọn thiết bị r\nđang chạy\ngần x nhất",
 "b3": "r là nguồn xung và\nh3 còn lại vẫn cao?",
 "b3_3": "r là nguồn xung\nvà h3 còn lại\nvẫn cao?",
 "b4": "r là nguồn xung hoặc\nkhoảng cách ≤ ngưỡng?",
 "b4_3": "r là nguồn xung\nhoặc khoảng cách\n≤ ngưỡng?",
 "b5": "Xóa r khỏi danh sách\nđang chạy; báo r TẮT",
 "b5_3": "Xóa r khỏi danh\nsách đang chạy;\nbáo r TẮT",
 "u": "Không xác định: điện\nnăng vào phần \"Khác\"",
 "u_3": "Không xác định:\nđiện năng vào\nphần \"Khác\"",
 "g": "Gộp vào mức nguồn\nxung, không báo",
 "g_3": "Gộp vào mức\nnguồn xung,\nkhông báo",
}
for k, s in T.items():
    t = fig.text(0.1, 0.5, s, fontsize=8.0, linespacing=1.25)
    bb = t.get_window_extent(r)
    print(f"{k:6s} w={bb.width/200:.2f} h={bb.height/200:.2f}")
    t.remove()
