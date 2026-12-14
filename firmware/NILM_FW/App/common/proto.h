/* proto.h — Khung nhị phân UART: A5 5A | type | len u16 LE | seq u16 LE | payload | CRC16-MODBUS LE
 * Lớp      : common
 * Vào/Ra   : đóng khung (header 7 B + CRC); bộ đọc nhận từng byte → khung hoàn chỉnh trong proto_rx_t
 * Gọi từ   : svc_comm (T_Comm) gửi MEAS/CAPTURE/REPLAY_OUT, nhận REPLAY_IN
 * Dùng chung: không có trạng thái tĩnh; mỗi bộ đọc là một proto_rx_t do bên gọi giữ
 * Lỗi      : len > 256 → PROTO_RX_ERR_LEN; sai CRC → PROTO_RX_ERR_CRC; cả hai tự quay về tìm A5;
 *            khung dở dang: bên gọi gọi proto_rx_reset() khi quá COMM_RX_TIMEOUT_MS
 * Hằng số  : PROTO_HDR_LEN, PROTO_CRC_LEN, PROTO_MAX_PAYLOAD, PROTO_T_*, PROTO_REPLAY_OUT_LEN
 * Cách thử : test_common.c (proto_*); python/nilm_proto.py dùng cùng định dạng, tools gửi rác: nilm_uart.py fuzz */
#ifndef PROTO_H
#define PROTO_H

#include <stdbool.h>
#include <stdint.h>

#define PROTO_SYNC0       0xA5U
#define PROTO_SYNC1       0x5AU
#define PROTO_HDR_LEN     7U     /* A5 5A type lenL lenH seqL seqH */
#define PROTO_CRC_LEN     2U
#define PROTO_MAX_PAYLOAD 256U   /* vừa đủ 1 khung REPLAY_IN: 64 cặp × 4 B */

/* Kiểu khung (byte type) */
#define PROTO_T_MEAS       1U    /* mạch → PC: MeasFrame 32 B */
#define PROTO_T_CAPTURE    2U    /* mạch → PC: một đoạn mẫu thô đã chụp */
#define PROTO_T_REPLAY_IN  3U    /* PC → mạch: 64 cặp mẫu (u16 V, u16 I) */
#define PROTO_T_REPLAY_OUT 4U    /* mạch → PC: kết quả DSP của khung REPLAY_IN */

/* Payload REPLAY_OUT (little-endian): v_rms_q4 u32, i_rms_q4 u32, p_q8 i64, q_q8 i64, h3_q4 u32,
 * h5_q4 u32, f_cHz u16, v_min u16, v_max u16, i_min u16, i_max u16, off_v_q4 i32, off_i_q4 i32,
 * cờ u8 (bit0 clipped, bit1 settled), 1 byte đệm, rồi MeasFrame 32 B */
#define PROTO_REPLAY_OUT_LEN 84U

typedef enum {
    PROTO_RX_IDLE = 0,   /* byte không thuộc khung nào: bên gọi đưa sang bộ đọc dòng lệnh */
    PROTO_RX_MORE,       /* byte đã nhận, khung chưa xong */
    PROTO_RX_FRAME,      /* đủ khung, CRC đúng: đọc type/len/seq/payload */
    PROTO_RX_ERR_LEN,    /* len > PROTO_MAX_PAYLOAD, khung bị bỏ */
    PROTO_RX_ERR_CRC     /* sai CRC, khung bị bỏ */
} proto_rx_result_t;

typedef struct {
    uint8_t hdr[PROTO_HDR_LEN];
    uint8_t payload[PROTO_MAX_PAYLOAD];
    uint16_t pos;        /* số byte đã nhận của khung hiện tại; 0 = đang tìm A5 */
    uint16_t len;        /* độ dài payload (hợp lệ khi PROTO_RX_FRAME) */
    uint16_t seq;        /* số thứ tự (hợp lệ khi PROTO_RX_FRAME) */
    uint16_t crc_rx;     /* CRC nhận được */
    uint8_t type;        /* kiểu khung (hợp lệ khi PROTO_RX_FRAME) */
} proto_rx_t;

/* Ghi header 7 B vào hdr */
void proto_make_header(uint8_t hdr[PROTO_HDR_LEN], uint8_t type, uint16_t len, uint16_t seq);

/* CRC của khung: tính trên hdr[2..6] rồi len byte payload p (p có thể NULL nếu len = 0) */
uint16_t proto_crc(const uint8_t hdr[PROTO_HDR_LEN], const uint8_t *p, uint16_t len);

/* Đưa bộ đọc về trạng thái tìm A5 (bỏ khung dở dang) */
void proto_rx_reset(proto_rx_t *rx);

/* Nhận 1 byte; xem proto_rx_result_t. Sau PROTO_RX_FRAME, dữ liệu khung giữ nguyên tới byte kế tiếp. */
proto_rx_result_t proto_rx_push(proto_rx_t *rx, uint8_t b);

/* Ghi n byte thấp của v vào p theo little-endian (n ≤ 8); trả con trỏ ngay sau byte cuối */
uint8_t *proto_put_le(uint8_t *p, uint64_t v, uint8_t n);

/* true nếu đang giữa một khung (dùng để quyết định có cần proto_rx_reset khi quá hạn) */
bool proto_rx_active(const proto_rx_t *rx);

#endif
