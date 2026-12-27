"""Chuan bi anh cho slide: logo nen trong suot, cat 2 o OLED, cat anh 3D mach in."""
import sys
from pathlib import Path
from PIL import Image, ImageOps

src = Path(sys.argv[1])      # thu muc anh_bc
pcb = Path(sys.argv[2])      # mach_in_2_hinh.png
out = Path(sys.argv[3])      # thu muc asset
out.mkdir(parents=True, exist_ok=True)

# 1) Logo: bo nen trang -> PNG trong suot, cat sat vien, thu nho
im = Image.open(src / "image2.jpg").convert("RGB")
px = im.load()
w, h = im.size
rgba = Image.new("RGBA", (w, h))
pa = rgba.load()
for y in range(h):
    for x in range(w):
        r, g, b = px[x, y]
        m = min(r, g, b)
        if m >= 248:
            a = 0
        elif m <= 205:
            a = 255
        else:
            a = int(round(255 * (248 - m) / (248 - 205)))
        pa[x, y] = (r, g, b, a)
bbox = rgba.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
logo = rgba.crop(bbox)
logo.thumbnail((420, 420), Image.LANCZOS)
logo.save(out / "logo_hcmute.png")
print("logo", logo.size, "bbox", bbox)

# 2) O OLED trong anh ghep (moi o xoay 90 do): cat, xoay 90 do theo chieu kim dong ho
col = Image.open(src / "image16.jpeg").convert("RGB")
def cat(box, name):
    t = col.crop(box).transpose(Image.Transpose.ROTATE_270)
    t = ImageOps.autocontrast(t, cutoff=1)
    t = t.resize((t.width * 2, t.height * 2), Image.LANCZOS)
    t.save(out / name, quality=90)
    print(name, t.size)
cat((20, 120, 300, 395), "oled_tong.jpg")
cat((360, 925, 660, 1170), "oled_hethong.jpg")

# 3) Anh 3D mach in (nua phai cua hinh 3.6)
p = Image.open(pcb).convert("RGB")
d = p.crop((1398, 0, 2734, 899))
d.save(out / "pcb_3d.jpg", quality=90)
print("pcb_3d", d.size)
