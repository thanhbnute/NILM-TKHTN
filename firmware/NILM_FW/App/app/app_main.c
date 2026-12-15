/* app_main.c — xem app_main.h. Khởi tạo phần App/, tạo tĩnh hàng đợi và task theo APP_TASK_LIST, chuyển các
 * móc lỗi của CubeMX/FreeRTOS sang bsp_fault (ghi nguyên nhân vào thanh ghi backup rồi reset). */
#include "app_main.h"

#include <stdbool.h>

#include "FreeRTOS.h"
#include "task.h"
#include "cmsis_os2.h"

#include "app_assert.h"
#include "app_config.h"
#include "app_err.h"
#include "app_supervisor.h"
#include "app_tasks.h"
#include "bsp_fault.h"
#include "bsp_rtc.h"
#include "bsp_sys.h"
#include "bsp_uart.h"
#include "bsp_wdg.h"
#include "fmt.h"
#include "meas_frame.h"
#include "svc_calib.h"
#include "svc_cli.h"
#include "svc_comm.h"
#include "svc_energy.h"
#include "svc_meas.h"
#include "svc_nilm.h"
#include "svc_pzem.h"
#include "svc_storage.h"
#include "svc_ui.h"

typedef struct {
    const char *name;
    osThreadFunc_t fn;
    APP_TASK_PRIO_TYPE prio;
    uint32_t words;
} app_main_task_t;

#define APP_MAIN_DEF_(id, name, fn, prio, words) {name, fn, prio, words},
#define APP_MAIN_WORDS_(id, name, fn, prio, words) +(words)
#define APP_MAIN_POOL_WORDS (0U APP_TASK_LIST(APP_MAIN_WORDS_))

static const app_main_task_t s_tasks[APP_TASK_COUNT] = {APP_TASK_LIST(APP_MAIN_DEF_)};

/* Ngăn xếp mọi task trong một vùng tĩnh (StackType_t = 32 bit trên Cortex-M3), căn 8 B theo AAPCS */
static StackType_t s_stack_pool[APP_MAIN_POOL_WORDS] __attribute__((aligned(8)));
static StaticTask_t s_tcb[APP_TASK_COUNT];
static osThreadId_t s_tid[APP_TASK_COUNT];

static StaticQueue_t s_q_stream_cb;
static uint8_t s_q_stream_buf[COMM_STREAM_DEPTH * sizeof(MeasFrame)];
static StaticQueue_t s_q_storage_cb;
static uint8_t s_q_storage_buf[STORAGE_QUEUE_DEPTH];
static StaticQueue_t s_q_meas_cb;
static uint8_t s_q_meas_buf[NILM_QUEUE_DEPTH * sizeof(MeasFrame)];
static StaticSemaphore_t s_mtx_nilm_cb;

static uint32_t s_boot_tx_err;   /* gửi dòng khởi động lỗi (chưa cắm PC thì vẫn chạy tiếp); xem bằng debugger */

/* Gửi dòng khởi động: phiên bản, nguyên nhân reset, lỗi nặng lần trước, nguồn hiệu chuẩn */
static void boot_banner(void)
{
    char b[96];
    fmt_t f;
    fmt_init(&f, b, (uint16_t)sizeof b);
    fmt_str(&f, "\r\nNILM " APP_FW_VERSION_STR " rst=");
    fmt_str(&f, bsp_fault_reset_name(bsp_fault_reset_cause()));
    bsp_fault_rec_t r;
    if (bsp_fault_last(&r)) {
        fmt_str(&f, " last=");
        fmt_str(&f, bsp_fault_cause_name(r.cause));
        fmt_char(&f, ' ');
        fmt_str(&f, r.name);
    }
    fmt_str(&f, svc_calib_is_default() ? " cal=default\r\n" : " cal=flash\r\n");
    if (bsp_uart_pc_send_blocking((const uint8_t *)b, f.len, 50U) != APP_OK) {
        s_boot_tx_err++;
    }
}

