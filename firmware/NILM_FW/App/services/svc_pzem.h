/* svc_pzem.h — Vòng lặp T_Pzem: mỗi PZEM_PERIOD_MS hỏi PZEM-004T qua USART3, đổi ra MeasFrame (src PZEM)
 * Lớp      : services
 * Vào/Ra   : vào 25 B trả lời Modbus (bsp_uart_pzem); ra MeasFrame mới nhất + tuổi (ms)
 * Gọi từ   : T_Pzem (task); ngắt USART3 (qua bsp_uart, chỉ đặt cờ); T_Comm (enable, latest, stats); T_UI (latest)
 * Dùng chung: s_latest + s_t_ms + s_ewh ghi/đọc trong taskENTER_CRITICAL; s_enabled, s_stats đọc không khóa
 * Lỗi      : không trả lời trong PZEM_REPLY_TIMEOUT_MS → timeouts++ rồi hủy truyền; sai CRC → crc_err++;
 *            sai độ dài/địa chỉ/lỗi đường truyền → other_err++. Số đo cũ hơn PZEM_STALE_MS → UI báo MAT PZEM
 * Hằng số  : PZEM_PERIOD_MS, PZEM_REPLY_TIMEOUT_MS, PZEM_STALE_MS, PZEM_ADDR_DEFAULT
 * Cách thử : cắm PZEM, lệnh "pzem on" rồi "pzem"; rút dây PZEM xem pz_to tăng và OLED báo MAT PZEM */
#ifndef SVC_PZEM_H
#define SVC_PZEM_H

#include <stdbool.h>
#include <stdint.h>

#include "meas_frame.h"

typedef struct {
    uint32_t ok;         /* số lần đọc thành công */
    uint32_t timeouts;   /* không trả lời */
    uint32_t crc_err;    /* sai CRC */
    uint32_t other_err;  /* sai độ dài, địa chỉ, lỗi đường truyền, không bắt đầu được */
} svc_pzem_stats_t;

/* Bật/tắt hỏi PZEM (mặc định tắt: chỉ dùng khi hiệu chuẩn hoặc chạy PA dự phòng) */
void svc_pzem_enable(bool on);

/* true nếu đang hỏi PZEM */
bool svc_pzem_enabled(void);

/* Chép số đo mới nhất; *age_ms = số ms từ lần đọc được đó. false nếu chưa đọc được lần nào. */
bool svc_pzem_latest(MeasFrame *m, uint32_t *age_ms);

/* Chép e_Wh (điện năng tích lũy của PZEM, 1 Wh) của lần đọc gần nhất vào *wh. false nếu chưa đọc được lần nào. */
bool svc_pzem_energy(uint32_t *wh);

/* Chép bộ đếm */
void svc_pzem_stats(svc_pzem_stats_t *st);

/* Thân task T_Pzem */
void svc_pzem_task(void *arg);

#endif
