# Sổ — kế hoạch docs/superpowers/plans/2026-12-15-kwh-tien-dien.md

Cách chạy: mỗi task một subagent viết + một subagent rà (người dùng chọn 15/12/2026). Worktree `.worktrees/nilm-kwh`,
nhánh `nilm-kwh` tách từ `nilm-c` 2eb67b2. Task 11 (thử trên mạch) không giao subagent.

## Mốc gốc (15/12/2026, trong worktree)

- host_test: 66 test, ALL PASS. unittest python: Ran 62 OK. unittest tools: Ran 92 OK.
- Build Debug: BUILD OK, flash 55.872 B, RAM 18.896 / 19.456 B.

## Rà trước khi chạy (pre-flight)

| Cặp task | Bên làm ra → bên dùng | Kết quả |
|---|---|---|
| T1 → T2 | `energy_ref.py --vectors` (dòng `d`) → host_test.py gọi, test_civil.c đọc | Khớp |
| T1 → T3 | thẻ c b n f o y k r x w p v, `dump` 46 số → test_energy.c | Lệch tên: Python gọi "mức", C là `nilm_run_t.p_dW` (int32). Xem Ruling 3 |
| T1 → T4 | thẻ t s h, GIÁ GIẢ A/B → test_energy.c | Khớp; share dùng u64: (2³²−1)² + 2³¹ < 2⁶⁴ |
| T2 → T3, T4 | `tvec_*` | Khớp |
| T2 → T6 | `nv_log_scan/plan`, n = `KWH_SLOTS` 16 | Khớp |
| T2 → T8, T9 | `civil_parse/format/from_sec`, `fmt_u32_grp` | Khớp |
| T3 → T6 | `nilm_energy_*`, `NV_TYPE_KWH 6` | Khớp. nv_record: 8 B đầu + 54 B + 2 B CRC = 64 = `KWH_REC_LEN` |
| T4 → T6 | `nilm_tariff_*`, hằng `TARIFF_*` | Khớp |
| T5 → T6 | `bsp_rtc_*`; chỉ T_NILM gọi sau khởi động | Khớp |
| T6 → T7 | `svc_storage_request_urgent_kwh` (không chờ) | Khớp |
| T6, T7 → T8 | `svc_energy_sum/dev/set_time/reset_month`, stats `kwh_seq/next/urgent`, `vloss_trips/qfull` | Khớp |
| T6 → T9 | `svc_energy_sum/dev` | Khớp |
| Có sẵn → T3, T6, T8, T9 | `nilm_train_t.name[8][12]` (≤ 11 ký tự [a-z0-9_] + '\0'), `svc_nilm_train_locked`, `svc_nilm_class`, `svc_nilm_view`, `nv_record_unpack(... &seq)` (EMPTY khi toàn 0xFF) | Có đủ |

| Task | Tự khớp với chính nó? |
|---|---|
| T1 | Có. Đếm lại 21 test → 83. Kiểm tay: split, cost 324.000/1.188.000, share 108.000, ‰ 333, Δt quay vòng, chuỗi PENDING 29 + RESET |
| T2 | Có. 850638605 = 2026-12-15 08:30:05; 820540800 = 2026-01-01; 3155759999 = 2099-12-31 23:59:59 (đã tính lại) |
| T3 | Có. Kích thước struct đúng 120 B |
| T4 | Có. Số kiểm giá thật đã tính lại bằng Python |
| T5 | Có (chỉ build) |
| T6 | Có |
| T7 | Có |
| T8 | Có; `python/tests/test_uart.py` đã có sẵn, thêm 2 test → 85 |
| T9 | Có |
| T10 | Có |

## Ruling

