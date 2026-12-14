# SDD ledger — plan: docs/superpowers/plans/2026-12-12-firmware-v1.md

Spec: docs/superpowers/specs/2026-12-12-firmware-rules-design.md (đọc được).
Setup: Ruling: project không phải git repo → không worktree, không commit, không dùng script task-start/task-done
(cần git); chạy lệnh test thủ công và ghi dòng ledger bằng tay — mất: không có BASE/commit để soát theo dải.

## Pre-flight (giao diện dùng chung giữa các task)
| Task sinh | Task dùng | Giao diện | Kết quả |
|---|---|---|---|
| 1 check_rules A4 (tên hàm public = tiền tố tên file) | 2, 7 app_main | `app_init`, `app_create_tasks` không bắt đầu bằng `app_main` | Ruling: đổi thành `app_main_init()`, `app_main_create_tasks()` — tên hàm chỉ ra file chứa nó — mất: 2 dòng móc USER CODE dài hơn chút |
| 1 check_rules A4 | 5 bsp_fault/bsp_* | `HardFault_Handler`, `HAL_*Callback` không có tiền tố module | Ruling: A4 miễn các tên bắt buộc của CMSIS/HAL/FreeRTOS (`*_Handler`, `*_IRQHandler`, `HAL_*Callback`, `vApplication*Hook`) chỉ trong bsp/ — mất: không |
| 1 check_rules A4/A7 (phân tích câu lệnh cấp file) | 7 app_main (X-macro) | lời gọi X-macro ở cấp file không có `;` làm bộ phân tích nhầm | Ruling: X-macro chỉ được bung bên trong `#define` hoặc trong `{...}` khởi tạo mảng; stack các task cấp từ 1 vùng chung tính bằng tổng X-macro — mất: thêm 1 bảng offset lúc chạy |
| 1 check_rules A2 (lớp app chỉ include services, bsp) | 7 | services không được include app → `alive` (báo sống) không thể nằm ở app_supervisor | Đã giải trong plan: `common/alive` — OK |
| 1 check_rules C1 (osXxxNew chỉ ở app_main.c) | 7 services | services cần handle hàng đợi | Đã giải trong plan: `svc_*_bind(q)` — OK |
| 2 build.py bước 5 gen_handover | 9 | gen_handover.py chưa có ở Task 2 | Ruling: build.py bỏ qua bước này nếu file chưa có — mất: không |
| 3 proto (khung) | 7 svc_comm, 8 python | bố cục payload REPLAY_OUT chưa chốt trong plan | Ruling: chốt ở `proto.h` (Task 7 thêm `PROTO_REPLAY_OUT_LEN` + mô tả trường) và Python đọc theo đó — mất: không |
| 4 dsp_calib_t | 7 svc_calib/svc_storage | kiểu dùng chung | OK |
| 5 bsp_i2c_mem_write | 6 dev_ssd1306 + fake | cùng chữ ký | OK |

