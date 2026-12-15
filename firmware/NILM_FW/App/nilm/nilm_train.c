/* nilm_train.c — Tập học NILM: thêm mẫu, tìm lớp, kiểm bản đọc từ flash, CRC */
#include "nilm_train.h"

#include <string.h>

#include "crc16.h"

static bool train_char_ok(char c)
{
    return (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_';
}

/* Ô tên của lớp đang dùng: tên hợp lệ kết thúc bằng '\0' trong 12 B, sau '\0' toàn 0 */
static bool train_slot_ok(const char *s)
{
    uint32_t len = 0;
    while (len < NILM_NAME_LEN && s[len] != '\0') {
        len++;
    }
    if (len == NILM_NAME_LEN || !nilm_train_name_ok(s)) {
        return false;
    }
    for (uint32_t i = len; i < NILM_NAME_LEN; i++) {
        if (s[i] != '\0') {
            return false;
        }
    }
    return true;
}

static bool train_slot_zero(const char *s)
{
    for (uint32_t i = 0; i < NILM_NAME_LEN; i++) {
        if (s[i] != '\0') {
            return false;
        }
    }
    return true;
}

void nilm_train_clear(nilm_train_t *t)
{
    memset(t, 0, sizeof *t);
}

bool nilm_train_name_ok(const char *name)
{
    uint32_t n = 0;
    while (name[n] != '\0') {
        if (n >= NILM_NAME_LEN - 1U || !train_char_ok(name[n])) {
            return false;
        }
        n++;
    }
    return n > 0U;
}

int8_t nilm_train_find(const nilm_train_t *t, const char *name)
{
    for (uint8_t c = 0; c < t->n_cls && c < NILM_CLASS_MAX; c++) {
        if (strncmp(t->name[c], name, NILM_NAME_LEN) == 0) {
            return (int8_t)c;
        }
    }
    return -1;
}

app_err_t nilm_train_add(nilm_train_t *t, const char *name, const int32_t x[3])
{
    if (!nilm_train_name_ok(name)) {
        return APP_ERR_PARAM;
    }
    for (uint32_t k = 0; k < 3U; k++) {
        if (x[k] < 0 || x[k] > NILM_FEAT_MAX) {
            return APP_ERR_RANGE;
        }
    }
    if (t->n >= NILM_TRAIN_MAX) {
        return APP_ERR_FULL;
    }
    int8_t c = nilm_train_find(t, name);
    if (c < 0) {
        if (t->n_cls >= NILM_CLASS_MAX) {
            return APP_ERR_FULL;
        }
        c = (int8_t)t->n_cls;
        memset(t->name[c], 0, NILM_NAME_LEN);
        memcpy(t->name[c], name, strlen(name));    /* ≤ 11 ký tự (đã kiểm) */
        t->n_cls++;
    }
    nilm_smp_t *m = &t->smp[t->n];
    m->dp_dW = (uint16_t)x[0];
    m->dq_dvar = (uint16_t)x[1];
    m->dh3_mA = (uint16_t)x[2];
    m->cls = (uint8_t)c;
    m->rsv = 0U;
    t->n++;
    return APP_OK;
}

/* Bỏ mẫu thứ k: dồn smp[k+1..] lên một ô, điền 0 ô cuối */
static void train_drop(nilm_train_t *t, uint32_t k)
{
    for (uint32_t i = k; i + 1U < t->n; i++) {
        t->smp[i] = t->smp[i + 1U];
    }
    memset(&t->smp[t->n - 1U], 0, sizeof t->smp[0]);
    t->n--;
}

/* Bỏ mẫu cũ nhất (chỉ số nhỏ nhất) của lớp c */
static void train_drop_oldest(nilm_train_t *t, uint8_t c)
{
    for (uint32_t i = 0; i < t->n; i++) {
        if (t->smp[i].cls == c) {
            train_drop(t, i);
            return;
        }
    }
}

app_err_t nilm_train_learn_add(nilm_train_t *t, const char *name, const int32_t x[3])
{
    if (!nilm_train_name_ok(name)) {
        return APP_ERR_PARAM;
    }
    for (uint32_t k = 0; k < 3U; k++) {
        if (x[k] < 0 || x[k] > NILM_FEAT_MAX) {
            return APP_ERR_RANGE;
        }
    }
    const int8_t found = nilm_train_find(t, name);
    if (found < 0 && t->n_cls >= NILM_LEARN_CLS_MAX) {
        return APP_ERR_FULL;
    }
    for (uint8_t c = 0; c < t->n_cls; c++) {
        while (nilm_train_count(t, c) > NILM_LEARN_PER_CLS) {
            train_drop_oldest(t, c);
        }
    }
    if (found >= 0 && nilm_train_count(t, (uint8_t)found) >= NILM_LEARN_PER_CLS) {
        train_drop_oldest(t, (uint8_t)found);
    }
    if (t->n >= NILM_TRAIN_MAX) {
        return APP_ERR_FULL;
    }
    return nilm_train_add(t, name, x);
}

uint8_t nilm_train_count(const nilm_train_t *t, uint8_t cls)
{
    uint8_t cnt = 0;
    for (uint32_t i = 0; i < t->n && i < NILM_TRAIN_MAX; i++) {
        if (t->smp[i].cls == cls) {
            cnt++;
        }
    }
    return cnt;
}

bool nilm_train_valid(const nilm_train_t *t)
{
    if (t->n > NILM_TRAIN_MAX || t->n_cls > NILM_CLASS_MAX || t->rsv != 0U) {
        return false;
    }
    for (uint8_t c = 0; c < NILM_CLASS_MAX; c++) {
        if (c >= t->n_cls) {
            if (!train_slot_zero(t->name[c])) {
                return false;
            }
            continue;
        }
        if (!train_slot_ok(t->name[c]) || nilm_train_count(t, c) == 0U) {
            return false;
        }
        for (uint8_t d = 0; d < c; d++) {
            if (strncmp(t->name[d], t->name[c], NILM_NAME_LEN) == 0) {
                return false;
            }
        }
    }
    for (uint32_t i = 0; i < NILM_TRAIN_MAX; i++) {
        const nilm_smp_t *m = &t->smp[i];
        if (i < t->n) {
            if (m->cls >= t->n_cls || m->rsv != 0U) {
                return false;
            }
        } else if (m->dp_dW != 0U || m->dq_dvar != 0U || m->dh3_mA != 0U || m->cls != 0U || m->rsv != 0U) {
            return false;
        }
    }
    return true;
}

uint16_t nilm_train_crc(const nilm_train_t *t)
{
    return crc16_modbus((const uint8_t *)t, (uint16_t)sizeof *t);
}
