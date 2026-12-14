"""Test cho tools/check_rules.py (quy tắc docs/04_QuyTac_Firmware.md).

Chạy: py -3.11 -I -m unittest discover -s firmware/NILM_FW/tools/tests
Mỗi quy tắc máy kiểm có một cặp ví dụ đúng / sai dựng trong thư mục tạm.
"""
import contextlib
import io
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import check_rules as cr  # noqa: E402

HDR = """/* {name} — mô tả ngắn
 * Lớp      : {layer}
 * Vào/Ra   : không
 * Gọi từ   : test
 * Dùng chung: không
 * Lỗi      : không
 * Hằng số  : không
 * Cách thử : test PC
 */
"""

OK_C = """\
#include "{stem}.h"

/* Cộng hai số. */
uint32_t {stem}_add(uint32_t a, uint32_t b)
{{
    return a + b;
}}
"""

OK_H = """\
#include <stdint.h>

/* Cộng hai số, trả về tổng. */
uint32_t {stem}_add(uint32_t a, uint32_t b);
"""


class TreeCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(textwrap.dedent(text), encoding="utf-8")

    def module(self, layer, stem, c_body=None, h_body=None):
        hb = OK_H.format(stem=stem) if h_body is None else textwrap.dedent(h_body)
        cb = OK_C.format(stem=stem) if c_body is None else c_body
        self.write(f"App/{layer}/{stem}.h", HDR.format(name=f"{stem}.h", layer=layer) + hb)
        self.write(f"App/{layer}/{stem}.c", cb)

    def rules(self):
        return sorted({v.rule for v in cr.check_tree(self.root)})


class TestCleanTree(TreeCase):
    def test_clean_module_passes(self):
        self.module("dsp", "dsp_x")
        self.assertEqual(self.rules(), [])

    def test_comment_mentioning_float_is_ignored(self):
        self.module("dsp", "dsp_x", OK_C.format(stem="dsp_x") + "/* không dùng float, int hay malloc() */\n")
        self.assertEqual(self.rules(), [])


class TestLayers(TreeCase):
    def test_A2_dsp_includes_rtos(self):
        self.module("dsp", "dsp_x", '#include "cmsis_os2.h"\n' + OK_C.format(stem="dsp_x"))
        self.assertIn("A2", self.rules())

    def test_A2_upward_include(self):
        self.module("services", "svc_m")
        self.module("dsp", "dsp_x", '#include "svc_m.h"\n' + OK_C.format(stem="dsp_x"))
        self.assertIn("A2", self.rules())

    def test_A2_downward_include_ok(self):
        self.module("dsp", "dsp_x")
        self.module("services", "svc_m", '#include "dsp_x.h"\n' + OK_C.format(stem="svc_m"))
        self.assertEqual(self.rules(), [])

    def test_A3_hal_outside_bsp(self):
        body = OK_C.format(stem="svc_m") + "void svc_m_led(void)\n{\n    HAL_GPIO_WritePin(0, 1, 0);\n}\n"
        self.module("services", "svc_m", body,
                    OK_H.format(stem="svc_m") + "/* Bật LED. */\nvoid svc_m_led(void);\n")
        self.assertIn("A3", self.rules())

    def test_A3_duplicate_callback(self):
        cb = "void HAL_UART_TxCpltCallback(UART_HandleTypeDef *h)\n{\n    (void)h; /* không dùng */\n}\n"
        self.module("bsp", "bsp_a", '#include "main.h"\n' + OK_C.format(stem="bsp_a") + cb)
        self.module("bsp", "bsp_b", '#include "main.h"\n' + OK_C.format(stem="bsp_b") + cb)
        self.assertIn("A3", self.rules())


