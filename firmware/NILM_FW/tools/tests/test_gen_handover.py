"""Test cho tools/gen_handover.py (sinh BAN_GIAO.md từ khối đầu file .h, app_tasks.h, app_config.h).

Chạy: py -3.11 -I -m unittest discover -s firmware/NILM_FW/tools/tests
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_handover as gh  # noqa: E402

HDR = """/* svc_x.h — Dịch vụ thử: làm việc X
 * Lớp      : services
 * Vào/Ra   : vào A; ra B
 *            (dòng nối tiếp)
 * Gọi từ   : T_X
 * Dùng chung: không
 * Lỗi      : APP_ERR_PARAM khi sai
 * Hằng số  : X_MAX
 * Cách thử : lệnh "x" */
#ifndef SVC_X_H
#define SVC_X_H

#include <stdint.h>

typedef struct {
    uint32_t a;   /* không phải hàm */
} svc_x_t;

_Static_assert(sizeof(svc_x_t) == 4U, "không phải hàm");

/* Khởi tạo X */
void svc_x_init(void);

/* Làm X với n phần tử;
 * trả APP_ERR_PARAM nếu n = 0 */
APP_MUST_CHECK app_err_t svc_x_do(const uint8_t *p,
                                  uint16_t n);

#endif
"""

TASKS = """#define APP_TASK_LIST(X) \\
    X(MEASURE, "T_Measure", svc_meas_task,       osPriorityAboveNormal, 160U)         \\
    X(SUPER,   "T_Super",   app_supervisor_task, osPriorityHigh,        96U)
"""

CONFIG = """#ifndef APP_CONFIG_H
#define APP_CONFIG_H
#define MEAS_FS_HZ        3200U      /* tần số lấy mẫu mỗi kênh */
#define APP_FW_VERSION_STR "1.0.0"
#define NO_COMMENT 5U
#endif
"""


class TestParse(unittest.TestCase):
    def test_header_block(self):
        desc, fields = gh.parse_header_block(HDR)
        self.assertEqual(desc, "Dịch vụ thử: làm việc X")
        self.assertEqual(fields["Lớp"], "services")
        self.assertEqual(fields["Vào/Ra"], "vào A; ra B (dòng nối tiếp)")
        self.assertEqual(fields["Cách thử"], 'lệnh "x"')
        self.assertEqual(len(fields), 7)

    def test_prototypes_with_comments(self):
        protos = gh.parse_prototypes(HDR)
        self.assertEqual([p[0] for p in protos],
                         ["void svc_x_init(void);",
                          "APP_MUST_CHECK app_err_t svc_x_do(const uint8_t *p, uint16_t n);"])
        self.assertEqual(protos[0][1], "Khởi tạo X")
        self.assertEqual(protos[1][1], "Làm X với n phần tử; trả APP_ERR_PARAM nếu n = 0")

    def test_tasks(self):
        t = gh.parse_tasks(TASKS)
        self.assertEqual(t[0], {"id": "MEASURE", "name": "T_Measure", "fn": "svc_meas_task",
                                "prio": "osPriorityAboveNormal", "words": 160})
        self.assertEqual(t[1]["words"], 96)

    def test_constants(self):
        c = gh.parse_constants(CONFIG)
        self.assertEqual(c[0], ("MEAS_FS_HZ", "3200U", "tần số lấy mẫu mỗi kênh"))
        self.assertIn(("NO_COMMENT", "5U", ""), c)
        self.assertNotIn("APP_CONFIG_H", [x[0] for x in c])


class TestRender(unittest.TestCase):
    def test_tree_to_markdown(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "App/services").mkdir(parents=True)
            (root / "App/config").mkdir(parents=True)
            (root / "App/third_party/f").mkdir(parents=True)
            (root / "App/services/svc_x.h").write_text(HDR, encoding="utf-8")
            (root / "App/config/app_tasks.h").write_text(TASKS, encoding="utf-8")
            (root / "App/config/app_config.h").write_text(CONFIG, encoding="utf-8")
            (root / "App/third_party/f/font.h").write_text("/* không kiểm */\n", encoding="utf-8")
            md = gh.render(root, size_text="Flash: 1 / 2 B", exceptions=[])
        self.assertIn("| services | `svc_x.h` | Dịch vụ thử: làm việc X |", md)
        self.assertIn("`void svc_x_init(void);`", md)
        self.assertIn("| T_Measure | `svc_meas_task` | osPriorityAboveNormal | 160 | 640 |", md)
        self.assertIn("| `MEAS_FS_HZ` | `3200U` | tần số lấy mẫu mỗi kênh |", md)
        self.assertIn("Flash: 1 / 2 B", md)
        self.assertIn("Không có ngoại lệ", md)
        self.assertNotIn("font.h", md)


if __name__ == "__main__":
    unittest.main()
