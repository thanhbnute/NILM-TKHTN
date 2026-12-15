/* bsp_rtc.c — RTC bằng thanh ghi theo RM0008 mục 18. Không dùng HAL RTC: HAL F1 giữ ngày trong RAM nên mất khi reset
 * (quy tắc F6), và .ioc không bật RTC. bsp_fault_init đã bật xung PWR, BKP và bit DBP, nên ghi được RCC->BDCR (LSEON,
 * RTCSEL, RTCEN nằm trong miền backup) và các thanh ghi RTC. LSEBYP luôn để 0 (Blue Pill có thạch anh 32,768 kHz). */
#include "bsp_rtc.h"

#include <stdbool.h>
#include <stddef.h>

#include "app_config.h"
#include "bsp_sys.h"
#include "main.h"

#define REG16_MASK 0xFFFFU   /* PRL/CNT chia thành 2 thanh ghi 16 bit (RM0008 mục 18.4) */

static uint8_t s_state = BSP_RTC_OFF;
static uint32_t s_t0_ms;    /* bsp_sys_ms() lúc bật LSEON */
static uint32_t s_errors;

static void go_fail(void)
{
    s_state = BSP_RTC_FAIL;
    s_errors++;
}

/* Chờ bit mask của RTC->CRL lên 1, tối đa RTC_SPIN_MAX lần đọc (≈ 14 ms); true nếu đã lên */
static bool crl_wait(uint32_t mask)
{
    for (uint32_t k = 0; k < RTC_SPIN_MAX; k++) {
        if ((RTC->CRL & mask) != 0U) {
            return true;
        }
    }
    return false;
}

/* Xóa RSF rồi chờ phần cứng đặt lại: lúc đó thanh ghi RTC đọc qua APB1 đã khớp với lõi RTC. Bắt buộc sau reset,
 * trước khi đọc CNT (RM0008 mục 18.3.3) */
static bool sync_wait(void)
{
    RTC->CRL &= ~RTC_CRL_RSF;
    return crl_wait(RTC_CRL_RSF);
}

/* Vào chế độ cấu hình: chờ RTOFF (lần ghi trước đã xong) rồi đặt CNF (RM0008 mục 18.3.4, bước 1–2) */
static bool cfg_enter(void)
{
    if (!crl_wait(RTC_CRL_RTOFF)) {
        return false;
    }
    RTC->CRL |= RTC_CRL_CNF;
    return true;
}

/* Ghi PRL và CNT; chỉ gọi giữa cfg_enter và cfg_exit (bước 3) */
static void cfg_write(uint32_t sec)
{
    RTC->PRLH = (BSP_RTC_PRL >> 16) & REG16_MASK;
    RTC->PRLL = BSP_RTC_PRL & REG16_MASK;
    RTC->CNTH = (sec >> 16) & REG16_MASK;
    RTC->CNTL = sec & REG16_MASK;
}

/* Ra chế độ cấu hình: xóa CNF (lúc này phần cứng mới ghi, mất ≥ 3 chu kỳ RTCCLK) rồi chờ RTOFF (bước 4–5) */
static bool cfg_exit(void)
{
    RTC->CRL &= ~RTC_CRL_CNF;
    return crl_wait(RTC_CRL_RTOFF);
}