class TestModules(TreeCase):
    def test_A4_public_function_without_prefix(self):
        body = OK_C.format(stem="dsp_x") + "uint32_t helper(void)\n{\n    return 1u;\n}\n"
        self.module("dsp", "dsp_x", body)
        self.assertIn("A4", self.rules())

    def test_A4_static_helper_ok(self):
        body = "static uint32_t helper(void)\n{\n    return 1u;\n}\n" + OK_C.format(stem="dsp_x")
        self.module("dsp", "dsp_x", body)
        self.assertEqual(self.rules(), [])

    def test_A4_missing_header(self):
        self.write("App/dsp/dsp_y.c", OK_C.format(stem="dsp_y"))
        self.assertIn("A4", self.rules())

    def test_A4_wrong_file_prefix_for_layer(self):
        self.module("services", "meas")
        self.assertIn("A4", self.rules())

    def test_A4_file_variable_naming(self):
        self.module("services", "svc_m", "static uint32_t count;\n" + OK_C.format(stem="svc_m"))
        self.assertIn("A4", self.rules())

    def test_A4_nonstatic_file_variable(self):
        self.module("services", "svc_m", "uint32_t s_count;\n" + OK_C.format(stem="svc_m"))
        self.assertIn("A4", self.rules())

    def test_A4_static_assert_is_not_a_variable(self):
        h = OK_H.format(stem="dsp_x") + '_Static_assert(4U * 16U == 64U, "khung");\n'
        c = OK_C.format(stem="dsp_x") + '_Static_assert(sizeof(uint32_t) == 4U, "kiểu");\n'
        self.module("dsp", "dsp_x", c, h)
        self.assertEqual(self.rules(), [])

    def test_A4_cmsis_handler_allowed_in_bsp(self):
        body = OK_C.format(stem="bsp_f") + "void HardFault_Handler(void)\n{\n    bsp_f_add(1u, 2u);\n}\n"
        self.module("bsp", "bsp_f", body)
        self.assertEqual(self.rules(), [])

    def test_A6_missing_field(self):
        self.module("dsp", "dsp_x")
        p = self.root / "App/dsp/dsp_x.h"
        p.write_text(p.read_text(encoding="utf-8").replace(" * Cách thử : test PC\n", ""), encoding="utf-8")
        self.assertIn("A6", self.rules())

    def test_A6_prototype_without_comment(self):
        self.module("dsp", "dsp_x", h_body="#include <stdint.h>\n\nuint32_t dsp_x_add(uint32_t a, uint32_t b);\n")
        self.assertIn("A6", self.rules())

    def test_A7_static_state_in_dsp(self):
        self.module("dsp", "dsp_x", "static uint32_t s_acc;\n" + OK_C.format(stem="dsp_x"))
        self.assertIn("A7", self.rules())

    def test_A7_const_table_ok(self):
        self.module("dsp", "dsp_x", "static const uint16_t TAB[2] = {1u, 2u};\n" + OK_C.format(stem="dsp_x"))
        self.assertEqual(self.rules(), [])

    def test_A7_static_local_in_dsp(self):
        body = OK_C.format(stem="dsp_x") + "uint32_t dsp_x_n(void)\n{\n    static uint32_t s_n;\n    return ++s_n;\n}\n"
        self.module("dsp", "dsp_x", body, OK_H.format(stem="dsp_x") + "/* Đếm. */\nuint32_t dsp_x_n(void);\n")
        self.assertIn("A7", self.rules())


class TestTypes(TreeCase):
    def test_B1_plain_int(self):
        body = OK_C.format(stem="dsp_x") + "uint32_t dsp_x_b(void)\n{\n    int v = 3;\n    return (uint32_t)v;\n}\n"
        self.module("dsp", "dsp_x", body, OK_H.format(stem="dsp_x") + "/* B. */\nuint32_t dsp_x_b(void);\n")
        self.assertIn("B1", self.rules())

    def test_B2_float_type(self):
        body = OK_C.format(stem="dsp_x") + "uint32_t dsp_x_b(void)\n{\n    float v = 3;\n    return (uint32_t)v;\n}\n"
        self.module("dsp", "dsp_x", body, OK_H.format(stem="dsp_x") + "/* B. */\nuint32_t dsp_x_b(void);\n")
        self.assertIn("B2", self.rules())

    def test_B2_float_literal(self):
        body = OK_C.format(stem="dsp_x") + "uint32_t dsp_x_b(void)\n{\n    return (uint32_t)(2.5f * 2);\n}\n"
        self.module("dsp", "dsp_x", body, OK_H.format(stem="dsp_x") + "/* B. */\nuint32_t dsp_x_b(void);\n")
        self.assertIn("B2", self.rules())

    def test_B2_version_string_ok(self):
        body = OK_C.format(stem="svc_m") + 'const char *svc_m_ver(void)\n{\n    return "1.0.0";\n}\n'
        self.module("services", "svc_m", body, OK_H.format(stem="svc_m") + "/* Phiên bản. */\nconst char *svc_m_ver(void);\n")
        self.assertEqual(self.rules(), [])


