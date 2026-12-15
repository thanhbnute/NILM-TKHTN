/* svc_storage.c — Hai trang flash A/B: bản mới ghi vào trang cũ hơn, nên luôn còn 1 bản tốt khi mất điện lúc ghi.
 * Trang 63: nhật ký kWh ghi tuần tự từng ô, ô cuối chừa cho ghi khẩn (nv_log). */
#include "svc_storage.h"

#include <stdbool.h>
#include <string.h>

#include "alive.h"
#include "app_config.h"
#include "app_tasks.h"
#include "bsp_flash.h"
#include "bsp_sys.h"
#include "crc16.h"
#include "nv_log.h"
#include "nv_record.h"
#include "svc_calib.h"
#include "svc_energy.h"
#include "svc_meas.h"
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
_Static_assert(KWH_REC_LEN == NV_RECORD_HDR_LEN + NILM_ENERGY_REC_LEN + NV_RECORD_CRC_LEN, "KWH_REC_LEN = 8 + 54 + 2");
_Static_assert(KWH_REC_LEN * KWH_SLOTS == NV_PAGE_SIZE, "16 ô × 64 B phủ đúng trang 63");
_Static_assert(NV_KWH_ADDR + NV_PAGE_SIZE == NV_AREA_END_ADDR, "nhật ký kWh là trang cuối (63)");
_Static_assert(KWH_REC_LEN <= NILM_REC_LEN, "bản ghi kWh dùng chung bộ đệm s_nbuf");
_Static_assert(KWH_SLOTS < 255U, "ô kế tiếp (≤ KWH_SLOTS) đếm bằng uint8_t");

static const uint32_t s_slot_addr[2] = {NV_CAL_A_ADDR, NV_CAL_B_ADDR};

static osMessageQueueId_t s_q;
static uint32_t s_seq;          /* seq của bản mới nhất đã có trên flash (0 = chưa có) */
static uint8_t s_next_slot;     /* trang sẽ ghi lần tới (trang cũ hơn hoặc trang hỏng) */
static svc_storage_stats_t s_stats;
static uint32_t s_nilm_seq;                 /* seq của tập học trên flash (0 = chưa có) */
static uint8_t s_nbuf[NILM_REC_LEN];        /* đọc/ghi bản ghi tập học và kWh (trước RTOS hoặc T_Storage) */
static uint16_t s_kwh_crc;                  /* CRC16 payload của bản kWh mới nhất trên flash; 0 = không có */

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

/* Đọc ô k của trang 63 vào s_nbuf rồi mở (payload, seq): NV_LOG_OK / NV_LOG_BLANK (toàn 0xFF) / NV_LOG_BAD */
static uint8_t kwh_read(uint8_t k, uint8_t payload[NILM_ENERGY_REC_LEN], uint32_t *seq)
{
    /* k < KWH_SLOTS: độ lệch ≤ 15 × 64 = 960 B, vẫn trong trang 63 */
    app_err_t e = bsp_flash_read(NV_KWH_ADDR + (uint32_t)k * KWH_REC_LEN, s_nbuf, (uint16_t)KWH_REC_LEN);
    if (e == APP_OK) {
        e = nv_record_unpack(s_nbuf, (uint16_t)KWH_REC_LEN, (uint8_t)NV_TYPE_KWH, payload,
                             (uint8_t)NILM_ENERGY_REC_LEN, seq);
    }
    if (e == APP_OK) {
        return nilm_energy_valid(payload) ? NV_LOG_OK : NV_LOG_BAD;    /* E5: dải kỳ, n_bind */
    }
    return e == APP_ERR_EMPTY ? NV_LOG_BLANK : NV_LOG_BAD;
}

