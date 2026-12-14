/* bsp_fault.c — Bản ghi lỗi trong BKP DR1–DR10 (16 bit mỗi thanh ghi) và HardFault_Handler
 * Bố cục: DR1 magic 0xFA17 | DR2 loại lỗi | DR3–4 pc | DR5–6 lr | DR7 dòng | DR8–10 tên 6 ký tự */
#include "bsp_fault.h"

#include <string.h>

#include "app_assert.h"
#include "main.h"

#define FAULT_MAGIC 0xFA17U

static uint8_t s_reset_cause;
static bool s_have_last;
static bsp_fault_rec_t s_last;

static uint8_t read_reset_cause(void)
{
    uint32_t csr = RCC->CSR;
    uint8_t c = BSP_RESET_UNKNOWN;
    if ((csr & RCC_CSR_LPWRRSTF) != 0U) {
        c = BSP_RESET_LOWPWR;
    } else if ((csr & RCC_CSR_WWDGRSTF) != 0U) {
        c = BSP_RESET_WWDG;
    } else if ((csr & RCC_CSR_IWDGRSTF) != 0U) {
        c = BSP_RESET_IWDG;
    } else if ((csr & RCC_CSR_SFTRSTF) != 0U) {
        c = BSP_RESET_SOFT;
    } else if ((csr & RCC_CSR_PORRSTF) != 0U) {
        c = BSP_RESET_POWER;
    } else if ((csr & RCC_CSR_PINRSTF) != 0U) {
        c = BSP_RESET_PIN;
    }
    __HAL_RCC_CLEAR_RESET_FLAGS();
    return c;
}

static void bkp_enable(void)
{
    __HAL_RCC_PWR_CLK_ENABLE();
    __HAL_RCC_BKP_CLK_ENABLE();
    HAL_PWR_EnableBkUpAccess();
}

static APP_NORETURN void on_assert(const char *file, uint32_t line)
{
    bsp_fault_record_and_reset(BSP_FAULT_ASSERT, 0U, (uint32_t)(uintptr_t)__builtin_return_address(0), file, line);
}

void bsp_fault_init(void)
{
    s_reset_cause = read_reset_cause();
    bkp_enable();
    if ((BKP->DR1 & 0xFFFFU) == FAULT_MAGIC) {
        s_last.cause = (uint8_t)BKP->DR2;
        s_last.pc = (BKP->DR3 & 0xFFFFU) | ((BKP->DR4 & 0xFFFFU) << 16);
        s_last.lr = (BKP->DR5 & 0xFFFFU) | ((BKP->DR6 & 0xFFFFU) << 16);
        s_last.line = (uint16_t)BKP->DR7;
        const uint32_t dr[3] = {BKP->DR8, BKP->DR9, BKP->DR10};
        for (uint32_t k = 0; k < 3U; k++) {
            s_last.name[2U * k] = (char)(dr[k] & 0xFFU);
            s_last.name[2U * k + 1U] = (char)((dr[k] >> 8) & 0xFFU);
        }
        s_last.name[BSP_FAULT_NAME_LEN] = '\0';
        s_have_last = true;
        BKP->DR1 = 0;   /* báo 1 lần; lần reset sau không có lỗi thì không còn bản ghi */
    }
    app_assert_set_handler(on_assert);
}

uint8_t bsp_fault_reset_cause(void)
{
    return s_reset_cause;
}

const char *bsp_fault_reset_name(uint8_t cause)
{
    static const char *const NAMES[] = {"?", "POWER", "PIN", "SOFT", "IWDG", "WWDG", "LOWPWR"};
    return (cause < sizeof NAMES / sizeof NAMES[0]) ? NAMES[cause] : "?";
}

const char *bsp_fault_cause_name(uint8_t cause)
{
    static const char *const NAMES[] = {"NONE", "HARD", "ASSERT", "STACK", "MALLOC", "CUBE", "RTOS", "HANG", "TEST"};
    return (cause < sizeof NAMES / sizeof NAMES[0]) ? NAMES[cause] : "?";
}

