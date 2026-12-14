/* test_common.c — Test PC cho App/common: crc16, fmt, proto, nv_record, alive, app_err, MeasFrame. */
#include <stddef.h>
#include <string.h>

#include "alive.h"
#include "app_err.h"
#include "crc16.h"
#include "fmt.h"
#include "meas_frame.h"
#include "nv_record.h"
#include "proto.h"
#include "tcheck.h"

/* ----------------------------------------------------------------- crc16 */

TEST(crc16_check_value)
{
    const uint8_t s[] = "123456789";
    CHECK_EQ(crc16_modbus(s, 9), 0x4B37);
    /* Cập nhật từng phần cho cùng kết quả */
    uint16_t c = crc16_modbus_update(0xFFFF, s, 4);
    c = crc16_modbus_update(c, s + 4, 5);
    CHECK_EQ(c, 0x4B37);
    CHECK_EQ(crc16_modbus(s, 0), 0xFFFF);
}

/* ----------------------------------------------------------------- fmt */

static const char *fmt1(char *buf, uint16_t cap, int32_t v, uint8_t dec)
{
    fmt_t f;
    fmt_init(&f, buf, cap);
    fmt_fix(&f, v, dec);
    return buf;
}

TEST(fmt_fix_values)
{
    char b[24];
    CHECK_STR(fmt1(b, sizeof b, -1234, 2), "-12.34");
    CHECK_STR(fmt1(b, sizeof b, 5, 3), "0.005");
    CHECK_STR(fmt1(b, sizeof b, -5, 3), "-0.005");
    CHECK_STR(fmt1(b, sizeof b, 0, 1), "0.0");
    CHECK_STR(fmt1(b, sizeof b, 2284, 1), "228.4");
    CHECK_STR(fmt1(b, sizeof b, 42, 0), "42");
    CHECK_STR(fmt1(b, sizeof b, INT32_MIN, 0), "-2147483648");
    CHECK_STR(fmt1(b, sizeof b, INT32_MIN, 3), "-2147483.648");
}

TEST(fmt_overflow_truncates)
{
    char b[4];
    fmt_t f;
    fmt_init(&f, b, sizeof b);
    fmt_str(&f, "12345");
    CHECK_STR(b, "123");
    CHECK(f.overflow);
    CHECK_EQ(f.len, 3);
    /* ghi thêm sau khi tràn không làm hỏng chuỗi */
    fmt_char(&f, 'x');
    CHECK_STR(b, "123");
}

TEST(fmt_line_end_always_terminates)
{
    char b[8];
    fmt_t f;
    /* còn chỗ: nối CR LF bình thường */
    fmt_init(&f, b, sizeof b);
    fmt_str(&f, "abcde");
    fmt_line_end(&f);
    CHECK_STR(b, "abcde\r\n");
    CHECK_EQ(f.len, 7);
    CHECK(!f.overflow);
    /* không đủ chỗ cho CR LF: cắt bớt, đánh dấu '~', vẫn kết thúc bằng CR LF */
    fmt_init(&f, b, sizeof b);
    fmt_str(&f, "abcdef");
    fmt_line_end(&f);
    CHECK_STR(b, "abcd~\r\n");
    CHECK_EQ(f.len, 7);
    CHECK(f.overflow);
    /* đã tràn từ trước: giống hệt */
    fmt_init(&f, b, sizeof b);
    fmt_str(&f, "abcdefghijk");
    fmt_line_end(&f);
    CHECK_STR(b, "abcd~\r\n");
    CHECK_EQ(f.len, 7);
}

TEST(fmt_ints_hex_width)
{
    char b[32];
    fmt_t f;
    fmt_init(&f, b, sizeof b);
    fmt_u32(&f, 4294967295U);
    fmt_char(&f, ' ');
    fmt_i32(&f, -7);
    fmt_char(&f, ' ');
    fmt_hex32(&f, 0x410U, 4);
    CHECK_STR(b, "4294967295 -7 0410");
    CHECK(!f.overflow);

    fmt_init(&f, b, sizeof b);
    fmt_fix_w(&f, 2284, 1, 7);
    fmt_char(&f, '|');
    fmt_fix_w(&f, -95, 2, 3);       /* rộng hơn width: không cắt */
    CHECK_STR(b, "  228.4|-0.95");

    fmt_init(&f, b, 1);             /* chỉ đủ ký tự kết thúc */
    fmt_u32(&f, 7);
    CHECK_STR(b, "");
    CHECK(f.overflow);
}

