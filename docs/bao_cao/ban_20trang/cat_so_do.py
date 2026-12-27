"""Cắt sơ đồ nguyên lý KiCad thành hình từng khối cho mục 3.2 và Phụ lục B, ghép hình mạch in (Hình 3.6).

Chạy (trong thư mục này):
  powershell -File pdf_png.ps1 -pdf <...>/hardware/NILM_Board/NILM_Board.pdf -outdir so_do -width 3300
  py -3.11 -I cat_so_do.py so_do/p01.png hinh
NILM_Board.pdf là sơ đồ KiCad xuất khổ A3. Ảnh PNG rộng bao nhiêu cũng được (máy có phóng màn hình thì ảnh rộng
hơn 3300 px); toạ độ cắt tính theo ảnh rộng 1375 px rồi co theo ảnh thật. Nếu sơ đồ KiCad dời khối thì sửa BOX.
"""
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

SRC, OUT = sys.argv[1], sys.argv[2]
MACH = "E:/TK-HTN/Project-TKHTN/hardware/NILM_Board/"
K = 3
BOX = {"k_b_do_ap": (200, 358, 722, 568), "k_c_do_dong": (150, 582, 705, 778),
       "k_de_xu_ly_giao_tiep": (728, 358, 1150, 728)}
im = Image.open(SRC).convert("RGB")
assert abs(im.width / im.height - 4125 / 2917) < 0.01, ("không phải khổ A3 ngang", im.size)
if im.width != 4125:
    im = im.resize((4125, 2917), Image.LANCZOS)
for n, (x0, y0, x1, y1) in BOX.items():
    im.crop((x0 * K, y0 * K, x1 * K, y1 * K)).save(f"{OUT}/{n}.png")
# vùng A rộng quá nên chia 2 hàng: phần 220 V ở trên, chỉnh lưu + L7805 ở dưới
r1 = im.crop((200 * K, 112 * K, 632 * K, 318 * K))
r2 = im.crop((614 * K, 138 * K, 1052 * K, 347 * K))
w = max(r1.width, r2.width)
a = Image.new("RGB", (w, r1.height + 40 + r2.height), "white")
a.paste(r1, (0, 0))
a.paste(r2, (w - r2.width, r1.height + 40))
a.save(f"{OUT}/k_a_nguon.png")
# Phụ lục B: cả trang, xoay 90°
im.rotate(90, expand=True).save(f"{OUT}/pl_b_so_do_nguyen_ly.png")
# Hình 3.6: lớp đồng (lật lại cho chữ đọc được, nhìn từ mặt hàn) + ảnh 3D
b = ImageOps.mirror(Image.open(MACH + "PCB_B_Cu.png").convert("RGB"))
c = Image.open(MACH + "Mach_Mo_phong_3d.png").convert("RGB")
h = 900
b = b.resize((round(b.width * h / b.height), h), Image.LANCZOS)
c = c.resize((round(c.width * h / c.height), h), Image.LANCZOS)
gap, lab = 60, 90
m = Image.new("RGB", (b.width + c.width + gap, h + lab), "white")
m.paste(b, (0, 0))
m.paste(c, (b.width + gap, 0))
d = ImageDraw.Draw(m)
f = ImageFont.truetype("C:/Windows/Fonts/times.ttf", 56)
for x0, ww, t in ((0, b.width, "(a)"), (b.width + gap, c.width, "(b)")):
    d.text((x0 + (ww - d.textlength(t, font=f)) / 2, h + 12), t, fill="black", font=f)
m.save(f"{OUT}/mach_in_2_hinh.png")
print("xong")
