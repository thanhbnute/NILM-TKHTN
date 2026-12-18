/* app_config.h — Hằng số cấu hình chung của firmware (lấy mẫu, chu kỳ task, địa chỉ flash, UART)
 * Lớp      : config (không phụ thuộc gì)
 * Vào/Ra   : không (chỉ #define)
 * Gọi từ   : mọi lớp
 * Dùng chung: chỉ đọc lúc biên dịch
 * Lỗi      : static assert ở cuối file chặn cấu hình sai (ví dụ khung không đủ 1 chu kỳ 50 Hz)
 * Hằng số  : MEAS_*, TASK chu kỳ *_PERIOD_MS, NV_*, COMM_*, CLI_*, PZEM_*, NILM_*, KWH_*, TARIFF_*, RTC_*
 * Cách thử : build.py (biên dịch); đổi một hằng số thì chạy lại host_test.py và build.py */
#ifndef APP_CONFIG_H
#define APP_CONFIG_H

/* Phiên bản firmware, in ra bởi lệnh "ver" và trang HỆ THỐNG */
#define APP_FW_VERSION_STR "1.2.0"   /* 1.2: học và xóa bằng nút; 1.1: nhật ký kWh ở trang 63 (bố cục flash đổi) */

/* ---- Lấy mẫu (khớp CubeMX: TIM3 PSC 0, ARR 22499 ở 72 MHz) */
#define MEAS_FS_HZ           3200U   /* tần số lấy mẫu mỗi kênh */
#define MEAS_N_PER_FRAME     64U     /* số cặp mẫu mỗi khung (20 ms ở 50 Hz) */
#define MEAS_FRAME_MS        20U     /* chu kỳ khung */
#define MEAS_Q_DELAY_SAMPLES 16U     /* trễ 1/4 chu kỳ 50 Hz để tính Q */
#define MEAS_ADC_MAX_LSB     4095    /* giá trị ADC lớn nhất (12 bit) */
#define MEAS_ADC_MID_LSB     2048    /* điểm giữa danh định, giá trị đầu cho bộ lọc offset */
#define MEAS_CLIP_MARGIN_LSB 4       /* mẫu ≤ 4 hoặc ≥ 4091 coi là chạm biên */
#define MEAS_OFFSET_SHIFT    4U      /* IIR offset: đi 1/16 độ lệch mỗi khung (hằng thời gian ~0,32 s) */
#define MEAS_SETTLE_FRAMES   3U      /* số khung đầu chưa tin được (offset, trễ Q, tần số chưa ổn) */
#define MEAS_FREQ_HYST_Q4    800     /* trễ 50 LSB khi dò điểm cắt 0 của áp (chống nhiễu) */
#define MEAS_FREQ_TIMEOUT    320U    /* quá 320 mẫu (5 khung) không có điểm cắt hợp lệ → f = 0 */
#define MEAS_FREQ_MIN_HZ     40U     /* chu kỳ hợp lệ 40–70 Hz */
#define MEAS_FREQ_MAX_HZ     70U
#define MEAS_I_MIN_Q4        48      /* dòng RMS < 3 LSB (~27 mA) → PF = 0 */

/* ---- Chu kỳ task (ms) */
#define UI_PERIOD_MS      200U
#define PZEM_PERIOD_MS    1000U
#define STORAGE_PERIOD_MS 600000U    /* 10 phút */
#define SUPER_PERIOD_MS   500U       /* T_Super kiểm nhịp và nạp watchdog */
#define SUPER_WINDOW_MS   2000U      /* mọi task phải báo sống trong cửa sổ này */

/* ---- Flash nội: 4 trang cuối (1 KB/trang) dành cho lưu trữ */
#define NV_PAGE_SIZE       1024U
#define NV_AREA_START_ADDR 0x0800F000U
#define NV_AREA_END_ADDR   0x08010000U
#define NV_CAL_A_ADDR      0x0800F000U  /* trang 60: hiệu chuẩn bản A */
#define NV_CAL_B_ADDR      0x0800F400U  /* trang 61: hiệu chuẩn bản B */
#define NV_NILM_ADDR       0x0800F800U  /* trang 62: tập học NILM (3 bản ghi 214 B) */
#define NV_KWH_ADDR        0x0800FC00U  /* trang 63: nhật ký kWh, KWH_SLOTS ô × KWH_REC_LEN B ghi tuần tự */

