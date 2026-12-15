# Sổ: học và xóa bằng nút (v1.2)

- Task 1: train_learn_add Python (6 lớp × 10 mẫu), 7 test mới, 92 test Python OK. Không có số flash/RAM (chỉ Python). Ruling: bước 3 (FULL lớp mới) đứng trước mọi bước cắt, khác thứ tự trong spec §4.3; FULL ở bước 6 vẫn giữ các bước cắt 4–5.
- Task 2: nilm_train_learn_add C + core_on dùng nó, 7 test C mới (+ sửa nilm_core_learn_full_cancels sang tập 8×8), host_test ALL PASS 102 test, Python 92 + tools 92 OK. Debug flash 60.404 / RAM 19.072 (APP_FW_VERSION_STR 1.2.0). Ruling R6: svc_nilm_learn chỉ báo FULL khi tên mới và đã đủ 6 lớp.
