/* bsp_fault.h — Nguyên nhân reset (RCC->CSR) và bản ghi lỗi nặng trong thanh ghi backup BKP DR1–DR10
 * Lớp      : bsp
 * Vào/Ra   : lỗi nặng (HardFault, assert, tràn ngăn xếp, hết heap, lỗi CubeMX, configASSERT, task treo)
 *            → ghi BKP (còn qua reset nhờ pin CR2032 ở VBAT) → reset; lần khởi động sau đọc lại
 * Gọi từ   : app_main (bsp_fault_init lúc khởi động, các móc lỗi của CubeMX/FreeRTOS), app_supervisor (task treo),
 *            HardFault_Handler, APP_ASSERT (qua app_assert_set_handler)
 * Dùng chung: ghi BKP chỉ ngay trước reset; đọc 1 lần lúc khởi động
 * Lỗi      : không (đây là đường xử lý lỗi cuối cùng)
 * Hằng số  : BSP_RESET_*, BSP_FAULT_*, BSP_FAULT_NAME_LEN
 * Cách thử : lệnh "test assert" / "test hard" / "test hang" → sau reset, lệnh "fault" in nguyên nhân, PC, tên, dòng */
#ifndef BSP_FAULT_H
#define BSP_FAULT_H

#include <stdbool.h>
#include <stdint.h>

#include "app_err.h"

/* Nguyên nhân reset (RCC->CSR) */
#define BSP_RESET_UNKNOWN 0U
#define BSP_RESET_POWER   1U   /* bật nguồn / sụt áp */
#define BSP_RESET_PIN     2U   /* nút reset */
#define BSP_RESET_SOFT    3U   /* reset mềm (gồm bsp_fault_record_and_reset) */
#define BSP_RESET_IWDG    4U   /* watchdog độc lập */
#define BSP_RESET_WWDG    5U
#define BSP_RESET_LOWPWR  6U

/* Loại lỗi trong bản ghi */
#define BSP_FAULT_NONE    0U
#define BSP_FAULT_HARD    1U   /* HardFault: pc, lr từ khung ngăn xếp */
#define BSP_FAULT_ASSERT  2U   /* APP_ASSERT: tên file, dòng */
#define BSP_FAULT_STACK   3U   /* tràn ngăn xếp task: tên task */
#define BSP_FAULT_MALLOC  4U   /* hết heap FreeRTOS */
#define BSP_FAULT_CUBE    5U   /* Error_Handler của code CubeMX */
#define BSP_FAULT_RTOS    6U   /* configASSERT: tên file, dòng */
#define BSP_FAULT_HANG    7U   /* T_Super thấy task không báo sống: tên task */
#define BSP_FAULT_TEST    8U   /* lệnh "test" */

#define BSP_FAULT_NAME_LEN 6U

typedef struct {
    uint8_t cause;                       /* BSP_FAULT_* */
    uint16_t line;
    uint32_t pc;
    uint32_t lr;
    char name[BSP_FAULT_NAME_LEN + 1U];  /* 6 ký tự cuối tên file (bỏ đuôi) hoặc 6 ký tự đầu tên task */
} bsp_fault_rec_t;

/* Đọc nguyên nhân reset và bản ghi lỗi (rồi xóa trong BKP), đăng ký hàm xử lý APP_ASSERT. Gọi sớm nhất có thể. */
void bsp_fault_init(void);

/* Nguyên nhân reset lần này (BSP_RESET_*) */
uint8_t bsp_fault_reset_cause(void);

/* Tên ngắn không dấu của nguyên nhân reset, ví dụ "IWDG" */
const char *bsp_fault_reset_name(uint8_t cause);

/* Tên ngắn của loại lỗi, ví dụ "ASSERT" */
const char *bsp_fault_cause_name(uint8_t cause);

/* true và chép bản ghi nếu lần chạy trước kết thúc bằng lỗi nặng */
bool bsp_fault_last(bsp_fault_rec_t *rec);

/* Ghi bản ghi lỗi vào BKP rồi reset mềm */
APP_NORETURN void bsp_fault_record_and_reset(uint8_t cause, uint32_t pc, uint32_t lr, const char *name,
                                             uint32_t line);

/* Móc vApplicationStackOverflowHook */
APP_NORETURN void bsp_fault_on_stack_overflow(const char *task_name);

/* Móc vApplicationMallocFailedHook */
APP_NORETURN void bsp_fault_on_malloc_failed(void);

/* Móc Error_Handler của CubeMX */
APP_NORETURN void bsp_fault_on_cube_error(void);

/* Móc configASSERT */
APP_NORETURN void bsp_fault_on_rtos_assert(const char *file, uint32_t line);

/* Phần C của HardFault_Handler: frame = khung ngăn xếp tự động (r0–r3, r12, lr, pc, xpsr). Chỉ gọi từ handler. */
APP_NORETURN void bsp_fault_hard_c(const uint32_t *frame);

/* Vector HardFault (naked: chọn MSP/PSP rồi nhảy sang bsp_fault_hard_c) */
void HardFault_Handler(void);

#endif
