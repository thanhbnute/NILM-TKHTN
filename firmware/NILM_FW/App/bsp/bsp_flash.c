/* bsp_flash.c — Flash nội, giới hạn trong vùng NV (quy tắc F3: chỉ file này dùng HAL_FLASH*) */
#include "bsp_flash.h"

#include <stdbool.h>
#include <string.h>

#include "app_config.h"
#include "main.h"

static bool in_area(uint32_t addr, uint32_t n)
{
    return addr >= NV_AREA_START_ADDR && n <= (NV_AREA_END_ADDR - NV_AREA_START_ADDR) &&
           addr <= NV_AREA_END_ADDR - n;
}

app_err_t bsp_flash_erase_page(uint32_t addr)
{
    if (!in_area(addr, NV_PAGE_SIZE)) {
        return APP_ERR_RANGE;
    }
    if ((addr % NV_PAGE_SIZE) != 0U) {
        return APP_ERR_PARAM;
    }
    if (HAL_FLASH_Unlock() != HAL_OK) {
        return APP_ERR_HAL;
    }
    FLASH_EraseInitTypeDef e = {0};
    e.TypeErase = FLASH_TYPEERASE_PAGES;
    e.PageAddress = addr;
    e.NbPages = 1;
    uint32_t bad_page = 0;
    HAL_StatusTypeDef st = HAL_FLASHEx_Erase(&e, &bad_page);
    if (HAL_FLASH_Lock() != HAL_OK) {
        return APP_ERR_HAL;
    }
    return (st == HAL_OK) ? APP_OK : APP_ERR_HAL;
}

app_err_t bsp_flash_write(uint32_t addr, const uint8_t *src, uint16_t n)
{
    if (!in_area(addr, n)) {
        return APP_ERR_RANGE;
    }
    if ((addr % 2U) != 0U || (n % 2U) != 0U) {
        return APP_ERR_PARAM;
    }
    if (HAL_FLASH_Unlock() != HAL_OK) {
        return APP_ERR_HAL;
    }
    app_err_t res = APP_OK;
    for (uint16_t k = 0; k < n; k += 2U) {
        uint64_t half = (uint64_t)src[k] | ((uint64_t)src[k + 1U] << 8);
        if (HAL_FLASH_Program(FLASH_TYPEPROGRAM_HALFWORD, addr + k, half) != HAL_OK) {
            res = APP_ERR_HAL;
            break;
        }
    }
    if (HAL_FLASH_Lock() != HAL_OK) {
        res = APP_ERR_HAL;
    }
    if (res == APP_OK && memcmp((const void *)addr, src, n) != 0) {
        res = APP_ERR_CRC;
    }
    return res;
}

app_err_t bsp_flash_read(uint32_t addr, uint8_t *dst, uint16_t n)
{
    if (!in_area(addr, n)) {
        return APP_ERR_RANGE;
    }
    memcpy(dst, (const void *)addr, n);
    return APP_OK;
}
