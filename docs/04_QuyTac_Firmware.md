# Quy tắc firmware NILM

Áp dụng cho code nhóm viết trong `firmware/NILM_FW/App/`.

- Phần CubeMX sinh ra (`Core/`, `Drivers/`, `Middlewares/`) không tính là code nhóm. Chỉ được sửa theo quy tắc A1.
- Bộ kiểm `tools/check_rules.py` chặn build khi có vi phạm.
- Lý do chọn cách làm này nằm ở `docs/superpowers/specs/2026-12-12-firmware-rules-design.md`.

## 1. Đọc nhanh: 6 điều quan trọng nhất

1. **Code mới viết vào `App/`, đúng lớp** (mục 2). Muốn biết một hàm nằm ở file nào, nhìn tiền tố tên hàm:
   ví dụ `svc_meas_start()` nằm trong `services/svc_meas.c`.
2. **Chỉ `bsp/` được gọi HAL.** Các lớp trên gọi qua hàm `bsp_…`.
3. **Không dùng float, malloc, đệ quy, và không chờ vô hạn.**
4. **Hàm có thể lỗi thì trả về `app_err_t`, và bên gọi phải kiểm kết quả.** Mỗi lỗi tăng một bộ đếm. Xem
   bộ đếm bằng lệnh `stat` hoặc trên OLED.
5. **Mỗi file `.h` mở đầu bằng khối 7 trường** (mục 3). `BAN_GIAO.md` được sinh tự động từ các khối này.
6. **Build bằng một lệnh** `py -3.11 -I firmware/NILM_FW/tools/build.py`. Lệnh này chạy bộ kiểm quy tắc,
   biên dịch, kiểm kích thước, rồi sinh `BAN_GIAO.md`.

## 2. Cấu trúc thư mục và các lớp

```
firmware/NILM_FW/
├─ NILM_FW.ioc            cấu hình CubeMX (chân, xung, ngắt, FreeRTOS)
├─ CMakeLists.txt         CubeMX sinh 1 lần; nhóm thêm 1 dòng include(App/app.cmake) trước add_subdirectory
├─ Core/ Drivers/ Middlewares/   CubeMX sinh; chỉ sửa trong USER CODE (A1)
├─ App/
│  ├─ app.cmake           danh sách nguồn App/ và cờ biên dịch chặt (G1)
│  ├─ config/             app_config.h (hằng số), app_tasks.h (bảng task)
│  ├─ common/             mã lỗi, assert, MeasFrame, CRC, định dạng số, khung UART, bản ghi flash, ui_btn (nhận dạng thao tác nút)
│  ├─ bsp/                lớp duy nhất gọi HAL: ADC, UART, I2C, flash, nút/LED, chó canh, lỗi nặng
│  ├─ dsp/                xử lý số nguyên thuần: offset, công suất, tần số, Goertzel, hiệu chuẩn
│  ├─ nilm/               (v2) phát hiện sự kiện, kNN
│  ├─ devices/            driver thiết bị ngoài: OLED SSD1306, PZEM-004T
│  ├─ services/           các task và dịch vụ: đo, giao tiếp, giao diện, lưu trữ, PZEM
│  ├─ app/                khởi động, tạo task, giám sát
│  └─ third_party/        font của stm32-ssd1306 (giữ nguyên bản gốc, không kiểm quy tắc)
├─ tests/host/            test chạy trên PC (MSYS2 GCC)
├─ tools/                 build.py, check_rules.py, size_report.py, host_test.py, gen_handover.py,
│                         cubemx_regen.py, flash.py, toolchain.py (tìm công cụ cho các script trên)
├─ build/                 kết quả build (Debug/, Release/) — xóa được
├─ backup/                bản sao lưu do cubemx_regen.py tạo — xóa được khi không cần
└─ BAN_GIAO.md            sinh sau mỗi lần build — không sửa tay
python/                   công cụ PC: nilm_proto.py, nilm_uart.py, dsp_ref.py
data/                     dữ liệu thu từ mạch
```

