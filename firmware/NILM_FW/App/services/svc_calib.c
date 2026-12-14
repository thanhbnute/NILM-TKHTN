/* svc_calib.c — Giữ hiệu chuẩn đang dùng trong RAM */
#include "svc_calib.h"

#include "FreeRTOS.h"
#include "task.h"

#include "svc_storage.h"

static dsp_calib_t s_cal;
static bool s_is_default;
static app_err_t s_load_err;

void svc_calib_init(void)
{
    dsp_calib_t c;
    s_load_err = svc_storage_load_calib(&c);
    if (s_load_err == APP_OK) {
        s_load_err = dsp_calib_check(&c);
    }
    if (s_load_err == APP_OK) {
        s_cal = c;
        s_is_default = false;
    } else {
        dsp_calib_default(&s_cal);
        s_is_default = true;
    }
}

void svc_calib_get(dsp_calib_t *c)
{
    taskENTER_CRITICAL();
    *c = s_cal;
    taskEXIT_CRITICAL();
}

app_err_t svc_calib_set(const dsp_calib_t *c)
{
    app_err_t e = dsp_calib_check(c);
    if (e != APP_OK) {
        return e;
    }
    taskENTER_CRITICAL();
    s_cal = *c;
    s_is_default = false;
    taskEXIT_CRITICAL();
    return APP_OK;
}

void svc_calib_set_default(void)
{
    dsp_calib_t c;
    dsp_calib_default(&c);
    taskENTER_CRITICAL();
    s_cal = c;
    s_is_default = true;
    taskEXIT_CRITICAL();
}

bool svc_calib_is_default(void)
{
    return s_is_default;
}

app_err_t svc_calib_load_result(void)
{
    return s_load_err;
}