/* ----------------------------------------------------------------- proto */

static uint16_t build_frame(uint8_t *out, uint8_t type, const uint8_t *p, uint16_t len, uint16_t seq)
{
    uint8_t hdr[PROTO_HDR_LEN];
    proto_make_header(hdr, type, len, seq);
    memcpy(out, hdr, PROTO_HDR_LEN);
    if (len != 0U) {
        memcpy(out + PROTO_HDR_LEN, p, len);
    }
    uint16_t crc = proto_crc(hdr, p, len);
    out[PROTO_HDR_LEN + len] = (uint8_t)(crc & 0xFFU);
    out[PROTO_HDR_LEN + len + 1U] = (uint8_t)(crc >> 8);
    return (uint16_t)(PROTO_HDR_LEN + len + PROTO_CRC_LEN);
}

/* Đẩy n byte, trả kết quả khác MORE/IDLE đầu tiên (hoặc MORE nếu không có), ghi vị trí vào *at. */
static proto_rx_result_t push_all(proto_rx_t *rx, const uint8_t *d, uint16_t n, uint16_t *at)
{
    for (uint16_t k = 0; k < n; k++) {
        proto_rx_result_t r = proto_rx_push(rx, d[k]);
        if (r != PROTO_RX_MORE && r != PROTO_RX_IDLE) {
            *at = k;
            return r;
        }
    }
    *at = n;
    return PROTO_RX_MORE;
}

TEST(proto_header_layout)
{
    uint8_t h[PROTO_HDR_LEN];
    proto_make_header(h, PROTO_T_MEAS, 0x0120, 0xBEEF);
    CHECK_EQ(h[0], 0xA5);
    CHECK_EQ(h[1], 0x5A);
    CHECK_EQ(h[2], 1);
    CHECK_EQ(h[3], 0x20);
    CHECK_EQ(h[4], 0x01);
    CHECK_EQ(h[5], 0xEF);
    CHECK_EQ(h[6], 0xBE);
    /* CRC tính trên type..payload (bỏ A5 5A) */
    const uint8_t p[2] = {0x11, 0x22};
    uint8_t tmp[7] = {1, 0x02, 0x00, 0x34, 0x12, 0x11, 0x22};
    proto_make_header(h, PROTO_T_MEAS, 2, 0x1234);
    CHECK_EQ(proto_crc(h, p, 2), crc16_modbus(tmp, 7));
}

TEST(proto_roundtrip)
{
    uint8_t pay[PROTO_MAX_PAYLOAD];
    for (uint16_t k = 0; k < PROTO_MAX_PAYLOAD; k++) {
        pay[k] = (uint8_t)(k * 7U + 3U);
    }
    uint8_t fr[PROTO_MAX_PAYLOAD + 16];
    uint16_t n = build_frame(fr, PROTO_T_REPLAY_IN, pay, PROTO_MAX_PAYLOAD, 513);
    proto_rx_t rx;
    proto_rx_reset(&rx);
    CHECK(!proto_rx_active(&rx));
    uint16_t at;
    CHECK_EQ(push_all(&rx, fr, n, &at), PROTO_RX_FRAME);
    CHECK_EQ(at, n - 1U);
    CHECK_EQ(rx.type, PROTO_T_REPLAY_IN);
    CHECK_EQ(rx.len, PROTO_MAX_PAYLOAD);
    CHECK_EQ(rx.seq, 513);
    CHECK(memcmp(rx.payload, pay, PROTO_MAX_PAYLOAD) == 0);
    CHECK(!proto_rx_active(&rx));
    /* khung rỗng */
    n = build_frame(fr, PROTO_T_MEAS, NULL, 0, 1);
    CHECK_EQ(push_all(&rx, fr, n, &at), PROTO_RX_FRAME);
    CHECK_EQ(rx.len, 0);
}

