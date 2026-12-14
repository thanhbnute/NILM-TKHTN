/* svc_storage.c — Hai trang flash A/B: bản mới ghi vào trang cũ hơn, nên luôn còn 1 bản tốt khi mất điện lúc ghi */
#include "svc_storage.h"

#include <stdbool.h>

#include "alive.h"
#include "app_config.h"
#include "app_tasks.h"
#include "bsp_flash.h"
#include "nv_record.h"
#include "svc_calib.h"

#define CAL_LEN ((uint8_t)sizeof(dsp_calib_t))
#define REC_LEN 22U   /* nv_record_size(12): 8 B đầu + 12 B + 2 B CRC */

_Static_assert(sizeof(dsp_calib_t) == 12U, "REC_LEN tính cho dsp_calib_t 12 B");

static const uint32_t s_slot_addr[2] = {NV_CAL_A_ADDR, NV_CAL_B_ADDR};

static osMessageQueueId_t s_q;
static uint32_t s_seq;          /* seq của bản mới nhất đã có trên flash (0 = chưa có) */
static uint8_t s_next_slot;     /* trang sẽ ghi lần tới (trang cũ hơn hoặc trang hỏng) */
static svc_storage_stats_t s_stats;

void svc_storage_bind(osMessageQueueId_t q_storage)
{
    s_q = q_storage;
}

/* Đọc và mở bản ghi ở trang slot */
static app_err_t read_slot(uint8_t slot, dsp_calib_t *c, uint32_t *seq)
{
    uint8_t buf[REC_LEN];
    app_err_t e = bsp_flash_read(s_slot_addr[slot], buf, (uint16_t)REC_LEN);
    if (e != APP_OK) {
        return e;
    }
    return nv_record_unpack(buf, (uint16_t)REC_LEN, (uint8_t)NV_TYPE_CALIB, c, CAL_LEN, seq);
}

app_err_t svc_storage_load_calib(dsp_calib_t *c)
{
    dsp_calib_t cal[2];
    uint32_t seq[2] = {0U, 0U};
    app_err_t e[2];
    for (uint8_t k = 0; k < 2U; k++) {
        e[k] = read_slot(k, &cal[k], &seq[k]);
    }
    int8_t best = -1;
    if (e[0] == APP_OK && (e[1] != APP_OK || seq[0] >= seq[1])) {
        best = 0;
    } else if (e[1] == APP_OK) {
        best = 1;
    }
    if (best < 0) {
        s_seq = 0;
        s_next_slot = 0;
        return (e[0] == APP_ERR_EMPTY && e[1] == APP_ERR_EMPTY) ? APP_ERR_EMPTY : APP_ERR_CRC;
    }
    uint8_t b = (uint8_t)best;
    *c = cal[b];
    s_seq = seq[b];
    s_next_slot = (uint8_t)(1U - b);
    s_stats.seq = s_seq;
    return APP_OK;
}

app_err_t svc_storage_request_save_calib(void)
{
    uint8_t req = (uint8_t)SVC_STORAGE_REQ_CALIB;
    if (s_q == NULL || osMessageQueuePut(s_q, &req, 0U, 0U) != osOK) {
        return APP_ERR_FULL;
    }
    return APP_OK;
}

void svc_storage_stats(svc_storage_stats_t *st)
{
    *st = s_stats;
}

/* Ghi hiệu chuẩn đang dùng vào trang s_next_slot rồi đọc lại kiểm tra */
static app_err_t save_calib(void)
{
    dsp_calib_t c;
    svc_calib_get(&c);
    uint8_t buf[REC_LEN];
    uint32_t seq = s_seq + 1U;
    app_err_t e = nv_record_pack(buf, (uint16_t)REC_LEN, (uint8_t)NV_TYPE_CALIB, seq, &c, CAL_LEN);
    uint32_t addr = s_slot_addr[s_next_slot];
    if (e == APP_OK) {
        e = bsp_flash_erase_page(addr);
    }
    if (e == APP_OK) {
        e = bsp_flash_write(addr, buf, (uint16_t)REC_LEN);
    }
    if (e == APP_OK) {
        dsp_calib_t back;
        uint32_t seq_back = 0;
        e = read_slot(s_next_slot, &back, &seq_back);
        if (e == APP_OK && seq_back != seq) {
            e = APP_ERR_CRC;
        }
    }
    if (e == APP_OK) {
        s_seq = seq;
        s_next_slot = (uint8_t)(1U - s_next_slot);
    }
    return e;
}

void svc_storage_task(void *arg)
{
    (void)arg;
    for (;;) {
        alive_beat((uint8_t)APP_TASK_STORAGE);
        uint8_t req = 0;
        if (osMessageQueueGet(s_q, &req, NULL, 500U) != osOK) {
            continue;   /* hết hạn chờ: chỉ để báo sống. v2: lưu kWh mỗi STORAGE_PERIOD_MS */
        }
        if (req == SVC_STORAGE_REQ_CALIB) {
            app_err_t e = save_calib();
            s_stats.last_err = (uint8_t)e;
            if (e == APP_OK) {
                s_stats.saves++;
                s_stats.seq = s_seq;
            } else {
                s_stats.errors++;
            }
        }
    }
}
