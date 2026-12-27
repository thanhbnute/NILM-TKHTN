"""Xem truoc slide: ghep cac section, chup bang Chrome headless (tat JS, chan mang), ghep 4 slide/anh."""
import json, subprocess, sys
from pathlib import Path
from PIL import Image

deck, asset, out, font, chrome = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve(), sys.argv[4], sys.argv[5]
out.mkdir(parents=True, exist_ok=True)
order = json.loads((deck / "deck.json").read_text(encoding="utf-8"))["order"]
css = (deck / "deck.css").read_text(encoding="utf-8")
blob = {
    "3fce491ca9f95786ef9d19c4be90c55f": "logo_hcmute.png",
    "6bc5a4427a316cf8f27a813a0608dfad": "oled_tong.jpg",
    "5e4d8c714f28f1be6912ba6c5a95c34e": "oled_hethong.jpg",
    "a06001622acd35ff0f93033da7a37630": "pcb_3d.jpg",
}
viewer = """
* { margin: 0 }
body { font: 32px/1.2 sans-serif }
body > section { width: 1920px !important; height: 1080px !important; overflow: hidden !important; box-sizing: border-box !important; position: relative; isolation: isolate }
section[hidden], aside, noscript { display: none !important }
h1 { font-size: 96px; font-weight: 600 }
h2 { font-size: 64px; font-weight: 600 }
h3 { font-size: 44px; font-weight: 600 }
p, li, h1, h2, h3, td, th { overflow-wrap: break-word; text-wrap: pretty }
table { width: 100%; border-collapse: separate; border-spacing: 0; border: solid #0003; border-width: 2px 0 0 2px }
th, td { padding: .35em .6em; text-align: left; border: solid #0003; border-width: 0 2px 2px 0 }
x-shape, x-icon, x-embed { display: block }
x-embed { background: #8884 !important }
"""
extra = "section, section * { font-family: '%s', sans-serif !important; }\nsection > .row { min-height: 0 }\n" % font
groups = [order[i:i + 4] for i in range(0, len(order), 4)]
for gi, g in enumerate(groups):
    secs = []
    for sid in g:
        h = (deck / "slides" / f"{sid}.html").read_text(encoding="utf-8")
        for k, v in blob.items():
            h = h.replace(f"/_blob/{k}", (asset / v).as_uri())
        secs.append(h)
    page = "<!DOCTYPE html><html><head><meta charset='utf-8'><style>" + viewer + css + extra + "</style></head><body>" + "\n".join(secs) + "</body></html>"
    p = out / f"page{gi}.html"
    assert "<script" not in page.lower() and "http://" not in page and "https://" not in page.replace("https://fonts", "")
    p.write_text(page, encoding="utf-8")
    shot = out / f"shot{gi}.png"
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                    "--no-default-browser-check", f"--user-data-dir={out / 'profile'}",
                    "--host-resolver-rules=MAP * ~NOTFOUND",
                    f"--window-size=1920,{1080 * len(g)}", f"--screenshot={shot}", p.as_uri()],
                   check=True, timeout=180, capture_output=True)
    im = Image.open(shot).convert("RGB")
    for i, sid in enumerate(g):
        im.crop((0, 1080 * i, 1920, 1080 * (i + 1))).save(out / f"s_{order.index(sid) + 1:02d}_{sid}.png")
    grid = Image.new("RGB", (1920, 1080), (128, 128, 128))
    for i in range(len(g)):
        tile = im.crop((0, 1080 * i, 1920, 1080 * (i + 1))).resize((956, 536), Image.LANCZOS)
        grid.paste(tile, ((i % 2) * 962 + 1, (i // 2) * 542 + 2))
    grid.save(out / f"grid{gi}.png")
    print("grid", gi, g, im.size)