TEST(proto_bitflip_crc)
{
    const uint8_t pay[5] = {1, 2, 3, 4, 5};
    uint8_t fr[32];
    uint16_t n = build_frame(fr, PROTO_T_CAPTURE, pay, 5, 9);
    fr[9] ^= 0x10;
    proto_rx_t rx;
    proto_rx_reset(&rx);
    uint16_t at;
    CHECK_EQ(push_all(&rx, fr, n, &at), PROTO_RX_ERR_CRC);
    CHECK(!proto_rx_active(&rx));
    /* khung đúng ngay sau vẫn đọc được */
    fr[9] ^= 0x10;
    CHECK_EQ(push_all(&rx, fr, n, &at), PROTO_RX_FRAME);
}

TEST(proto_len_too_big)
{
    uint8_t h[PROTO_HDR_LEN];
    proto_make_header(h, PROTO_T_REPLAY_IN, PROTO_MAX_PAYLOAD + 1U, 0);
    proto_rx_t rx;
    proto_rx_reset(&rx);
    uint16_t at;
    CHECK_EQ(push_all(&rx, h, PROTO_HDR_LEN, &at), PROTO_RX_ERR_LEN);
    CHECK_EQ(at, 4);                 /* biết ngay khi đủ 2 byte len */
    CHECK(!proto_rx_active(&rx));
}

TEST(proto_garbage_and_resync)
{
    const uint8_t pay[3] = {0xA5, 0x5A, 0xA5};   /* byte đồng bộ nằm trong payload */
    uint8_t buf[64];
    uint16_t g = 0;
    const uint8_t junk[] = {'h', 'i', 0x00, 0xFF, 0xA5, 'x', 0xA5, 0xA5};
    memcpy(buf, junk, sizeof junk);
    g = (uint16_t)sizeof junk;
    uint16_t n = build_frame(buf + g, PROTO_T_MEAS, pay, 3, 77);
    proto_rx_t rx;
    proto_rx_reset(&rx);
    /* rác không phải khung được trả IDLE để T_Comm đưa sang bộ đọc dòng lệnh */
    CHECK_EQ(proto_rx_push(&rx, 'h'), PROTO_RX_IDLE);
    proto_rx_reset(&rx);
    uint16_t at;
    CHECK_EQ(push_all(&rx, buf, (uint16_t)(g + n), &at), PROTO_RX_FRAME);
    CHECK_EQ(rx.seq, 77);
    CHECK_EQ(rx.len, 3);
    CHECK(memcmp(rx.payload, pay, 3) == 0);
}

TEST(proto_truncated_then_reset)
{
    const uint8_t pay[8] = {9, 8, 7, 6, 5, 4, 3, 2};
    uint8_t fr[32];
    uint16_t n = build_frame(fr, PROTO_T_MEAS, pay, 8, 5);
    proto_rx_t rx;
    proto_rx_reset(&rx);
    uint16_t at;
    CHECK_EQ(push_all(&rx, fr, 10, &at), PROTO_RX_MORE);   /* bị cắt giữa payload */
    CHECK(proto_rx_active(&rx));
    proto_rx_reset(&rx);                                    /* T_Comm gọi khi quá hạn chờ byte */
    CHECK(!proto_rx_active(&rx));
    CHECK_EQ(push_all(&rx, fr, n, &at), PROTO_RX_FRAME);
    CHECK_EQ(rx.seq, 5);
}

/* ----------------------------------------------------------------- nv_record */

