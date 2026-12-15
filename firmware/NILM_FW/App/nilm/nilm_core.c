/* nilm_core.c — Ghép Detector với kNN (dịch từ Nilm của python/nilm_ref.py; phần học chỉ có ở bản C)
 *
 * Bật: kNN → thêm vào run[]. kNN ra một nguồn xung đang chạy → đó là dao động: gộp vào, không báo.
 * Tắt: chọn thiết bị đang chạy gần nhất (thang z của kNN).
 *   - Nguồn xung: h3 sau sự kiện còn cao hơn nền + các thiết bị còn lại quá NILM_OFF_RES_H3 → còn chạy, gộp vào;
 *     ngược lại là tắt (không xét ngưỡng loại bỏ vì công suất của nó trôi).
 *   - Thiết bị khác: khoảng cách ≤ ngưỡng loại bỏ của lớp → tắt; không thì "không xác định".
 * Các mức đều trong toàn thang đo (|P| ≲ 1,2·10^5 dW, h3 ≤ 65535 mA): cộng trừ vài mức không tràn int32. */
#include "nilm_core.h"

#include <string.h>

static int32_t core_abs(int32_t x)
{
    return x < 0 ? -x : x;
}

/* Vị trí của lớp cls trong run[]; −1 nếu không chạy */
static int32_t core_find_run(const nilm_core_t *c, int8_t cls)
{
    for (uint32_t i = 0; i < c->n_run; i++) {
        if (c->run[i].cls == cls) {
            return (int32_t)i;
        }
    }
    return -1;
}

/* Xóa run[i], dồn trái (giữ thứ tự như del của dict) */
static void core_remove_run(nilm_core_t *c, uint32_t i)
{
    for (uint32_t j = i + 1U; j < c->n_run; j++) {
        c->run[j - 1U] = c->run[j];
    }
    c->n_run--;
}

/* Sự kiện của tải nguồn xung (công suất tự đổi): Δh3 rõ và lớn so với ΔP */
static bool core_is_variable(const nilm_event_t *e)
{
    const int32_t h = core_abs(e->dh3_mA);
    return h >= NILM_EV_MIN_H3 && core_abs(e->dp_dW) <= NILM_SMPS_P_PER_H3 * h;
}

/* Thiết bị cls vừa bật: thêm vào cuối, hoặc ghi đè tại chỗ nếu đang chạy (như gán dict); bắt đầu bám mức */
static void core_set_run(nilm_core_t *c, int8_t cls, const nilm_event_t *e)
{
    int32_t i = core_find_run(c, cls);
    if (i < 0) {
        if (c->n_run >= NILM_CLASS_MAX) {
            return;                                 /* không xảy ra: mỗi lớp chiếm tối đa một chỗ */
        }
        i = (int32_t)c->n_run;
        c->n_run++;
    }
    nilm_run_t *r = &c->run[i];
    r->p_dW = e->dp_dW;
    r->q_dvar = e->dq_dvar;
    r->h3_mA = e->dh3_mA;
    r->t_on_ms = e->t_ms;
    r->cls = cls;
    r->variable = core_is_variable(e);
    c->track = cls;
    c->track_base = c->det.before;
    c->track_n = 0U;
}

/* Gộp dao động của nguồn xung vào mức của nó */
static void core_absorb(nilm_run_t *r, const nilm_event_t *e)
{
    const int32_t p = r->p_dW + e->dp_dW;
    const int32_t h = r->h3_mA + e->dh3_mA;
    r->p_dW = p > 0 ? p : 0;
    r->q_dvar += e->dq_dvar;
    r->h3_mA = h > 0 ? h : 0;
}

/* Nguồn xung run[idx] còn chạy sau sự kiện: h3 còn cao hơn nền + các thiết bị còn lại quá NILM_OFF_RES_H3 */
static bool core_present(const nilm_core_t *c, uint32_t idx)
{
    if (!c->has_base) {
        return false;
    }
    int32_t rest = 0;
    for (uint32_t i = 0; i < c->n_run; i++) {
        if (i != idx) {
            rest += c->run[i].h3_mA;
        }
    }
    return c->det.after.h3_mA - c->base.h3_mA - rest > NILM_OFF_RES_H3;
}

/* Thiết bị đang chạy gần x nhất (n_run > 0): duyệt theo thứ tự bật, '<' chặt nên bằng nhau thì thiết bị trước thắng */
static uint32_t core_nearest(const nilm_core_t *c, const nilm_knn_t *k, const int32_t x[3], int64_t *dist)
{
    int32_t zx[3];
    nilm_knn_z(k, x, zx);
    uint32_t best = 0;
    int64_t best_d = -1;
    for (uint32_t i = 0; i < c->n_run; i++) {
        const nilm_run_t *r = &c->run[i];
        int32_t xr[3];
        int32_t zr[3];
        nilm_knn_feat(r->p_dW, r->q_dvar, r->h3_mA, xr);
        nilm_knn_z(k, xr, zr);
        const int64_t d = nilm_knn_dist(zx, zr);
        if (best_d < 0 || d < best_d) {
            best = i;
            best_d = d;
        }
    }
    *dist = best_d;
    return best;
}

