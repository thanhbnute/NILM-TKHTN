/* svc_cli.h — Bảng lệnh văn bản qua UART PC: mỗi lệnh 1 dòng, trả lời 1 dòng "OK …" hoặc "ERR <mã> <tên>"
 * Lớp      : services
 * Vào/Ra   : vào 1 dòng lệnh ASCII (≤ CLI_LINE_MAX ký tự, đã bỏ CR/LF); ra chuỗi trả lời (chưa có CR/LF) và
 *            một hành động để svc_comm làm SAU khi gửi xong trả lời (reset, đổi baud, lệnh thử lỗi)
 * Gọi từ   : T_Comm (svc_comm); app_main (set_threads, trước khi RTOS chạy)
 * Dùng chung: không giữ trạng thái riêng ngoài bảng thread (ghi 1 lần lúc khởi động); đọc số liệu các service
 * Lỗi      : lệnh lạ, thiếu/thừa tham số, số sai cú pháp → "ERR 1 PARAM"; ngoài dải → "ERR 6 RANGE";
 *            lỗi của service trả về in nguyên mã (vd "ERR 8 FULL" khi hàng đợi ghi flash đầy)
 * Hằng số  : CLI_LINE_MAX, COMM_BAUD_MIN/MAX; danh sách lệnh: help ver stat reg meas raw cap stream baud cal
 *            pzem replay fault reset test nilm learn time kwh
 * Cách thử : nilm_uart.py cmd "<lệnh>"; nilm_uart.py fuzz (dòng rác, dòng quá dài) */
#ifndef SVC_CLI_H
#define SVC_CLI_H

#include <stdint.h>

#include "cmsis_os2.h"

#include "fmt.h"

#define SVC_CLI_ACT_NONE        0U
#define SVC_CLI_ACT_RESET       1U   /* reset mềm */
#define SVC_CLI_ACT_BAUD        2U   /* đổi baud USART1 thành arg */
#define SVC_CLI_ACT_TEST_ASSERT 3U   /* APP_ASSERT sai → bản ghi ASSERT, reset */
#define SVC_CLI_ACT_TEST_HARD   4U   /* lệnh máy không hợp lệ → HardFault → bản ghi HARD, reset */
#define SVC_CLI_ACT_TEST_HANG   5U   /* T_Comm ngừng báo sống → T_Super ghi HANG, reset */

typedef struct {
    uint8_t kind;   /* SVC_CLI_ACT_* */
    uint32_t arg;
} svc_cli_action_t;

/* Ghi bảng thread (thứ tự APP_TASK_LIST) để lệnh "stat stk" đọc ngăn xếp còn trống */
void svc_cli_set_threads(const osThreadId_t *tids, uint8_t n);

/* Chạy 1 dòng lệnh (line bị sửa tại chỗ khi tách từ); ghi trả lời vào out; *act = việc làm sau khi gửi */
void svc_cli_exec(char *line, fmt_t *out, svc_cli_action_t *act);

#endif