## Tiến độ
Task 1: complete (không có commit — không git; tests: py -3.11 -I -m unittest discover -s firmware/NILM_FW/tools/tests → 50/50 OK; check_rules.py CLI → 0 vi phạm, exit 0)
Task 1: Ruling: thêm mã R0 (RULE-OK thiếu lý do) ngoài 34 quy tắc — để bộ kiểm báo được lỗi của chính cơ chế ngoại lệ — mất: không
Task 1: Ruling: D2 cho phép gọi tự do các hàm chỉ đọc bộ đếm/thanh ghi (OWNER_ANY: bsp_adc_read_regs, bsp_*_error_count…) — lệnh stat/reg của T_Comm cần đọc — mất: phải giữ danh sách này khi thêm hàm đọc mới
Task 1: Ruling: PIN_ALTERNATIVES chấp nhận ADCx_IN0|ADC1_IN0 và ADCx_IN1|ADC2_IN1 — chưa biết CubeMX ghi tên nào ở chế độ dual; sửa sau khi sinh .ioc thật (Task 2) — mất: không
Task 2: complete (không commit — không git; tests: py -3.11 -I -m unittest discover -s firmware/NILM_FW/tools/tests → 81/81 OK; build.py --clean → check_rules 0 vi phạm (gồm A1/F5/D3), 0 cảnh báo, size_report PASS Flash 17728/57344 B RAM 5176/16384 B, C2 1 file .ci 0 vi phạm; --preset Release OK (15772 B); --analyze OK; cubemx_regen.py chạy thật: sinh lại y hệt bản sao lưu, móc còn đủ, A1 sạch)
Task 2: Ruling: giữ defaultTask (CubeMX luôn tạo lại dù xóa) — động, 64 word, heap FreeRTOS 512 B, thân gọi app_main_default_task() → osThreadExit() — mất: 512 B heap bỏ trống sau khi task thoát
Task 2: Ruling: thêm 5 điểm nối ngoài plan: app_main_default_task, app_main_on_cube_error, app_main_on_rtos_assert(file, line), app_main_on_stack_overflow(name), app_main_on_malloc_failed — cần cho D3 (configASSERT gọi App) và E3 — mất: không; Task 5/7 thay thân hàm bằng bsp_fault (ghi BKP rồi reset)
Task 2: Ruling: FreeRTOSConfig.h USER CODE 1 khai báo lại nguyên mẫu app_main_on_rtos_assert thay vì include app_main.h — thư viện FreeRTOS (OBJECT trong thư mục con CubeMX) không có đường dẫn App/; app_main.c thấy cả 2 khai báo nên lệch nhau là lỗi biên dịch — mất: đổi chữ ký phải sửa 2 chỗ
Task 2: Ruling: include(App/app.cmake) đặt TRƯỚC add_subdirectory(cmake/stm32cubemx); App/ là OBJECT library nilm_app; header CubeMX/HAL/FreeRTOS nạp dạng SYSTEM qua $<TARGET_PROPERTY:stm32cubemx,…> — để -Og và -fmacro-prefix-map áp cả HAL/FreeRTOS, cờ chặt không soi header vendor — mất: không
Task 2: Ruling: thêm tools/toolchain.py (ngoài danh sách file của plan) — tìm gcc/cmake/ninja/gcc PC/CubeMX dùng chung cho build, size_report, cubemx_regen, flash, host_test; ưu tiên plugin CubeIDE (cmake 4.4.3, ninja) — mất: thêm 1 file
Task 2: Ruling: check_rules thêm write_baseline(update=True) và --update-baseline; cubemx_regen dùng nó — nếu không, mỗi lần sinh lại CubeMX buộc ghi baseline mới và A1 hết kiểm các móc — mất: không
Task 2: Ruling: cubemx_regen kiểm thêm kết quả sinh (đủ main/freertos/sysmem/syscalls trong CMakeLists, không có đường dẫn tuyệt đối), không chỉ đọc nhật ký — lỗi 12/12 (thiếu sysmem/syscalls) không để chữ "Exception" trong stdout — mất: không
Task 2: Ruling: check_rules --callgraph báo lỗi khi không thấy file .ci nào — mất cờ -fcallgraph-info thì C2 không được "sạch giả" — mất: không
Task 2: Ruling: build.py không chặn build vì cảnh báo ngoài App/ (chỉ đếm và in) — nhóm không được sửa code CubeMX/HAL; App/ đã -Werror — mất: cảnh báo HAL mới có thể bị bỏ qua nếu không đọc dòng tổng kết
Task 2: Ruling: build.py thêm cờ --no-check (ngoài plan) và gọi bước 5 là `gen_handover.py --build-dir build/<preset>` — Task 9 phải theo giao diện này — mất: không
Task 2: Ruling: halt_forever() quay trên biến volatile CẤP FILE s_halt_spins — -fanalyzer GCC 14 coi `for(;;){}` và cả vòng tăng biến volatile CỤC BỘ là lỗi CWE-835 — mất: 4 B RAM
Task 2: Ruling: PIN_ALTERNATIVES giữ nguyên — .ioc thật ghi ADCx_IN0/ADCx_IN1 ở chế độ dual (khớp giá trị chính) — mất: không
Task 2: ghi chú cho Task 7: MX_IWDG_Init() bật IWDG trước scheduler; bản Task 2 không ai cho ăn → nếu nạp, chip reset mỗi ~2 s (đúng dự kiến). Task 7: từ reset tới lần cho ăn đầu phải < 1,33 s (LSI 60 kHz, xấu nhất).
Task 2: ghi chú cho Task 9: file .su ghi vị trí app_main_on_rtos_assert là FreeRTOSConfig.h (chỗ khai báo đầu) — gen_handover không dựa vào đường dẫn trong .su để biết hàm thuộc file nào.
Task 3: complete (không commit; tests: py -3.11 -I firmware/NILM_FW/tools/host_test.py → 15 test, 85 phép kiểm, ALL PASS, exit 0 [thử đột biến CRC → FAILED exit 1]; unittest tools 82/82 OK; build.py → 0 vi phạm, BUILD OK Debug, Flash 17728 B RAM 5176 B, C2 8 file .ci 0 vi phạm)
Task 3: Ruling: proto_rx_push có thêm kết quả PROTO_RX_IDLE (byte không thuộc khung) ngoài MORE|FRAME|ERR_LEN|ERR_CRC — T_Comm đưa mọi byte qua proto trước, byte IDLE chuyển sang bộ đọc dòng lệnh; không cần đoán "đang ở chế độ nào" — mất: không
Task 3: Ruling: APP_MUST_CHECK/APP_NORETURN/APP_UNUSED định nghĩa trong common/app_err.h (plan chỉ nói APP_MUST_CHECK ở app_err.h) — một chỗ cho thuộc tính dùng chung — mất: không
Task 3: Ruling: nv_record_unpack kiểm theo thứ tự: chỗ chứa → toàn 0xFF (EMPTY) → magic (CRC) → kiểu/độ dài (PARAM) → CRC; payload lẻ đệm 0xFF — sai magic coi như hỏng (CRC) vì không phải flash trắng — mất: không
Task 3: Ruling: app_tasks.h ghi sẵn hàm vào svc_<x>_task / app_supervisor_task và ngăn xếp tạm (160/224/128/192/128/96 word) — Task 7 chỉnh theo mức dùng thật (lệnh stat) — mất: phải sửa nếu Task 7 đổi tên hàm vào
Task 3: Ruling: check_rules coi _Static_assert/static_assert cấp file là "other" (trước đó báo nhầm A4 biến không static) — test test_A4_static_assert_is_not_a_variable RED→GREEN — mất: không
Task 3: Ruling: tests/host/test_main.c lấy danh sách test từ build/host/test_list.inc do host_test.py sinh (quét dòng TEST(...)) — không phải đăng ký tay, không sót test — mất: TEST phải viết ở đầu dòng
Task 4: complete (không commit; tests: py -3.11 -I firmware/NILM_FW/tools/host_test.py → 29 test, 331 phép kiểm, ALL PASS; vector 10 case 92 khung 0 trường lệch [đã thấy test vector bắt lệch 162 trường khi C đổi mà Python chưa]; build.py → 0 vi phạm, BUILD OK, dsp có -Wconversion -Wsign-conversion -Werror, 0 cảnh báo, C2 15 .ci 0 vi phạm)
Task 4: Ruling: dsp_offset_t thêm `bool primed` (plan chỉ có mid_q16) — cần để "khung đầu gán thẳng" — mất: không
Task 4: Ruling: p_q8, q_q8 kiểu int64 trong dsp_power_res_t và dsp_frame_out_t — tích Q4·Q4 có thể tới 4,29e9 (> int32) khi offset còn lệch lúc khởi động; yêu cầu "không tràn" — mất: REPLAY_OUT phải chứa 8 B cho mỗi trường này
Task 4: Ruling: dsp_frame_process trả void, n ngoài 1..64 → APP_ASSERT — svc chỉ gọi với 64; replay kiểm độ dài trước — mất: replay sai độ dài lọt qua svc sẽ reset chip (phải kiểm ở svc_comm)
Task 4: Ruling: dò tần số chỉ bắt đầu khi offset áp đã có khung đầu; IIR chu kỳ làm tròn (+4)>>3 — khung đầu dùng offset 2048 thay vì ~1871 làm chu kỳ đầu sai ~1,4 mẫu, IIR kéo sai số 0,8 % sau 10 khung (test dsp_230V_5A_pf08/vloss RED→GREEN) — mất: f có sớm hơn 1 khung nếu bỏ
Task 4: Ruling: hệ số mặc định kv 257.813 µV/LSB, ki 8.952 µA/LSB, k 13537 (tính từ docs/00: LSB 805,66 µV × 16 × 20; /180 Ω × 2000) — tóm tắt trước ghi ≈258.800/8.950 không rõ nguồn — mất: chỉ là mặc định trước hiệu chuẩn, sai ~0,4 %
Task 4: Ruling: hằng số mới trong app_config.h: MEAS_OFFSET_SHIFT 4, MEAS_SETTLE_FRAMES 3, MEAS_FREQ_HYST_Q4 800 (50 LSB), MEAS_FREQ_TIMEOUT 320, MEAS_FREQ_MIN/MAX 40/70, MEAS_I_MIN_Q4 48 (3 LSB ≈ 27 mA) — plan không cho số — mất: chỉnh trên mạch thật nếu nhiễu khác
Task 4: Ruling: ΣV² tính trên áp ĐÃ bù pha (giống plan: push(a, v, i, v_q)) — nội suy tuyến tính làm biên độ giảm ≤ 0,12 % (k ≈ 0,5) — mất: V thấp 0,12 %, hiệu chuẩn kv hấp thụ nếu giữ k
Task 4: Ruling: Q dùng trễ cố định 16 mẫu: ở 49,5/50,5 Hz trễ lệch 90° khoảng 0,9° → P lọt sang Q ~1,6 % P; không có test Q ở tần số lệch — mất: Q sai vài % khi lưới lệch 0,5 Hz (chấp nhận cho v1)
Task 4: Ruling: tạo thư mục python/ với dsp_ref.py ngay ở Task 4 (plan ghi ở Task 4) — host_test.py tự chạy dsp_ref --vectors nếu có file — mất: không
Task 5: complete (không commit; plan chỉ yêu cầu build + check_rules vì bsp là code HAL không chạy được trên PC; build.py → check_rules 0 vi phạm (A3, E1, F3), BUILD OK, 0 cảnh báo, RAM 5712 B, C2 23 .ci 0 vi phạm; nm: HardFault_Handler của App thay Default_Handler; host_test vẫn ALL PASS)
Task 5: Ruling: BSP_UART_PC_RX_SIZE = 512 (không phải 256) — khung REPLAY_IN dài 265 B — mất: 256 B RAM
Task 5: Ruling: cổng PC nhận bằng HAL_UARTEx_ReceiveToIdle_DMA vòng (báo ở IDLE/nửa/đầy); lỗi chặn (tràn, DMA) thì tự bật nhận lại trong ErrorCallback — mất: byte trong đệm lúc lỗi bị bỏ
Task 5: Ruling: PZEM bật nhận (ReceiveToIdle_IT) TRƯỚC khi gửi — không lỡ byte đầu của trả lời — mất: không
Task 5: Ruling: bsp_sys thêm bsp_sys_delay_us (gỡ kẹt I2C) và bsp_sys_flash_kb (lệnh ver); KHÔNG đọc DBGMCU_IDCODE vì ES096 nói phần mềm không đọc được khi không gắn debugger — mất: không
Task 5: Ruling: bsp_wdg thêm bsp_wdg_error_count (chỉ app_supervisor/app_main gọi được theo D2) — mất: lệnh stat muốn in thì phải hỏi qua app_supervisor
Task 5: Ruling: bsp_fault thêm reset_name/cause_name, on_rtos_assert, hard_c, mã BSP_FAULT_HANG/TEST; BKP: DR1 magic 0xFA17 ghi cuối, DR2 loại, DR3–6 pc/lr, DR7 dòng, DR8–10 tên 6 ký tự (đuôi tên file hoặc đầu tên task); đọc xong thì xóa magic — mất: nếu không có pin VBAT, bản ghi vẫn còn qua reset mềm (BKP chỉ mất khi mất cả VDD và VBAT)
Task 5: Ruling: bsp_i2c_recover: 9 xung SCL khi SDA bị giữ + STOP + SWRST + DeInit/Init (gộp ES096 §2.13.7 và gỡ slave kẹt) — chưa thử trên mạch — mất: nếu vẫn kẹt trả APP_ERR_BUSY
Task 5: Ruling: bsp_flash xóa trang làm CPU đứng ~20 ms (chạy code từ flash) → có thể mất 1 khung đo khi lưu hiệu chuẩn; chấp nhận vì hiếm — mất: 1 khung mỗi lần "cal save"
Task 6: complete (không commit; tests: host_test.py → 36 test, 379 phép kiểm, ALL PASS (gồm pzem_build_read_request F8 04 00 00 00 0A 64 64, pzem_parse_sample/errors/32bit, ssd1306_font_A_pixels, ssd1306_inverse_and_width, ssd1306_init_and_flush 1024 B reg 0x40); build.py → 0 vi phạm, BUILD OK, Flash 19152 B, C2 26 .ci 0 vi phạm)
Task 6: Ruling: dev_pzem_parse: độ dài ≠ 25 → PARAM, sai CRC → CRC, sai địa chỉ/mã hàm/số byte → STATE (kiểm CRC trước) — plan chỉ nói "lỗi tương ứng" — mất: không
Task 6: Ruling: dev_pzem_to_frame để q_dvar = 0, h3/h5 = 0; svc_pzem (Task 7) tính |Q| = √(S² − P²) bằng dsp_isqrt64 vì devices không được include dsp — mất: Q của PZEM không có dấu
Task 6: Ruling: dev_ssd1306 thêm dev_ssd1306_recover() (chỉ dev_ssd1306 được gọi bsp_i2c_*, D2) và dev_ssd1306_font_h(); hằng kích thước tên DEV_SSD1306_WIDTH/HEIGHT (DEV_SSD1306_H trùng include guard) — mất: không
Task 6: Ruling: chỉ chép ssd1306_fonts.c/.h + LICENSE (không chép ssd1306_conf_template.h); include dir App/third_party/ssd1306_fonts; shim ssd1306.h bật 6x8/7x10/11x18 (+6,8 KB flash khi dùng) — mất: không
Task 6: Ruling: chuỗi khởi tạo SSD1306 dùng A1/C8 (lật cột + quét ngược, kiểu module phổ biến chân ở trên) — chưa thấy module thật — mất: nếu chữ bị ngược thì đổi A1→A0, C8→C0
Task 7: complete (không có git; tests: build.py Debug + --preset Release + --analyze → BUILD OK, check_rules 0 vi phạm, C2 36 .ci 0 vi phạm; Flash Debug 52056 / Release 47116 B ≤ 57344; RAM 15992 ≤ 16384 B; host_test.py → 41 test, 414 phép kiểm, ALL PASS; unittest tools 83 OK)
Task 7: Ruling: thêm common/cli_args.{h,c} (tách từ, đọc u32/i32 có kiểm tràn) + test_cli_args.c (TDD RED→GREEN) — svc_cli phụ thuộc RTOS nên không thử trên PC được; phần dễ hỏng nhất khi gặp dòng rác là đọc số → tách ra C thuần để thử — mất: thêm 1 module common
Task 7: Ruling: proto_put_le() + PROTO_REPLAY_OUT_LEN = 84 (out 52 B + MeasFrame 32 B, LE) có test proto_put_le_bytes — plan để ngỏ bố cục REPLAY_OUT — mất: nilm_proto.py (Task 8) phải theo đúng bố cục này
Task 7: Ruling: check_rules OWNER_ANY thêm bsp_wdg_error_count (+ test_D2_wdg_error_count_is_read_only_ok) — E2 bắt bộ đếm WDG hiện ở "stat" và trang HE THONG, mà svc_cli/svc_ui không thuộc OWNERS của bsp_wdg_ — mất: không
Task 7: Ruling: hằng số mới trong app_config.h: COMM_BAUD_MIN/MAX (bsp_uart dùng chung), COMM_STREAM_DEPTH 8, STORAGE_QUEUE_DEPTH 4, CAPTURE_FRAMES 8, UI_OLED_RETRY_MS 5000, UI_BTN_DEBOUNCE_MS 150, PZEM_REPLY_TIMEOUT_MS 200, PZEM_STALE_MS 3000, MEAS_WAIT_MS 100 — plan không ghi giá trị — mất: chỉnh 1 chỗ
Task 7: Ruling: app_tasks.h thêm APP_TASK_PRIO_TYPE (= osPriority_t) — D3 cấm token osPriority ở app_main.c, mà bảng task cần kiểu ưu tiên — mất: không
Task 7: Ruling: OLED v1 có 3 trang TONG / CHAN DOAN / HE THONG, nút Chọn đổi trang, nút Học chưa dùng; đầu trang TONG ghi thời gian chạy (chưa có RTC), dòng kWh/tiền thay bằng PF+f và Q — bản v1 chưa có NILM/kWh/RTC; bản vẽ docs/oled là cho bản đủ — mất: phải vẽ lại khi có NILM (v2)
Task 7: Ruling: cảnh báo trang TONG theo thứ tự LOI ADC > MAT AP > CHAM BIEN ADC > CAL MAC DINH > MAT PZEM; thêm "LOI ADC" (ADC không khởi động hoặc khung cũ > 200 ms) — "CHAM BIEN ADC" nghĩa là chạm biên (clipping), không phải hỏng ADC — mất: không
Task 7: Ruling: PZEM mặc định TẮT, bật bằng "pzem on" (không lưu flash) — CLAUDE.md: T_Pzem chỉ chạy khi dùng PA dự phòng hoặc hiệu chuẩn — mất: PA dự phòng phải gõ "pzem on" sau mỗi lần khởi động
Task 7: Ruling: svc_pzem tính |Q| = √(S² − P²) từ V·I của PZEM (không có dấu) — PZEM-004T không đo Q — mất: Q của PZEM luôn dương; so sánh dấu Q phải dùng mạch đo
Task 7: Ruling: lệnh "cap" chụp 8 khung (2 KB RAM), gửi 8 khung nhị phân CAPTURE (seq 0..7, mỗi khung 64 cặp u32 thô); T_Comm báo sống giữa các khung — RAM chỉ còn ~400 B — mất: muốn chụp dài hơn phải gửi nhiều lần
Task 7: Ruling: T_Super ghi HANG + tên task rồi reset ngay khi một task quá 2 s không báo sống (không chờ IWDG) — có tên task trong bản ghi lỗi (E3) — mất: không
Task 7: Ruling: lệnh "stat stk" (tham số phụ của stat) in ngăn xếp còn trống từng task + heap — C4 cần xem mức ngăn xếp, dòng "stat" đã dài ~330 ký tự — mất: không
Task 7: Ruling: trả lời lỗi đúng dạng "ERR <mã> <tên>" không kèm chi tiết; dòng > 64 ký tự → "ERR 1 PARAM" — plan ghi đúng định dạng này — mất: người dùng phải tự đoán tham số sai (có "help")
Task 7: Ruling: replay dùng t_ms = seq × 20 ms và hiệu chuẩn đang dùng, seq = 0 khởi tạo lại bộ DSP replay — để kết quả lặp lại được, so từng bit với dsp_ref.py — mất: không
Task 7: Ruling: RAM 97,6 % (còn 392 B) do bảng 56 mức ưu tiên FreeRTOS (1120 B) + task timer CubeMX bật sẵn (~770 B) — không sửa .ioc lúc này — mất: v2 (NILM) phải tắt configUSE_TIMERS hoặc giảm bộ đệm (s_replay_pairs 256 B, capture 2 KB)
Task 7: Ruling: ngăn xếp ước từ .ci (chưa tính ~72 B ngắt/chuyển ngữ cảnh): T_Measure 384/640 B, T_Comm 540/896 B, T_UI 364/768, T_Pzem 144/512, T_Storage 188/512, T_Super 40/384 — giữ kích thước plan — mất: T_Measure chỉ còn ~29 % (sát C4 25 %), phải xác nhận "stat stk" trên mạch
Task 8: complete (không có git; tests: py -3.11 -I -m unittest discover -s python/tests → Ran 25 tests OK; host_test.py → 42 test, 427 phép kiểm, ALL PASS; build.py Debug → BUILD OK)
Task 8: Ruling: chuyển đóng gói REPLAY_OUT từ svc_meas sang dsp_frame_pack_replay() (C thuần) + test dsp_pack_replay_offsets ghim vị trí byte; test_proto.py ghim cùng vị trí phía Python — svc_meas phụ thuộc RTOS nên bố cục không thử được trên PC — mất: dsp_frame.h include proto.h + meas_frame.h (common, hợp lệ)
Task 8: Ruling: thêm python/tests/test_uart.py với mạch giả (FakeDevice chạy dsp_ref, bỏ khung dở sau 50 ms như firmware) để thử Link/replay/fuzz không cần cổng COM — plan chỉ nêu 2 file test; logic replay/fuzz là phần dễ sai nhất của nilm_uart — mất: mạch giả có thể lệch firmware thật (đã ghim bằng các test vị trí byte)
Task 8: Ruling: test_dsp_ref.py qua ngay lần đầu (không có RED) — nó kiểm mô hình Python đã có từ Task 4 với ngưỡng của test_dsp.c, đúng yêu cầu plan "dsp_ref khớp các ca vật lý"; RED chỉ có ở test_proto/test_uart (thiếu module) — mất: không
Task 8: Ruling: replay so với dsp_ref theo hiệu chuẩn ĐANG DÙNG trên mạch (đọc bằng "cal"), không theo Calib riêng của từng ca vector — firmware replay luôn dùng hiệu chuẩn hiện tại — mất: không
Task 8: Ruling: fuzz chỉ gửi CR/LF sau dòng mở đầu "~" và mở đầu bằng "~" — để rác không bao giờ thành lệnh thật (reset, test hang, baud) — mất: không thử chuỗi lệnh hợp lệ bị chèn rác
Task 9: complete (không có git; tests: build.py --analyze / Debug / --preset Release → BUILD OK, 0 vi phạm, 0 cảnh báo trong và ngoài App/, C2 36 .ci 0 vi phạm; Release Flash 47092 B, RAM 15984 B; host_test.py → 42 test, 427 phép kiểm, ALL PASS; unittest tools → 92 OK; unittest python → 25 OK; BAN_GIAO.md 757 dòng sinh ở bước 5/5)
Task 9: Ruling: BAN_GIAO.md đặt ở firmware/NILM_FW/BAN_GIAO.md, viết tiếng Việt UTF-8 (lấy nguyên khối đầu file) — spec "file sinh tự động chỉ chứa ASCII" hiểu là file CubeMX sinh (A1), vì BAN_GIAO chép chú thích tiếng Việt — mất: không
Task 9: Ruling: BAN_GIAO phản ánh lần build gần nhất (build cuối là Release, cũng là file flash.py nạp mặc định) — mất: build Debug sau đó sẽ ghi đè số kích thước
Task 9: Ruling: gen_handover có test riêng (tests/test_gen_handover.py, 5 ca, gồm ca _Static_assert không phải hàm — tìm ra khi chạy thật, RED→GREEN) — mất: không
Task 9: Ruling: flash.py mặc định nạp build/Release, tìm STM32_Programmer_CLI trong plugin cubeprogrammer của CubeIDE (biến NILM_PROGRAMMER để đổi); không chạy flash.py trong phiên này (cần người dùng yêu cầu + ST-Link) — mất: chưa thử với ST-Link thật
Task 9: Ruling: docs/04 mục 6 sửa ưu tiên cho khớp app_tasks.h (T_Super High, T_Measure AboveNormal, T_Comm Normal, T_Pzem BelowNormal); bản cũ ghi T_Super "Thấp", T_Comm "Trên trung bình" — code là nguồn đúng (Task 3) — mất: nếu nhóm muốn T_Super thấp nhất thì đổi 1 dòng app_tasks.h
Task 9: Ruling: docs/00 thêm mục B3.4 (giao thức UART) ngay sau B3.3, cập nhật bảng B3.3 và MeasFrame.seq — mất: không

