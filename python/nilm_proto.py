"""nilm_proto — Khung nhị phân UART của firmware NILM (đối ứng App/common/proto.h).

Khung: A5 5A | type u8 | len u16 LE | seq u16 LE | payload (len ≤ 256) | CRC16-MODBUS LE (tính từ byte type).
Byte không thuộc khung nào là văn bản (trả lời dòng lệnh, kết thúc bằng LF).
"""
from __future__ import annotations

import struct

SYNC0, SYNC1 = 0xA5, 0x5A
HDR_LEN = 7
CRC_LEN = 2
MAX_PAYLOAD = 256

T_MEAS = 1          # mạch → PC: MeasFrame 32 B
T_CAPTURE = 2       # mạch → PC: 64 cặp mẫu thô u32 (V bit 11:0, I bit 27:16)
T_REPLAY_IN = 3     # PC → mạch: 64 × {u16 V, u16 I}
T_REPLAY_OUT = 4    # mạch → PC: kết quả DSP 52 B + MeasFrame 32 B
T_NILM_EV = 5       # mạch → PC: sự kiện NILM 32 B (proto_nilm_ev_t), khi stream on; seq = số thứ tự sự kiện

MEAS_FMT = "<IiiiiHHHHHBB"
MEAS_KEYS = ("t_ms", "v_mV", "i_mA", "p_dW", "q_dvar", "pf_x1000", "f_cHz", "h3_mA", "h5_mA", "seq", "src",
             "flags")
REPLAY_OUT_FMT = "<IIqqIIHHHHHiiBB"
REPLAY_OUT_KEYS = ("v_rms_q4", "i_rms_q4", "p_q8", "q_q8", "h3_q4", "h5_q4", "f_cHz", "v_min_lsb", "v_max_lsb",
                   "i_min_lsb", "i_max_lsb", "off_v_q4", "off_i_q4")
REPLAY_OUT_LEN = struct.calcsize(REPLAY_OUT_FMT) + struct.calcsize(MEAS_FMT)
assert struct.calcsize(MEAS_FMT) == 32 and REPLAY_OUT_LEN == 84
NILM_EV_FMT = "<IBBBBiii12s"   # t_ms | act (1 bật, 2 tắt) | flags | n_run | rsv | ΔP dW | ΔQ dvar | Δh3 mA | tên
NILM_EV_KEYS = ("t_ms", "act", "flags", "n_run", "dp_dW", "dq_dvar", "dh3_mA", "name")
NILM_FL_LEARNED = 0x01   # sự kiện BẬT vừa được học
NILM_FL_UNKNOWN = 0x02   # không xác định được thiết bị
assert struct.calcsize(NILM_EV_FMT) == 32


def crc16_modbus(data: bytes, crc: int = 0xFFFF) -> int:
    """CRC16-MODBUS (đa thức 0xA001 đảo, khởi đầu 0xFFFF), giống common/crc16.c."""
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def make_frame(type_: int, payload: bytes, seq: int) -> bytes:
    """Đóng khung payload; ValueError nếu payload > 256 B."""
    if len(payload) > MAX_PAYLOAD:
        raise ValueError(f"payload {len(payload)} B > {MAX_PAYLOAD}")
    hdr = struct.pack("<BBBHH", SYNC0, SYNC1, type_, len(payload), seq & 0xFFFF)
    crc = crc16_modbus(hdr[2:] + payload)
    return hdr + payload + struct.pack("<H", crc)


