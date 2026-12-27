---
name: nilm-references
description: "Pointers for the NILM project — spec file, lecture folder, Claude Docs outlines, installed tool paths"
metadata:
  node_type: memory
  type: reference
  originSessionId: 18c9122d-9641-48ef-b6ce-11f6631d7de0
  modified: 2026-12-05T04:24:25.060Z
---

- File đặc tả gốc: C:\Users\THANH\Downloads\CLAUDE.md
- Bài giảng của thầy: E:\TK-HTN\Lecture 01–10 (.ppt/.pptx/.pdf)
- Đề cương v1 (Claude Docs): https://claude.ai/artifact/2W8hZ4sFvFbJwyTbi3zV3b
- Đề xuất v2 theo quy trình B1–B7 (Claude Docs): https://claude.ai/artifact/2XwsMUetBsL8HYuvGom9Eg
- Dự án tham khảo: https://github.com/will-iamalpine/EnergyMeter
- Công cụ trên máy (2026-12-04): KiCad 10.0.6 ở E:\Kicad (bin\kicad-cli.exe; bin\python.exe có module pcbnew), STM32CubeIDE 2.3.0, CubeMX 6.19, Python 3.11 (openpyxl, python-pptx, python-docx). Không có Java.

- Mô phỏng nhiệt PCB: KiTherm https://github.com/samerps/KiTherm (GPL-3.0, ĐÃ CÀI 2026-12-05 bằng uv tool, kitherm[all] 0.2.0; settings ở ~/.config/kicad_thermal/settings.json với kicad_cli = E:\Kicad\bin\kicad-cli.exe). Giới hạn máy: GPU MX330 chỉ 1,92 GiB → lưới mặc định (fine 0.1/copper 0.5/max 3, ~620k nút) bị SPARTA từ chối; lưới fine 0.3/copper 1/max 5 (~120k nút) giải được trên GPU trong ~1 phút. RAM trống chỉ ~2,5 GB nên đừng ép CPU với lưới mịn. Skill dự án viết theo bài tramsackysu.com: E:\TK-HTN\Project-TKHTN\.claude\skills\kitherm-pcb-thermal\ (SKILL.md + scripts\heat_sources.py).

Liên quan [[project-nilm-context]].
