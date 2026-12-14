/* alive.h — Nhịp "còn sống" của các task cho T_Super (mặt nạ bit, thao tác nguyên tử)
 * Lớp      : common
 * Vào/Ra   : mỗi task gọi alive_beat(mã của mình) trong vòng lặp; T_Super đọc và xóa mặt nạ
 * Gọi từ   : mọi task (alive_beat); app_supervisor (alive_take)
 * Dùng chung: 1 biến uint32_t, chỉ truy cập qua __atomic_* (LDREX/STREX trên Cortex-M3), an toàn giữa task
 * Lỗi      : mã ≥ 32 → APP_ASSERT
 * Hằng số  : mã task là app_task_id_t trong config/app_tasks.h
 * Cách thử : test_common.c (alive_mask); lệnh "test hang" (Task 7) làm 1 task ngừng báo → IWDG reset */
#ifndef ALIVE_H
#define ALIVE_H

#include <stdint.h>

/* Đặt bit task_id (0..31) trong mặt nạ nhịp */
void alive_beat(uint8_t task_id);

/* Trả mặt nạ các task đã báo từ lần gọi trước, rồi xóa về 0 (một thao tác nguyên tử) */
uint32_t alive_take(void);

#endif
