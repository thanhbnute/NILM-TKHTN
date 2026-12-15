/* civil.c — Lịch dương: thuật toán days-from-civil của Howard Hinnant, chỉ dùng số nguyên */
#include "civil.h"

#include <stdbool.h>

#define SEC_PER_DAY   86400U
#define DAYS_1970_TO_2000 10957U      /* 1970-01-01 → 2000-01-01 */
#define DAYS_0000_TO_1970 719468U     /* 0000-03-01 → 1970-01-01 (mốc của Hinnant) */
#define YEAR_MIN      2000U
#define YEAR_MAX      2099U

void civil_from_sec(uint32_t sec, civil_t *c)
{
    uint32_t days = sec / SEC_PER_DAY;
    uint32_t rem = sec % SEC_PER_DAY;
    /* z ≤ 49.710 + 10.957 + 719.468 = 780.135: vừa u32 */
    uint32_t z = days + DAYS_1970_TO_2000 + DAYS_0000_TO_1970;
    uint32_t era = z / 146097U;
    uint32_t doe = z - era * 146097U;
    uint32_t yoe = (doe - doe / 1460U + doe / 36524U - doe / 146096U) / 365U;
    uint32_t doy = doe - (365U * yoe + yoe / 4U - yoe / 100U);
    uint32_t mp = (5U * doy + 2U) / 153U;
    uint32_t d = doy - (153U * mp + 2U) / 5U + 1U;
    uint32_t m = (mp < 10U) ? (mp + 3U) : (mp - 9U);
    uint32_t y = yoe + era * 400U + ((m <= 2U) ? 1U : 0U);
    c->y = (uint16_t)y;
    c->mo = (uint8_t)m;
    c->d = (uint8_t)d;
    c->h = (uint8_t)(rem / 3600U);
    c->mi = (uint8_t)((rem % 3600U) / 60U);
    c->s = (uint8_t)(rem % 60U);
}

static uint8_t days_in_month(uint16_t y, uint8_t mo)
{
    static const uint8_t DIM[12] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
    uint8_t n = DIM[mo - 1U];
    if (mo == 2U && (y % 4U) == 0U) {   /* 2000–2099: chia hết cho 4 là nhuận (2100 đã bị loại) */
        n = 29U;
    }
    return n;
}

app_err_t civil_to_sec(const civil_t *c, uint32_t *sec)
{
    if (c->y < YEAR_MIN || c->y > YEAR_MAX || c->mo < 1U || c->mo > 12U || c->d < 1U ||
        c->d > days_in_month(c->y, c->mo) || c->h > 23U || c->mi > 59U || c->s > 59U) {
        return APP_ERR_PARAM;
    }
    uint32_t y = (uint32_t)c->y - ((c->mo <= 2U) ? 1U : 0U);
    uint32_t era = y / 400U;
    uint32_t yoe = y - era * 400U;
    uint32_t mp = (c->mo > 2U) ? (uint32_t)(c->mo - 3U) : (uint32_t)(c->mo + 9U);
    uint32_t doy = (153U * mp + 2U) / 5U + (uint32_t)c->d - 1U;
    uint32_t doe = yoe * 365U + yoe / 4U - yoe / 100U + doy;
    uint32_t days = era * 146097U + doe - DAYS_0000_TO_1970 - DAYS_1970_TO_2000;
    /* ≤ 36.524 ngày × 86.400 + 86.399 < 2^32 */
    *sec = days * SEC_PER_DAY + (uint32_t)c->h * 3600U + (uint32_t)c->mi * 60U + (uint32_t)c->s;
    return APP_OK;
}

/* Đọc đúng n chữ số ở s[pos..pos+n); false nếu có ký tự khác */
static bool digits(const char *s, uint8_t pos, uint8_t n, uint32_t *out)
{
    uint32_t v = 0;
    for (uint8_t k = 0; k < n; k++) {
        char ch = s[pos + k];
        if (ch < '0' || ch > '9') {
            return false;
        }
        v = v * 10U + (uint32_t)(ch - '0');
    }
    *out = v;
    return true;
}

/* s dài đúng len ký tự (kể cả không có '\0' sớm) và s[sep] == ch */
static bool shape_ok(const char *s, uint8_t len, uint8_t sep1, uint8_t sep2, char ch)
{
    for (uint8_t k = 0; k < len; k++) {
        if (s[k] == '\0') {
            return false;
        }
    }
    return s[len] == '\0' && s[sep1] == ch && s[sep2] == ch;
}

app_err_t civil_parse(const char *date, const char *time, uint32_t *sec)
{
    if (!shape_ok(date, 10U, 4U, 7U, '-') || !shape_ok(time, 8U, 2U, 5U, ':')) {
        return APP_ERR_PARAM;
    }
    uint32_t y, mo, d, h, mi, s;
    if (!digits(date, 0U, 4U, &y) || !digits(date, 5U, 2U, &mo) || !digits(date, 8U, 2U, &d) ||
        !digits(time, 0U, 2U, &h) || !digits(time, 3U, 2U, &mi) || !digits(time, 6U, 2U, &s)) {
        return APP_ERR_PARAM;
    }
    /* mỗi trường ≤ 9.999 nên ép kiểu không mất; civil_to_sec kiểm dải */
    civil_t c = {(uint16_t)y, (uint8_t)mo, (uint8_t)d, (uint8_t)h, (uint8_t)mi, (uint8_t)s};
    return civil_to_sec(&c, sec);
}

static void put2(char *p, uint32_t v)
{
    p[0] = (char)('0' + (char)(v / 10U));
    p[1] = (char)('0' + (char)(v % 10U));
}

void civil_format(const civil_t *c, char out[CIVIL_STR_LEN])
{
    put2(&out[0], c->y / 100U);
    put2(&out[2], c->y % 100U);
    out[4] = '-';
    put2(&out[5], c->mo);
    out[7] = '-';
    put2(&out[8], c->d);
    out[10] = ' ';
    put2(&out[11], c->h);
    out[13] = ':';
    put2(&out[14], c->mi);
    out[16] = ':';
    put2(&out[17], c->s);
    out[19] = '\0';
}

uint16_t civil_yymm(const civil_t *c)
{
    return (uint16_t)(((uint32_t)c->y - 2000U) * 100U + c->mo);
}
