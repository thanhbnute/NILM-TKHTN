/* app_err.h — Mã lỗi chung app_err_t và các thuộc tính trình biên dịch dùng chung
 * Lớp      : common
 * Vào/Ra   : mã lỗi → tên ngắn (in ra UART: "ERR <mã> <tên>")
 * Gọi từ   : mọi lớp
 * Dùng chung: không có trạng thái
 * Lỗi      : mã lạ → "?"
 * Hằng số  : APP_OK, APP_ERR_*; APP_MUST_CHECK, APP_NORETURN, APP_UNUSED, APP_NOINLINE
 * Cách thử : tests/host/test_common.c (app_err_names) */
#ifndef APP_ERR_H
#define APP_ERR_H

/* Hàm trả app_err_t phải gắn APP_MUST_CHECK: bỏ qua kết quả là lỗi biên dịch (-Werror) */
#define APP_MUST_CHECK __attribute__((warn_unused_result))
#define APP_NORETURN   __attribute__((noreturn))
#define APP_UNUSED     __attribute__((unused))
/* Không gộp hàm vào nơi gọi: giữ khung ngăn xếp riêng (vd. mỗi trang OLED), để -Wstack-usage=256 tính từng hàm */
#define APP_NOINLINE   __attribute__((noinline))

typedef enum {
    APP_OK = 0,
    APP_ERR_PARAM,    /* tham số sai, chỗ chứa thiếu, sai kiểu/độ dài bản ghi */
    APP_ERR_TIMEOUT,  /* quá hạn chờ */
    APP_ERR_BUSY,     /* ngoại vi hoặc tài nguyên đang bận */
    APP_ERR_HAL,      /* HAL trả lỗi */
    APP_ERR_CRC,      /* sai CRC hoặc sai magic */
    APP_ERR_RANGE,    /* giá trị ngoài dải hợp lệ */
    APP_ERR_EMPTY,    /* không có dữ liệu (flash trắng, hàng đợi rỗng) */
    APP_ERR_FULL,     /* hết chỗ */
    APP_ERR_STATE,    /* gọi sai trạng thái (chưa khởi tạo, đang chạy) */
    APP_ERR_NODEV,    /* thiết bị không trả lời */
    APP_ERR_COUNT_
} app_err_t;

/* Tên ngắn không dấu của mã lỗi, ví dụ "CRC"; mã ngoài bảng trả "?" */
const char *app_err_str(app_err_t e);

#endif
