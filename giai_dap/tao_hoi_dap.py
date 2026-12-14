"""Tạo giai_dap/GiaiDap_ThacMac.docx: các câu hỏi nhóm đã thắc mắc khi thiết kế mạch NILM (4–6/12/2026).

Chạy:  py -3.11 giai_dap/tao_hoi_dap.py   (cần python-docx)

Nội dung viết trong danh sách DOC bên dưới. Cú pháp mỗi phần tử:
  ("h1", tiêu đề nhóm)            ("q", câu hỏi, ngày hỏi)        ("p", đoạn văn)
  ("b", gạch đầu dòng)            ("b2", gạch đầu dòng cấp 2)     ("code", sơ đồ chữ, giữ nguyên khoảng trắng)
  ("table", [tiêu đề cột], [[ô, ...], ...], [độ rộng cm, ...])  ("note", ghi chú nhỏ)
Trong chữ: **in đậm**, `chữ kiểu mã`.
Sửa nội dung trong script này rồi chạy lại, không sửa thẳng file docx.
"""
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

OUT = Path(__file__).with_name("GiaiDap_ThacMac.docx")
FONT, MONO = "Arial", "Consolas"
BLUE = RGBColor(0x1F, 0x3A, 0x5F)
GREY = RGBColor(0x59, 0x59, 0x59)