## TRẠNG THÁI 12/12/2026 (ghi theo yêu cầu người dùng trước khi compact)

### Đã làm
- Spec: docs/superpowers/specs/2026-12-12-firmware-rules-design.md
- Plan: docs/superpowers/plans/2026-12-12-firmware-v1.md (9 task)
- Task 1 XONG: docs/04_QuyTac_Firmware.md (34 quy tắc + cấu trúc + bàn giao), CLAUDE.md (cây thư mục + công cụ),
  firmware/NILM_FW/tools/check_rules.py + tools/tests/test_check_rules.py (50 test).
- Memory: nilm-firmware-authorship.md.
- Font afiskon đã tải về scratchpad/afiskon_dl/ (commit 25bd2e93…, MIT) — CHƯA chép vào App/third_party (Task 6).

### Cập nhật sau Task 2 (12/12/2026)
- Task 2 XONG: project CubeMX trong firmware/NILM_FW (Core/, Drivers/, Middlewares/, cmake/), móc USER CODE ở
  main.c/freertos.c/FreeRTOSConfig.h, App/app.cmake, App/app/app_main.{h,c} (tối thiểu), tools/build.py,
  size_report.py, cubemx_regen.py, toolchain.py, usercode_baseline.json; test 81/81.
- Build: `py -3.11 -I firmware/NILM_FW/tools/build.py` → BUILD OK. Chưa nạp chip.
- backup/cubemx_20261212_024640/ là bản sao lưu từ lần chạy thử cubemx_regen (xóa được).
- docs/04 mục 1/7/8 và CLAUDE.md (dòng công cụ) đã cập nhật theo công cụ mới.
- TIẾP: Task 3 (common/ + host_test.py dùng MSYS2 gcc qua toolchain.find_host_gcc()).