| Lớp | Tiền tố file/hàm | Được include/gọi | Ghi chú |
|---|---|---|---|
| config | (tự do) | — | Chỉ có hằng số; không include gì ngoài thư viện chuẩn |
| common | tên module | config | C thuần, thử trên PC |
| bsp | `bsp_` | common, config, HAL | Báo sự kiện từ ngắt lên lớp trên bằng callback do lớp trên đăng ký |
| dsp | `dsp_` | common, config | Không HAL, không RTOS, không biến tĩnh (A7) |
| nilm | `nilm_` | dsp, common, config | Như dsp |
| devices | `dev_` | bsp, common, config, third_party | |
| services | `svc_` | dsp, nilm, devices, bsp, common, config, RTOS | |
| app | `app_` | services, bsp, common, config, RTOS | |

Quy tắc phụ thuộc:

- Lớp dưới không bao giờ include lớp trên.
- Ngắt báo lên trên qua callback. Ví dụ: `svc_meas` đăng ký hàm của mình với `bsp_adc_start(cb)`.
- Đối tượng RTOS được tạo trong `app_main.c`, rồi truyền xuống bằng `svc_…_bind(...)`.

## 3. Đặt tên, đơn vị, khối đầu file

| Loại | Mẫu | Ví dụ |
|---|---|---|
| Hàm | `<module>_<động từ>` | `svc_meas_latest()`, `bsp_adc_start()` |
| Kiểu | `<module>_<tên>_t` | `dsp_frame_out_t` |
| Hằng số, macro | CHỮ_HOA | `MEAS_FS_HZ` |
| Biến cấp file | `static` + `s_` | `static uint32_t s_lost;` |
| Ngoại lệ duy nhất | `MeasFrame` | Giữ tên như docs/00 |

Tên biến mang đơn vị ở hậu tố:

| Hậu tố | Đơn vị |
|---|---|
| `_mV`, `_mA` | milivôn, miliampe |
| `_dW` | 0,1 W |
| `_dvar` | 0,1 var |
| `_cHz` | 0,01 Hz |
| `_ms` | mili giây |
| `_lsb` | đơn vị ADC |
| `_uV`, `_uA` | micro |
| `_x1000` | nhân 1000 |

Số fixed-point ghi rõ số bit phần lẻ: `_q4` (×16), `_q8` (×256), `_q14`, `_q15`.

Mỗi `.h` mở đầu bằng khối sau. Ghi "không" khi một trường không áp dụng:

```c
/* svc_meas.h — Biến mẫu ADC thành MeasFrame mỗi 20 ms
 * Lớp      : services (task T_Measure)
 * Vào/Ra   : 64 cặp mẫu ADC (LSB) → MeasFrame (mV, mA, 0,1 W…)
 * Gọi từ   : T_Measure, khi ngắt DMA báo nửa hoặc đầy bộ đệm
 * Dùng chung: chỉ T_Measure ghi; task khác đọc qua svc_meas_latest()
 * Lỗi      : đếm khung mất, ADC chạm biên (xem bằng lệnh stat)
 * Hằng số  : MEAS_FS_HZ, MEAS_N_PER_FRAME (trong app_config.h)
 * Cách thử : lệnh "replay" + python/dsp_ref.py; lệnh "stat" xem thời gian xử lý */
```

Quy ước chú thích:

- Chú thích trong `App/` viết tiếng Việt có dấu (UTF-8). Chữ hiện trên OLED không dấu, vì font chỉ có ASCII.
  Font 11x18 chỉ còn 14 ký tự `" -.0123456789W"` (cắt ngày 15/12/2026 vì hết flash, `App/devices/dev_font11.c`), chỉ dùng
  cho dòng công suất. Không vẽ chữ khác bằng 11x18: ký tự ngoài tập này hiện ô trống.
  Font 7x10 cũng chỉ còn 44 ký tự `" 0-9 A C H K O U _ a-z"` (cắt ngày 16/12/2026 vì hết flash, `App/devices/dev_font7.c`), chỉ dùng
  cho tên thiết bị, "Khac" và "CHUA HOC". Chữ khác dùng 6x8.
- File CubeMX sinh ra chỉ chứa ký tự ASCII.

## 4. 34 quy tắc

Cột "Kiểm" cho biết cách kiểm:
- **Máy**: `check_rules.py`, trình biên dịch hoặc `size_report.py` tự kiểm và chặn build.
- **Soát**: người viết và người soát tự kiểm bằng mắt.
- **Thử**: chạy lệnh trên mạch thật hoặc test PC.

### A. Cấu trúc