/* Không có sự kiện: cập nhật mức nền và bám mức thiết bị vừa bật */
static void core_idle(nilm_core_t *c)
{
    nilm_lvl_t lvl;
    const bool have = nilm_det_level(&c->det, &lvl);
    if (c->n_run == 0U && have
        && (!c->has_base || (core_abs(lvl.p_dW - c->base.p_dW) <= NILM_BASE_DRIFT_DW
                             && core_abs(lvl.h3_mA - c->base.h3_mA) <= NILM_BASE_DRIFT_H3))) {
        c->base = lvl;
        c->has_base = true;
    }
    if (c->track < 0) {
        return;
    }
    c->track_n++;
    const int32_t i = core_find_run(c, c->track);
    if (c->track_n > NILM_TRACK_N || i < 0) {
        c->track = -1;
    } else if (have) {
        nilm_run_t *r = &c->run[i];
        r->p_dW = lvl.p_dW - c->track_base.p_dW;
        r->q_dvar = lvl.q_dvar - c->track_base.q_dvar;
        r->h3_mA = lvl.h3_mA - c->track_base.h3_mA;
    }
}

/* Sự kiện BẬT: học (nếu đang chờ) hoặc phân lớp; false nếu chỉ là dao động của nguồn xung đang chạy */
static bool core_on(nilm_core_t *c, nilm_knn_t *k, nilm_train_t *t, const nilm_event_t *e, const int32_t x[3],
                    nilm_decision_t *d)
{
    int8_t dev = -1;
    if (c->learn[0] != '\0') {
        if (nilm_train_learn_add(t, c->learn, x) == APP_OK) {
            nilm_knn_fit(k, t);
            dev = nilm_train_find(t, c->learn);
            d->learned = true;
        }
        memset(c->learn, 0, sizeof c->learn);     /* học được hay không đều hết lượt */
    }
    if (!d->learned) {
        int64_t best;
        dev = nilm_knn_classify(k, t, x, &best);
        const int32_t i = dev >= 0 ? core_find_run(c, dev) : -1;
        if (i >= 0 && c->run[i].variable) {
            core_absorb(&c->run[i], e);
            return false;
        }
    }
    if (dev >= 0) {
        core_set_run(c, dev, e);
    }
    d->cls = dev;
    return true;
}

/* Sự kiện TẮT; false nếu chỉ là dao động của nguồn xung còn chạy */
static bool core_off(nilm_core_t *c, const nilm_knn_t *k, const nilm_event_t *e, const int32_t x[3],
                     nilm_decision_t *d)
{
    if (c->n_run == 0U || k->n == 0U) {
        return true;                                /* không xác định */
    }
    int64_t dist;
    const uint32_t i = core_nearest(c, k, x, &dist);
    nilm_run_t *r = &c->run[i];
    if (r->variable) {
        if (core_present(c, i)) {
            core_absorb(r, e);
            return false;
        }
    } else {
        const int64_t rej = (uint8_t)r->cls < NILM_CLASS_MAX ? k->reject_of[r->cls] : k->reject;
        if (dist > rej) {
            return true;                            /* không xác định */
        }
    }
    d->cls = r->cls;
    core_remove_run(c, i);
    return true;
}

void nilm_core_init(nilm_core_t *c)
{
    memset(c, 0, sizeof *c);
    nilm_det_init(&c->det);
    c->track = -1;
}

void nilm_core_learn(nilm_core_t *c, const char *name)
{
    memset(c->learn, 0, sizeof c->learn);
    if (name == NULL) {
        return;
    }
    for (uint32_t i = 0; i + 1U < NILM_NAME_LEN && name[i] != '\0'; i++) {
        c->learn[i] = name[i];
    }
}

bool nilm_core_push(nilm_core_t *c, nilm_knn_t *k, nilm_train_t *t, const nilm_sample_t *s, nilm_decision_t *d)
{
    nilm_event_t e;
    if (!nilm_det_push(&c->det, s, &e)) {
        core_idle(c);
        return false;
    }
    c->track = -1;
    int32_t x[3];
    nilm_knn_feat(e.dp_dW, e.dq_dvar, e.dh3_mA, x);
    const bool on = core_abs(e.dp_dW) >= NILM_EV_MIN_DW ? e.dp_dW > 0 : e.dh3_mA > 0;
    d->t_ms = e.t_ms;
    d->act = on ? (uint8_t)NILM_ACT_ON : (uint8_t)NILM_ACT_OFF;
    d->cls = -1;
    d->learned = false;
    d->dp_dW = e.dp_dW;
    d->dq_dvar = e.dq_dvar;
    d->dh3_mA = e.dh3_mA;
    const bool out = on ? core_on(c, k, t, &e, x, d) : core_off(c, k, &e, x, d);
    if (c->n_run == 0U) {
        c->base = c->det.after;                     /* không còn thiết bị đã biết nào chạy: mức sau sự kiện là nền mới */
        c->has_base = true;
    }
    return out;
}