void bsp_rtc_init(void)
{
    const uint32_t bdcr = RCC->BDCR;
    const uint32_t sel = bdcr & RCC_BDCR_RTCSEL;
    const bool running = (bdcr & RCC_BDCR_RTCEN) != 0U && sel == RCC_BDCR_RTCSEL_LSE &&
                         (bdcr & RCC_BDCR_LSERDY) != 0U;
    if (running) {
        /* Có pin, RTC vẫn đếm bằng LSE: giữ nguyên PRL/CNT, chỉ chờ thanh ghi APB1 khớp lõi RTC */
        if (sync_wait()) {
            s_state = BSP_RTC_RUN;
        } else {
            go_fail();
        }
        return;
    }
    if (sel != RCC_BDCR_RTCSEL_NOCLOCK && sel != RCC_BDCR_RTCSEL_LSE) {
        /* RTCSEL chỉ ghi được 1 lần cho tới khi reset miền backup; đang là LSI/HSE (firmware khác) thì reset.
         * Việc này xóa BKP DR1–DR10, nhưng bsp_fault_init đã đọc và xóa bản ghi lỗi trước đó */
        RCC->BDCR = RCC_BDCR_BDRST;
        RCC->BDCR = 0U;
    }
    RCC->BDCR |= RCC_BDCR_LSEON;
    s_t0_ms = bsp_sys_ms();
    s_state = BSP_RTC_START;
}

void bsp_rtc_poll(uint32_t now_ms)
{
    if (s_state != BSP_RTC_START) {
        return;
    }
    const uint32_t bdcr = RCC->BDCR;
    if ((bdcr & RCC_BDCR_LSERDY) == 0U) {
        if (now_ms - s_t0_ms >= RTC_LSE_TIMEOUT_MS) {   /* phép trừ u32 đúng cả khi ms quay vòng */
            go_fail();   /* không thử lại tới lần khởi động sau */
        }
        return;
    }
    const uint32_t sel = bdcr & RCC_BDCR_RTCSEL;
    if (sel == RCC_BDCR_RTCSEL_NOCLOCK) {
        RCC->BDCR |= RCC_BDCR_RTCSEL_LSE;   /* ghi được 1 lần: chỉ đặt khi RTCSEL còn 0 */
    } else if (sel != RCC_BDCR_RTCSEL_LSE) {
        go_fail();   /* reset miền backup ở init không ăn: không chạy RTC bằng nguồn xung khác LSE */
        return;
    }
    RCC->BDCR |= RCC_BDCR_RTCEN;
    if (!sync_wait() || !cfg_enter()) {
        go_fail();
        return;
    }
    cfg_write(0U);
    if (!cfg_exit()) {
        go_fail();
        return;
    }
    s_state = BSP_RTC_RUN;
}

uint8_t bsp_rtc_state(void)
{
    return s_state;
}

const char *bsp_rtc_state_name(uint8_t st)
{
    static const char *const NAMES[] = {"OFF", "START", "RUN", "FAIL"};
    return (st < sizeof NAMES / sizeof NAMES[0]) ? NAMES[st] : "?";
}

app_err_t bsp_rtc_get(uint32_t *sec)
{
    if (sec == NULL) {
        return APP_ERR_PARAM;
    }
    if (s_state != BSP_RTC_RUN) {
        return APP_ERR_STATE;
    }
    const uint32_t hi1 = RTC->CNTH & REG16_MASK;
    uint32_t lo = RTC->CNTL & REG16_MASK;
    const uint32_t hi2 = RTC->CNTH & REG16_MASK;
    if (hi1 != hi2) {
        lo = RTC->CNTL & REG16_MASK;   /* phần thấp vừa tràn giữa hai lần đọc CNTH: đọc lại cho khớp hi2 */
    }
    *sec = (hi2 << 16) | lo;
    return APP_OK;
}

app_err_t bsp_rtc_set(uint32_t sec)
{
    if (s_state != BSP_RTC_RUN) {
        return APP_ERR_STATE;
    }
    if (!cfg_enter()) {
        s_errors++;
        return APP_ERR_TIMEOUT;
    }
    cfg_write(sec);   /* ghi lại cả PRL: lần cấu hình trước bị ngắt giữa chừng thì PRL còn giá trị reset 0x8000 */
    if (!cfg_exit()) {
        s_errors++;
        return APP_ERR_TIMEOUT;
    }
    return APP_OK;
}

uint32_t bsp_rtc_error_count(void)
{
    return s_errors;
}
