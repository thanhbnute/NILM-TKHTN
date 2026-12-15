# App/app.cmake — Nguồn, đường dẫn include và cờ biên dịch của code nhóm (App/)
#
# CMakeLists.txt gốc include file này bằng ĐÚNG MỘT DÒNG, đặt sau add_executable() và TRƯỚC
# add_subdirectory(cmake/stm32cubemx). Thư mục con nhận bản sao biến và tùy chọn biên dịch tại lúc
# add_subdirectory, nên -Os và -fmacro-prefix-map ở dưới áp cho cả HAL và FreeRTOS.
#
# Thêm file .c mới: ghi vào danh sách của lớp tương ứng (liệt kê tường minh, không glob, để file đặt
# nhầm chỗ không âm thầm được biên dịch).
#
# Cờ cảnh báo theo docs/04 mục 7 (quy tắc G1). Code CubeMX (Core/, Drivers/, Middlewares/) giữ cờ của CubeMX.

# Debug dùng -Os -g3 thay cho -O0 của file toolchain: image bằng bản Release (14/12/2026: -Og ra 61.648 B, đè trang
# flash 60; -Os ra 55.212 B), vẫn có thông tin gỡ lỗi, -Wstack-usage đo đúng bản nạp. Đổi lại: bước từng dòng
# trong debugger hay nhảy, một số biến cục bộ báo "optimized out" (người dùng duyệt 14/12/2026).
set(CMAKE_C_FLAGS_DEBUG "-Os -g3")
# __FILE__ (configASSERT) thành đường dẫn tương đối: chuỗi ngắn hơn, không phụ thuộc thư mục máy build.
# add_compile_options chỉ áp cho target tạo SAU dòng này, nên target chính (tạo trước) phải thêm riêng.
add_compile_options(-fmacro-prefix-map=${CMAKE_SOURCE_DIR}/=)
target_compile_options(${CMAKE_PROJECT_NAME} PRIVATE -fmacro-prefix-map=${CMAKE_SOURCE_DIR}/=)

option(APP_ANALYZE "Thêm -fanalyzer cho App/ (chậm; chạy trước khi bàn giao, quy tắc G2)" OFF)

set(APP_DIR ${CMAKE_CURRENT_LIST_DIR})

# ---- Nguồn theo lớp (lớp dưới trước) -----------------------------------------------------------
set(APP_SRC_COMMON
    ${APP_DIR}/common/alive.c
    ${APP_DIR}/common/app_assert.c
    ${APP_DIR}/common/app_err.c
    ${APP_DIR}/common/civil.c
    ${APP_DIR}/common/cli_args.c
    ${APP_DIR}/common/crc16.c
    ${APP_DIR}/common/fmt.c
    ${APP_DIR}/common/nv_log.c
    ${APP_DIR}/common/nv_record.c
    ${APP_DIR}/common/proto.c
    ${APP_DIR}/common/ui_btn.c
)
set(APP_SRC_BSP
    ${APP_DIR}/bsp/bsp_adc.c
    ${APP_DIR}/bsp/bsp_fault.c
    ${APP_DIR}/bsp/bsp_flash.c
    ${APP_DIR}/bsp/bsp_i2c.c
    ${APP_DIR}/bsp/bsp_io.c
    ${APP_DIR}/bsp/bsp_rtc.c
    ${APP_DIR}/bsp/bsp_sys.c
    ${APP_DIR}/bsp/bsp_uart.c
    ${APP_DIR}/bsp/bsp_wdg.c
)
set(APP_SRC_DSP
    ${APP_DIR}/dsp/dsp_calib.c
    ${APP_DIR}/dsp/dsp_frame.c
    ${APP_DIR}/dsp/dsp_freq.c
    ${APP_DIR}/dsp/dsp_goertzel.c
    ${APP_DIR}/dsp/dsp_isqrt.c
    ${APP_DIR}/dsp/dsp_offset.c
    ${APP_DIR}/dsp/dsp_power.c
    ${APP_DIR}/dsp/dsp_vloss.c
)
set(APP_SRC_NILM
    ${APP_DIR}/nilm/nilm_core.c
    ${APP_DIR}/nilm/nilm_dec.c
    ${APP_DIR}/nilm/nilm_det.c
    ${APP_DIR}/nilm/nilm_energy.c
    ${APP_DIR}/nilm/nilm_knn.c
    ${APP_DIR}/nilm/nilm_tariff.c
    ${APP_DIR}/nilm/nilm_train.c
)
set(APP_SRC_DEVICES
    ${APP_DIR}/devices/dev_pzem.c
    ${APP_DIR}/devices/dev_font11.c
    ${APP_DIR}/devices/dev_font7.c
    ${APP_DIR}/devices/dev_ssd1306.c
)
set(APP_SRC_THIRD_PARTY
    ${APP_DIR}/third_party/ssd1306_fonts/ssd1306_fonts.c
)
set(APP_SRC_SERVICES
    ${APP_DIR}/services/svc_calib.c
    ${APP_DIR}/services/svc_capture.c
    ${APP_DIR}/services/svc_cli.c
    ${APP_DIR}/services/svc_comm.c
    ${APP_DIR}/services/svc_energy.c
    ${APP_DIR}/services/svc_meas.c
    ${APP_DIR}/services/svc_nilm.c
    ${APP_DIR}/services/svc_pzem.c
    ${APP_DIR}/services/svc_storage.c
    ${APP_DIR}/services/svc_ui.c
)
set(APP_SRC_APP
    ${APP_DIR}/app/app_main.c
    ${APP_DIR}/app/app_supervisor.c
)

