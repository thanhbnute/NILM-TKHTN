/* svc_storage.c — Hai trang flash A/B: bản mới ghi vào trang cũ hơn, nên luôn còn 1 bản tốt khi mất điện lúc ghi */
#include "svc_storage.h"

#include <stdbool.h>
#include <string.h>

#include "alive.h"
#include "app_config.h"
#include "app_tasks.h"
#include "bsp_flash.h"
#include "nv_record.h"
#include "svc_calib.h"
#include "svc_nilm.h"

#define CAL_LEN ((uint8_t)sizeof(dsp_calib_t))
#define REC_LEN 22U   /* nv_record_size(12): 8 B đầu + 12 B + 2 B CRC */

_Static_assert(sizeof(dsp_calib_t) == 12U, "REC_LEN tính cho dsp_calib_t 12 B");

#define NILM_NREC    3U
#define NILM_REC_LEN 214U  /* nv_record_size(NILM_TRAIN_CHUNK): 8 B đầu + 204 B + 2 B CRC */
#define VERIFY_STEP  16U   /* đọc lại so từng đoạn 16 B (bộ đệm nhỏ trên ngăn xếp T_Storage) */

_Static_assert(NILM_TRAIN_CHUNK * NILM_NREC == sizeof(nilm_train_t), "3 đoạn phải phủ đúng tập học 612 B");
_Static_assert(NILM_REC_LEN == NV_RECORD_HDR_LEN + NILM_TRAIN_CHUNK + NV_RECORD_CRC_LEN, "NILM_REC_LEN");
_Static_assert(NILM_REC_LEN * NILM_NREC <= NV_PAGE_SIZE, "3 bản ghi tập học phải nằm gọn trong trang 62");

static const uint32_t s_slot_addr[2] = {NV_CAL_A_ADDR, NV_CAL_B_ADDR};

static osMessageQueueId_t s_q;
static uint32_t s_seq;          /* seq của bản mới nhất đã có trên flash (0 = chưa có) */
static uint8_t s_next_slot;     /* trang sẽ ghi lần tới (trang cũ hơn hoặc trang hỏng) */
static svc_storage_stats_t s_stats;
static uint32_t s_nilm_seq;                 /* seq của tập học trên flash (0 = chưa có) */
static uint8_t s_nbuf[NILM_REC_LEN];        /* đọc/ghi bản ghi tập học (trước RTOS hoặc T_Storage) */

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

app_err_t svc_storage_load_nilm(nilm_train_t *t)
{
    uint8_t *dst = (uint8_t *)t;
    uint32_t seq[NILM_NREC] = {0U, 0U, 0U};
    uint8_t n_empty = 0;
    bool bad = false;
    for (uint32_t k = 0; k < NILM_NREC; k++) {
        app_err_t e = bsp_flash_read(NV_NILM_ADDR + k * NILM_REC_LEN, s_nbuf, (uint16_t)NILM_REC_LEN);
        if (e == APP_OK) {
            e = nv_record_unpack(s_nbuf, (uint16_t)NILM_REC_LEN, (uint8_t)(NV_TYPE_NILM0 + k),
                                 &dst[k * NILM_TRAIN_CHUNK], (uint8_t)NILM_TRAIN_CHUNK, &seq[k]);
        }
        if (e == APP_ERR_EMPTY) {
            n_empty++;
        } else if (e != APP_OK) {
            bad = true;
        }
    }
    if (n_empty == NILM_NREC) {
        nilm_train_clear(t);
        return APP_ERR_EMPTY;
    }
    if (bad || n_empty != 0U || seq[1] != seq[0] || seq[2] != seq[0] || !nilm_train_valid(t)) {
        nilm_train_clear(t);
        return APP_ERR_CRC;
    }
    s_nilm_seq = seq[0];
    return APP_OK;
}

app_err_t svc_storage_request_save_nilm(void)
{
    uint8_t req = (uint8_t)SVC_STORAGE_REQ_NILM;
    if (s_q == NULL || osMessageQueuePut(s_q, &req, 0U, 0U) != osOK) {
        return APP_ERR_FULL;
    }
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

/* Đọc lại n byte ở addr, so với buf từng đoạn VERIFY_STEP byte */
static app_err_t verify(uint32_t addr, const uint8_t *buf, uint16_t n)
{
    uint8_t back[VERIFY_STEP];
    for (uint16_t i = 0; i < n; i = (uint16_t)(i + VERIFY_STEP)) {
        const uint16_t left = (uint16_t)(n - i);
        const uint16_t m = left < VERIFY_STEP ? left : (uint16_t)VERIFY_STEP;
        app_err_t e = bsp_flash_read(addr + i, back, m);
        if (e != APP_OK) {
            return e;
        }
        if (memcmp(back, &buf[i], m) != 0) {
            return APP_ERR_CRC;
        }
    }
    return APP_OK;
}

/* Ghi tập học NILM vào trang 62 (giữ mutex NILM để tập học không đổi giữa chừng) rồi đọc lại kiểm tra */
static app_err_t save_nilm(void)
{
    app_err_t e = svc_nilm_lock(NILM_SAVE_LOCK_MS);
    if (e != APP_OK) {
        return e;
    }
    const uint8_t *src = (const uint8_t *)svc_nilm_train_locked();
    const uint32_t seq = s_nilm_seq + 1U;
    e = bsp_flash_erase_page(NV_NILM_ADDR);
    for (uint32_t k = 0; k < NILM_NREC && e == APP_OK; k++) {
        const uint32_t addr = NV_NILM_ADDR + k * NILM_REC_LEN;
        e = nv_record_pack(s_nbuf, (uint16_t)NILM_REC_LEN, (uint8_t)(NV_TYPE_NILM0 + k), seq,
                           &src[k * NILM_TRAIN_CHUNK], (uint8_t)NILM_TRAIN_CHUNK);
        if (e == APP_OK) {
            e = bsp_flash_write(addr, s_nbuf, (uint16_t)NILM_REC_LEN);
        }
        if (e == APP_OK) {
            e = verify(addr, s_nbuf, (uint16_t)NILM_REC_LEN);
        }
    }
    svc_nilm_unlock();
    if (e == APP_OK) {
        s_nilm_seq = seq;
    }
    return e;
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
        app_err_t e = APP_ERR_PARAM;
        if (req == SVC_STORAGE_REQ_CALIB) {
            e = save_calib();
            if (e == APP_OK) {
                s_stats.seq = s_seq;
            }
        } else if (req == SVC_STORAGE_REQ_NILM) {
            e = save_nilm();
        }
        s_stats.last_err = (uint8_t)e;
        if (e == APP_OK) {
            s_stats.saves++;
        } else {
            s_stats.errors++;
        }
    }
}