- Ruling 1: Task 1 Step 0 (tạo nhánh) và việc commit spec + kế hoạch đã làm lúc chuẩn bị (commit ee58210, trong worktree) — spec/kế hoạch ở thư mục chính chưa được track nên worktree không có — nếu sai: không có, nội dung giống hệt.
- Ruling 2: Sổ này tạo lúc chuẩn bị, kèm bảng rà; các task chỉ thêm dòng `Task N: complete …` (kèm flash/RAM) và Ruling của mình rồi commit cùng task — giữ Task 1 nhỏ và sổ có bảng rà ngay từ đầu — nếu sai: không có.
- Ruling 3: "mức" của mục đang chạy (Python `runs[(cls, mức)]`) = `nilm_run_t.p_dW` (int32) trong C; test dựng `nilm_run_t` với `cls` và `p_dW`, các trường khác 0 — đây là trường bám mức của nilm_core — nếu sai: phần chia P của thiết bị sai, nhưng test khớp từng bit vẫn bắt được lệch giữa C và Python.
- Ruling 4: tên trong file vector ≤ 11 ký tự [a-z0-9_], vì `NILM_NAME_LEN` 12 gồm '\0' — đúng luật của tập học — nếu sai: không có.
- Ruling 5: mô hình: viết = Sonnet cho T1–T4, T7–T10, Opus cho T5, T6; rà = Sonnet, riêng T5, T6 dùng Opus; rà cuối toàn nhánh dùng Fable — T5 không có test trên PC, T6 nhiều file và có khóa/flash — nếu sai: tốn thêm lượt sửa.
- Task 1: complete (python/energy_ref.py: Acc/split/Energy/Tariff + write_vectors, 24.012 dòng vector xác định, 427 dòng x, 1.008 dòng d; tests: Ran 83 … OK)
- Ruling 6: khung ngẫu nhiên có thêm 1 % khung VALID|STALE (kế hoạch chỉ nói 2 % không VALID) — để vector phủ nhánh STALE trong chuỗi dài — nếu sai: không có, C xử lý cùng một điều kiện.
- Ruling 7: dòng `n` không tên viết trần `n` (không có tên nào), `p`/`v` ghi 54 số thập phân (byte) rồi cờ — đúng quy ước "mọi dòng toàn số nguyên" — nếu sai: sửa bộ đọc ở test C, Python giữ nguyên.
- Task 2: complete (common/civil, common/nv_log, fmt_u32_grp, tests/host/tvec + test_civil.c, host_test.py gọi energy_ref.py --vectors; host_test 77 test ALL PASS; flash 55.872 / RAM 18.896, không đổi vì chưa có nơi gọi)
- Ruling 8: sửa python/energy_ref.py (Task 1): mốc dòng `d` đổi từ 1970-01-01 sang 2000-01-01 (mẫu 820_540_800 = 2026-01-01 giữ nguyên, thêm mẫu 850_638_605) — vector cũ lệch spec (giây từ 2000), test C không thể khớp — nếu sai: không có, chỉ đổi mốc trong phần sinh vector.
- Task 3: complete (nilm/nilm_energy.h/.c khớp energy_ref từng bit, KWH_* trong app_config.h, NV_TYPE_KWH 6U; host_test 81 test ALL PASS; Debug flash 55.872 / RAM 18.896; Release flash 55.872; không đổi vì chưa có nơi gọi)
- Ruling: nilm_energy_frame kẹp n_run ≤ NILM_CLASS_MAX (8) trước khi lọc lớp, Python không kẹp — firmware chỉ có ≤ 8 thiết bị chạy (nilm_core run[8]) và tránh mảng tạm lớn trên ngăn xếp; vector dùng ≤ 4 mục nên khớp — nếu sai: nâng kích thước mảng tạm trong nilm_energy_frame.
- Ruling: nilm_energy_name_crc chép từng tên vào đệm 12 B (dừng ở '\0') rồi mới băm, thay vì băm thẳng name[i] — chắc chắn byte sau '\0' là 0 như Python, kể cả khi tập học còn rác — nếu sai: không có, kết quả giống nhau khi tên đệm sạch.
- Task 4: complete (nilm/nilm_tariff.h/.c khớp energy_ref từng bit, TARIFF_* giá thật trong app_config.h; host_test 84 test ALL PASS; Debug flash 55.872 / RAM 18.896; Release flash 55.872; không đổi vì chưa có nơi gọi)
- Ruling: nilm_tariff_cost tính phần bậc = 0 khi mốc không tăng (hi ≤ lo), Python có thể ra số âm lạ ở ca đó — biểu như vậy có nilm_tariff_ok = false và bên gọi không hiện tiền; vector không có ca này — nếu sai: chỉ khác kết quả của biểu sai.
- Task 5: complete (bsp/bsp_rtc.h/.c điều khiển bằng thanh ghi: init không chờ LSE, chỉ BDRST khi RTCSEL là LSI/HSE; poll START → RUN, hoặc FAIL sau 5 s không thử lại; get đọc CNTH/CNTL/CNTH; set trong CNF; mọi lần chờ RSF/RTOFF ≤ RTC_SPIN_MAX; RTC_SEC_MIN/RTC_LSE_TIMEOUT_MS/RTC_SPIN_MAX trong app_config.h; app_main gọi bsp_rtc_init ngay sau bsp_wdg_init; chỉ build, không có test PC; build Debug/Release/--analyze OK; Debug flash 56.048 / RAM 18.904; Release flash 56.048)
- Ruling: bsp_rtc_set ghi lại cả PRL (PRLH = 0, PRLL = 32767) cùng CNT trong một lần CNF, kế hoạch chỉ ghi CNTH/CNTL — lần cấu hình trước bị ngắt giữa lúc bật RTCEN và lúc ghi PRL (reset, hoặc chờ RSF/RTOFF quá hạn → FAIL) thì lần khởi động sau thấy RTCEN + LSE + LSERDY, coi là đang chạy, và PRL còn giá trị reset 0x8000 (chia 32.769, chậm ≈ 2,6 s/ngày) mãi; đặt giờ sẽ sửa được; RM0008 mục 18.3.4 cho ghi nhiều thanh ghi trong một lần CNF — nếu sai: thừa 2 lần ghi thanh ghi, không ảnh hưởng gì khác.
- Ruling: bsp_rtc_poll ở START thấy RTCSEL khác 0 và khác LSE (BDRST ở init không ăn) thì FAIL và đếm lỗi, không cho RTC chạy bằng nguồn xung khác — kế hoạch không nói ca này — nếu sai: không có, ca này chỉ xảy ra khi phần cứng hỏng.
- Ruling: bsp_rtc_set quá hạn RTOFF thì trả TIMEOUT và đếm 1 lỗi nhưng giữ RUN (không sang FAIL) — Interfaces ghi "TIMEOUT nếu RTOFF không lên"; giữ RUN để get vẫn đọc được và lần đặt sau thử lại — nếu sai: khi RTOFF kẹt thật (LSE chết) get trả bộ đếm đứng yên, svc_energy thấy cùng ngày nên không sang kỳ, điện năng vẫn cộng.
- Task 6: complete (services/svc_energy.h/.c: nilm_energy_t, giờ RTC, giờ chờ đặt, gắn tập học dưới mutex NILM; init/frame/event/tick/sum/dev/set_time/reset_month/pack; svc_storage: load_kwh, save_kwh 16 ô trang 63, REQ_KWH/REQ_KWH_URGENT, ghi định kỳ bỏ qua khi CRC payload giống, stats kwh_seq/kwh_urgent/kwh_next; T_NILM: event + frame mỗi khung, tick mỗi vòng kể cả hết hạn chờ khung, miss chỉ tăng khi có khung; app_main gọi svc_energy_init sau svc_nilm_init; app_config 1.1.0, NV_KWH_ADDR, KWH_REC_LEN/SLOTS/LOCK_MS/TICK_MS; check_rules: chủ bsp_rtc_ = svc_energy.c, app_main.c; docs/00 B5.3; host_test 84 test ALL PASS, python Ran 83 OK, tools Ran 92 OK; build Release, Debug, --analyze OK, không cảnh báo; Debug flash 58.832 / RAM 19.048; Release flash 58.832)
- Ruling: svc_energy_set_time trả APP_ERR_RANGE khi sec < RTC_SEC_MIN (kiểm trước khi khóa), Interfaces chỉ ghi STATE — E5 bắt kiểm dải dữ liệu từ UART, bảng lệnh Task 8 có `ERR 6 RANGE` cho giờ trước 2026-01-01, và giờ đó tick sẽ coi là "chưa có giờ" — nếu sai: Task 8 kiểm trùng một lần, không hại gì.
- Ruling: save_kwh đặt CRC bản cuối (s_kwh_crc) = 0 ngay trước khi xóa trang 63, kế hoạch không nói — xóa trang làm mất bản cuối; nếu ghi ô 0 sau đó hỏng mà payload không đổi (máy rảnh) thì lần ghi 10 phút sau bị bỏ qua vì CRC giống, trang không còn bản hợp lệ cho tới khi số liệu đổi — nếu sai: thừa 1 lần ghi sau một lần xóa/ghi hỏng.
- Ruling: seq và ô kế tiếp của nhật ký kWh giữ thẳng trong s_stats.kwh_seq / kwh_next, không thêm biến riêng như s_seq / s_next_slot của hiệu chuẩn — RAM còn ít (408 B), chỉ T_Storage ghi, task khác đọc bản chép — nếu sai: không có.
- Ruling: 4 hàm request_* (calib, nilm, kwh, urgent) gọi chung hàm tĩnh request(req) — không chép 4 lần cùng đoạn osMessageQueuePut, bớt flash — nếu sai: không có, hành vi như cũ.
- Ruling: mốc nhịp 1 s đặt lại bằng now_ms (không cộng dồn KWH_TICK_MS) — T_NILM dừng lâu thì không chạy dồn nhiều nhịp; nhịp thực 1,0–1,1 s vì T_NILM chờ khung ≤ 100 ms, nên 30 lần chờ gắn ≈ 30–33 s — nếu sai: chờ gắn dài hơn spec tối đa 10 %.
- Ruling: svc_energy_sum/dev chép số dưới khóa, tính tiền, bậc, ‰ sau khi mở khóa — giữ khóa ngắn (tiền dùng phép chia u64), biểu giá là hằng — nếu sai: không có.
- Ruling: lỗi bsp_rtc_set trong tick viết `if (bsp_rtc_set(…) != APP_OK) { /* lý do */ }`, không đếm thêm (bsp_rtc_error_count đã đếm), cờ chờ vẫn xóa như brief — GCC không bỏ cảnh báo warn_unused_result khi ép `(void)` — nếu sai: không có.
- Ruling: svc_energy_dev rẽ nhánh theo `cls < NILM_CLASS_MAX`, nhánh còn lại là SVC_ENERGY_OTHER — `--analyze` (-fanalyzer) báo đọc tràn mảng khi chỉ số chỉ được bảo vệ bằng điều kiện ghép ở đầu hàm — nếu sai: không có, cùng logic.
- Ruling: docs/00 B4.2 (dòng Lưu trữ) đổi "khoảng 9 năm" thành "khoảng 2,85 năm" cùng lúc với B5.3 — brief chỉ nói B5.3, nhưng dòng này trích số của B5.3 nên sẽ lệch — nếu sai: không có.
- Ghi chú Task 6: flash tăng 2.784 B (56.048 → 58.832) vì nilm_energy, civil, nv_log, bsp_rtc lần đầu được link; svc_energy_sum/dev/set_time/reset_month và nilm_tariff_* vẫn bị --gc-sections bỏ tới khi Task 8/9 gọi. Còn 2.608 B flash, 408 B RAM cho Task 7–9. Ngăn xếp ước từ .ci (chưa kể RTOS, ngắt): T_Storage 264/512 B (trước 196, đo thật trước đây dùng 248 B), T_NILM 488/768 B (không đổi); kiểm `stat stk` ở Task 11.
- Task 7: complete (dsp_vloss canh 50 khung ≥ 176 V có VALID, báo 1 lần khi < 110 V, svc_meas gọi ngay sau dsp_calib_apply và yêu cầu ghi khẩn không chờ, vloss_trips/vloss_qfull; host_test ALL PASS 89 test, python 83 OK, tools 92 OK, check_rules sạch; Debug flash 59.008 / RAM 19.064; Release flash 59.008)
- Ruling: thêm 2 dòng `vl_trip`, `vl_qful` vào `stat` ở svc_cli.c — brief chỉ liệt kê svc_meas, nhưng quy tắc E2 đòi mọi bộ đếm lỗi hiện ở `stat` — nếu sai: không có (2 dòng, cùng nhóm dòng meas).
- Ruling: test `dsp_vloss_arms_after_50_frames` đọc "thêm 50 khung" là 50 khung mới sau khung 50 V (khung 50 V chưa canh làm n_ok về 0) — brief không nói rõ 49 khung cũ có tính không — nếu sai: không có, luật arming đúng như brief.
- Ghi chú Task 7: flash tăng 176 B (58.832 → 59.008), RAM tăng 16 B (19.048 → 19.064). Còn 2.432 B flash, 392 B RAM cho Task 8–9.
- Ruling: cắt font 11x18 còn 14 ký tự " -.0123456789W" (người dùng chọn 15/12/2026 khi Task 8 vượt C4 168 B) — chỉ dòng P dùng font này; glyph giữ nguyên từng byte, có test so với bản gốc — nếu sai: ký tự khác vẽ bằng 11x18 sẽ hiện ô trống.
- Ghi chú Task 8a: flash (Release, đã gồm lệnh Task 8) 61.608 → 58.796 B, giảm 2.812 B; RAM 19.064 không đổi. host_test ALL PASS 91 test.
- Task 8: complete (lệnh `time`, `kwh [dev|save|reset]`, `pzem ... ewh=`, `stat` thêm st_urg/vlf/vlq/rtc_err, svc_pzem_energy, `nilm_uart.py time` + set_time; kwh dev xấu nhất ~348 ký tự < 399; host_test ALL PASS 91 test, python 85 OK, tools 92 OK, check_rules sạch, không cảnh báo -Wstack-usage; Debug flash 58.796 / RAM 19.064; Release flash 58.796)
- Ruling: đổi `vl_trip`/`vl_qful` (Task 7) thành `vlf`/`vlq` trong `stat` — brief Task 8 cố định tên vlf/vlq, tránh trùng trường — nếu sai: script PC đọc tên cũ (chưa có script nào).
- Ruling: `kwh <lệnh con lạ>` gọi svc_energy_sum trước rồi mới báo PARAM — code gọn hơn, tiết kiệm flash — nếu sai: mất 1 lần giữ khóa NILM vô ích cho lệnh sai.
- Ruling: `stat` thường ~300 ký tự (+~12 so với trước), vẫn dưới OUT_CAP 400; trường hợp mọi bộ đếm 10 chữ số vẫn bị cắt "~" như cũ — nếu sai: mất đuôi `stat` khi bộ đếm cực lớn.
- Ruling: hai file Python giữ CRLF (index đã CRLF) — tránh diff toàn file — nếu sai: không có.
- Ghi chú Task 8: Release trước font con vượt C4 168 B (61.608); sau T8a còn 58.796 B, thừa 2.644 B flash, 392 B RAM cho Task 9.
- Task 9: complete (OLED TONG, THIET BI/Khac dùng chung dev_page, CHUA HOC, "THIET BI  BAN", CHAN DOAN y 46 f/Q, HE THONG thêm hàng RTC/Flash, Chọn đi hết vòng; build Debug + Release BUILD OK, check_rules và C2 0 vi phạm, host_test ALL PASS, python 85 OK, tools/tests 92 OK; Debug flash 60.036 / RAM 19.072; Release flash 60.036)
- Ruling: nút trạng thái vẽ " BAT " (đảo màu, ô 32 px từ cột 16) thay cho "[BAT]", "TAT" thường ở cột 17 — bản vẽ 02 chỉ có "BAT" đảo màu không ngoặc — nếu sai: đổi chuỗi 1 dòng.
- Ruling: dòng y 55 TONG thu gọn theo 3 mức khi quá 21 ký tự (mức 0 đủ; 1 kWh bỏ số lẻ; 2 bỏ thêm chữ d), bộ đệm 32 B nên độ dài đo đúng; nếu mức 2 vẫn > 21 (quá ~10.000 kWh/tháng, không đạt được với 10 A) thì cắt còn 20 ký tự + "~" — từ ~360 kWh tiền ≥ 1.000.000 đ nên "T12 400.0kWh 1.000.000d" (23) không vừa — nếu sai: vài ký tự cuối bị thay bằng ~ ở mức kWh phi thực tế.
- Ruling: dòng Tien bỏ khoảng trắng trước "(", rồi bỏ cả phần "(x%)" khi hết chỗ trong 21 ký tự — tiền ≥ ~100.000 đ làm "Tien 123.456d (12.3%)" dài 22 — nếu sai: mất % ở thiết bị tiêu thụ nhiều.
- Ruling: svc_energy_sum quá hạn ở TONG/HE THONG coi như số 0 (không giờ, không giá, rtc "?"), không giữ bản cũ — thêm bản sao tĩnh tốn ~44 B RAM, chỉ còn 384 B — nếu sai: trang TONG nháy "UP …/T-- 0.0kWh gia?" 1 khung khi khóa kẹt.
- Ruling: trang THIET BI khi n = 0 hoặc khóa quá hạn vẫn vẽ dòng y 55 (sự kiện / thanh đang học) — để thấy "HOC <tên>" lúc học lớp đầu tiên — nếu sai: không có.
- Task 10: complete (docs/00 B4.4 mục 7–8 + bảng cách thử FR5/FR7, docs/04 mục 6 + F3/F6 + font 11x18, CLAUDE.md lưu dữ liệu/TARIFF_*/`time`/font, spec dòng cập nhật; `--analyze` BUILD OK, 0 cảnh báo; host_test ALL PASS 91 test, python Ran 85 OK, tools Ran 92 OK, check_rules và C2 0 vi phạm; Release rồi Debug BUILD OK; Debug flash 60.052 / RAM 19.072; Release flash 60.052)
- Ruling: thêm "(đã làm 15/12)" thẳng vào ô ID của F3, F6 trong docs/04 thay vì thêm cột — bảng 4 cột đang dùng chung — nếu sai: không có.
- Ruling: docs/04 mục 6 dòng "v2 còn thiếu: lưu kWh" đổi thành "đã làm 15/12/2026 (v1.1)" — dòng đó trái với trạng thái thực — nếu sai: không có.
- Rà Review Focus (cả nhánh 2eb67b2..HEAD):
  1. Mất điện lúc xóa/ghi dở trang 63: `nv_log_scan_picks_highest_seq`, `nv_log_scan_tie_takes_later`, `nv_log_scan_blank_hole_and_full` (tests/host/test_civil.c) phủ chọn seq lớn nhất, ô trắng giữa, trang đầy. Còn lại cho Task 11: rút phích thật giữa lúc xóa/ghi, kiểm `seq` tăng 1 và `wh` không giảm.
  2. Đổi tập học: `test_bind_extend_pending_reset`, `test_bind_pending_times_out` (python/tests/test_energy_ref.py) và chuỗi `gan_tap_hoc` trong vector (energy_ref.py, host_test so từng bit). Còn lại cho Task 11: `nilm clr` rồi upload lại đúng file/khác file/ít lớp hơn trên mạch, xem `kwh dev`.
  3. Không có giờ/đổi tháng: `test_date_adopt_day_month`, `test_reset_keeps_period_without_time` (test_energy_ref.py), `test_set_time_stops_on_err` (test_uart.py). Còn lại cho Task 11: chạy khi RTC OFF/START, `time` báo ERR STATE, thử đặt giờ 23:59:50 cuối tháng (tùy chọn); LSE và pin chưa xác nhận.
  4. Khung không đều: `test_dt_clamped_and_wraps`, `test_invalid_or_stale_frame_counts_zero` và vector chuỗi ngẫu nhiên có khung hở. Còn lại cho Task 11: mất khung thật khi T_Storage xóa flash (`nilm_drop`, độ lệch kWh so PZEM trong 2 giờ).
  5. P/mức bất thường: `test_split_scales_when_levels_exceed_p`, `test_frame_clamps_extremes`, vector `bien`, UBSan trap trong host_test. Còn lại cho Task 11: đo `stat stk` để xác nhận ngăn xếp ≥ 25 % (T_Storage ước 264/512 B, T_NILM 488/768 B từ .ci); P âm (CT ngược) chỉ thử được trên mạch.