DOC = [
    # ------------------------------------------------------------------------------------------------------------
    ("h1", "A. Biến áp, GND và an toàn điện"),
    ("q", "Tại sao phải dùng 2 biến áp 9 VAC?", "5/12/2026 (2 lần) và 6/12/2026"),
    ("p", "**Tóm tắt:** mỗi biến áp làm một việc. T1 chỉ đo áp, gần như không có dòng chạy qua nên sóng ra sạch. "
          "T2 chỉ cấp nguồn. Nếu dùng chung một biến áp, dòng nạp tụ của khối nguồn làm méo chính điện áp đang đo."),
    ("b", "**Méo sóng áp.** [Có khả năng cao] Cầu diode cùng tụ 2200 µF không lấy dòng đều theo hình sin. Nó chỉ lấy "
          "dòng thành các xung ngắn ở gần đỉnh sóng (mỗi nửa chu kỳ khoảng 1–2 ms), lớn gấp nhiều lần dòng trung bình. "
          "Xung này chạy qua điện trở cuộn dây làm đỉnh sóng bị bẹt. ADC đo đúng sóng đã bẹt, nên V_rms đo được thấp "
          "hơn thật và sóng có thêm hài."),
    ("b", "**Sai P và Q.** P = trung bình (v · i), nên v sai thì P sai theo. Q được tính bằng cách lấy V trễ 1/4 chu kỳ, "
          "chỉ đúng khi V là sóng sin. ΔP và ΔQ lại là 2 đặc trưng chính của kNN. Mức bẹt còn đổi theo dòng mạch tiêu "
          "thụ (OLED, ghi flash) và theo lưới, nên hiệu chuẩn một lần không bù hết. Mốc 1 chỉ cho phép P lệch ≤ 5 % so với PZEM."),
    ("b", "**Vướng chuyện nối GND.** Cuộn đo cần một đầu nối GND làm mốc (câu 2). Cuộn đi vào cầu 4 diode thì cấm nối "
          "GND (câu 3). Một cuộn không làm được cả hai việc. Chỉnh lưu nửa sóng (cách của đặc tả gốc, biến áp 9-0-9 V) "
          "thì nối GND được, nhưng lõi thép bị từ hóa một chiều và gợn lớn gấp đôi."),
    ("b", "**OpenEnergyMonitor đã gặp đúng chuyện này** (docs/00, tài liệu [3]): lấy nguồn từ chính biến áp đo áp làm "
          "xấu tín hiệu áp và số đo công suất thực. Mạch emonTx của họ dùng 1 biến áp vì tiêu thụ rất ít; mạch mình kéo "
          "50–100 mA."),
    ("p", "**Các cách khác và vì sao không chọn:**"),
    ("table", ["Cách", "Vì sao không dùng"], [
        ["Đo áp bằng cầu điện trở nối thẳng 220 V, bỏ T1",
         "GND của mạch nằm ở điện thế lưới. Cắm laptop qua UART hoặc ST-Link là nguy hiểm cho người và máy. [Chắc chắn]"],
        ["Cấp nguồn bằng tụ giảm áp, bỏ T2", "Không cách ly lưới, cùng lý do trên. [Chắc chắn]"],
        ["Module nguồn AC-DC (HLK-PM01), module đo áp (ZMPT101B)",
         "Là module, thầy yêu cầu hạn chế. Nguồn xung còn gây nhiễu ADC."],
        ["1 biến áp có 2 cuộn thứ cấp riêng",
         "Tốt hơn 1 cuộn, nhưng vẫn chung cuộn sơ cấp và lõi nên sụt áp do tải vẫn lọt sang cuộn đo. Loại nhỏ khó mua. [Ước đoán]"],
    ], [6.0, 11.0]),
    ("p", "**Cái giá:** T1 tốn thêm khoảng 58.000 đ mỗi bộ (khoảng 11 % chi phí một bộ) và chiếm chỗ trên mạch. "
          "**Cái được:** sóng áp sạch nên đo P, Q đúng hơn; T1 chạy gần như không tải nên sai số tỉ số và lệch pha nhỏ, "
          "đúng nguyên lý biến điện áp đo lường; 2 biến áp cùng loại nên chỉ mua một mã hàng, hỏng con nào đổi chéo được."),
    ("p", "**Tự kiểm chứng:** trong Proteus, cho T2 tải 100 mA (điện trở 50 Ω ở +5V) thì thứ cấp T2 tụt xuống, còn thứ "
          "cấp T1 vẫn khoảng 10,9 V, không đổi."),

    ("q", "Biến áp ra 9 VAC, sao một đầu thứ cấp T1 lại nối GND? Như vậy có hư mạch DC hay chết vi điều khiển không?",
     "5/12/2026 (nhiều lần) và 6/12/2026"),
    ("p", "**Không hư.** [Chắc chắn] Nối 1 đầu cuộn dây xuống GND chỉ là chọn mốc 0 V. Dòng điện chỉ chạy khi có vòng kín."),
    ("code", "              T1 (2 cuộn dây tách rời nhau)\n"
             "  L_F ──┐ ║ ┌── chân 3 (V_SEC) ──R1 180k──┬── ADC_V → PA0\n"
             "  220 V │ ║ │                            │\n"
             "  N ────┘ ║ └── chân 4 ── GND           R2 12k\n"
             "                           │             │\n"
             "                           │           VMID_V ≈ 1,61 V  (R5 lên 3V3, R6 xuống GND)\n"
             "                           │             │\n"
             "                           └── C3 100 µF ┘"),
    ("b", "**“9 VAC” là điện áp giữa 2 chân của cuộn thứ cấp**, không phải so với GND. Cuộn thứ cấp cách ly hoàn toàn "
          "với lưới, nên trước khi nối vào mạch thì câu hỏi “chân 4 bao nhiêu volt so với GND” không có đáp án."),
    ("b", "**GND không phải “phía DC”.** GND chỉ là điểm ta chọn làm mốc 0 V. Mọi điện áp, AC hay DC, đều đo so với nó. "
          "Ngay ở PA0 đã có cả mức một chiều khoảng 1,5 V lẫn sóng xoay chiều."),
    ("b", "**Sau khi nối:** chân 4 là 0 V (đường thẳng), chân 3 dao động ±15,5 V quanh 0 (lưới 220 V). Giữa 2 chân "
          "vẫn đúng 9–11 VAC như cũ; ta chỉ chọn chân nào làm mốc."),
    ("b", "**Ví dụ 2 cục pin:** nối cực âm của pin B vào cực âm của pin A thì không có gì xảy ra, vì không có vòng kín. "
          "Vòng kín duy nhất qua T1 là: chân 3 → R1 → R2 → VMID_V → C3 → GND → chân 4, dòng chỉ khoảng 0,06 mA."),
    ("b", "**Vì sao bắt buộc phải nối:** nếu để hở thì vòng trên bị hở, không có tín hiệu, và cuộn dây “trôi” so với "
          "GND khiến ADC đọc ra số rác (nhiễu 50 Hz lọt qua điện dung giữa 2 cuộn)."),
    ("b", "**Chân ADC không bao giờ thấy áp âm:** R1, R2 thu nhỏ sóng 16 lần, VMID_V nâng mức giữa lên. ADC_V nằm trong "
          "0,54–2,48 V ở lưới 220 V, và 0,27–2,75 V ở ca xấu nhất (thứ cấp 14 V). Lúc mới cấp điện, VMID chưa lên, dòng "
          "vào chân tối đa chỉ khoảng 86 µA."),
    ("b", "**An toàn vì có cách ly:** GND của mạch không dính gì tới L, N hay dây đất. Cục sạc điện thoại cũng vậy: "
          "cực âm USB mà tay ta chạm vào là phía thứ cấp của biến áp. Mạch emonTx V3 (OpenEnergyMonitor) nối đúng như "
          "vậy: “The transformer is ground referenced, the other side referenced to 1.65 V”."),
    ("p", "**Khi nào mới hỏng:**"),
    ("b", "Nối thẳng chân 3 của T1 vào chân ADC, không qua R1, R2: chân chip phải chịu ±15–20 V."),
    ("b", "Nguồn tín hiệu không cách ly với lưới (phân áp thẳng từ 220 V, nguồn tụ giảm áp)."),
    ("b", "**Lắp T1 ngược** (cuộn 220 V cắm vào chỗ của cuộn 9 V). Đây là rủi ro thật. Cách phòng: trước khi hàn, đo "
          "điện trở 2 cuộn (cuộn 220 V lớn hơn nhiều) và đối chiếu với bản in 1:1."),
    ("b", "Nối một đầu thứ cấp của **T2** xuống GND (câu 3)."),
    ("p", "**Kiểm tra bằng đồng hồ:** chân 4 của T1 với GND phải 0 Ω. Khi cấp điện, đo AC giữa TP1 và TP3 khoảng 0,7 V."),

    ("q", "Hai biến áp cùng vào 220 VAC, sao T1 ghi V_SEC / GND còn T2 ghi AC1 / AC2? Nối T2 xuống GND thì sao?",
     "5/12/2026"),
    ("b", "Hai biến áp **giống hệt nhau**, đều có 2 chân thứ cấp, không chân nào là “0 VAC” (chỉ loại có điểm giữa như "
          "9-0-9 V mới có). Tên net trong schematic đặt theo **cách mạch nối** vào 2 chân đó."),
    ("b", "**T1 (đo):** chân 4 nối cố định xuống GND nên một chân đứng yên (GND), một chân dao động (V_SEC)."),
    ("b", "**T2 (nguồn):** cầu diode luân phiên kéo từng chân về khoảng −0,7 V, không chân nào đứng yên, nên gọi AC1, AC2:"),
    ("code", "Nửa chu kỳ 1: D1, D4 dẫn → AC2 bị kéo về khoảng −0,7 V, AC1 đẩy dòng lên VRAW\n"
             "Nửa chu kỳ 2: D2, D3 dẫn → AC1 bị kéo về khoảng −0,7 V, AC2 đẩy dòng lên VRAW"),
    ("b", "**Nếu AC2 chạm GND:** ở nửa chu kỳ AC1 âm, D3 dẫn và tạo vòng GND → D3 → AC1 → cuộn dây → AC2 = GND, tức "
          "cuộn thứ cấp bị chập qua một diode. Mô phỏng cho thấy T2 chịu 1,1 A RMS (gấp 5,5 lần định mức), nhưng sơ cấp "
          "chỉ khoảng 47 mA nên **cầu chì 0,2 A không đứt**, và +5V vẫn đủ nên nhìn bên ngoài không thấy lỗi."),
    ("b", "**Kiểm tra trước khi cắm điện:** đo AC1 và AC2 với GND. Ở thang diode, một chiều chỉ khoảng 0,5–0,6 V (qua "
          "D3 hoặc D4) là bình thường. Gần 0 Ω là chập: không cắm điện."),
    ("b", "**Vì sao không chỉnh lưu T1 cho giống T2:** NILM cần dạng sóng áp thật (cả nửa âm và pha) để tính P, Q và hài. "
          "Chỉnh lưu sẽ lật nửa âm lên và làm mất thông tin pha."),
    ("b", "**Phía 220 V:** T1 nối N, L_F còn T2 nối L_F, N (ngược thứ tự). Với T2 không sao vì cầu diode không quan tâm "
          "chiều. Với T1, nối ngược chỉ làm sóng đảo dấu. Biến áp rẻ không đánh dấu chiều cuộn dây, nên dấu được xác "
          "định lúc hiệu chuẩn: đo tải điện trở, nếu P ra âm thì đảo dấu trong firmware."),

    ("q", "GND của mạch có tách khỏi dây N (dây nguội) không, hay nối chung hết?", "5/12/2026"),
    ("b", "**Có tách.** [Chắc chắn] N và GND là 2 net khác nhau, chỉ liên hệ qua từ trường của biến áp, không có dây nối. "
          "Mạch in giữ khoảng cách ≥ 6 mm giữa vùng 220 V và vùng hạ áp, có luật DRC riêng."),
    ("b", "**Tuyệt đối không nối N với GND.** Dây N chỉ được nối đất ở trạm biến áp, không phải 0 V của mạch. Nối vào thì "
          "GND của STM32 mang điện lưới: chạm vào bị giật, cắm laptop thì hỏng máy."),
    ("b", "Điện trở R91 100 MΩ nối N với GND chỉ có trong file mô phỏng (câu 20), mạch thật không có."),
    ("b", "**Kiểm tra:** đo điện trở giữa chân sơ cấp và chân thứ cấp của mỗi biến áp ở thang lớn nhất: phải không thông."),

    ("q", "Biến áp ghi 2 hàng chân cách 21 mm, sao trên PCB đo ra 25 mm?", "6/12/2026"),
    ("b", "**Lỗi của footprint cũ.** [Chắc chắn] Lúc vẽ chưa có ảnh của shop, nên footprint được đoán theo mẫu EI38 của "
          "KiCad (2 hàng chân cách 25 mm), và còn đoán sai rằng hàng 5 chân là cuộn 220 V."),
    ("b", "**Theo ảnh shop:** thân 30 × 35 mm, cao 32 mm; 2 hàng chân cách 21 mm; hàng 3 chân (cuộn dây đỏ) là 220 V; "
          "hàng 5 chân bước 5 mm (cuộn xanh) là 9 V. [Có khả năng cao, chưa đo trên biến áp thật]"),
    ("b", "**Đã sửa ngày 6/12/2026:** footprint mới `Transformer_EI35_2x5_P5.0mm_R21mm`, pad hình oval để chịu được lệch "
          "(2 hàng cách 21–22,4 mm), thêm vòng cấm đồng quanh các chân giữa của hàng 9 V. Mạch in tạo lại: ERC, DRC 0 lỗi, "
          "không cần dây nối; dây 220 V nhóm vẽ tay giữ nguyên."),
    ("b", "**Còn phải đo biến áp thật trước khi ủi:** khoảng cách 2 hàng, vị trí 3 chân hàng 220 V, điện trở 2 cuộn, và "
          "chân giữa hàng 220 V có thông với cuộn dây không. Nếu chân giữa đó có điện thì dây N của T1 (đang chỉ cách "
          "0,55–1,05 mm) phải sửa trước khi ủi; việc này cần cả nhóm đồng ý."),
    ("b", "**Cách khoan:** đặt biến áp thật lên bản in để đánh dấu từng chân rồi mới khoan, đừng khoan theo chấm tâm."),

    ("q", "Biến áp ghi 9 VAC, sao mô phỏng ra 10,9–11 V?", "5/12/2026"),
    ("b", "“9 VAC 200 mA” nghĩa là ra **9 V khi chạy đủ tải 200 mA**. Không tải thì không có sụt áp trên cuộn dây nên "
          "điện áp cao hơn; biến áp nhỏ 1,8 VA thường chênh 20–40 %. T1 gần như không tải nên có thể ra khoảng 10,5–13 V. "
          "[Ước đoán]"),
    ("b", "Con số 10,9 V trong mô phỏng là do mô hình được đặt sẵn để ra 11 V khi không tải (LS = 0,125 H), không phải số đo."),
    ("b", "**Khi có biến áp thật:** đo điện trở 2 cuộn (nhập RP, RS), điện áp thứ cấp không tải và điện áp lưới cùng lúc "
          "(đọc trên PZEM cho an toàn), rồi tính LS = 50 H × (V_sec / V_lưới)²."),
    ("table", ["V_sec không tải (quy về lưới 220 V)", "Khi lưới lên 242 V", "Cần làm"], [
        ["≤ 12,7 V", "Vẫn cách mép ADC ≥ 0,3 V", "Giữ nguyên"],
        ["12,7–15,5 V", "Chưa cắt ngọn nhưng sát mép", "Nên đổi R1 lên 220 kΩ"],
        ["> 15,5 V", "Bị cắt ngọn ở mép 0 V", "Phải đổi R1"],
    ], [6.0, 6.0, 5.0]),
    ("b", "Biên độ chính xác không cần mô phỏng khớp, vì hệ số đổi ra volt (KV) được hiệu chuẩn với PZEM ở Mốc 1."),

    # ------------------------------------------------------------------------------------------------------------
    ("h1", "B. Đo dòng bằng SCT-013"),
    ("q", "Dùng gì để nối SCT-013? SCT là jack cắm, sao bản vẽ lại là domino? Đầu chuyển jack sang domino gắn vào đâu?",
     "5/12/2026"),
    ("b", "Ngày 5/12 nhóm chốt **giữ nguyên jack 3,5 mm của SCT-013** và nối vào mạch qua đầu chuyển “Jack 3,5 mm cái "
          "sang domino 3 cực” (mua riêng, có trong BOM)."),
    ("b", "Schematic chỉ vẽ cái hàn lên mạch: domino **J2** (KF301, chân 1 = CT_P, chân 2 = VMID_I) ở mép trên mạch. "
          "Đầu chuyển nằm ngoài mạch nên không có ký hiệu."),
    ("code", "SCT-013 (jack đực) → cắm vào đầu chuyển (jack cái + 3 ốc)\n"
             "   ốc L (tip)    ── dây ngắn ──► J2 chân 1 (CT_P)\n"
             "   ốc R (ring)      bỏ trống\n"
             "   ốc G (sleeve) ── dây ngắn ──► J2 chân 2 (VMID_I)"),
    ("b", "**Vì sao không hàn jack lên mạch:** jack 3,5 mm hàn mạch mỗi loại xếp chân một kiểu, chân dẹt, khó khoan và ủi "
          "trên phíp 1 mặt. Domino chân tròn thì chắc chắn lắp được. Đầu chuyển hỏng thì cắt jack của CT ra, bắt thẳng "
          "dây vào J2, không phải sửa mạch."),
    ("b", "**Dây nối:** cỡ 0,3–0,5 mm², dài 5–15 cm, xoắn 2 dây vào nhau để bớt nhiễu; cố định đầu chuyển vào hộp."),
    ("b", "**Đo trước khi bắt dây:** cắm jack CT vào đầu chuyển, đo Ω giữa các cặp ốc. Cặp thông nhau (vài chục đến hơn "
          "100 Ω) là 2 đầu cuộn dây CT. [Ước đoán về giá trị]"),
    ("b", "**An toàn:** cắm jack và bắt dây vào J2 **trước**, rồi mới kẹp CT quanh dây có tải; tháo thì gỡ kẹp trước, rút "
          "jack sau. CT ngõ ra dòng mà bị hở mạch khi đang có dòng có thể sinh điện áp cao. [Có khả năng cao]"),

    ("q", "Muốn đo thì cắm nguồn vào ổ cần đo rồi kẹp SCT vào dây pha, đúng không?", "5/12/2026"),
    ("code", "Ổ tường ──dây nguồn──┬── (tách lõi L) ── SCT kẹp ──► Ổ kéo dài ──► các tải cần đo\n"
             "                     │\n"
             "                     └── J1 của mạch (L, N): cấp nguồn cho mạch + đo áp"),
    ("b", "Đúng. J1 lấy L, N từ cùng đường điện với tải, vì áp và dòng phải cùng một đường dây thì P mới đúng."),
    ("b", "SCT kẹp quanh **1 lõi dây L**. Chỉ lột vỏ ngoài của dây đôi, không lột lớp cách điện của lõi L. Kẹp cả L lẫn N "
          "thì dòng đi và dòng về triệt tiêu, đọc ra 0."),
    ("b", "Nếu J1 lấy điện ở phía sau CT thì CT đo luôn dòng của chính mạch (khoảng 2 W), nhỏ hơn ngưỡng 20 W nên không "
          "ảnh hưởng nhận dạng."),
    ("b", "Gói tất cả vào **1 hộp kín**: bên ngoài chỉ còn phích cắm và ổ cắm."),

    ("q", "ADC_I không phải là đo dòng à? Sao lại đặt đầu đo điện áp?", "5/12/2026"),
    ("b", "ADC của STM32 chỉ đọc được điện áp (0–3,3 V). “ADC_I” là **tên dây**, nghĩa là tín hiệu đưa vào ADC của kênh "
          "dòng. Điện áp trên dây này tỉ lệ với dòng tải. [Chắc chắn]"),
    ("code", "Dòng tải 10 A RMS ─÷2000─► 5 mA RMS ─×180 Ω─► 0,9 V RMS (±1,27 V đỉnh)\n"
             "                     ─+VMID_I─► ADC_I = 1,65 ± 1,27 V"),
    ("table", ["Dòng tải", "Dòng thứ cấp CT", "Áp đỉnh trên burden R3", "ADC_I"], [
        ["0 A", "0", "0", "1,65 V (đường thẳng)"],
        ["0,09 A (tải 20 W)", "43 µA", "±11 mV", "1,639–1,661 V"],
        ["10 A", "5 mA", "±1,27 V", "0,378–2,922 V"],
    ], [4.0, 4.0, 4.5, 4.5]),
    ("b", "Firmware đổi ngược lại: I = (mã ADC − mã giữa) × 0,806 mV ÷ 180 Ω × 2000 ≈ (mã ADC − mã giữa) × 8,96 mA. "
          "Hệ số này (KI) sẽ được hiệu chuẩn lại bằng PZEM ở Mốc 1."),
    ("b", "Đầu đo dòng đặt trên dây ADC_I chỉ đo dòng chảy vào chân ADC (cỡ pA), không liên quan tới dòng tải."),

    # ------------------------------------------------------------------------------------------------------------
    ("h1", "C. Hai phương án: SCT-013 và PZEM"),
    ("q", "Mạch hiện tại là gộp 2 phương án đúng không? Dùng 2 cái để đo thì nối 1 hay cả 2?", "5/12/2026"),
    ("p", "Đúng, mạch in là **một bản dùng chung cho cả hai phương án**. [Chắc chắn]"),
    ("table", ["Phần", "Linh kiện"], [
        ["Chung (lắp ở cả hai)", "J1, F1, RV1 (vào 220 V); T2, D1–D4, C1, U1 (nguồn); Blue Pill, OLED (J7), 2 nút, pin CR2032, UART (J6)"],
        ["Riêng phương án chính (mạch đo tự làm)", "T1, R1, R2, C9, D5, D6, R5, R6, C3 (đo áp); J2, R3, R4, C10, D7, D8, R7, R8, C4 (đo dòng)"],
        ["Riêng phương án dự phòng (PZEM)", "J3 (đưa 220 V sang PZEM), J5 (cổng TTL tới PB10, PB11); CT của PZEM nối thẳng vào PZEM"],
    ], [5.5, 11.5]),
    ("b", "**Lúc hiệu chuẩn (trước Mốc 1, 8/12):** lắp cả hai. CT của PZEM và SCT-013 kẹp chung trên dây L, cùng chiều mũi "
          "tên. Firmware chạy cả T_Measure (mạch tự làm) và T_Pzem (đọc PZEM khoảng 1 lần/giây) rồi gửi cả hai qua UART "
          "để so. Tiêu chí: P lệch ≤ 5 %."),
    ("b", "**Hai biến áp T1, T2:** hàn cả hai; sơ cấp mắc song song trên L_F và N, đã nối sẵn trên mạch in."),
    ("b", "**Sau Mốc 1:** đạt thì dùng mạch tự làm (PZEM tháo hay để lại đều được); không đạt thì chỉ dùng PZEM."),
    ("b", "Firmware: cả hai nguồn dữ liệu đổ vào cùng cấu trúc `MeasFrame`, nên phần NILM không phải sửa khi đổi phương án."),

    ("q", "Nếu có PZEM thì nối mạch như thế nào?", "5/12/2026"),
    ("code", "Phích cắm 220 V ──┬── L ──[CT PZEM]──[SCT-013]──► Ổ kéo dài (tải)\n"
             "                  │   N ─────────────────────────►\n"
             "                  └─► J1 (mạch NILM, cầu chì 0,2 A)\n"
             "                         ├─ J3 (L sau cầu chì, N) ──► PZEM: cực L, N (đo áp)\n"
             "                         └─ J5 (TTL) ──────────────► PZEM: 5V, RX, TX, GND\n"
             "                                    CT của PZEM ───► PZEM: cực CT"),
    ("table", ["J5", "Tín hiệu", "Cắm vào chân PZEM có nhãn"], [
        ["1", "+5V", "5V"],
        ["2", "← PB10 (TX của MCU)", "RX"],
        ["3", "→ PB11 (RX của MCU)", "TX"],
        ["4", "GND", "GND"],
    ], [2.0, 7.0, 8.0]),
    ("b", "**Trùng tên thì cắm vào nhau** (RX vào RX, TX vào TX): mạch in đã đảo TX/RX sẵn, đừng đảo thêm. Cắm theo "
          "nhãn, không theo vị trí."),
    ("b", "Dòng tải đi thẳng từ phích cắm ra ổ cắm, không chạy qua mạch in."),
    ("b", "Firmware (T_Pzem): USART3, 9600 baud 8N1, Modbus-RTU hàm 0x04, đọc thanh ghi từ 0x0000. Địa chỉ 0xF8 chỉ dùng "
          "được khi trên đường truyền có 1 PZEM."),
    ("b", "**An toàn:** phía đo của PZEM mang điện lưới. Mọi dây 220 V (J1, J3, chỗ tách dây L để kẹp CT) phải nằm trong "
          "hộp kín trước khi cắm điện."),

    ("q", "Nếu phương án 1 (SCT) đạt, bỏ PZEM thì bỏ linh kiện nào? Có phải vẽ lại mạch không?", "5/12/2026"),
    ("b", "Chỉ có **2 linh kiện** dành riêng cho PZEM: J3 (khoảng 1.700 đ) và J5 cùng dây bus 4 sợi (khoảng 3.800 đ). "
          "**Không cần vẽ lại mạch**, mạch in giữ nguyên. [Chắc chắn]"),
    ("b", "Khuyên: không hàn J3; J5 vẫn hàn để sau này cắm PZEM vào hiệu chuẩn lại. Firmware tắt T_Pzem."),
    ("b", "**Lưu ý:** J3 không hàn thì 2 pad của nó vẫn có 220 V (nằm trên đường L_F, N), nên phải nằm trong hộp kín."),
    ("b", "Nếu thầy hỏi về “tính đơn dụng”: cổng PZEM có chủ đích, để hiệu chuẩn (đồng hồ chuẩn) và làm phương án dự "
          "phòng, chi phí thêm khoảng 5.000 đ. Bản sản xuất hàng loạt thì bỏ 2 cổng này."),

    # ------------------------------------------------------------------------------------------------------------
    ("h1", "D. Linh kiện trên mạch"),
    ("q", "Fuseholder là gì?", "5/12/2026"),
    ("b", "Là **đế cầu chì**: phần giữ ống cầu chì trên mạch, để thay cầu chì mà không phải hàn."),
    ("b", "F1 dùng đế **BLX-B** (footprint `Fuseholder_5x20_BLX-B_P22.6mm`), hàn thẳng lên mạch, có nắp. Bên trong cắm "
          "ống cầu chì thủy tinh 5 × 20 mm, **0,2 A tác động nhanh (F)**. Đế chịu 250 VAC 6 A; dòng ngắt do ống quyết định."),
    ("b", "**Vì sao dùng đế:** dễ thay (đứt thì thay con 0,25 A dự phòng có trong BOM); nắp che phần kim loại 220 V; hàn "
          "thẳng ống thủy tinh dễ làm nứt ống vì nhiệt. [Chắc chắn]"),
    ("b", "Trước khi ủi: đo khoảng cách 2 chân của đế thật (footprint đang để 22,6 mm). Đế thay thế: PTF-77B."),

    ("q", "Hai chân nút BTN không cần điện trở à?", "6/12/2026"),
    ("b", "**Không cần điện trở ngoài.** [Chắc chắn] Nút vẫn có điện trở kéo lên, nhưng là loại có sẵn trong STM32 "
          "(30–50 kΩ, thường khoảng 40 kΩ), và firmware phải bật nó."),
    ("b", "Mạch: PB12 (Học) và PB13 (Chọn) nối qua nút xuống GND; mỗi chân có tụ 100 nF (C7, C8) song song với nút."),
    ("b", "**Phải nhớ:** CubeMX mặc định để chân EXTI ở “No pull-up and no pull-down”. Cấu hình đúng cho PB12, PB13: "
          "GPIO_EXTI, Falling edge, **Pull-up**. Quên thì chân thả nổi, nút không nhận hoặc ngắt nhảy lung tung."),
    ("b", "**Không cần điện trở nối tiếp:** nút hàn ngay trên mạch, cách Blue Pill vài cm, không có dây dài dễ dính tĩnh điện."),
    ("b", "**Chống dội:** 40 kΩ × 100 nF ≈ 4 ms. Tiếp điểm nảy dưới 1 ms thì tụ chỉ kịp nạp dưới 1 V, chưa tới ngưỡng, "
          "nên không sinh thêm ngắt. Nhả nút thì chân lên mức cao sau 2–4 ms; chân vào có Schmitt trigger nên cạnh chậm "
          "vẫn đọc đúng. Firmware vẫn nên bỏ qua các ngắt trong 20–50 ms sau lần nhấn đầu. [Có khả năng cao]"),
    ("b", "Khi nhấn, tụ 100 nF xả thẳng qua tiếp điểm (chỉ khoảng 0,5 µJ), với nút 6 mm thường thì không sao."),
    ("b", "Muốn nút chạy được mà không phụ thuộc firmware thì thêm 2 điện trở 10 kΩ kéo lên 3,3 V, nhưng phải đi dây lại. "
          "Không cần thiết."),

    ("q", "Ở giữa mạch sao có thêm 3 cái via (TP1, TP2, TP3)? Nối trực tiếp luôn được không?", "6/12/2026"),
    ("b", "Đó **không phải via**: mạch 1 mặt không có via, mọi lỗ tròn đều là pad của linh kiện. Đây là 3 **điểm đo** "
          "(test point) có trong schematic từ đầu: TP1 (ADC_V), TP2 (ADC_I), TP3 (GND). [Chắc chắn]"),
    ("b", "Dây đã nối thẳng rồi: TP1 và TP2 nằm ngay trên đường dây tới PA0, PA1, không phải đường rẽ nhánh. TP3 nằm "
          "trong vùng đồng GND."),
    ("b", "**Công dụng:** cắm que đồng hồ khi cấp điện lần đầu. TP1 khoảng 1,51 V, TP2 khoảng 1,65 V, đo so với TP3. Sai "
          "thì biết ngay lỗi ở khối đo trước khi nghi tới firmware. (README mạch mục 6 đang ghi TP1 khoảng 1,55 V là số cũ.)"),
    ("b", "Không tốn linh kiện (chỉ là pad trống, không có trong BOM), không ảnh hưởng tín hiệu (điện dung dưới 1 pF)."),
    ("b", "Bỏ được, nhưng khi đó phải đo ở chân PA0, PA1 của Blue Pill, khó chạm và dễ trượt sang chân bên cạnh. Nên giữ."),

    ("q", "Phân tích lại các tụ, điện trở, diode: tại sao dùng, tại sao chọn giá trị đó? Có dùng zener không?", "5/12/2026"),
    ("p", "Bảng đầy đủ cho từng linh kiện nằm trong file **LinhKien_GiaiThich.xlsx** cùng thư mục (sheet LinhKien), kèm "
          "sheet TinhToan có công thức để thử đổi giá trị. Những điểm chính:"),
    ("b", "**Bảo vệ chân ADC chính là điện trở nối tiếp** R1 180 kΩ và R4 10 kΩ: giữ dòng lỗi ≤ khoảng 2 mA, dưới 5 mA "
          "chân chip chịu được. 1N4148 (D5–D8) chỉ là bảo vệ phụ, vì nó dẫn ở khoảng 0,6 V, ngang diode có sẵn trong chip."),
    ("b", "**C9, C10 đổi sang tụ film polyester 10 nF ±5 %** (2A103J) thay cho tụ gốm, để 2 kênh lệch pha ít (khoảng "
          "0,34°) và ít trôi theo nhiệt. Tụ gốm X7R có thể làm lệch tới khoảng 0,72°."),
    ("b", "**Thời gian giữ nguồn khi mất điện:** tính tay khoảng 40–44 ms, mô phỏng 54–60 ms. Nhóm quyết định đo thật khi "
          "hệ thống chạy rồi hiệu chỉnh."),
    ("b", "**Không dùng zener ở đâu cả:** ở chân ADC, zener 3,3 V có đầu gối mềm, rò từ khoảng 2,5–2,8 V nên làm méo đỉnh "
          "sóng; ở nguồn, ổn áp zener tốn điện và kém ổn định hơn 7805; ở CT, R4 và diode kẹp đã đủ. [Có khả năng cao]"),

    # ------------------------------------------------------------------------------------------------------------
    ("h1", "E. Phần mềm"),
    ("q", "Chạy kNN trên MCU được không?", "4/12/2026"),
    ("p", "**Có, và còn dư nhiều tài nguyên.** [Chắc chắn] Phần khó của kNN là chọn đặc trưng tốt, không phải sức tính của MCU."),
    ("table", ["Hạng mục (16 thiết bị × 8 mẫu × 5 đặc trưng)", "Cần", "Có trên STM32F103C8"], [
        ["RAM cho thư viện mẫu", "khoảng 1,5 KB", "20 KB"],
        ["Flash lưu thư viện", "2 trang × 1 KB", "64 KB"],
        ["Thời gian một lần nhận dạng", "khoảng 0,1 ms (640 phép trừ–nhân–cộng)", "cho phép 2 s"],
    ], [7.0, 5.5, 4.5]),
    ("b", "Mỗi thiết bị cần **nhiều mẫu** (ví dụ 8) thì mới là kNN; chỉ 1 vector mỗi thiết bị là so với tâm cụm."),
    ("b", "Cần thêm **2 trang flash riêng** cho thư viện; 4 trang xoay vòng đã dành cho bản ghi kWh."),
    ("b", "Khi thử tổ hợp 2 thiết bị, chỉ dùng ΔP và ΔQ vì chúng cộng được với nhau; hài và tỉ số dòng khởi động thì không."),
    ("b", "Giới hạn đặc trưng sau chuẩn hóa trong ±4095 để tổng bình phương khoảng cách không tràn số 32 bit."),
    ("b", "kNN chỉ chạy khi có sự kiện bật/tắt, không chạy theo từng mẫu ADC."),
    ("b", "**Kiểm tra:** biên dịch đúng file C trên laptop, chạy trên dữ liệu đã thu, so nhãn với scikit-learn; phải khớp "
          "100 % rồi mới nạp lên mạch."),

    # ------------------------------------------------------------------------------------------------------------
    ("h1", "F. Mô phỏng"),
    ("q", "Có mô phỏng mạch trên Proteus được không?", "5/12/2026"),
    ("b", "**Được, cho phần analog.** Máy đã có Proteus 8.15, thư viện đủ linh kiện chính."),
    ("b", "Hạn chế: phải vẽ lại (Proteus không mở file KiCad); chạy chung STM32 72 MHz với mạch 50 Hz rất chậm; chưa chắc "
          "mô hình STM32 chạy đúng ADC kép, DMA, TIM3; không có mô hình SCT-013 (thay bằng nguồn dòng sin, 7,07 mA đỉnh "
          "ứng với 10 A); biến áp phải tự nhập thông số."),
    ("b", "Chia 3 file: kênh áp, khối nguồn, kênh dòng. Hướng dẫn vẽ ở `docs/03_HuongDan_MoPhong_Proteus.md`. Số kỳ vọng "
          "chạy bằng ngspice (`sim/ngspice/`). Ba project KiCad mô phỏng ở `sim/kicad/` (mở schematic → Inspect → Simulator). "
          "Kết quả lưu ở `sim/ket_qua/`."),
    ("b", "Firmware thì thử trên Blue Pill thật, không thử trong Proteus."),

    ("q", "Mô phỏng hiện tại đã đúng chưa?", "5/12/2026"),
    ("b", "**Đúng với mô hình:** 3 file KiCad chạy hết thời gian mô phỏng, ERC 0 lỗi, 16/16 phép thử khớp bảng kỳ vọng, "
          "khớp tính tay (lọc RC 2,02°, VMID_V 1,608 V, biên độ ADC). Bản Proteus của nhóm: 21/21 kết quả khớp ngspice."),
    ("b", "**Netlist khớp mạch chính:** so tự động 61 chân giữa 3 file mô phỏng và schematic chính. Chỉ khác ở chỗ cố ý: "
          "ESR thêm cho ngspice chạy được, T1 nối trước cầu chì, cuộn T1 đảo đầu (chỉ đổi dấu P)."),
    ("b", "**Chưa chắc giống mạch thật:** thông số biến áp là giả định (Lp 50 H, Rp 1 kΩ, Rs 5 Ω, 11 V không tải); 7805 "
          "mô hình sụt áp 2 V; biến dòng là nguồn dòng lý tưởng; linh kiện lấy đúng giá trị danh định."),
    ("b", "Phép kiểm cuối cùng là **Mốc 1 (8/12)**: so P với PZEM trên tải thật."),

    ("q", "R91 100 MΩ trong file mô phỏng là gì?", "5/12/2026"),
    ("b", "Điện trở 100 MΩ nối dây N (phía 220 V) xuống GND. **Chỉ có trong mô phỏng, mạch thật không có và không được lắp.**"),
    ("b", "SPICE đo mọi điện áp so với GND, nên mỗi nút phải có đường dẫn điện về GND. Phía sơ cấp cách ly với thứ cấp "
          "nên L, N “lơ lửng”, ngspice báo lỗi ma trận suy biến. R91 cho N một điểm tựa."),
    ("b", "Chỉ có đúng 1 chỗ nối nên không có vòng kín, dòng qua R91 dưới 1 pA; giá trị bao nhiêu cũng không đổi kết quả. "
          "Chọn thật lớn để nhìn là biết không phải dây nối thật. Dòng bằng 0 cũng chính là bằng chứng phần cách ly đúng."),
    ("b", "Trong hướng dẫn Proteus, linh kiện này tên `SIM_RN`."),

    ("q", "V91 và V92 là gì?", "5/12/2026"),
    ("b", "Cả hai là nguồn áp chỉ có trong mô phỏng (các linh kiện đánh số 9x đều vậy)."),
    ("b", "**V91 là nguồn 0 V dùng làm ampe kế.** Nguồn 0 V giống hệt một đoạn dây, nhưng SPICE luôn tính dòng qua nguồn "
          "áp, nên đọc được dòng trên dây đó là `I(V91)`."),
    ("table", ["File", "V91 nằm ở đâu", "Mong đợi"], [
        ["01 Kênh áp", "Dây nối chân S2 của T1 xuống GND", "57 µA RMS + 8,4 µA DC: chứng minh nối GND không gây chập"],
        ["02 Khối nguồn", "Giữa cuộn thứ cấp T2 và AC1", "0,18 A RMS ở tải 100 mA; 1,1 A khi thử lỗi chạm AC2–GND"],
    ], [3.0, 6.0, 8.0]),
    ("b", "**V92 là nguồn 3,3 V thay cho LDO trên Blue Pill** (file 01 và 03): cấp cho bộ chia 10k/10k tạo VMID và cathode "
          "D5, D7. Đặt `dc=0` để thử trường hợp mất 3,3 V lúc vừa cấp điện."),

    ("q", "Trong Proteus, sao cầu chì bị đứt?", "5/12/2026"),
    ("b", "Biến áp `TRAN-2P2S` đang để thông số mặc định: LP = LS = 1 H, RP = RS = 1 mΩ. Khi đó dòng từ hóa khoảng "
          "311 / (2π × 50 × 1) ≈ 1 A đỉnh, gấp 5 lần cầu chì, và tỉ số 1:1 nên thứ cấp ra nguyên 220 V. Lúc đầu TR1 còn "
          "bị nối lưới vào cuộn thứ cấp."),
    ("b", "**Sửa:** LP = 50H, LS = 0.125H, hệ số ghép 0.999, RP = 1k, RS = 5 (RP, RS đo lại trên biến áp thật). Lưới vào "
          "cuộn sơ cấp. Thêm `SIM_RN` 100M từ N xuống GND. Một đầu thứ cấp TR1 nối GND. Sau khi sửa, dòng từ hóa khoảng "
          "20 mA và thứ cấp ra khoảng 11 V."),
    ("b", "Proteus phân biệt chữ hoa, chữ thường: `m` là mili, `M` là mega. Lật linh kiện thì dây đi theo chân cũ, nên "
          "phải gỡ dây, lật rồi nối lại."),

    ("q", "Sao một biến áp ra 10,9 V còn cái kia ra 6,x V?", "5/12/2026"),
    ("b", "Bản vẽ Proteus lúc đó nối điểm AC2 của TR2 xuống GND. D4 bị nối tắt, cầu chỉ còn chạy nửa sóng, D3 kẹp nửa âm "
          "nên giá trị RMS tụt còn khoảng 6,45 V. Đây đúng là lỗi nguy hiểm ở câu 3. [Chắc chắn]"),
    ("b", "Sửa xong, TR2 cũng ra khoảng 11 V vì 7805 chưa có tải (tụ C1 nạp đầy thì gần như không còn dòng)."),
    ("b", "Thêm tải 50 Ω ở +5V (100 mA) thì thứ cấp TR2 tụt xuống khoảng 9–10 V [Ước đoán], còn TR1 vẫn khoảng 10,9 V. "
          "Đây là hình ảnh rõ nhất cho lý do dùng 2 biến áp."),
    ("b", "Đồng hồ đo VRAW phải để DC VOLTMETER, vì VRAW là điện áp một chiều."),

    # ------------------------------------------------------------------------------------------------------------
    ("h1", "G. Tài liệu tham khảo"),
    ("q", "Mạch này tham khảo từ tư liệu nào? Có mạch nào người ta thiết kế giống vậy không?", "5/12/2026"),
    ("p", "Mạch **không chép nguyên một sơ đồ có sẵn nào**. Nó ghép từ các mẫu thiết kế phổ biến và datasheet, rồi tính "
          "lại cho STM32 3,3 V và các ràng buộc của thầy. Danh sách đầy đủ có link ở docs/00, mục 10 “Tài liệu tham khảo”."),
    ("table", ["Khối", "Nguồn chính"], [
        ["Đo dòng (CT, burden, offset)", "OpenEnergyMonitor, “CT Sensors – Interfacing with an Arduino”"],
        ["Đo áp bằng biến áp", "OpenEnergyMonitor, “Measuring voltage with an AC-AC power adapter”; trang kỹ thuật emonTx V3"],
        ["Tính P, Q, PHASECAL", "Thư viện emonLib (calcVI) của OpenEnergyMonitor"],
        ["ADC của STM32", "Datasheet STM32F103x8 (DS5319), RM0008, AN3116 (chế độ ADC kép), AN2834 (độ chính xác ADC)"],
        ["Nguồn 7805", "Datasheet ST L78xx"],
        ["Chỉnh lưu cầu và tụ lọc", "Horowitz & Hill, The Art of Electronics, chương nguồn"],
        ["Thuật toán NILM", "G. W. Hart, “Nonintrusive Appliance Load Monitoring”, Proc. IEEE, 1992"],
        ["Quy trình thiết kế", "Bài giảng của thầy (Lecture 03, 08, 10)"],
    ], [5.0, 12.0]),
    ("b", "**Mạch giống nhất: emonTx V3** của OpenEnergyMonitor. Trang kỹ thuật ghi: “The transformer is ground referenced, "
          "the other side referenced to 1.65 V”, tức một đầu biến áp nối GND, giống mạch mình. "
          "https://docs.openenergymonitor.org/emontx3/technical.html"),
    ("b", "Trang hướng dẫn đo áp bằng adapter AC-AC vẽ 2 kiểu mắc, cùng nguyên lý thu nhỏ biên độ rồi nâng mức giữa lên "
          "nửa nguồn: https://docs.openenergymonitor.org/electricity-monitoring/voltage-sensing/"
          "measuring-voltage-with-an-acac-power-adapter.html"),
    ("b", "**Phần tự tính** (burden 180 Ω, phân áp 180k/12k, bộ lọc RC, lệch pha, thời gian giữ nguồn, cầu chì 0,2 A): bằng "
          "chứng là tính tay cộng mô phỏng ngspice, Proteus; sẽ kiểm lại bằng số đo thật ở Mốc 1."),

    # ------------------------------------------------------------------------------------------------------------
    ("h1", "Việc còn treo liên quan tới các câu hỏi trên"),
    ("b", "Đo biến áp thật trước khi ủi: khoảng cách 2 hàng chân, vị trí 3 chân hàng 220 V, điện trở 2 cuộn, chân giữa "
          "hàng 220 V có thông không, điện áp thứ cấp không tải (câu 5, 6)."),
    ("b", "Trước khi cắm điện lần đầu: đo AC1, AC2 của T2 với GND (không được gần 0 Ω), chân 4 của T1 với GND (0 Ω), sơ "
          "cấp với thứ cấp (không thông) (câu 2, 3, 4)."),
    ("b", "Firmware: bật Pull-up cho PB12, PB13 trong CubeMX (câu 14); chờ 2–3 s cho VMID ổn định rồi mới hiệu chuẩn offset."),
    ("b", "README mạch mục 6: sửa TP1 thành khoảng 1,51 V, VMID_V khoảng 1,61 V (câu 15)."),
    ("b", "Mốc 1 (8/12): hiệu chuẩn KV, KI, PHASECAL và dấu của P với PZEM trên tải điện trở (câu 3, 6, 9, 10)."),
]


