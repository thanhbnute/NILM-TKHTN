/* svc_nilm.c — T_NILM: MeasFrame → Decimator → Nilm → vòng sự kiện, svc_energy. Mọi trạng thái nằm sau mutex NILM. */
#include "svc_nilm.h"

#include <string.h>

#include "alive.h"
#include "app_assert.h"
#include "app_tasks.h"
#include "bsp_sys.h"
#include "meas_frame.h"
#include "nilm_core.h"
#include "nilm_dec.h"
#include "nilm_knn.h"
#include "svc_energy.h"
#include "svc_storage.h"

_Static_assert(PROTO_NILM_NAME_LEN == NILM_NAME_LEN, "tên trong proto_nilm_ev_t phải dài bằng tên lớp");
_Static_assert(PROTO_NILM_ACT_ON == NILM_ACT_ON && PROTO_NILM_ACT_OFF == NILM_ACT_OFF, "act trong khung = act của Nilm");
_Static_assert(NILM_EV_RING >= 1U && NILM_EV_RING <= 255U, "vòng sự kiện đếm bằng uint8_t");

static osMessageQueueId_t s_q;
static osMutexId_t s_mtx;

/* ---- Sau mutex (tick 1 ms nên NILM_LOCK_MS dùng thẳng làm số tick) */
static nilm_train_t s_train;
static nilm_knn_t s_knn;
static nilm_core_t s_core;
static nilm_dec_t s_dec;
static bool s_dirty;                        /* tập học đổi: T_NILM fit lại trước khung kế tiếp */
static uint32_t s_learn_t0;                 /* bsp_sys_ms() lúc nhận lệnh học */
static proto_nilm_ev_t s_ev[NILM_EV_RING];  /* vòng sự kiện chờ T_Comm */
static uint8_t s_ev_head;                   /* chỉ số sự kiện cũ nhất */
static uint8_t s_ev_n;                      /* số sự kiện đang chờ */
static proto_nilm_ev_t s_last;              /* sự kiện gần nhất (cho OLED, không bị pop) */
static bool s_has_ev;
static svc_nilm_status_t s_cnt;             /* chỉ dùng các trường số đếm và load */

void svc_nilm_bind(osMessageQueueId_t q_meas, osMutexId_t mtx)
{
    s_q = q_meas;
    s_mtx = mtx;
}

/* Xóa Decimator và Nilm (kể cả lượt học); gọi khi giữ khóa hoặc trước RTOS */
static void reset_run(void)
{
    nilm_dec_init(&s_dec);
    nilm_core_init(&s_core);
}

void svc_nilm_init(void)
{
    memset(&s_cnt, 0, sizeof s_cnt);
    s_cnt.load = svc_storage_load_nilm(&s_train);   /* hỏng hay trắng thì tập học rỗng */
    nilm_knn_fit(&s_knn, &s_train);
    s_dirty = false;
    reset_run();
    s_ev_head = 0U;
    s_ev_n = 0U;
    s_has_ev = false;
}

app_err_t svc_nilm_lock(uint32_t timeout_ms)
{
    if (s_mtx == NULL) {
        return APP_ERR_STATE;
    }
    return osMutexAcquire(s_mtx, timeout_ms) == osOK ? APP_OK : APP_ERR_TIMEOUT;
}

void svc_nilm_unlock(void)
{
    (void)osMutexRelease(s_mtx);    /* chỉ lỗi khi không giữ khóa: lỗi lập trình, không có cách xử lý tại chỗ */
}

const nilm_train_t *svc_nilm_train_locked(void)
{
    return &s_train;
}