class TestMemoryAndRtos(TreeCase):
    def test_C1_malloc(self):
        body = OK_C.format(stem="svc_m") + "void svc_m_b(void)\n{\n    void *p = malloc(4u);\n    (void)p; /* thử */\n}\n"
        self.module("services", "svc_m", body, OK_H.format(stem="svc_m") + "/* B. */\nvoid svc_m_b(void);\n")
        self.assertIn("C1", self.rules())

    def test_C1_thread_new_outside_app_main(self):
        body = OK_C.format(stem="svc_m") + "void svc_m_b(void)\n{\n    (void)osThreadNew(0, 0, 0); /* thử */\n}\n"
        self.module("services", "svc_m", body, OK_H.format(stem="svc_m") + "/* B. */\nvoid svc_m_b(void);\n")
        self.assertIn("C1", self.rules())

    def test_D3_priority_outside_tasks_h(self):
        body = OK_C.format(stem="svc_m") + "uint32_t svc_m_p(void)\n{\n    return (uint32_t)osPriorityHigh;\n}\n"
        self.module("services", "svc_m", body, OK_H.format(stem="svc_m") + "/* P. */\nuint32_t svc_m_p(void);\n")
        self.assertIn("D3", self.rules())

    def test_D4_wait_forever(self):
        body = OK_C.format(stem="svc_m") + "uint32_t svc_m_w(void)\n{\n    return osThreadFlagsWait(1u, 0u, osWaitForever);\n}\n"
        self.module("services", "svc_m", body, OK_H.format(stem="svc_m") + "/* W. */\nuint32_t svc_m_w(void);\n")
        self.assertIn("D4", self.rules())

    def test_D4_hal_max_delay(self):
        body = '#include "main.h"\n' + OK_C.format(stem="bsp_u") + \
            "uint32_t bsp_u_t(void)\n{\n    return (HAL_UART_Transmit(0, 0, 1u, HAL_MAX_DELAY) == HAL_OK) ? 1u : 0u;\n}\n"
        self.module("bsp", "bsp_u", body, OK_H.format(stem="bsp_u") + "/* T. */\nuint32_t bsp_u_t(void);\n")
        self.assertIn("D4", self.rules())


class TestErrors(TreeCase):
    def test_E1_err_without_must_check(self):
        h = OK_H.format(stem="dsp_x") + '#include "app_err.h"\n/* Làm. */\napp_err_t dsp_x_do(void);\n'
        body = OK_C.format(stem="dsp_x") + "app_err_t dsp_x_do(void)\n{\n    return APP_OK;\n}\n"
        self.write("App/common/app_err.h", HDR.format(name="app_err.h", layer="common") + "/* Mã lỗi. */\ntypedef uint8_t app_err_t;\n")
        self.module("dsp", "dsp_x", body, h)
        self.assertIn("E1", self.rules())

    def test_E1_void_cast_without_reason(self):
        body = OK_C.format(stem="dsp_x") + "void dsp_x_v(void)\n{\n    (void)dsp_x_add(1u, 2u);\n}\n"
        self.module("dsp", "dsp_x", body, OK_H.format(stem="dsp_x") + "/* V. */\nvoid dsp_x_v(void);\n")
        self.assertIn("E1", self.rules())

    def test_E1_void_cast_with_reason_ok(self):
        body = OK_C.format(stem="dsp_x") + "void dsp_x_v(void)\n{\n    (void)dsp_x_add(1u, 2u); /* chỉ để thử */\n}\n"
        self.module("dsp", "dsp_x", body, OK_H.format(stem="dsp_x") + "/* V. */\nvoid dsp_x_v(void);\n")
        self.assertEqual(self.rules(), [])

    def test_E1_hal_result_ignored(self):
        body = '#include "main.h"\n' + OK_C.format(stem="bsp_u") + \
            "void bsp_u_s(void)\n{\n    HAL_UART_Transmit(0, 0, 1u, 10u);\n    HAL_GPIO_WritePin(0, 1u, 0);\n}\n"
        self.module("bsp", "bsp_u", body, OK_H.format(stem="bsp_u") + "/* S. */\nvoid bsp_u_s(void);\n")
        v = [x for x in cr.check_tree(self.root) if x.rule == "E1"]
        self.assertEqual(len(v), 1, v)
        self.assertIn("HAL_UART_Transmit", v[0].msg)