## Rà cuối toàn nhánh (15/12/2026)

- Rà 2eb67b2..c716cc8 bằng Opus. Fable 5.2 cần usage credits mà tài khoản chưa bật, nên người dùng chọn Opus. Kết luận: **With fixes**, 0 Critical, 2 Important, 10 Minor. Các Ruling ở trên đều hợp lý, không cái nào cần đảo lại.
- 5 mục Review Focus đều đạt như mong đợi, trừ mục 1 (xem I1).
- Báo cáo đầy đủ ở `.superpowers/sdd/2026-12-15-kwh-tien-dien/final-review-report.md`. Thư mục này git bỏ qua, nên các điểm chính được chép lại dưới đây.
- Trạng thái: **chưa sửa**. I1 và I2 làm đổi spec, nên chờ người dùng quyết rồi mới sửa một đợt.

**Important (cả hai do spec/kế hoạch quy định)**
- **I1.** `svc_storage.c:342-344`.
  - Khi lần ghi khẩn trước rơi vào ô 15 (khoảng 1/15 số lần mất điện), lúc khởi động T_Storage xóa trang 63 ngay, chỉ khoảng 0,1–0,2 s sau khi có điện.
  - Cắm phích chập chờn trúng 20–40 ms đang xóa thì mất tổng kWh cả tháng. Lần ghi bù này chỉ thử 1 lần.
  - Spec §5.6 ghi "ghi ngay".
  - Đề xuất: ghi bù trong vòng lặp của T_Storage, chỉ khi áp lưới đã ổn định (`svc_meas_mains_ok()` trả `armed` của dsp_vloss), có thử lại. Tốn khoảng 20–40 B flash.