| ID | Quy tắc | Vì sao | Kiểm |
|---|---|---|---|
| A1 | Code tự viết chỉ nằm ở `App/`. File CubeMX sinh ra chỉ được sửa trong vùng `USER CODE`: tối đa 3 dòng mỗi chỗ, chỉ để include header App/ hoặc gọi hàm App/, chỉ ký tự ASCII | CubeMX sinh lại sẽ xóa mọi thứ ngoài vùng USER CODE. Code nằm rải trong file sinh thì người nhận bàn giao không tìm thấy | Máy (so với `tools/usercode_baseline.json`) |
| A2 | Chỉ include lớp dưới (bảng mục 2). dsp/nilm không include HAL hay RTOS. Không dùng `<stdio.h>`, `<stdlib.h>`, `<math.h>` | Sửa lớp trên không làm hỏng lớp dưới. dsp/nilm là C thuần nên thử được trên PC | Máy |
| A3 | Chỉ `bsp/` gọi HAL và định nghĩa HAL callback. Mỗi callback dùng chung (ví dụ `HAL_UART_TxCpltCallback`) được định nghĩa đúng 1 lần, rồi chia việc theo instance | Callback HAL là hàm weak. Định nghĩa 2 lần thì hoặc lỗi link, hoặc một bản lặng lẽ thắng bản kia | Máy |
| A4 | Mỗi module là một cặp `.h`/`.c` cùng tên, có tiền tố theo lớp. Hàm public bắt đầu bằng tên module. Phần riêng của file khai `static`. Biến cấp file là `static s_…` | Nhìn tên hàm biết ngay file chứa nó. `static` ngăn module khác chạm vào trạng thái | Máy |
| A5 | Hằng số chỉnh được (tần số lấy mẫu, ngưỡng, hệ số mặc định…) chỉ nằm trong `config/app_config.h`, ghi kèm đơn vị và nguồn. Hằng số cố định của giao thức hay phần cứng được đặt tên bằng `#define` trong header module, ghi nguồn. Không có số ma thuật | Chỉnh ở 1 chỗ. Người nhận bàn giao biết số đó từ đâu ra | Soát |
| A6 | Mỗi `.h` có khối đầu file 7 trường. Mỗi hàm public có chú thích ngay phía trên | `BAN_GIAO.md` sinh từ các khối này, nên tài liệu không lệch code | Máy |
| A7 | dsp/nilm không có biến tĩnh. Trạng thái nằm trong struct do bên gọi giữ và truyền vào | Cùng một hàm dùng được cho đo thật, cho `replay` và cho test PC, không lẫn trạng thái | Máy |

### B. Kiểu và số học

| ID | Quy tắc | Vì sao | Kiểm |
|---|---|---|---|
| B1 | Dùng kiểu cố định độ rộng (`uint8_t`…`int64_t`, `bool`, `size_t`). Không trộn số có dấu với không dấu. Tên biến mang đơn vị (mục 3) | `int` mang nghĩa khác nhau giữa các máy. Đơn vị trong tên chặn lỗi nhân nhầm hệ số | Máy (kiểu, `-Wsign-compare`) + Soát (đơn vị) |
| B2 | Không dùng float/double. Dùng fixed-point và ghi Q trong tên | Cortex-M3 không có FPU: phép số thực chạy giả lập, chậm và tốn flash | Máy (mã nguồn, và ELF không được có `__aeabi_f*`/`__aeabi_d*`) |
| B3 | Ép lên kiểu rộng trước khi nhân, ví dụ `(int64_t)a * b`. Ghi giá trị lớn nhất có thể trong chú thích. Dùng `_Static_assert` cho giới hạn biết trước. Kiểm mẫu số khác 0 trước khi chia | Tràn số nguyên không báo lỗi, chỉ cho ra số sai | Máy (`-Wconversion` ở dsp/nilm) + Soát |

### C. Bộ nhớ