/* ---- UART với PC */
#define COMM_BAUD_DEFAULT 115200U
#define COMM_BAUD_MIN     9600U      /* dải lệnh "baud" (bsp_uart_pc_set_baud kiểm cùng dải) */
#define COMM_BAUD_MAX     921600U
#define COMM_STREAM_DEPTH 8U         /* hàng đợi MeasFrame T_Measure → T_Comm (160 ms) */
#define STORAGE_QUEUE_DEPTH 4U       /* hàng đợi yêu cầu ghi flash */
#define CAPTURE_FRAMES    8U         /* lệnh "cap": số khung 20 ms mẫu thô chụp liền nhau (2 KB RAM) */
#define UI_OLED_RETRY_MS  5000U      /* OLED lỗi: thử gỡ kẹt và khởi tạo lại sau khoảng này */
#define UI_BTN_DEBOUNCE_MS 20U       /* dội phím: thấy nhả sớm hơn khoảng này sau lúc đè thì đọc lại; thấy đè sớm hơn sau lúc nhả thì bỏ */
#define UI_BTN_EDGE_MS    50U        /* cạnh xuống mới ở nút đang đè: sớm hơn khoảng này sau lúc đè là dội, muộn hơn là đã nhả
                                        rồi đè lại (phải dài hơn 1 lần vẽ + gửi OLED ≈ 25 ms) */
#define UI_BTN_HOLD_START_MS 1000U   /* giữ từ mốc này thì không còn là bấm nhanh, bắt đầu đếm ngược */
#define UI_BTN_HOLD_MS    5000U      /* giữ đủ khoảng này thì xóa (kWh hoặc tập học) */
#define UI_BTN_POLL_MS    50U        /* nhịp T_UI khi đang có nút đè */
#define UI_MSG_MS         2000U      /* thông báo ngắn trên OLED (DA XOA kWh, LOI …) hiện trong khoảng này */
#define UI_PICK_TIMEOUT_MS 30000U    /* màn CHỌN TÊN: không có thao tác nút trong khoảng này thì về màn thường */
#define UI_OLED_FLIP_X    0U         /* 1: lật cột (lệnh 0xA1), 0: không (0xA0). Chữ soi gương trái–phải: đổi giá trị này */
#define UI_OLED_FLIP_Y    0U         /* 1: quét hàng ngược (0xC8), 0: xuôi (0xC0). Chữ lộn trên–dưới: đổi giá trị này;
                                       lộn đầu 180°: đổi cả hai. Module của nhóm (12/12/2026): cả hai = 0 */
#define PZEM_REPLY_TIMEOUT_MS 200U   /* chờ PZEM trả lời (25 B ở 9600 baud ≈ 26 ms) */
#define PZEM_STALE_MS     3000U      /* số đo PZEM cũ hơn thì coi là mất PZEM */
#define MEAS_WAIT_MS      100U       /* T_Measure chờ ngắt DMA quá hạn này thì đếm 1 lần "timeout" */
#define COMM_RX_TIMEOUT_MS 50U       /* khung nhị phân dở dang quá hạn này thì bỏ */
#define CLI_LINE_MAX      64U        /* dòng lệnh dài nhất (không kể ký tự kết thúc) */

