/* bsp_adc.h — ADC1 (áp, PA0) + ADC2 (dòng, PA1) dual regular simultaneous, TIM3 TRGO 3.200 Hz, DMA vòng 2 × 64 cặp
 * Lớp      : bsp
 * Vào/Ra   : bộ đệm DMA 32 bit/cặp: bit 15:0 = ADC1 = áp, bit 31:16 = ADC2 = dòng; báo nửa đệm đầy mỗi 20 ms
 * Gọi từ   : svc_meas (start, half, callback); svc_cli lệnh "reg" (bsp_adc_read_regs, OWNER_ANY)
 * Dùng chung: callback chạy trong ngắt DMA1_Channel1 (mức 5); nửa đệm được đọc trong lúc DMA ghi nửa kia
 * Lỗi      : lỗi ADC/DMA → đếm bsp_adc_error_count(); HAL trả lỗi lúc khởi động → APP_ERR_HAL
 * Hằng số  : BSP_ADC_PAIRS_PER_HALF (= MEAS_N_PER_FRAME)
 * Cách thử : lệnh "reg" (thanh ghi ADC/DMA/TIM3), "raw" (min/max từng kênh), "stat" (số ngắt, lỗi) */
#ifndef BSP_ADC_H
#define BSP_ADC_H

#include <stdint.h>

#include "app_config.h"
#include "app_err.h"

#define BSP_ADC_PAIRS_PER_HALF MEAS_N_PER_FRAME

typedef void (*bsp_adc_cb_t)(uint8_t half);   /* half = 0: nửa đầu xong, 1: nửa sau xong */

typedef struct {
    uint32_t adc1_sr, adc1_cr1, adc1_cr2, adc1_smpr2;
    uint32_t adc2_cr2;
    uint32_t dma_ccr, dma_cndtr;
    uint32_t tim3_cr1, tim3_cr2, tim3_psc, tim3_arr;
} bsp_adc_regs_t;

/* Hiệu chuẩn nội ADC1 và ADC2 (gọi trước bsp_adc_start, khi ADC chưa chuyển đổi) */
APP_MUST_CHECK app_err_t bsp_adc_calibrate(void);

/* Bắt đầu lấy mẫu: ADC2 → ADC1 multimode DMA → TIM3; cb chạy trong ngắt DMA mỗi nửa đệm */
APP_MUST_CHECK app_err_t bsp_adc_start(bsp_adc_cb_t cb);

/* Con trỏ tới nửa đệm (0/1), BSP_ADC_PAIRS_PER_HALF từ */
const uint32_t *bsp_adc_half(uint8_t half);

/* Số ngắt nửa/đầy đệm đã nhận */
uint32_t bsp_adc_isr_count(void);

/* Số lỗi ADC/DMA */
uint32_t bsp_adc_error_count(void);

/* Chép các thanh ghi ADC1/ADC2/DMA1 kênh 1/TIM3 để kiểm cấu hình */
void bsp_adc_read_regs(bsp_adc_regs_t *r);

#endif