class TestOwnership(TreeCase):
    def test_D2_bsp_i2c_only_from_ssd1306(self):
        self.module("bsp", "bsp_i2c")
        body = '#include "bsp_i2c.h"\n' + OK_C.format(stem="svc_ui") + \
            "uint32_t svc_ui_x(void)\n{\n    return bsp_i2c_add(1u, 2u);\n}\n"
        self.module("services", "svc_ui", body, OK_H.format(stem="svc_ui") + "/* X. */\nuint32_t svc_ui_x(void);\n")
        self.assertIn("D2", self.rules())

    def test_D2_wdg_error_count_is_read_only_ok(self):
        self.module("bsp", "bsp_wdg")
        body = '#include "bsp_wdg.h"\n' + OK_C.format(stem="svc_cli") + \
            "uint32_t svc_cli_x(void)\n{\n    return bsp_wdg_error_count();\n}\n"
        self.module("services", "svc_cli", body, OK_H.format(stem="svc_cli") + "/* X. */\nuint32_t svc_cli_x(void);\n")
        self.assertNotIn("D2", self.rules())

    def test_F3_flash_hal_outside_bsp_flash(self):
        body = '#include "main.h"\n' + OK_C.format(stem="bsp_io") + \
            "uint32_t bsp_io_f(void)\n{\n    return (HAL_FLASH_Unlock() == HAL_OK) ? 1u : 0u;\n}\n"
        self.module("bsp", "bsp_io", body, OK_H.format(stem="bsp_io") + "/* F. */\nuint32_t bsp_io_f(void);\n")
        self.assertIn("F3", self.rules())


class TestExceptions(TreeCase):
    def test_rule_ok_suppresses_and_is_listed(self):
        body = OK_C.format(stem="dsp_x") + \
            "uint32_t dsp_x_b(void)\n{\n    int v = 3; /* RULE-OK(B1): ví dụ ngoại lệ */\n    return (uint32_t)v;\n}\n"
        self.module("dsp", "dsp_x", body, OK_H.format(stem="dsp_x") + "/* B. */\nuint32_t dsp_x_b(void);\n")
        self.assertEqual(self.rules(), [])
        ex = cr.collect_exceptions(self.root)
        self.assertEqual([e.rule for e in ex], ["B1"])
        self.assertIn("ví dụ ngoại lệ", ex[0].msg)

    def test_rule_ok_needs_reason(self):
        body = OK_C.format(stem="dsp_x") + \
            "uint32_t dsp_x_b(void)\n{\n    int v = 3; /* RULE-OK(B1) */\n    return (uint32_t)v;\n}\n"
        self.module("dsp", "dsp_x", body, OK_H.format(stem="dsp_x") + "/* B. */\nuint32_t dsp_x_b(void);\n")
        self.assertIn("R0", self.rules())


MAIN_C = """\
/* USER CODE BEGIN Header */
/* USER CODE END Header */
#include "main.h"
int main(void)
{
  HAL_Init();
  /* USER CODE BEGIN 2 */
  /* USER CODE END 2 */
  while (1)
  {
  }
}
"""


class TestGenerated(TreeCase):
    def setUp(self):
        super().setUp()
        self.module("app", "app_main")
        self.write("Core/Src/main.c", MAIN_C)
        cr.write_baseline(self.root)

    def edit_block(self, new_inner):
        p = self.root / "Core/Src/main.c"
        t = p.read_text(encoding="utf-8")
        p.write_text(t.replace("  /* USER CODE BEGIN 2 */\n", "  /* USER CODE BEGIN 2 */\n" + new_inner), encoding="utf-8")

    def test_A1_pristine_ok(self):
        self.assertEqual(self.rules(), [])

    def test_A1_call_into_app_ok(self):
        self.edit_block("  app_main_add(1u, 2u);\n")
        self.assertEqual(self.rules(), [])

    def test_A1_too_many_lines(self):
        self.edit_block("  app_main_add(1u, 2u);\n" * 4)
        self.assertIn("A1", self.rules())

    def test_A1_not_an_app_call(self):
        self.edit_block("  HAL_Delay(5);\n")
        self.assertIn("A1", self.rules())

    def test_A1_non_ascii(self):
        self.edit_block("  app_main_add(1u, 2u); /* gọi app */\n")
        self.assertIn("A1", self.rules())

    def test_A1_edit_outside_user_code(self):
        p = self.root / "Core/Src/main.c"
        p.write_text(p.read_text(encoding="utf-8").replace("HAL_Init();", "HAL_Init();\n  app_main_add(1u, 2u);"),
                     encoding="utf-8")
        self.assertIn("A1", self.rules())

    def test_A1_missing_baseline(self):
        (self.root / cr.BASELINE_REL).unlink()
        self.assertIn("A1", self.rules())

    def test_A1_update_baseline_keeps_block_check(self):
        # Sau khi CubeMX sinh lại (phần ngoài USER CODE đổi), cập nhật baseline không được "hợp thức hóa"
        # móc sai đang nằm trong vùng USER CODE.
        self.edit_block("  HAL_Delay(5);\n")
        p = self.root / "Core/Src/main.c"
        p.write_text(p.read_text(encoding="utf-8").replace("HAL_Init();", "HAL_Init();\n  MX_GPIO_Init();"),
                     encoding="utf-8")
        cr.write_baseline(self.root, update=True)
        v = [x for x in cr.check_tree(self.root) if x.rule == "A1"]
        self.assertEqual(len(v), 1, v)
        self.assertIn("HAL_Delay", v[0].msg)

    def test_A1_update_baseline_accepts_new_block(self):
        p = self.root / "Core/Src/main.c"
        p.write_text(p.read_text(encoding="utf-8") + "/* USER CODE BEGIN 9 */\nint x;\n/* USER CODE END 9 */\n",
                     encoding="utf-8")
        cr.write_baseline(self.root, update=True)
        self.assertEqual(self.rules(), [])