- **I2.** `app_config.h:117` `RTC_LSE_TIMEOUT_MS 5000`, `bsp_rtc.c:102-106`.
  - Chờ LSE 5 s rồi FAIL, không thử lại. LSE khởi động điển hình khoảng 3 s, bản clone có thể lâu hơn. Lần bật đầu sau khi lắp pin có thể báo `rtc=FAIL` sai.
  - Đề xuất: nâng lên khoảng 30.000 ms (0 B), hoặc cho phép LSE lên muộn (khoảng 10–16 B).
  - Cả hai đổi spec §5.3/§5.11, cần người dùng đồng ý.

**Minor**
- **M1.** Tiêu chí FR7 "seq tăng đúng 1" (`docs/00:809`, spec `:448`) sai khoảng 1/15 lần thử, vì có ghi bù ô 15 hoặc ghi định kỳ chen giữa.
  - Sửa thành: "seq tăng ≥ 1, `wh` không nhỏ hơn giá trị đọc trước khi rút trừ vài Wh". Sửa cùng đợt (tài liệu).
- **M2.** `CLAUDE.md:122` còn ghi "4 trang cuối × 1 KB, ghi xoay vòng".
  - Thực tế: trang 60/61 là A/B hiệu chuẩn, trang 62 là tập học, trang 63 là nhật ký kWh ghi tuần tự. Sửa cùng đợt (tài liệu).
