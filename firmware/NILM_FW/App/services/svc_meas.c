/* svc_meas.c — T_Measure: chờ cờ từ ngắt DMA, xử lý nửa bộ đệm vừa xong, phát MeasFrame */
#include "svc_meas.h"

#include "FreeRTOS.h"
#include "task.h"

#include "alive.h"
#include "app_config.h"
#include "app_tasks.h"
#include "bsp_adc.h"
#include "bsp_sys.h"
#include "dsp_calib.h"
#include "dsp_vloss.h"
#include "proto.h"
#include "svc_calib.h"
#include "svc_capture.h"
#include "svc_comm.h"
#include "svc_storage.h"

#define FLAG_HALF0 0x01U
#define FLAG_HALF1 0x02U
#define FLAGS_ERR  0x80000000U   /* bit cao của giá trị trả về osThreadFlagsWait = mã lỗi */

static osMessageQueueId_t s_q;
static osMessageQueueId_t s_q_meas;    /* mọi khung → T_NILM */
static osThreadId_t s_tid;
static volatile uint8_t s_last_half;   /* nửa vừa xong gần nhất (ngắt ghi, task đọc) */
static bool s_stream;
static dsp_frame_state_t s_dsp;
static dsp_vloss_t s_vloss;
static MeasFrame s_latest;
static dsp_frame_out_t s_latest_raw;
static svc_meas_stats_t s_stats;
static dsp_frame_state_t s_replay;      /* bộ DSP riêng cho replay (T_Comm) */
static uint32_t s_replay_pairs[MEAS_N_PER_FRAME];

void svc_meas_bind(osMessageQueueId_t q_stream, osMessageQueueId_t q_meas)
{
    s_q = q_stream;
    s_q_meas = q_meas;
}

/* Gọi từ ngắt DMA (qua bsp_adc): ghi nửa vừa xong rồi đánh thức T_Measure */
static void meas_isr(uint8_t half)
{
    s_last_half = half;
    (void)osThreadFlagsSet(s_tid, (half == 0U) ? FLAG_HALF0 : FLAG_HALF1); /* lỗi chỉ khi s_tid sai: không xảy ra */
}

/* Xử lý 1 khung: DSP, đổi đơn vị, cập nhật bản mới nhất, chụp, gửi luồng */
static void process_half(uint8_t half, uint16_t seq)
{
    uint32_t c0 = bsp_sys_cycles();
    const uint32_t *pairs = bsp_adc_half(half);
    dsp_calib_t cal;
    svc_calib_get(&cal);
    dsp_frame_out_t o;
    dsp_frame_process(&s_dsp, pairs, (uint16_t)MEAS_N_PER_FRAME, cal.phase_k_q14, &o);
    MeasFrame m;
    dsp_calib_apply(&o, &cal, bsp_sys_ms(), seq, &m);
    if (dsp_vloss_push(&s_vloss, &m)) {
        s_stats.vloss_trips++;
        if (svc_storage_request_urgent_kwh() != APP_OK) {   /* không chờ */
            s_stats.vloss_qfull++;
        }
    }
    svc_capture_feed(pairs, (uint16_t)MEAS_N_PER_FRAME);
    taskENTER_CRITICAL();
    s_latest = m;
    s_latest_raw = o;
    taskEXIT_CRITICAL();
    if (s_q_meas != NULL && osMessageQueuePut(s_q_meas, &m, 0U, 0U) != osOK) {
        s_stats.nilm_drops++;               /* không chờ: T_NILM chậm thì mất khung, Decimator tự gom lại */
    }
    if (s_stream && s_q != NULL) {
        if (osMessageQueuePut(s_q, &m, 0U, 0U) == osOK) {
            svc_comm_notify_stream();
        } else {
            s_stats.stream_drops++;
        }
    }
    uint32_t cyc = bsp_sys_cycles() - c0;
    s_stats.cyc_last = cyc;
    if (cyc > s_stats.cyc_max) {
        s_stats.cyc_max = cyc;
    }
    s_stats.frames++;
}

void svc_meas_task(void *arg)
{
    (void)arg;
    s_tid = osThreadGetId();
    dsp_frame_init(&s_dsp);
    dsp_vloss_init(&s_vloss);
    app_err_t e = bsp_adc_calibrate();
    if (e == APP_OK) {
        e = bsp_adc_start(meas_isr);
    }
    s_stats.start_err = (uint8_t)e;
    uint16_t seq = 0;
    for (;;) {
        alive_beat((uint8_t)APP_TASK_MEASURE);
        if (e != APP_OK) {
            osDelay(MEAS_WAIT_MS);   /* ADC hỏng: vẫn báo sống để còn xem lỗi bằng "stat" và OLED */
            continue;
        }
        uint32_t fl = osThreadFlagsWait(FLAG_HALF0 | FLAG_HALF1, osFlagsWaitAny, MEAS_WAIT_MS);
        if ((fl & FLAGS_ERR) != 0U) {
            s_stats.timeouts++;
            continue;
        }
        uint8_t half = (fl & FLAG_HALF0) != 0U ? 0U : 1U;
        if ((fl & (FLAG_HALF0 | FLAG_HALF1)) == (FLAG_HALF0 | FLAG_HALF1)) {
            s_stats.overruns++;
            half = s_last_half;   /* đã mất 1 khung: xử lý nửa mới nhất */
        }
        process_half(half, seq);
        seq++;
    }
}

void svc_meas_latest(MeasFrame *m)
{
    taskENTER_CRITICAL();
    *m = s_latest;
    taskEXIT_CRITICAL();
}

void svc_meas_latest_raw(dsp_frame_out_t *o)
{
    taskENTER_CRITICAL();
    *o = s_latest_raw;
    taskEXIT_CRITICAL();
}

void svc_meas_stats(svc_meas_stats_t *st)
{
    *st = s_stats;
}

void svc_meas_set_stream(bool on)
{
    s_stream = on;
}

bool svc_meas_streaming(void)
{
    return s_stream;
}

bool svc_meas_mains_ok(void)
{
    return s_vloss.armed;   /* chỉ T_Measure ghi (dsp_vloss_push); đọc 1 byte là nguyên tử trên Cortex-M3 */
}

app_err_t svc_meas_replay(const uint8_t *in, uint16_t len, uint16_t seq, uint8_t *out, uint16_t cap)
{
    if (len != (uint16_t)(MEAS_N_PER_FRAME * 4U) || cap < PROTO_REPLAY_OUT_LEN) {
        return APP_ERR_PARAM;
    }
    for (uint16_t k = 0; k < MEAS_N_PER_FRAME; k++) {
        const uint8_t *p = &in[4U * k];
        uint32_t v = (uint32_t)p[0] | ((uint32_t)p[1] << 8);
        uint32_t i = (uint32_t)p[2] | ((uint32_t)p[3] << 8);
        s_replay_pairs[k] = v | (i << 16);
    }
    if (seq == 0U) {
        dsp_frame_init(&s_replay);
    }
    dsp_calib_t cal;
    svc_calib_get(&cal);
    dsp_frame_out_t o;
    dsp_frame_process(&s_replay, s_replay_pairs, (uint16_t)MEAS_N_PER_FRAME, cal.phase_k_q14, &o);
    MeasFrame m;
    dsp_calib_apply(&o, &cal, (uint32_t)seq * MEAS_FRAME_MS, seq, &m);

    dsp_frame_pack_replay(&o, &m, out);
    s_stats.replays++;
    return APP_OK;
}
