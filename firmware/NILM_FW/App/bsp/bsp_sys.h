/* bsp_sys.h — Đồng hồ hệ thống: bộ đếm chu kỳ DWT (đo thời gian xử lý), ms từ lúc khởi động, reset mềm
 * Lớp      : bsp
 * Vào/Ra   : không có ngoại vi riêng; đọc DWT->CYCCNT (72 MHz) và tick HAL (TIM4, 1 kHz)
 * Gọi từ   : mọi lớp trên (svc_meas đo thời gian DSP, svc_cli lệnh "stat"/"reset")
 * Dùng chung: chỉ đọc thanh ghi; an toàn từ mọi task và ngắt
 * Lỗi      : không
 * Hằng số  : BSP_SYS_HZ
 * Cách thử : lệnh "stat" in thời gian xử lý khung (chu kỳ); lệnh "reset" */
#ifndef BSP_SYS_H
#define BSP_SYS_H

#include <stdint.h>

#include "app_err.h"

#define BSP_SYS_HZ 72000000U

/* Bật bộ đếm chu kỳ DWT (gọi 1 lần lúc khởi động) */
void bsp_sys_init(void);

/* Số chu kỳ CPU (quay vòng sau ~59 s) */
uint32_t bsp_sys_cycles(void);

/* ms từ lúc khởi động (tick HAL, quay vòng sau ~49 ngày) */
uint32_t bsp_sys_ms(void);

/* Chờ bận us micro giây (chỉ dùng cho xung ngắn, ví dụ gỡ kẹt I2C) */
void bsp_sys_delay_us(uint32_t us);

/* Dung lượng flash của chip (KB), đọc từ thanh ghi F_SIZE */
uint16_t bsp_sys_flash_kb(void);

/* Reset mềm ngay */
APP_NORETURN void bsp_sys_reset(void);

#endif
