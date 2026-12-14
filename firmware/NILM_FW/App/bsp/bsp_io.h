/* bsp_io.h — 2 nút (Học PB12, Chọn PB13, kéo lên, ngắt EXTI cạnh xuống) và LED trạng thái PC13 (sáng mức thấp)
 * Lớp      : bsp
 * Vào/Ra   : ngắt nút → callback (trong ISR); LED bật/tắt
 * Gọi từ   : svc_ui (nút), app_supervisor (LED nhịp tim)
 * Dùng chung: callback đặt 1 lần lúc khởi động; LED chỉ app_supervisor ghi
 * Lỗi      : không (chống dội phím làm ở svc_ui bằng thời gian)
 * Hằng số  : BSP_BTN_LEARN, BSP_BTN_SELECT
 * Cách thử : nhấn nút → trang OLED đổi; LED nháy 1 Hz khi mọi task còn sống */
#ifndef BSP_IO_H
#define BSP_IO_H

#include <stdbool.h>
#include <stdint.h>

#define BSP_BTN_LEARN  0U
#define BSP_BTN_SELECT 1U

typedef void (*bsp_io_btn_cb_t)(uint8_t btn);

/* Đặt hàm gọi khi có cạnh xuống của nút (chạy trong ngắt EXTI, mức ưu tiên 8) */
void bsp_io_set_btn_callback(bsp_io_btn_cb_t cb);

/* true nếu nút đang được nhấn */
bool bsp_io_btn_down(uint8_t btn);

/* Bật/tắt LED trạng thái */
void bsp_io_led(bool on);

/* Đảo LED trạng thái */
void bsp_io_led_toggle(void);

#endif
