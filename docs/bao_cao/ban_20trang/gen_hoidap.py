"""Sinh bộ câu hỏi vấn đáp và gợi ý trả lời cho từng thành viên (đề tài NILM).

Chạy: py -3.11 -I gen_hoidap.py <đường dẫn .docx đầu ra>
Nguồn số liệu: BaoCao_NILM_dasua.docx (24/12/2026), firmware 1.2.0 (app_config.h, app_tasks.h),
docs/00_PhanTich_DeTai.md. Sửa nội dung trong script này rồi chạy lại, không sửa tay file .docx.
"""
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT = "Times New Roman"

SO_LIEU = [
    ("Vi điều khiển", "STM32F103C8T6 (Blue Pill): Cortex-M3 72 MHz, 64 KB flash, 20 KB RAM, không có FPU"),
    ("Lấy mẫu", "3.200 Hz mỗi kênh, 64 cặp mẫu mỗi 20 ms; 2 ADC lấy mẫu đồng thời; DMA vòng 2 × 64 cặp"),
    ("Kênh áp", "Biến áp T1 220 V/9 V chạy không tải; phân áp 180 kΩ/12 kΩ (k = 0,0625); offset VMID_V ≈ 1,65 V; "
                "lọc 11,25 kΩ + 10 nF, fc ≈ 1.415 Hz"),
    ("Kênh dòng", "SCT-013-000 (100 A : 50 mA); burden 180 Ω; dải 10 A; offset VMID_I riêng; lọc 10 kΩ + 10 nF, "
                  "fc ≈ 1.592 Hz"),
    ("Nguồn", "T2 → cầu 4 × 1N4007 → tụ 2200 µF/25 V → L7805 có tản nhôm; thiết kế 100 mA; giữ nguồn ≥ 44 ms "
              "khi mất điện"),
    ("Sai số so với PZEM", "P: −0,35 % (ấm đun 1,4 kW), −1,67 % (quạt), −2,96 % (sạc laptop); điện năng −0,7 % "
                           "(147 Wh so với 148 Wh trong 3,5 giờ)"),
    ("Nhận dạng", "128/128 sự kiện đúng (5 thiết bị, 8 phiên, đánh giá bỏ-một-phiên); 3/3 thiết bị học bằng nút "
                  "được nhận đúng trên mạch"),
    ("Firmware", "7 tác vụ FreeRTOS; flash 61.244/61.440 B; RAM 19.120/19.456 B; 119 phép thử trên máy tính đạt"),
    ("Thời gian thực", "Chạy 8.911 s: 445.560 khung, đúng 50 khung/s, không mất khung; 1 khung tối đa 0,4 ms "
                       "trên 20 ms (2 % CPU)"),
    ("Thuật toán", "Mẫu 10 Hz, trung vị 1 s; sự kiện khi |ΔP| ≥ 20 W hoặc |Δh3| ≥ 25 mA; kNN k = 3; loại bỏ khi "
                   "> 3 lần khoảng cách trung bình trong lớp; học tối đa 6 thiết bị × 10 mẫu"),
    ("Lưu trữ", "4 trang flash cuối (60–63); điện năng ghi mỗi 10 phút; tuổi thọ flash khoảng 2,85 năm"),
    ("Giá điện", "5 bậc từ 1/11/2026: 1.901 / 2.289 / 2.894 / 3.456 / 3.844 đ/kWh, cộng VAT 8 %"),
    ("Chi phí, mạch in", "517.835 đ một bộ (chỉ tiêu ≤ 700.000 đ); mạch 145 × 98 mm, 1 lớp đồng, xuyên lỗ; "
                         "phần 220 V cách phần hạ áp ≥ 6 mm"),
]