/* ---- NILM: thuật toán (khớp python/nilm_ref.py; đổi ở cả hai nơi — test nilm_vec_consts bắt chỗ lệch) */
#define NILM_DEC_N              5U      /* 5 khung 20 ms → 1 mẫu 10 Hz */
#define NILM_WIN_N              10U     /* cửa sổ trung vị 1 s */
#define NILM_EV_TRIG_DW         150     /* |P − trung vị trước| > 15 W → QUÁ_ĐỘ */
#define NILM_EV_MIN_DW          200     /* |ΔP| ≥ 20 W mới là sự kiện */
#define NILM_EV_STABLE_RANGE_DW 100     /* max − min của P trong 1 s ≤ 10 W → đã ổn định */
#define NILM_EV_TIMEOUT_N       50U     /* QUÁ_ĐỘ quá 5 s → xác nhận, settled = false */
#define NILM_EV_TRIG_H3         20      /* |h3 − trung vị trước| > 20 mA → QUÁ_ĐỘ (sạc laptop: P < 20 W) */
#define NILM_EV_MIN_H3          25      /* |Δh3| ≥ 25 mA cũng là sự kiện */
#define NILM_OFF_RES_H3         20      /* nguồn xung còn chạy nếu h3 sau > nền + thiết bị khác + 20 mA */
#define NILM_BASE_DRIFT_DW      50      /* nền chỉ trôi chậm: lệch nền ≤ 5 W … */
#define NILM_BASE_DRIFT_H3      10      /* … và ≤ 10 mA h3 mới cập nhật vào nền */
#define NILM_KNN_K              3U      /* số láng giềng bỏ phiếu */
#define NILM_Z_SCALE            256     /* z-score nhân 256 (giữ số nguyên) */
#define NILM_REJECT_MULT        3       /* ngưỡng loại bỏ = 3 × khoảng cách TB trong cùng lớp */
#define NILM_TRACK_N            200U    /* 20 s sau khi bật: bám mức P/Q/h3 của thiết bị vừa bật */
#define NILM_SMPS_P_PER_H3      16      /* |ΔP| (dW) ≤ 16·|Δh3| (mA) → nguồn xung, công suất đổi theo tải */
#define NILM_Q_FCORR_K          329     /* π/10000 · 2^20: bỏ sai số Q do trễ 16 mẫu khác 90° khi f ≠ 50 Hz */
#define NILM_F_NOM_CHZ          5000    /* 50,00 Hz danh định (không chỉnh) */
#define NILM_F_MIN_CHZ          4800    /* ngoài 48–52 Hz: f không hợp lệ, không hiệu chỉnh Q */
#define NILM_F_MAX_CHZ          5200
#define NILM_FEAT_MAX           65535   /* đặc trưng |ΔP|, |ΔQ|, |Δh3| kẹp ở đây (lưu u16) */
#define NILM_TRAIN_MAX          64U     /* tập học tối đa 64 mẫu … */
#define NILM_CLASS_MAX          8U      /* … 8 lớp … */
#define NILM_NAME_LEN           12U     /* … tên ≤ 11 ký tự [a-z0-9_] + '\0' */
#define NILM_LEARN_CLS_MAX      6U      /* học bằng nút: ≤ 6 lớp … */
#define NILM_LEARN_PER_CLS      10U     /* … mỗi lớp ≤ 10 mẫu (cũ nhất bị bỏ). Đường upload từ PC vẫn 8 lớp / 64 mẫu */

/* ---- kWh và tiền điện (nilm_energy) */
#define KWH_DT_MAX_MS           2000U   /* khoảng giữa 2 khung kẹp ở đây (mất khung, quay vòng ms) */
#define KWH_P_MAX_DW            65535   /* P và mức từng thiết bị kẹp ở đây (6,5535 kW; P·Δt ≤ 65.535 × 2.000 vừa u32) */
#define KWH_BIND_WAIT_S         30U     /* tập học ít lớp hơn lúc đã gắn: chờ chừng này giây rồi gắn lại (xóa kWh từng thiết bị) */
#define KWH_REC_LEN             64U     /* bản ghi kWh: 8 B đầu nv_record + 54 B payload + 2 B CRC */
#define KWH_SLOTS               16U     /* số ô trang 63 (16 × 64 B = 1 KB); ô cuối chừa cho ghi khẩn */
#define KWH_LOCK_MS             20U     /* T_Storage chờ mutex NILM tối đa khi đóng gói bản ghi kWh (ghi khẩn cần nhanh) */
#define KWH_TICK_MS             1000U   /* nhịp svc_energy trong T_NILM: RTC, sang ngày/tháng, gắn tập học */
#define KWH_VLOSS_MV            110000  /* áp lưới dưới mức này (khi đã canh) = mất điện → ghi khẩn */
#define KWH_VARM_MV             176000  /* canh khi áp ≥ mức này (80 % của 220 V) … */
#define KWH_ARM_FRAMES          50U     /* … liên tục chừng này khung có VALID (1 s); USB (0 V) không bao giờ canh */
/* biểu giá sinh hoạt từ 1/11/2026 (SGGP: QĐ 2892/QĐ-BCT), đơn giá chưa VAT; VAT 8 % tới 31/12/2026, sau đó có thể về 10 %;
 * đặt mọi giá = 0 thì không hiện tiền */