void app_main_init(void)
{
    bsp_fault_init();      /* đọc + xóa nguyên nhân reset, nối APP_ASSERT vào ghi lỗi */
    bsp_sys_init();
    bsp_wdg_init();
    bsp_rtc_init();        /* cần DBP (bsp_fault_init); không chờ LSE, T_NILM gọi bsp_rtc_poll mỗi 1 s */
    bsp_wdg_refresh();
    svc_calib_init();      /* đọc flash (svc_storage), chưa cần RTOS */
    svc_nilm_init();       /* nạp tập học trang 62, chưa cần RTOS */
    svc_energy_init();     /* nạp nhật ký kWh trang 63, gắn tập học vừa nạp; cần bsp_rtc_init, svc_nilm_init */
    boot_banner();
}

/* Tạo 1 hàng đợi tĩnh; NULL là lỗi cấu hình (không thể xảy ra khi bộ nhớ đủ) */
static osMessageQueueId_t queue_new(const char *name, uint32_t count, uint32_t size, StaticQueue_t *cb,
                                    uint8_t *buf, uint32_t buf_size)
{
    osMessageQueueAttr_t a = {0};
    a.name = name;
    a.cb_mem = cb;
    a.cb_size = sizeof(StaticQueue_t);
    a.mq_mem = buf;
    a.mq_size = buf_size;
    osMessageQueueId_t q = osMessageQueueNew(count, size, &a);
    APP_ASSERT(q != NULL);
    return q;
}

void app_main_create_tasks(void)
{
    osMessageQueueId_t q_stream = queue_new("q_stream", COMM_STREAM_DEPTH, sizeof(MeasFrame), &s_q_stream_cb,
                                            s_q_stream_buf, sizeof s_q_stream_buf);
    osMessageQueueId_t q_storage = queue_new("q_storage", STORAGE_QUEUE_DEPTH, 1U, &s_q_storage_cb,
                                             s_q_storage_buf, sizeof s_q_storage_buf);
    osMessageQueueId_t q_meas = queue_new("q_meas", NILM_QUEUE_DEPTH, sizeof(MeasFrame), &s_q_meas_cb,
                                          s_q_meas_buf, sizeof s_q_meas_buf);
    osMutexAttr_t ma = {0};
    ma.name = "m_nilm";
    ma.attr_bits = osMutexPrioInherit;      /* T_UI (Low) giữ khóa không chặn T_NILM lâu */
    ma.cb_mem = &s_mtx_nilm_cb;
    ma.cb_size = sizeof(StaticSemaphore_t);
    osMutexId_t mtx_nilm = osMutexNew(&ma);
    APP_ASSERT(mtx_nilm != NULL);
    svc_meas_bind(q_stream, q_meas);
    svc_comm_bind(q_stream);
    svc_storage_bind(q_storage);
    svc_nilm_bind(q_meas, mtx_nilm);

    uint32_t off = 0;
    for (uint8_t k = 0; k < APP_TASK_COUNT; k++) {
        osThreadAttr_t a = {0};
        a.name = s_tasks[k].name;
        a.cb_mem = &s_tcb[k];
        a.cb_size = sizeof(StaticTask_t);
        a.stack_mem = &s_stack_pool[off];
        a.stack_size = s_tasks[k].words * sizeof(StackType_t);
        a.priority = s_tasks[k].prio;
        s_tid[k] = osThreadNew(s_tasks[k].fn, NULL, &a);
        APP_ASSERT(s_tid[k] != NULL);
        off += s_tasks[k].words;
    }
    APP_ASSERT(off == APP_MAIN_POOL_WORDS);
    svc_cli_set_threads(s_tid, (uint8_t)APP_TASK_COUNT);
}

void app_main_default_task(void)
{
    osThreadExit();
}

void app_main_on_cube_error(void)
{
    bsp_fault_on_cube_error();
}

void app_main_on_rtos_assert(const char *file, uint32_t line)
{
    bsp_fault_on_rtos_assert(file, line);
}

void app_main_on_stack_overflow(const char *task_name)
{
    bsp_fault_on_stack_overflow(task_name);
}

void app_main_on_malloc_failed(void)
{
    bsp_fault_on_malloc_failed();
}
