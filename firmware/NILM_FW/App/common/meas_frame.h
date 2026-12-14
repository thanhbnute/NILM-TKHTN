/* meas_frame.h — MeasFrame: một khung đo 20 ms, giao diện chung giữa nguồn đo (ADC/PZEM) và phần còn lại
 * Lớp      : common
 * Vào/Ra   : không có hàm; cấu trúc 32 B, gửi nguyên vẹn qua UART (khung MEAS, little-endian)
 * Gọi từ   : svc_meas, svc_pzem ghi; svc_ui, svc_comm, svc_storage đọc
 * Dùng chung: truyền bằng bản sao (hàng đợi hoặc hàm đọc có khóa), không chia con trỏ giữa task
 * Lỗi      : flags (VALID, CLIPPED, VLOSS, STALE) cho biết khung dùng được tới đâu
 * Hằng số  : MEAS_FRAME_VERSION, MEAS_SRC_*, MEAS_FLAG_*
 * Cách thử : test_common.c (meas_frame_layout); python/nilm_proto.py giải cùng bố cục */
#ifndef MEAS_FRAME_H
#define MEAS_FRAME_H

#include <stdint.h>

/* Tăng khi đổi bố cục; nhớ sửa cùng lúc docs/00, python/nilm_proto.py (quy tắc G4) */
#define MEAS_FRAME_VERSION 1U

#define MEAS_SRC_ADC  0U   /* PA chính: mạch đo tự thiết kế */
#define MEAS_SRC_PZEM 1U   /* PA dự phòng: PZEM-004T */

#define MEAS_FLAG_VALID   0x01U   /* số đo dùng được */
#define MEAS_FLAG_CLIPPED 0x02U   /* có mẫu chạm biên ADC trong khung */
#define MEAS_FLAG_VLOSS   0x04U   /* mất sóng áp (f = 0) */
#define MEAS_FLAG_STALE   0x08U   /* dữ liệu cũ (PZEM không trả lời, giữ giá trị trước) */

typedef struct {
    uint32_t t_ms;      /* thời điểm cuối khung, ms từ lúc khởi động */
    int32_t  v_mV;      /* điện áp RMS */
    int32_t  i_mA;      /* dòng RMS */
    int32_t  p_dW;      /* công suất tác dụng, 0,1 W */
    int32_t  q_dvar;    /* công suất phản kháng, 0,1 var */
    uint16_t pf_x1000;  /* hệ số công suất |P|/S × 1000 */
    uint16_t f_cHz;     /* tần số lưới, 0,01 Hz; 0 = không đo được */
    uint16_t h3_mA;     /* hài bậc 3 của dòng (RMS) */
    uint16_t h5_mA;     /* hài bậc 5 của dòng (RMS) */
    uint16_t seq;       /* số thứ tự khung, tăng 1 mỗi khung, quay vòng */
    uint8_t  src;       /* MEAS_SRC_* */
    uint8_t  flags;     /* MEAS_FLAG_* */
} MeasFrame;

_Static_assert(sizeof(MeasFrame) == 32U, "MeasFrame phải đúng 32 B");

#endif