### Việc tiếp theo (bản cũ, viết trước Task 2)
1. Task 2: viết firmware/NILM_FW/NILM_FW.ioc bằng tay → sinh thử ở scratchpad trước (cubemx_try/) → đọc MX_ADC1/ADC2/TIM3
   Init, NVIC, msp → sửa .ioc tới khi khớp → sinh vào firmware/NILM_FW (thư mục đã có tools/, CubeMX không được xóa nó —
   kiểm lại sau khi sinh) → thêm móc USER CODE (app_main_init / app_main_create_tasks / configASSERT / hook) →
   check_rules --baseline → app.cmake + build.py + size_report.py + cubemx_regen.py → build sạch.
   - Mẫu khóa .ioc: scratchpad/ioc_ref/ (osc.ioc dual ADC F103, bp_rtos.ioc FreeRTOS, ts100.ioc, explorer.ioc).
   - ProjectManager.MainLocation=Core/Src cho bố cục Core/; HeapSize=0x0; HardFault không sinh handler (trường 6 = false).
   - Thử xóa defaultTask; nếu CubeMX bắt giữ thì cho StartDefaultTask gọi 1 hàm App rồi thoát.
   - Debug dùng -Og -g3 (đặt trong app.cmake), không -O0.
2. Task 3 common/ + host test (MSYS2 gcc) → Task 4 dsp/ + dsp_ref.py khớp bit → Task 5 bsp/ → Task 6 devices/ + font →
   Task 7 services/ + app/ → Task 8 python/ → Task 9 BAN_GIAO + analyzer + docs/00 (B3.3, MeasFrame.seq).