| ID | Quy tắc | Vì sao | Kiểm |
|---|---|---|---|
| C1 | Không malloc/free. Task, hàng đợi, mutex được tạo tĩnh, chỉ trong `app/app_main.c`, trước khi scheduler chạy | Chỉ có 20 KB RAM. Cấp phát động có thể hết bộ nhớ sau nhiều giờ chạy | Máy (mã nguồn, và ELF không có `malloc`) |
| C2 | Không đệ quy, không mảng độ dài biến đổi (VLA). Mỗi hàm dùng tối đa 256 B ngăn xếp | Ngăn xếp mỗi task chỉ vài trăm byte. Tràn ngăn xếp ghi đè lên dữ liệu khác | Máy (`-Wvla`, `-Wstack-usage=256`, đồ thị gọi `.ci`) |
| C3 | Chỉ số mảng tính ra, hoặc đến từ bên ngoài (UART, flash), phải được kiểm biên trước khi dùng. Vòng lặp có cận trên cố định | GCC không bắt được ghi tràn mảng (đã thử: lỗi `k <= n` không bị báo) | Soát |
| C4 | Image ≤ 60 KB và kết thúc trước 0x0800F000 (4 trang cuối dành để lưu dữ liệu). RAM tĩnh ≤ 19 KB (nâng từ 56 KB / 16 KB ngày 14/12/2026 cho NILM v2, người dùng duyệt). Mỗi task còn dư ≥ 25 % ngăn xếp | Chừa chỗ cho v2 và cho lưu trữ | Máy (`size_report.py`) + Thử (lệnh `stat stk`) |

### D. Đồng thời (RTOS và ngắt)

| ID | Quy tắc | Vì sao | Kiểm |
|---|---|---|---|
| D1 | Hàm ngắt chỉ đọc cờ, chép ít dữ liệu, báo cho task (thread flag) rồi thoát. Chỉ bật ngắt ngoại vi sau khi task nhận đã tồn tại | Ngắt dài làm trễ mọi thứ. Ngắt đến trước khi có task thì lời báo rơi vào chỗ trống | Soát |
| D2 | Dữ liệu chỉ đi qua các kênh đã khai báo (mục 6). Mỗi ngoại vi có đúng 1 task làm chủ. Hàm chỉ đọc bộ đếm/thanh ghi (`bsp_*_error_count`, `bsp_adc_isr_count`, `bsp_adc_read_regs`, `bsp_uart_pc_errors`) ai cũng gọi được | Hai task cùng ghi một UART sẽ trộn byte vào nhau | Soát + Máy (chỉ module chủ được gọi bsp tương ứng) |
| D3 | Ngắt có gọi hàm RTOS phải có mức ưu tiên ≥ 5 (đặt trong `.ioc`). Ưu tiên task chỉ khai báo trong `config/app_tasks.h`. `configASSERT` bật và gọi vào App | FreeRTOS cấm gọi API từ ngắt có mức nhỏ hơn configMAX_SYSCALL_INTERRUPT_PRIORITY. Vi phạm gây treo ngẫu nhiên, rất khó tìm | Máy (`.ioc`, mã nguồn, FreeRTOSConfig.h) |
| D4 | Không chờ vô hạn (`osWaitForever`, `portMAX_DELAY`, `HAL_MAX_DELAY`). Mọi lần chờ có thời hạn và có xử lý khi hết hạn. Không dùng `HAL_Delay` sau khi scheduler chạy. Task định kỳ dùng `osDelayUntil` | Một thiết bị không trả lời không được làm treo cả hệ | Máy + Soát |
| D5 | T_Measure xử lý một khung dưới 20 ms, đo bằng bộ đếm chu kỳ DWT. Lệnh `stat` báo giá trị lớn nhất | Chậm hơn 20 ms là mất khung | Thử |

### E. Lỗi

| ID | Quy tắc | Vì sao | Kiểm |
|---|---|---|---|
| E1 | Hàm có thể lỗi thì trả `app_err_t` và khai `APP_MUST_CHECK`; bỏ qua kết quả thì trình biên dịch báo. Kết quả HAL luôn được kiểm. Muốn cố ý bỏ qua thì viết `(void)` và ghi lý do trên cùng dòng | Lỗi bị bỏ qua là lỗi không bao giờ được biết | Máy |
| E2 | Không có lỗi im lặng. Mỗi lỗi tăng một bộ đếm, xem được bằng lệnh `stat` và trên trang HỆ THỐNG của OLED | Khi demo có sự cố, nhìn bộ đếm biết ngay chỗ hỏng | Soát + Thử |
| E3 | Khi assert sai, HardFault hoặc tràn ngăn xếp: ghi nguyên nhân vào thanh ghi backup (giữ qua reset) rồi reset. Lúc khởi động in phiên bản và nguyên nhân của lần trước | Biết vì sao máy đã khởi động lại | Thử (`test assert`, `test hardfault`) |
| E4 | Chó canh IWDG khoảng 2 s. Chỉ "cho ăn" khi mọi task đều đã báo còn sống | Một task treo cũng phải dẫn tới reset | Thử (`test wdg`) |
| E5 | Dữ liệu từ ngoài (UART, PZEM, flash) phải được kiểm độ dài, CRC và dải giá trị trước khi dùng | Dây lỏng, nhiễu hoặc flash trắng không được làm hỏng số đo | Soát + Thử |