/* Ghi quyết định vào vòng sự kiện (tên chép ngay lúc này); đầy thì bỏ sự kiện cũ nhất. Giữ khóa khi gọi. */
static void ev_put(const nilm_decision_t *d)
{
    proto_nilm_ev_t ev;
    memset(&ev, 0, sizeof ev);
    ev.t_ms = d->t_ms;
    ev.act = d->act;
    ev.flags = (uint8_t)((d->learned ? PROTO_NILM_FL_LEARNED : 0U) | (d->cls < 0 ? PROTO_NILM_FL_UNKNOWN : 0U));
    ev.n_run = s_core.n_run;
    ev.dp_dW = d->dp_dW;
    ev.dq_dvar = d->dq_dvar;
    ev.dh3_mA = d->dh3_mA;
    if (d->cls >= 0) {
        memcpy(ev.name, s_train.name[(uint8_t)d->cls], sizeof ev.name);
    }
    s_cnt.events++;
    if (d->cls < 0) {
        s_cnt.unknown++;
    }
    if (d->learned) {
        s_cnt.learned++;
    }
    if (s_ev_n == (uint8_t)NILM_EV_RING) {
        s_ev_head = (uint8_t)((s_ev_head + 1U) % NILM_EV_RING);
        s_ev_n--;
        s_cnt.ev_lost++;
    }
    s_ev[(s_ev_head + s_ev_n) % NILM_EV_RING] = ev;
    s_ev_n++;
    s_last = ev;
    s_has_ev = true;
}

/* Xử lý 1 khung khi giữ khóa: fit lại, hủy học quá hạn, Decimator → Nilm → vòng sự kiện, rồi cộng điện năng */
static void step(const MeasFrame *m)
{
    if (s_dirty) {
        nilm_knn_fit(&s_knn, &s_train);
        s_dirty = false;
    }
    if (s_core.learn[0] != '\0' && bsp_sys_ms() - s_learn_t0 >= NILM_LEARN_TIMEOUT_MS) {
        nilm_core_learn(&s_core, NULL);
        s_cnt.learn_timeouts++;
    }
    nilm_sample_t s;
    nilm_decision_t d;
    if (nilm_dec_push(&s_dec, m, &s) && nilm_core_push(&s_core, &s_knn, &s_train, &s, &d)) {
        ev_put(&d);
        svc_energy_event_locked(&d);
    }
    svc_energy_frame_locked(m, &s_core);    /* sau Nilm: danh sách đang chạy đã cập nhật theo khung này */
}

void svc_nilm_task(void *arg)
{
    (void)arg;
    APP_ASSERT(s_q != NULL && s_mtx != NULL);
    uint32_t miss = 0;      /* khung bỏ vì khóa quá hạn, cộng vào lock_timeouts khi khóa được */
    for (;;) {
        alive_beat((uint8_t)APP_TASK_NILM);
        MeasFrame m;
        /* hết hạn chờ khung (ADC dừng) vẫn lấy khóa để tick: đồng hồ, sang ngày, gắn tập học vẫn chạy */
        const bool got = osMessageQueueGet(s_q, &m, NULL, NILM_WAIT_MS) == osOK;
        if (svc_nilm_lock(NILM_LOCK_MS) != APP_OK) {
            if (got) {
                miss++;     /* chỉ đếm khi có khung bị bỏ */
            }
            continue;
        }
        s_cnt.lock_timeouts += miss;
        miss = 0;
        if (got) {
            step(&m);
        }
        svc_energy_tick_locked(bsp_sys_ms(), &s_train);
        svc_nilm_unlock();
    }
}

app_err_t svc_nilm_add(const char *name, const int32_t x[3])
{
    app_err_t e = svc_nilm_lock(NILM_LOCK_MS);
    if (e != APP_OK) {
        return e;
    }
    e = nilm_train_add(&s_train, name, x);
    if (e == APP_OK) {
        s_dirty = true;
    }
    svc_nilm_unlock();
    return e;
}

app_err_t svc_nilm_clear(void)
{
    app_err_t e = svc_nilm_lock(NILM_LOCK_MS);
    if (e != APP_OK) {
        return e;
    }
    nilm_train_clear(&s_train);
    s_dirty = true;
    reset_run();
    svc_nilm_unlock();
    return APP_OK;
}

