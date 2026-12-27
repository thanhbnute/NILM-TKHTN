"""Đóng gói thư mục đã sửa thành .docx theo thứ tự tệp của bản gốc; bỏ qua tệp đã xóa, thêm tệp mới ở cuối."""
import os, sys, zipfile
src, xdir, out = sys.argv[1:4]
names = [n for n in zipfile.ZipFile(src).namelist() if not n.endswith("/")]
have = set()
for root, _, files in os.walk(xdir):
    for f in files:
        have.add(os.path.relpath(os.path.join(root, f), xdir).replace(os.sep, "/"))
extra = sorted(have - set(names))
gone = [n for n in names if n not in have]
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for n in [n for n in names if n in have] + extra:
        z.write(os.path.join(xdir, n), n)
print("them:", extra)
print("bo:", gone)