### F. Ngoại vi STM32F103

| ID | Quy tắc | Vì sao | Kiểm |
|---|---|---|---|
| F1 | ADC kép: hiệu chuẩn khi ADC đang tắt; ADC2 dùng kích bằng phần mềm; lấy mẫu 71,5 chu kỳ; xung ADC 12 MHz. Lệnh `reg` in thanh ghi để đối chiếu | `HAL_ADCEx_MultiModeStart_DMA` báo lỗi nếu ADC2 không kích bằng phần mềm (đã đọc mã HAL 1.1.10) | Thử |
| F2 | DMA vòng: chỉ đọc nửa bộ đệm vừa đầy; đếm khung mất bằng số thứ tự | Đọc nhầm nửa đang ghi sẽ trộn hai khung | Thử |
| F3 (đã làm 15/12) | Xóa một trang flash làm CPU dừng 20–40 ms. Chỉ T_Storage được xóa, và phải bù năng lượng cho khoảng dừng đó. `bsp_flash` chỉ ghi vào 4 trang cuối | Ghi nhầm vùng chương trình làm hỏng firmware | Máy (chỉ `bsp_flash.c` dùng HAL_FLASH; chỉ `svc_storage` gọi bsp_flash) + Thử |
| F4 | Lệnh I2C có thời hạn. Gỡ kẹt bus khi cờ BUSY bị treo (errata ES096 của STM32F103) | Không có OLED hoặc OLED lỗi thì máy vẫn phải đo | Thử |
| F5 | `.ioc` khớp bảng chân trong CLAUDE.md. HAL timebase là TIM4, để SysTick cho FreeRTOS | Sai chân thì mạch in đã ủi không dùng được | Máy |
| F6 (đã làm 15/12, `bsp_rtc`) | RTC dùng bộ đếm 32 bit làm số giây, không dùng hàm ngày tháng của HAL F1 | HAL F1 giữ ngày trong RAM nên mất ngày khi reset | Thử |

### G. Công cụ và quy trình

| ID | Quy tắc | Vì sao | Kiểm |
|---|---|---|---|
| G1 | App/ biên dịch với `-Wall -Wextra -Werror` cộng các cờ mở rộng (mục 7). dsp/nilm thêm `-Wconversion -Wsign-conversion` | Cảnh báo là lỗi | Máy |
| G2 | Build bằng một lệnh: `py -3.11 -I firmware/NILM_FW/tools/build.py`. Trước khi bàn giao chạy thêm `--analyze` (`-fanalyzer`) | Mọi người build giống nhau. `-fanalyzer` bắt được con trỏ NULL (đã thử) | Máy |
| G3 | dsp/nilm được thử bằng `replay`, so với mô hình Python `python/dsp_ref.py`; kết quả phải khớp từng bit | Mô hình Python là đặc tả chạy được (Lecture 03) | Thử |
| G4 | Khi đổi `MeasFrame`, bản ghi flash hoặc giao thức UART, phải cập nhật cùng lúc docs/00, `python/` và số phiên bản giao diện | Mạch và PC phải hiểu nhau | Soát |

Nguồn tham khảo:

- BARR-C:2018 (Embedded C Coding Standard): đặt tên, kiểu cố định độ rộng, `static`.
- "The Power of 10" (Holzmann, NASA/JPL 2006): không đệ quy, vòng lặp có cận, không cấp phát động, kiểm kết quả.
- MISRA C:2012: chỉ tham khảo.
- Tài liệu ST:
  - RM0008: ADC kép, DMA, IWDG, BKP.
  - Datasheet STM32F103x8: thời gian xóa trang 20–40 ms.
  - Errata ES096: cờ BUSY của I2C.
  - Mã nguồn HAL F1 1.1.10.
- Tài liệu FreeRTOS về ưu tiên ngắt trên Cortex-M và kiểm tràn ngăn xếp.
- Bài giảng L10 của môn học: task và ưu tiên.

## 5. Ngoại lệ