# Mỗi phần: (tiêu đề, người trả lời, lời dẫn, [(câu hỏi, đáp: str hoặc list[str]), ...])
PHAN = [
    ("PHẦN 1. CÂU HỎI CHUNG", "Cả nhóm; ai cũng có thể bị hỏi",
     "Mỗi người phải trả lời được các câu dưới đây, kể cả khi không phụ trách phần đó.", [
        ("Giới thiệu đề tài trong 1 phút.",
         "Thiết bị đặt ở đầu ổ cắm kéo dài, đo điện áp và dòng điện tại một điểm, tự nhận ra thiết bị nào vừa bật "
         "hoặc tắt, rồi cộng điện năng và tiền điện riêng cho từng thiết bị. Mọi xử lý chạy trên STM32F103C8T6, "
         "không cần máy tính hay Wi-Fi; giao diện là OLED và 2 nút. Kết quả: công suất lệch không quá 2,96 % so với "
         "đồng hồ PZEM-004T, điện năng lệch −0,7 %, nhận đúng 128/128 sự kiện trên dữ liệu thu của 5 thiết bị, "
         "chi phí vật tư 517.835 đ một bộ."),
        ("NILM là gì? Khác gì so với gắn đồng hồ cho từng thiết bị?",
         "NILM là giám sát tải không xâm nhập (Hart, 1992): chỉ đo ở đầu nguồn rồi tách tổng tiêu thụ thành từng "
         "thiết bị. Mỗi thiết bị khi bật hoặc tắt làm công suất tổng nhảy một bước có dấu hiệu riêng (ΔP, ΔQ, dòng "
         "hài). Lợi: một thiết bị thay cho nhiều đồng hồ, rẻ, không phải can thiệp vào từng thiết bị. Đổi lại phải "
         "nhận dạng nên có thể nhầm, và không tách được hai thiết bị bật cùng lúc."),
        ("Nhóm áp dụng quy trình top-down 7 bước như thế nào?", [
         "B1 danh sách khách hàng (hộ gia đình, phòng trọ ở ghép, giảng viên) → B2 yêu cầu: FR1–FR9 và thông số "
         "NFR1–NFR11 → B3 phân tích chức năng và sơ đồ khối (Bảng 3.1, Hình 3.1, Bảng 3.2) → B4 giải pháp: ma trận "
         "quyết định cho cách đo → B5 chọn thiết bị → B6 thư viện (HAL, FreeRTOS, stm32-ssd1306) → B7 khối nguồn.",
         "Hai điểm thầy hay hỏi: ở B5 nhóm liệt kê nhu cầu IO (14 chân, 2 ADC đồng thời, 2 UART, I2C, RTC có VBAT) "
         "và ước bộ nhớ (khoảng 14,5 KB RAM, 40–54 KB flash) trước rồi mới chọn vi điều khiển; khối nguồn tính sau "
         "cùng khi đã biết tổng tải (khoảng 50 mA, lớn nhất 83 mA, thiết kế cho 100 mA)."]),
        ("Mô hình xoắn ốc 3 vòng: mỗi vòng làm gì, giải quyết rủi ro gì?",
         "Vòng 1 (2–8/12) dựng mạch đo trên breadboard để giải rủi ro lớn nhất là đo có đúng không; kết thúc ở Mốc 1 "
         "(P lệch ≤ 5 % so với PZEM). Mốc 1 đạt nên giữ phương án tự làm mạch đo; nếu không đạt thì chuyển sang "
         "phương án dự phòng PZEM. Vòng 2 (9–15/12) làm mạch in và chạy nhận dạng trên vi điều khiển, kết thúc ở "
         "Mốc 2. Vòng 3 (16–22/12) đo kiểm, hoàn thiện và viết báo cáo."),
        ("Tại sao chọn STM32F103C8T6?",
         "Sau khi liệt kê nhu cầu: cần 2 ADC lấy mẫu đồng thời để điện áp và dòng điện lấy cùng một thời điểm, RTC có "
         "chân VBAT để giữ giờ, chân chịu 5 V để nối PZEM, 2 UART, đủ RAM và flash. Ma trận chọn MCU: F103C8T6 97 %, "
         "STM32F401 82 % (chỉ 1 ADC), ESP32 64 % (ADC phi tuyến, chân không chịu 5 V, đề bài không cần Wi-Fi), RP2040 "
         "60 % (1 ADC quét lần lượt, RTC không có VBAT), ATmega328P 59 % (2 KB RAM, ADC 10 bit). Blue Pill rẻ (khoảng "
         "60 nghìn) và nhóm đã có công cụ."),
        ("Phương án dự phòng là gì? Có phải dùng không?",
         "Module PZEM-004T v3, mua ngay từ đầu. PZEM vừa là phương án dự phòng nếu Mốc 1 không đạt, vừa là đồng hồ "
         "chuẩn để hiệu chuẩn. Mạch in có sẵn cổng cắm PZEM; firmware dùng chung khung đo MeasFrame nên đổi nguồn số "
         "liệu không phải sửa phần nhận dạng. Mốc 1 đạt nên PZEM chỉ dùng để hiệu chuẩn và so sánh."),
        ("Tại sao không dùng luôn PZEM cho nhanh?",
         "PZEM chỉ trả số đo khoảng 1 lần mỗi giây, không có dạng sóng, Q không có dấu và không có dòng hài, nên không "
         "đủ đặc trưng cho NILM (dòng hài bậc 3 là đặc trưng chính để nhận ra sạc laptop). Dùng PZEM làm phần đo cũng "
         "trái ràng buộc hạn chế module. Trong ma trận quyết định, PZEM được 60 % so với 89 % của phương án tự làm."),
        ("Ba người phối hợp với nhau thế nào?",
         "Theo các quy ước ở Bảng KH.2: phần đo chỉ trả về MeasFrame, phần nhận dạng chỉ đọc MeasFrame, nên phần cứng, "
         "firmware và thuật toán làm song song được; mã dùng chung FR, NFR, RB và ID công việc 3 cấp; Python trước, "
         "C sau; một kho git, mỗi đợt một nhánh; 34 quy tắc firmware; tệp BOM và hình vẽ sinh bằng script; lần đầu "
         "cấp 220 V phải có 2 người; họp 15 phút mỗi tối; việc chỉ tính là xong khi đạt checkpoint và có bằng chứng."),
        ("Tiến độ có bị trễ không? Vì sao?",
         "Vòng 1 và Mốc 1 đúng hạn. Vòng 2 trễ 1 ngày ở khâu làm mạch in (phải sửa lỗ chân linh kiện) và 1 ngày ở "
         "khâu chuyển thuật toán sang C (thêm phép thử khớp bit). Vòng 3 nhóm thêm tính năng học bằng nút, làm hết "
         "flash và phải cắt font chữ, nên phiên thử Mốc 2 và vỏ hộp dời sang sau hạn nộp."),
        ("Thiết bị đáp ứng các ràng buộc của thầy thế nào?",
         "RB1: chỉ dùng 2 module là Blue Pill và OLED; PZEM chỉ để hiệu chuẩn. RB2: mạch in 1 mặt 145 × 98 mm, linh "
         "kiện xuyên lỗ, làm bằng phương pháp ủi, không có dây nối. RB3: mọi xử lý chạy trên vi điều khiển, không Wi-Fi, "
         "giao diện OLED và 2 nút. RB4: thiết kế top-down 7 bước, phát triển theo xoắn ốc 3 vòng."),
        ("Chi phí bao nhiêu?",
         "517.835 đ vật tư cho 1 bộ khi sản xuất nhiều (sheet Gia1Board của BOM: tính theo lượng dùng thật, có dây "
         "nguồn C7, không tính vật tư tiêu hao), dưới chỉ tiêu 700.000 đ. Đơn giá tra tại Thegioiic ngày 4/12/2026."),
        ("Người dùng học một thiết bị mới thế nào? (thầy có thể yêu cầu làm trực tiếp)",
         "Bấm Học, bấm Chọn để chọn tên (10 tên có sẵn như quat, sac_laptop, am_dun, ban_ui, hoặc tên tb<n>), bấm Học "
         "để chốt; bật thiết bị và chờ số mẫu tăng; tắt rồi bật lại và bấm Học để lấy thêm mẫu (nên lấy 5 mẫu); bấm "
         "Chọn để lưu vào flash. Tối đa 6 thiết bị, mỗi thiết bị giữ 10 mẫu mới nhất. Giữ Chọn 5 s để xóa kWh và bắt "
         "đầu kỳ mới; giữ cả 2 nút 5 s để xóa toàn bộ thiết bị đã học; thả tay trước 5 s thì hủy."),
     ]),

    ("PHẦN 2. TV1 – PHẦN CỨNG", "TV1 – [điền tên]",
     "Mạch đo áp, đo dòng, khối nguồn, mạch in, an toàn điện, hiệu chuẩn.", [
        ("Tại sao đo điện áp bằng biến áp mà không phân áp trực tiếp từ lưới?",
         "Vì an toàn. Phân áp trực tiếp làm toàn bộ mạch vi điều khiển, cổng UART và máy tính nối vào nằm ở điện thế "
         "lưới. Biến áp T1 cách ly hoàn toàn nên mạch hạ áp nối GND chung với máy tính được. Đổi lại T1 làm lệch pha "
         "khoảng 3,3°, nhóm bù bằng phần mềm."),
        ("Tại sao dùng 2 biến áp riêng T1 và T2?",
         "T1 chỉ để đo và chạy gần như không tải (bộ phân áp chỉ lấy khoảng 57 µA, số tính toán), nên dạng sóng ít "
         "méo, sai số tỉ số và góc pha nhỏ. Nếu dùng chung với nguồn, dòng nạp tụ của cầu chỉnh lưu là các xung lớn ở "
         "đỉnh sóng, làm méo đỉnh điện áp thứ cấp và làm sai V, P. Hai biến áp cùng loại để chỉ phải mua một mã linh "
         "kiện."),
        ("Tính tín hiệu kênh áp đưa vào ADC.",
         "Thứ cấp T1 không tải khoảng 11 V hiệu dụng (số ước tính, cần đo lại bằng đồng hồ vạn năng). Hệ số chia "
         "12/(180 + 12) = 0,0625, nên đầu vào ADC dao động ±0,97 V quanh VMID_V 1,65 V, tức 0,68–2,62 V. Khi lưới lên "
         "250 V là ±1,10 V, tức 0,55–2,75 V, vẫn cách xa hai đầu dải 0–3,3 V."),
        ("Mức offset 1,65 V tạo thế nào? Tại sao mỗi kênh có điểm offset riêng?",
         "Hai điện trở 10 kΩ 1 % chia đôi nguồn 3,3 V, tụ 100 µF giữ điểm này đứng yên theo tín hiệu. Nếu hai kênh dùng "
         "chung một điểm offset, dòng tín hiệu của kênh áp chạy qua trở kháng của điểm chung và lọt sang kênh dòng; "
         "phần lọt này cùng pha với điện áp nên sinh công suất giả khoảng 6 W kể cả khi không có tải. Tách thành "
         "VMID_V và VMID_I thì hết. Offset lấy cùng nguồn 3,3 V với điện áp tham chiếu của ADC nên khi nguồn trôi, "
         "offset tính bằng mã ADC gần như không đổi; firmware còn lọc và trừ offset mỗi khung."),
        ("Tại sao chọn SCT-013-000 và burden 180 Ω?",
         "Biến dòng kẹp không phải cắt dây, cách ly với lưới và chịu quá dòng tốt. Loại 000 cho ra dòng điện "
         "(100 A : 50 mA, 2000 vòng) và không có burden bên trong, nên nhóm tự chọn burden cho dải 10 A. Nơi bán ghi tỉ "
         "số 1:1800: ở 10 A, dòng thứ cấp 5,56 mA qua 180 Ω cho 1,0 V hiệu dụng, đỉnh 1,41 V, cộng VMID_I thành "
         "0,24–3,06 V, vẫn trong dải ADC. Nếu tỉ số đúng 1:2000 thì 0,38–2,92 V. Chọn 180 Ω thay vì 200 Ω để còn dư "
         "phòng khi tỉ số thật là 1:1800."),
        ("Burden 1/2 W có thừa không?",
         "Ở 10 A công suất trên burden chỉ khoảng 6 mW. Chọn 1/2 W để vẫn chịu được nếu kẹp nhầm vào dây có dòng "
         "khoảng 90 A (0,45 W). Điện trở 1/2 W xuyên lỗ cũng rẻ và có sẵn."),
        ("Bộ lọc chống chồng phổ chọn tần số cắt thế nào?",
         "Lấy mẫu 3.200 Hz nên tần số Nyquist là 1.600 Hz; thành phần trên mức này phải bị chặn trước ADC, nếu không sẽ "
         "chồng xuống dải thấp. Kênh áp dùng chính điện trở Thevenin của bộ phân áp (180 kΩ song song 12 kΩ = 11,25 kΩ) "
         "với 10 nF, fc = 1/(2πRC) ≈ 1.415 Hz; kênh dòng 10 kΩ với 10 nF, fc ≈ 1.592 Hz. Hai bộ lọc gần giống nhau nên "
         "hai kênh chỉ lệch pha khoảng 0,34°."),
        ("Tại sao tụ lọc 10 nF phải là tụ film mà không dùng tụ gốm?",
         "Tụ gốm loại X7R, Y5V có điện dung thay đổi theo điện áp và nhiệt độ, làm tần số cắt và độ lệch pha giữa hai "
         "kênh trôi theo, gây sai P với tải cảm. Tụ film polyester ±5 % (mã 2A103J) ổn định hơn nhiều."),
        ("Chân ADC được bảo vệ thế nào?",
         "Bảo vệ chính là điện trở nối tiếp: R1 180 kΩ ở kênh áp và R4 10 kΩ ở kênh dòng giữ dòng lỗi dưới khoảng 2 mA, "
         "trong khi chân STM32 chịu được 5 mA. Hai diode 1N4148 nối về 3,3 V và GND chỉ là bảo vệ phụ: chúng dẫn ở "
         "khoảng 0,6 V, ngang diode bảo vệ trong chip, nên chỉ chia bớt dòng lỗi."),
        ("Tính toán khối nguồn.", [
         "Tổng tải khoảng 50 mA, lớn nhất 83 mA, nên thiết kế cho 100 mA. Độ gợn ΔV = I/(2fC) = 0,1/(100 × 2200 µF) "
         "= 0,45 V. Điện áp vào L7805 nhỏ nhất khoảng 9,3 V khi lưới thấp 10 %, vẫn trên mức cần 7 V (5 V + 2 V sụt áp). "
         "L7805 tiêu tán 0,40–1,08 W nên có tản nhôm kẹp; nhiệt độ mối nối ước tính 50–84 °C.",
         "Thời gian giữ nguồn khi mất điện t = C·ΔV/I. Trường hợp xấu (tụ còn 80 %, ΔV = 2,5 V tới khi L7805 hết ổn áp, "
         "I = 0,1 A): t ≥ 44 ms, đủ để firmware ghi khẩn (khoảng 2 ms). Mô phỏng với tụ đủ 2200 µF cho 54–60 ms ở "
         "lưới 198 V."]),
        ("Cầu chì 0,2 A có bị đứt khi cắm điện vì dòng khởi động của biến áp không? Varistor để làm gì?",
         "Dòng sơ cấp định mức mỗi biến áp nhỏ (ước tính khoảng 8 mA) và mô phỏng dòng khởi động không làm đứt cầu chì. "
         "Nếu thực tế cầu chì đứt khi mạch không lỗi thì thay loại 0,25 A có sẵn trong BOM. Varistor 07D471K mắc sau "
         "cầu chì để hấp thụ xung quá áp; nếu varistor bị đánh thủng và chập, cầu chì đứt và tách mạch khỏi lưới."),
        ("An toàn điện trên mạch in được bảo đảm thế nào?",
         "Phần 220 V (ổ cắm C8, cầu chì, varistor, cuộn sơ cấp T1, T2, hàng kẹp J3) nằm ở một vùng riêng, cách mọi "
         "đường đồng hạ áp ít nhất 6 mm bằng luật DRC riêng; đường 220 V vẽ rộng hơn. 6 mm là mức nhóm chọn để có dư, "
         "chưa đối chiếu với bảng khoảng cách cách điện của chuẩn IEC 62368-1. Vòng 1 không đưa 220 V lên breadboard: "
         "biến áp và cầu chì đặt trong hộp nhựa, chỉ đưa 9 VAC ra ngoài. Lần đầu cấp 220 V phải có 2 người và kiểm "
         "cách ly bằng đồng hồ vạn năng trước. Còn thiếu vỏ che phần 220 V."),
        ("Nối một đầu thứ cấp T1 xuống GND có nguy hiểm không? Còn T2?",
         "T1 thì không: thứ cấp đã cách ly khỏi lưới, nối một đầu xuống GND chỉ để làm mốc cho tín hiệu (emonTx làm "
         "tương tự). T2 thì tuyệt đối không được chạm GND vì cầu chỉnh lưu đã lấy GND làm cực âm; mô phỏng cho thấy khi "
         "đó T2 chịu khoảng 1,1 A (5,5 lần định mức) mà cầu chì không đứt và 5 V vẫn bình thường, nên lỗi không lộ ra."),
        ("Mạch in làm thế nào? Gặp khó khăn gì?",
         "Vẽ trên KiCad 10 (ERC, DRC không lỗi), đi dây 1 lớp, không dây nối; in lớp đồng rồi ủi lên phíp, ăn mòn, "
         "khoan, hàn. Hàn và thử khối nguồn trước, thấy 5 V ổn định rồi mới gắn Blue Pill. Khâu này trễ 1 ngày vì lỗ "
         "chân linh kiện không vừa, phải sửa."),
        ("Hiệu chuẩn mạch như thế nào?",
         "Mắc PZEM-004T đo cùng tải với mạch, chạy lần lượt ấm đun (tải trở), quạt (tải cảm), sạc laptop (tải phi "
         "tuyến). Hệ số áp bằng V của PZEM chia V của mạch, hệ số dòng tương tự; sau đó chỉnh hệ số bù pha sao cho P và "
         "PF của tải cảm khớp PZEM. Ba hệ số lưu ở trang flash 60, 61. Đo lại ngày 18/12: P lệch −0,35 %, −1,67 %, "
         "−2,96 %."),
        ("Tại sao quạt sai số lớn hơn ấm đun?",
         "Lệch pha còn sót δ giữa hai kênh làm P đo được bằng V·I·cos(φ − δ) ≈ P·(1 + tan φ·δ). Ấm đun có PF ≈ 1 "
         "(φ ≈ 0) nên lệch pha gần như không ảnh hưởng. Quạt có PF ≈ 0,8 (φ ≈ 37°, tan φ ≈ 0,77) nên chỉ cần 0,1° lệch "
         "còn sót đã gây khoảng 0,13 % sai số; công suất quạt cũng nhỏ (27 W) nên sai số offset chiếm tỉ lệ lớn hơn."),
        ("Công suất tự tiêu thụ của thiết bị là bao nhiêu?",
         "Chưa đo (NFR10, chỉ tiêu ≤ 2 W); không nên đưa ra con số. Cách đo: cắm thiết bị NILM, không tải, vào ngõ ra "
         "của PZEM rồi đọc P. Đây là việc còn phải làm cùng với vỏ hộp."),
     ]),

    ("PHẦN 3. TV2 – FIRMWARE", "TV2 – [điền tên]",
     "Lấy mẫu, tính toán, FreeRTOS, watchdog, flash, nút, PZEM, kiểm thử.", [
        ("Firmware có những tác vụ nào? Gán ưu tiên theo nguyên tắc gì?", [
         "7 tác vụ (Bảng 3.4). Theo bài giảng, tác vụ có hạn chót càng ngắn thì ưu tiên càng cao. T_Measure phải xử "
         "lý xong một khung trong 20 ms trước khi DMA ghi lại nửa bộ đệm nên ưu tiên AboveNormal. T_NILM (mỗi khung) và "
         "T_Comm (theo lệnh UART) ở Normal; T_Pzem (1 s) ở BelowNormal; T_UI (200 ms) và T_Storage (10 phút) ở Low.",
         "T_Super ưu tiên cao nhất dù chu kỳ 500 ms, vì nó phải luôn chạy được để kiểm các tác vụ khác và nạp watchdog; "
         "mỗi lần nó chạy rất ngắn nên không làm trễ T_Measure."]),
        ("Tại sao dùng FreeRTOS thay vì một vòng lặp chính?",
         "Có nhiều việc với chu kỳ rất khác nhau (20 ms, 100 ms, 200 ms, 1 s, 10 phút) và có việc chậm, ví dụ gửi một "
         "khung hình OLED qua I2C mất khoảng 25 ms, dài hơn một khung đo. Trong vòng lặp chính, việc chậm sẽ làm trễ "
         "phần đo. Với RTOS, T_Measure ưu tiên cao chen vào được bất cứ lúc nào; mỗi tác vụ có ngăn xếp riêng, trao dữ "
         "liệu qua hàng đợi và mutex, và watchdog kiểm được từng tác vụ."),
        ("Lấy mẫu thế nào để không mất mẫu?",
         "TIM3 phát xung 3.200 Hz kích ADC1 (điện áp) và ADC2 (dòng điện) ở chế độ lấy mẫu đồng thời; mỗi lần ra một "
         "word 32 bit chứa cả hai giá trị. DMA chạy vòng, chép vào bộ đệm 2 × 64 cặp. Ngắt nửa bộ đệm và đầy bộ đệm, "
         "mỗi 20 ms một lần, đánh thức T_Measure xử lý nửa vừa đầy trong lúc DMA ghi nửa kia. CPU không phải đọc từng "
         "mẫu. Nếu T_Measure trễ quá 20 ms, tức hai nửa cùng xong, bộ đếm overruns tăng: đó là mất khung."),
        ("Tại sao chọn 3.200 Hz và 64 mẫu mỗi khung?",
         "64 mẫu phủ đúng một chu kỳ 20 ms của lưới 50 Hz, nên tổng trên 64 mẫu cho đúng Vrms, Irms, P tới hài bậc 31. "
         "64 là lũy thừa của 2 nên chia bằng dịch bit; một phần tư chu kỳ là đúng 16 mẫu để tính Q; hài bậc 3 và 5 rơi "
         "đúng điểm k = 3, 5 của Goertzel. Tải CPU vẫn chỉ khoảng 2 %."),
        ("Tại sao phải lấy mẫu đồng thời hai kênh?",
         "Nếu một ADC lấy lần lượt V rồi I, mẫu I luôn trễ sau mẫu V một khoảng, tạo ra lệch pha giả. Vì P = V·I·cos φ, "
         "lệch pha làm sai P với tải cảm. Hai ADC lấy mẫu đồng thời thì chỉ còn lệch pha do phần cứng (biến áp T1, bộ "
         "lọc), được bù bằng hệ số PHASECAL."),
        ("Tính bằng số nguyên dấu phẩy cố định là gì? Tại sao không dùng float?",
         "Cortex-M3 không có bộ tính số thực; float phải giả lập bằng phần mềm, chậm và tốn flash, trong khi flash đã "
         "gần hết. Dấu phẩy cố định biểu diễn số thực bằng số nguyên nhân với 2^k, ví dụ dạng Q14 là nhân 16.384: hệ "
         "số bù pha k = 27.264/16.384 ≈ 1,66. Các tổng Σv², Σi², Σv·i cộng bằng số 64 bit để không tràn. Mô hình Python "
         "tính cùng kiểu số nguyên nên kết quả khớp từng bit."),
        ("Công suất phản kháng Q tính thế nào? Khi nào bị sai?",
         "Q bằng trung bình của i[n]·v[n − 16]: điện áp trễ một phần tư chu kỳ (16 mẫu, 90° ở 50 Hz) biến cos thành sin "
         "nên ra V·I·sin φ. Khi lưới lệch khỏi 50 Hz, 16 mẫu không còn đúng 90° nên Q sai; firmware hiệu chỉnh Q theo "
         "tần số đo được (trong khoảng 48–52 Hz). Với tải méo dạng, cách này cho Q1 của thành phần cơ bản."),
        ("Goertzel là gì? Sao không dùng FFT?",
         "Goertzel là bộ lọc đệ quy bậc 2 chỉ tính một điểm của biến đổi Fourier rời rạc. Nhóm chỉ cần 2 điểm: hài bậc 3 "
         "(150 Hz) và bậc 5 (250 Hz), nên mỗi điểm chỉ tốn một phép tính nhỏ trên mỗi mẫu, ít RAM, chạy ngay trong vòng "
         "lặp cộng dồn. FFT 64 điểm tính cả 32 điểm, phần lớn không dùng tới."),
        ("Tần số lưới đo thế nào?",
         "Dò điểm cắt 0 của điện áp, có vùng trễ 50 LSB để chống nhiễu, rồi tính chu kỳ giữa các lần cắt. Chu kỳ chỉ "
         "hợp lệ trong 40–70 Hz; quá 5 khung không có điểm cắt hợp lệ thì báo f = 0."),
        ("Watchdog hoạt động thế nào?",
         "Dùng watchdog độc lập IWDG khoảng 2 s. Mỗi tác vụ định kỳ báo còn sống. Mỗi 500 ms T_Super kiểm: chỉ khi mọi "
         "tác vụ đều báo trong cửa sổ 2 s mới nạp IWDG. Một tác vụ bị treo (ví dụ kẹt I2C) thì watchdog không được nạp "
         "và chip tự khởi động lại; trang HỆ THỐNG hiện nguyên nhân khởi động lại. Nếu chỉ nạp watchdog ở một chỗ thì "
         "tác vụ khác treo sẽ không bị phát hiện."),
        ("Dữ liệu dùng chung giữa các tác vụ được bảo vệ thế nào?",
         "Khung đo đi từ T_Measure sang T_NILM qua hàng đợi 4 khung (80 ms); T_Measure không chờ, hàng đợi đầy thì bỏ "
         "khung và tăng bộ đếm nilm_drops, để phần đo không bao giờ bị chặn. Tập học và điện năng nằm trong vùng chung "
         "có mutex: T_NILM ghi, T_UI đọc để hiển thị, T_Storage đọc để ghi flash; mọi lần chờ mutex có giới hạn thời "
         "gian. Mutex của FreeRTOS có kế thừa ưu tiên nên tránh được đảo ưu tiên. Chỉ T_Storage được ghi flash."),
        ("Ngăn xếp mỗi tác vụ bao nhiêu? Kiểm thế nào?",
         "Kích thước khai báo trong app_tasks.h, tính bằng word 4 B (ví dụ T_Measure 192 word = 768 B, T_Comm 896 B, "
         "T_Super 384 B). Trên mạch, lệnh stat stk đọc mức ngăn xếp chưa dùng tới của từng tác vụ; mọi tác vụ còn trống "
         "ít nhất 29 %, ít nhất là T_Storage (152/512 B). RAM tổng dùng 19.120/19.456 B."),
        ("Dữ liệu lưu vào flash thế nào? Tuổi thọ 2,85 năm tính ra sao?", [
         "Dùng 4 trang cuối, mỗi trang 1 KB: trang 60, 61 lưu hệ số hiệu chuẩn thành 2 bản ghi luân phiên (mất điện lúc "
         "ghi vẫn còn bản cũ); trang 62 lưu tập học; trang 63 là nhật ký điện năng 16 ô × 64 B. Mỗi bản ghi có số thứ "
         "tự và CRC-16, bản ghi dở bị bỏ qua khi đọc lại.",
         "Điện năng ghi mỗi 10 phút vào ô kế tiếp; trang chỉ bị xóa khi đầy 15 ô (ô cuối dành cho ghi khẩn), tức 150 "
         "phút xóa 1 lần. Flash STM32F103 chịu khoảng 10.000 lần xóa: 10.000 × 150 phút = 1.500.000 phút ≈ 1.042 ngày "
         "≈ 2,85 năm."]),
        ("Mất điện đột ngột thì xử lý thế nào?",
         "T_Measure thấy điện áp dưới 110 V (sau khi đã ổn định trên 176 V) ngay trong 1 khung 20 ms và báo T_Storage. "
         "T_Storage ghi khẩn bản ghi 64 B vào ô cuối đã xóa sẵn: chỉ phải lập trình, mất khoảng 2 ms, không phải xóa "
         "trang (xóa một trang mất hàng chục ms). Tụ 2200 µF giữ nguồn ít nhất 44 ms. Thử 4 lần: 3 lần ghi khẩn đúng, "
         "1 lần không ghi; khi đó vẫn còn bản lưu định kỳ gần nhất nên mất không quá 10 phút điện năng (NFR11)."),
        ("Nút nhấn được xử lý thế nào?",
         "Ngắt cạnh trên PB12, PB13 (kéo lên bên trong chip) đánh thức T_UI, kết hợp kiểm định kỳ. Tụ 100 nF lọc dội "
         "phím bằng phần cứng, firmware lọc thêm 20 ms. Thả tay trước 1 s là bấm nhanh; giữ quá 1 s thì bắt đầu đếm "
         "ngược trên OLED, đủ 5 s mới xóa; thả trước 5 s thì hủy. Khi đang giữ nút, T_UI chạy mỗi 50 ms thay vì 200 ms "
         "để đếm chính xác."),
        ("Giao tiếp với PZEM: tại sao dùng USART3 và để chân TX cực máng hở?",
         "Phía TTL của PZEM dùng opto với mức 5 V. PB10, PB11 là chân chịu được 5 V (PA2, PA3 của USART2 thì không). "
         "TX để cực máng hở: chân chỉ kéo xuống, mức cao do điện trở kéo lên phía PZEM tạo ra, nên không có xung đột "
         "giữa mức 3,3 V và 5 V. Giao thức Modbus-RTU do nhóm tự viết, có kiểm CRC; chỉ đọc khi bật lệnh pzem on."),
        ("Hết flash thì nhóm xử lý thế nào?",
         "Flash dùng 61.244/61.440 B (4 KB cuối dành lưu dữ liệu). Khi thêm học bằng nút thì bị vượt, nhóm cắt font: "
         "font 11x18 chỉ giữ 14 ký tự cho dòng công suất, font 7x10 giữ 44 ký tự cho tên thiết bị, chữ còn lại dùng "
         "font 6x8. Công cụ build báo dung lượng flash, RAM mỗi lần build. Hướng phát triển: đổi sang STM32F103CB "
         "128 KB, cùng chân."),
        ("Làm sao biết mã C chạy đúng như mô hình Python?",
         "Mô hình Python tính cùng kiểu số nguyên và sinh bộ vector kiểm tra cho từng khối. Chương trình kiểm tra trên "
         "máy tính biên dịch chính mã C của firmware và so từng bit với các vector đó: 119 phép thử đều đạt. Trên 128 "
         "sự kiện thu thật, bản C cho kết quả giống từng bit với Python."),
        ("Thời gian xử lý 0,4 ms đo bằng cách nào?",
         "Dùng bộ đếm chu kỳ DWT->CYCCNT chạy 72 MHz: đọc trước và sau khi xử lý một khung, giữ giá trị lớn nhất (xem "
         "bằng lệnh stat). Lớn nhất là 28.765 chu kỳ, tức 0,4 ms trên 20 ms, khoảng 2 % CPU."),
        ("Tại sao không gửi mẫu liên tục lên máy tính?",
         "3.200 cặp mẫu/s × 2 kênh × 2 B = 12,8 KB/s, trong khi UART 115200 baud chỉ chuyển được khoảng 11,5 KB/s "
         "(10 bit mỗi byte). Vì vậy firmware chụp từng đợt mẫu vào RAM rồi mới gửi."),
     ]),

    ("PHẦN 4. TV3 – THUẬT TOÁN, BÁO CÁO", "TV3 – [điền tên]",
     "Phát hiện sự kiện, kNN, chia điện năng, tiền điện, đánh giá, kế hoạch và báo cáo.", [
        ("Sự kiện bật/tắt được phát hiện thế nào?",
         "Cứ 5 khung 20 ms gom thành 1 mẫu (P, Q, h3) ở 10 Hz. Bộ phát hiện là máy trạng thái 2 trạng thái. Ở ỔN ĐỊNH "
         "nó giữ trung vị của 1 s gần nhất; khi một mẫu lệch khỏi trung vị quá 15 W, hoặc dòng hài bậc 3 lệch quá "
         "20 mA, nó chuyển sang QUÁ ĐỘ, chờ tới khi P trong 1 s dao động không quá 10 W (hoặc đã quá 5 s) rồi lấy trung "
         "vị mới. ΔP bằng trung vị sau trừ trung vị trước. Chỉ nhận là sự kiện khi |ΔP| ≥ 20 W hoặc |Δh3| ≥ 25 mA."),
        ("Tại sao so trung vị mà không so 2 mẫu kề nhau?",
         "Lúc bật, nhiều thiết bị có dòng khởi động hoặc dao động ngắn (quạt, động cơ). So 2 mẫu kề nhau sẽ đọc sai "
         "bước công suất và báo nhiều sự kiện giả. Trung vị của đoạn ổn định bỏ được các giá trị ngoại lai nên cho đúng "
         "mức công suất trước và sau."),
        ("Tại sao gom về 10 Hz?",
         "Một lần bật/tắt kéo dài từ vài trăm ms trở lên nên 10 Hz là đủ. Gom 5 khung vừa giảm nhiễu, vừa giảm RAM và "
         "tính toán cho cửa sổ trung vị (1 s chỉ còn 10 mẫu)."),
        ("Vector đặc trưng gồm gì? Tại sao thêm dòng hài bậc 3?",
         "Vector là (|ΔP|, |ΔQ|, |Δh3|). ΔP, ΔQ (theo Hart) phân biệt tải trở như ấm đun (Q ≈ 0) với tải cảm như quạt. "
         "Dòng hài bậc 3 phân biệt tải phi tuyến: sạc laptop chỉ có ΔP 12–53 W nhưng h3 luôn từ 36 mA trở lên khi "
         "cắm. Dùng trị tuyệt đối nên học một lần bật là nhận được cả lúc tắt."),
        ("kNN hoạt động thế nào? Tại sao k = 3?",
         "Mỗi đặc trưng được chuẩn hóa về trung bình 0, độ lệch chuẩn 1 để W và mA không lấn át nhau; tính khoảng cách "
         "Euclid tới mọi mẫu trong tập học; 3 mẫu gần nhất bỏ phiếu. Chọn k lẻ để không hòa phiếu giữa 2 lớp; k = 1 thì "
         "một mẫu học bị nhiễu cũng đủ làm sai."),
        ("Tại sao chọn kNN mà không dùng mạng nơ-ron hay SVM?",
         "Với kNN, học chỉ là thêm mẫu và tính lại trung bình, độ lệch chuẩn, nên người dùng học được ngay trên vi điều "
         "khiển bằng nút; mạng nơ-ron phải huấn luyện trên máy tính. Tập học nhỏ (tối đa 64 mẫu, 612 B) và kNN chỉ chạy "
         "khi có sự kiện nên rất nhẹ. kNN cũng dễ giải thích và dễ kiểm khớp bit với Python. Nhược điểm: phụ thuộc chất "
         "lượng mẫu học và đặc trưng phải chọn bằng tay."),
        ("Ngưỡng loại bỏ là gì?",
         "kNN luôn trả về một lớp, kể cả với thiết bị chưa học. Với mỗi lớp, nhóm tính khoảng cách trung bình giữa các "
         "mẫu trong lớp; nếu khoảng cách tới láng giềng gần nhất lớn hơn 3 lần giá trị này thì báo không xác định và "
         "cộng điện năng vào phần Khác."),
        ("Điện năng chia cho từng thiết bị thế nào?",
         "Điện năng tổng cộng mỗi khung 20 ms từ P đo được. Mỗi thiết bị đang chạy có một mức công suất (lấy từ sự "
         "kiện bật và bám thêm trong 20 s đầu). Nếu tổng các mức vượt P đo được, các mức được co theo tỉ lệ P/S. Phần "
         "còn lại là Khác, nên tổng các thiết bị cộng Khác luôn bằng điện năng tổng. Sự kiện tắt được ghép với thiết bị "
         "đang chạy gần nhất."),
        ("Tiền điện 5 bậc tính thế nào? Cho ví dụ.", [
         "Điện năng trong tháng chia vào các bậc 0–100, 101–200, 201–400, 401–700, trên 700 kWh với đơn giá 1.901, "
         "2.289, 2.894, 3.456, 3.844 đ/kWh (Quyết định 2892/QĐ-BCT, áp dụng từ 1/11/2026), rồi cộng VAT 8 % (Nghị quyết "
         "204/2025/QH15, đến hết 31/12/2026). Tiền của từng thiết bị chia theo tỉ lệ điện năng.",
         "Ví dụ 100 kWh: 1,08 × 100 × 1.901 = 205.308 đ. Ví dụ 150 kWh: 1,08 × (100 × 1.901 + 50 × 2.289) "
         "= 1,08 × 304.550 = 328.914 đ."]),
        ("Tại sao tiền điện chỉ là ước tính?",
         "Điện lực tính bậc theo công tơ của cả nhà, còn thiết bị chỉ thấy điện qua ổ cắm này nên bậc áp dụng thường "
         "thấp hơn thực tế. Ngoài ra mức VAT 8 % là hằng số trong firmware, sau 31/12/2026 phải sửa và nạp lại."),
        ("Con số 128/128 có đáng tin không?",
         "Nhóm dùng đánh giá bỏ-một-phiên: 8 phiên thu ngày 14/12, mỗi lần học trên các phiên còn lại và thử trên "
         "phiên bị bỏ ra, để mẫu thử không nằm sẵn trong tập học. Tuy vậy con số lạc quan vì các ngưỡng h3 được chọn "
         "trên chính bộ dữ liệu đó và các thiết bị bật lần lượt, không chồng nhau. Số chính thức là phiên thử Mốc 2 "
         "trên mạch, hiện chưa làm. Trên mạch thật, 3/3 thiết bị học bằng nút được nhận đúng."),
        ("Vì sao sạc laptop sinh nhiều sự kiện giả?",
         "Sạc laptop là nguồn xung, công suất đổi theo mức pin và tải của máy: P dao động từ khoảng 37 W lên 50–57 W, "
         "h3 từ 45 mA lên 96–126 mA, vượt ngưỡng 25 mA, nên trong 8 giờ mạch ghi khoảng 1.180 sự kiện và phần Khác chiếm "
         "81 % điện năng. Tổng điện năng và tiền điện vẫn đúng (291 Wh, 597 đ) vì cộng từ P đo được. Firmware đã có quy "
         "tắc nhận ra nguồn xung (|ΔP| ≤ 1,6 W cho mỗi mA của |Δh3|) để bước nhảy chỉ đổi mức công suất của sạc, nhưng "
         "chưa đủ; vì vậy NFR4 chưa đạt."),
        ("Q của mạch với sạc laptop là 1,1 var, PZEM là 25,5 var. Mạch đo sai à?",
         "Không phải sai: hai bên tính hai đại lượng khác nhau. PZEM tính √((V·I)² − P²), tức công suất không tác dụng "
         "N, gồm cả phần do dòng méo dạng. Mạch tính Q1 của thành phần cơ bản theo IEEE 1459. Sạc laptop có dòng méo "
         "mạnh nên N lớn nhưng Q1 rất nhỏ. Với tải gần sin như quạt, hai cách cho kết quả gần nhau."),
        ("Sạc laptop có sai số P lớn nhất (−2,96 %), vì sao?",
         "Tải nhỏ (15 W, 0,13 A, khoảng 1,3 % dải 10 A) nên sai số offset và lượng tử hóa của kênh dòng chiếm tỉ lệ "
         "lớn; dòng méo có nhiều hài bậc cao, bị bộ lọc RC làm giảm biên độ và lệch pha nhiều hơn thành phần 50 Hz. "
         "Đây là giải thích của nhóm, chưa tách riêng từng nguyên nhân bằng đo đạc. Kết quả vẫn đạt chỉ tiêu ≤ 5 %."),
        ("Python trước, C sau nghĩa là gì? Có lợi gì?",
         "Thu dữ liệu thật qua UART, viết và chỉnh thuật toán bằng Python (dễ vẽ, đổi ngưỡng nhanh), khi ổn định mới "
         "viết lại bằng C. Mô hình Python là đặc tả thực thi được (bài giảng Lecture 03): nó sinh vector kiểm tra để mã "
         "C phải khớp từng bit. Tìm lỗi trên máy tính nhanh và an toàn hơn nhiều so với gỡ lỗi trên mạch 220 V."),
        ("Thuật toán có những hạn chế gì?",
         "Không tách được 2 thiết bị bật cùng lúc; thiết bị dưới khoảng 20 W mà không có dòng hài rõ thì không phát "
         "hiện được; chưa mô hình thiết bị nhiều chế độ (quạt nhiều số, máy giặt); các thiết bị có ΔP, ΔQ, h3 gần nhau "
         "dễ nhầm. Hướng phát triển: thêm đặc trưng quá độ (dòng khởi động), hài bậc 5, máy trạng thái cho thiết bị "
         "nhiều chế độ."),
        ("Bảng công việc và biểu đồ Gantt được lập thế nào?",
         "ID đánh 3 cấp: phần lớn → nhóm việc → việc giao cho 1 người hoặc 1 cặp. Mỗi việc có checkpoint đo được và cột "
         "việc trước. Việc phụ thuộc chỉ bắt đầu khi việc trước đạt checkpoint; việc độc lập chạy song song, ví dụ 2.1 "
         "phần cứng, 3.1 firmware và 4.1 công cụ Python cùng bắt đầu ngày 5/12. Trên Gantt, thanh xám là kế hoạch, thanh "
         "màu là thực tế theo người làm, phần gạch chéo là trễ hoặc dự kiến."),
     ]),

    ("PHẦN 5. CÂU HỎI KHÓ VÀ CÁCH TRẢ LỜI", "Người được hỏi; cả nhóm cùng thống nhất trước",
     "Đây là các điểm yếu thầy dễ hỏi. Nguyên tắc: nói thẳng chưa làm hoặc chưa đạt, nêu lý do, nêu cách sẽ làm; "
     "không đưa ra số chưa đo.", [
        ("Mốc 2 đã thử chưa?",
         "Chưa thử chính thức. Trên dữ liệu thu, thuật toán nhận đúng 128/128 sự kiện; trên mạch, 3/3 thiết bị học "
         "bằng nút được nhận đúng. Phiên thử 5 thiết bị, mỗi thiết bị 2 lần bật/tắt, chấm bằng nilm_eval.py, bị dời sau "
         "hạn vì nhóm ưu tiên tính năng học bằng nút và còn phải xử lý sự kiện giả của sạc laptop."),
        ("Thiết bị đã an toàn để dùng chưa?",
         "Chưa có vỏ che phần 220 V (NFR7 chưa đủ), nên hiện chỉ dùng thử khi có người giám sát. Mạch đã có cầu chì, "
         "varistor, khoảng cách cao áp – hạ áp ≥ 6 mm, và phần vi điều khiển được cách ly bằng biến áp, biến dòng."),
        ("Nếu cắm tải trên 10 A thì sao?",
         "Dòng tải không đi qua mạch in, chỉ dây pha của ổ kéo dài luồn qua biến dòng, nên mạch không hỏng: biến dòng "
         "chịu 100 A, burden 1/2 W chịu tới khoảng 90 A. Nhưng tín hiệu chạm biên ADC nên số đo sai (firmware đếm mẫu "
         "chạm biên). Thiết bị không ngắt tải; bảo vệ quá dòng là việc của ổ cắm kéo dài và CB trong nhà. Hướng dẫn "
         "sử dụng ghi không cắm cùng lúc các tải tổng trên 10 A."),
        ("Tại sao NFR5 ghi \"đạt theo thiết kế\" mà chưa đo?",
         "Đúng là chưa đo riêng. Theo thiết kế, OLED cập nhật mỗi 200 ms và sự kiện được xác nhận sau 1 s ổn định nên "
         "độ trễ dưới 3 s. Cách đo: quay video OLED cùng lúc bật tải rồi đếm khung hình."),
        ("Nếu thầy chỉ vào một hàm bất kỳ trong mã nguồn và hỏi nó làm gì?",
         "Mỗi module có mô tả vào/ra, nơi gọi và cách thử ở đầu file và trong BAN_GIAO.md (sinh tự động khi build); thư "
         "mục App/ chia lớp theo Bảng C.1. Mỗi người nên đọc trước các file thuộc phần mình: TV1 đọc dsp/ và hiệu chuẩn, "
         "TV2 đọc bsp/, services/, app/, TV3 đọc nilm/ và python/."),
        ("Nhóm có dùng công cụ AI không?",
         "Trả lời đúng sự thật về mức độ dùng công cụ hỗ trợ lập trình bằng AI và phần nào nhóm tự làm (ví dụ đặc tả, "
         "quy tắc, phép thử, đo đạc, hiệu chuẩn, thử trên mạch). Điều thầy quan tâm là mỗi người giải thích được phần "
         "mình phụ trách và nhóm kiểm chứng được kết quả: 119 phép thử, so sánh với PZEM, thử trên mạch."),
     ]),
]


