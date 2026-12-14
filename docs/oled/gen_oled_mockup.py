"""Vẽ ảnh mô phỏng các trang OLED SSD1306 128x64 (đơn sắc trắng) của máy NILM.

Chạy:  py -3.11 -I docs/oled/gen_oled_mockup.py
Ra:    docs/oled/*.png (mỗi trang 1 ảnh, phóng x4) và docs/oled/tong_hop.png (ghép tất cả, có chú thích).

Ghi chú:
- Bố cục đúng theo ô ký tự của font stm32-ssd1306: 6x8 (21 ký tự/dòng), 7x10 (18), 11x18 (11).
  Nét chữ vẽ bằng Consolas tắt khử răng cưa nên chỉ gần giống font thật; độ dài dòng và vị trí thì khớp.
- Chữ trên OLED không dấu (font của thư viện chỉ có ASCII 32-126). Chú thích trong tong_hop.png có dấu.
- Sửa nội dung ở bảng PAGES rồi chạy lại; không sửa thẳng file PNG.
"""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
WIN_FONTS = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
MONO = os.path.join(WIN_FONTS, "consola.ttf")
CAPTION = os.path.join(WIN_FONTS, "arial.ttf")
CAPTION_B = os.path.join(WIN_FONTS, "arialbd.ttf")

W, H = 128, 64
SCALE = 4                      # mỗi điểm ảnh OLED thành ô 4x4
ON = (235, 242, 255)           # màu điểm sáng (OLED trắng)
OFF = (14, 16, 20)             # nền