Khi buộc phải làm khác một quy tắc (ví dụ dùng kiểu của API HAL), ghi trên cùng dòng:

```c
int32_t x = (int32_t)hal_value;   /* RULE-OK(B1): API HAL trả int */
```

Một dòng chỉ chứa chú thích `RULE-OK` thì có hiệu lực cho dòng ngay dưới nó.

- Thiếu lý do thì bộ kiểm báo R0.
- Mọi ngoại lệ được liệt kê trong `BAN_GIAO.md`, để người soát xem từng cái.
- Không dùng ngoại lệ cho A1 và C1.

## 6. Task và kênh dữ liệu (bản v1, thêm T_NILM ngày 14/12/2026)

| Task | Module | Ưu tiên (app_tasks.h) | Chạy khi | Làm chủ |
|---|---|---|---|---|
| T_Super | app_supervisor | Cao (High) | 500 ms | IWDG, LED |
| T_Measure | svc_meas | Trên trung bình (AboveNormal) | Ngắt DMA (20 ms) | ADC, DMA kênh 1 |
| T_Comm | svc_comm (+ svc_cli, svc_capture) | Trung bình (Normal) | Byte UART đến, có khung luồng, hoặc 20 ms | USART1 |
| T_NILM | svc_nilm | Trung bình (Normal) | Có khung trong qMeas (20 ms), hoặc 100 ms để báo sống | Tập học, kNN, trạng thái Nilm (sau mutex NILM) |
| T_Pzem | svc_pzem | Dưới trung bình (BelowNormal) | 1 s; chỉ hỏi PZEM khi `pzem on` | USART3 |
| T_UI | svc_ui | Thấp (Low) | 200 ms, hoặc khi bấm nút | I2C1 (OLED) |
| T_Storage | svc_storage | Thấp (Low) | Khi có yêu cầu lưu (thức mỗi 500 ms để báo sống) | Flash |

T_Super cao nhất: nó chạy vài µs mỗi 500 ms, và vẫn chạy được khi một task khác chiếm CPU, nên ghi được tên task
bị bỏ đói trước khi reset. Bảng đầy đủ (ngăn xếp, hàm vào) sinh trong `BAN_GIAO.md`.

Các kênh:

- Cờ DMA → T_Measure.
- Ô "khung mới nhất": T_Measure ghi; T_UI và T_Comm đọc qua `svc_meas_latest()`.
- Hàng đợi qStream (MeasFrame) → T_Comm.
- Hàng đợi qMeas (MeasFrame, 4 khung) → T_NILM. T_Measure gửi mọi khung, không chờ; đầy thì bỏ khung, đếm ở
  `nilm_drop` của lệnh "stat".
- Mutex NILM (kế thừa ưu tiên, tạo tĩnh trong app_main): giữ tập học, kNN, trạng thái Nilm, vòng sự kiện và trạng
  thái điện năng của `svc_energy` (kWh, tiền, kỳ, giờ chờ đặt).
  T_Comm (lệnh CLI), T_UI và T_Storage chỉ đụng tới chúng qua các hàm `svc_nilm_*` và `svc_energy_*`
  (đọc bằng `svc_energy_sum`, `svc_energy_dev`), mỗi hàm khóa tối đa 50 ms.
- RTC: sau khởi động chỉ T_NILM đụng (qua `svc_energy_tick_locked`, mỗi nhịp 1 s). Lệnh `time` chỉ gửi giờ
  chờ đặt cho T_NILM, không ghi RTC trực tiếp. `bsp_rtc_init` không chờ LSE, trạng thái `rtc=OFF|START|RUN|FAIL`.
