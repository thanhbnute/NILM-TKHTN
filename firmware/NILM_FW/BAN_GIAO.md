# BAN_GIAO — firmware NILM (sinh tự động, không sửa tay)

Sinh bởi `tools/gen_handover.py` từ khối đầu file `.h`, `app_tasks.h`, `app_config.h` và kết quả build.
Quy tắc và cách đọc: `docs/04_QuyTac_Firmware.md`.

## 1. Kích thước build gần nhất

```
size_report: Debug/NILM_FW.elf
  Flash:  61244 / 61440 B (99.7 %), kết thúc 0x0800EF3C (vùng lưu trữ từ 0x0800F000)
  RAM  :  19120 / 19456 B (98.3 %): .data 20, .bss 18068, ._user_heap_stack 1028
PASS
```

## 2. Bảng module

| Lớp | File | Mô tả | Gọi từ | Dùng chung |
|---|---|---|---|---|
| config | `app_config.h` | Hằng số cấu hình chung của firmware (lấy mẫu, chu kỳ task, địa chỉ flash, UART) | mọi lớp | chỉ đọc lúc biên dịch |
| config | `app_tasks.h` | Bảng task duy nhất: tên, hàm vào, ưu tiên, ngăn xếp (X-macro) | app_main.c (tạo task, cấp ngăn xếp tĩnh), app_supervisor.c và svc_* (mã task cho alive_beat) | chỉ đọc lúc biên dịch |
| common | `alive.h` | Nhịp "còn sống" của các task cho T_Super (mặt nạ bit, thao tác nguyên tử) | mọi task (alive_beat); app_supervisor (alive_take) | 1 biến uint32_t, chỉ truy cập qua __atomic_* (LDREX/STREX trên Cortex-M3), an toàn giữa task |
| common | `app_assert.h` | APP_ASSERT: kiểm điều kiện "không thể xảy ra", sai thì dừng có ghi lại vị trí | mọi lớp; app_main.c gọi app_assert_set_handler() lúc khởi động | 1 con trỏ hàm, chỉ ghi lúc khởi động (trước khi có task) |
| common | `app_err.h` | Mã lỗi chung app_err_t và các thuộc tính trình biên dịch dùng chung | mọi lớp | không có trạng thái |
| common | `civil.h` | Đổi giây tính từ 2000-01-01 00:00:00 giờ Việt Nam (UTC+7) ↔ năm tháng ngày giờ phút giây | svc_energy (sang ngày, sang tháng), svc_cli (lệnh time) | không có trạng thái; gọi được từ mọi task |
| common | `cli_args.h` | Tách dòng lệnh thành từ và đọc số nguyên thập phân có kiểm tràn (không dùng stdlib) | svc_cli (T_Comm) | không có trạng thái |
| common | `crc16.h` | CRC-16/MODBUS (đa thức 0xA001 đảo, giá trị đầu 0xFFFF) | proto (khung UART), nv_record (bản ghi flash), dev_pzem (Modbus-RTU) | không có trạng thái; gọi được từ mọi task |
| common | `fmt.h` | Ghi số và chuỗi vào bộ đệm có giới hạn, thay cho printf (không float, không cấp phát) | svc_cli (trả lời lệnh), svc_ui (chuỗi cho OLED) | không có trạng thái tĩnh; mỗi bên gọi giữ fmt_t của mình |
| common | `meas_frame.h` | MeasFrame: một khung đo 20 ms, giao diện chung giữa nguồn đo (ADC/PZEM) và phần còn lại | svc_meas, svc_pzem ghi; svc_ui, svc_comm, svc_storage đọc | truyền bằng bản sao (hàng đợi hoặc hàm đọc có khóa), không chia con trỏ giữa task |
| common | `nv_log.h` | Chọn ô trong trang flash nhật ký gồm n ô ghi tuần tự (chỉ tính toán, không đụng flash) | svc_storage (trang 63: kWh, tiền) | không có trạng thái; chỉ T_Storage dùng |
| common | `nv_record.h` | Bản ghi flash có kiểm tra: magic 0x4E56 u16 \| type u8 \| len u8 \| seq u32 \| payload (đệm chẵn) \| crc16 | svc_storage (hiệu chuẩn bản A/B ở trang 60/61, tập học NILM ở trang 62, nhật ký kWh NV_TYPE_KWH ở trang 63) | không có trạng thái tĩnh |
| common | `proto.h` | Khung nhị phân UART: A5 5A \| type \| len u16 LE \| seq u16 LE \| payload \| CRC16-MODBUS LE | svc_comm (T_Comm) gửi MEAS/CAPTURE/REPLAY_OUT, nhận REPLAY_IN | không có trạng thái tĩnh; mỗi bộ đọc là một proto_rx_t do bên gọi giữ |
| common | `ui_btn.h` | Nhận dạng thao tác 2 nút Học/Chọn: bấm nhanh, giữ 5 s, giữ 2 nút | svc_ui (T_UI), gọi mỗi UI_BTN_POLL_MS khi có nút đè, mỗi UI_PERIOD_MS khi không | hàm thuần, không RTOS/HAL/biến static; bên gọi giữ ui_btn_t và chỉ một task dùng nó |
| bsp | `bsp_adc.h` | ADC1 (áp, PA0) + ADC2 (dòng, PA1) dual regular simultaneous, TIM3 TRGO 3.200 Hz, DMA vòng 2 × 64 cặp | svc_meas (start, half, callback); svc_cli lệnh "reg" (bsp_adc_read_regs, OWNER_ANY) | callback chạy trong ngắt DMA1_Channel1 (mức 5); nửa đệm được đọc trong lúc DMA ghi nửa kia |
| bsp | `bsp_fault.h` | Nguyên nhân reset (RCC->CSR) và bản ghi lỗi nặng trong thanh ghi backup BKP DR1–DR10 | app_main (bsp_fault_init lúc khởi động, các móc lỗi của CubeMX/FreeRTOS), app_supervisor (task treo), HardFault_Handler, APP_ASSERT (qua app_assert_set_handler) | ghi BKP chỉ ngay trước reset; đọc 1 lần lúc khởi động |
| bsp | `bsp_flash.h` | Xóa/ghi/đọc flash nội, CHỈ trong vùng lưu trữ 0x0800F000–0x0800FFFF (4 trang cuối, 1 KB/trang) | svc_storage (chủ duy nhất, quy tắc D2) | một task; trong lúc xóa trang (~20 ms) CPU đứng chờ flash → ngắt bị trễ, có thể mất 1 khung đo |
| bsp | `bsp_i2c.h` | I2C1 (PB6 SCL, PB7 SDA, 400 kHz) chế độ hỏi vòng có thời hạn, cho OLED SSD1306 | dev_ssd1306 (chủ duy nhất, quy tắc D2) trong T_UI | chỉ T_UI dùng; không có ngắt I2C |
| bsp | `bsp_io.h` | 2 nút (Học PB12, Chọn PB13, kéo lên, ngắt EXTI cạnh xuống) và LED trạng thái PC13 (sáng mức thấp) | svc_ui (nút), app_supervisor (LED nhịp tim) | callback đặt 1 lần lúc khởi động; LED chỉ app_supervisor ghi |
| bsp | `bsp_rtc.h` | Đồng hồ thời gian thực RTC (LSE 32,768 kHz, giữ bằng pin VBAT), điều khiển thẳng bằng thanh ghi | app_main (bsp_rtc_init, trước RTOS); T_NILM qua svc_energy (poll, get, set mỗi 1 s) | sau khởi động chỉ T_NILM gọi poll/get/set (D2); state, state_name, error_count ai cũng đọc được |
| bsp | `bsp_sys.h` | Đồng hồ hệ thống: bộ đếm chu kỳ DWT (đo thời gian xử lý), ms từ lúc khởi động, reset mềm | mọi lớp trên (svc_meas đo thời gian DSP, svc_cli lệnh "stat"/"reset") | chỉ đọc thanh ghi; an toàn từ mọi task và ngắt |
| bsp | `bsp_uart.h` | USART1 (PC: PA9/PA10, DMA nhận vòng + DMA gửi) và USART3 (PZEM: PB10/PB11, ngắt, 9600) | svc_comm (cổng PC), svc_pzem (cổng PZEM), app_main (gửi chặn trước scheduler) | callback sự kiện chạy trong ngắt (USART1/DMA mức 6, USART3 mức 7) → chỉ báo cờ/semaphore |
| bsp | `bsp_wdg.h` | Watchdog độc lập IWDG (LSI, chia 32, nạp 2500 → 2,0 s danh định, 1,33 s xấu nhất ở LSI 60 kHz) | app_supervisor (T_Super, chỉ khi mọi task báo sống), app_main (trước scheduler) | chỉ T_Super gọi sau khi scheduler chạy (quy tắc D2) |
| dsp | `dsp_calib.h` | Hệ số hiệu chuẩn và đổi kết quả khung (LSB) sang MeasFrame (mV, mA, 0,1 W…) | svc_meas (mỗi khung), svc_calib (kiểm hệ số trước khi dùng/lưu) | không có trạng thái; dsp_calib_t do svc_calib giữ, lưu flash qua nv_record (12 B) |
| dsp | `dsp_frame.h` | Xử lý một khung 64 cặp mẫu: offset, bù pha, công suất, tần số, hài 3/5 trong một vòng lặp | svc_meas (T_Measure, mỗi 20 ms) và svc_meas replay (khung REPLAY_IN từ PC) | trạng thái giữa các khung nằm trong dsp_frame_state_t do bên gọi giữ (replay dùng bản riêng) |
| dsp | `dsp_freq.h` | Tần số lưới từ điểm cắt 0 đi lên của kênh áp (nội suy Q8, trung bình IIR) | dsp_frame | trạng thái nằm trong dsp_freq_t do bên gọi giữ |
| dsp | `dsp_goertzel.h` | Goertzel một bin (hài bậc 3, 5 của dòng) trên một khung, số nguyên | dsp_frame | trạng thái nằm trong dsp_goertzel_t do bên gọi giữ (khởi tạo lại mỗi khung) |
| dsp | `dsp_isqrt.h` | Căn bậc hai nguyên của số 64 bit (lấy phần nguyên, không dùng float) | dsp_power (RMS), dsp_frame (biên độ hài) | không có trạng thái |
| dsp | `dsp_offset.h` | Ước lượng mức một chiều (VMID) của một kênh ADC bằng IIR trên trung bình mỗi khung | dsp_frame (mỗi kênh một dsp_offset_t) | trạng thái nằm trong dsp_offset_t do bên gọi giữ |
| dsp | `dsp_power.h` | Cộng dồn ΣV², ΣI², ΣV·I, ΣV(trễ 90°)·I trên một khung và bù pha PHASECAL | dsp_frame | trạng thái nằm trong dsp_power_acc_t do bên gọi giữ |
| dsp | `dsp_vloss.h` | Phát hiện mất điện lưới nhanh (≤ 1 khung 20 ms) để ghi khẩn kWh | svc_meas (process_half, ngay sau dsp_calib_apply) | dsp_vloss_t do svc_meas giữ, chỉ T_Measure ghi; T_Storage đọc armed qua svc_meas_mains_ok (điện lưới ổn định thì mới xóa trang 63) |
| nilm | `nilm_core.h` | Ghép Detector với kNN: thiết bị đang chạy, mức nền, nguồn xung, học từ sự kiện bật kế tiếp | svc_nilm (T_NILM) và test; bản Python: Nilm trong python/nilm_ref.py (phần học chỉ có ở bản C) | nilm_core_t, nilm_knn_t, nilm_train_t do bên gọi giữ (svc_nilm giữ sau mutex) |
| nilm | `nilm_dec.h` | Decimator: 5 MeasFrame VALID liên tiếp → 1 mẫu 10 Hz (Q đã hiệu chỉnh theo tần số) | nilm_core (và test); bản Python: Decimator trong python/nilm_ref.py | trạng thái nằm trong nilm_dec_t do bên gọi giữ |
| nilm | `nilm_det.h` | Phát hiện sự kiện bật/tắt: so trung vị 1 s trước QUÁ_ĐỘ với trung vị 1 s khi đã ổn định | nilm_core (và test); bản Python: Detector trong python/nilm_ref.py (FSM docs/00 B3.2) | trạng thái nằm trong nilm_det_t do bên gọi giữ |
| nilm | `nilm_energy.h` | Cộng điện năng theo từng thiết bị đã học: chia P, sang ngày/tháng, gắn tập học, đóng gói 54 B | svc_energy (T_NILM, dưới mutex NILM) và test; bản Python: python/energy_ref.py (khớp từng bit) | nilm_energy_t do bên gọi giữ; hàm thuần, không biến tĩnh, không HAL/RTOS |
| nilm | `nilm_knn.h` | kNN (k = 3) trên z-score × 256 của (\|ΔP\|, \|ΔQ\|, \|Δh3\|), ngưỡng loại bỏ chung và theo lớp | nilm_core (và test); bản Python: Knn trong python/nilm_ref.py | nilm_knn_t do bên gọi giữ; phải fit lại mỗi khi tập học đổi (classify trả -1 nếu n lệch) |
| nilm | `nilm_tariff.h` | Tiền điện 5 bậc có VAT, chia tiền theo thiết bị, tỉ lệ phần nghìn | svc_energy (OLED, CLI) và test; bản Python: python/energy_ref.py (Tariff, cost_vnd, share_vnd, permille, tier) | biểu giá do bên gọi giữ (const nilm_tariff_t *); mô-đun không giữ trạng thái, không biến tĩnh |
| nilm | `nilm_train.h` | Tập học NILM: ≤ 64 mẫu (\|ΔP\|, \|ΔQ\|, \|Δh3\| kiểu u16) của ≤ 8 lớp có tên; ảnh 612 B để lưu flash | nilm_knn, nilm_core; svc_nilm (lệnh CLI, nạp/lưu trang flash 62) | struct do bên gọi giữ (svc_nilm giữ sau mutex) |
| devices | `dev_font11.h` | Bộ con 14 ký tự " -.0123456789W" của font 11x18 (chỉ dòng công suất P dùng font này) | dev_ssd1306 (vẽ chữ với DEV_FONT_11X18) | bảng hằng trong flash, không trạng thái; gọi được từ mọi task |
| devices | `dev_font7.h` | Bộ con 44 ký tự " 0-9 A C H K O U _ a-z" của font 7x10 (tên lớp [a-z0-9_], "Khac", "CHUA HOC") | dev_ssd1306 (vẽ chữ với DEV_FONT_7X10) | bảng hằng trong flash, không trạng thái; gọi được từ mọi task |
| devices | `dev_pzem.h` | Giao thức Modbus-RTU của PZEM-004T v3: tạo gói hỏi 10 thanh ghi, giải gói trả lời 25 B | svc_pzem (T_Pzem, mỗi PZEM_PERIOD_MS) | không có trạng thái |
| devices | `dev_ssd1306.h` | OLED SSD1306 128×64 qua I2C (địa chỉ 0x3C): bộ đệm khung 1 KB trong RAM, vẽ chữ, gửi cả khung | svc_ui (T_UI, mỗi UI_PERIOD_MS) | bộ đệm khung của riêng T_UI; không gọi từ task khác |
| services | `svc_calib.h` | Hằng số hiệu chuẩn đang dùng (bản trong RAM), nạp từ flash lúc khởi động | app_main_init (init, trước RTOS); T_Measure (get mỗi khung); T_Comm (get/set); T_Storage (get khi ghi) | s_cal (12 B) đọc/ghi trong vùng găng taskENTER_CRITICAL (sau khi RTOS chạy) |
| services | `svc_capture.h` | Chụp CAPTURE_FRAMES khung mẫu thô liền nhau vào RAM để gửi về PC (thay oscilloscope) | T_Comm (arm, ready, release); T_Measure (feed) | s_state đổi theo một chiều IDLE →(T_Comm) ARMED →(T_Measure) FULL →(T_Comm) IDLE, ghi bằng __atomic có thứ tự release/acquire; s_buf chỉ T_Measure ghi khi ARMED, chỉ T_Comm đọc khi FULL |
| services | `svc_cli.h` | Bảng lệnh văn bản qua UART PC: mỗi lệnh 1 dòng, trả lời 1 dòng "OK …" hoặc "ERR <mã> <tên>" | T_Comm (svc_comm); app_main (set_threads, trước khi RTOS chạy) | không giữ trạng thái riêng ngoài bảng thread (ghi 1 lần lúc khởi động); đọc số liệu các service |
| services | `svc_comm.h` | Vòng lặp T_Comm: truyền nhận UART với PC, tách khung nhị phân và dòng lệnh, gửi luồng đo | T_Comm (task); ngắt USART1/DMA (qua bsp_uart, chỉ đặt cờ); T_Measure (notify_stream); T_Comm khác: không có | q_stream (app_main tạo, T_Measure ghi, T_Comm đọc); s_stats từng trường 32 bit đọc không khóa; bộ đệm nhận/gửi chỉ T_Comm dùng |
| services | `svc_energy.h` | kWh tháng, hôm nay, từng thiết bị và tiền điện: giữ nilm_energy_t, giờ RTC, sang kỳ, gắn tập học | app_main_init (init, trước RTOS); T_NILM (*_locked, đang giữ mutex NILM); T_UI, T_Comm (sum, dev, set_time, reset_month); T_Storage (pack) | mọi trạng thái nằm sau mutex NILM (svc_nilm_lock), không có mutex riêng. Hàm *_locked chỉ gọi khi đang giữ khóa (không khóa lại); các hàm còn lại tự khóa có hạn chờ rồi mở. Chỉ T_NILM đụng RTC (D2) |
| services | `svc_meas.h` | Vòng lặp T_Measure: mỗi 20 ms xử lý 64 cặp mẫu ADC → MeasFrame; xử lý khung REPLAY_IN | T_Measure (task); ngắt DMA1_Channel1 (qua bsp_adc, chỉ đặt cờ); T_Comm (replay, set_stream); T_UI, T_Comm (latest, stats); T_Storage (mains_ok, trước khi xóa trang 63) | s_latest, s_latest_raw ghi/đọc trong taskENTER_CRITICAL; s_stats từng trường 32 bit đọc không khóa; s_vloss chỉ T_Measure ghi, T_Storage đọc cờ armed (1 byte) không khóa; trạng thái replay chỉ T_Comm dùng |
| services | `svc_nilm.h` | Nhận dạng thiết bị: vòng lặp T_NILM (Decimator → Nilm), tập học, vòng sự kiện, ảnh chụp cho OLED | app_main (bind, init trước RTOS); T_NILM (svc_nilm_task); T_Comm (lệnh CLI, pop_event); T_UI (view, status, class; learn khi học bằng nút, clear khi giữ 2 nút); T_Storage (lock/train_locked/unlock khi ghi tập học); svc_energy (lock/unlock trong sum/dev/set_time/reset_month/pack; train_locked lúc init) | tập học, kNN, trạng thái Nilm, vòng sự kiện, số đếm và trạng thái svc_energy nằm sau 1 mutex (kế thừa ưu tiên, app_main tạo tĩnh). Mọi hàm (trừ bind, init, task) khóa tối đa NILM_LOCK_MS rồi mở. T_NILM giữ khóa mỗi khung (step + svc_energy_*_locked) và mỗi lần hết hạn chờ khung (svc_energy_tick_locked) |
| services | `svc_pzem.h` | Vòng lặp T_Pzem: mỗi PZEM_PERIOD_MS hỏi PZEM-004T qua USART3, đổi ra MeasFrame (src PZEM) | T_Pzem (task); ngắt USART3 (qua bsp_uart, chỉ đặt cờ); T_Comm (enable, latest, stats); T_UI (latest) | s_latest + s_t_ms + s_ewh ghi/đọc trong taskENTER_CRITICAL; s_enabled, s_stats đọc không khóa |
| services | `svc_storage.h` | Lưu hiệu chuẩn (trang 60/61 A/B), tập học NILM (trang 62), nhật ký kWh (trang 63); T_Storage | app_main_init (load_calib qua svc_calib_init, load_nilm qua svc_nilm_init, load_kwh qua svc_energy_init, trước RTOS); T_Comm (request_save_calib, request_save_nilm); T_UI (request_save_nilm: xong LẤY MẪU, giữ 2 nút xóa tập học); T_NILM (request_save_kwh, qua svc_energy); T_Measure (request_urgent_kwh, khi mất điện); T_Storage (svc_storage_task) | q_storage (app_main tạo); s_seq, s_next_slot, s_stats.kwh_* chỉ T_Storage ghi sau khi RTOS chạy; s_stats đọc không khóa (từng trường ≤ 32 bit); bộ đệm 214 B dùng chung cho đọc/ghi tập học và kWh (trước RTOS: load_nilm, load_kwh; sau đó chỉ T_Storage). Ghi tập học giữ mutex NILM suốt lúc xóa + ghi (T_NILM bỏ vài khung); ghi kWh chỉ giữ mutex lúc đóng gói (≤ KWH_LOCK_MS) |
| services | `svc_ui.h` | Vòng lặp T_UI: đọc 2 nút, vẽ OLED, đổi trang, học và xóa bằng nút | T_UI (task); ngắt EXTI15_10 (qua bsp_io, chỉ đặt cờ); T_Comm (stats) | T_UI không chỉ đọc: ngoài các hàm đọc …_latest, …_stats, svc_nilm_view/class, svc_energy_sum/dev (khóa mutex NILM ≤ 50 ms) còn gọi các hàm ghi nêu ở Vào/Ra (mỗi hàm tự khóa mutex của service đó, T_UI không xóa flash: F3); nhịp thức mỗi UI_PERIOD_MS, còn nút đè thì mỗi UI_BTN_POLL_MS; s_stats từng trường 32 bit đọc không khóa |
| app | `app_main.h` | Điểm nối duy nhất giữa code CubeMX (Core/) và code nhóm (App/) | main.c (USER CODE 2, Error_Handler_Debug), freertos.c (RTOS_THREADS, StartDefaultTask, USER CODE 4/5), FreeRTOSConfig.h (configASSERT, USER CODE 1 — khai báo lại nguyên mẫu, xem ghi chú dưới) | không |
| app | `app_supervisor.h` | Vòng lặp T_Super: kiểm nhịp sống các task, nạp watchdog, nháy LED | T_Super (task, ưu tiên cao nhất trong các task App/) | alive (bit theo mã task, ghi nguyên tử); s_seen chỉ T_Super dùng |