3. Chưa nạp chip; chỉ nạp khi người dùng yêu cầu (đọc chip ID trước).

### Lỗi đã gặp — tránh lặp lại
- Báo nhầm "máy không có trình biên dịch C cho PC" vì chỉ kiểm PATH → luôn tìm cả C:\msys64, plugin CubeIDE,
  E:\PlatformIO\core\packages trước khi kết luận thiếu công cụ.
- Từng đề xuất skill Mindrally là "tốt nhất" trước khi đọc kỹ ví dụ (ví dụ định nghĩa trùng IRQ handler) → đọc ví dụ
  trước khi khuyên.
- CubeMX CLI trả về ngay (exit 0) khi javaw còn chạy → đợi bằng vòng lặp nền, đọc ~/.stm32cubemx/STM32CubeMX.log.
- gh search code: nhiều từ trong 1 chuỗi ngoặc kép → 0 kết quả; truyền từng từ riêng.
- Read không đọc được PDF (thiếu pdftoppm) → thử công cụ trực tiếp thay vì đọc tài liệu PDF.
- Script của superpowers (task-start/task-done/sdd-workspace) cần git → project không phải git → ghi ledger tay.
- Driver gốc afiskon dùng HAL_MAX_DELAY và bỏ kết quả HAL → không dùng driver, chỉ lấy font.
- (Task 2) Ghi log bằng đường dẫn tương đối `../../../x.log` khi cwd của Bash đã đổi → file lạc ra
  e:/TK-HTN/ (đã xóa). Luôn ghi log vào scratchpad bằng đường dẫn tuyệt đối.