- Vòng sự kiện NILM (4 × `proto_nilm_ev_t`, trong svc_nilm) → T_Comm qua `svc_nilm_pop_event()`.
- Ảnh chụp thiết bị đang chạy → T_UI qua `svc_nilm_view()`.
- Hằng số hiệu chuẩn: chép trong vùng tới hạn qua `svc_calib_get()`.
- Hàng đợi yêu cầu lưu → T_Storage. Ngoài hiệu chuẩn và tập học còn có:
  - Người gửi: T_Comm (lệnh `cal save`, `nilm save`, `kwh save`), T_UI (`svc_storage_request_save_nilm` khi xong
    LẤY MẪU có mẫu mới, hoặc sau khi giữ 2 nút xóa tập học; từ v1.2), T_NILM (`REQ_KWH` qua `svc_energy`), T_Measure
    (`REQ_KWH_URGENT`).
  - `REQ_KWH`: ghi bắt buộc, luôn ghi (sang kỳ, gắn lại tập học, lệnh `kwh save`, `kwh reset`). Bị hoãn hoặc hỏng thì
    T_Storage thử lại mỗi vòng (≤ 500 ms) tới khi xong.
  - `REQ_KWH_URGENT`: ghi khẩn khi `dsp_vloss` báo mất sóng áp, do `svc_meas` gửi. Ghi vào ô trắng của trang 63, không
    xóa; bỏ qua nếu payload không đổi.
  - Ghi 10 phút một lần không phải yêu cầu trong hàng đợi: đó là hẹn giờ `STORAGE_PERIOD_MS` trong T_Storage, và bỏ
    qua khi CRC payload không đổi.
  - T_Storage chỉ xóa trang 63 khi `svc_meas_mains_ok()` (cờ "đã canh" của `dsp_vloss`, chỉ T_Measure ghi, đọc 1 byte
    không khóa) báo điện lưới ổn định; chưa ổn định thì hoãn. Ô cuối đã dùng (sau ghi khẩn vào ô 15) thì T_Storage
    ghi bù trong vòng lặp khi điện ổn định, không làm lúc khởi động.
- Cờ nút bấm → T_UI.
- Báo sống (`alive_beat`) → T_Super.
- Lưu kWh theo thiết bị (T_Storage 10 phút, ghi khẩn khi mất điện): đã làm 15/12/2026 (v1.1).

## 7. Build và kiểm tra

| Việc | Lệnh (chạy ở thư mục gốc dự án) |
|---|---|
| Build Debug (`-Os -g3`, từ 14/12/2026) | `py -3.11 -I firmware/NILM_FW/tools/build.py` |
| Build Release (`-Os`) | `py -3.11 -I firmware/NILM_FW/tools/build.py --preset Release` |
| Build kèm phân tích tĩnh | `py -3.11 -I firmware/NILM_FW/tools/build.py --analyze` |
| Chỉ kiểm quy tắc | `py -3.11 -I firmware/NILM_FW/tools/check_rules.py` |
| Test C trên PC | `py -3.11 -I firmware/NILM_FW/tools/host_test.py` |
| Test công cụ và Python | `py -3.11 -I -m unittest discover -s firmware/NILM_FW/tools/tests`, và `-s python/tests` |
| Nạp chip (đọc chip ID trước) | `py -3.11 -I firmware/NILM_FW/tools/flash.py` |
| Sinh lại code CubeMX (mục 8) | `py -3.11 -I firmware/NILM_FW/tools/cubemx_regen.py` |

Cờ biên dịch cho App/ (đặt trong `App/app.cmake`):

- Mọi lớp: `-Wall -Wextra -Werror -Wshadow -Wdouble-promotion -Wformat=2 -Wundef -Wstrict-prototypes
  -Wmissing-prototypes -Wvla -Wstack-usage=256 -Wnull-dereference -Wpointer-arith -Wwrite-strings`
  và `-fcallgraph-info=su`.
- dsp/nilm thêm `-Wconversion -Wsign-conversion`.

Trình biên dịch:

- Firmware: arm-none-eabi-gcc 14.3 đi kèm STM32CubeIDE 2.3.0.
- Test PC: MSYS2 GCC 15.2 ở `C:\msys64\ucrt64\bin`. Thư mục này không nằm trong PATH; `host_test.py` tự tìm.
- Các script tự tìm công cụ (`tools/toolchain.py`) theo thứ tự: biến môi trường (`NILM_ARM_BIN`, `NILM_CMAKE`,
  `NILM_NINJA`, `NILM_HOST_GCC`, `NILM_CUBEMX`) → PATH → thư mục cài quen thuộc. Chỉ cần cài STM32CubeIDE
  là đủ gcc, cmake 4.4 và ninja (nằm trong `plugins/` của CubeIDE). Đặt biến môi trường sai thì script báo lỗi,
  không tự chuyển sang bản khác.
- Code CubeMX/HAL/FreeRTOS giữ cờ của CubeMX. Cảnh báo ở đó không chặn build nhưng `build.py` đếm và in ra.

## 8. Bàn giao: đọc gì, sửa thế nào

**Người mới đọc theo thứ tự:**