bool bsp_fault_last(bsp_fault_rec_t *rec)
{
    if (s_have_last) {
        *rec = s_last;
    }
    return s_have_last;
}

/* Chọn 6 ký tự đặc trưng: tên file (line ≠ 0) → 6 ký tự cuối của tên bỏ thư mục và đuôi; tên task → 6 ký tự đầu */
static void pick_name(const char *name, uint32_t line, char out[BSP_FAULT_NAME_LEN])
{
    memset(out, ' ', BSP_FAULT_NAME_LEN);
    if (name == 0) {
        return;
    }
    const char *start = name;
    const char *end = name + strlen(name);
    if (line != 0U) {
        for (const char *p = name; *p != '\0'; p++) {
            if (*p == '/' || *p == '\\') {
                start = p + 1;
            }
        }
        for (const char *p = end; p > start; p--) {
            if (p[-1] == '.') {
                end = p - 1;
                break;
            }
        }
        if ((size_t)(end - start) > BSP_FAULT_NAME_LEN) {
            start = end - BSP_FAULT_NAME_LEN;
        }
    }
    for (uint32_t k = 0; k < BSP_FAULT_NAME_LEN && start + k < end; k++) {
        out[k] = start[k];
    }
}

void bsp_fault_record_and_reset(uint8_t cause, uint32_t pc, uint32_t lr, const char *name, uint32_t line)
{
    __disable_irq();
    char nm[BSP_FAULT_NAME_LEN];
    pick_name(name, line, nm);
    bkp_enable();
    BKP->DR2 = cause;
    BKP->DR3 = pc & 0xFFFFU;
    BKP->DR4 = pc >> 16;
    BKP->DR5 = lr & 0xFFFFU;
    BKP->DR6 = lr >> 16;
    BKP->DR7 = (line > 0xFFFFU) ? 0xFFFFU : line;
    BKP->DR8 = (uint8_t)nm[0] | ((uint32_t)(uint8_t)nm[1] << 8);
    BKP->DR9 = (uint8_t)nm[2] | ((uint32_t)(uint8_t)nm[3] << 8);
    BKP->DR10 = (uint8_t)nm[4] | ((uint32_t)(uint8_t)nm[5] << 8);
    BKP->DR1 = FAULT_MAGIC;   /* ghi cuối: bản ghi chỉ hợp lệ khi đã đủ */
    NVIC_SystemReset();
}

void bsp_fault_on_stack_overflow(const char *task_name)
{
    bsp_fault_record_and_reset(BSP_FAULT_STACK, 0U, (uint32_t)(uintptr_t)__builtin_return_address(0), task_name, 0U);
}

void bsp_fault_on_malloc_failed(void)
{
    bsp_fault_record_and_reset(BSP_FAULT_MALLOC, 0U, (uint32_t)(uintptr_t)__builtin_return_address(0), "heap", 0U);
}

void bsp_fault_on_cube_error(void)
{
    bsp_fault_record_and_reset(BSP_FAULT_CUBE, 0U, (uint32_t)(uintptr_t)__builtin_return_address(0), "cube", 0U);
}

void bsp_fault_on_rtos_assert(const char *file, uint32_t line)
{
    bsp_fault_record_and_reset(BSP_FAULT_RTOS, 0U, (uint32_t)(uintptr_t)__builtin_return_address(0), file, line);
}

void bsp_fault_hard_c(const uint32_t *frame)
{
    bsp_fault_record_and_reset(BSP_FAULT_HARD, frame[6], frame[5], "hard", 0U);
}

__attribute__((naked)) void HardFault_Handler(void)
{
    __asm volatile(
        "tst lr, #4          \n"
        "ite eq              \n"
        "mrseq r0, msp       \n"
        "mrsne r0, psp       \n"
        "b bsp_fault_hard_c  \n");
}
