"""So mạch đo với PZEM (Mốc 1): trung bình meas và pzem trong cùng khoảng thời gian, in sai lệch, ghi CSV.

Cách chạy: py -3.11 -I python/moc1_so_pzem.py COM8 <tên tải> <số giây> <thư mục ra>
"""
import sys, time, csv, os, statistics as st
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nilm_uart
port, label, secs, outdir = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
F = ["V", "I", "P", "Q", "PF", "f"]
def kv(line):
    d = {}
    for t in line.split():
        if "=" in t:
            k, v = t.split("=", 1)
            try: d[k] = float(v)
            except ValueError: d[k] = v
    return d
link = nilm_uart.Link(nilm_uart.open_port(port, 115200))
link.drain(0.3)
link.command("pzem on")
M, Z, rows, last_seq = [], [], [], None
end = time.monotonic() + secs
while time.monotonic() < end:
    m = link.command("meas"); z = link.command("pzem")
    tm = time.time()
    if m and m.startswith("OK meas"):
        d = kv(m); M.append(d); rows.append(["meas", tm] + [d.get(k) for k in F])
    if z and z.startswith("OK pzem") and "age=" in z:
        d = kv(z)
        if d.get("seq") != last_seq and d.get("age", 9e9) < 1500:
            last_seq = d.get("seq"); Z.append(d); rows.append(["pzem", tm] + [d.get(k) for k in F])
    time.sleep(0.25)
os.makedirs(outdir, exist_ok=True)
fn = os.path.join(outdir, f"moc1_{label}.csv")
with open(fn, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["nguon", "t"] + F); w.writerows(rows)
print(f"{label}: {len(M)} khung mạch, {len(Z)} mẫu PZEM trong {secs:.0f} s -> {fn}")
print(f"{'':3s} {'Mạch':>9s} {'PZEM':>9s} {'Lệch %':>8s} {'σ mạch':>8s}")
for k in F:
    a = [d[k] for d in M if isinstance(d.get(k), float)]
    b = [d[k] for d in Z if isinstance(d.get(k), float)]
    if not a or not b: continue
    ma, mb = st.mean(a), st.mean(b)
    e = (ma - mb) / mb * 100 if mb else float("nan")
    print(f"{k:3s} {ma:9.3f} {mb:9.3f} {e:+8.2f} {st.pstdev(a):8.3f}")
