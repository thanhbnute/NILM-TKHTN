/* nv_record.h — Bản ghi flash có kiểm tra: magic 0x4E56 u16 | type u8 | len u8 | seq u32 | payload (đệm chẵn) | crc16
 * Lớp      : common
 * Vào/Ra   : payload ↔ bản ghi nhị phân little-endian; CRC16-MODBUS tính từ magic tới hết phần đệm
 * Gọi từ   : svc_storage (hiệu chuẩn bản A/B ở trang 60/61, tập học NILM ở trang 62, nhật ký kWh NV_TYPE_KWH ở trang 63)
 * Dùng chung: không có trạng thái tĩnh
 * Lỗi      : toàn 0xFF → APP_ERR_EMPTY; sai magic hoặc CRC → APP_ERR_CRC;
 *            sai kiểu, sai độ dài, chỗ chứa thiếu → APP_ERR_PARAM
 * Hằng số  : NV_RECORD_MAGIC, NV_RECORD_HDR_LEN, NV_TYPE_*
 * Cách thử : test_common.c (nv_record_roundtrip, nv_record_errors); lệnh "cal" rồi reset, lệnh "cal" in lại */
#ifndef NV_RECORD_H
#define NV_RECORD_H

#include <stdint.h>

#include "app_err.h"

#define NV_RECORD_MAGIC   0x4E56U   /* "NV" */
#define NV_RECORD_HDR_LEN 8U
#define NV_RECORD_CRC_LEN 2U
#define NV_RECORD_PAD     0xFFU     /* byte đệm cho payload lẻ (giống flash đã xóa) */

#define NV_TYPE_NILM0 3U            /* tập học NILM, đoạn 0 (byte 0–203 của nilm_train_t 612 B) */
#define NV_TYPE_NILM1 4U            /* … đoạn 1 (byte 204–407) */
#define NV_TYPE_NILM2 5U            /* … đoạn 2 (byte 408–611) */
#define NV_TYPE_KWH   6U            /* nilm_energy_t đóng gói 54 B (kWh tháng, hôm nay, từng lớp) */
#define NV_TYPE_CALIB 2U            /* dsp_calib_t (12 B), k Q14. Kiểu 1 (k Q15, trước 14/12/2026) bị từ chối → mặc định */

/* Tổng số byte của bản ghi có payload len byte (luôn chẵn, để ghi flash theo nửa word) */
uint16_t nv_record_size(uint8_t len);

/* Đóng gói payload vào out (cap byte). APP_ERR_PARAM nếu cap < nv_record_size(len). */
APP_MUST_CHECK app_err_t nv_record_pack(uint8_t *out, uint16_t cap, uint8_t type, uint32_t seq, const void *payload,
                                        uint8_t len);

/* Mở bản ghi ở in (avail byte đọc được), kiểm tra rồi chép payload (len byte) và *seq.
 * Kết quả xem phần "Lỗi" ở đầu file; chỉ ghi payload/seq khi trả APP_OK. */
APP_MUST_CHECK app_err_t nv_record_unpack(const uint8_t *in, uint16_t avail, uint8_t type, void *payload,
                                          uint8_t len, uint32_t *seq);

#endif