app_err_t svc_nilm_reset(void)
{
    app_err_t e = svc_nilm_lock(NILM_LOCK_MS);
    if (e != APP_OK) {
        return e;
    }
    reset_run();
    svc_nilm_unlock();
    return APP_OK;
}

app_err_t svc_nilm_learn(const char *name)
{
    const bool cancel = name == NULL || name[0] == '\0';
    if (!cancel && !nilm_train_name_ok(name)) {
        return APP_ERR_PARAM;
    }
    app_err_t e = svc_nilm_lock(NILM_LOCK_MS);
    if (e != APP_OK) {
        return e;
    }
    if (cancel) {
        nilm_core_learn(&s_core, NULL);
    } else if (s_train.n >= NILM_TRAIN_MAX ||
               (nilm_train_find(&s_train, name) < 0 && s_train.n_cls >= NILM_CLASS_MAX)) {
        e = APP_ERR_FULL;
    } else {
        nilm_core_learn(&s_core, name);
        s_learn_t0 = bsp_sys_ms();
    }
    svc_nilm_unlock();
    return e;
}

app_err_t svc_nilm_status(svc_nilm_status_t *st)
{
    app_err_t e = svc_nilm_lock(NILM_LOCK_MS);
    if (e != APP_OK) {
        return e;
    }
    *st = s_cnt;
    st->n_smp = s_train.n;
    st->n_cls = s_train.n_cls;
    st->n_run = s_core.n_run;
    st->fitted = !s_dirty && s_knn.n > 0U;
    st->crc = nilm_train_crc(&s_train);
    memcpy(st->learn, s_core.learn, sizeof st->learn);
    svc_nilm_unlock();
    return APP_OK;
}

app_err_t svc_nilm_view(svc_nilm_view_t *v)
{
    app_err_t e = svc_nilm_lock(NILM_LOCK_MS);
    if (e != APP_OK) {
        return e;
    }
    memset(v, 0, sizeof *v);
    v->n_smp = s_train.n;
    v->n_run = s_core.n_run;
    for (uint32_t i = 0; i < s_core.n_run && i < NILM_VIEW_RUN; i++) {
        const nilm_run_t *r = &s_core.run[i];
        memcpy(v->run_name[i], s_train.name[(uint8_t)r->cls], sizeof v->run_name[i]);
        v->run_p_dW[i] = r->p_dW;
    }
    v->has_ev = s_has_ev;
    v->last = s_last;
    memcpy(v->learn, s_core.learn, sizeof v->learn);
    if (v->learn[0] != '\0') {
        const uint32_t used = bsp_sys_ms() - s_learn_t0;
        v->learn_left_ms = used < NILM_LEARN_TIMEOUT_MS ? NILM_LEARN_TIMEOUT_MS - used : 0U;
    }
    svc_nilm_unlock();
    return APP_OK;
}

app_err_t svc_nilm_class(uint8_t cls, char name[NILM_NAME_LEN], uint8_t *count)
{
    app_err_t e = svc_nilm_lock(NILM_LOCK_MS);
    if (e != APP_OK) {
        return e;
    }
    if (cls >= s_train.n_cls) {
        e = APP_ERR_RANGE;
    } else {
        memcpy(name, s_train.name[cls], NILM_NAME_LEN);
        *count = nilm_train_count(&s_train, cls);
    }
    svc_nilm_unlock();
    return e;
}

bool svc_nilm_pop_event(proto_nilm_ev_t *ev)
{
    if (svc_nilm_lock(NILM_LOCK_MS) != APP_OK) {
        return false;
    }
    const bool ok = s_ev_n > 0U;
    if (ok) {
        *ev = s_ev[s_ev_head];
        s_ev_head = (uint8_t)((s_ev_head + 1U) % NILM_EV_RING);
        s_ev_n--;
    }
    svc_nilm_unlock();
    return ok;
}

void svc_nilm_drop_events(void)
{
    if (svc_nilm_lock(NILM_LOCK_MS) != APP_OK) {
        return;     /* lần gọi sau sẽ bỏ */
    }
    s_ev_n = 0U;
    svc_nilm_unlock();
}
