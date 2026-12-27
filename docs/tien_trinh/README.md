# Sao lưu tiến trình (27/12/2026, trước khi sửa laptop)

Nhánh `nilm-kwh` chứa toàn bộ việc tới ngày 27/12/2026. `main` và `nilm-c` trên GitHub dừng ở 5af60aa (18/12).

## Khôi phục trên máy mới

```
git clone https://github.com/thanhbnute/NILM-TKHTN.git Project-TKHTN
cd Project-TKHTN
git checkout nilm-kwh
```

Firmware build lại bằng `py -3.11 -I firmware/NILM_FW/tools/build.py` (cần STM32CubeIDE, xem CLAUDE.md).

## Có gì trong lần sao lưu này

| Thư mục | Nội dung |
|---|---|
| `docs/bao_cao/` | script sinh báo cáo, hình; `tai_len_drive/` các bản Word/PDF (bản nhóm đang sửa: `BaoCao_NILM_dasua.docx`, hỏi đáp `HoiDap-NILM.docx`); `ban_20trang/` script bản 20 trang + `sao_luu/` |
| `hardware/NILM_Board/` | `.kicad_pcb`, `.kicad_sch`, `.pdf` có chỉnh tay sau 10/12 (không chạy build_all.py) + ảnh mạch |
| `docs/nhap/luu_do_nhan_dang/` | bản nháp Hình 3.10 tách chương trình con a/b/c (`ve_nhan_dang_con.py`), chưa đưa vào báo cáo |
| `docs/nhap/slide/` | nguồn slide 14 trang (HTML/CSS); bản xem trên Claude là artifact riêng tư |
| `docs/nhap/hoi_dap/` | bản hỏi đáp bảo vệ do Claude sinh (Word + PDF) |
| `docs/tien_trinh/claude_memory/` | bản sao ghi nhớ của Claude về tiến trình dự án (MEMORY.md là mục lục) |

## Không đưa lên (cố ý)

- `firmware/NILM_FW/build/`, `firmware/NILM_FW/backup/`, `hardware/NILM_Board/backup/`, `.history/`, `Project Backups/`: tạo lại được hoặc là sao lưu tự động.
- `hardware/NILM_Board/thermal_sim/` (~520 MB): kết quả KiTherm, ảnh tóm tắt đã có ở `sim/ket_qua/`.
- `.claude/settings.local.json`: cấu hình riêng máy.
- `data/raw/2026-12-15/kich_ban_moc2.txt`: theo quy ước không commit thư mục này.