1. Mục 1–3 của file này.
2. `BAN_GIAO.md`: bảng module, hàm, task, hằng số, ngoại lệ.
3. `App/config/app_tasks.h` và `App/app/app_main.c`: hệ khởi động thế nào.
4. Đường đi của một khung đo: `bsp_adc` → `svc_meas` → `dsp_frame` → `dsp_calib` → `MeasFrame` → `svc_ui` / `svc_comm`.

**Thêm một module:**

1. Chọn lớp theo bảng mục 2.
2. Tạo cặp `.h`/`.c` có tiền tố đúng, chép khối đầu file mẫu ở mục 3.
3. Thêm file `.c` vào `App/app.cmake`. Nếu là C thuần thì thêm test vào `tests/host/`.
4. Build. Sửa cho tới khi bộ kiểm và trình biên dịch không còn báo.

**Sửa cấu hình CubeMX (chân, ngắt, xung):**

1. Đóng mọi trình soạn thảo đang mở file trong `Core/`.
2. Mở `NILM_FW.ioc` bằng CubeMX, sửa, lưu. Không bấm Generate trong GUI (lỡ bấm thì vẫn làm tiếp bước 3).
3. Chạy `py -3.11 -I firmware/NILM_FW/tools/cubemx_regen.py`. Script này:
   - sao lưu cả thư mục firmware (trừ `build/`) vào `backup/cubemx_<thời gian>/`;
   - sinh code bằng CubeMX dòng lệnh, đọc nhật ký, kiểm đủ file và CMakeLists không có đường dẫn tuyệt đối;
   - cập nhật baseline: phần ngoài USER CODE theo code mới, nội dung gốc của các vùng USER CODE giữ nguyên,
     nên các móc vẫn bị A1 kiểm;
   - chạy `check_rules.py`.
4. Nếu bước 3 báo A1 thì móc USER CODE đã mất hoặc sai: sửa theo thông báo, hoặc chép lại từ `backup/`.
   Sau đó build.

Không chạy `check_rules.py --baseline` khi đã có móc: lệnh đó coi nội dung hiện tại là code gốc của CubeMX,
nên A1 không còn kiểm các móc nữa. `--baseline` chỉ dùng một lần, ngay sau khi tạo project.

**Khi build báo vi phạm quy tắc:**

- Đọc mã quy tắc (ví dụ `A3`) và tra bảng mục 4.
- Sửa code. Chỉ dùng `RULE-OK` khi không còn cách khác, và phải ghi lý do.

## 9. Giao thức UART (tóm tắt)

Chi tiết nằm ở `App/common/proto.h` và `BAN_GIAO.md`.

- Tốc độ mặc định 115200 8N1. Có thể đổi bằng lệnh `baud`.
- **Lệnh dạng chữ:** mỗi dòng tối đa 64 ký tự, kết thúc bằng `\n`. Trả lời `OK …` hoặc `ERR <mã> <tên>`.
  Gõ `help` để xem danh sách lệnh.
- **Khung nhị phân:** `A5 5A | loại u8 | dài u16 LE | stt u16 LE | dữ liệu | CRC16-MODBUS LE`. CRC tính từ
  byte loại tới hết dữ liệu.
  - Lệnh chữ chỉ dùng ký tự ASCII, nên byte `A5` luôn đánh dấu đầu một khung nhị phân.
  - Các loại khung:
    - `01` MEAS: 32 B MeasFrame (khi `stream on`).
    - `02` CAPTURE: 64 cặp mẫu thô u32; lệnh `cap` gửi 8 khung liền (stt 0..7 = 512 cặp, 160 ms).
    - `03` REPLAY_IN: PC gửi 64 cặp {u16 áp, u16 dòng}; stt = 0 khởi tạo lại bộ DSP replay.
    - `04` REPLAY_OUT: 84 B = kết quả DSP 52 B + MeasFrame 32 B (bố cục ở `proto.h`, `dsp_frame_pack_replay`).
    - `05` NILM_EV: 32 B `proto_nilm_ev_t`, một sự kiện BẬT/TẮT của NILM (khi `stream on`; stt = số thứ tự sự
      kiện). Bật luồng thì sự kiện cũ trong vòng sự kiện bị bỏ.
- Công cụ PC: `python/nilm_uart.py` (`ports cmd stream capture replay fuzz`), `python/nilm_proto.py`.