- (Task 2) `py -3.11 -I script.py` KHÔNG thêm thư mục của script vào sys.path → script import module cùng
  thư mục phải tự `sys.path.insert(0, thư mục script)`. Test qua unittest không lộ lỗi này: phải chạy thật.
- (Task 2) CMake add_compile_options chỉ áp cho target tạo SAU lệnh → target chính (add_executable trước) cần
  target_compile_options riêng. Kiểm bằng compile_commands.json, đừng đoán.
- (Task 2) -fanalyzer GCC 14: vòng lặp vô hạn không có tác dụng phụ (kể cả volatile cục bộ) = lỗi CWE-835.
- (Task 2) CubeMX CLI in "OK" sau MỖI lệnh; lỗi Java có thể ra stderr → gộp stderr và kiểm cả kết quả sinh.
- (Task 2) docs/04 từng hướng dẫn "chạy --baseline sau khi sinh lại" → làm A1 hết tác dụng. Đã sửa; khi viết
  hướng dẫn quy trình phải nghĩ tới tác dụng phụ của lệnh lên chính cơ chế kiểm.

Final review: self-review (no subagent tool)
Final: fixed svc_comm rx_drain không báo sống khi PC gửi dồn dập (vòng while không thoát → T_Super reset HANG) — thêm alive_beat trong vòng; không có test RED vì svc_comm cần RTOS (không chạy trên PC); kiểm bằng build Debug/Release/--analyze sạch, suite host 43/43, tools 92/92, python 25/25. Còn phải kiểm trên mạch: `nilm_uart.py fuzz` rồi `fault` phải là NONE.
Final: fixed trả lời "stat" vượt 400 B làm mất CR LF (tối đa 447 ký tự) — fmt_line_end (cắt, đánh "~", luôn CR LF), test fmt_line_end_always_terminates RED→GREEN, suite host 43/43 (435 phép kiểm), tools 92/92, python 25/25
Final: Ruling: sửa rx_drain không có test chạy trước — svc_comm phụ thuộc CMSIS-RTOS, viết stub RTOS cho host là việc lớn hơn bản sửa 1 dòng — nếu sai: chip vẫn reset HANG khi bị gửi dồn dập, chỉ lộ ra khi chạy fuzz trên mạch
Final: Ruling: giữ OUT_CAP 400 B, không nâng lên 456 — "stat" thực tế ~300 ký tự, chỉ vượt khi gần như mọi bộ đếm 10 chữ số; nay có dấu "~" báo cắt — nếu sai: mất vài trường cuối (pz_*, st_*) của "stat", phải gọi lệnh khác để xem
Final: minor (deferred): "cal default" rồi "cal save" → sau khi khởi động lại, `cal` báo default=0 dù giá trị là mặc định
Final: minor (deferred): DMA vòng của UART PC (512 B) bị ghi đè khi T_Comm chậm không bị phát hiện; bsp_uart_pc_read không đếm tràn, dữ liệu mất lặng lẽ (CRC khung vẫn bắt được khung hỏng)
Final: Ruling: chép sổ này sang docs/superpowers/plans/2026-12-12-firmware-v1-ledger.md trước khi xóa workspace — project không có git nên không còn lịch sử commit làm bản ghi — mất: thêm 1 file tài liệu