TEST(nv_record_roundtrip)
{
    const uint8_t pay[11] = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11};
    uint8_t rec[64];
    CHECK_EQ(nv_record_size(11), 8 + 12 + 2);
    CHECK_EQ(nv_record_size(12), 8 + 12 + 2);
    CHECK_EQ(nv_record_pack(rec, sizeof rec, 3, 0x01020304U, pay, 11), APP_OK);
    CHECK_EQ(rec[0], 0x56);
    CHECK_EQ(rec[1], 0x4E);
    CHECK_EQ(rec[2], 3);
    CHECK_EQ(rec[3], 11);
    uint8_t out[11];
    uint32_t seq = 0;
    CHECK_EQ(nv_record_unpack(rec, sizeof rec, 3, out, 11, &seq), APP_OK);
    CHECK_EQ(seq, 0x01020304U);
    CHECK(memcmp(out, pay, 11) == 0);
    CHECK_EQ(nv_record_pack(rec, 21, 3, 1, pay, 11), APP_ERR_PARAM);   /* chỗ chứa thiếu 1 byte */
    CHECK_EQ(nv_record_unpack(rec, 21, 3, out, 11, &seq), APP_ERR_PARAM);
}

TEST(nv_record_errors)
{
    const uint8_t pay[4] = {0xDE, 0xAD, 0xBE, 0xEF};
    uint8_t rec[32];
    uint8_t out[4];
    uint32_t seq = 0;
    memset(rec, 0xFF, sizeof rec);
    CHECK_EQ(nv_record_unpack(rec, sizeof rec, 1, out, 4, &seq), APP_ERR_EMPTY);
    CHECK_EQ(nv_record_pack(rec, sizeof rec, 1, 7, pay, 4), APP_OK);
    rec[9] ^= 0x01;
    CHECK_EQ(nv_record_unpack(rec, sizeof rec, 1, out, 4, &seq), APP_ERR_CRC);
    rec[9] ^= 0x01;
    CHECK_EQ(nv_record_unpack(rec, sizeof rec, 2, out, 4, &seq), APP_ERR_PARAM);  /* sai kiểu */
    CHECK_EQ(nv_record_unpack(rec, sizeof rec, 1, out, 3, &seq), APP_ERR_PARAM);  /* sai độ dài */
    rec[0] = 0x00;                                                               /* hỏng magic */
    CHECK_EQ(nv_record_unpack(rec, sizeof rec, 1, out, 4, &seq), APP_ERR_CRC);
}

/* ----------------------------------------------------------------- alive, app_err, MeasFrame */

TEST(alive_mask)
{
    (void)alive_take();
    alive_beat(0);
    alive_beat(3);
    alive_beat(3);
    CHECK_EQ(alive_take(), 0x9);
    CHECK_EQ(alive_take(), 0);
    alive_beat(31);
    CHECK_EQ(alive_take(), 0x80000000U);
}

TEST(app_err_names)
{
    CHECK_STR(app_err_str(APP_OK), "OK");
    CHECK_STR(app_err_str(APP_ERR_CRC), "CRC");
    CHECK_STR(app_err_str(APP_ERR_NODEV), "NODEV");
    CHECK_STR(app_err_str((app_err_t)99), "?");
}

TEST(meas_frame_layout)
{
    CHECK_EQ(sizeof(MeasFrame), 32);
    CHECK_EQ(offsetof(MeasFrame, pf_x1000), 20);
    CHECK_EQ(offsetof(MeasFrame, seq), 28);
    CHECK_EQ(offsetof(MeasFrame, src), 30);
    CHECK_EQ(offsetof(MeasFrame, flags), 31);
    CHECK_EQ(MEAS_FRAME_VERSION, 1);
}

TEST(proto_put_le_bytes)
{
    uint8_t b[16];
    memset(b, 0xEE, sizeof b);
    uint8_t *p = proto_put_le(b, 0x1234U, 2);
    p = proto_put_le(p, (uint64_t)(int64_t)-2, 8);
    CHECK_EQ(p - b, 10);
    CHECK_EQ(b[0], 0x34);
    CHECK_EQ(b[1], 0x12);
    CHECK_EQ(b[2], 0xFE);
    CHECK_EQ(b[9], 0xFF);
    CHECK_EQ(b[10], 0xEE);
    CHECK_EQ(PROTO_REPLAY_OUT_LEN, 84);
}