class StreamParser:
    """Tách luồng byte từ mạch thành sự kiện ("text", str) và ("frame", type, seq, payload).

    Máy trạng thái giống proto_rx_push trong C: A5 bắt đầu khung, A5 A5 đồng bộ lại, len > 256 hoặc sai CRC
    thì bỏ khung (đếm ở len_errors / crc_errors). Dòng văn bản được trả khi gặp LF (bỏ CR).
    """

    def __init__(self) -> None:
        self.crc_errors = 0
        self.len_errors = 0
        self._hdr = bytearray()
        self._payload = bytearray()
        self._len = 0
        self._crc = bytearray()
        self._pos = 0               # 0 = đang tìm A5
        self._line = bytearray()

    def reset(self) -> None:
        """Bỏ khung dở dang (giống proto_rx_reset khi quá COMM_RX_TIMEOUT_MS)."""
        self._pos = 0

    def feed(self, data: bytes) -> list:
        ev: list = []
        for b in data:
            self._byte(b, ev)
        return ev

    def _text_byte(self, b: int, ev: list) -> None:
        if b == 0x0A:
            ev.append(("text", self._line.decode("ascii", errors="replace").rstrip("\r")))
            self._line.clear()
        else:
            self._line.append(b)

    def _byte(self, b: int, ev: list) -> None:
        pos = self._pos
        if pos == 0:
            if b == SYNC0:
                self._hdr = bytearray([b])
                self._pos = 1
            else:
                self._text_byte(b, ev)
            return
        if pos == 1:
            if b == SYNC1:
                self._hdr.append(b)
                self._pos = 2
            elif b != SYNC0:        # A5 A5: byte A5 sau có thể là đầu khung thật
                self._pos = 0
                self._text_byte(b, ev)
            return
        if pos < HDR_LEN:
            self._hdr.append(b)
            self._pos += 1
            if self._pos == 5:
                self._len = self._hdr[3] | (self._hdr[4] << 8)
                if self._len > MAX_PAYLOAD:
                    self.len_errors += 1
                    self._pos = 0
                    return
            if self._pos == HDR_LEN:
                self._payload = bytearray()
                self._crc = bytearray()
            return
        if len(self._payload) < self._len:
            self._payload.append(b)
            self._pos += 1
            return
        self._crc.append(b)
        self._pos += 1
        if len(self._crc) < CRC_LEN:
            return
        self._pos = 0
        crc_rx = self._crc[0] | (self._crc[1] << 8)
        if crc16_modbus(bytes(self._hdr[2:]) + bytes(self._payload)) != crc_rx:
            self.crc_errors += 1
            return
        seq = self._hdr[5] | (self._hdr[6] << 8)
        ev.append(("frame", self._hdr[2], seq, bytes(self._payload)))


def unpack_meas(payload: bytes) -> dict:
    """MeasFrame 32 B → dict (khóa như meas_frame.h)."""
    if len(payload) != 32:
        raise ValueError(f"MeasFrame cần 32 B, nhận {len(payload)}")
    return dict(zip(MEAS_KEYS, struct.unpack(MEAS_FMT, payload)))


def unpack_nilm_ev(payload: bytes) -> dict:
    """proto_nilm_ev_t 32 B → dict (khóa NILM_EV_KEYS); tên bỏ phần đệm '\\0' ("" = không xác định)."""
    if len(payload) != 32:
        raise ValueError(f"sự kiện NILM cần 32 B, nhận {len(payload)}")
    t, act, flags, n_run, _rsv, dp, dq, dh3, name = struct.unpack(NILM_EV_FMT, payload)
    name = name.split(b"\0", 1)[0].decode("ascii", errors="replace")
    return dict(zip(NILM_EV_KEYS, (t, act, flags, n_run, dp, dq, dh3, name)))


def unpack_replay_out(payload: bytes) -> tuple[dict, dict]:
    """REPLAY_OUT 84 B → (kết quả DSP như dsp_frame_out_t, MeasFrame)."""
    if len(payload) != REPLAY_OUT_LEN:
        raise ValueError(f"REPLAY_OUT cần {REPLAY_OUT_LEN} B, nhận {len(payload)}")
    n = struct.calcsize(REPLAY_OUT_FMT)
    vals = struct.unpack(REPLAY_OUT_FMT, payload[:n])
    out = dict(zip(REPLAY_OUT_KEYS, vals[:13]))
    out["clipped"] = vals[13] & 1
    out["settled"] = (vals[13] >> 1) & 1
    return out, unpack_meas(payload[n:])


def pack_replay_out(out, meas: dict) -> bytes:
    """Ngược của unpack_replay_out (dùng cho mạch giả trong test). out: dsp_ref.FrameOut hoặc dict."""
    get = (lambda k: out[k]) if isinstance(out, dict) else (lambda k: getattr(out, k))
    flags = (1 if get("clipped") else 0) | (2 if get("settled") else 0)
    head = struct.pack(REPLAY_OUT_FMT, *[get(k) for k in REPLAY_OUT_KEYS], flags, 0)
    return head + struct.pack(MEAS_FMT, *[meas[k] for k in MEAS_KEYS])


def pack_replay_in(pairs: list[int]) -> bytes:
    """64 cặp (V | I << 16) → payload REPLAY_IN 256 B (u16 V, u16 I, little-endian)."""
    return struct.pack(f"<{len(pairs)}I", *pairs)


def unpack_capture(payload: bytes) -> list[int]:
    """Payload CAPTURE → danh sách cặp u32 (V bit 11:0, I bit 27:16)."""
    if len(payload) % 4:
        raise ValueError("payload CAPTURE phải chia hết cho 4")
    return list(struct.unpack(f"<{len(payload) // 4}I", payload))