## 3. Chi tiết từng module

### `App/config/app_config.h` — Hằng số cấu hình chung của firmware (lấy mẫu, chu kỳ task, địa chỉ flash, UART)

- **Lớp:** config (không phụ thuộc gì)
- **Vào/Ra:** không (chỉ #define)
- **Gọi từ:** mọi lớp
- **Dùng chung:** chỉ đọc lúc biên dịch
- **Lỗi:** static assert ở cuối file chặn cấu hình sai (ví dụ khung không đủ 1 chu kỳ 50 Hz)
- **Hằng số:** MEAS_*, TASK chu kỳ *_PERIOD_MS, NV_*, COMM_*, CLI_*, PZEM_*, NILM_*, KWH_*, TARIFF_*, RTC_*
- **Cách thử:** build.py (biên dịch); đổi một hằng số thì chạy lại host_test.py và build.py

### `App/config/app_tasks.h` — Bảng task duy nhất: tên, hàm vào, ưu tiên, ngăn xếp (X-macro)

- **Lớp:** config (không include gì; token osPriority… chỉ được bung trong app_main.c)
- **Vào/Ra:** không
- **Gọi từ:** app_main.c (tạo task, cấp ngăn xếp tĩnh), app_supervisor.c và svc_* (mã task cho alive_beat)
- **Dùng chung:** chỉ đọc lúc biên dịch
- **Lỗi:** ngăn xếp thiếu → vApplicationStackOverflowHook → ghi lỗi + reset; xem mức dùng bằng lệnh "stat"
- **Hằng số:** APP_TASK_LIST, app_task_id_t, APP_TASK_COUNT, APP_TASK_PRIO_TYPE
- **Cách thử:** lệnh "stat" in mức ngăn xếp còn trống của từng task sau khi chạy lâu

### `App/common/alive.h` — Nhịp "còn sống" của các task cho T_Super (mặt nạ bit, thao tác nguyên tử)

- **Lớp:** common
- **Vào/Ra:** mỗi task gọi alive_beat(mã của mình) trong vòng lặp; T_Super đọc và xóa mặt nạ
- **Gọi từ:** mọi task (alive_beat); app_supervisor (alive_take)
- **Dùng chung:** 1 biến uint32_t, chỉ truy cập qua __atomic_* (LDREX/STREX trên Cortex-M3), an toàn giữa task
- **Lỗi:** mã ≥ 32 → APP_ASSERT
- **Hằng số:** mã task là app_task_id_t trong config/app_tasks.h
- **Cách thử:** test_common.c (alive_mask); lệnh "test hang" (Task 7) làm 1 task ngừng báo → IWDG reset

Hàm public:

- `void alive_beat(uint8_t task_id);` — Đặt bit task_id (0..31) trong mặt nạ nhịp
- `uint32_t alive_take(void);` — Trả mặt nạ các task đã báo từ lần gọi trước, rồi xóa về 0 (một thao tác nguyên tử)

### `App/common/app_assert.h` — APP_ASSERT: kiểm điều kiện "không thể xảy ra", sai thì dừng có ghi lại vị trí

- **Lớp:** common
- **Vào/Ra:** file + dòng của assert hỏng → hàm xử lý do app_main đăng ký (ghi fault record, reset)
- **Gọi từ:** mọi lớp; app_main.c gọi app_assert_set_handler() lúc khởi động
- **Dùng chung:** 1 con trỏ hàm, chỉ ghi lúc khởi động (trước khi có task)
- **Lỗi:** chưa đăng ký hàm xử lý → tắt ngắt và đứng yên (IWDG sẽ reset)
- **Hằng số:** không
- **Cách thử:** lệnh "test assert" (Task 7) → sau reset, lệnh "fault" in file:dòng

Hàm public:

- `void app_assert_set_handler(app_assert_handler_t h);` — Đăng ký hàm xử lý khi assert hỏng (gọi 1 lần lúc khởi động). Hàm xử lý không nên trả về.
- `APP_NORETURN void app_assert_fail(const char *file, uint32_t line);` — Gọi hàm xử lý đã đăng ký rồi đứng yên; không bao giờ trả về

### `App/common/app_err.h` — Mã lỗi chung app_err_t và các thuộc tính trình biên dịch dùng chung

- **Lớp:** common
- **Vào/Ra:** mã lỗi → tên ngắn (in ra UART: "ERR <mã> <tên>")
- **Gọi từ:** mọi lớp
- **Dùng chung:** không có trạng thái
- **Lỗi:** mã lạ → "?"
- **Hằng số:** APP_OK, APP_ERR_*; APP_MUST_CHECK, APP_NORETURN, APP_UNUSED, APP_NOINLINE
- **Cách thử:** tests/host/test_common.c (app_err_names)

Hàm public:

- `const char *app_err_str(app_err_t e);` — Tên ngắn không dấu của mã lỗi, ví dụ "CRC"; mã ngoài bảng trả "?"

### `App/common/civil.h` — Đổi giây tính từ 2000-01-01 00:00:00 giờ Việt Nam (UTC+7) ↔ năm tháng ngày giờ phút giây

- **Lớp:** common
- **Vào/Ra:** u32 giây ↔ civil_t; chuỗi "YYYY-MM-DD" và "HH:MM:SS" → giây; civil_t → "YYYY-MM-DD HH:MM:SS"
- **Gọi từ:** svc_energy (sang ngày, sang tháng), svc_cli (lệnh time)
- **Dùng chung:** không có trạng thái; gọi được từ mọi task
- **Lỗi:** civil_to_sec và civil_parse trả APP_ERR_PARAM khi năm ngoài 2000–2099 hoặc ngày giờ sai
- **Hằng số:** CIVIL_STR_LEN
- **Cách thử:** test_civil.c (civil_vec khớp python/energy_ref.py, civil_parse_*, civil_format_pads)

Hàm public:

- `void civil_from_sec(uint32_t sec, civil_t *c);` — Mọi giá trị u32 đều đổi được (tới năm 2136); không có lịch năm nhuận nào bị bỏ sót
- `APP_MUST_CHECK app_err_t civil_to_sec(const civil_t *c, uint32_t *sec);` — APP_ERR_PARAM: năm ngoài 2000–2099, tháng/ngày/giờ/phút/giây sai (kể cả 29/2 năm không nhuận)
- `APP_MUST_CHECK app_err_t civil_parse(const char *date, const char *time, uint32_t *sec);` — date đúng 10 ký tự "YYYY-MM-DD", time đúng 8 ký tự "HH:MM:SS"; sai khuôn dạng thì APP_ERR_PARAM, rồi gọi civil_to_sec
- `void civil_format(const civil_t *c, char out[CIVIL_STR_LEN]);` — Ghi "YYYY-MM-DD HH:MM:SS" kèm '\0' (đủ CIVIL_STR_LEN byte)
- `uint16_t civil_yymm(const civil_t *c);` — Số kỳ tháng: (y − 2000)·100 + mo, ví dụ 2026-12 → 2612

### `App/common/cli_args.h` — Tách dòng lệnh thành từ và đọc số nguyên thập phân có kiểm tràn (không dùng stdlib)

- **Lớp:** common
- **Vào/Ra:** vào chuỗi ASCII kết thúc '\0'; ra con trỏ tới từng từ (sửa dòng tại chỗ) hoặc số
- **Gọi từ:** svc_cli (T_Comm)
- **Dùng chung:** không có trạng thái
- **Lỗi:** quá số từ → 255; số sai cú pháp hoặc tràn → false, không ghi kết quả
- **Hằng số:** CLI_ARGS_TOO_MANY
- **Cách thử:** test_cli_args.c; trên mạch: nilm_uart.py fuzz gửi dòng rác

Hàm public:

- `uint8_t cli_args_split(char *line, char **argv, uint8_t max);` — Tách line theo dấu cách (thay dấu cách bằng '\0'); trả số từ, hoặc CLI_ARGS_TOO_MANY nếu > max
- `bool cli_args_u32(const char *s, uint32_t *v);` — Đọc số không dấu thập phân (chỉ chữ số); false nếu rỗng, có ký tự lạ hoặc > UINT32_MAX
- `bool cli_args_i32(const char *s, int32_t *v);` — Đọc số có dấu thập phân (cho phép + hoặc - đứng đầu); false nếu sai cú pháp hoặc ngoài dải int32

### `App/common/crc16.h` — CRC-16/MODBUS (đa thức 0xA001 đảo, giá trị đầu 0xFFFF)

- **Lớp:** common
- **Vào/Ra:** dãy byte → CRC 16 bit (gửi đi byte thấp trước)
- **Gọi từ:** proto (khung UART), nv_record (bản ghi flash), dev_pzem (Modbus-RTU)
- **Dùng chung:** không có trạng thái; gọi được từ mọi task
- **Lỗi:** không
- **Hằng số:** CRC16_INIT
- **Cách thử:** test_common.c: "123456789" → 0x4B37

Hàm public:

- `uint16_t crc16_modbus(const uint8_t *d, uint16_t n);` — CRC của n byte, bắt đầu từ CRC16_INIT
- `uint16_t crc16_modbus_update(uint16_t crc, const uint8_t *d, uint16_t n);` — Cộng tiếp n byte vào CRC đang tính (dùng khi dữ liệu nằm ở nhiều chỗ)

### `App/common/fmt.h` — Ghi số và chuỗi vào bộ đệm có giới hạn, thay cho printf (không float, không cấp phát)

- **Lớp:** common
- **Vào/Ra:** số nguyên / fixed-point → ký tự ASCII, luôn kết thúc bằng '\0'
- **Gọi từ:** svc_cli (trả lời lệnh), svc_ui (chuỗi cho OLED)
- **Dùng chung:** không có trạng thái tĩnh; mỗi bên gọi giữ fmt_t của mình
- **Lỗi:** hết chỗ → cắt bớt, đặt overflow = true (không bao giờ ghi quá cap)
- **Hằng số:** không
- **Cách thử:** test_common.c (fmt_fix_values, fmt_overflow_truncates, fmt_ints_hex_width, fmt_line_end_always_terminates, fmt_u32_grp_inserts_dots in test_civil.c)

Hàm public:

- `void fmt_init(fmt_t *f, char *buf, uint16_t cap);` — Gắn bộ đệm buf (cap byte, cap ≥ 1) và xóa về chuỗi rỗng
- `void fmt_str(fmt_t *f, const char *s);` — Nối chuỗi kết thúc bằng '\0'
- `void fmt_char(fmt_t *f, char c);` — Nối 1 ký tự
- `void fmt_u32(fmt_t *f, uint32_t v);` — Nối số không dấu hệ 10
- `void fmt_i32(fmt_t *f, int32_t v);` — Nối số có dấu hệ 10
- `void fmt_u32_grp(fmt_t *f, uint32_t v, char sep);` — Nối số không dấu có ký tự phân cách hàng nghìn, ví dụ (98500, '.') → "98.500"
- `void fmt_fix(fmt_t *f, int32_t v, uint8_t dec);` — Nối v / 10^dec với đúng dec chữ số lẻ, ví dụ (-1234, 2) → "-12.34", (5, 3) → "0.005"; dec ≤ 9
- `void fmt_fix_w(fmt_t *f, int32_t v, uint8_t dec, uint8_t width);` — Như fmt_fix nhưng căn phải trong width ký tự (đệm khoảng trắng bên trái; dài hơn thì không cắt)
- `void fmt_hex32(fmt_t *f, uint32_t v, uint8_t digits);` — Nối v dạng hex chữ hoa, đúng digits chữ số (1..8), không có "0x"
- `void fmt_line_end(fmt_t *f);` — Kết thúc dòng bằng CR LF, luôn có dù bộ đệm đầy: không đủ chỗ thì cắt bớt cuối, thay bằng '~' rồi CR LF và đặt overflow = true. Cần cap ≥ 4; nhỏ hơn thì chỉ đặt overflow.

### `App/common/meas_frame.h` — MeasFrame: một khung đo 20 ms, giao diện chung giữa nguồn đo (ADC/PZEM) và phần còn lại

- **Lớp:** common
- **Vào/Ra:** không có hàm; cấu trúc 32 B, gửi nguyên vẹn qua UART (khung MEAS, little-endian)
- **Gọi từ:** svc_meas, svc_pzem ghi; svc_ui, svc_comm, svc_storage đọc
- **Dùng chung:** truyền bằng bản sao (hàng đợi hoặc hàm đọc có khóa), không chia con trỏ giữa task
- **Lỗi:** flags (VALID, CLIPPED, VLOSS, STALE) cho biết khung dùng được tới đâu
- **Hằng số:** MEAS_FRAME_VERSION, MEAS_SRC_*, MEAS_FLAG_*
- **Cách thử:** test_common.c (meas_frame_layout); python/nilm_proto.py giải cùng bố cục

### `App/common/nv_log.h` — Chọn ô trong trang flash nhật ký gồm n ô ghi tuần tự (chỉ tính toán, không đụng flash)

- **Lớp:** common
- **Vào/Ra:** trạng thái và seq của n ô → ô mới nhất (best), ô trắng kế tiếp (next); kế hoạch ghi/xóa; có phải ghi bù
- **Gọi từ:** svc_storage (trang 63: kWh, tiền)
- **Dùng chung:** không có trạng thái; chỉ T_Storage dùng
- **Lỗi:** nv_log_plan trả APP_ERR_FULL khi ghi khẩn mà trang đã hết ô (khẩn không được xóa); APP_ERR_BUSY khi ghi thường phải xóa trang mà điện lưới chưa ổn định (hoãn, không phải lỗi)
- **Hằng số:** NV_LOG_BLANK, NV_LOG_BAD, NV_LOG_OK
- **Cách thử:** test_civil.c (nv_log_scan_*, nv_log_plan_*, nv_log_redo_*, nv_log_reclaim_*, nv_log_forced_*); rút phích thật khi chạy trên mạch

Hàm public:

- `void nv_log_scan(const uint8_t *st, const uint32_t *seq, uint8_t n, uint8_t *best, uint8_t *next);` — st[k] ∈ {NV_LOG_*}, seq[k] chỉ có nghĩa khi st[k] == NV_LOG_OK. best = ô OK có seq lớn nhất (seq bằng nhau lấy ô đứng sau); không có ô OK thì n. next = ô ngay sau ô không BLANK cuối cùng (ô hỏng cũng tính là đã dùng, không ghi đè); cả trang BLANK thì 0.
- `APP_MUST_CHECK app_err_t nv_log_plan(uint8_t next, uint8_t n, bool urgent, bool mains_ok, bool *erase, uint8_t *slot);` — Kế hoạch ghi một bản ghi. Khẩn: next < n thì ghi ô next, không xóa; ngược lại APP_ERR_FULL (không xét mains_ok). Thường: next ≥ n − 1 thì xóa trang rồi ghi ô 0 (chừa ô cuối cho ghi khẩn), nhưng chỉ khi mains_ok (điện lưới ổn định); chưa ổn định thì APP_ERR_BUSY, không xóa (bên gọi thử lại sau). Ngược lại ghi ô next.
- `bool nv_log_redo(uint8_t next, uint8_t n, bool pending);` — true nếu T_Storage phải ghi bắt buộc ở vòng này: còn yêu cầu ghi bắt buộc chưa xong (pending: hoãn hoặc hỏng), hoặc ô cuối đã dùng (next ≥ n, vd. sau ghi khẩn vào ô cuối, xóa hỏng) nên phải xóa trang để có lại ô cho ghi khẩn.

### `App/common/nv_record.h` — Bản ghi flash có kiểm tra: magic 0x4E56 u16 | type u8 | len u8 | seq u32 | payload (đệm chẵn) | crc16

- **Lớp:** common
- **Vào/Ra:** payload ↔ bản ghi nhị phân little-endian; CRC16-MODBUS tính từ magic tới hết phần đệm
- **Gọi từ:** svc_storage (hiệu chuẩn bản A/B ở trang 60/61, tập học NILM ở trang 62, nhật ký kWh NV_TYPE_KWH ở trang 63)
- **Dùng chung:** không có trạng thái tĩnh
- **Lỗi:** toàn 0xFF → APP_ERR_EMPTY; sai magic hoặc CRC → APP_ERR_CRC; sai kiểu, sai độ dài, chỗ chứa thiếu → APP_ERR_PARAM
- **Hằng số:** NV_RECORD_MAGIC, NV_RECORD_HDR_LEN, NV_TYPE_*
- **Cách thử:** test_common.c (nv_record_roundtrip, nv_record_errors); lệnh "cal" rồi reset, lệnh "cal" in lại

Hàm public:

- `uint16_t nv_record_size(uint8_t len);` — Tổng số byte của bản ghi có payload len byte (luôn chẵn, để ghi flash theo nửa word)
- `APP_MUST_CHECK app_err_t nv_record_pack(uint8_t *out, uint16_t cap, uint8_t type, uint32_t seq, const void *payload, uint8_t len);` — Đóng gói payload vào out (cap byte). APP_ERR_PARAM nếu cap < nv_record_size(len).
- `APP_MUST_CHECK app_err_t nv_record_unpack(const uint8_t *in, uint16_t avail, uint8_t type, void *payload, uint8_t len, uint32_t *seq);` — Mở bản ghi ở in (avail byte đọc được), kiểm tra rồi chép payload (len byte) và *seq. Kết quả xem phần "Lỗi" ở đầu file; chỉ ghi payload/seq khi trả APP_OK.

### `App/common/proto.h` — Khung nhị phân UART: A5 5A | type | len u16 LE | seq u16 LE | payload | CRC16-MODBUS LE

- **Lớp:** common
- **Vào/Ra:** đóng khung (header 7 B + CRC); bộ đọc nhận từng byte → khung hoàn chỉnh trong proto_rx_t
- **Gọi từ:** svc_comm (T_Comm) gửi MEAS/CAPTURE/REPLAY_OUT, nhận REPLAY_IN
- **Dùng chung:** không có trạng thái tĩnh; mỗi bộ đọc là một proto_rx_t do bên gọi giữ
- **Lỗi:** len > 256 → PROTO_RX_ERR_LEN; sai CRC → PROTO_RX_ERR_CRC; cả hai tự quay về tìm A5; khung dở dang: bên gọi gọi proto_rx_reset() khi quá COMM_RX_TIMEOUT_MS
- **Hằng số:** PROTO_HDR_LEN, PROTO_CRC_LEN, PROTO_MAX_PAYLOAD, PROTO_T_*, PROTO_REPLAY_OUT_LEN, PROTO_NILM_*
- **Cách thử:** test_common.c (proto_*); python/nilm_proto.py dùng cùng định dạng, tools gửi rác: nilm_uart.py fuzz

Hàm public:

- `void proto_make_header(uint8_t hdr[PROTO_HDR_LEN], uint8_t type, uint16_t len, uint16_t seq);` — Ghi header 7 B vào hdr
- `uint16_t proto_crc(const uint8_t hdr[PROTO_HDR_LEN], const uint8_t *p, uint16_t len);` — CRC của khung: tính trên hdr[2..6] rồi len byte payload p (p có thể NULL nếu len = 0)
- `void proto_rx_reset(proto_rx_t *rx);` — Đưa bộ đọc về trạng thái tìm A5 (bỏ khung dở dang)
- `proto_rx_result_t proto_rx_push(proto_rx_t *rx, uint8_t b);` — Nhận 1 byte; xem proto_rx_result_t. Sau PROTO_RX_FRAME, dữ liệu khung giữ nguyên tới byte kế tiếp.
- `uint8_t *proto_put_le(uint8_t *p, uint64_t v, uint8_t n);` — Ghi n byte thấp của v vào p theo little-endian (n ≤ 8); trả con trỏ ngay sau byte cuối
- `bool proto_rx_active(const proto_rx_t *rx);` — true nếu đang giữa một khung (dùng để quyết định có cần proto_rx_reset khi quá hạn)

### `App/common/ui_btn.h` — Nhận dạng thao tác 2 nút Học/Chọn: bấm nhanh, giữ 5 s, giữ 2 nút

- **Lớp:** common
- **Vào/Ra:** mức 2 nút + cạnh xuống (EXTI) từ lần gọi trước + mốc ms → hành động (ui_btn_act_t); đếm ngược đang hiện (ui_hold_t, số giây còn lại). Cạnh xuống ở nút đang coi là đè = đã nhả rồi đè lại: bấm nhanh liên tục không bao giờ cộng dồn thành giữ
- **Gọi từ:** svc_ui (T_UI), gọi mỗi UI_BTN_POLL_MS khi có nút đè, mỗi UI_PERIOD_MS khi không
- **Dùng chung:** hàm thuần, không RTOS/HAL/biến static; bên gọi giữ ui_btn_t và chỉ một task dùng nó
- **Lỗi:** không có (không trả lỗi)
- **Hằng số:** UI_BTN_DEBOUNCE_MS, UI_BTN_EDGE_MS, UI_BTN_HOLD_START_MS, UI_BTN_HOLD_MS, UI_BTN_POLL_MS
- **Cách thử:** test_ui_btn.c (bấm nhanh, giữ 5 s, 2 nút, khởi động kẹt nút, chống dội; mô phỏng vòng T_UI bấm 7 Hz và 4–5 Hz: đếm đủ, không bao giờ đếm ngược hay xóa)

Hàm public:

- `void ui_btn_init(ui_btn_t *b);` — Trạng thái "chờ nhả hết": mọi nút bị bỏ qua cho tới khi thấy cả 2 nút cùng nhả (khởi động lúc nút kẹt thì không bao giờ xóa)
- `ui_btn_act_t ui_btn_step(ui_btn_t *b, bool learn_down, bool select_down, uint8_t edges, uint32_t now_ms);` — Gọi theo nhịp; down = nút đang đè; edges = các bit UI_BTN_EDGE_* của cạnh xuống từ lần gọi trước (0 nếu không biết). Trả hành động xảy ra ở lần gọi này (thường NONE). Mốc now_ms 32 bit được phép tràn (trừ không dấu)
- `ui_hold_t ui_btn_hold(const ui_btn_t *b, uint32_t now_ms, uint8_t *left_s);` — Đếm ngược đang hiện ở mốc now_ms. left_s PHẢI khác NULL; chỉ được ghi khi kết quả khác UI_HOLD_NONE. left_s = (UI_BTN_HOLD_MS − đã giữ + 999) / 1000, tức 1…4 khi Chọn một mình, 1…5 khi 2 nút

### `App/bsp/bsp_adc.h` — ADC1 (áp, PA0) + ADC2 (dòng, PA1) dual regular simultaneous, TIM3 TRGO 3.200 Hz, DMA vòng 2 × 64 cặp

- **Lớp:** bsp
- **Vào/Ra:** bộ đệm DMA 32 bit/cặp: bit 15:0 = ADC1 = áp, bit 31:16 = ADC2 = dòng; báo nửa đệm đầy mỗi 20 ms
- **Gọi từ:** svc_meas (start, half, callback); svc_cli lệnh "reg" (bsp_adc_read_regs, OWNER_ANY)
- **Dùng chung:** callback chạy trong ngắt DMA1_Channel1 (mức 5); nửa đệm được đọc trong lúc DMA ghi nửa kia
- **Lỗi:** lỗi ADC/DMA → đếm bsp_adc_error_count(); HAL trả lỗi lúc khởi động → APP_ERR_HAL
- **Hằng số:** BSP_ADC_PAIRS_PER_HALF (= MEAS_N_PER_FRAME)
- **Cách thử:** lệnh "reg" (thanh ghi ADC/DMA/TIM3), "raw" (min/max từng kênh), "stat" (số ngắt, lỗi)

Hàm public:

- `APP_MUST_CHECK app_err_t bsp_adc_calibrate(void);` — Hiệu chuẩn nội ADC1 và ADC2 (gọi trước bsp_adc_start, khi ADC chưa chuyển đổi)
- `APP_MUST_CHECK app_err_t bsp_adc_start(bsp_adc_cb_t cb);` — Bắt đầu lấy mẫu: ADC2 → ADC1 multimode DMA → TIM3; cb chạy trong ngắt DMA mỗi nửa đệm
- `const uint32_t *bsp_adc_half(uint8_t half);` — Con trỏ tới nửa đệm (0/1), BSP_ADC_PAIRS_PER_HALF từ
- `uint32_t bsp_adc_isr_count(void);` — Số ngắt nửa/đầy đệm đã nhận
- `uint32_t bsp_adc_error_count(void);` — Số lỗi ADC/DMA
- `void bsp_adc_read_regs(bsp_adc_regs_t *r);` — Chép các thanh ghi ADC1/ADC2/DMA1 kênh 1/TIM3 để kiểm cấu hình

### `App/bsp/bsp_fault.h` — Nguyên nhân reset (RCC->CSR) và bản ghi lỗi nặng trong thanh ghi backup BKP DR1–DR10

- **Lớp:** bsp
- **Vào/Ra:** lỗi nặng (HardFault, assert, tràn ngăn xếp, hết heap, lỗi CubeMX, configASSERT, task treo) → ghi BKP (còn qua reset nhờ pin CR2032 ở VBAT) → reset; lần khởi động sau đọc lại
- **Gọi từ:** app_main (bsp_fault_init lúc khởi động, các móc lỗi của CubeMX/FreeRTOS), app_supervisor (task treo), HardFault_Handler, APP_ASSERT (qua app_assert_set_handler)
- **Dùng chung:** ghi BKP chỉ ngay trước reset; đọc 1 lần lúc khởi động
- **Lỗi:** không (đây là đường xử lý lỗi cuối cùng)
- **Hằng số:** BSP_RESET_*, BSP_FAULT_*, BSP_FAULT_NAME_LEN
- **Cách thử:** lệnh "test assert" / "test hard" / "test hang" → sau reset, lệnh "fault" in nguyên nhân, PC, tên, dòng

Hàm public:

- `void bsp_fault_init(void);` — Đọc nguyên nhân reset và bản ghi lỗi (rồi xóa trong BKP), đăng ký hàm xử lý APP_ASSERT. Gọi sớm nhất có thể.
- `uint8_t bsp_fault_reset_cause(void);` — Nguyên nhân reset lần này (BSP_RESET_*)
- `const char *bsp_fault_reset_name(uint8_t cause);` — Tên ngắn không dấu của nguyên nhân reset, ví dụ "IWDG"
- `const char *bsp_fault_cause_name(uint8_t cause);` — Tên ngắn của loại lỗi, ví dụ "ASSERT"
- `bool bsp_fault_last(bsp_fault_rec_t *rec);` — true và chép bản ghi nếu lần chạy trước kết thúc bằng lỗi nặng
- `APP_NORETURN void bsp_fault_record_and_reset(uint8_t cause, uint32_t pc, uint32_t lr, const char *name, uint32_t line);` — Ghi bản ghi lỗi vào BKP rồi reset mềm
- `APP_NORETURN void bsp_fault_on_stack_overflow(const char *task_name);` — Móc vApplicationStackOverflowHook
- `APP_NORETURN void bsp_fault_on_malloc_failed(void);` — Móc vApplicationMallocFailedHook
- `APP_NORETURN void bsp_fault_on_cube_error(void);` — Móc Error_Handler của CubeMX
- `APP_NORETURN void bsp_fault_on_rtos_assert(const char *file, uint32_t line);` — Móc configASSERT
- `APP_NORETURN void bsp_fault_hard_c(const uint32_t *frame);` — Phần C của HardFault_Handler: frame = khung ngăn xếp tự động (r0–r3, r12, lr, pc, xpsr). Chỉ gọi từ handler.
- `void HardFault_Handler(void);` — Vector HardFault (naked: chọn MSP/PSP rồi nhảy sang bsp_fault_hard_c)

### `App/bsp/bsp_flash.h` — Xóa/ghi/đọc flash nội, CHỈ trong vùng lưu trữ 0x0800F000–0x0800FFFF (4 trang cuối, 1 KB/trang)

- **Lớp:** bsp
- **Vào/Ra:** địa chỉ tuyệt đối trong vùng NV; ghi theo nửa word (n chẵn, địa chỉ chẵn), đọc lại kiểm tra
- **Gọi từ:** svc_storage (chủ duy nhất, quy tắc D2)
- **Dùng chung:** một task; trong lúc xóa trang (~20 ms) CPU đứng chờ flash → ngắt bị trễ, có thể mất 1 khung đo
- **Lỗi:** ngoài vùng / không thẳng hàng → APP_ERR_RANGE / APP_ERR_PARAM; HAL lỗi → APP_ERR_HAL; đọc lại khác dữ liệu ghi → APP_ERR_CRC
- **Hằng số:** NV_AREA_START_ADDR, NV_AREA_END_ADDR, NV_PAGE_SIZE (app_config.h)
- **Cách thử:** lệnh "cal save" rồi reset, "cal" in lại hệ số; lệnh "test flash" thử ghi ngoài vùng → RANGE

Hàm public:

- `APP_MUST_CHECK app_err_t bsp_flash_erase_page(uint32_t addr);` — Xóa trang 1 KB bắt đầu ở addr (phải là đầu trang trong vùng NV)
- `APP_MUST_CHECK app_err_t bsp_flash_write(uint32_t addr, const uint8_t *src, uint16_t n);` — Ghi n byte (n chẵn, addr chẵn) vào vùng đã xóa, rồi đọc lại so sánh
- `APP_MUST_CHECK app_err_t bsp_flash_read(uint32_t addr, uint8_t *dst, uint16_t n);` — Đọc n byte từ vùng NV

### `App/bsp/bsp_i2c.h` — I2C1 (PB6 SCL, PB7 SDA, 400 kHz) chế độ hỏi vòng có thời hạn, cho OLED SSD1306

- **Lớp:** bsp
- **Vào/Ra:** ghi khối vào thanh ghi (byte điều khiển) của thiết bị 7 bit; dò thiết bị
- **Gọi từ:** dev_ssd1306 (chủ duy nhất, quy tắc D2) trong T_UI
- **Dùng chung:** chỉ T_UI dùng; không có ngắt I2C
- **Lỗi:** không ACK → APP_ERR_NODEV; quá hạn → APP_ERR_TIMEOUT (bên gọi nên gọi bsp_i2c_recover); đếm lỗi
- **Hằng số:** không
- **Cách thử:** rút dây OLED khi đang chạy → đếm lỗi tăng, cắm lại → màn hình tự lên (lệnh "stat")

Hàm public:

- `APP_MUST_CHECK app_err_t bsp_i2c_mem_write(uint8_t addr7, uint8_t reg, const uint8_t *d, uint16_t n, uint32_t timeout_ms);` — Ghi n byte d vào thanh ghi reg của thiết bị addr7, chờ tối đa timeout_ms
- `APP_MUST_CHECK app_err_t bsp_i2c_probe(uint8_t addr7, uint32_t timeout_ms);` — APP_OK nếu thiết bị addr7 trả ACK
- `APP_MUST_CHECK app_err_t bsp_i2c_recover(void);` — Gỡ kẹt bus (ES096 §2.13.7 và slave giữ SDA): 9 xung SCL, STOP, reset ngoại vi, khởi tạo lại
- `uint32_t bsp_i2c_error_count(void);` — Số lỗi I2C từ lúc khởi động

### `App/bsp/bsp_io.h` — 2 nút (Học PB12, Chọn PB13, kéo lên, ngắt EXTI cạnh xuống) và LED trạng thái PC13 (sáng mức thấp)

- **Lớp:** bsp
- **Vào/Ra:** ngắt nút → callback (trong ISR); LED bật/tắt
- **Gọi từ:** svc_ui (nút), app_supervisor (LED nhịp tim)
- **Dùng chung:** callback đặt 1 lần lúc khởi động; LED chỉ app_supervisor ghi
- **Lỗi:** không (chống dội phím làm ở svc_ui bằng thời gian)
- **Hằng số:** BSP_BTN_LEARN, BSP_BTN_SELECT
- **Cách thử:** nhấn nút → trang OLED đổi; LED nháy 1 Hz khi mọi task còn sống

Hàm public:

- `void bsp_io_set_btn_callback(bsp_io_btn_cb_t cb);` — Đặt hàm gọi khi có cạnh xuống của nút (chạy trong ngắt EXTI, mức ưu tiên 8)
- `bool bsp_io_btn_down(uint8_t btn);` — true nếu nút đang được nhấn
- `void bsp_io_led(bool on);` — Bật/tắt LED trạng thái
- `void bsp_io_led_toggle(void);` — Đảo LED trạng thái

### `App/bsp/bsp_rtc.h` — Đồng hồ thời gian thực RTC (LSE 32,768 kHz, giữ bằng pin VBAT), điều khiển thẳng bằng thanh ghi

- **Lớp:** bsp
- **Vào/Ra:** RCC->BDCR, RTC->CRL/PRL/CNT (RM0008 mục 7.3.9 và 18) ↔ số giây u32 tính từ 2000-01-01 00:00:00 giờ VN
- **Gọi từ:** app_main (bsp_rtc_init, trước RTOS); T_NILM qua svc_energy (poll, get, set mỗi 1 s)
- **Dùng chung:** sau khởi động chỉ T_NILM gọi poll/get/set (D2); state, state_name, error_count ai cũng đọc được
- **Lỗi:** LSE không lên trong RTC_LSE_TIMEOUT_MS, hoặc chờ RSF/RTOFF quá RTC_SPIN_MAX lần → đếm (bsp_rtc_error_count)
- **Hằng số:** RTC_LSE_TIMEOUT_MS, RTC_SPIN_MAX (app_config.h); BSP_RTC_PRL
- **Cách thử:** chỉ thử trên mạch (Task 11): lệnh "time" đặt/đọc giờ, "stat" xem rtc_err; rút nguồn (có pin) rồi cắm lại, giờ vẫn chạy. Lần bật đầu (LSE chưa chạy) rtc=START tới RTC_LSE_TIMEOUT_MS (30 s): đợi hết rồi mới kết luận về thạch anh LSE

Hàm public:

- `void bsp_rtc_init(void);` — Khởi động RTC, không chờ LSE. Gọi trước RTOS, sau bsp_fault_init (cần xung PWR/BKP và bit DBP đã bật). RTC đang chạy bằng LSE (có pin) → chờ RSF rồi RUN, giữ nguyên bộ đếm. Chưa chạy → bật LSEON, sang START (RTCSEL đang chọn LSI/HSE thì reset miền backup trước).
- `void bsp_rtc_poll(uint32_t now_ms);` — Ở START: có LSERDY thì chọn LSE, bật RTC, đặt PRL và CNT = 0, sang RUN; quá RTC_LSE_TIMEOUT_MS kể từ init thì sang FAIL (không thử lại tới lần khởi động sau). Trạng thái khác: không làm gì. now_ms = bsp_sys_ms(); T_NILM gọi mỗi 1 s
- `uint8_t bsp_rtc_state(void);` — Trạng thái hiện tại: BSP_RTC_OFF / START / RUN / FAIL
- `const char *bsp_rtc_state_name(uint8_t st);` — Tên trạng thái "OFF" "START" "RUN" "FAIL"; mã lạ → "?"
- `APP_MUST_CHECK app_err_t bsp_rtc_get(uint32_t *sec);` — Đọc bộ đếm giây (CNTH, CNTL, CNTH; hai lần CNTH khác nhau thì đọc lại CNTL). STATE nếu chưa RUN; PARAM nếu sec NULL
- `APP_MUST_CHECK app_err_t bsp_rtc_set(uint32_t sec);` — Ghi bộ đếm giây (kèm ghi lại PRL) trong chế độ cấu hình. STATE nếu chưa RUN; TIMEOUT (đếm lỗi) nếu RTOFF không lên
- `uint32_t bsp_rtc_error_count(void);` — Số lần lỗi: LSE không lên, chờ RSF/RTOFF quá hạn

### `App/bsp/bsp_sys.h` — Đồng hồ hệ thống: bộ đếm chu kỳ DWT (đo thời gian xử lý), ms từ lúc khởi động, reset mềm

- **Lớp:** bsp
- **Vào/Ra:** không có ngoại vi riêng; đọc DWT->CYCCNT (72 MHz) và tick HAL (TIM4, 1 kHz)
- **Gọi từ:** mọi lớp trên (svc_meas đo thời gian DSP, svc_cli lệnh "stat"/"reset")
- **Dùng chung:** chỉ đọc thanh ghi; an toàn từ mọi task và ngắt
- **Lỗi:** không
- **Hằng số:** BSP_SYS_HZ
- **Cách thử:** lệnh "stat" in thời gian xử lý khung (chu kỳ); lệnh "reset"

Hàm public:

- `void bsp_sys_init(void);` — Bật bộ đếm chu kỳ DWT (gọi 1 lần lúc khởi động)
- `uint32_t bsp_sys_cycles(void);` — Số chu kỳ CPU (quay vòng sau ~59 s)
- `uint32_t bsp_sys_ms(void);` — ms từ lúc khởi động (tick HAL, quay vòng sau ~49 ngày)
- `void bsp_sys_delay_us(uint32_t us);` — Chờ bận us micro giây (chỉ dùng cho xung ngắn, ví dụ gỡ kẹt I2C)
- `uint16_t bsp_sys_flash_kb(void);` — Dung lượng flash của chip (KB), đọc từ thanh ghi F_SIZE
- `APP_NORETURN void bsp_sys_reset(void);` — Reset mềm ngay

### `App/bsp/bsp_uart.h` — USART1 (PC: PA9/PA10, DMA nhận vòng + DMA gửi) và USART3 (PZEM: PB10/PB11, ngắt, 9600)

- **Lớp:** bsp
- **Vào/Ra:** PC: byte nhận vào đệm vòng 512 B, đọc bằng bsp_uart_pc_read(); gửi một khối bằng DMA. PZEM: một lần hỏi–đáp: gửi tx rồi nhận tới khi đường truyền rảnh (IDLE) hoặc đầy rx.
- **Gọi từ:** svc_comm (cổng PC), svc_pzem (cổng PZEM), app_main (gửi chặn trước scheduler)
- **Dùng chung:** callback sự kiện chạy trong ngắt (USART1/DMA mức 6, USART3 mức 7) → chỉ báo cờ/semaphore
- **Lỗi:** lỗi khung/tràn → đếm bsp_uart_pc_errors(), tự bật nhận lại, báo BSP_UART_EV_ERR
- **Hằng số:** BSP_UART_PC_RX_SIZE
- **Cách thử:** lệnh "help"; nilm_uart.py fuzz (rác, khung cắt); lệnh "pzem"

Hàm public:

- `APP_MUST_CHECK app_err_t bsp_uart_pc_start(bsp_uart_cb_t cb);` — Bắt đầu nhận DMA vòng; cb nhận BSP_UART_EV_* (trong ngắt)
- `uint16_t bsp_uart_pc_read(uint8_t *dst, uint16_t max);` — Chép tối đa max byte đã nhận chưa đọc vào dst; trả số byte (mất byte nếu chưa đọc quá 512 B)
- `APP_MUST_CHECK app_err_t bsp_uart_pc_send_start(const uint8_t *d, uint16_t n);` — Gửi n byte bằng DMA; d phải còn nguyên tới BSP_UART_EV_TX_DONE. APP_ERR_BUSY nếu đang gửi.
- `bool bsp_uart_pc_tx_busy(void);` — true nếu đang gửi
- `APP_MUST_CHECK app_err_t bsp_uart_pc_send_blocking(const uint8_t *d, uint16_t n, uint32_t timeout_ms);` — Gửi chặn có thời hạn (chỉ dùng trước scheduler hoặc khi báo lỗi nặng)
- `APP_MUST_CHECK app_err_t bsp_uart_pc_set_baud(uint32_t baud);` — Đổi tốc độ baud (dừng, khởi tạo lại, nhận lại; byte đang dở bị bỏ)
- `uint32_t bsp_uart_pc_errors(void);` — Số lỗi đường truyền cổng PC
- `APP_MUST_CHECK app_err_t bsp_uart_pzem_start(bsp_uart_cb_t cb);` — Đặt TX (PB10) open-drain, ghi callback
- `APP_MUST_CHECK app_err_t bsp_uart_pzem_xfer_start(const uint8_t *tx, uint16_t n, uint8_t *rx, uint16_t max);` — Bắt đầu một lần hỏi–đáp: nhận vào rx (max byte) rồi gửi tx (n byte). tx, rx phải còn nguyên tới khi xong.
- `uint16_t bsp_uart_pzem_rx_len(void);` — Số byte đã nhận của lần hỏi–đáp gần nhất (hợp lệ sau BSP_UART_EV_RX)
- `APP_MUST_CHECK app_err_t bsp_uart_pzem_abort(void);` — Hủy lần hỏi–đáp đang chạy (quá hạn)

### `App/bsp/bsp_wdg.h` — Watchdog độc lập IWDG (LSI, chia 32, nạp 2500 → 2,0 s danh định, 1,33 s xấu nhất ở LSI 60 kHz)

- **Lớp:** bsp
- **Vào/Ra:** cho ăn watchdog
- **Gọi từ:** app_supervisor (T_Super, chỉ khi mọi task báo sống), app_main (trước scheduler)
- **Dùng chung:** chỉ T_Super gọi sau khi scheduler chạy (quy tắc D2)
- **Lỗi:** HAL trả lỗi → đếm (bsp_wdg_error_count)
- **Hằng số:** BSP_WDG_TIMEOUT_MIN_MS
- **Cách thử:** lệnh "test hang" → không cho ăn → chip reset, lệnh "fault" báo IWDG

Hàm public:

- `void bsp_wdg_init(void);` — Dừng IWDG khi CPU dừng ở breakpoint (IWDG đã chạy từ MX_IWDG_Init)
- `void bsp_wdg_refresh(void);` — Cho ăn watchdog
- `uint32_t bsp_wdg_error_count(void);` — Số lần HAL báo lỗi khi cho ăn

### `App/dsp/dsp_calib.h` — Hệ số hiệu chuẩn và đổi kết quả khung (LSB) sang MeasFrame (mV, mA, 0,1 W…)

- **Lớp:** dsp
- **Vào/Ra:** dsp_frame_out_t + dsp_calib_t → MeasFrame
- **Gọi từ:** svc_meas (mỗi khung), svc_calib (kiểm hệ số trước khi dùng/lưu)
- **Dùng chung:** không có trạng thái; dsp_calib_t do svc_calib giữ, lưu flash qua nv_record (12 B)
- **Lỗi:** hệ số ngoài dải → APP_ERR_RANGE (bên gọi dùng mặc định, OLED báo "CAL MAC DINH")
- **Hằng số:** DSP_CALIB_*_DEFAULT, DSP_CALIB_*_MIN/MAX
- **Cách thử:** test_dsp.c (dsp_calib_check_ranges, dsp_calib_negative_ki_flips_p), test_vectors.c (khớp từng bit)

Hàm public:

- `void dsp_calib_default(dsp_calib_t *c);` — Ghi hệ số mặc định của thiết kế
- `APP_MUST_CHECK app_err_t dsp_calib_check(const dsp_calib_t *c);` — APP_OK nếu mọi hệ số trong dải, APP_ERR_RANGE nếu không
- `void dsp_calib_apply(const dsp_frame_out_t *o, const dsp_calib_t *c, uint32_t t_ms, uint16_t seq, MeasFrame *m);` — Đổi kết quả khung o sang MeasFrame m (src = ADC), gắn t_ms, seq và cờ VALID/CLIPPED/VLOSS

### `App/dsp/dsp_frame.h` — Xử lý một khung 64 cặp mẫu: offset, bù pha, công suất, tần số, hài 3/5 trong một vòng lặp

- **Lớp:** dsp
- **Vào/Ra:** từ DMA 32 bit (bit 15:0 = ADC1 = áp, bit 31:16 = ADC2 = dòng) → dsp_frame_out_t (đơn vị LSB, Q4/Q8)
- **Gọi từ:** svc_meas (T_Measure, mỗi 20 ms) và svc_meas replay (khung REPLAY_IN từ PC)
- **Dùng chung:** trạng thái giữa các khung nằm trong dsp_frame_state_t do bên gọi giữ (replay dùng bản riêng)
- **Lỗi:** n = 0 hoặc n > MEAS_N_PER_FRAME → APP_ASSERT; chạm biên ADC → clipped; chưa đủ khung → settled = false
- **Hằng số:** MEAS_N_PER_FRAME, MEAS_Q_DELAY_SAMPLES, MEAS_OFFSET_SHIFT, MEAS_FREQ_HYST_Q4, MEAS_SETTLE_FRAMES, PROTO_REPLAY_OUT_LEN (bố cục khung REPLAY_OUT, xem proto.h)
- **Cách thử:** test_dsp.c (vật lý, vị trí byte REPLAY_OUT), test_vectors.c (khớp từng bit với python/dsp_ref.py), lệnh "replay"

Hàm public:

- `void dsp_frame_init(dsp_frame_state_t *s);` — Đưa trạng thái về lúc khởi động (offset danh định MEAS_ADC_MID_LSB, chưa có tần số)
- `void dsp_frame_process(dsp_frame_state_t *s, const uint32_t *pairs, uint16_t n, int16_t phase_k_q14, dsp_frame_out_t *o);` — Xử lý n cặp mẫu (1..MEAS_N_PER_FRAME) với hệ số bù pha phase_k_q14, ghi kết quả vào o
- `void dsp_frame_pack_replay(const dsp_frame_out_t *o, const MeasFrame *m, uint8_t out[PROTO_REPLAY_OUT_LEN]);` — Đóng gói kết quả o và MeasFrame m thành payload REPLAY_OUT (PROTO_REPLAY_OUT_LEN byte, little-endian)

### `App/dsp/dsp_freq.h` — Tần số lưới từ điểm cắt 0 đi lên của kênh áp (nội suy Q8, trung bình IIR)

- **Lớp:** dsp
- **Vào/Ra:** từng mẫu áp đã trừ offset (Q4) → tần số 0,01 Hz; 0 = không đo được
- **Gọi từ:** dsp_frame
- **Dùng chung:** trạng thái nằm trong dsp_freq_t do bên gọi giữ
- **Lỗi:** chu kỳ ngoài 40–70 Hz bị bỏ; quá MEAS_FREQ_TIMEOUT mẫu không có điểm cắt hợp lệ → 0
- **Hằng số:** MEAS_FREQ_MIN_HZ, MEAS_FREQ_MAX_HZ, MEAS_FREQ_TIMEOUT, MEAS_FS_HZ (app_config.h)
- **Cách thử:** test_dsp.c (dsp_freq_49_5_and_50_5, dsp_voltage_loss_sets_vloss)

Hàm public:

- `void dsp_freq_init(dsp_freq_t *f);` — Xóa trạng thái (chưa có tần số)
- `void dsp_freq_push(dsp_freq_t *f, int32_t x_q4, int32_t hyst_q4);` — Nhận một mẫu x (Q4) với ngưỡng trễ hyst (Q4, > 0)
- `uint16_t dsp_freq_cHz(const dsp_freq_t *f, uint32_t fs_hz);` — Tần số trung bình, 0,01 Hz; 0 nếu chưa có hoặc quá hạn không thấy điểm cắt

### `App/dsp/dsp_goertzel.h` — Goertzel một bin (hài bậc 3, 5 của dòng) trên một khung, số nguyên

- **Lớp:** dsp
- **Vào/Ra:** mẫu Q4 → |X|² (Q4²); RMS hài Q4 = √(2·|X|²) / N
- **Gọi từ:** dsp_frame
- **Dùng chung:** trạng thái nằm trong dsp_goertzel_t do bên gọi giữ (khởi tạo lại mỗi khung)
- **Lỗi:** kết quả âm do làm tròn → 0
- **Hằng số:** DSP_GOERTZEL_K3_Q14 = 2cos(2π·3/64)·2^14, DSP_GOERTZEL_K5_Q14 = 2cos(2π·5/64)·2^14
- **Cách thử:** test_dsp.c (dsp_goertzel_bin3, dsp_harmonics_h3_h5)

Hàm public:

- `void dsp_goertzel_init(dsp_goertzel_t *g, int32_t coeff_q14);` — Xóa trạng thái, đặt hệ số 2cos(ω) dạng Q14
- `void dsp_goertzel_push(dsp_goertzel_t *g, int32_t x_q4);` — Nhận một mẫu
- `uint64_t dsp_goertzel_mag2(const dsp_goertzel_t *g);` — |X|² sau các mẫu đã nhận

### `App/dsp/dsp_isqrt.h` — Căn bậc hai nguyên của số 64 bit (lấy phần nguyên, không dùng float)

- **Lớp:** dsp
- **Vào/Ra:** x (uint64) → floor(√x) (uint32)
- **Gọi từ:** dsp_power (RMS), dsp_frame (biên độ hài)
- **Dùng chung:** không có trạng thái
- **Lỗi:** không
- **Hằng số:** không
- **Cách thử:** test_dsp.c (dsp_isqrt_exact); python/dsp_ref.py dùng math.isqrt cho cùng kết quả

Hàm public:

- `uint32_t dsp_isqrt64(uint64_t x);` — floor(√x), đúng trên toàn dải uint64 (32 vòng lặp, không phép chia)

### `App/dsp/dsp_offset.h` — Ước lượng mức một chiều (VMID) của một kênh ADC bằng IIR trên trung bình mỗi khung

- **Lớp:** dsp
- **Vào/Ra:** tổng mẫu thô của khung → offset Q4 (LSB × 16) để trừ khỏi khung sau
- **Gọi từ:** dsp_frame (mỗi kênh một dsp_offset_t)
- **Dùng chung:** trạng thái nằm trong dsp_offset_t do bên gọi giữ
- **Lỗi:** n = 0 → bỏ qua
- **Hằng số:** MEAS_OFFSET_SHIFT (app_config.h)
- **Cách thử:** test_dsp.c (dsp_offset_first_frame_then_iir); lệnh "stat" in offset hai kênh

Hàm public:

- `void dsp_offset_init(dsp_offset_t *o, int32_t mid_lsb);` — Đặt offset ban đầu mid_lsb (dùng cho khung đầu, trước khi có số đo)
- `void dsp_offset_update(dsp_offset_t *o, uint32_t sum_raw, uint16_t n, uint8_t shift);` — Cập nhật bằng trung bình sum_raw/n của khung vừa xong: khung đầu gán thẳng, sau đó mid += (tb − mid) >> shift
- `int32_t dsp_offset_q4(const dsp_offset_t *o);` — Offset hiện tại, Q4 (làm tròn)

### `App/dsp/dsp_power.h` — Cộng dồn ΣV², ΣI², ΣV·I, ΣV(trễ 90°)·I trên một khung và bù pha PHASECAL

- **Lớp:** dsp
- **Vào/Ra:** mẫu đã trừ offset (Q4, |x| ≤ 65520) → RMS Q4, P và Q Q8 (đơn vị LSB²·256)
- **Gọi từ:** dsp_frame
- **Dùng chung:** trạng thái nằm trong dsp_power_acc_t do bên gọi giữ
- **Lỗi:** n = 0 → mọi kết quả = 0; tổng int64 không tràn với ≤ 65535 mẫu ở toàn thang
- **Hằng số:** không
- **Cách thử:** test_dsp.c (dsp_230V_5A_pf08, dsp_phasecal_3_3_deg, dsp_clipping_both_channels)

Hàm public:

- `void dsp_power_reset(dsp_power_acc_t *a);` — Xóa tổng về 0 (đầu mỗi khung)
- `void dsp_power_push(dsp_power_acc_t *a, int32_t v, int32_t i, int32_t v_q);` — Cộng một mẫu: v (đã bù pha), i, v_q = v đã bù pha của 1/4 chu kỳ trước
- `void dsp_power_result(const dsp_power_acc_t *a, dsp_power_res_t *r);` — Tính RMS, P, Q của các mẫu đã cộng
- `int32_t dsp_power_phase_interp(int32_t v_prev, int32_t v_now, int16_t k_q14);` — PHASECAL kiểu EmonLib: v' = v_prev + k·(v_now − v_prev), k Q14 trong [0; 2): 0 = trễ 1 mẫu, 16384 = giữ nguyên, > 16384 = ngoại suy, làm sớm áp tới gần 1 mẫu (5,6° ở 50 Hz). Pha thêm vào áp: atan2(−(1−k)·sin ω, k + (1−k)·cos ω), ω = 2π·50/3200; biên độ |k + (1−k)·e^(−jω)|.

### `App/dsp/dsp_vloss.h` — Phát hiện mất điện lưới nhanh (≤ 1 khung 20 ms) để ghi khẩn kWh

- **Lớp:** dsp
- **Vào/Ra:** MeasFrame mỗi 20 ms → true đúng 1 lần khi áp lưới biến mất sau khi đã "canh"
- **Gọi từ:** svc_meas (process_half, ngay sau dsp_calib_apply)
- **Dùng chung:** dsp_vloss_t do svc_meas giữ, chỉ T_Measure ghi; T_Storage đọc armed qua svc_meas_mains_ok (điện lưới ổn định thì mới xóa trang 63)
- **Lỗi:** không có (hàm thuần)
- **Hằng số:** KWH_VLOSS_MV, KWH_VARM_MV, KWH_ARM_FRAMES
- **Cách thử:** test_vloss.c (5 test)

Hàm public:

- `void dsp_vloss_init(dsp_vloss_t *v);` — Xóa trạng thái: chưa canh
- `bool dsp_vloss_push(dsp_vloss_t *v, const MeasFrame *m);` — true đúng 1 lần cho mỗi lần mất điện sau khi đã canh (v_mV < KWH_VLOSS_MV); báo xong thì bỏ canh

### `App/nilm/nilm_core.h` — Ghép Detector với kNN: thiết bị đang chạy, mức nền, nguồn xung, học từ sự kiện bật kế tiếp

- **Lớp:** nilm
- **Vào/Ra:** mẫu 10 Hz → quyết định BẬT/TẮT kèm lớp (−1 = không xác định); khi đang học: sự kiện BẬT thành mẫu học
- **Gọi từ:** svc_nilm (T_NILM) và test; bản Python: Nilm trong python/nilm_ref.py (phần học chỉ có ở bản C)
- **Dùng chung:** nilm_core_t, nilm_knn_t, nilm_train_t do bên gọi giữ (svc_nilm giữ sau mutex)
- **Lỗi:** học lỗi (tập học đầy) → hủy lượt học, phân lớp như thường
- **Hằng số:** NILM_EV_MIN_DW, NILM_EV_MIN_H3, NILM_SMPS_P_PER_H3, NILM_OFF_RES_H3, NILM_BASE_DRIFT_DW, NILM_BASE_DRIFT_H3, NILM_TRACK_N (app_config.h)
- **Cách thử:** test_nilm.c (nilm_core_*), test_nilm_vectors.c (nilm_vec_core: mọi quyết định khớp từng bit với Python)

Hàm public:

- `void nilm_core_init(nilm_core_t *c);` — Xóa trạng thái: không thiết bị nào chạy, chưa có nền, không học
- `void nilm_core_learn(nilm_core_t *c, const char *name);` — Học ở sự kiện BẬT kế tiếp với tên name (đã kiểm bằng nilm_train_name_ok); NULL hoặc "" = hủy học
- `bool nilm_core_push(nilm_core_t *c, nilm_knn_t *k, nilm_train_t *t, const nilm_sample_t *s, nilm_decision_t *d);` — Nhận một mẫu 10 Hz; true khi có quyết định (*d hợp lệ). Khi học được, t thêm 1 mẫu và k được fit lại.

### `App/nilm/nilm_dec.h` — Decimator: 5 MeasFrame VALID liên tiếp → 1 mẫu 10 Hz (Q đã hiệu chỉnh theo tần số)

- **Lớp:** nilm
- **Vào/Ra:** MeasFrame 50/s → nilm_sample_t 10/s (trung bình 5 khung, chia làm tròn về 0 như cdiv của Python)
- **Gọi từ:** nilm_core (và test); bản Python: Decimator trong python/nilm_ref.py
- **Dùng chung:** trạng thái nằm trong nilm_dec_t do bên gọi giữ
- **Lỗi:** khung không VALID hoặc seq nhảy cóc → bỏ phần đang gom, gom lại từ đầu (không ra mẫu sai)
- **Hằng số:** NILM_DEC_N, NILM_Q_FCORR_K, NILM_F_NOM_CHZ, NILM_F_MIN_CHZ, NILM_F_MAX_CHZ (app_config.h)
- **Cách thử:** test_nilm.c (nilm_dec_qfix), test_nilm_vectors.c (nilm_vec_dec: khớp từng bit với Python)

Hàm public:

- `void nilm_dec_init(nilm_dec_t *d);` — Xóa trạng thái: chưa có khung nào
- `bool nilm_dec_push(nilm_dec_t *d, const MeasFrame *m, nilm_sample_t *out);` — Nhận một khung; true khi vừa đủ NILM_DEC_N khung VALID liên tiếp, lúc đó *out là mẫu 10 Hz
- `int32_t nilm_dec_qfix(int32_t p_dW, int32_t q_dvar, uint16_t f_cHz);` — Q bỏ sai số do trễ 16 mẫu khác 90° khi f ≠ 50 Hz: q + p·(f − 5000)·329 / 2^20 (làm tròn về 0); f ngoài NILM_F_MIN_CHZ…NILM_F_MAX_CHZ thì trả nguyên q. Kết quả bão hòa trong dải int32.

### `App/nilm/nilm_det.h` — Phát hiện sự kiện bật/tắt: so trung vị 1 s trước QUÁ_ĐỘ với trung vị 1 s khi đã ổn định

- **Lớp:** nilm
- **Vào/Ra:** mẫu 10 Hz (nilm_sample_t) → sự kiện (ΔP, ΔQ, Δh3, thời điểm bước nhảy, dòng đỉnh, đã ổn định hay hết giờ)
- **Gọi từ:** nilm_core (và test); bản Python: Detector trong python/nilm_ref.py (FSM docs/00 B3.2)
- **Dùng chung:** trạng thái nằm trong nilm_det_t do bên gọi giữ
- **Lỗi:** không có (QUÁ_ĐỘ quá NILM_EV_TIMEOUT_N mẫu thì xác nhận với settled = false)
- **Hằng số:** NILM_WIN_N, NILM_EV_TRIG_DW, NILM_EV_TRIG_H3, NILM_EV_STABLE_RANGE_DW, NILM_EV_TIMEOUT_N, NILM_EV_MIN_DW, NILM_EV_MIN_H3 (app_config.h)
- **Cách thử:** test_nilm.c (nilm_det_*); khớp từng bit với Python qua vector b/s/e (nilm_vec_nilm)

Hàm public:

- `void nilm_det_init(nilm_det_t *d);` — Xóa trạng thái: ỔN_ĐỊNH, chưa có lịch sử, before = after = 0
- `bool nilm_det_push(nilm_det_t *d, const nilm_sample_t *s, nilm_event_t *ev);` — Nhận một mẫu 10 Hz; true khi vừa xác nhận một sự kiện (|ΔP| ≥ NILM_EV_MIN_DW hoặc |Δh3| ≥ NILM_EV_MIN_H3), lúc đó *ev hợp lệ
- `bool nilm_det_level(const nilm_det_t *d, nilm_lvl_t *lvl);` — Trung vị (P, Q, h3) hiện tại; false khi đang QUÁ_ĐỘ hoặc chưa đủ 1 s lịch sử

### `App/nilm/nilm_energy.h` — Cộng điện năng theo từng thiết bị đã học: chia P, sang ngày/tháng, gắn tập học, đóng gói 54 B

- **Lớp:** nilm
- **Vào/Ra:** khung đo (P) + danh sách thiết bị đang chạy (lớp, mức) → Wh tháng, hôm nay, từng lớp; "Khác" = tổng − các lớp
- **Gọi từ:** svc_energy (T_NILM, dưới mutex NILM) và test; bản Python: python/energy_ref.py (khớp từng bit)
- **Dùng chung:** nilm_energy_t do bên gọi giữ; hàm thuần, không biến tĩnh, không HAL/RTOS
- **Lỗi:** nilm_energy_unpack trả APP_ERR_RANGE nếu bản đọc từ flash sai dải (E5), khi đó e giữ nguyên
- **Hằng số:** KWH_DT_MAX_MS, KWH_P_MAX_DW, KWH_BIND_WAIT_S (app_config.h); NILM_WH_UNITS, NILM_ENERGY_REC_LEN
- **Cách thử:** test_energy.c (nilm_vec_energy: mọi bước khớp energy_vectors.txt do energy_ref.py sinh)

Hàm public:

- `void nilm_energy_init(nilm_energy_t *e);` — Xóa hết về 0 (kỳ chưa biết, chưa gắn tập học)
- `void nilm_energy_frame(nilm_energy_t *e, const MeasFrame *m, const nilm_run_t *run, uint8_t n_run);` — Một khung đo. Khung không VALID hoặc STALE tính P = 0; Δt kẹp ≤ KWH_DT_MAX_MS (khung đầu: 0). run/n_run: thiết bị đang chạy (cls, mức = p_dW); mục có cls ngoài 0…7 bị bỏ; n_run kẹp ≤ NILM_CLASS_MAX.
- `void nilm_energy_on(nilm_energy_t *e, uint8_t act, int8_t cls);` — Đếm số lần bật của lớp cls khi act = NILM_ACT_ON (bỏ qua khi đang chờ gắn tập học)
- `uint8_t nilm_energy_date(nilm_energy_t *e, uint16_t yymm, uint8_t dd);` — Báo ngày giờ hiện tại (yymm = năm%100·100 + tháng). Trả NILM_DATE_*
- `uint8_t nilm_energy_bind(nilm_energy_t *e, const nilm_train_t *t);` — Gắn tập học (gọi mỗi giây): tên lớp đổi → xóa kWh từng thiết bị; n_cls kẹp ≤ 8. Trả NILM_BIND_*
- `uint16_t nilm_energy_name_crc(const nilm_train_t *t, uint8_t n);` — CRC16-MODBUS của n tên, mỗi tên đệm 0 đủ NILM_NAME_LEN byte; n = 0 → 0xFFFF
- `uint32_t nilm_energy_other_wh(const nilm_energy_t *e, uint8_t n_cls);` — "Khác" (Wh) = tổng − các lớp trong min(n_cls, n_bind, 8) lớp đầu; không âm
- `void nilm_energy_reset(nilm_energy_t *e, uint16_t yymm, uint8_t dd, bool has_time);` — Xóa kWh (tổng, hôm nay, từng lớp, số lần bật); có giờ thì nhận kỳ mới, không thì giữ kỳ cũ
- `void nilm_energy_pack(const nilm_energy_t *e, uint8_t out[NILM_ENERGY_REC_LEN]);` — Đóng gói 54 B little-endian: total, day, cls[8] (u32), yymm, bind_crc (u16), dd, n_bind, n_on[8]
- `bool nilm_energy_valid(const uint8_t in[NILM_ENERGY_REC_LEN]);` — Bản đọc từ flash hợp lệ: kỳ (0,0) hoặc năm 26…99, tháng 1…12, ngày 1…31; n_bind ≤ 8
- `APP_MUST_CHECK app_err_t nilm_energy_unpack(nilm_energy_t *e, const uint8_t in[NILM_ENERGY_REC_LEN]);` — Nạp từ bản đã lưu (phần còn lại về 0). APP_ERR_RANGE nếu !valid, khi đó e giữ nguyên

### `App/nilm/nilm_knn.h` — kNN (k = 3) trên z-score × 256 của (|ΔP|, |ΔQ|, |Δh3|), ngưỡng loại bỏ chung và theo lớp

- **Lớp:** nilm
- **Vào/Ra:** tập học (nilm_train_t) → mean, std, ngưỡng; đặc trưng → chỉ số lớp hoặc -1 (không xác định) + khoảng cách
- **Gọi từ:** nilm_core (và test); bản Python: Knn trong python/nilm_ref.py
- **Dùng chung:** nilm_knn_t do bên gọi giữ; phải fit lại mỗi khi tập học đổi (classify trả -1 nếu n lệch)
- **Lỗi:** tập rỗng hoặc fit cũ → -1, best = 0; không tràn số với mọi đặc trưng 0…65535 (int64, xem nilm_knn.c)
- **Hằng số:** NILM_KNN_K, NILM_Z_SCALE, NILM_REJECT_MULT, NILM_FEAT_MAX, NILM_CLASS_MAX (app_config.h)
- **Cách thử:** test_nilm.c (nilm_knn_*), test_nilm_vectors.c (nilm_vec_knn: mean/std/ngưỡng khớp Python)

Hàm public:

- `void nilm_knn_feat(int32_t dp, int32_t dq, int32_t dh3, int32_t x[3]);` — Đặc trưng (|dp|, |dq|, |dh3|) kẹp trong 0…NILM_FEAT_MAX (như feat3 của Python)
- `void nilm_knn_fit(nilm_knn_t *k, const nilm_train_t *t);` — Học từ tập t: mean, std, ngưỡng; tập rỗng → n = 0, ngưỡng NILM_REJECT_NONE
- `void nilm_knn_z(const nilm_knn_t *k, const int32_t x[3], int32_t z[3]);` — z-score × 256 của x (x trong 0…NILM_FEAT_MAX)
- `int64_t nilm_knn_dist(const int32_t za[3], const int32_t zb[3]);` — Bình phương khoảng cách giữa hai z (trọng số 1)
- `int8_t nilm_knn_classify(const nilm_knn_t *k, const nilm_train_t *t, const int32_t x[3], int64_t *best);` — Lớp của x: chỉ số lớp hoặc -1 (không xác định); *best = khoảng cách tới láng giềng gần nhất. Tập rỗng hoặc k->n != t->n (chưa fit lại) → -1, *best = 0.

### `App/nilm/nilm_tariff.h` — Tiền điện 5 bậc có VAT, chia tiền theo thiết bị, tỉ lệ phần nghìn

- **Lớp:** nilm
- **Vào/Ra:** biểu giá + Wh → đồng (đã gồm VAT), bậc 1..5; (tiền, Wh từng thiết bị, Wh tổng) → phần tiền, ‰
- **Gọi từ:** svc_energy (OLED, CLI) và test; bản Python: python/energy_ref.py (Tariff, cost_vnd, share_vnd, permille, tier)
- **Dùng chung:** biểu giá do bên gọi giữ (const nilm_tariff_t *); mô-đun không giữ trạng thái, không biến tĩnh
- **Lỗi:** nilm_tariff_ok = false khi có giá = 0 hoặc mốc không tăng; khi đó bên gọi không hiện tiền
- **Hằng số:** TARIFF_LIMIT_KWH_1..4, TARIFF_PRICE_VND_1..5, TARIFF_VAT_PCT (app_config.h)
- **Cách thử:** test_energy.c (nilm_vec_tariff: dòng t, s, h của energy_vectors.txt; nilm_tariff_config_values: giá thật)

Hàm public:

- `bool nilm_tariff_ok(const nilm_tariff_t *t);` — Mọi giá > 0 và 0 < L1 < L2 < L3 < L4
- `uint32_t nilm_tariff_cost(const nilm_tariff_t *t, uint32_t wh);` — Tiền (đồng, làm tròn, đã gồm VAT) cho wh Wh trong tháng; kẹp ở 2^32 − 1
- `uint8_t nilm_tariff_tier(const nilm_tariff_t *t, uint32_t wh);` — Bậc 1..5 của wh: bậc k nhỏ nhất có wh ≤ L_k·1000, không có thì 5
- `uint32_t nilm_tariff_share(uint32_t cost, uint32_t wh_i, uint32_t wh_tot);` — Phần tiền của một thiết bị = cost·wh_i/wh_tot làm tròn, ≤ cost; wh_tot = 0 thì 0
- `uint16_t nilm_tariff_permille(uint32_t wh_i, uint32_t wh_tot);` — Tỉ lệ ‰ làm tròn, ≤ 1000; wh_tot = 0 thì 0

### `App/nilm/nilm_train.h` — Tập học NILM: ≤ 64 mẫu (|ΔP|, |ΔQ|, |Δh3| kiểu u16) của ≤ 8 lớp có tên; ảnh 612 B để lưu flash

- **Lớp:** nilm
- **Vào/Ra:** tên lớp + đặc trưng → mẫu; bố cục byte khớp train_bytes của python/nilm_eval.py (little-endian, không đệm)
- **Gọi từ:** nilm_knn, nilm_core; svc_nilm (lệnh CLI, nạp/lưu trang flash 62)
- **Dùng chung:** struct do bên gọi giữ (svc_nilm giữ sau mutex)
- **Lỗi:** nilm_train_add trả PARAM/RANGE/FULL và không đổi gì khi lỗi (nilm_train_learn_add cũng vậy: FULL vì đủ mẫu chỉ xảy ra khi không cắt gì); nilm_train_valid kiểm bản đọc từ flash (E5)
- **Hằng số:** NILM_TRAIN_MAX, NILM_CLASS_MAX, NILM_LEARN_CLS_MAX, NILM_LEARN_PER_CLS, NILM_NAME_LEN, NILM_FEAT_MAX (app_config.h)
- **Cách thử:** test_nilm.c (nilm_train_*), test_nilm_vectors.c (nilm_vec_knn); CRC so với python/tests/test_nilm_eval.py

Hàm public:

- `void nilm_train_clear(nilm_train_t *t);` — Xóa tập học: toàn 0 (0 mẫu, 0 lớp)
- `bool nilm_train_name_ok(const char *name);` — Tên lớp hợp lệ: 1–11 ký tự [a-z0-9_]
- `int8_t nilm_train_find(const nilm_train_t *t, const char *name);` — Chỉ số lớp có tên name; -1 nếu không có
- `APP_MUST_CHECK app_err_t nilm_train_add(nilm_train_t *t, const char *name, const int32_t x[3]);` — Thêm một mẫu x = (|ΔP|, |ΔQ|, |Δh3|) cho lớp name (lớp mới nếu chưa có). APP_ERR_PARAM: tên sai luật; APP_ERR_RANGE: x ngoài 0…NILM_FEAT_MAX; APP_ERR_FULL: đã đủ 64 mẫu hoặc cần lớp thứ 9. Lỗi thì tập học giữ nguyên (không để lại lớp rỗng).
- `APP_MUST_CHECK app_err_t nilm_train_learn_add(nilm_train_t *t, const char *name, const int32_t x[3]);` — Thêm một mẫu từ đường học bằng nút, theo giới hạn NILM_LEARN_CLS_MAX lớp × NILM_LEARN_PER_CLS mẫu. Thứ tự luật: PARAM (tên) → RANGE (x) → tên mới mà đã đủ NILM_LEARN_CLS_MAX lớp: FULL, tập không đổi → mỗi lớp bỏ mẫu cũ nhất (chỉ số nhỏ trong smp[]) tới khi còn ≤ NILM_LEARN_PER_CLS → lớp của name đã đủ thì bỏ mẫu cũ nhất của nó → còn ≥ NILM_TRAIN_MAX mẫu thì FULL (chỉ khi không bước nào cắt: cắt dù 1 mẫu thì còn ≤ 63) → thêm. Tên lớp, n_cls, chỉ số lớp không đổi. Khớp train_learn_add của python/nilm_ref.py. Bỏ mẫu bằng cách dồn smp[] lên và điền 0 phần đuôi nên vẫn qua nilm_train_valid.
- `bool nilm_train_valid(const nilm_train_t *t);` — Kiểm bản đọc từ flash: dải n, n_cls, byte dự trữ = 0, tên hợp lệ và không trùng, mỗi lớp ≥ 1 mẫu, cls < n_cls, phần chưa dùng toàn 0. Trang trắng (0xFF) hay ghi dở đều trả false.
- `uint8_t nilm_train_count(const nilm_train_t *t, uint8_t cls);` — Số mẫu của lớp cls
- `uint16_t nilm_train_crc(const nilm_train_t *t);` — CRC16-MODBUS của cả 612 B (so với crc của python/nilm_eval.py train_crc)

### `App/devices/dev_font11.h` — Bộ con 14 ký tự " -.0123456789W" của font 11x18 (chỉ dòng công suất P dùng font này)

- **Lớp:** devices
- **Vào/Ra:** vào 1 ký tự; ra con trỏ tới DEV_FONT11_ROWS hàng uint16_t của ký tự đó, hoặc NULL nếu ngoài bộ
- **Gọi từ:** dev_ssd1306 (vẽ chữ với DEV_FONT_11X18)
- **Dùng chung:** bảng hằng trong flash, không trạng thái; gọi được từ mọi task
- **Lỗi:** ký tự ngoài bộ (kể cả '\0') trả NULL; bên gọi vẽ ô trống cùng độ rộng
- **Hằng số:** DEV_FONT11_W, DEV_FONT11_ROWS, DEV_FONT11_SET
- **Cách thử:** test_font_sub.c (từng glyph khớp từng byte với Font_11x18 gốc của afiskon)

Hàm public:

- `const uint16_t *dev_font11_glyph(char c);` — Glyph của c (mỗi hàng 1 uint16_t, bit 15 = cột trái), hoặc NULL nếu c ngoài DEV_FONT11_SET

### `App/devices/dev_font7.h` — Bộ con 44 ký tự " 0-9 A C H K O U _ a-z" của font 7x10 (tên lớp [a-z0-9_], "Khac", "CHUA HOC")

- **Lớp:** devices
- **Vào/Ra:** vào 1 ký tự; ra con trỏ tới DEV_FONT7_ROWS hàng uint16_t của ký tự đó, hoặc NULL nếu ngoài bộ
- **Gọi từ:** dev_ssd1306 (vẽ chữ với DEV_FONT_7X10)
- **Dùng chung:** bảng hằng trong flash, không trạng thái; gọi được từ mọi task
- **Lỗi:** ký tự ngoài bộ (kể cả '\0') trả NULL; bên gọi vẽ ô trống cùng độ rộng
- **Hằng số:** DEV_FONT7_W, DEV_FONT7_ROWS, DEV_FONT7_SET
- **Cách thử:** test_font_sub.c (từng glyph khớp từng byte với Font_7x10 gốc của afiskon; chữ 7x10 của OLED vẽ y như bảng gốc; ký tự ngoài bộ vẽ ô trống)

Hàm public:

- `const uint16_t *dev_font7_glyph(char c);` — Glyph của c (mỗi hàng 1 uint16_t, bit 15 = cột trái), hoặc NULL nếu c ngoài DEV_FONT7_SET

### `App/devices/dev_pzem.h` — Giao thức Modbus-RTU của PZEM-004T v3: tạo gói hỏi 10 thanh ghi, giải gói trả lời 25 B

- **Lớp:** devices (C thuần, không gọi bsp: svc_pzem lo gửi/nhận qua bsp_uart_pzem_*)
- **Vào/Ra:** địa chỉ → gói hỏi 8 B; gói trả lời → dev_pzem_data_t → MeasFrame (src = PZEM)
- **Gọi từ:** svc_pzem (T_Pzem, mỗi PZEM_PERIOD_MS)
- **Dùng chung:** không có trạng thái
- **Lỗi:** độ dài ≠ 25 → APP_ERR_PARAM; sai CRC → APP_ERR_CRC; sai địa chỉ/mã hàm/số byte → APP_ERR_STATE
- **Hằng số:** DEV_PZEM_REQ_LEN, DEV_PZEM_REPLY_LEN; địa chỉ mặc định PZEM_ADDR_DEFAULT (app_config.h)
- **Cách thử:** test_devices.c (pzem_*); lệnh "pzem" in số đo PZEM

Hàm public:

- `uint16_t dev_pzem_build_read(uint8_t *out, uint16_t cap, uint8_t addr);` — Ghi gói đọc 10 thanh ghi input (0x0000..0x0009) cho địa chỉ addr vào out; trả 8, hoặc 0 nếu cap < 8
- `APP_MUST_CHECK app_err_t dev_pzem_parse(const uint8_t *in, uint16_t n, uint8_t addr, dev_pzem_data_t *d);` — Giải gói trả lời in (n byte) của PZEM địa chỉ addr vào d
- `void dev_pzem_to_frame(const dev_pzem_data_t *d, uint32_t t_ms, uint16_t seq, MeasFrame *m);` — Đổi sang MeasFrame: Q = 0 (PZEM không đo; svc_pzem tính |Q| từ S và P), hài = 0, cờ VALID (+VLOSS nếu V = 0)

### `App/devices/dev_ssd1306.h` — OLED SSD1306 128×64 qua I2C (địa chỉ 0x3C): bộ đệm khung 1 KB trong RAM, vẽ chữ, gửi cả khung

- **Lớp:** devices (chủ duy nhất của bsp_i2c, quy tắc D2)
- **Vào/Ra:** vẽ vào bộ đệm (không I2C) → dev_ssd1306_flush() gửi 1024 B (byte điều khiển 0x40)
- **Gọi từ:** svc_ui (T_UI, mỗi UI_PERIOD_MS)
- **Dùng chung:** bộ đệm khung của riêng T_UI; không gọi từ task khác
- **Lỗi:** I2C lỗi → trả mã lỗi; bên gọi gọi dev_ssd1306_recover() (gỡ kẹt bus + khởi tạo lại)
- **Hằng số:** DEV_SSD1306_WIDTH, DEV_SSD1306_HEIGHT, DEV_SSD1306_ADDR, DEV_FONT_*; chiều màn hình UI_OLED_FLIP_X/Y (app_config.h)
- **Cách thử:** test_devices.c (ssd1306_*, với bsp_i2c giả); rút/cắm OLED khi đang chạy

Hàm public:

- `APP_MUST_CHECK app_err_t dev_ssd1306_init(void);` — Gửi chuỗi lệnh khởi tạo (bơm điện tích, quét, độ tương phản) và bật màn hình
- `APP_MUST_CHECK app_err_t dev_ssd1306_recover(void);` — Gỡ kẹt I2C rồi khởi tạo lại màn hình
- `void dev_ssd1306_clear(void);` — Xóa bộ đệm (tối)
- `void dev_ssd1306_fill(uint8_t x0, uint8_t y0, uint8_t x1, uint8_t y1, bool on);` — Tô hình chữ nhật [x0..x1] × [y0..y1] (gồm biên, tự cắt theo màn hình) sáng/tối
- `uint8_t dev_ssd1306_text(uint8_t x, uint8_t y, const char *s, uint8_t font, bool inv);` — Vẽ chuỗi ASCII tại (x, y) góc trên trái; inv = chữ tối trên nền sáng. Trả x sau ký tự cuối (≤ 127 khi bị cắt).
- `uint16_t dev_ssd1306_text_w(const char *s, uint8_t font);` — Độ rộng (điểm) của chuỗi s với font (để căn giữa/căn phải)
- `uint8_t dev_ssd1306_font_h(uint8_t font);` — Chiều cao font (điểm)
- `APP_MUST_CHECK app_err_t dev_ssd1306_flush(void);` — Gửi cả bộ đệm ra màn hình
- `const uint8_t *dev_ssd1306_fb(void);` — Bộ đệm khung 1024 B (trang × 128 cột; bit 0 = hàng trên của trang) — cho test và lệnh chụp màn hình

### `App/services/svc_calib.h` — Hằng số hiệu chuẩn đang dùng (bản trong RAM), nạp từ flash lúc khởi động

- **Lớp:** services
- **Vào/Ra:** vào bản ghi flash (qua svc_storage) hoặc lệnh "cal set"; ra dsp_calib_t cho svc_meas, svc_cli
- **Gọi từ:** app_main_init (init, trước RTOS); T_Measure (get mỗi khung); T_Comm (get/set); T_Storage (get khi ghi)
- **Dùng chung:** s_cal (12 B) đọc/ghi trong vùng găng taskENTER_CRITICAL (sau khi RTOS chạy)
- **Lỗi:** set ngoài dải → APP_ERR_RANGE, giữ giá trị cũ; flash không có bản hợp lệ → dùng mặc định
- **Hằng số:** DSP_CALIB_* (dsp_calib.h)
- **Cách thử:** lệnh "cal", "cal set", "cal save", "cal default"; reset rồi "cal" phải ra giá trị đã save

Hàm public:

- `void svc_calib_init(void);` — Nạp hiệu chuẩn từ flash; không có bản hợp lệ thì dùng mặc định. Gọi 1 lần trước khi RTOS chạy.
- `void svc_calib_get(dsp_calib_t *c);` — Chép hiệu chuẩn đang dùng vào c
- `APP_MUST_CHECK app_err_t svc_calib_set(const dsp_calib_t *c);` — Thay hiệu chuẩn đang dùng (chưa ghi flash: dùng lệnh "cal save"). APP_ERR_RANGE nếu ngoài dải.
- `void svc_calib_set_default(void);` — Về giá trị mặc định (chưa ghi flash)
- `bool svc_calib_is_default(void);` — true nếu đang dùng giá trị mặc định (chưa hiệu chuẩn hoặc flash hỏng)
- `APP_MUST_CHECK app_err_t svc_calib_load_result(void);` — Kết quả nạp flash lúc khởi động: APP_OK, APP_ERR_EMPTY (chưa từng lưu) hoặc APP_ERR_CRC

### `App/services/svc_capture.h` — Chụp CAPTURE_FRAMES khung mẫu thô liền nhau vào RAM để gửi về PC (thay oscilloscope)

- **Lớp:** services
- **Vào/Ra:** vào các cặp mẫu từ T_Measure; ra bộ đệm CAPTURE_FRAMES × 64 cặp (u32: V bit 11:0, I bit 27:16)
- **Gọi từ:** T_Comm (arm, ready, release); T_Measure (feed)
- **Dùng chung:** s_state đổi theo một chiều IDLE →(T_Comm) ARMED →(T_Measure) FULL →(T_Comm) IDLE, ghi bằng __atomic có thứ tự release/acquire; s_buf chỉ T_Measure ghi khi ARMED, chỉ T_Comm đọc khi FULL
- **Lỗi:** arm khi đang chụp → APP_ERR_BUSY
- **Hằng số:** CAPTURE_FRAMES (app_config.h)
- **Cách thử:** lệnh "cap" rồi nilm_uart.py capture vẽ dạng sóng

Hàm public:

- `APP_MUST_CHECK app_err_t svc_capture_arm(void);` — Bắt đầu chụp từ khung kế tiếp. APP_ERR_BUSY nếu đang chụp dở.
- `void svc_capture_feed(const uint32_t *pairs, uint16_t n);` — T_Measure đưa n cặp mẫu của khung vừa xong; không làm gì nếu chưa arm hoặc đã đầy
- `bool svc_capture_ready(const uint32_t **pairs, uint16_t *n);` — true nếu đã chụp đủ: *pairs trỏ bộ đệm, *n = số cặp. Dữ liệu giữ nguyên tới khi release.
- `void svc_capture_release(void);` — Trả bộ đệm sau khi gửi xong

### `App/services/svc_cli.h` — Bảng lệnh văn bản qua UART PC: mỗi lệnh 1 dòng, trả lời 1 dòng "OK …" hoặc "ERR <mã> <tên>"

- **Lớp:** services
- **Vào/Ra:** vào 1 dòng lệnh ASCII (≤ CLI_LINE_MAX ký tự, đã bỏ CR/LF); ra chuỗi trả lời (chưa có CR/LF) và một hành động để svc_comm làm SAU khi gửi xong trả lời (reset, đổi baud, lệnh thử lỗi)
- **Gọi từ:** T_Comm (svc_comm); app_main (set_threads, trước khi RTOS chạy)
- **Dùng chung:** không giữ trạng thái riêng ngoài bảng thread (ghi 1 lần lúc khởi động); đọc số liệu các service
- **Lỗi:** lệnh lạ, thiếu/thừa tham số, số sai cú pháp → "ERR 1 PARAM"; ngoài dải → "ERR 6 RANGE"; lỗi của service trả về in nguyên mã (vd "ERR 8 FULL" khi hàng đợi ghi flash đầy)
- **Hằng số:** CLI_LINE_MAX, COMM_BAUD_MIN/MAX; danh sách lệnh: help ver stat reg meas raw cap stream baud cal pzem replay fault reset test nilm learn time kwh
- **Cách thử:** nilm_uart.py cmd "<lệnh>"; nilm_uart.py fuzz (dòng rác, dòng quá dài)

Hàm public:

- `void svc_cli_set_threads(const osThreadId_t *tids, uint8_t n);` — Ghi bảng thread (thứ tự APP_TASK_LIST) để lệnh "stat stk" đọc ngăn xếp còn trống
- `void svc_cli_exec(char *line, fmt_t *out, svc_cli_action_t *act);` — Chạy 1 dòng lệnh (line bị sửa tại chỗ khi tách từ); ghi trả lời vào out; *act = việc làm sau khi gửi

### `App/services/svc_comm.h` — Vòng lặp T_Comm: truyền nhận UART với PC, tách khung nhị phân và dòng lệnh, gửi luồng đo

- **Lớp:** services
- **Vào/Ra:** vào byte từ USART1 (bsp_uart_pc, DMA vòng); ra trả lời dòng lệnh (svc_cli), khung MEAS (luồng), CAPTURE (ảnh chụp mẫu), REPLAY_OUT (kết quả replay), NILM_EV (sự kiện BẬT/TẮT lấy từ svc_nilm khi bật luồng). Định dạng khung: common/proto.h
- **Gọi từ:** T_Comm (task); ngắt USART1/DMA (qua bsp_uart, chỉ đặt cờ); T_Measure (notify_stream); T_Comm khác: không có
- **Dùng chung:** q_stream (app_main tạo, T_Measure ghi, T_Comm đọc); s_stats từng trường 32 bit đọc không khóa; bộ đệm nhận/gửi chỉ T_Comm dùng
- **Lỗi:** sai CRC/độ dài khung → crc_err/len_err++; khung dở dang quá COMM_RX_TIMEOUT_MS → rx_timeouts++; dòng > CLI_LINE_MAX → "ERR 1 PARAM", line_overflow++; gửi không xong trong hạn → tx_err++
- **Hằng số:** COMM_RX_TIMEOUT_MS, CLI_LINE_MAX, COMM_BAUD_DEFAULT, PROTO_*
- **Cách thử:** nilm_uart.py cmd/stream/capture/replay/fuzz; "stat" xem rx_crc, rx_len, rx_to, tx_err

Hàm public:

- `void svc_comm_bind(osMessageQueueId_t q_stream);` — Nhận hàng đợi luồng MeasFrame. Gọi 1 lần từ app_main trước khi RTOS chạy.
- `void svc_comm_task(void *arg);` — Thân task T_Comm
- `void svc_comm_notify_stream(void);` — T_Measure báo có MeasFrame mới trong hàng đợi luồng
- `void svc_comm_stats(svc_comm_stats_t *st);` — Chép bộ đếm

### `App/services/svc_energy.h` — kWh tháng, hôm nay, từng thiết bị và tiền điện: giữ nilm_energy_t, giờ RTC, sang kỳ, gắn tập học

- **Lớp:** services
- **Vào/Ra:** vào MeasFrame + thiết bị đang chạy (mỗi khung), quyết định BẬT (mỗi sự kiện), RTC + tập học (mỗi 1 s); ra svc_energy_sum_t / svc_energy_dev_t (OLED, CLI), payload 54 B cho trang 63 (T_Storage)
- **Gọi từ:** app_main_init (init, trước RTOS); T_NILM (*_locked, đang giữ mutex NILM); T_UI, T_Comm (sum, dev, set_time, reset_month); T_Storage (pack)
- **Dùng chung:** mọi trạng thái nằm sau mutex NILM (svc_nilm_lock), không có mutex riêng. Hàm *_locked chỉ gọi khi đang giữ khóa (không khóa lại); các hàm còn lại tự khóa có hạn chờ rồi mở. Chỉ T_NILM đụng RTC (D2)
- **Lỗi:** khóa quá hạn → APP_ERR_TIMEOUT; set_time khi RTC chưa RUN → APP_ERR_STATE; lỗi RTC đếm ở bsp_rtc_error_count; nạp nhật ký lúc khởi động hỏng/trắng → bắt đầu từ 0 (kết quả ở sum.load)
- **Hằng số:** KWH_TICK_MS, KWH_LOCK_MS, NILM_LOCK_MS, RTC_SEC_MIN, TARIFF_* (app_config.h); SVC_ENERGY_OTHER
- **Cách thử:** phần thuần thử trên PC (host_test.py: nilm_vec_energy, nilm_vec_tariff, civil_vec); trên mạch (Task 11): "time", "kwh", "kwh dev", rút phích rồi cắm lại xem seq và wh

Hàm public:

- `void svc_energy_init(void);` — Nạp nhật ký trang 63 (hỏng hay trắng thì từ 0) rồi gắn tập học. Gọi 1 lần trước RTOS, sau bsp_rtc_init và svc_nilm_init (tập học đã nạp). Không khóa.
- `void svc_energy_frame_locked(const MeasFrame *m, const nilm_core_t *c);` — Cộng điện năng của 1 khung theo thiết bị đang chạy trong c. T_NILM gọi, đang giữ khóa.
- `void svc_energy_event_locked(const nilm_decision_t *d);` — Đếm số lần bật theo quyết định d. T_NILM gọi, đang giữ khóa.
- `void svc_energy_tick_locked(uint32_t now_ms, const nilm_train_t *t);` — Nhịp 1 s (tự giới hạn 1 lần / KWH_TICK_MS, lần gọi đầu chạy ngay): RTC, đặt giờ chờ, sang ngày/tháng, gắn tập học t, xin ghi trang 63 khi có thay đổi. T_NILM gọi mỗi vòng, đang giữ khóa.
- `APP_MUST_CHECK app_err_t svc_energy_sum(svc_energy_sum_t *s);` — Chép số liệu tổng vào s. APP_ERR_TIMEOUT: khóa quá NILM_LOCK_MS.
- `APP_MUST_CHECK app_err_t svc_energy_dev(uint8_t cls, svc_energy_dev_t *d);` — Chép số liệu lớp cls (0…7) hoặc SVC_ENERGY_OTHER vào d. APP_ERR_RANGE nếu cls ≥ 8 và ≠ OTHER; TIMEOUT như sum.
- `APP_MUST_CHECK app_err_t svc_energy_set_time(uint32_t sec);` — Gửi giờ cần đặt (giây từ 2000-01-01 giờ VN); T_NILM ghi vào RTC ở nhịp 1 s kế tiếp. APP_ERR_RANGE nếu sec < RTC_SEC_MIN; APP_ERR_STATE nếu RTC chưa RUN; TIMEOUT như sum.
- `APP_MUST_CHECK app_err_t svc_energy_reset_month(void);` — Xóa số liệu tháng (tổng, hôm nay, từng thiết bị, số lần bật); có giờ thì nhận kỳ hiện tại, không thì giữ kỳ cũ; rồi xin ghi trang 63 ở nhịp 1 s kế tiếp. TIMEOUT như sum.
- `APP_MUST_CHECK app_err_t svc_energy_pack(uint8_t out[NILM_ENERGY_REC_LEN], uint32_t timeout_ms);` — Đóng gói 54 B (nilm_energy_pack) cho bản ghi trang 63; chờ khóa tối đa timeout_ms. TIMEOUT khi quá hạn.

### `App/services/svc_meas.h` — Vòng lặp T_Measure: mỗi 20 ms xử lý 64 cặp mẫu ADC → MeasFrame; xử lý khung REPLAY_IN

- **Lớp:** services
- **Vào/Ra:** vào nửa bộ đệm DMA (bsp_adc) + hiệu chuẩn (svc_calib); ra MeasFrame mới nhất, hàng đợi luồng q_stream (khi bật "stream"), mọi khung vào q_meas cho T_NILM, svc_capture; replay: 256 B (64 × u16 V, u16 I) → 84 B REPLAY_OUT
- **Gọi từ:** T_Measure (task); ngắt DMA1_Channel1 (qua bsp_adc, chỉ đặt cờ); T_Comm (replay, set_stream); T_UI, T_Comm (latest, stats); T_Storage (mains_ok, trước khi xóa trang 63)
- **Dùng chung:** s_latest, s_latest_raw ghi/đọc trong taskENTER_CRITICAL; s_stats từng trường 32 bit đọc không khóa; s_vloss chỉ T_Measure ghi, T_Storage đọc cờ armed (1 byte) không khóa; trạng thái replay chỉ T_Comm dùng
- **Lỗi:** ADC không chạy → stats.start_err ≠ 0, task vẫn báo sống; quá MEAS_WAIT_MS không có ngắt → timeouts++; hai nửa cùng xong (task trễ > 20 ms) → overruns++; hàng đợi đầy → stream_drops++ / nilm_drops++
- **Hằng số:** MEAS_N_PER_FRAME, MEAS_FRAME_MS, MEAS_WAIT_MS, PROTO_REPLAY_OUT_LEN
- **Cách thử:** "meas", "raw", "stat"; nilm_uart.py replay so từng bit với python/dsp_ref.py

Hàm public:

- `void svc_meas_bind(osMessageQueueId_t q_stream, osMessageQueueId_t q_meas);` — Nhận hàng đợi luồng MeasFrame (T_Measure → T_Comm, khi bật "stream") và qMeas (mọi khung → T_NILM). Gọi 1 lần từ app_main trước khi RTOS chạy.
- `void svc_meas_task(void *arg);` — Thân task T_Measure
- `void svc_meas_latest(MeasFrame *m);` — Chép MeasFrame mới nhất (flags = 0 nếu chưa có khung nào)
- `void svc_meas_latest_raw(dsp_frame_out_t *o);` — Chép kết quả DSP thô (đơn vị LSB) của khung mới nhất
- `void svc_meas_stats(svc_meas_stats_t *st);` — Chép bộ đếm
- `void svc_meas_set_stream(bool on);` — Bật/tắt gửi từng MeasFrame qua hàng đợi luồng
- `bool svc_meas_streaming(void);` — true nếu đang bật luồng
- `bool svc_meas_mains_ok(void);` — true khi điện lưới ổn định: dsp_vloss đang canh (áp ≥ KWH_VARM_MV liên tục KWH_ARM_FRAMES khung, chưa mất lại). T_Storage hỏi trước khi xóa trang 63. Chạy bằng USB (0 V) hoặc ADC hỏng: luôn false.
- `APP_MUST_CHECK app_err_t svc_meas_replay(const uint8_t *in, uint16_t len, uint16_t seq, uint8_t *out, uint16_t cap);` — Xử lý 1 khung REPLAY_IN (in: len = 256 B, 64 × {u16 V, u16 I} LE) bằng bộ DSP riêng, hiệu chuẩn đang dùng. seq = 0 thì khởi tạo lại bộ DSP replay. Ghi PROTO_REPLAY_OUT_LEN byte vào out. APP_ERR_PARAM nếu len sai hoặc cap < PROTO_REPLAY_OUT_LEN. Chỉ gọi từ T_Comm.

### `App/services/svc_nilm.h` — Nhận dạng thiết bị: vòng lặp T_NILM (Decimator → Nilm), tập học, vòng sự kiện, ảnh chụp cho OLED

- **Lớp:** services
- **Vào/Ra:** vào MeasFrame 50 Hz qua hàng đợi qMeas (T_Measure gửi mọi khung); ra quyết định BẬT/TẮT trong vòng sự kiện NILM_EV_RING × proto_nilm_ev_t (T_Comm lấy), ảnh chụp svc_nilm_view_t (T_UI), số đếm (lệnh "nilm")
- **Gọi từ:** app_main (bind, init trước RTOS); T_NILM (svc_nilm_task); T_Comm (lệnh CLI, pop_event); T_UI (view, status, class; learn khi học bằng nút, clear khi giữ 2 nút); T_Storage (lock/train_locked/unlock khi ghi tập học); svc_energy (lock/unlock trong sum/dev/set_time/reset_month/pack; train_locked lúc init)
- **Dùng chung:** tập học, kNN, trạng thái Nilm, vòng sự kiện, số đếm và trạng thái svc_energy nằm sau 1 mutex (kế thừa ưu tiên, app_main tạo tĩnh). Mọi hàm (trừ bind, init, task) khóa tối đa NILM_LOCK_MS rồi mở. T_NILM giữ khóa mỗi khung (step + svc_energy_*_locked) và mỗi lần hết hạn chờ khung (svc_energy_tick_locked)
- **Lỗi:** khóa quá hạn → APP_ERR_TIMEOUT (T_NILM: lock_timeouts++, bỏ khung, Decimator tự gom lại); vòng sự kiện đầy → bỏ sự kiện cũ nhất, ev_lost++; học không có sự kiện BẬT trong NILM_LEARN_TIMEOUT_MS → hủy, learn_timeouts++
- **Hằng số:** NILM_QUEUE_DEPTH, NILM_WAIT_MS, NILM_LOCK_MS, NILM_LEARN_TIMEOUT_MS, NILM_EV_RING, NILM_VIEW_RUN (app_config.h); PROTO_NILM_* (proto.h)
- **Cách thử:** thuật toán thử trên PC (host_test.py: nilm_vec_*); trên mạch: lệnh "nilm", "learn", "stat" xem nilm_drop; so quyết định với python/nilm_eval.py board (Task 9)

Hàm public:

- `void svc_nilm_bind(osMessageQueueId_t q_meas, osMutexId_t mtx);` — Nhận hàng đợi qMeas (MeasFrame) và mutex NILM. Gọi 1 lần từ app_main trước khi RTOS chạy.
- `void svc_nilm_init(void);` — Nạp tập học từ trang flash 62 (hỏng hay trắng thì rỗng, xem load trong status) rồi fit; xóa trạng thái chạy. Gọi 1 lần trước khi RTOS chạy.
- `void svc_nilm_task(void *arg);` — Vòng lặp T_NILM: chờ khung, fit lại khi tập học đổi, hủy học quá hạn, Decimator → Nilm → vòng sự kiện → cộng điện năng (svc_energy); mỗi vòng, kể cả khi hết hạn chờ khung: svc_energy_tick_locked (tự giới hạn 1 s)
- `APP_MUST_CHECK app_err_t svc_nilm_add(const char *name, const int32_t x[3]);` — Thêm 1 mẫu học x = (|ΔP| 0,1 W, |ΔQ| 0,1 var, |Δh3| mA) cho lớp name; T_NILM fit lại ở khung kế tiếp. Lỗi của nilm_train_add (PARAM/RANGE/FULL) hoặc APP_ERR_TIMEOUT.
- `APP_MUST_CHECK app_err_t svc_nilm_clear(void);` — Xóa tập học và trạng thái chạy (chưa ghi flash)
- `APP_MUST_CHECK app_err_t svc_nilm_reset(void);` — Chỉ xóa trạng thái chạy (Decimator, Nilm, lượt học); giữ tập học
- `APP_MUST_CHECK app_err_t svc_nilm_learn(const char *name);` — Học ở sự kiện BẬT kế tiếp với tên name; NULL hoặc "" = hủy học. APP_ERR_PARAM: tên sai luật; APP_ERR_FULL: tên mới mà tập học đã đủ NILM_LEARN_CLS_MAX (6) lớp.
- `APP_MUST_CHECK app_err_t svc_nilm_status(svc_nilm_status_t *st);` — Chép số đếm và tình trạng tập học vào st
- `APP_MUST_CHECK app_err_t svc_nilm_view(svc_nilm_view_t *v);` — Chép ảnh chụp cho trang OLED vào v
- `APP_MUST_CHECK app_err_t svc_nilm_class(uint8_t cls, char name[NILM_NAME_LEN], uint8_t *count);` — Tên và số mẫu của lớp cls; APP_ERR_RANGE khi cls ≥ số lớp
- `bool svc_nilm_pop_event(proto_nilm_ev_t *ev);` — Lấy sự kiện cũ nhất khỏi vòng sự kiện; false khi rỗng hoặc khóa quá hạn
- `void svc_nilm_drop_events(void);` — Bỏ mọi sự kiện đang chờ (T_Comm gọi khi không gửi sự kiện lên PC)
- `APP_MUST_CHECK app_err_t svc_nilm_lock(uint32_t timeout_ms);` — Khóa mutex NILM (svc_storage khi ghi tập học; svc_energy khi đọc/sửa điện năng); APP_ERR_TIMEOUT khi quá hạn, APP_ERR_STATE khi chưa bind
- `void svc_nilm_unlock(void);` — Mở mutex NILM sau svc_nilm_lock thành công
- `const nilm_train_t *svc_nilm_train_locked(void);` — Tập học; chỉ đọc khi đang giữ khóa (giữa svc_nilm_lock và svc_nilm_unlock)

### `App/services/svc_pzem.h` — Vòng lặp T_Pzem: mỗi PZEM_PERIOD_MS hỏi PZEM-004T qua USART3, đổi ra MeasFrame (src PZEM)

- **Lớp:** services
- **Vào/Ra:** vào 25 B trả lời Modbus (bsp_uart_pzem); ra MeasFrame mới nhất + tuổi (ms)
- **Gọi từ:** T_Pzem (task); ngắt USART3 (qua bsp_uart, chỉ đặt cờ); T_Comm (enable, latest, stats); T_UI (latest)
- **Dùng chung:** s_latest + s_t_ms + s_ewh ghi/đọc trong taskENTER_CRITICAL; s_enabled, s_stats đọc không khóa
- **Lỗi:** không trả lời trong PZEM_REPLY_TIMEOUT_MS → timeouts++ rồi hủy truyền; sai CRC → crc_err++; sai độ dài/địa chỉ/lỗi đường truyền → other_err++. Số đo cũ hơn PZEM_STALE_MS → UI báo MAT PZEM
- **Hằng số:** PZEM_PERIOD_MS, PZEM_REPLY_TIMEOUT_MS, PZEM_STALE_MS, PZEM_ADDR_DEFAULT
- **Cách thử:** cắm PZEM, lệnh "pzem on" rồi "pzem"; rút dây PZEM xem pz_to tăng và OLED báo MAT PZEM

Hàm public:

- `void svc_pzem_enable(bool on);` — Bật/tắt hỏi PZEM (mặc định tắt: chỉ dùng khi hiệu chuẩn hoặc chạy PA dự phòng)
- `bool svc_pzem_enabled(void);` — true nếu đang hỏi PZEM
- `bool svc_pzem_latest(MeasFrame *m, uint32_t *age_ms);` — Chép số đo mới nhất; *age_ms = số ms từ lần đọc được đó. false nếu chưa đọc được lần nào.
- `bool svc_pzem_energy(uint32_t *wh);` — Chép e_Wh (điện năng tích lũy của PZEM, 1 Wh) của lần đọc gần nhất vào *wh. false nếu chưa đọc được lần nào.
- `void svc_pzem_stats(svc_pzem_stats_t *st);` — Chép bộ đếm
- `void svc_pzem_task(void *arg);` — Thân task T_Pzem

### `App/services/svc_storage.h` — Lưu hiệu chuẩn (trang 60/61 A/B), tập học NILM (trang 62), nhật ký kWh (trang 63); T_Storage

- **Lớp:** services
- **Vào/Ra:** vào yêu cầu ghi qua hàng đợi q_storage; ra bản ghi nv_record ở NV_CAL_A_ADDR / NV_CAL_B_ADDR, 3 bản ghi 214 B (đoạn 204 B của nilm_train_t 612 B, cùng seq) ở NV_NILM_ADDR + 0 / 214 / 428, và nhật ký kWh ở NV_KWH_ADDR: KWH_SLOTS ô × KWH_REC_LEN B (payload 54 B của svc_energy_pack), ghi tuần tự
- **Gọi từ:** app_main_init (load_calib qua svc_calib_init, load_nilm qua svc_nilm_init, load_kwh qua svc_energy_init, trước RTOS); T_Comm (request_save_calib, request_save_nilm); T_UI (request_save_nilm: xong LẤY MẪU, giữ 2 nút xóa tập học); T_NILM (request_save_kwh, qua svc_energy); T_Measure (request_urgent_kwh, khi mất điện); T_Storage (svc_storage_task)
- **Dùng chung:** q_storage (app_main tạo); s_seq, s_next_slot, s_stats.kwh_* chỉ T_Storage ghi sau khi RTOS chạy; s_stats đọc không khóa (từng trường ≤ 32 bit); bộ đệm 214 B dùng chung cho đọc/ghi tập học và kWh (trước RTOS: load_nilm, load_kwh; sau đó chỉ T_Storage). Ghi tập học giữ mutex NILM suốt lúc xóa + ghi (T_NILM bỏ vài khung); ghi kWh chỉ giữ mutex lúc đóng gói (≤ KWH_LOCK_MS)
- **Lỗi:** hàng đợi đầy → APP_ERR_FULL; xóa/ghi/kiểm lại hỏng → s_stats.errors++, giữ trang cũ còn tốt. kWh: ghi khẩn khi hết ô trắng, hoặc đóng gói quá hạn khóa → errors++; ô ghi hỏng vẫn tính là đã dùng. Trang 63 chỉ xóa khi điện lưới ổn định (svc_meas_mains_ok), không xóa lúc vừa khởi động; chưa ổn định thì hoãn (không đếm lỗi). REQ_KWH và ghi bù khi ô cuối đã dùng (kwh_next = KWH_SLOTS) hoãn hoặc hỏng thì thử lại mỗi vòng (≤ 500 ms) tới khi xong; ghi 10 phút thì đợi kỳ sau. Xóa 1 trang dừng CPU 20–40 ms (F3): T_Measure mất 1–2 khung, đếm ở "ovr"; nilm_energy tự bù theo t_ms
- **Hằng số:** NV_CAL_A_ADDR, NV_CAL_B_ADDR, NV_NILM_ADDR, NV_KWH_ADDR, NV_TYPE_CALIB, NV_TYPE_NILM0..2, NV_TYPE_KWH, NILM_TRAIN_CHUNK, NILM_SAVE_LOCK_MS, KWH_REC_LEN, KWH_SLOTS, KWH_LOCK_MS, STORAGE_PERIOD_MS, STORAGE_QUEUE_DEPTH
- **Cách thử:** "cal set …" → "cal save" → reset → "cal"; "nilm save" → reset → "nilm" (crc, load=OK); "stat" xem st_save/st_err. Trang 62 chỉ 1 bản: mất điện lúc ghi thì lần khởi động sau load=CRC, tập học rỗng, nạp lại từ PC (python/nilm_eval.py upload). kWh: "kwh save" → reset → "kwh" (seq, load=OK); rút phích khi đang có tải → cắm lại, seq tăng ≥ 1 (Task 11); vòng ô trang 63 và quyết định ghi bù thử trên PC (nv_log_*)

Hàm public:

- `void svc_storage_bind(osMessageQueueId_t q_storage);` — Nhận hàng đợi yêu cầu (phần tử 1 B). Gọi 1 lần từ app_main trước khi RTOS chạy.
- `APP_MUST_CHECK app_err_t svc_storage_load_calib(dsp_calib_t *c);` — Đọc 2 trang A/B, chọn bản hợp lệ có seq lớn hơn. APP_ERR_EMPTY nếu chưa từng lưu, APP_ERR_CRC nếu hỏng.
- `APP_MUST_CHECK app_err_t svc_storage_request_save_calib(void);` — Xếp yêu cầu ghi hiệu chuẩn đang dùng; T_Storage ghi sau đó. APP_ERR_FULL nếu hàng đợi đầy.
- `APP_MUST_CHECK app_err_t svc_storage_load_nilm(nilm_train_t *t);` — Đọc tập học ở trang 62 (trước RTOS). Hỏng thì t bị xóa rỗng: APP_ERR_EMPTY nếu cả 3 bản ghi trắng, APP_ERR_CRC nếu có bản hỏng, khác seq hoặc nilm_train_valid từ chối.
- `APP_MUST_CHECK app_err_t svc_storage_request_save_nilm(void);` — Xếp yêu cầu ghi tập học NILM; T_Storage ghi sau đó. APP_ERR_FULL nếu hàng đợi đầy.
- `APP_MUST_CHECK app_err_t svc_storage_load_kwh(uint8_t payload[NILM_ENERGY_REC_LEN]);` — Đọc KWH_SLOTS ô ở trang 63 (trước RTOS), chép payload của ô hợp lệ có seq lớn nhất. APP_ERR_EMPTY nếu mọi ô trắng, APP_ERR_CRC nếu không có ô hợp lệ (CRC, kiểu hoặc dải sai). Luôn đặt ô ghi kế tiếp.
- `APP_MUST_CHECK app_err_t svc_storage_request_save_kwh(void);` — Xếp yêu cầu ghi kWh bắt buộc (luôn ghi, kể cả khi giống bản cuối; phải xóa trang mà điện lưới chưa ổn định thì T_Storage hoãn và thử lại mỗi vòng); không chờ. APP_ERR_FULL nếu hàng đợi đầy.
- `APP_MUST_CHECK app_err_t svc_storage_request_urgent_kwh(void);` — Xếp yêu cầu ghi khẩn kWh (mất điện): ghi vào ô trắng, không xóa trang; không chờ. APP_ERR_FULL nếu hàng đợi đầy.
- `void svc_storage_stats(svc_storage_stats_t *st);` — Chép bộ đếm
- `void svc_storage_task(void *arg);` — Thân task T_Storage

### `App/services/svc_ui.h` — Vòng lặp T_UI: đọc 2 nút, vẽ OLED, đổi trang, học và xóa bằng nút

- **Lớp:** services
- **Vào/Ra:** Chọn đổi trang (TONG → THIET BI 1…n → Khac → CHAN DOAN → HE THONG → TONG), Học vào chế độ học (CHỌN TÊN → LẤY MẪU), giữ nút 5 s xóa kWh hoặc tập học. Vào MeasFrame (svc_meas, svc_pzem), ảnh chụp sự kiện gần nhất và lượt học (svc_nilm_view), tên lớp (svc_nilm_class), kWh và tiền (svc_energy_sum, svc_energy_dev), bộ đếm các service, mức 2 nút (bsp_io; cờ ngắt EXTI đánh thức T_UI và báo cạnh xuống cho ui_btn), thao tác nút đã nhận dạng (ui_btn); ra khung hình 1 KB gửi qua dev_ssd1306, và các lệnh ghi: svc_energy_reset_month (giữ Chọn 5 s), svc_nilm_clear + svc_storage_request_save_nilm (giữ 2 nút 5 s), svc_nilm_learn (chọn tên, lấy mẫu) và svc_storage_request_save_nilm (xong LẤY MẪU khi đã học được mẫu). Chữ trên màn không dấu (font ASCII)
- **Gọi từ:** T_UI (task); ngắt EXTI15_10 (qua bsp_io, chỉ đặt cờ); T_Comm (stats)
- **Dùng chung:** T_UI không chỉ đọc: ngoài các hàm đọc …_latest, …_stats, svc_nilm_view/class, svc_energy_sum/dev (khóa mutex NILM ≤ 50 ms) còn gọi các hàm ghi nêu ở Vào/Ra (mỗi hàm tự khóa mutex của service đó, T_UI không xóa flash: F3); nhịp thức mỗi UI_PERIOD_MS, còn nút đè thì mỗi UI_BTN_POLL_MS; s_stats từng trường 32 bit đọc không khóa
- **Lỗi:** OLED không trả lời → oled_errors++, máy vẫn đo, bấm nhanh vẫn chạy; giữ nút KHÔNG xóa (chỉ xóa khi OLED chạy và thanh đếm ngược đã gửi được, Ruling R12); thử gỡ kẹt bus và khởi tạo lại mỗi UI_OLED_RETRY_MS. Dòng cuối trang TONG đổi thành thanh cảnh báo đảo màu: LOI ADC, MAT AP, CHAM BIEN ADC, CAL MAC DINH, MAT PZEM (theo thứ tự ưu tiên). Thanh đếm ngược "GIU <s>s: XOA kWh|HOC" và thông báo "DA XOA kWh|HOC", "LOI <lỗi>" đè lên dòng cuối mọi trang trong UI_MSG_MS. Học: "DA DU 6 TB" khi đã đủ 6 lớp mà tên mới; "KHONG HOC DUOC" khi học lỗi. Trang THIET BI không lấy được khóa NILM → "THIET BI BAN" (lớp vừa xóa bằng "nilm clr" → vẽ như Khac); trang TONG khi đó coi như chưa có giờ, chưa có giá. Khởi động mà nút đang bị đè (kẹt, chạm mass) không tính là giữ: phải thấy cả 2 nút nhả một lần. Bấm nhanh liên tục (tới khoảng 7 Hz) mỗi lần là 1 bấm nhanh, không bao giờ thành giữ. LẤY MẪU không bấm NILM_LEARN_TIMEOUT_MS + UI_PICK_TIMEOUT_MS thì tự xong như bấm Chọn (Ruling R13)
- **Hằng số:** UI_PERIOD_MS, UI_BTN_HOLD_START_MS, UI_BTN_HOLD_MS, UI_BTN_POLL_MS, UI_MSG_MS, UI_PICK_TIMEOUT_MS, NILM_LEARN_TIMEOUT_MS (UI_BTN_DEBOUNCE_MS, UI_BTN_EDGE_MS do ui_btn dùng; UI_OLED_RETRY_MS, PZEM_STALE_MS)
- **Cách thử:** nhìn OLED; rút dây OLED khi đang chạy rồi cắm lại (≤ 5 s phải hiện lại); bấm Chọn đổi trang; giữ Chọn 5 s (thanh đếm ngược rồi "DA XOA kWh"); giữ Học+Chọn 5 s ("DA XOA HOC"); bấm Học, chọn tên bằng Chọn, chốt bằng Học, bật thiết bị rồi bấm Học thêm mẫu, Chọn để xong; để yên 30 s ở CHỌN TÊN thì tự về màn thường; để yên 90 s ở LẤY MẪU thì tự xong (có mẫu mới thì lưu); rút OLED rồi giữ Chọn 5 s: kWh không bị xóa

Hàm public:

- `void svc_ui_stats(svc_ui_stats_t *st);` — Chép bộ đếm
- `void svc_ui_task(void *arg);` — Thân task T_UI

### `App/app/app_main.h` — Điểm nối duy nhất giữa code CubeMX (Core/) và code nhóm (App/)

- **Lớp:** app
- **Vào/Ra:** không
- **Gọi từ:** main.c (USER CODE 2, Error_Handler_Debug), freertos.c (RTOS_THREADS, StartDefaultTask, USER CODE 4/5), FreeRTOSConfig.h (configASSERT, USER CODE 1 — khai báo lại nguyên mẫu, xem ghi chú dưới)
- **Dùng chung:** không
- **Lỗi:** lỗi nặng (Error_Handler của CubeMX, assert RTOS, tràn ngăn xếp, hết heap RTOS) dừng hẳn máy; IWDG (≈ 2 s) reset lại. Task 5/7 thêm ghi nguyên nhân vào thanh ghi backup (E3)
- **Hằng số:** không
- **Cách thử:** build.py (check_rules A1 kiểm các móc USER CODE); trên mạch: lệnh "test assert" (Task 7) Ghi chú: header này chỉ include <stdint.h>. FreeRTOSConfig.h khai báo lại app_main_on_rtos_assert() để không phải include header App/ vào nhân RTOS; app_main.c thấy cả hai khai báo nên trình biên dịch bắt được nếu chúng lệch nhau.

Hàm public:

- `void app_main_init(void);` — Khởi tạo phần App/ trước khi có RTOS: bsp, thiết bị, đọc hiệu chuẩn. Gọi 1 lần từ main.c sau các MX_xxx_Init(), trước osKernelInitialize().
- `void app_main_create_tasks(void);` — Tạo mọi task, hàng đợi, mutex (tĩnh) theo config/app_tasks.h. Gọi 1 lần từ MX_FREERTOS_Init(), trước osKernelStart().
- `__attribute__((noreturn)) void app_main_default_task(void);` — Thân của defaultTask mà CubeMX luôn tạo: task này không làm gì, tự kết thúc ngay để trả RAM.
- `__attribute__((noreturn)) void app_main_on_cube_error(void);` — Error_Handler() của CubeMX: một hàm HAL khởi tạo trả lỗi. Không trở về.
- `__attribute__((noreturn)) void app_main_on_rtos_assert(const char *file, uint32_t line);` — configASSERT của FreeRTOS sai. file/line: vị trí assert (đường dẫn tương đối nhờ -fmacro-prefix-map).
- `__attribute__((noreturn)) void app_main_on_stack_overflow(const char *task_name);` — Hook tràn ngăn xếp của FreeRTOS (configCHECK_FOR_STACK_OVERFLOW = 2). task_name: tên task bị tràn.
- `__attribute__((noreturn)) void app_main_on_malloc_failed(void);` — Hook hết heap của FreeRTOS (configUSE_MALLOC_FAILED_HOOK = 1). Chỉ defaultTask dùng heap.

### `App/app/app_supervisor.h` — Vòng lặp T_Super: kiểm nhịp sống các task, nạp watchdog, nháy LED

- **Lớp:** app
- **Vào/Ra:** vào mặt nạ nhịp sống (alive_take); ra nạp IWDG, LED PC13 nháy 1 Hz, hoặc ghi lỗi HANG rồi reset
- **Gọi từ:** T_Super (task, ưu tiên cao nhất trong các task App/)
- **Dùng chung:** alive (bit theo mã task, ghi nguyên tử); s_seen chỉ T_Super dùng
- **Lỗi:** task nào không báo sống trong SUPER_WINDOW_MS → bsp_fault_record_and_reset(HANG, tên task): ghi tên task vào BKP rồi reset ngay (không chờ IWDG); lệnh "fault" xem lại sau khi khởi động
- **Hằng số:** SUPER_PERIOD_MS, SUPER_WINDOW_MS, BSP_WDG_TIMEOUT_MIN_MS
- **Cách thử:** lệnh "test hang" → sau ≤ 2 s máy reset; "fault" in last=HANG name=T_Comm

Hàm public:

- `void app_supervisor_task(void *arg);` — Thân task T_Super

## 4. Task (App/config/app_tasks.h)

| Task | Hàm vào | Ưu tiên CMSIS | Ngăn xếp (word) | Ngăn xếp (B) |
|---|---|---|---|---|
| T_Measure | `svc_meas_task` | osPriorityAboveNormal | 192 | 768 |
| T_Comm | `svc_comm_task` | osPriorityNormal | 224 | 896 |
| T_NILM | `svc_nilm_task` | osPriorityNormal | 192 | 768 |
| T_Pzem | `svc_pzem_task` | osPriorityBelowNormal | 128 | 512 |
| T_UI | `svc_ui_task` | osPriorityLow | 192 | 768 |
| T_Storage | `svc_storage_task` | osPriorityLow | 128 | 512 |
| T_Super | `app_supervisor_task` | osPriorityHigh | 96 | 384 |

Tổng ngăn xếp task: 4608 B.

## 5. Hằng số (App/config/app_config.h)

| Tên | Giá trị | Ghi chú |
|---|---|---|
| `APP_FW_VERSION_STR` | `"1.2.0"` | 1.2: học và xóa bằng nút; 1.1: nhật ký kWh ở trang 63 (bố cục flash đổi) |
| `MEAS_FS_HZ` | `3200U` | tần số lấy mẫu mỗi kênh |
| `MEAS_N_PER_FRAME` | `64U` | số cặp mẫu mỗi khung (20 ms ở 50 Hz) |
| `MEAS_FRAME_MS` | `20U` | chu kỳ khung |
| `MEAS_Q_DELAY_SAMPLES` | `16U` | trễ 1/4 chu kỳ 50 Hz để tính Q |
| `MEAS_ADC_MAX_LSB` | `4095` | giá trị ADC lớn nhất (12 bit) |
| `MEAS_ADC_MID_LSB` | `2048` | điểm giữa danh định, giá trị đầu cho bộ lọc offset |
| `MEAS_CLIP_MARGIN_LSB` | `4` | mẫu ≤ 4 hoặc ≥ 4091 coi là chạm biên |
| `MEAS_OFFSET_SHIFT` | `4U` | IIR offset: đi 1/16 độ lệch mỗi khung (hằng thời gian ~0,32 s) |
| `MEAS_SETTLE_FRAMES` | `3U` | số khung đầu chưa tin được (offset, trễ Q, tần số chưa ổn) |
| `MEAS_FREQ_HYST_Q4` | `800` | trễ 50 LSB khi dò điểm cắt 0 của áp (chống nhiễu) |
| `MEAS_FREQ_TIMEOUT` | `320U` | quá 320 mẫu (5 khung) không có điểm cắt hợp lệ → f = 0 |
| `MEAS_FREQ_MIN_HZ` | `40U` | chu kỳ hợp lệ 40–70 Hz |
| `MEAS_FREQ_MAX_HZ` | `70U` |  |
| `MEAS_I_MIN_Q4` | `48` | dòng RMS < 3 LSB (~27 mA) → PF = 0 |
| `UI_PERIOD_MS` | `200U` |  |
| `PZEM_PERIOD_MS` | `1000U` |  |
| `STORAGE_PERIOD_MS` | `600000U` | 10 phút |
| `SUPER_PERIOD_MS` | `500U` | T_Super kiểm nhịp và nạp watchdog |
| `SUPER_WINDOW_MS` | `2000U` | mọi task phải báo sống trong cửa sổ này |
| `NV_PAGE_SIZE` | `1024U` |  |
| `NV_AREA_START_ADDR` | `0x0800F000U` |  |
| `NV_AREA_END_ADDR` | `0x08010000U` |  |
| `NV_CAL_A_ADDR` | `0x0800F000U` | trang 60: hiệu chuẩn bản A |
| `NV_CAL_B_ADDR` | `0x0800F400U` | trang 61: hiệu chuẩn bản B |
| `NV_NILM_ADDR` | `0x0800F800U` | trang 62: tập học NILM (3 bản ghi 214 B) |
| `NV_KWH_ADDR` | `0x0800FC00U` | trang 63: nhật ký kWh, KWH_SLOTS ô × KWH_REC_LEN B ghi tuần tự |
| `COMM_BAUD_DEFAULT` | `115200U` |  |
| `COMM_BAUD_MIN` | `9600U` | dải lệnh "baud" (bsp_uart_pc_set_baud kiểm cùng dải) |
| `COMM_BAUD_MAX` | `921600U` |  |
| `COMM_STREAM_DEPTH` | `8U` | hàng đợi MeasFrame T_Measure → T_Comm (160 ms) |
| `STORAGE_QUEUE_DEPTH` | `4U` | hàng đợi yêu cầu ghi flash |
| `CAPTURE_FRAMES` | `8U` | lệnh "cap": số khung 20 ms mẫu thô chụp liền nhau (2 KB RAM) |
| `UI_OLED_RETRY_MS` | `5000U` | OLED lỗi: thử gỡ kẹt và khởi tạo lại sau khoảng này |
| `UI_BTN_DEBOUNCE_MS` | `20U` | dội phím: thấy nhả sớm hơn khoảng này sau lúc đè thì đọc lại; thấy đè sớm hơn sau lúc nhả thì bỏ |
| `UI_BTN_EDGE_MS` | `50U        /* cạnh xuống mới ở nút đang đè: sớm hơn khoảng này sau lúc đè là dội, muộn hơn là đã nhả` |  |
| `UI_BTN_HOLD_START_MS` | `1000U` | giữ từ mốc này thì không còn là bấm nhanh, bắt đầu đếm ngược |
| `UI_BTN_HOLD_MS` | `5000U` | giữ đủ khoảng này thì xóa (kWh hoặc tập học) |
| `UI_BTN_POLL_MS` | `50U` | nhịp T_UI khi đang có nút đè |
| `UI_MSG_MS` | `2000U` | thông báo ngắn trên OLED (DA XOA kWh, LOI …) hiện trong khoảng này |
| `UI_PICK_TIMEOUT_MS` | `30000U` | màn CHỌN TÊN: không có thao tác nút trong khoảng này thì về màn thường |
| `UI_OLED_FLIP_X` | `0U` | 1: lật cột (lệnh 0xA1), 0: không (0xA0). Chữ soi gương trái–phải: đổi giá trị này |
| `UI_OLED_FLIP_Y` | `0U         /* 1: quét hàng ngược (0xC8), 0: xuôi (0xC0). Chữ lộn trên–dưới: đổi giá trị này;` |  |
| `PZEM_REPLY_TIMEOUT_MS` | `200U` | chờ PZEM trả lời (25 B ở 9600 baud ≈ 26 ms) |
| `PZEM_STALE_MS` | `3000U` | số đo PZEM cũ hơn thì coi là mất PZEM |
| `MEAS_WAIT_MS` | `100U` | T_Measure chờ ngắt DMA quá hạn này thì đếm 1 lần "timeout" |
| `COMM_RX_TIMEOUT_MS` | `50U` | khung nhị phân dở dang quá hạn này thì bỏ |
| `CLI_LINE_MAX` | `64U` | dòng lệnh dài nhất (không kể ký tự kết thúc) |
| `NILM_DEC_N` | `5U` | 5 khung 20 ms → 1 mẫu 10 Hz |
| `NILM_WIN_N` | `10U` | cửa sổ trung vị 1 s |
| `NILM_EV_TRIG_DW` | `150` | \|P − trung vị trước\| > 15 W → QUÁ_ĐỘ |
| `NILM_EV_MIN_DW` | `200` | \|ΔP\| ≥ 20 W mới là sự kiện |
| `NILM_EV_STABLE_RANGE_DW` | `100` | max − min của P trong 1 s ≤ 10 W → đã ổn định |
| `NILM_EV_TIMEOUT_N` | `50U` | QUÁ_ĐỘ quá 5 s → xác nhận, settled = false |
| `NILM_EV_TRIG_H3` | `20` | \|h3 − trung vị trước\| > 20 mA → QUÁ_ĐỘ (sạc laptop: P < 20 W) |
| `NILM_EV_MIN_H3` | `25` | \|Δh3\| ≥ 25 mA cũng là sự kiện |
| `NILM_OFF_RES_H3` | `20` | nguồn xung còn chạy nếu h3 sau > nền + thiết bị khác + 20 mA |
| `NILM_BASE_DRIFT_DW` | `50` | nền chỉ trôi chậm: lệch nền ≤ 5 W … |
| `NILM_BASE_DRIFT_H3` | `10` | … và ≤ 10 mA h3 mới cập nhật vào nền |
| `NILM_KNN_K` | `3U` | số láng giềng bỏ phiếu |
| `NILM_Z_SCALE` | `256` | z-score nhân 256 (giữ số nguyên) |
| `NILM_REJECT_MULT` | `3` | ngưỡng loại bỏ = 3 × khoảng cách TB trong cùng lớp |
| `NILM_TRACK_N` | `200U` | 20 s sau khi bật: bám mức P/Q/h3 của thiết bị vừa bật |
| `NILM_SMPS_P_PER_H3` | `16` | \|ΔP\| (dW) ≤ 16·\|Δh3\| (mA) → nguồn xung, công suất đổi theo tải |
| `NILM_Q_FCORR_K` | `329` | π/10000 · 2^20: bỏ sai số Q do trễ 16 mẫu khác 90° khi f ≠ 50 Hz |
| `NILM_F_NOM_CHZ` | `5000` | 50,00 Hz danh định (không chỉnh) |
| `NILM_F_MIN_CHZ` | `4800` | ngoài 48–52 Hz: f không hợp lệ, không hiệu chỉnh Q |
| `NILM_F_MAX_CHZ` | `5200` |  |
| `NILM_FEAT_MAX` | `65535` | đặc trưng \|ΔP\|, \|ΔQ\|, \|Δh3\| kẹp ở đây (lưu u16) |
| `NILM_TRAIN_MAX` | `64U` | tập học tối đa 64 mẫu … |
| `NILM_CLASS_MAX` | `8U` | … 8 lớp … |
| `NILM_NAME_LEN` | `12U` | … tên ≤ 11 ký tự [a-z0-9_] + '\0' |
| `NILM_LEARN_CLS_MAX` | `6U` | học bằng nút: ≤ 6 lớp … |
| `NILM_LEARN_PER_CLS` | `10U` | … mỗi lớp ≤ 10 mẫu (cũ nhất bị bỏ). Đường upload từ PC vẫn 8 lớp / 64 mẫu |
| `KWH_DT_MAX_MS` | `2000U` | khoảng giữa 2 khung kẹp ở đây (mất khung, quay vòng ms) |
| `KWH_P_MAX_DW` | `65535` | P và mức từng thiết bị kẹp ở đây (6,5535 kW; P·Δt ≤ 65.535 × 2.000 vừa u32) |
| `KWH_BIND_WAIT_S` | `30U` | tập học ít lớp hơn lúc đã gắn: chờ chừng này giây rồi gắn lại (xóa kWh từng thiết bị) |
| `KWH_REC_LEN` | `64U` | bản ghi kWh: 8 B đầu nv_record + 54 B payload + 2 B CRC |
| `KWH_SLOTS` | `16U` | số ô trang 63 (16 × 64 B = 1 KB); ô cuối chừa cho ghi khẩn |
| `KWH_LOCK_MS` | `20U` | T_Storage chờ mutex NILM tối đa khi đóng gói bản ghi kWh (ghi khẩn cần nhanh) |
| `KWH_TICK_MS` | `1000U` | nhịp svc_energy trong T_NILM: RTC, sang ngày/tháng, gắn tập học |
| `KWH_VLOSS_MV` | `110000` | áp lưới dưới mức này (khi đã canh) = mất điện → ghi khẩn |
| `KWH_VARM_MV` | `176000` | canh khi áp ≥ mức này (80 % của 220 V) … |
| `KWH_ARM_FRAMES` | `50U` | … liên tục chừng này khung có VALID (1 s); USB (0 V) không bao giờ canh |
| `TARIFF_LIMIT_KWH_1` | `100U` | bậc 1: 0..100 kWh; bậc 2 tới 200; bậc 3 tới 400; bậc 4 tới 700; bậc 5 trên 700 |
| `TARIFF_LIMIT_KWH_2` | `200U` |  |
| `TARIFF_LIMIT_KWH_3` | `400U` |  |
| `TARIFF_LIMIT_KWH_4` | `700U` |  |
| `TARIFF_PRICE_VND_1` | `1901U` | đồng/kWh, chưa VAT |
| `TARIFF_PRICE_VND_2` | `2289U` |  |
| `TARIFF_PRICE_VND_3` | `2894U` |  |
| `TARIFF_PRICE_VND_4` | `3456U` |  |
| `TARIFF_PRICE_VND_5` | `3844U` |  |
| `TARIFF_VAT_PCT` | `8U` |  |
| `RTC_SEC_MIN` | `820540800U` | 2026-01-01 00:00:00; bộ đếm nhỏ hơn thì coi là chưa đặt giờ |
| `RTC_LSE_TIMEOUT_MS` | `30000U` | chờ LSE khởi động tối đa (tính từ bsp_rtc_init); quá hạn → FAIL, không thử lại |
| `RTC_SPIN_MAX` | `100000U` | lần đọc tối đa khi chờ RSF/RTOFF (≈ 14 ms); bình thường ≤ 3 chu kỳ RTCCLK ≈ 92 µs |
| `NILM_QUEUE_DEPTH` | `4U` | hàng đợi qMeas T_Measure → T_NILM: 4 khung = 80 ms |
| `NILM_WAIT_MS` | `100U` | T_NILM chờ khung tối đa chừng này rồi báo sống |
| `NILM_LOCK_MS` | `50U` | chờ mutex NILM tối đa (T_NILM quá hạn thì bỏ khung) |
| `NILM_LEARN_TIMEOUT_MS` | `60000U` | lệnh learn: không có sự kiện BẬT trong 60 s thì hủy |
| `NILM_EV_RING` | `4U` | vòng sự kiện chờ T_Comm gửi PC (đầy thì bỏ cũ nhất) |
| `NILM_VIEW_RUN` | `4U` | số thiết bị đang chạy chép cho trang OLED |
| `NILM_TRAIN_CHUNK` | `204U` | tập học 612 B lưu thành 3 bản ghi nv_record, mỗi bản 204 B payload |
| `NILM_SAVE_LOCK_MS` | `500U` | T_Storage chờ mutex NILM tối đa chừng này khi ghi tập học |
| `PZEM_ADDR_DEFAULT` | `0xF8U` | địa chỉ chung của PZEM (Modbus) |
| `PZEM_BAUD` | `9600U` |  |

## 6. Ngoại lệ RULE-OK

Không có ngoại lệ nào.

