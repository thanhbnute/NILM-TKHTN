/* dsp_vloss.c — xem dsp_vloss.h */
#include "dsp_vloss.h"

#include "app_config.h"

void dsp_vloss_init(dsp_vloss_t *v)
{
    v->n_ok = 0U;
    v->armed = false;
}

bool dsp_vloss_push(dsp_vloss_t *v, const MeasFrame *m)
{
    if (v->armed) {
        if (m->v_mV < KWH_VLOSS_MV) {
            v->armed = false;
            v->n_ok = 0U;
            return true;
        }
        return false;
    }
    if (((m->flags & MEAS_FLAG_VALID) != 0U) && (m->v_mV >= KWH_VARM_MV)) {
        if (v->n_ok < KWH_ARM_FRAMES) {
            v->n_ok++;
        }
        if (v->n_ok >= KWH_ARM_FRAMES) {
            v->armed = true;
        }
    } else {
        v->n_ok = 0U;
    }
    return false;
}