# tên font: (rộng ô, cao ô, cỡ Consolas, hàng chân chữ trong ô)
# Chữ thường có đuôi (g, p, y) được vẽ tràn xuống 1-2 hàng dưới ô; font bitmap thật nén đuôi vào trong ô.
FONTS = {
    "6x8": (6, 8, 10, 7),
    "7x10": (7, 10, 12, 9),
    "11x18": (11, 18, 20, 15),
}
OVER = 3                       # số hàng cho phép tràn dưới ô (chữ thường), không tràn khi chữ đảo màu
MAXLEN = {k: W // v[0] for k, v in FONTS.items()}
_ttf = {}

# Consolas tắt khử răng cưa ở cỡ 6x8 làm méo các nét chéo: vẽ tay các ký tự này kiểu font bitmap 5x7.
GLYPH_6x8 = {
    "M": ["......", ".#...#", ".##.##", ".#.#.#", ".#.#.#", ".#...#", ".#...#", "......"],
    "W": ["......", ".#...#", ".#...#", ".#.#.#", ".#.#.#", ".##.##", ".#...#", "......"],
    "Z": ["......", ".#####", "....#.", "...#..", "..#...", ".#....", ".#####", "......"],
    "m": ["......", "......", ".####.", ".#.#.#", ".#.#.#", ".#.#.#", ".#.#.#", "......"],
    "w": ["......", "......", ".#...#", ".#...#", ".#.#.#", ".#.#.#", "..#.#.", "......"],
    "%": ["......", ".##..#", ".##.#.", "...#..", "..#.##", ".#..##", "......", "......"],
}


def ttf(size):
    if size not in _ttf:
        _ttf[size] = ImageFont.truetype(MONO, size)
    return _ttf[size]


def text(fb, x, y, s, font="6x8", inv=False):
    """Viết chuỗi s, mỗi ký tự trong 1 ô cố định (như font bitmap). inv: chữ tối trên nền sáng."""
    w, h, size, base = FONTS[font]
    if x + len(s) * w > W:
        raise ValueError(f"Dòng quá dài ({len(s)} > {(W - x) // w} ký tự, font {font}): {s!r}")
    for i, c in enumerate(s):
        if font == "6x8" and c in GLYPH_6x8:
            for gy, row in enumerate(GLYPH_6x8[c]):
                for gx, ch in enumerate(row):
                    fb.putpixel((x + i * w + gx, y + gy), int((ch == "#") != inv))
            continue
        if inv:
            cell = Image.new("1", (w, h), 1)
            ImageDraw.Draw(cell).text((0, base), c, font=ttf(size), fill=0, anchor="ls")
            fb.paste(cell, (x + i * w, y))
        else:
            cell = Image.new("1", (w, h + OVER), 0)
            ImageDraw.Draw(cell).text((0, base), c, font=ttf(size), fill=1, anchor="ls")
            fb.paste(1, (x + i * w, y), cell)      # chỉ tô điểm sáng, không xóa nền xung quanh


def text_c(fb, y, s, font="6x8", inv=False):
    w = FONTS[font][0]
    text(fb, (W - len(s) * w) // 2, y, s, font, inv)


def text_r(fb, y, s, font="6x8", inv=False, right=W):
    w = FONTS[font][0]
    text(fb, right - len(s) * w, y, s, font, inv)


def bar(fb, y, s_left, s_right=""):
    """Thanh tiêu đề đảo màu cao 9 điểm ảnh."""
    d = ImageDraw.Draw(fb)
    d.rectangle([0, y, W - 1, y + 8], fill=1)
    text(fb, 1, y + 1, s_left, inv=True)
    if s_right:
        text_r(fb, y + 1, s_right, inv=True, right=W - 1)


def hline(fb, y):
    ImageDraw.Draw(fb).line([0, y, W - 1, y], fill=1)


def box(fb, x0, y0, x1, y1):
    """Khung thông báo: xóa trắng cả bề ngang từ y0-1 tới y1+1, rồi vẽ viền 1 điểm ảnh."""
    d = ImageDraw.Draw(fb)
    d.rectangle([0, y0 - 1, W - 1, y1 + 1], fill=0)
    d.rectangle([x0, y0, x1, y1], outline=1, fill=0)


# ---------------------------------------------------------------- các trang

def p_tong(fb, warn=None):
    text(fb, 0, 0, "11/12 14:35   PA  B3")
    hline(fb, 9)
    text_c(fb, 12, "1 234 W", "11x18")
    text(fb, 0, 32, "228.4V 5.42A  PF0.95")
    text(fb, 0, 42, "Hom nay     3.21 kWh")
    if warn:
        ImageDraw.Draw(fb).rectangle([0, 52, W - 1, 61], fill=1)
        text_c(fb, 53, warn, inv=True)
    else:
        text(fb, 0, 52, "T12 45.6kWh  98.500d")


def p_thietbi(fb):
    bar(fb, 0, "THIET BI", "2/6")
    text(fb, 0, 12, "Quat dung", "7x10")
    ImageDraw.Draw(fb).rectangle([W - 26, 11, W - 1, 21], fill=1)
    text(fb, W - 24, 12, "BAT", inv=True)
    text(fb, 0, 25, "P       45 W   3 lan")
    text(fb, 0, 35, "Thang   1.25 kWh")
    text(fb, 0, 45, "Tien   2.700d  (2.7%)")
    text(fb, 0, 56, "CHON:ke  Giu:ve TONG")


def p_khac(fb):
    bar(fb, 0, "THIET BI", "6/6")
    text(fb, 0, 12, "Khac", "7x10")
    text_r(fb, 13, "chua nhan")
    text(fb, 0, 25, "P      120 W")
    text(fb, 0, 35, "Thang   3.40 kWh")
    text(fb, 0, 45, "Tien   7.350d  (7.5%)")
    text(fb, 0, 56, "CHON:ke  Giu:ve TONG")


def p_sukien_bat(fb):
    p_tong(fb)
    box(fb, 2, 12, 125, 49)
    text_c(fb, 17, "BAT: Quat dung", "7x10")
    text_c(fb, 33, "+46 W    khop 92%")


def p_sukien_lag(fb):
    p_tong(fb)
    box(fb, 2, 12, 125, 49)
    text_c(fb, 15, "? KHONG XAC DINH", "7x10")
    text_c(fb, 28, "+120 W")
    text_c(fb, 39, "Bam HOC de hoc")


def p_hoc1(fb):
    bar(fb, 0, "HOC 1/2", "cho su kien")
    text(fb, 0, 13, "Bat thiet bi can hoc")
    text(fb, 0, 23, "roi doi on dinh ...")
    text(fb, 0, 37, "P =   312 W", "7x10")
    text(fb, 0, 56, "Giu HOC: huy")


def p_hoc2(fb):
    bar(fb, 0, "HOC 2/2", "dP+46 dQ+12")
    text(fb, 0, 19, "<")
    text_r(fb, 19, ">")
    text_c(fb, 14, "Quat dung", "11x18")
    text(fb, 0, 37, "CHON: ten ke")
    text(fb, 0, 46, "Giu CHON: luu")
    text(fb, 0, 55, "Giu HOC: huy")


def p_hoc2_dai(fb):
    bar(fb, 0, "HOC 2/2", "dP+65 dQ-8")
    text(fb, 0, 19, "<")
    text_r(fb, 19, ">")
    text_c(fb, 14, "Sac laptop", "11x18")
    text(fb, 0, 37, "CHON: ten ke")
    text(fb, 0, 46, "Giu CHON: luu")
    text(fb, 0, 55, "Giu HOC: huy")


def p_chandoan(fb):
    bar(fb, 0, "CHAN DOAN", "PA | PZEM")
    text(fb, 0, 12, "P  1012W 1005W +0.7%")
    text(fb, 0, 22, "V  228.4 228.1 +0.1%")
    text(fb, 0, 32, "I  4.43A 4.41A +0.5%")
    text(fb, 0, 42, "PF  0.95  0.95")
    text(fb, 0, 54, "Pha +3.2do  Off 2047")


def p_canhbao(fb):
    p_tong(fb, warn="MAT PZEM")


PAGES = [
    ("01_tong", "1. Trang TỔNG (mặc định)", p_tong),
    ("02_thiet_bi", "2. Trang THIẾT BỊ (Chọn: thiết bị kế)", p_thietbi),
    ("03_khac", "2b. Trang cuối: phần chưa nhận dạng", p_khac),
    ("04_su_kien_bat", "3. Sự kiện: nhận ra thiết bị (3 s)", p_sukien_bat),
    ("05_su_kien_la", "3b. Sự kiện: không xác định (3 s)", p_sukien_lag),
    ("06_hoc_1", "4. HỌC bước 1: chờ bật thiết bị", p_hoc1),
    ("07_hoc_2", "4. HỌC bước 2: chọn tên", p_hoc2),
    ("08_hoc_2_ten_dai", "4. Tên dài nhất 10 ký tự", p_hoc2_dai),
    ("09_chan_doan", "5. CHẨN ĐOÁN (giữ cả 2 nút)", p_chandoan),
    ("10_canh_bao", "Cảnh báo thay dòng cuối", p_canhbao),
]


def render(fb):
    """Phóng framebuffer 1 bit thành ảnh màu kiểu OLED."""
    big = fb.convert("L").resize((W * SCALE, H * SCALE), Image.NEAREST)
    return Image.composite(Image.new("RGB", big.size, ON), Image.new("RGB", big.size, OFF), big)


def main():
    tiles = []
    for name, caption, fn in PAGES:
        fb = Image.new("1", (W, H), 0)
        fn(fb)
        img = render(fb)
        img.save(os.path.join(HERE, name + ".png"))
        tiles.append((caption, img))

    # ghép tổng hợp: 2 cột, mỗi ô ảnh x4 + viền + chú thích
    cols, pad, cap_h = 2, 24, 34
    tw, th = W * SCALE + 16, H * SCALE + 16
    rows = (len(tiles) + cols - 1) // cols
    title_h = 70
    sheet = Image.new("RGB", (pad + cols * (tw + pad), title_h + rows * (th + cap_h + pad)), (245, 245, 245))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 18), "Giao diện OLED SSD1306 0,96\" 128×64 (trắng) – bản vẽ đề xuất 11/12/2026",
           font=ImageFont.truetype(CAPTION_B, 24), fill=(20, 20, 20))
    d.text((pad, 48), "Ô ký tự đúng font stm32-ssd1306 (6×8, 7×10, 11×18); nét chữ gần đúng. Chữ trên màn không dấu.",
           font=ImageFont.truetype(CAPTION, 16), fill=(90, 90, 90))
    fcap = ImageFont.truetype(CAPTION, 19)
    for i, (caption, img) in enumerate(tiles):
        cx = pad + (i % cols) * (tw + pad)
        cy = title_h + (i // cols) * (th + cap_h + pad)
        d.text((cx, cy + 4), caption, font=fcap, fill=(30, 30, 30))
        d.rounded_rectangle([cx, cy + cap_h, cx + tw - 1, cy + cap_h + th - 1], radius=6, fill=(40, 44, 52))
        sheet.paste(img, (cx + 8, cy + cap_h + 8))
    sheet.save(os.path.join(HERE, "tong_hop.png"))
    print(f"Đã ghi {len(tiles)} trang + tong_hop.png vào {HERE}")


if __name__ == "__main__":
    main()