def font_run(run, size=13, bold=False, italic=False, color=None):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for k in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(k), FONT)


def para(doc, text="", size=13, bold=False, italic=False, align=None, before=0, after=4, indent=0.0,
         keep_next=False, color=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = 1.15
    pf.left_indent = Cm(indent)
    pf.keep_with_next = keep_next
    if align:
        p.alignment = align
    if text:
        font_run(p.add_run(text), size, bold, italic, color)
    return p


def shade(cell, hex_fill):
    tcpr = cell._element.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcpr.append(shd)


def cell_text(cell, text, bold=False, size=12):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.space_before = Pt(0)
    font_run(p.add_run(text), size, bold)


def bang(doc, header, rows, widths_cm):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        cell_text(t.rows[0].cells[i], h, bold=True)
        shade(t.rows[0].cells[i], "D9E2F3")
    for r in rows:
        cells = t.add_row().cells
        for i, v in enumerate(r):
            cell_text(cells[i], v, bold=(i == 0))
    for row in t.rows:
        for i, w in enumerate(widths_cm):
            row.cells[i].width = Cm(w)
    return t


def main(out):
    doc = Document()
    sec = doc.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    sec.top_margin = sec.bottom_margin = Cm(2.0)
    sec.left_margin, sec.right_margin = Cm(2.5), Cm(2.0)
    st = doc.styles["Normal"]
    st.font.name = FONT
    st.font.size = Pt(13)

    para(doc, "CÂU HỎI VẤN ĐÁP VÀ GỢI Ý TRẢ LỜI", 16, True, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
    para(doc, "Đề tài: Thiết bị nhận dạng thiết bị điện từ một điểm đo (NILM) và tính tiền điện theo từng thiết bị",
         13, False, True, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
    para(doc, "Nhóm 3 – Thiết kế hệ thống nhúng – GVHD PGS.TS Phan Văn Ca – soạn ngày 26/12/2026",
         12, align=WD_ALIGN_PARAGRAPH.CENTER, after=10)

    para(doc, "Cách dùng", 13, True, before=4, after=2, keep_next=True)
    for s in [
        "Mỗi người học kỹ phần của vai trò mình (TV1, TV2, TV3 như Bảng KH.1 của báo cáo) và Phần 1, 5; đọc lướt phần "
        "của hai người còn lại vì thầy có thể hỏi chéo.",
        "Trả lời theo thứ tự: câu kết luận trước, sau đó 1–2 lý do và một con số. Mỗi câu khoảng 30–60 giây.",
        "Không biết hoặc chưa làm thì nói thẳng là chưa làm, kèm cách sẽ làm; không đoán số.",
        "Số liệu lấy từ báo cáo (bản BaoCao_NILM_dasua.docx), firmware 1.2.0 và tài liệu phân tích docs/00. Chỗ ghi "
        "\"ước tính\" là số tính toán hoặc mô phỏng, chưa đo trên mạch.",
    ]:
        para(doc, "–  " + s, 13, indent=0.5, after=2)

    para(doc, "Phân vai (Tân điền tên)", 13, True, before=8, after=4, keep_next=True)
    bang(doc, ["Vai trò", "Thành viên", "Phần cần học kỹ"], [
        ["TV1 – Phần cứng", "", "Phần 1, 2, 5"],
        ["TV2 – Firmware", "", "Phần 1, 3, 5"],
        ["TV3 – Thuật toán, báo cáo", "", "Phần 1, 4, 5"],
    ], [5.0, 5.5, 5.5])

    para(doc, "PHẦN 0. SỐ LIỆU CẢ NHÓM CẦN THUỘC", 14, True, before=14, after=6, keep_next=True)
    bang(doc, ["Mục", "Số liệu"], [list(x) for x in SO_LIEU], [3.8, 12.7])

    for so_phan, (tieu_de, nguoi, dan, cau) in enumerate(PHAN, start=1):
        p = para(doc, tieu_de, 14, True, before=16, after=2, keep_next=True)
        if so_phan > 0:
            p.paragraph_format.page_break_before = True
        para(doc, "Người trả lời: " + nguoi, 12, False, True, after=2, keep_next=True)
        para(doc, dan, 12, False, True, after=8, keep_next=True)
        for i, (q, a) in enumerate(cau, start=1):
            pq = para(doc, "", 13, before=6, after=2, keep_next=True)
            font_run(pq.add_run(f"Câu {so_phan}.{i}. "), 13, True, color=(0x1F, 0x3A, 0x7A))
            font_run(pq.add_run(q), 13, True)
            doan = a if isinstance(a, list) else [a]
            for j, d in enumerate(doan):
                pa = para(doc, "", 13, after=2, indent=0.5, keep_next=(j < len(doan) - 1))
                pa.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                if j == 0:
                    font_run(pa.add_run("Gợi ý: "), 13, False, True)
                font_run(pa.add_run(d), 13)

    doc.save(out)
    tong = sum(len(c) for *_, c in PHAN)
    print(f"Da ghi {out}: {tong} cau hoi")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1])