set(APP_INCLUDE_DIRS
    ${APP_DIR}/config
    ${APP_DIR}/common
    ${APP_DIR}/bsp
    ${APP_DIR}/dsp
    ${APP_DIR}/nilm
    ${APP_DIR}/devices
    ${APP_DIR}/services
    ${APP_DIR}/app
    ${APP_DIR}/third_party/ssd1306_fonts
)

# ---- Cờ ------------------------------------------------------------------------------------------
set(APP_WARN
    -Wall -Wextra -Werror -Wshadow -Wdouble-promotion -Wformat=2 -Wundef -Wstrict-prototypes
    -Wmissing-prototypes -Wvla -Wstack-usage=256 -Wnull-dereference -Wpointer-arith -Wwrite-strings
    -fcallgraph-info=su
)
set(APP_WARN_MATH -Wconversion -Wsign-conversion)    # thêm cho dsp/ và nilm/ (quy tắc B3)

# ---- Thư viện đối tượng của App/ -----------------------------------------------------------------
add_library(nilm_app OBJECT
    ${APP_SRC_COMMON} ${APP_SRC_BSP} ${APP_SRC_DSP} ${APP_SRC_NILM} ${APP_SRC_DEVICES}
    ${APP_SRC_THIRD_PARTY} ${APP_SRC_SERVICES} ${APP_SRC_APP}
)
# PUBLIC: main.c, freertos.c (móc USER CODE) cũng thấy header App/.
target_include_directories(nilm_app PUBLIC ${APP_INCLUDE_DIRS})
# Header CubeMX/HAL/CMSIS/FreeRTOS là SYSTEM đối với App/: cờ cảnh báo chặt không soi vào bên trong chúng.
# Lấy thẳng từ target stm32cubemx (tạo sau, trong thư mục con) nên tự theo khi CubeMX thêm đường dẫn.
target_include_directories(nilm_app SYSTEM PRIVATE $<TARGET_PROPERTY:stm32cubemx,INTERFACE_INCLUDE_DIRECTORIES>)
target_compile_definitions(nilm_app PRIVATE $<TARGET_PROPERTY:stm32cubemx,INTERFACE_COMPILE_DEFINITIONS>)
target_compile_options(nilm_app PRIVATE ${APP_WARN})
if(APP_SRC_DSP OR APP_SRC_NILM)
    set_source_files_properties(${APP_SRC_DSP} ${APP_SRC_NILM} PROPERTIES COMPILE_OPTIONS "${APP_WARN_MATH}")
endif()
if(APP_ANALYZE)
    target_compile_options(nilm_app PRIVATE -fanalyzer)
endif()

# Cú pháp "trơn" (không PRIVATE/PUBLIC) vì CMakeLists.txt gốc của CubeMX dùng cú pháp trơn cho cùng target.
target_link_libraries(${CMAKE_PROJECT_NAME} nilm_app)
