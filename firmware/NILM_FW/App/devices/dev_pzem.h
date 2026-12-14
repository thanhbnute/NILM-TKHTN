/* dev_pzem.h — Giao thức Modbus-RTU của PZEM-004T v3: tạo gói hỏi 10 thanh ghi, giải gói trả lời 25 B
 * Lớp      : devices (C thuần, không gọi bsp: svc_pzem lo gửi/nhận qua bsp_uart_pzem_*)
 * Vào/Ra   : địa chỉ → gói hỏi 8 B; gói trả lời → dev_pzem_data_t → MeasFrame (src = PZEM)
 * Gọi từ   : svc_pzem (T_Pzem, mỗi PZEM_PERIOD_MS)
 * Dùng chung: không có trạng thái
 * Lỗi      : độ dài ≠ 25 → APP_ERR_PARAM; sai CRC → APP_ERR_CRC; sai địa chỉ/mã hàm/số byte → APP_ERR_STATE
 * Hằng số  : DEV_PZEM_REQ_LEN, DEV_PZEM_REPLY_LEN; địa chỉ mặc định PZEM_ADDR_DEFAULT (app_config.h)
 * Cách thử : test_devices.c (pzem_*); lệnh "pzem" in số đo PZEM */
#ifndef DEV_PZEM_H
#define DEV_PZEM_H

#include <stdint.h>

#include "app_err.h"
#include "meas_frame.h"

#define DEV_PZEM_REQ_LEN   8U
#define DEV_PZEM_REPLY_LEN 25U

typedef struct {
    uint16_t v_dV;     /* điện áp, 0,1 V */
    uint32_t i_mA;     /* dòng, 1 mA */
    uint32_t p_dW;     /* công suất tác dụng, 0,1 W */
    uint32_t e_Wh;     /* điện năng tích lũy của PZEM, 1 Wh */
    uint16_t f_dHz;    /* tần số, 0,1 Hz */
    uint16_t pf_x100;  /* hệ số công suất × 100 */
    uint16_t alarm;    /* 0xFFFF = quá ngưỡng công suất cài trong PZEM */
} dev_pzem_data_t;

/* Ghi gói đọc 10 thanh ghi input (0x0000..0x0009) cho địa chỉ addr vào out; trả 8, hoặc 0 nếu cap < 8 */
uint16_t dev_pzem_build_read(uint8_t *out, uint16_t cap, uint8_t addr);

/* Giải gói trả lời in (n byte) của PZEM địa chỉ addr vào d */
APP_MUST_CHECK app_err_t dev_pzem_parse(const uint8_t *in, uint16_t n, uint8_t addr, dev_pzem_data_t *d);

/* Đổi sang MeasFrame: Q = 0 (PZEM không đo; svc_pzem tính |Q| từ S và P), hài = 0, cờ VALID (+VLOSS nếu V = 0) */
void dev_pzem_to_frame(const dev_pzem_data_t *d, uint32_t t_ms, uint16_t seq, MeasFrame *m);

#endif