app_err_t svc_storage_load_kwh(uint8_t payload[NILM_ENERGY_REC_LEN])
{
    uint8_t st[KWH_SLOTS];
    uint32_t seq[KWH_SLOTS];
    bool blank = true;
    for (uint8_t k = 0; k < KWH_SLOTS; k++) {
        seq[k] = 0U;
        st[k] = kwh_read(k, payload, &seq[k]);
        blank = blank && st[k] == NV_LOG_BLANK;
    }
    uint8_t best = 0;
    uint8_t next = 0;
    nv_log_scan(st, seq, (uint8_t)KWH_SLOTS, &best, &next);
    s_stats.kwh_next = next;
    s_kwh_crc = 0U;
    if (best < KWH_SLOTS) {
        uint32_t s = 0;
        if (kwh_read(best, payload, &s) == NV_LOG_OK) {     /* đọc lại: payload đang giữ ô quét sau cùng */
            s_stats.kwh_seq = s;
            s_kwh_crc = crc16_modbus(payload, (uint16_t)NILM_ENERGY_REC_LEN);
            return APP_OK;
        }
    }
    return blank ? APP_ERR_EMPTY : APP_ERR_CRC;
}

/* Xếp 1 yêu cầu vào q_storage, không chờ */
static app_err_t request(uint8_t req)
{
    if (s_q == NULL || osMessageQueuePut(s_q, &req, 0U, 0U) != osOK) {
        return APP_ERR_FULL;
    }
    return APP_OK;
}

app_err_t svc_storage_request_save_nilm(void)
{
    return request((uint8_t)SVC_STORAGE_REQ_NILM);
}

app_err_t svc_storage_request_save_calib(void)
{
    return request((uint8_t)SVC_STORAGE_REQ_CALIB);
}

app_err_t svc_storage_request_save_kwh(void)
{
    return request((uint8_t)SVC_STORAGE_REQ_KWH);
}