- **M3.** Lần ghi bù lúc khởi động chỉ thử 1 lần. Cách sửa I1 xử lý luôn.
- **M4.** Ô 15 bị dùng sau sụt áp mà MCU không reset thì `kwh_next = 16` cho tới lần ghi định kỳ (≤ 10 phút). Cách sửa I1 xử lý luôn.
- **M5.** Một `REQ_KWH` bắt buộc nằm trong hàng đợi lúc nguồn đang tắt dần có thể xóa trang khi nguồn sụp (`svc_storage.c:349-350`, `:282-289`). Cửa sổ rất hẹp.
  - Có thể không xóa trang khi `svc_meas_mains_ok()` là false. Tốn khoảng 10 B nếu đã làm I1.
- **M6.** Phần ghi nhật ký kWh của svc_storage (ghi, bỏ qua khi CRC giống, ghi bù, `kwh_next = 16` khi xóa hỏng) không có test trên PC. Có thể tách phần quyết định thành hàm thuần như `nv_log_plan`.
- **M7.** Dòng `kwh` không có "thời điểm" như spec §5.10 liệt kê. Kế hoạch Task 8 đã chốt định dạng, và thời điểm đã có ở lệnh `time`. Chấp nhận.
- **M8.** E2: `rtc_err` và `vlq` chỉ có ở `stat`, chưa có trên trang HỆ THỐNG. Thêm vào tốn khoảng 40 B, tùy chọn.
- **M9.** "THIET BI  BAN" hiện sai tới 1 s sau `nilm clr` (`svc_ui.c:356`). Coi RANGE như Khác thì tốn khoảng 10 B, tùy chọn.
- **M10.** Khối đầu `nv_record.h:4` còn ghi "về sau T_Storage (kWh, v2)". Nên ghi trang 63 / `NV_TYPE_KWH`. Sửa cùng đợt (tài liệu).

