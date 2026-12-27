"""Dữ liệu kế hoạch dùng chung cho Bảng KH.3 (dung_bao_cao.py) và Hình KH.1 (ve_gantt.py).

Ngày là ngày của tháng 12/2026, dạng (bắt đầu, kết thúc) với kết thúc KHÔNG tính (bar từ đầu ngày bắt đầu tới đầu
ngày kết thúc); nửa ngày ghi .5. kh = kế hoạch, tt = thực tế (sau 24/12 là dự kiến).
Mốc lấy theo tài liệu dự án: bắt đầu 2/12, BOM 4/12, Mốc 1 8/12, sửa tay KiCad từ 10/12, mạch chạy 220 V và hiệu
chuẩn PZEM 14/12, dữ liệu 14/12, kWh 15–16/12, nút 15–18/12, đo lại Mốc 1 18/12; phần còn lại là ước lượng.
"""

NHOM = {
    "1": "Phân tích và thiết kế hệ thống",
    "1.1": "Phân tích yêu cầu",
    "1.2": "Chọn giải pháp, lập kế hoạch",
    "2": "Phần cứng",
    "2.1": "Mô hình vòng 1",
    "2.2": "Mạch in",
    "2.3": "Hiệu chuẩn",
    "3": "Firmware",
    "3.1": "Lấy mẫu tín hiệu",
    "3.2": "Firmware v1",
    "3.3": "Tính năng v1.1, v1.2",
    "4": "Thuật toán nhận dạng",
    "4.1": "Mô hình Python",
    "4.2": "Chuyển sang C",
    "5": "Kiểm thử và hoàn thiện",
    "5.1": "Kiểm thử hệ thống",
    "5.2": "Hoàn thiện sản phẩm",
}

