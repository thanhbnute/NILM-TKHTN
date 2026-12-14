/* bsp_adc.c — Khởi động dual ADC + DMA + TIM3; định nghĩa các HAL_ADC_*Callback (duy nhất trong project) */
#include "bsp_adc.h"

#include "adc.h"
#include "main.h"
#include "tim.h"

static uint32_t s_buf[2U * BSP_ADC_PAIRS_PER_HALF];
static volatile bsp_adc_cb_t s_cb;
static volatile uint32_t s_isr_count;
static volatile uint32_t s_errors;

app_err_t bsp_adc_calibrate(void)
{
    if (HAL_ADCEx_Calibration_Start(&hadc1) != HAL_OK) {
        return APP_ERR_HAL;
    }
    if (HAL_ADCEx_Calibration_Start(&hadc2) != HAL_OK) {
        return APP_ERR_HAL;
    }
    return APP_OK;
}

app_err_t bsp_adc_start(bsp_adc_cb_t cb)
{
    s_cb = cb;
    /* ADC phụ (ADC2) phải bật trước; ADC2 không tự chạy vì là slave (RM0008 §11.9) */
    if (HAL_ADC_Start(&hadc2) != HAL_OK) {
        return APP_ERR_HAL;
    }
    if (HAL_ADCEx_MultiModeStart_DMA(&hadc1, s_buf, 2U * BSP_ADC_PAIRS_PER_HALF) != HAL_OK) {
        return APP_ERR_HAL;
    }
    if (HAL_TIM_Base_Start(&htim3) != HAL_OK) {
        return APP_ERR_HAL;
    }
    return APP_OK;
}

const uint32_t *bsp_adc_half(uint8_t half)
{
    return &s_buf[(half != 0U) ? BSP_ADC_PAIRS_PER_HALF : 0U];
}

uint32_t bsp_adc_isr_count(void)
{
    return s_isr_count;
}

uint32_t bsp_adc_error_count(void)
{
    return s_errors;
}

void bsp_adc_read_regs(bsp_adc_regs_t *r)
{
    r->adc1_sr = ADC1->SR;
    r->adc1_cr1 = ADC1->CR1;
    r->adc1_cr2 = ADC1->CR2;
    r->adc1_smpr2 = ADC1->SMPR2;
    r->adc2_cr2 = ADC2->CR2;
    r->dma_ccr = DMA1_Channel1->CCR;
    r->dma_cndtr = DMA1_Channel1->CNDTR;
    r->tim3_cr1 = TIM3->CR1;
    r->tim3_cr2 = TIM3->CR2;
    r->tim3_psc = TIM3->PSC;
    r->tim3_arr = TIM3->ARR;
}

static void notify(uint8_t half)
{
    s_isr_count++;
    bsp_adc_cb_t cb = s_cb;
    if (cb != 0) {
        cb(half);
    }
}

void HAL_ADC_ConvHalfCpltCallback(ADC_HandleTypeDef *hadc)
{
    if (hadc->Instance == ADC1) {
        notify(0U);
    }
}

void HAL_ADC_ConvCpltCallback(ADC_HandleTypeDef *hadc)
{
    if (hadc->Instance == ADC1) {
        notify(1U);
    }
}

void HAL_ADC_ErrorCallback(ADC_HandleTypeDef *hadc)
{
    (void)hadc; /* chỉ có ADC1 dùng DMA */
    s_errors++;
}
