/* test_vloss.c — Test PC cho dsp_vloss (phát hiện mất điện nhanh, firmware v1.1) */
#include <string.h>

#include "dsp_vloss.h"
#include "meas_frame.h"
#include "tcheck.h"

static bool push(dsp_vloss_t *v, int32_t v_mV, uint8_t flags)
{
    MeasFrame m;
    memset(&m, 0, sizeof m);
    m.v_mV = v_mV;
    m.flags = flags;
    return dsp_vloss_push(v, &m);
}

/* n khung có VALID; trả true nếu có khung nào trả true */
static bool push_n(dsp_vloss_t *v, uint32_t n, int32_t v_mV, uint8_t flags)
{
    bool any = false;
    for (uint32_t i = 0; i < n; i++) {
        any = push(v, v_mV, flags) || any;
    }
    return any;
}

TEST(dsp_vloss_arms_after_50_frames)
{
    dsp_vloss_t v;
    dsp_vloss_init(&v);
    CHECK(!push_n(&v, 49U, 230000, MEAS_FLAG_VALID));
    CHECK(!push(&v, 50000, MEAS_FLAG_VALID));          /* chưa canh: sụt áp không báo */
    CHECK(!push_n(&v, 50U, 230000, MEAS_FLAG_VALID));  /* 49 khung trước mất vì khung 50 V đã đặt lại */
    CHECK(push(&v, 50000, MEAS_FLAG_VALID));
}

TEST(dsp_vloss_trips_once)
{
    dsp_vloss_t v;
    dsp_vloss_init(&v);
    CHECK(!push_n(&v, 50U, 230000, MEAS_FLAG_VALID));
    CHECK(push(&v, 0, MEAS_FLAG_VALID));
    CHECK(!push_n(&v, 10U, 0, MEAS_FLAG_VALID));
    CHECK(!push_n(&v, 50U, 230000, MEAS_FLAG_VALID));
    CHECK(push(&v, 0, MEAS_FLAG_VALID));
}

TEST(dsp_vloss_usb_never_arms)
{
    dsp_vloss_t v;
    dsp_vloss_init(&v);
    CHECK(!push_n(&v, 1000U, 0, MEAS_FLAG_VALID));
}

TEST(dsp_vloss_needs_valid_and_continuous)
{
    dsp_vloss_t v;
    dsp_vloss_init(&v);
    CHECK(!push_n(&v, 50U, 230000, 0U));
    CHECK(!push(&v, 0, MEAS_FLAG_VALID));
    dsp_vloss_init(&v);
    CHECK(!push_n(&v, 30U, 230000, MEAS_FLAG_VALID));
    CHECK(!push(&v, 150000, MEAS_FLAG_VALID));         /* dưới KWH_VARM_MV: đếm lại từ đầu */
    CHECK(!push_n(&v, 30U, 230000, MEAS_FLAG_VALID));
    CHECK(!push(&v, 0, MEAS_FLAG_VALID));
    dsp_vloss_init(&v);
    CHECK(!push_n(&v, 30U, 230000, MEAS_FLAG_VALID));
    CHECK(!push(&v, 150000, MEAS_FLAG_VALID));
    CHECK(!push_n(&v, 30U, 230000, MEAS_FLAG_VALID));
    CHECK(!push_n(&v, 20U, 230000, MEAS_FLAG_VALID));
    CHECK(push(&v, 0, MEAS_FLAG_VALID));
}

TEST(dsp_vloss_threshold_edges)
{
    dsp_vloss_t v;
    dsp_vloss_init(&v);
    CHECK(!push_n(&v, 50U, 230000, MEAS_FLAG_VALID));
    CHECK(!push(&v, 110000, MEAS_FLAG_VALID));
    CHECK(push(&v, 109999, MEAS_FLAG_VALID));
}
