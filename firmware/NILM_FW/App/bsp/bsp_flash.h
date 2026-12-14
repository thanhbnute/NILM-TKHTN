/* bsp_flash.h — Xóa/ghi/đọc flash nội, CHỈ trong vùng lưu trữ 0x0800F000–0x0800FFFF (4 trang cuối, 1 KB/trang)
 * Lớp      : bsp
 * Vào/Ra   : địa chỉ tuyệt đối trong vùng NV; ghi theo nửa word (n chẵn, địa chỉ chẵn), đọc lại kiểm tra
 * Gọi từ   : svc_storage (chủ duy nhất, quy tắc D2)
 * Dùng chung: một task; trong lúc xóa trang (~20 ms) CPU đứng chờ flash → ngắt bị trễ, có thể mất 1 khung đo
 * Lỗi      : ngoài vùng / không thẳng hàng → APP_ERR_RANGE / APP_ERR_PARAM; HAL lỗi → APP_ERR_HAL;
 *            đọc lại khác dữ liệu ghi → APP_ERR_CRC
 * Hằng số  : NV_AREA_START_ADDR, NV_AREA_END_ADDR, NV_PAGE_SIZE (app_config.h)
 * Cách thử : lệnh "cal save" rồi reset, "cal" in lại hệ số; lệnh "test flash" thử ghi ngoài vùng → RANGE */
#ifndef BSP_FLASH_H
#define BSP_FLASH_H

#include <stdint.h>

#include "app_err.h"

/* Xóa trang 1 KB bắt đầu ở addr (phải là đầu trang trong vùng NV) */
APP_MUST_CHECK app_err_t bsp_flash_erase_page(uint32_t addr);

/* Ghi n byte (n chẵn, addr chẵn) vào vùng đã xóa, rồi đọc lại so sánh */
APP_MUST_CHECK app_err_t bsp_flash_write(uint32_t addr, const uint8_t *src, uint16_t n);

/* Đọc n byte từ vùng NV */
APP_MUST_CHECK app_err_t bsp_flash_read(uint32_t addr, uint8_t *dst, uint16_t n);

#endif