**Thêm vào Task 11**
- Trước phép thử FR7, đọc `kwh` và ghi lại cả `next`. Nếu chưa sửa I1, tránh rút phích khi `next = 15`.
- Đo `stat stk`, nhất là T_Storage (ước khoảng 316/512 B).
- Ở lần bật đầu có pin, đọc `time` sau ≥ 30 s rồi mới kết luận có LSE hay không.
- So `vlf` và `st_urg` sau mỗi lần rút phích.
- Đo thời gian chờ khóa khi ghi khẩn (≤ 20 ms).

**Việc tiếp theo** (khi người dùng bảo làm)
1. Người dùng chọn cách sửa I1 và I2.
2. Một subagent sửa I1, I2, M1, M2, M10 trong một đợt (cộng M3–M5 nếu đi kèm I1), rồi rà lại phần sửa.
3. Báo người dùng toàn bộ Ruling và Minor còn lại.
4. Task 11 trên mạch chỉ khi người dùng bảo nạp.

## Đợt sửa sau rà cuối (15/12/2026)

- Người dùng chọn:
  - I1: chỉ ghi bù khi điện lưới ổn định, trong vòng lặp T_Storage, có thử lại.
  - I2: `RTC_LSE_TIMEOUT_MS` = 30000.
  - Làm thêm M8 và M9.