# ---------------------------------------------------------------------------------------------------------------
def set_font(run, name=FONT, size=None, bold=None, italic=None, color=None):
    run.font.name = name
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), name)
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic
    if color is not None:
        run.font.color.rgb = color


def add_rich(par, text, size=None, base_bold=False):
    """Ghi chữ có **đậm** và `mã` vào đoạn."""
    for tok in re.split(r"(\*\*.+?\*\*|`.+?`)", text):
        if not tok:
            continue
        if tok.startswith("**"):
            set_font(par.add_run(tok[2:-2]), size=size, bold=True)
        elif tok.startswith("`"):
            set_font(par.add_run(tok[1:-1]), name=MONO, size=(size or 11) - 1)
        else:
            set_font(par.add_run(tok), size=size, bold=base_bold or None)


def shade(cell_or_par, hex_color, is_cell=True):
    el = cell_or_par._tc.get_or_add_tcPr() if is_cell else cell_or_par._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    el.append(shd)


def style_doc(doc):
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, side, Cm(2.0))
    st = doc.styles
    normal = st["Normal"]
    normal.font.name, normal.font.size = FONT, Pt(11)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    normal.paragraph_format.space_after = Pt(4)
    normal.paragraph_format.line_spacing = 1.15
    for name, size, before, after, color in (("Title", 20, 0, 6, BLUE), ("Heading 1", 15, 18, 6, BLUE),
                                             ("Heading 2", 12, 12, 4, BLUE)):
        s = st[name]
        s.font.name, s.font.size, s.font.bold, s.font.color.rgb = FONT, Pt(size), True, color
        rpr = s.element.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts")
            rpr.insert(0, rf)
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rf.set(qn(attr), FONT)
        for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
            if rf.get(qn(attr)) is not None:
                del rf.attrib[qn(attr)]
        pf = s.paragraph_format
        pf.space_before, pf.space_after, pf.keep_with_next = Pt(before), Pt(after), True
    for name in ("List Bullet", "List Bullet 2"):
        st[name].font.name, st[name].font.size = FONT, Pt(11)
        st[name].paragraph_format.space_after = Pt(3)


