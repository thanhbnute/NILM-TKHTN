/* cli_args.h — Tách dòng lệnh thành từ và đọc số nguyên thập phân có kiểm tràn (không dùng stdlib)
 * Lớp      : common
 * Vào/Ra   : vào chuỗi ASCII kết thúc '\0'; ra con trỏ tới từng từ (sửa dòng tại chỗ) hoặc số
 * Gọi từ   : svc_cli (T_Comm)
 * Dùng chung: không có trạng thái
 * Lỗi      : quá số từ → 255; số sai cú pháp hoặc tràn → false, không ghi kết quả
 * Hằng số  : CLI_ARGS_TOO_MANY
 * Cách thử : test_cli_args.c; trên mạch: nilm_uart.py fuzz gửi dòng rác */
#ifndef CLI_ARGS_H
#define CLI_ARGS_H

#include <stdbool.h>
#include <stdint.h>

#define CLI_ARGS_TOO_MANY 255U

/* Tách line theo dấu cách (thay dấu cách bằng '\0'); trả số từ, hoặc CLI_ARGS_TOO_MANY nếu > max */
uint8_t cli_args_split(char *line, char **argv, uint8_t max);

/* Đọc số không dấu thập phân (chỉ chữ số); false nếu rỗng, có ký tự lạ hoặc > UINT32_MAX */
bool cli_args_u32(const char *s, uint32_t *v);

/* Đọc số có dấu thập phân (cho phép + hoặc - đứng đầu); false nếu sai cú pháp hoặc ngoài dải int32 */
bool cli_args_i32(const char *s, int32_t *v);

#endif
