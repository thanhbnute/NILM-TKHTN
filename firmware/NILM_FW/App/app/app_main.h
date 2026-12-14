/* app_main.h — Điểm nối duy nhất giữa code CubeMX (Core/) và code nhóm (App/)
 * Lớp      : app
 * Vào/Ra   : không
 * Gọi từ   : main.c (USER CODE 2, Error_Handler_Debug), freertos.c (RTOS_THREADS, StartDefaultTask, USER CODE 4/5),
 *            FreeRTOSConfig.h (configASSERT, USER CODE 1 — khai báo lại nguyên mẫu, xem ghi chú dưới)
 * Dùng chung: không
 * Lỗi      : lỗi nặng (Error_Handler của CubeMX, assert RTOS, tràn ngăn xếp, hết heap RTOS) dừng hẳn máy;
 *            IWDG (≈ 2 s) reset lại. Task 5/7 thêm ghi nguyên nhân vào thanh ghi backup (E3)
 * Hằng số  : không
 * Cách thử : build.py (check_rules A1 kiểm các móc USER CODE); trên mạch: lệnh "test assert" (Task 7)
 *
 * Ghi chú: header này chỉ include <stdint.h>. FreeRTOSConfig.h khai báo lại app_main_on_rtos_assert() để
 * không phải include header App/ vào nhân RTOS; app_main.c thấy cả hai khai báo nên trình biên dịch
 * bắt được nếu chúng lệch nhau. */
#ifndef APP_MAIN_H
#define APP_MAIN_H

#include <stdint.h>

/* Khởi tạo phần App/ trước khi có RTOS: bsp, thiết bị, đọc hiệu chuẩn.
 * Gọi 1 lần từ main.c sau các MX_xxx_Init(), trước osKernelInitialize(). */
void app_main_init(void);

/* Tạo mọi task, hàng đợi, mutex (tĩnh) theo config/app_tasks.h.
 * Gọi 1 lần từ MX_FREERTOS_Init(), trước osKernelStart(). */
void app_main_create_tasks(void);

/* Thân của defaultTask mà CubeMX luôn tạo: task này không làm gì, tự kết thúc ngay để trả RAM. */
__attribute__((noreturn)) void app_main_default_task(void);

/* Error_Handler() của CubeMX: một hàm HAL khởi tạo trả lỗi. Không trở về. */
__attribute__((noreturn)) void app_main_on_cube_error(void);

/* configASSERT của FreeRTOS sai. file/line: vị trí assert (đường dẫn tương đối nhờ -fmacro-prefix-map). */
__attribute__((noreturn)) void app_main_on_rtos_assert(const char *file, uint32_t line);

/* Hook tràn ngăn xếp của FreeRTOS (configCHECK_FOR_STACK_OVERFLOW = 2). task_name: tên task bị tràn. */
__attribute__((noreturn)) void app_main_on_stack_overflow(const char *task_name);

/* Hook hết heap của FreeRTOS (configUSE_MALLOC_FAILED_HOOK = 1). Chỉ defaultTask dùng heap. */
__attribute__((noreturn)) void app_main_on_malloc_failed(void);

#endif /* APP_MAIN_H */