#define TARIFF_LIMIT_KWH_1      100U    /* bậc 1: 0..100 kWh; bậc 2 tới 200; bậc 3 tới 400; bậc 4 tới 700; bậc 5 trên 700 */
#define TARIFF_LIMIT_KWH_2      200U
#define TARIFF_LIMIT_KWH_3      400U
#define TARIFF_LIMIT_KWH_4      700U
#define TARIFF_PRICE_VND_1      1901U   /* đồng/kWh, chưa VAT */
#define TARIFF_PRICE_VND_2      2289U
#define TARIFF_PRICE_VND_3      2894U
#define TARIFF_PRICE_VND_4      3456U
#define TARIFF_PRICE_VND_5      3844U
#define TARIFF_VAT_PCT          8U

/* ---- RTC (bsp_rtc; bộ đếm = số giây từ 2000-01-01 00:00:00 giờ Việt Nam, spec kWh mục 5.3) */
#define RTC_SEC_MIN             820540800U  /* 2026-01-01 00:00:00; bộ đếm nhỏ hơn thì coi là chưa đặt giờ */
/* tSU(LSE) điển hình ~3 s, thạch anh Blue Pill có thể lâu hơn (5 s trước rà cuối 15/12); không chặn: T_NILM hỏi mỗi 1 s */
#define RTC_LSE_TIMEOUT_MS      30000U  /* chờ LSE khởi động tối đa (tính từ bsp_rtc_init); quá hạn → FAIL, không thử lại */
#define RTC_SPIN_MAX            100000U /* lần đọc tối đa khi chờ RSF/RTOFF (≈ 14 ms); bình thường ≤ 3 chu kỳ RTCCLK ≈ 92 µs */

/* ---- NILM: task T_NILM (svc_nilm) */
#define NILM_QUEUE_DEPTH        4U      /* hàng đợi qMeas T_Measure → T_NILM: 4 khung = 80 ms */
#define NILM_WAIT_MS            100U    /* T_NILM chờ khung tối đa chừng này rồi báo sống */
#define NILM_LOCK_MS            50U     /* chờ mutex NILM tối đa (T_NILM quá hạn thì bỏ khung) */
#define NILM_LEARN_TIMEOUT_MS   60000U  /* lệnh learn: không có sự kiện BẬT trong 60 s thì hủy */
#define NILM_EV_RING            4U      /* vòng sự kiện chờ T_Comm gửi PC (đầy thì bỏ cũ nhất) */
#define NILM_VIEW_RUN           4U      /* số thiết bị đang chạy chép cho trang OLED */
#define NILM_TRAIN_CHUNK        204U    /* tập học 612 B lưu thành 3 bản ghi nv_record, mỗi bản 204 B payload */
#define NILM_SAVE_LOCK_MS       500U    /* T_Storage chờ mutex NILM tối đa chừng này khi ghi tập học */

/* ---- PZEM-004T v3 */
#define PZEM_ADDR_DEFAULT 0xF8U      /* địa chỉ chung của PZEM (Modbus) */
#define PZEM_BAUD         9600U

_Static_assert(MEAS_N_PER_FRAME * 1000U == MEAS_FS_HZ * MEAS_FRAME_MS, "khung phải đúng MEAS_FRAME_MS");
_Static_assert(MEAS_Q_DELAY_SAMPLES * 4U == MEAS_N_PER_FRAME, "trễ Q phải là 1/4 chu kỳ 50 Hz");
_Static_assert(SUPER_WINDOW_MS >= 2U * SUPER_PERIOD_MS, "cửa sổ nhịp phải ≥ 2 chu kỳ T_Super");

#endif