- Một subagent Opus sửa, commit 8dcb4fe (firmware, test) và 8945a86 (tài liệu).
  - Đã xử lý I1, I2, M1, M2, M3, M4, M5, M8, M9, M10. Để lại M6, M7.
  - Flash/RAM 60.180 / 19.072 B ở cả Debug và Release.
  - Test: host 95 ALL PASS, python 85 OK, tools 92 OK. check_rules, C2 và `--analyze` đều 0.
  - Controller đã chạy lại host test và Debug: kết quả khớp.
- Thay đổi hành vi đáng chú ý:
  - Mọi lần xóa trang 63 do ghi thường bị hoãn khi `svc_meas_mains_ok()` là false. Lệnh này trả `armed` của dsp_vloss: ≥ 176 V đủ 50 khung.
  - Vì vậy khi chạy bằng USB hoặc ST-Link không có 220 V, sau ô 14 các lệnh `kwh save` và `kwh reset` chờ tới khi có điện lưới.
  - Ghi khẩn không đổi.
- Rà lại phần sửa bằng Opus (a413693..8945a86): cả 10 mục đều ADDRESSED, không có lỗi mới mức Critical hay Important.
  - Minor Q1: khi chưa từng canh được (ví dụ hiệu chuẩn làm V đọc thấp), ghi thường và REQ_KWH hoãn mãi, `st_err` vẫn bằng 0, chỉ thấy qua `kwh next=15/16`. Để lại.
  - Minor Q2: thử lại không giới hạn tốc độ. Nếu flash trang 63 hỏng hẳn thì cứ ≤ 500 ms xóa một lần, `ovr` và `st_err` tăng. Để lại.
- Đã sửa kế hoạch Task 11:
  - chờ ≥ 30 s mới kết luận LSE;
  - tiêu chí FR7 đổi thành "seq tăng ≥ 1";
  - trỏ tới mục "Thêm vào Task 11".
  - Bước Task 10 "kwh_next ≥ KWH_SLOTS thì ghi ngay" ở kế hoạch đã được thay bằng ghi bù khi điện ổn định (spec §5.6).
- Còn ngoài phạm vi, chưa sửa:
  - `giai_dap/tao_hoi_dap.py:298` còn ghi "4 trang xoay vòng";
  - hàng `UI_OLED_FLIP_Y` trong BAN_GIAO.md vỡ do comment 2 dòng (có từ trước).

## Minor để lại (chép từ sổ SDD trước khi xóa thư mục tạm)

- T1:
  - Chưa test bão hòa Acc ở 2^32−1.
  - Vector `v` thiếu ca yymm//100 > 99 và tháng 13.
  - Vài điểm hình thức trong test Python.
- T2:
  - `civil_from_sec` trên năm 2099 chưa test; thiếu ca 2000-02-29 và ca chuỗi sai độ dài.
  - `tvec` cắt dòng > 1023 ký tự mà không báo.
  - `nv_log_plan` với n == 0 trả ô 0.
- T3:
  - `n_run` kẹp ≤ 8 trước khi lọc lớp; không thể xảy ra.
  - Bộ test energy im lặng ở thẻ lạ và khi bị cắt.
- T4: các nhánh `nilm_tariff_ok` chưa test hết.
- T5:
  - LSE lên sau khi đã FAIL vẫn không được nhận. Nay đã nâng lên 30 s nhưng vẫn không nhận LSE lên muộn.
  - Ở trạng thái RUN không kiểm lại LSERDY.
  - Chưa xử lý LSEBYP còn sót.
- T6:
  - `set_time` không có cận trên (đường UART đã kẹp 2099).
  - Ghi kWh dùng chung bộ đếm saves/errors với các bản ghi khác.
  - Lỗi `bsp_rtc_set` chỉ thấy qua `rtc_err`.
  - Ghi khẩn chờ khóa ≤ 20 ms; đo ở T11.
- T7: sụt áp < 110 V sau khi đã canh gây ngắt nhầm và dùng mất ô khẩn; kiểm ở T11. Việc vlq chưa có trên OLED đã xử lý bằng M8.
- T8:
  - Vị trí trường trong `stat`.
  - `kwh dev` khóa nhiều lần.
  - `cmd_pzem` đọc trong 2 đoạn găng tách nhau.
  - `ssd1306.h` còn ghi "3 font".
  - Chưa có test Python cho đường set_time bị lệch.
- T9:
  - Bố cục dồn trái, chưa căn phải như bản vẽ 01/02.
  - TAT ở cột 17.
  - Hàng RTC dài hơn 21 ký tự khi bộ đếm Flash có 10 chữ số.
  - Comment của s_dev; comment bộ đệm ghi 28, thực tế 29.
  - Lỗi "BAN" đã xử lý bằng M9.
- T10: ngưỡng dsp_vloss chưa ghi vào docs/04 và CLAUDE.md. Hai mục CLAUDE.md và FR7 đã xử lý bằng M1, M2.
- Rà cuối:
  - M6: chưa có test PC cho vòng lặp kWh của svc_storage.
  - M7: dòng `kwh` không có thời điểm.
  - Q1, Q2 như trên.

## Task 11: thử trên mạch (15/12/2026 tối)

