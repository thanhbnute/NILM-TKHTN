/* app_tasks.h — Bảng task duy nhất: tên, hàm vào, ưu tiên, ngăn xếp (X-macro)
 * Lớp      : config (không include gì; token osPriority… chỉ được bung trong app_main.c)
 * Vào/Ra   : không
 * Gọi từ   : app_main.c (tạo task, cấp ngăn xếp tĩnh), app_supervisor.c và svc_* (mã task cho alive_beat)
 * Dùng chung: chỉ đọc lúc biên dịch
 * Lỗi      : ngăn xếp thiếu → vApplicationStackOverflowHook → ghi lỗi + reset; xem mức dùng bằng lệnh "stat"
 * Hằng số  : APP_TASK_LIST, app_task_id_t, APP_TASK_COUNT, APP_TASK_PRIO_TYPE
 * Cách thử : lệnh "stat" in mức ngăn xếp còn trống của từng task sau khi chạy lâu */
#ifndef APP_TASKS_H
#define APP_TASKS_H

/* X(mã, tên, hàm vào, ưu tiên CMSIS, ngăn xếp tính bằng word 4 B)
 * Quy tắc D3: ưu tiên task chỉ được ghi ở đây. Muốn thêm task: thêm 1 dòng, viết hàm vào, cập nhật docs/00 B3.3. */
#define APP_TASK_LIST(X)                                                              \
    X(MEASURE, "T_Measure", svc_meas_task,       osPriorityAboveNormal, 192U)         \
    X(COMM,    "T_Comm",    svc_comm_task,       osPriorityNormal,      224U)         \
    X(NILM,    "T_NILM",    svc_nilm_task,       osPriorityNormal,      192U)         \
    X(PZEM,    "T_Pzem",    svc_pzem_task,       osPriorityBelowNormal, 128U)         \
    X(UI,      "T_UI",      svc_ui_task,         osPriorityLow,         192U)         \
    X(STORAGE, "T_Storage", svc_storage_task,    osPriorityLow,         128U)         \
    X(SUPER,   "T_Super",   app_supervisor_task, osPriorityHigh,        96U)

/* Kiểu của cột ưu tiên (để app_main.c khai báo bảng task mà không phải viết token osPriority) */
#define APP_TASK_PRIO_TYPE osPriority_t

#define APP_TASK_ENUM_(id, name, fn, prio, words) APP_TASK_##id,
/* Mã task 0..APP_TASK_COUNT-1, dùng làm số bit trong alive_beat() */
typedef enum { APP_TASK_LIST(APP_TASK_ENUM_) APP_TASK_COUNT } app_task_id_t;

#endif