class TestIoc(TreeCase):
    def write_ioc(self, pins=None, nvic=None, timebase="TIM4"):
        pins = dict(cr.EXPECTED_PINS if pins is None else pins)
        lines = [f"{p}.Signal={s}" for p, s in pins.items()]
        lines += ["PD0-OSC_IN.Signal=RCC_OSC_IN", "PD1-OSC_OUT.Signal=RCC_OSC_OUT"]
        nvic = nvic or {"DMA1_Channel1_IRQn": 5, "USART1_IRQn": 6}
        lines += [f"NVIC.{k}=true\\:{v}\\:0\\:false\\:false\\:true\\:true\\:false\\:true\\:true" for k, v in nvic.items()]
        lines += ["NVIC.SysTick_IRQn=true\\:15\\:0\\:false\\:false\\:false\\:true\\:false\\:false",
                  "NVIC.HardFault_IRQn=true\\:0\\:0\\:false\\:false\\:false\\:false\\:false\\:false",
                  f"NVIC.TimeBaseIP={timebase}"]
        self.write("NILM_FW.ioc", "\n".join(lines) + "\n")

    def test_ioc_ok(self):
        self.write_ioc()
        self.assertEqual(self.rules(), [])

    def test_F5_wrong_pin(self):
        pins = dict(cr.EXPECTED_PINS)
        pins["PB6"] = "I2C1_SDA"
        self.write_ioc(pins)
        self.assertIn("F5", self.rules())

    def test_F5_extra_pin(self):
        pins = dict(cr.EXPECTED_PINS)
        pins["PA2"] = "USART2_TX"
        self.write_ioc(pins)
        self.assertIn("F5", self.rules())

    def test_F5_timebase(self):
        self.write_ioc(timebase="TIM1")
        self.assertIn("F5", self.rules())

    def test_D3_irq_priority_below_5(self):
        self.write_ioc(nvic={"DMA1_Channel1_IRQn": 2})
        self.assertIn("D3", self.rules())


class TestCallgraph(unittest.TestCase):
    def test_C2_recursion_detected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.ci"
            p.write_text(
                'graph: { title: "a.c"\n'
                'node: { title: "f" label: "f\\na.c:3:5\\n8 bytes (static)" }\n'
                'node: { title: "g" label: "g\\na.c:4:5\\n8 bytes (static)" }\n'
                'edge: { sourcename: "f" targetname: "g" label: "a.c:3:27" }\n'
                'edge: { sourcename: "g" targetname: "f" label: "a.c:4:23" }\n'
                'edge: { sourcename: "f" targetname: "a.c:h" label: "a.c:3:38" }\n}\n', encoding="utf-8")
            v = cr.check_callgraph([p])
            self.assertEqual([x.rule for x in v], ["C2"])
            self.assertIn("f", v[0].msg)

    def test_C2_no_recursion(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.ci"
            p.write_text('graph: { title: "a.c"\n'
                         'edge: { sourcename: "f" targetname: "g" label: "a.c:3:27" }\n}\n', encoding="utf-8")
            self.assertEqual(cr.check_callgraph([p]), [])

    def test_C2_cli_without_ci_files_fails(self):
        # Mất cờ -fcallgraph-info trong app.cmake thì không có file .ci: không được báo "sạch".
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "CMakeFiles" / "nilm_app.dir" / "App" / "app").mkdir(parents=True)
            with contextlib.redirect_stdout(io.StringIO()) as out:
                rc = cr.main(["--callgraph", d])
            self.assertEqual(rc, 1)
            self.assertIn("-fcallgraph-info", out.getvalue())


if __name__ == "__main__":
    unittest.main()