- **Bước 1, nạp:** bản Release 5bede30 (60.180 B), chip ID 0x410, kiểm lại khớp.
  - ST-Link V2 clone lúc đầu lỗi kết nối lúc được lúc không (`DEV_TARGET_CMD_ERR`, `DEV_CONNECT_ERR`, "Cannot connect to access port 0").
  - Người dùng cắm lại dây SWD thì `flash.py --yes` nạp được ngay lần đầu.
- **Sau khi khởi động 60 s, chỉ đọc:**
  - `ver` ra 1.1.0.
  - `time` ra `- rtc=RUN`: LSE 32,768 kHz có và chạy.
  - `kwh` ra `load=EMPTY seq=1 next=1 n=5`, đạt.
  - `stat` có `fr=3038`, `ovr=0`, mọi bộ đếm lỗi bằng 0.
  - `stat stk`, tính theo byte còn trống: T_Measure 344/768, T_Comm 336/896, T_NILM 320/768, T_Pzem 304/512, T_UI 272/768, T_Storage 184/512, T_Super 240/384, heap 496. Mọi task còn ≥ 35 %, đạt C4.
  - `kwh dev` ra `sac_laptop:0:3:0`, tức 3 lần bật trong 60 s đầu. Chưa rõ có tải thật hay nhận nhầm, cần theo dõi.
- **Bước 2, giờ:** `nilm_uart.py -p COM8 time` thoát 0, đọc lại `2026-12-15 21:29:35 rtc=RUN`, đạt.
  - Sau đó `kwh` ra `ky=2612 dd=15`, `seq` lên 3. Có 2 lần ghi do đổi kỳ từ 0 sang 2612.
- **Bước 3, nhật ký:**
  - `kwh save`: `next` lên 4 ngay, `seq` lên sau khi ghi xong.
  - Lệnh `reset` (reset mềm) rồi đọc lại: `load=OK seq=4 next=4`, `wh=2` còn nguyên, giờ vẫn chạy (21:29:48). Đạt.
- **Bước 3, giữ giờ khi mất hết nguồn:** rút 220 V, ST-Link và USB-UART khoảng 1 phút.
  - Kết quả: `time` lệch ≤ 1 s so với PC, vẫn `rtc=RUN`, `load=OK`. Đạt.
  - Ngay sau khi cắm lại:
    - V nhảy 80–90 V, f lên 53–57 Hz, `vlf` lên 13, `st_urg` lên 7, `seq` lên 13;
    - UART lẫn ký tự rác, `i2c_err` lên 8.
  - Theo dõi 2 phút không ST-Link thì sạch: V 220,8–222,5 V, các bộ đếm đứng yên. Nhiều khả năng các lỗi trên là gai nhiễu lúc rút cắm dây.
  - V đọc khoảng 214 V khi cắm ST-Link, 221–222 V khi không cắm. Chưa rõ do điện lưới hay do 3,3 V khác nhau; đối chiếu khi chạy FR5.
- **FR7, tải khoảng 45 W, rút phích ở ổ tường 4 lần:**
  - Lần 1: `seq` 13→14, `wh` 9→9. Đạt.
  - Lần 2: `seq` 14→15, `wh` 10. Đạt.
  - **Lần 3: không ghi khẩn**, `seq` và `next` vẫn 15 (ô 15 còn trống). Chưa rõ nguyên nhân, vì bộ đếm lỗi nằm trong RAM và mất khi khởi động lại.
  - Lần 4: `seq` 15→17, `next` 15→1, `wh` 11→12, `st_err=0`. Ghi khẩn vào ô 15 rồi ghi bù (I1) chạy đúng. Đạt.
- **Cần tìm nguyên nhân:**
  - Ghi khẩn không chạy 1/4 lần. Có thể do chờ khóa NILM, hàng đợi đầy, hoặc không thấy mất áp. Cần thử thêm và có cách giữ lại bộ đếm lỗi qua lần khởi động.
  - `i2c_err=2 oled_err=1` sau phần lớn các lần cấp điện, có lẽ OLED lên nguồn chậm hơn chip.
  - NILM: `sac_laptop` đếm bật khoảng 1 lần mỗi 15–20 s (tới 70 lần) mà 0 Wh khi chạy tải khoảng 40 W. Phát hiện sự kiện báo nhầm. Không ảnh hưởng tổng kWh.
- **FR5, so kWh với PZEM (tải quạt + sạc laptop, khoảng 40–46 W):**
  - Mốc 15/12 22:37:46: mạch `wh=36`, PZEM `ewh=231`.
  - Đọc 16/12 02:07:52 (sau 3,50 h): mạch `wh=183`, PZEM `ewh=379`.
  - Δ mạch 147 Wh, Δ PZEM 148 Wh, lệch −0,7 % (độ phân giải 1 Wh mỗi bên, khoảng ±1,4 %). Đạt (≤ 5 %).
  - `stat` lúc đọc: `up=5809` s, tức mạch đã khởi động lại lúc khoảng 00:31; chưa rõ nguyên nhân (bộ đếm lỗi mất khi khởi động lại). `vlf=0 st_err=0 i2c_err=0`, `pz_ok` tăng, không lỗi.
  - PZEM tắt sau lần khởi động lại (mặc định); bật `pzem on` để đọc rồi `pzem off` trả lại như cũ.
- Còn lại: so OLED với bản vẽ, sang tháng (tùy chọn).
