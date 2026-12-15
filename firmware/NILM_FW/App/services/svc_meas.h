/* svc_meas.h — Vòng lặp T_Measure: mỗi 20 ms xử lý 64 cặp mẫu ADC → MeasFrame; xử lý khung REPLAY_IN
 * Lớp      : services
 * Vào/Ra   : vào nửa bộ đệm DMA (bsp_adc) + hiệu chuẩn (svc_calib); ra MeasFrame mới nhất, hàng đợi luồng
 *            q_stream (khi bật "stream"), mọi khung vào q_meas cho T_NILM, svc_capture; replay: 256 B (64 × u16 V,
 *            u16 I) → 84 B REPLAY_OUT
 * Gọi từ   : T_Measure (task); ngắt DMA1_Channel1 (qua bsp_adc, chỉ đặt cờ); T_Comm (replay, set_stream);
 *            T_UI, T_Comm (latest, stats); T_Storage (mains_ok, trước khi xóa trang 63)
 * Dùng chung: s_latest, s_latest_raw ghi/đọc trong taskENTER_CRITICAL; s_stats từng trường 32 bit đọc không khóa;
 *            s_vloss chỉ T_Measure ghi, T_Storage đọc cờ armed (1 byte) không khóa; trạng thái replay chỉ T_Comm dùng
 * Lỗi      : ADC không chạy → stats.start_err ≠ 0, task vẫn báo sống; quá MEAS_WAIT_MS không có ngắt → timeouts++;
 *            hai nửa cùng xong (task trễ > 20 ms) → overruns++; hàng đợi đầy → stream_drops++ / nilm_drops++
 * Hằng số  : MEAS_N_PER_FRAME, MEAS_FRAME_MS, MEAS_WAIT_MS, PROTO_REPLAY_OUT_LEN
 * Cách thử : "meas", "raw", "stat"; nilm_uart.py replay so từng bit với python/dsp_ref.py */
#ifndef SVC_MEAS_H
#define SVC_MEAS_H

#include <stdbool.h>
#include <stdint.h>

#include "cmsis_os2.h"

#include "app_err.h"
#include "dsp_frame.h"
#include "meas_frame.h"

typedef struct {
    uint32_t frames;        /* số khung đã xử lý */
    uint32_t overruns;      /* số lần mất khung vì hai nửa bộ đệm cùng xong */
    uint32_t timeouts;      /* số lần chờ ngắt DMA quá MEAS_WAIT_MS */
    uint32_t stream_drops;  /* số MeasFrame bỏ vì hàng đợi luồng đầy */
    uint32_t nilm_drops;    /* số MeasFrame bỏ vì hàng đợi qMeas (T_NILM) đầy */
    uint32_t cyc_last;      /* chu kỳ CPU xử lý khung gần nhất */
    uint32_t cyc_max;       /* lớn nhất từ lúc khởi động */
    uint32_t replays;       /* số khung REPLAY_IN đã xử lý */
    uint32_t vloss_trips;   /* số lần phát hiện mất điện lưới */
    uint32_t vloss_qfull;   /* số lần yêu cầu ghi khẩn bị từ chối (hàng đợi T_Storage đầy) */
    uint8_t start_err;      /* app_err_t khi hiệu chỉnh/khởi động ADC */
} svc_meas_stats_t;

/* Nhận hàng đợi luồng MeasFrame (T_Measure → T_Comm, khi bật "stream") và qMeas (mọi khung → T_NILM).
 * Gọi 1 lần từ app_main trước khi RTOS chạy. */
void svc_meas_bind(osMessageQueueId_t q_stream, osMessageQueueId_t q_meas);

/* Thân task T_Measure */
void svc_meas_task(void *arg);

/* Chép MeasFrame mới nhất (flags = 0 nếu chưa có khung nào) */
void svc_meas_latest(MeasFrame *m);

/* Chép kết quả DSP thô (đơn vị LSB) của khung mới nhất */
void svc_meas_latest_raw(dsp_frame_out_t *o);

/* Chép bộ đếm */
void svc_meas_stats(svc_meas_stats_t *st);

/* Bật/tắt gửi từng MeasFrame qua hàng đợi luồng */
void svc_meas_set_stream(bool on);

/* true nếu đang bật luồng */
bool svc_meas_streaming(void);

/* true khi điện lưới ổn định: dsp_vloss đang canh (áp ≥ KWH_VARM_MV liên tục KWH_ARM_FRAMES khung, chưa mất lại).
 * T_Storage hỏi trước khi xóa trang 63. Chạy bằng USB (0 V) hoặc ADC hỏng: luôn false. */
bool svc_meas_mains_ok(void);

/* Xử lý 1 khung REPLAY_IN (in: len = 256 B, 64 × {u16 V, u16 I} LE) bằng bộ DSP riêng, hiệu chuẩn đang dùng.
 * seq = 0 thì khởi tạo lại bộ DSP replay. Ghi PROTO_REPLAY_OUT_LEN byte vào out.
 * APP_ERR_PARAM nếu len sai hoặc cap < PROTO_REPLAY_OUT_LEN. Chỉ gọi từ T_Comm. */
APP_MUST_CHECK app_err_t svc_meas_replay(const uint8_t *in, uint16_t len, uint16_t seq, uint8_t *out, uint16_t cap);

#endif