app_err_t svc_storage_request_urgent_kwh(void)
{
    return request((uint8_t)SVC_STORAGE_REQ_KWH_URGENT);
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

/* Ghi payload p (CRC c) vào ô kế tiếp của trang 63 rồi đọc lại kiểm tra. Ghi thường: hết ô (chỉ còn ô cuối) thì xóa
 * trang rồi ghi ô 0, nhưng chỉ khi điện lưới ổn định (svc_meas_mains_ok), không thì APP_ERR_BUSY và không đụng flash.
 * Khẩn: không xóa, hết ô thì APP_ERR_FULL. Ô ghi hỏng vẫn tính là đã dùng. */
static app_err_t write_kwh(const uint8_t p[NILM_ENERGY_REC_LEN], uint16_t c, bool urgent)
{
    bool erase = false;
    uint8_t slot = 0;
    app_err_t e = nv_log_plan(s_stats.kwh_next, (uint8_t)KWH_SLOTS, urgent, svc_meas_mains_ok(), &erase, &slot);
    if (e != APP_OK) {
        return e;
    }
    if (erase) {
        s_kwh_crc = 0U;     /* bản cuối mất cùng trang: lần ghi định kỳ sau không được bỏ qua */
        e = bsp_flash_erase_page(NV_KWH_ADDR);
        if (e != APP_OK) {
            s_stats.kwh_next = (uint8_t)KWH_SLOTS;  /* coi như trang đầy: lần ghi thường sau xóa lại */
            return e;
        }
    }
    s_stats.kwh_next = (uint8_t)(slot + 1U);
    const uint32_t addr = NV_KWH_ADDR + (uint32_t)slot * KWH_REC_LEN;  /* slot ≤ 15 (nv_log_plan): ≤ 960 B */
    /* seq + 1 quay vòng sau 2^32 lần ghi (> 10^4 năm ở 1 lần / 10 phút): không xét */
    e = nv_record_pack(s_nbuf, (uint16_t)KWH_REC_LEN, (uint8_t)NV_TYPE_KWH, s_stats.kwh_seq + 1U, p,
                       (uint8_t)NILM_ENERGY_REC_LEN);
    if (e == APP_OK) {
        e = bsp_flash_write(addr, s_nbuf, (uint16_t)KWH_REC_LEN);
    }
    if (e == APP_OK) {
        e = verify(addr, s_nbuf, (uint16_t)KWH_REC_LEN);
    }
    if (e == APP_OK) {
        s_stats.kwh_seq++;
        s_kwh_crc = c;
        if (urgent) {
            s_stats.kwh_urgent++;
        }
    }
    return e;
}

/* Ghi kết quả 1 lần ghi vào bộ đếm (saves hoặc errors, last_err) */
static void count_save(app_err_t e)
{
    s_stats.last_err = (uint8_t)e;
    if (e == APP_OK) {
        s_stats.saves++;
    } else {
        s_stats.errors++;
    }
}

/* Đóng gói kWh (mutex NILM ≤ KWH_LOCK_MS) rồi ghi. Không force mà giống bản cuối trên flash thì bỏ qua, không đếm
 * (máy không tải không làm mòn flash). Khóa quá hạn hay ghi hỏng thì đếm lỗi. APP_ERR_BUSY (phải xóa trang mà điện
 * lưới chưa ổn định) là hoãn, không đếm. Trả APP_OK khi đã ghi hoặc bỏ qua vì giống bản cuối. */
static app_err_t save_kwh(bool urgent, bool force)
{
    uint8_t p[NILM_ENERGY_REC_LEN];
    app_err_t e = svc_energy_pack(p, KWH_LOCK_MS);
    if (e == APP_OK) {
        const uint16_t c = crc16_modbus(p, (uint16_t)NILM_ENERGY_REC_LEN);
        if (!force && c == s_kwh_crc) {
            return APP_OK;
        }
        e = write_kwh(p, c, urgent);
    }
    if (e != APP_ERR_BUSY) {    /* BUSY chỉ đến từ nv_log_plan: svc_energy_pack, bsp_flash, nv_record không trả BUSY */
        count_save(e);
    }
    return e;
}

void svc_storage_task(void *arg)
{
    (void)arg;
    uint32_t due = bsp_sys_ms() + STORAGE_PERIOD_MS;
    bool redo = false;  /* còn ghi bắt buộc chưa xong (REQ_KWH bị hoãn hoặc hỏng): thử lại mỗi vòng */
    for (;;) {
        alive_beat((uint8_t)APP_TASK_STORAGE);
        uint8_t req = 0;
        if (osMessageQueueGet(s_q, &req, NULL, 500U) == osOK) {     /* hết hạn chờ: chỉ để báo sống */
            if (req == SVC_STORAGE_REQ_KWH) {
                redo = true;    /* ghi ngay bên dưới, cùng chỗ với ghi bù */
            } else if (req == SVC_STORAGE_REQ_KWH_URGENT) {
                (void)save_kwh(true, false);    /* lỗi đã đếm trong save_kwh; ghi khẩn không thử lại */
            } else if (req == SVC_STORAGE_REQ_CALIB) {
                const app_err_t e = save_calib();
                if (e == APP_OK) {
                    s_stats.seq = s_seq;
                }
                count_save(e);
            } else if (req == SVC_STORAGE_REQ_NILM) {
                count_save(save_nilm());
            } else {
                count_save(APP_ERR_PARAM);
            }
        }
        /* Ghi bắt buộc và ghi bù: ô cuối đã dùng (sau ghi khẩn vào ô cuối, kể cả khi sụt áp mà MCU không reset; xóa hỏng)
         * thì xóa trang để có lại ô cho ghi khẩn. Không làm lúc khởi động: xóa chỉ khi điện lưới đã ổn định (≥ 1 s), hoãn
         * hoặc hỏng thì vòng sau (≤ 500 ms) thử lại */
        if (nv_log_redo(s_stats.kwh_next, (uint8_t)KWH_SLOTS, redo)) {
            redo = save_kwh(false, true) != APP_OK;
        }
        if ((int32_t)(bsp_sys_ms() - due) >= 0) {   /* mod 2^32: đúng cả khi bộ đếm ms quay vòng */
            due += STORAGE_PERIOD_MS;
            (void)save_kwh(false, false);   /* lỗi đã đếm; hoãn (BUSY) hoặc hỏng: thử lại ở kỳ sau */
        }
    }
}