# id, tên ngắn (Gantt), công việc, cần làm gì, checkpoint, người làm, việc trước, kh, tt, ghi chú trễ
VIEC = [
    ("1.1.1", "Yêu cầu, thông số", "Lập danh sách yêu cầu",
     "Liệt kê nhu cầu người dùng, ràng buộc RB1–RB4; chốt thông số NFR1–NFR11",
     "Bảng 1.1 được duyệt", "Cả nhóm", [], (2, 3), (2, 3), ""),
    ("1.1.2", "Chức năng, sơ đồ khối", "Phân tích chức năng",
     "Định nghĩa FR1–FR9; chia khối, xác định vào/ra từng khối",
     "Bảng 3.1, Hình 3.1, Bảng 3.2", "Cả nhóm", ["1.1.1"], (3, 4), (3, 4), ""),
    ("1.2.1", "Chọn giải pháp, thiết bị", "Chọn giải pháp và thiết bị",
     "Ma trận quyết định cho phương án đo và vi điều khiển; chốt phương án chính và phương án dự phòng PZEM",
     "Chốt phương án chính và dự phòng", "Cả nhóm", ["1.1.2"], (4, 5), (4, 5), ""),
    ("1.2.2", "BOM, đặt hàng", "Lập BOM, đặt hàng",
     "Lập BOM_NILM.xlsx (giá tra 4/12), mua cả PZEM và 2 tấm phíp",
     "Đơn hàng đã đặt", "TV1", ["1.2.1"], (5, 6), (5, 6), ""),
    ("1.2.3", "Kế hoạch, quy ước", "Lập kế hoạch và quy ước",
     "Chia 3 vòng xoắn ốc, phân công, mốc go/no-go; viết quy ước làm việc (Bảng KH.2)",
     "Kế hoạch được cả nhóm thống nhất", "TV3", ["1.2.1"], (5, 6), (5, 6), ""),

    ("2.1.1", "Mô phỏng mạch tương tự", "Mô phỏng phần tương tự",
     "Mô phỏng kênh áp, kênh dòng, khối nguồn bằng ngspice và Proteus",
     "16/16 phép thử mô phỏng đạt", "TV1", ["1.2.1"], (5, 6), (5, 6), ""),
    ("2.1.2", "Hộp biến áp, breadboard", "Mạch đo trên breadboard",
     "Biến áp, cầu chì trong hộp nhựa, chỉ đưa 9 VAC ra ngoài; kênh áp, kênh dòng, 2 điểm offset",
     "Tín hiệu ADC nằm trong 0–3,3 V", "TV1", ["1.2.2", "2.1.1"], (6, 8), (6, 8), ""),
    ("2.3.1", "Hiệu chuẩn, Mốc 1", "Hiệu chuẩn trên breadboard",
     "Tính hệ số điện áp, dòng điện, bù pha so với PZEM trên 3 loại tải",
     "Mốc 1: P lệch ≤ 5 %", "TV1 + TV3", ["2.1.2", "3.1.2", "4.1.1"], (8, 9), (8, 9), ""),
    ("2.2.1", "Vẽ mạch KiCad", "Vẽ nguyên lý và mạch in",
     "Vẽ trên KiCad, đi dây 1 lớp, vùng 220 V cách phần hạ áp ≥ 6 mm",
     "ERC, DRC không lỗi", "TV1", ["2.3.1"], (9, 11), (9, 11), ""),
    ("2.2.2", "Làm mạch in, hàn", "Làm mạch in",
     "Ủi, ăn mòn, khoan, hàn; thử khối nguồn trước các khối khác",
     "Nguồn 5 V ổn định", "TV1", ["2.2.1"], (11, 12), (11, 13), "trễ 1 ngày: sửa lỗ chân linh kiện"),
    ("2.2.3", "Cấp 220 V lần đầu", "Cấp điện 220 V",
     "Kiểm cách ly bằng đồng hồ vạn năng, cấp điện khi có đủ 2 người",
     "Mạch chạy, không sự cố", "TV1 + TV2", ["2.2.2"], (12, 13), (13, 14), "trễ theo 2.2.2"),
    ("2.3.2", "Hiệu chuẩn mạch thật", "Hiệu chuẩn trên mạch in",
     "Hiệu chuẩn lại 3 hệ số và bù pha với PZEM, lưu vào flash",
     "Hệ số lưu flash, P lệch ≤ 5 %", "TV1 + TV3", ["2.2.3", "3.2.2"], (14, 14.5), (14, 14.5), ""),

    ("3.1.1", "Cấu hình CubeMX", "Cấu hình ngoại vi",
     "CubeMX: TIM3 3.200 Hz, 2 ADC đồng thời, DMA vòng, UART, I2C, RTC",
     "Biên dịch sạch", "TV2", ["1.2.1"], (5, 6), (5, 6), ""),
    ("3.1.2", "Chụp mẫu, tính V, I, P", "Chụp mẫu và tính toán",
     "Chụp mẫu gửi qua UART; tính V, I, P mỗi chu kỳ trên vi điều khiển",
     "Khớp với Python trên cùng mẫu", "TV2", ["3.1.1"], (6, 8), (6, 8), ""),
    ("3.2.1", "FreeRTOS, MeasFrame, DSP", "Khung firmware v1",
     "Các tác vụ FreeRTOS, khung đo MeasFrame, tính toán dấu phẩy cố định",
     "Chạy 7 tác vụ, không mất khung", "TV2", ["2.3.1"], (9, 12), (9, 12), ""),
    ("3.2.2", "OLED, nút, flash, PZEM", "Ngoại vi và lưu trữ",
     "Driver OLED, nút, lưu flash, RTC, Modbus-RTU cho PZEM",
     "Chạy trên mạch 220 V", "TV2", ["3.2.1"], (12, 14), (12, 14), ""),
    ("3.3.1", "Điện năng, tiền điện", "Điện năng và tiền điện",
     "Cộng kWh từng thiết bị, tiền điện 5 bậc + VAT, lưu nhật ký flash",
     "Điện năng lệch ≤ 2 % so với PZEM", "TV2 + TV3", ["3.2.2"], (15, 16), (15, 16), ""),
    ("3.3.2", "Học, xóa bằng nút", "Học và xóa bằng nút",
     "Học thiết bị, xóa kWh, xóa tập học bằng 2 nút; giới hạn 6 thiết bị × 10 mẫu",
     "119 phép thử đạt; flash ≤ 61.440 B", "TV2", ["3.3.1", "4.2.1"], (16, 18), (16, 19),
     "trễ 1 ngày: hết flash, phải cắt font"),

    ("4.1.1", "Công cụ máy tính", "Công cụ thu dữ liệu",
     "Script Python nhận UART, vẽ dạng sóng, tính V, I, P, Q; đọc PZEM",
     "Dùng được cho Mốc 1", "TV3", ["1.2.1"], (5, 8), (5, 8), ""),
    ("4.1.2", "Sự kiện, kNN (Python)", "Thuật toán trên Python",
     "Phát hiện sự kiện bằng trung vị; đặc trưng ΔP, ΔQ, Δh3; kNN có ngưỡng loại bỏ",
     "Kiểm định chéo đạt", "TV3", ["4.1.1", "2.3.1"], (9, 14), (9, 14), ""),
    ("4.1.3", "Thu dữ liệu 5 thiết bị", "Thu dữ liệu thiết bị",
     "Thu dữ liệu bật/tắt 5 thiết bị trên mạch thật, gán nhãn",
     "128 sự kiện có nhãn", "TV3", ["2.3.2", "4.1.2"], (14.5, 15), (14.5, 15), ""),
    ("4.2.1", "Chuyển NILM sang C", "Chuyển sang C",
     "Viết lại bằng C, kiểm tra khớp từng bit với vector do Python sinh",
     "128/128 sự kiện đúng", "TV2 + TV3", ["4.1.2", "3.2.2"], (14, 15), (14, 16),
     "trễ 1 ngày: thêm phép thử khớp bit"),

    ("5.1.1", "Đo kiểm, chạy dài", "Đo kiểm hệ thống",
     "Đo lại 3 tải so với PZEM; chạy liên tục; thử mất điện",
     "NFR1, NFR2, NFR11 đạt", "TV1 + TV3", ["3.3.1"], (16, 19), (16, 19), ""),
    ("5.1.2", "Mốc 2: thử 5 thiết bị", "Thử nhận dạng (Mốc 2)",
     "Thử 5 thiết bị trên mạch, mỗi thiết bị 2 lần bật/tắt, chấm bằng nilm_eval.py",
     "Mốc 2: đúng ≥ 80 %", "Cả nhóm", ["4.2.1"], (15, 16), (25, 26),
     "dự kiến: chờ học bằng nút và xử lý sự kiện giả của sạc laptop"),
    ("5.2.1", "Vỏ che phần 220 V", "Vỏ hộp",
     "Làm vỏ che phần 220 V, đo công suất tự tiêu thụ",
     "NFR7, NFR10", "TV1", ["2.2.3"], (19, 21), (26, 28), "dự kiến: dời sau Mốc 2"),
    ("5.2.2", "Báo cáo, slide, video", "Báo cáo và trình bày",
     "Viết báo cáo, slide, video demo; cập nhật số liệu sau Mốc 2",
     "Báo cáo ≤ 40 trang", "TV3", ["4.2.1"], (16, 22), (18, 28), "trễ: viết lại theo góp ý"),
]

HAN_NOP = 22          # ngày 22/12
NGAY_CAP_NHAT = 24    # ngày 24/12 (sau ngày này là dự kiến)
VONG = [(2, 9, "Vòng 1: mô hình"), (9, 16, "Vòng 2: mạch thật"), (16, 23, "Vòng 3: hoàn thiện")]


def ngay(ab):
    """(14, 16) -> '14–15/12'; (14.5, 15) -> '14/12'."""
    import math
    a, b = int(math.floor(ab[0])), int(math.ceil(ab[1])) - 1
    return f"{a}/12" if a == b else f"{a}–{b}/12"


def kiem_tra():
    ids = {v[0]: v for v in VIEC}
    for v in VIEC:
        assert v[0][:3] in NHOM and v[0][:1] in NHOM, v[0]
        for t in v[6]:
            assert t in ids, (v[0], t)
            assert ids[t][7][1] <= v[7][0] + 1e-9, ("kế hoạch", v[0], t)
            assert ids[t][8][1] <= v[8][0] + 1e-9, ("thực tế", v[0], t)
        assert (v[8] != v[7]) == bool(v[9]), v[0]


kiem_tra()