## Sau khi nạp lên chip thật (12/12/2026)
Hardware: vòng A (Blue Pill rời) qua: 50 khung/s, replay 92/0 lệch, fuzz 12 kB không reset, test hang/assert/hard ghi đúng.
Hardware: Ruling: chiều OLED thành 2 hằng số UI_OLED_FLIP_X/Y trong app_config.h (test ssd1306_orientation_follows_config RED→GREEN), đặt cả hai = 0 (lộn 180° so với A1/C8 cũ) — người dùng chỉ nói "bị ngược", không nói kiểu nào; lộn đầu 180° hay gặp nhất — nếu sai: đổi 1 hằng số rồi nạp lại
Hardware: Ruling: ngăn xếp T_Measure 160 → 192 word — đo thật còn 184/640 B (28,75 %), dao động theo lúc ngắt cất 32 B lên ngăn xếp task — mất: 128 B RAM, RAM tĩnh 16112/16384 B (98,3 %)
Hardware: minor (deferred): bản ghi ASSERT có lr chỉ vào app_assert_fail, không chỉ chỗ gọi; tên file + dòng vẫn đúng

## Bù pha đo trên mạch thật (14/12/2026)
Hardware: bình đun thuần trở (R nguội 33,7 Ω, 6,3 A): mẫu thô cho ADC_V trễ ADC_I 3,73° (thiết kế dự đoán V sớm 3,3°). k cũ (Q15, chỉ trễ áp 0..1 mẫu) cho Q = −176 var, PF 0,992; dsp_ref.py trên mẫu thô ra −7,02°, khớp.
Hardware: Ruling: k đổi sang Q14 trong [0; 2) (ngoại suy kiểu EmonLib, k > 1 làm sớm áp), mặc định 27264 (k = 1,664, đo thật) — Q15 không biểu diễn được k > 1; giữ int16 để không đổi bản ghi 12 B — mất nếu sai: phải hiệu chuẩn lại k; test dsp_phase_interp_endpoints, dsp_phasecal_v_lags_3_7_deg (C + Python) RED→GREEN, host 45/468, vector 11 case 0 lệch
Hardware: Ruling: NV_TYPE_CALIB 1 → 2 để bản ghi k Q15 cũ bị từ chối (dùng mặc định, OLED báo CAL MAC DINH) thay vì bị đọc sai thành k Q14 — mất: sau khi nạp phải "cal set" + "cal save" lại
Hardware: Ruling: test chuỗi đo áp (dsp_no_current_and_channel_order, test_no_current) đặt k = 16384 (không dịch); test lệch pha chờ P = 1150 W × 1,0054 — ngoại suy tăng biên độ áp |k + (1−k)e^(−jω)| = 1,0054 ở k mặc định, kv hiệu chuẩn bù — mất: không
Hardware: minor (deferred): lệch pha SCT đổi theo dòng (−11,4° ở 0,2 A, −3,7° ở 6,3 A) nên một k chỉ đúng quanh vài A; Q của tải nhỏ còn sai. v2: bảng k theo I_rms nếu NILM cần ΔQ của tải nhỏ
