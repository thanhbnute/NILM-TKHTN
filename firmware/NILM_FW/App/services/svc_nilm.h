/* svc_nilm.h — Nhận dạng thiết bị: vòng lặp T_NILM (Decimator → Nilm), tập học, vòng sự kiện, ảnh chụp cho OLED
 * Lớp      : services
 * Vào/Ra   : vào MeasFrame 50 Hz qua hàng đợi qMeas (T_Measure gửi mọi khung); ra quyết định BẬT/TẮT trong vòng
 *            sự kiện NILM_EV_RING × proto_nilm_ev_t (T_Comm lấy), ảnh chụp svc_nilm_view_t (T_UI), số đếm (lệnh "nilm")
 * Gọi từ   : app_main (bind, init trước RTOS); T_NILM (svc_nilm_task); T_Comm (lệnh CLI, pop_event);
 *            T_UI (view, status, class; learn khi học bằng nút, clear khi giữ 2 nút); T_Storage (lock/train_locked/unlock khi ghi tập học); svc_energy (lock/unlock trong
 *            sum/dev/set_time/reset_month/pack; train_locked lúc init)
 * Dùng chung: tập học, kNN, trạng thái Nilm, vòng sự kiện, số đếm và trạng thái svc_energy nằm sau 1 mutex (kế thừa
 *            ưu tiên, app_main tạo tĩnh). Mọi hàm (trừ bind, init, task) khóa tối đa NILM_LOCK_MS rồi mở. T_NILM giữ
 *            khóa mỗi khung (step + svc_energy_*_locked) và mỗi lần hết hạn chờ khung (svc_energy_tick_locked)
 * Lỗi      : khóa quá hạn → APP_ERR_TIMEOUT (T_NILM: lock_timeouts++, bỏ khung, Decimator tự gom lại);
 *            vòng sự kiện đầy → bỏ sự kiện cũ nhất, ev_lost++; học không có sự kiện BẬT trong
 *            NILM_LEARN_TIMEOUT_MS → hủy, learn_timeouts++
 * Hằng số  : NILM_QUEUE_DEPTH, NILM_WAIT_MS, NILM_LOCK_MS, NILM_LEARN_TIMEOUT_MS, NILM_EV_RING, NILM_VIEW_RUN
 *            (app_config.h); PROTO_NILM_* (proto.h)
 * Cách thử : thuật toán thử trên PC (host_test.py: nilm_vec_*); trên mạch: lệnh "nilm", "learn",
 *            "stat" xem nilm_drop; so quyết định với python/nilm_eval.py board (Task 9) */
#ifndef SVC_NILM_H
#define SVC_NILM_H

#include <stdbool.h>
#include <stdint.h>

#include "cmsis_os2.h"

#include "app_config.h"
#include "app_err.h"
#include "nilm_train.h"
#include "proto.h"

typedef struct {
    uint8_t n_smp;                  /* số mẫu học */
    uint8_t n_cls;                  /* số lớp */
    uint8_t n_run;                  /* số thiết bị đang chạy */
    bool fitted;                    /* kNN đã fit theo tập học hiện tại (có ≥ 1 mẫu) */
    uint16_t crc;                   /* CRC16 của tập học 612 B (so với python/nilm_eval.py) */
    uint32_t events;                /* số quyết định BẬT/TẮT từ lúc khởi động */
    uint32_t unknown;               /* trong đó không xác định */
    uint32_t learned;               /* số sự kiện BẬT đã học */
    uint32_t lock_timeouts;         /* T_NILM bỏ khung vì chờ mutex quá hạn */
    uint32_t ev_lost;               /* sự kiện bị đè vì vòng sự kiện đầy */
    uint32_t learn_timeouts;        /* lượt học bị hủy vì quá NILM_LEARN_TIMEOUT_MS */
    app_err_t load;                 /* kết quả nạp tập học lúc khởi động (APP_ERR_EMPTY: chưa lưu) */
    char learn[NILM_NAME_LEN];      /* tên đang chờ học; "" = không học */
} svc_nilm_status_t;