def add_footer(doc):
    p = doc.sections[0].footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run("Giải đáp thắc mắc – mạch NILM · Trang "), size=9, color=GREY)
    run = p.add_run()
    set_font(run, size=9, color=GREY)
    for tag, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), tag)
            run._r.append(fc)
        else:
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = text
            run._r.append(it)


def add_table(doc, head, rows, widths):
    t = doc.add_table(rows=1, cols=len(head))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, h in enumerate(head):
        c = t.rows[0].cells[i]
        c.text = ""
        add_rich(c.paragraphs[0], h, size=10, base_bold=True)
        shade(c, "D9E1F2")
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            add_rich(cells[i].paragraphs[0], v, size=10)
    # Word (fixed layout) đọc độ rộng ở tblGrid/gridCol, nên đặt cả cột lẫn từng ô
    for i, w in enumerate(widths):
        t.columns[i].width = Cm(w)
    small = len(t.rows) <= 8  # bảng ngắn: giữ nguyên khối, không tách sang 2 trang
    for r, row in enumerate(t.rows):
        for i, w in enumerate(widths):
            row.cells[i].width = Cm(w)
        for c in row.cells:
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(1)
                p.paragraph_format.line_spacing = 1.0
                if small and r < len(t.rows) - 1:
                    p.paragraph_format.keep_with_next = True
    # lặp hàng tiêu đề khi bảng sang trang
    trpr = t.rows[0]._tr.get_or_add_trPr()
    hdr = OxmlElement("w:tblHeader")
    hdr.set(qn("w:val"), "true")
    trpr.append(hdr)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def main():
    doc = Document()
    style_doc(doc)
    add_footer(doc)
    doc.core_properties.title = "Giải đáp thắc mắc khi thiết kế mạch NILM"

    p = doc.add_paragraph(style="Title")
    set_font(p.add_run("Giải đáp thắc mắc khi thiết kế mạch NILM"), size=20, bold=True, color=BLUE)
    intro = [
        "Tổng hợp các câu hỏi của nhóm từ 4/12 đến 6/12/2026, kèm câu trả lời. Số liệu đã cập nhật theo thiết kế ngày "
        "6/12/2026; chỗ nào lúc trả lời còn dùng số cũ thì ở đây đã ghi số mới.",
        "Mức tin cậy ghi trong ngoặc vuông: **[Chắc chắn]**, **[Có khả năng cao]**, **[Ước đoán]**.",
        "Lý do chọn từng tụ, điện trở, diode, cầu chì: xem file **LinhKien_GiaiThich.xlsx** cùng thư mục (có sheet tính "
        "toán với công thức để thử đổi giá trị).",
    ]
    for t in intro:
        add_rich(doc.add_paragraph(), t)

    questions = [(i, it[1]) for i, it in enumerate([x for x in DOC if x[0] == "q"], 1)]
    h = doc.add_paragraph(style="Heading 1")
    set_font(h.add_run("Danh sách câu hỏi"), size=15, bold=True, color=BLUE)
    has_q, cur = set(), None
    for item in DOC:
        if item[0] == "h1":
            cur = item[1]
        elif item[0] == "q":
            has_q.add(cur)
    qn_i = 0
    for item in DOC:
        if item[0] == "h1" and item[1] in has_q:
            group = item[1]
            gp = doc.add_paragraph()
            gp.paragraph_format.space_before = Pt(4)
            gp.paragraph_format.space_after = Pt(1)
            gp.paragraph_format.keep_with_next = True
            set_font(gp.add_run(group), size=10.5, bold=True)
        elif item[0] == "q":
            qn_i += 1
            lp = doc.add_paragraph()
            lp.paragraph_format.left_indent = Cm(0.6)
            lp.paragraph_format.space_after = Pt(0)
            set_font(lp.add_run(f"{qn_i}. {item[1]}"), size=10)
    assert qn_i == len(questions)

    qn_i = 0
    for item in DOC:
        kind = item[0]
        if kind == "h1":
            hp = doc.add_paragraph(style="Heading 1")
            set_font(hp.add_run(item[1]), size=15, bold=True, color=BLUE)
        elif kind == "q":
            qn_i += 1
            hp = doc.add_paragraph(style="Heading 2")
            set_font(hp.add_run(f"Câu {qn_i}. {item[1]}"), size=12, bold=True, color=BLUE)
            dp = doc.add_paragraph()
            dp.paragraph_format.space_after = Pt(4)
            set_font(dp.add_run(f"Hỏi ngày {item[2]}"), size=9.5, italic=True, color=GREY)
        elif kind == "p":
            add_rich(doc.add_paragraph(), item[1])
        elif kind in ("b", "b2"):
            add_rich(doc.add_paragraph(style="List Bullet" if kind == "b" else "List Bullet 2"), item[1])
        elif kind == "code":
            lines = item[1].split("\n")
            for k, line in enumerate(lines):
                cp = doc.add_paragraph()
                pf = cp.paragraph_format
                pf.space_before = Pt(4) if k == 0 else Pt(0)
                pf.space_after = Pt(4) if k == len(lines) - 1 else Pt(0)
                pf.line_spacing = 1.0
                pf.keep_with_next = k < len(lines) - 1
                pf.left_indent = Cm(0.3)
                shade(cp, "F2F2F2", is_cell=False)
                set_font(cp.add_run(line if line else " "), name=MONO, size=8.5)
        elif kind == "table":
            add_table(doc, item[1], item[2], item[3])
        elif kind == "note":
            np_ = doc.add_paragraph()
            set_font(np_.add_run(item[1]), size=9.5, italic=True, color=GREY)
        else:
            raise ValueError(kind)

    doc.save(OUT)
    print(f"Đã ghi {OUT}: {qn_i} câu hỏi")


if __name__ == "__main__":
    main()
