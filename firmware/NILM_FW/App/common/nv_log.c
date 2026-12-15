/* nv_log.c — Chọn ô nhật ký flash */
#include "nv_log.h"

void nv_log_scan(const uint8_t *st, const uint32_t *seq, uint8_t n, uint8_t *best, uint8_t *next)
{
    uint8_t b = n;
    uint8_t nx = 0;
    for (uint8_t k = 0; k < n; k++) {
        if (st[k] != NV_LOG_BLANK) {
            nx = (uint8_t)(k + 1U);
        }
        if (st[k] == NV_LOG_OK && (b == n || seq[k] >= seq[b])) {
            b = k;
        }
    }
    *best = b;
    *next = nx;
}

app_err_t nv_log_plan(uint8_t next, uint8_t n, bool urgent, bool mains_ok, bool *erase, uint8_t *slot)
{
    if (urgent) {
        if (next >= n) {
            return APP_ERR_FULL;
        }
        *erase = false;
        *slot = next;
        return APP_OK;
    }
    if ((uint32_t)next + 1U >= (uint32_t)n) {
        if (!mains_ok) {
            return APP_ERR_BUSY;
        }
        *erase = true;
        *slot = 0;
    } else {
        *erase = false;
        *slot = next;
    }
    return APP_OK;
}

bool nv_log_redo(uint8_t next, uint8_t n, bool pending)
{
    return pending || next >= n;
}