typedef struct {
    uint8_t n_smp;                                  /* số mẫu học (0: OLED nhắc học) */
    uint8_t n_run;                                  /* tổng số thiết bị đang chạy (có thể > NILM_VIEW_RUN) */
    char run_name[NILM_VIEW_RUN][NILM_NAME_LEN];    /* NILM_VIEW_RUN thiết bị bật sớm nhất */
    int32_t run_p_dW[NILM_VIEW_RUN];                /* công suất từng thiết bị, 0,1 W */
    bool has_ev;                                    /* đã có sự kiện nào chưa */
    proto_nilm_ev_t last;                           /* sự kiện gần nhất */
    char learn[NILM_NAME_LEN];                      /* tên đang chờ học; "" = không học */
    uint32_t learn_left_ms;                         /* thời gian học còn lại */
} svc_nilm_view_t;

/* Nhận hàng đợi qMeas (MeasFrame) và mutex NILM. Gọi 1 lần từ app_main trước khi RTOS chạy. */
void svc_nilm_bind(osMessageQueueId_t q_meas, osMutexId_t mtx);

/* Nạp tập học từ trang flash 62 (hỏng hay trắng thì rỗng, xem load trong status) rồi fit; xóa trạng thái chạy.
 * Gọi 1 lần trước khi RTOS chạy. */
void svc_nilm_init(void);

/* Vòng lặp T_NILM: chờ khung, fit lại khi tập học đổi, hủy học quá hạn, Decimator → Nilm → vòng sự kiện → cộng điện
 * năng (svc_energy); mỗi vòng, kể cả khi hết hạn chờ khung: svc_energy_tick_locked (tự giới hạn 1 s) */
void svc_nilm_task(void *arg);

/* Thêm 1 mẫu học x = (|ΔP| 0,1 W, |ΔQ| 0,1 var, |Δh3| mA) cho lớp name; T_NILM fit lại ở khung kế tiếp.
 * Lỗi của nilm_train_add (PARAM/RANGE/FULL) hoặc APP_ERR_TIMEOUT. */
APP_MUST_CHECK app_err_t svc_nilm_add(const char *name, const int32_t x[3]);

/* Xóa tập học và trạng thái chạy (chưa ghi flash) */
APP_MUST_CHECK app_err_t svc_nilm_clear(void);

/* Chỉ xóa trạng thái chạy (Decimator, Nilm, lượt học); giữ tập học */
APP_MUST_CHECK app_err_t svc_nilm_reset(void);

/* Học ở sự kiện BẬT kế tiếp với tên name; NULL hoặc "" = hủy học.
 * APP_ERR_PARAM: tên sai luật; APP_ERR_FULL: tên mới mà tập học đã đủ NILM_LEARN_CLS_MAX (6) lớp. */
APP_MUST_CHECK app_err_t svc_nilm_learn(const char *name);

/* Chép số đếm và tình trạng tập học vào st */
APP_MUST_CHECK app_err_t svc_nilm_status(svc_nilm_status_t *st);

/* Chép ảnh chụp cho trang OLED vào v */
APP_MUST_CHECK app_err_t svc_nilm_view(svc_nilm_view_t *v);

/* Tên và số mẫu của lớp cls; APP_ERR_RANGE khi cls ≥ số lớp */
APP_MUST_CHECK app_err_t svc_nilm_class(uint8_t cls, char name[NILM_NAME_LEN], uint8_t *count);

/* Lấy sự kiện cũ nhất khỏi vòng sự kiện; false khi rỗng hoặc khóa quá hạn */
bool svc_nilm_pop_event(proto_nilm_ev_t *ev);

/* Bỏ mọi sự kiện đang chờ (T_Comm gọi khi không gửi sự kiện lên PC) */
void svc_nilm_drop_events(void);

/* Khóa mutex NILM (svc_storage khi ghi tập học; svc_energy khi đọc/sửa điện năng); APP_ERR_TIMEOUT khi quá hạn,
 * APP_ERR_STATE khi chưa bind */
APP_MUST_CHECK app_err_t svc_nilm_lock(uint32_t timeout_ms);

/* Mở mutex NILM sau svc_nilm_lock thành công */
void svc_nilm_unlock(void);

/* Tập học; chỉ đọc khi đang giữ khóa (giữa svc_nilm_lock và svc_nilm_unlock) */
const nilm_train_t *svc_nilm_train_locked(void);

#endif
