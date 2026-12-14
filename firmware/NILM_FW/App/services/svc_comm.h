/* svc_comm.h — Vòng lặp T_Comm: truyền nhận UART với PC, tách khung nhị phân và dòng lệnh, gửi luồng đo
 * Lớp      : services
 * Vào/Ra   : vào byte từ USART1 (bsp_uart_pc, DMA vòng); ra trả lời dòng lệnh (svc_cli), khung MEAS (luồng),
 *            CAPTURE (ảnh chụp mẫu), REPLAY_OUT (kết quả replay), NILM_EV (sự kiện BẬT/TẮT lấy từ svc_nilm khi
 *            bật luồng). Định dạng khung: common/proto.h
 * Gọi từ   : T_Comm (task); ngắt USART1/DMA (qua bsp_uart, chỉ đặt cờ); T_Measure (notify_stream);
 *            T_Comm khác: không có
 * Dùng chung: q_stream (app_main tạo, T_Measure ghi, T_Comm đọc); s_stats từng trường 32 bit đọc không khóa;
 *            bộ đệm nhận/gửi chỉ T_Comm dùng
 * Lỗi      : sai CRC/độ dài khung → crc_err/len_err++; khung dở dang quá COMM_RX_TIMEOUT_MS → rx_timeouts++;
 *            dòng > CLI_LINE_MAX → "ERR 1 PARAM", line_overflow++; gửi không xong trong hạn → tx_err++
 * Hằng số  : COMM_RX_TIMEOUT_MS, CLI_LINE_MAX, COMM_BAUD_DEFAULT, PROTO_*
 * Cách thử : nilm_uart.py cmd/stream/capture/replay/fuzz; "stat" xem rx_crc, rx_len, rx_to, tx_err */
#ifndef SVC_COMM_H
#define SVC_COMM_H

#include <stdint.h>

#include "cmsis_os2.h"

typedef struct {
    uint32_t rx_bytes;       /* tổng byte đã nhận */
    uint32_t crc_err;        /* khung sai CRC */
    uint32_t len_err;        /* khung có len > PROTO_MAX_PAYLOAD */
    uint32_t rx_timeouts;    /* khung dở dang bị bỏ vì quá hạn */
    uint32_t bad_frames;     /* khung đúng CRC nhưng kiểu lạ hoặc nội dung sai */
    uint32_t line_overflow;  /* dòng lệnh quá dài */
    uint32_t tx_err;         /* gửi lỗi hoặc quá hạn */
    uint32_t start_err;      /* app_err_t khi khởi động nhận DMA (0 = tốt) */
} svc_comm_stats_t;

/* Nhận hàng đợi luồng MeasFrame. Gọi 1 lần từ app_main trước khi RTOS chạy. */
void svc_comm_bind(osMessageQueueId_t q_stream);

/* Thân task T_Comm */
void svc_comm_task(void *arg);

/* T_Measure báo có MeasFrame mới trong hàng đợi luồng */
void svc_comm_notify_stream(void);

/* Chép bộ đếm */
void svc_comm_stats(svc_comm_stats_t *st);

#endif
