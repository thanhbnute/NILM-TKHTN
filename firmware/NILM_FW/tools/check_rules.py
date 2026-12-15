#!/usr/bin/env python3
"""check_rules.py — máy kiểm các quy tắc firmware NILM (docs/04_QuyTac_Firmware.md).

Chạy từ bất kỳ đâu:
    py -3.11 -I firmware/NILM_FW/tools/check_rules.py              kiểm toàn bộ
    py -3.11 -I firmware/NILM_FW/tools/check_rules.py --list       in các quy tắc máy kiểm
    py -3.11 -I firmware/NILM_FW/tools/check_rules.py --baseline   ghi lại baseline USER CODE (sau khi CubeMX sinh code)
    py -3.11 -I firmware/NILM_FW/tools/check_rules.py --callgraph build/Debug   kiểm đệ quy (C2) từ file .ci
Mã thoát: 0 = sạch, 1 = có vi phạm.

Ngoại lệ: viết "RULE-OK(<ID>): <lý do>" trong chú thích trên cùng dòng, hoặc trên một dòng chỉ có chú thích
ngay phía trên. Ngoại lệ được liệt kê trong BAN_GIAO.md. Thiếu lý do thì báo R0.
Bộ kiểm làm việc theo dòng trên mã đã xóa chú thích/chuỗi; nó không phải trình biên dịch. Phần nó không
bắt được (đánh dấu "Soát" trong docs/04) phải soát bằng mắt.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path

ROOT_DEFAULT = Path(__file__).resolve().parents[1]
BASELINE_REL = "tools/usercode_baseline.json"

RULES = {
    "A1": "File CubeMX: chỉ sửa trong USER CODE, ≤ 3 dòng/chỗ, chỉ gọi vào App/, chỉ ASCII",
    "A2": "Chỉ include lớp dưới; dsp/nilm không HAL/RTOS; không stdio/stdlib/math",
    "A3": "Chỉ bsp/ dùng HAL; mỗi HAL callback định nghĩa đúng 1 lần",
    "A4": "Cặp .h/.c, tiền tố theo lớp; hàm public mang tên module; biến cấp file là static s_…",
    "A6": "Khối đầu file 7 trường; mỗi hàm public trong .h có chú thích",
    "A7": "dsp/nilm không có biến tĩnh (trạng thái nằm trong struct do bên gọi giữ)",
    "B1": "Không dùng int/long/short/unsigned/signed trần — dùng kiểu cố định độ rộng",
    "B2": "Không float/double, không hằng số thực",
    "C1": "Không malloc/free; đối tượng RTOS chỉ tạo tĩnh trong app_main.c",
    "C2": "Không đệ quy (kiểm từ đồ thị gọi .ci sau khi build)",
    "D2": "Mỗi ngoại vi một chủ: chỉ module được phép mới gọi bsp tương ứng",
    "D3": "Ưu tiên task chỉ ở app_tasks.h; ngắt dùng RTOS có mức ≥ 5; configASSERT trỏ về App",
    "D4": "Không chờ vô hạn (osWaitForever, portMAX_DELAY, HAL_MAX_DELAY), không HAL_Delay",
    "E1": "app_err_t có APP_MUST_CHECK; không bỏ qua kết quả HAL; (void) phải kèm lý do",
    "F3": "Chỉ bsp_flash.c dùng HAL_FLASH*",
    "F5": ".ioc khớp bảng chân CLAUDE.md; HAL timebase TIM4",
    "R0": "RULE-OK phải có lý do",
}

LAYERS = ("config", "common", "bsp", "dsp", "nilm", "devices", "services", "app")
FILE_PREFIX = {"bsp": "bsp_", "dsp": "dsp_", "nilm": "nilm_", "devices": "dev_", "services": "svc_", "app": "app_"}
ALLOWED_DEPS = {
    "config": set(),
    "common": {"config"},
    "dsp": {"common", "config"},
    "nilm": {"dsp", "common", "config"},
    "bsp": {"common", "config"},
    "devices": {"bsp", "common", "config", "third_party"},
    "services": {"dsp", "nilm", "devices", "bsp", "common", "config"},
    "app": {"services", "bsp", "common", "config"},
}
HAL_LAYERS = {"bsp"}
RTOS_LAYERS = {"services", "app"}
HAL_HEADER_RE = re.compile(r"^(main|stm32f1xx\w*|adc|dma|gpio|i2c|iwdg|tim|usart|core_cm3|cmsis_gcc)\.h$")
RTOS_HEADER_RE = re.compile(r"^(cmsis_os2?|FreeRTOS|task|queue|semphr|timers|event_groups)\.h$")
FORBIDDEN_STD = {"stdio.h", "stdlib.h", "math.h", "float.h", "malloc.h", "alloca.h"}

FIELDS = ("Lớp", "Vào/Ra", "Gọi từ", "Dùng chung", "Lỗi", "Hằng số", "Cách thử")
ATTR_RE = re.compile(r"__attribute__\s*\(\((?:[^()]|\([^()]*\))*\)\)|\bAPP_(?:MUST_CHECK|NORETURN|UNUSED)\b")
CMSIS_NAME_RE = re.compile(r"^(HAL_\w+Callback|\w+_IRQHandler|\w+_Handler|vApplication\w+Hook)$")

VOID_HAL = {
    "HAL_GPIO_WritePin", "HAL_GPIO_TogglePin", "HAL_GPIO_Init", "HAL_GPIO_DeInit", "HAL_GPIO_EXTI_IRQHandler",
    "HAL_NVIC_SetPriority", "HAL_NVIC_EnableIRQ", "HAL_NVIC_DisableIRQ", "HAL_NVIC_SystemReset",
    "HAL_NVIC_ClearPendingIRQ", "HAL_NVIC_SetPendingIRQ", "HAL_Delay", "HAL_IncTick", "HAL_SuspendTick",
    "HAL_ResumeTick", "HAL_ADC_IRQHandler", "HAL_DMA_IRQHandler", "HAL_UART_IRQHandler", "HAL_I2C_EV_IRQHandler",
    "HAL_I2C_ER_IRQHandler", "HAL_TIM_IRQHandler", "HAL_PWR_EnableBkUpAccess", "HAL_PWR_DisableBkUpAccess",
    "HAL_FLASH_IRQHandler", "HAL_RCC_GetClockConfig",
}
# D2: tiền tố hàm bsp → file được phép gọi (ngoài lớp bsp). Hàm có tên riêng ở OWNER_ANY: ai cũng gọi được.
OWNERS = {
    "bsp_flash_": {"svc_storage.c"},
    "bsp_i2c_": {"dev_ssd1306.c"},
    "bsp_uart_pzem_": {"svc_pzem.c"},
    "bsp_uart_pc_": {"svc_comm.c", "app_main.c"},
    "bsp_adc_": {"svc_meas.c"},
    "bsp_wdg_": {"app_supervisor.c", "app_main.c"},
    "bsp_rtc_": {"svc_energy.c", "app_main.c"},
}
OWNER_ANY = {"bsp_adc_read_regs", "bsp_adc_isr_count", "bsp_adc_error_count", "bsp_uart_pc_errors", "bsp_wdg_error_count",
             "bsp_i2c_error_count", "bsp_rtc_error_count", "bsp_rtc_state_name"}

EXPECTED_PINS = {
    "PA0-WKUP": "ADCx_IN0", "PA1": "ADCx_IN1",
    "PB6": "I2C1_SCL", "PB7": "I2C1_SDA",
    "PA9": "USART1_TX", "PA10": "USART1_RX",
    "PB10": "USART3_TX", "PB11": "USART3_RX",
    "PB12": "GPXTI12", "PB13": "GPXTI13",
    "PC13-TAMPER-RTC": "GPIO_Output",
    "PA13": "SYS_JTMS-SWDIO", "PA14": "SYS_JTCK-SWCLK",
}
PIN_ALTERNATIVES = {"PA0-WKUP": {"ADCx_IN0", "ADC1_IN0"}, "PA1": {"ADCx_IN1", "ADC2_IN1"}}
ALLOWED_EXTRA_PINS = {"PD0-OSC_IN": "RCC_OSC_IN", "PD1-OSC_OUT": "RCC_OSC_OUT"}
SYSTEM_IRQS = {"NonMaskableInt_IRQn", "HardFault_IRQn", "MemoryManagement_IRQn", "BusFault_IRQn",
               "UsageFault_IRQn", "SVCall_IRQn", "DebugMonitor_IRQn", "PendSV_IRQn", "SysTick_IRQn"}
RTOS_MIN_IRQ_PRIO = 5


@dataclass(frozen=True)
class Violation:
    rule: str
    path: str
    line: int
    msg: str

    def __str__(self) -> str:
        return f"{self.rule} {self.path}:{self.line}: {self.msg}"


# ----------------------------------------------------------------------------- tiện ích phân tích C

def read_text(p: Path) -> str:
    return unicodedata.normalize("NFC", p.read_text(encoding="utf-8", errors="replace"))


def strip_code(text: str) -> str:
    """Thay chú thích, nội dung chuỗi và ký tự bằng khoảng trắng; giữ xuống dòng để số dòng không đổi."""
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == "/" and text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i))
            i = j
        elif c == "/" and text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append(re.sub(r"[^\n]", " ", text[i:j]))
            i = j
        elif c in "\"'":
            j = i + 1
            while j < n and text[j] != c and text[j] != "\n":
                j += 2 if text[j] == "\\" else 1
            closed = j < n and text[j] == c
            inner = text[i + 1:j]
            out.append(c + re.sub(r"[^\n]", " ", inner) + (c if closed else ""))
            i = j + 1 if closed else j
        else:
            out.append(c)
            i += 1
    return "".join(out)


def blank_preprocessor(code: str) -> str:
    lines = code.split("\n")
    cont = False
    for k, ln in enumerate(lines):
        if cont or ln.lstrip().startswith("#"):
            cont = ln.rstrip().endswith("\\")
            lines[k] = ""
        else:
            cont = False
    return "\n".join(lines)


def match_brace(code: str, i: int) -> int:
    depth = 0
    for j in range(i, len(code)):
        if code[j] == "{":
            depth += 1
        elif code[j] == "}":
            depth -= 1
            if depth == 0:
                return j
    return len(code) - 1


@dataclass
class Item:
    kind: str       # func | proto | var | type | other
    name: str
    line: int
    text: str
    static: bool
    const: bool
    must_check: bool
    returns_err: bool


FUNC_RE = re.compile(r"(\w+)\s*\(((?:[^()]|\([^()]*\))*)\)\s*$")


def _clean(stmt: str) -> str:
    return " ".join(ATTR_RE.sub(" ", stmt).split())


def _var_item(stmt: str, line: int) -> Item:
    s = _clean(stmt)
    left = s.split("=", 1)[0]
    left = re.sub(r"\[[^\]]*\]", " ", left).strip()
    m = re.search(r"(\w+)\s*$", left)
    name = m.group(1) if m else "?"
    decl = left[: m.start()] if m else left
    if "*" in decl:
        is_const = re.search(r"\*\s*const\s*$", decl) is not None
    else:
        is_const = "const" in decl.split()
    return Item("var", name, line, s, "static" in decl.split(), is_const, False, False)


def top_level_items(text: str) -> list[Item]:
    """Liệt kê định nghĩa/khai báo cấp file (hàm, nguyên mẫu, biến, kiểu) với số dòng bắt đầu."""
    code = blank_preprocessor(strip_code(text))
    items: list[Item] = []
    buf: list[str] = []
    start = -1
    i, n = 0, len(code)

    def line_of(idx: int) -> int:
        return code.count("\n", 0, max(idx, 0)) + 1

    while i < n:
        ch = code[i]
        if ch == "{":
            header = "".join(buf)
            j = match_brace(code, i)
            hc = _clean(header)
            m = FUNC_RE.search(hc)
            is_type = re.search(r"\b(struct|union|enum)\b", hc) is not None and "(" not in hc
            if "=" not in hc and not is_type and m and not re.search(r"\(\s*\*", hc):
                raw = ATTR_RE.sub(" ", header)
                items.append(Item("func", m.group(1), line_of(start), hc,
                                  re.search(r"\bstatic\b", raw) is not None, False,
                                  "APP_MUST_CHECK" in header, re.search(r"\bapp_err_t\b", hc[: m.start()]) is not None))
                buf, start = [], -1
            else:
                buf.append(" {} ")
            i = j + 1
            continue
        if ch == ";":
            stmt = "".join(buf)
            if stmt.strip():
                items.append(_classify_stmt(stmt, line_of(start)))
            buf, start = [], -1
        else:
            if start < 0 and not ch.isspace():
                start = i
            buf.append(ch)
        i += 1
    return items


def _classify_stmt(stmt: str, line: int) -> Item:
    s = _clean(stmt)
    words = s.split()
    if not words:
        return Item("other", "", line, s, False, False, False, False)
    if words[0] == "typedef" or (re.match(r"^(struct|union|enum)\b", s) and "{" in s and not re.search(r"}\s*\w+\s*$", s)):
        return Item("type", "", line, s, False, False, False, False)
    if "extern" in words or re.match(r"^(_Static_assert|static_assert)\s*\(", s):
        return Item("other", "", line, s, False, False, False, False)
    m = FUNC_RE.search(s)
    if m and "=" not in s and not re.search(r"\(\s*\*", s):
        return Item("proto", m.group(1), line, s, "static" in words, False, "APP_MUST_CHECK" in stmt,
                    re.search(r"\bapp_err_t\b", s[: m.start()]) is not None)
    return _var_item(stmt, line)


def line_depths(text: str) -> list[int]:
    """Độ sâu ngoặc nhọn ở đầu mỗi dòng (chỉ số 0 = dòng 1)."""
    code = blank_preprocessor(strip_code(text))
    depths, d = [], 0
    for ln in code.split("\n"):
        depths.append(d)
        d += ln.count("{") - ln.count("}")
    return depths


# ----------------------------------------------------------------------------- ngoại lệ RULE-OK

RULE_OK_RE = re.compile(r"RULE-OK\((\w+)\)(?:\s*:\s*(.*?))?\s*(?:\*/|$)")


def scan_exceptions(rel: str, lines: list[str], stripped: list[str]) -> tuple[dict, list[Violation], list[Violation]]:
    """Trả (miễn trừ {dòng: {ID}}, vi phạm R0, danh sách ngoại lệ)."""
    exempt: dict[int, set[str]] = {}
    bad: list[Violation] = []
    listed: list[Violation] = []
    for k, ln in enumerate(lines, 1):
        for m in RULE_OK_RE.finditer(ln):
            rid, reason = m.group(1), (m.group(2) or "").strip()
            if not reason:
                bad.append(Violation("R0", rel, k, f"RULE-OK({rid}) thiếu lý do"))
                continue
            listed.append(Violation(rid, rel, k, reason))
            exempt.setdefault(k, set()).add(rid)
            if not stripped[k - 1].strip():          # dòng chỉ có chú thích → áp cho dòng kế
                exempt.setdefault(k + 1, set()).add(rid)
    return exempt, bad, listed


# ----------------------------------------------------------------------------- kiểm App/

@dataclass
class SrcFile:
    path: Path
    rel: str
    layer: str
    text: str
    lines: list[str]
    stripped: list[str]


def app_files(root: Path) -> list[SrcFile]:
    app = root / "App"
    out: list[SrcFile] = []
    if not app.is_dir():
        return out
    for p in sorted(app.rglob("*")):
        if p.suffix not in (".c", ".h") or not p.is_file():
            continue
        parts = p.relative_to(app).parts
        if parts[0] not in LAYERS:
            continue
        text = read_text(p)
        out.append(SrcFile(p, p.relative_to(root).as_posix(), parts[0], text, text.split("\n"),
                           strip_code(text).split("\n")))
    return out


def header_index(root: Path) -> dict[str, str]:
    """Tên file .h → lớp (gồm third_party)."""
    idx: dict[str, str] = {}
    app = root / "App"
    if app.is_dir():
        for p in app.rglob("*.h"):
            idx[p.name] = p.relative_to(app).parts[0]
    return idx


INCLUDE_RE = re.compile(r'^\s*#\s*include\s*([<"])([^>"]+)[>"]')


def check_includes(f: SrcFile, hidx: dict[str, str]) -> list[Violation]:
    v: list[Violation] = []
    deps = ALLOWED_DEPS[f.layer]
    for k, ln in enumerate(f.lines, 1):
        m = INCLUDE_RE.match(ln)
        if not m:
            continue
        kind, name = m.group(1), Path(m.group(2)).name
        if kind == "<":
            if name in FORBIDDEN_STD:
                v.append(Violation("A2", f.rel, k, f"cấm <{name}> trong App/ (dùng fmt/không float/không malloc)"))
            continue
        if name in hidx:
            tl = hidx[name]
            if tl != f.layer and tl not in deps:
                v.append(Violation("A2", f.rel, k, f"lớp {f.layer} không được include {name} (lớp {tl})"))
        elif HAL_HEADER_RE.match(name):
            if f.layer not in HAL_LAYERS:
                v.append(Violation("A2", f.rel, k, f"chỉ bsp/ được include header HAL {name}"))
        elif RTOS_HEADER_RE.match(name):
            if f.layer not in RTOS_LAYERS:
                v.append(Violation("A2", f.rel, k, f"lớp {f.layer} không được include header RTOS {name}"))
        else:
            v.append(Violation("A2", f.rel, k, f"không rõ header {name} (không có trong App/ hay danh sách HAL/RTOS)"))
    return v


TOKEN_CHECKS = [
    ("B1", re.compile(r"\b(int|long|short|unsigned|signed)\b"), "dùng kiểu cố định độ rộng (uint32_t…) thay cho '{0}'"),
    ("B2", re.compile(r"\b(float|double)\b"), "không dùng số thực ('{0}')"),
    ("B2", re.compile(r"(?<![\w.])(\d+\.\d*(?:[eE][+-]?\d+)?[fFlL]?|\.\d+(?:[eE][+-]?\d+)?[fFlL]?|\d+[eE][+-]?\d+[fFlL]?)(?![\w.])"),
     "không dùng hằng số thực ({0})"),
    ("C1", re.compile(r"\b(malloc|calloc|realloc|free|pvPortMalloc|vPortFree)\s*\("), "không cấp phát động ({0})"),
    ("C1", re.compile(r"\b(xTaskCreate\w*|xQueueCreate\w*|xSemaphoreCreate\w*|xEventGroupCreate\w*|xTimerCreate\w*)\s*\("),
     "tạo đối tượng RTOS bằng CMSIS tĩnh trong app_main.c ({0})"),
    ("D4", re.compile(r"\b(osWaitForever|portMAX_DELAY|HAL_MAX_DELAY)\b"), "không chờ vô hạn ({0}); đặt thời hạn"),
    ("D4", re.compile(r"\b(HAL_Delay|vTaskDelay)\s*\("), "không dùng {0}; dùng osDelayUntil/osDelay"),
]
RTOS_NEW_RE = re.compile(r"\bos(Thread|MessageQueue|Mutex|Semaphore|EventFlags|Timer|MemoryPool)New\s*\(")
HAL_TOKEN_RE = re.compile(r"\b(__HAL_\w+|HAL_\w+|LL_\w+)")
FLASH_HAL_RE = re.compile(r"\bHAL_FLASH\w*")
VOID_CAST_CALL_RE = re.compile(r"\(\s*void\s*\)\s*[\w.\->\[\]]+\s*\(")
HAL_STMT_RE = re.compile(r"^\s*(HAL_\w+)\s*\(")
BSP_CALL_RE = re.compile(r"\b(bsp_\w+)\s*\(")


def check_file(f: SrcFile) -> list[Violation]:
    v: list[Violation] = []
    name = f.path.name
    is_h = f.path.suffix == ".h"
    for k, s in enumerate(f.stripped, 1):
        code = s.strip()
        if not code or code.startswith("#") and not re.search(r"\b(HAL_MAX_DELAY|osWaitForever)\b", code):
            if code.startswith("#"):
                continue
        for rid, rx, msg in TOKEN_CHECKS:
            for m in rx.finditer(s):
                v.append(Violation(rid, f.rel, k, msg.format(m.group(1))))
        if RTOS_NEW_RE.search(s) and not f.rel.endswith("App/app/app_main.c"):
            v.append(Violation("C1", f.rel, k, "chỉ app_main.c được tạo đối tượng RTOS"))
        if "osPriority" in s and not f.rel.endswith("App/config/app_tasks.h"):
            v.append(Violation("D3", f.rel, k, "ưu tiên task chỉ khai báo trong config/app_tasks.h"))
        if f.layer != "bsp":
            m = HAL_TOKEN_RE.search(s)
            if m:
                v.append(Violation("A3", f.rel, k, f"chỉ bsp/ được dùng HAL ({m.group(1)})"))
        if FLASH_HAL_RE.search(s) and not f.rel.endswith("App/bsp/bsp_flash.c"):
            v.append(Violation("F3", f.rel, k, "chỉ bsp_flash.c được dùng HAL_FLASH*"))
        if VOID_CAST_CALL_RE.search(s) and "/*" not in f.lines[k - 1] and "//" not in f.lines[k - 1]:
            v.append(Violation("E1", f.rel, k, "(void) bỏ kết quả phải kèm chú thích lý do trên cùng dòng"))
        if f.layer == "bsp" and not is_h:
            m = HAL_STMT_RE.match(s)
            if m and m.group(1) not in VOID_HAL:
                prev = next((p.strip() for p in reversed(f.stripped[: k - 1]) if p.strip()), ";")
                if prev[-1:] in (";", "{", "}") or prev in ("else", "do"):
                    v.append(Violation("E1", f.rel, k, f"bỏ qua kết quả {m.group(1)}; phải kiểm tra"))
        if f.layer != "bsp" and not is_h:
            for m in BSP_CALL_RE.finditer(s):
                fn = m.group(1)
                if fn in OWNER_ANY:
                    continue
                for pref in sorted(OWNERS, key=len, reverse=True):
                    if fn.startswith(pref):
                        if name not in OWNERS[pref]:
                            v.append(Violation("D2", f.rel, k, f"{fn}: chỉ {', '.join(sorted(OWNERS[pref]))} được gọi"))
                        break
    if f.layer in ("dsp", "nilm"):
        depths = line_depths(f.text)
        for k, s in enumerate(f.stripped, 1):
            if depths[k - 1] > 0 and re.search(r"\bstatic\b(?!\s+const\b)", s):
                v.append(Violation("A7", f.rel, k, "dsp/nilm không dùng biến static cục bộ"))
    return v


def check_module(f: SrcFile, all_rel: set[str]) -> list[Violation]:
    v: list[Violation] = []
    stem = f.path.stem
    pref = FILE_PREFIX.get(f.layer)
    if pref and not stem.startswith(pref):
        v.append(Violation("A4", f.rel, 1, f"file lớp {f.layer} phải bắt đầu bằng '{pref}'"))
    if f.path.suffix == ".c" and f.rel[:-2] + ".h" not in all_rel:
        v.append(Violation("A4", f.rel, 1, f"thiếu {stem}.h đi cặp"))
    items = top_level_items(f.text)
    for it in items:
        if it.kind == "func" and not it.static and f.path.suffix == ".c":
            if not it.name.startswith(stem) and not (f.layer == "bsp" and CMSIS_NAME_RE.match(it.name)):
                v.append(Violation("A4", f.rel, it.line, f"hàm public '{it.name}' phải bắt đầu bằng '{stem}'"))
        if it.kind == "var":
            if f.layer in ("dsp", "nilm") and not it.const:
                v.append(Violation("A7", f.rel, it.line, f"dsp/nilm không có biến cấp file '{it.name}'"))
            elif not it.static and not it.const:
                v.append(Violation("A4", f.rel, it.line, f"biến cấp file '{it.name}' phải là static"))
            elif it.static and not it.const and not it.name.startswith("s_"):
                v.append(Violation("A4", f.rel, it.line, f"biến static cấp file '{it.name}' phải đặt tên s_…"))
        if f.path.suffix == ".h" and it.kind in ("proto", "func"):
            if it.returns_err and not it.must_check and not it.static:
                v.append(Violation("E1", f.rel, it.line, f"'{it.name}' trả app_err_t phải có APP_MUST_CHECK"))
            if not _has_comment_above(f.lines, it.line):
                v.append(Violation("A6", f.rel, it.line, f"hàm '{it.name}' thiếu chú thích ngay phía trên"))
    if f.path.suffix == ".h":
        v.extend(_check_header_block(f))
    return v


def _has_comment_above(lines: list[str], line: int) -> bool:
    if "/*" in lines[line - 1] or "//" in lines[line - 1]:
        return True
    for k in range(line - 2, -1, -1):
        t = lines[k].strip()
        if not t:
            continue
        return t.endswith("*/") or t.startswith("//")
    return False


def _check_header_block(f: SrcFile) -> list[Violation]:
    first = f.lines[0].strip() if f.lines else ""
    if not first.startswith(f"/* {f.path.name}"):
        return [Violation("A6", f.rel, 1, f"dòng 1 phải là '/* {f.path.name} — <mô tả>'")]
    end = next((k for k, ln in enumerate(f.lines) if "*/" in ln), len(f.lines) - 1)
    block = f.lines[: end + 1]
    miss = [fl for fl in FIELDS if not any(re.match(rf"^\s*\*?\s*{re.escape(fl)}\s*:", ln) for ln in block)]
    if miss:
        return [Violation("A6", f.rel, 1, "khối đầu file thiếu trường: " + ", ".join(miss))]
    return []


CALLBACK_DEF_RE = re.compile(r"\b(HAL_\w+Callback)\s*\(")


def check_callbacks(root: Path, files: list[SrcFile]) -> list[Violation]:
    seen: dict[str, list[str]] = {}
    v: list[Violation] = []
    srcs = [(f.rel, f.text, f.layer) for f in files if f.path.suffix == ".c"]
    core = root / "Core" / "Src"
    if core.is_dir():
        srcs += [(p.relative_to(root).as_posix(), read_text(p), "core") for p in sorted(core.glob("*.c"))]
    for rel, text, layer in srcs:
        for it in top_level_items(text):
            if it.kind == "func" and CALLBACK_DEF_RE.match(it.name + "("):
                seen.setdefault(it.name, []).append(rel)
                if layer not in ("bsp", "core"):
                    v.append(Violation("A3", rel, it.line, f"HAL callback {it.name} chỉ định nghĩa trong bsp/"))
    for name, where in seen.items():
        if len(where) > 1:
            v.append(Violation("A3", where[1], 1, f"{name} định nghĩa {len(where)} lần: {', '.join(where)}"))
    return v


# ----------------------------------------------------------------------------- A1: file CubeMX sinh ra

BLOCK_RE = re.compile(r"/\*\s*USER CODE BEGIN (.+?)\s*\*/(.*?)/\*\s*USER CODE END \1\s*\*/", re.S)


def generated_files(root: Path) -> list[Path]:
    core = root / "Core"
    if not core.is_dir():
        return []
    return sorted(p for p in core.rglob("*") if p.suffix in (".c", ".h") and p.is_file())


def parse_blocks(text: str) -> tuple[dict[str, str], str]:
    blocks: dict[str, str] = {}
    for m in BLOCK_RE.finditer(text):
        key = m.group(1)
        k2, n = key, 2
        while k2 in blocks:
            k2, n = f"{key}#{n}", n + 1
        blocks[k2] = m.group(2)
    outside = BLOCK_RE.sub(lambda m: f"/* USER CODE BEGIN {m.group(1)} *//* USER CODE END {m.group(1)} */", text)
    return blocks, hashlib.sha256(outside.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def make_baseline(root: Path) -> dict:
    base = {}
    for p in generated_files(root):
        blocks, sha = parse_blocks(p.read_text(encoding="utf-8", errors="replace"))
        base[p.relative_to(root).as_posix()] = {"outside_sha": sha, "blocks": blocks}
    return base


def write_baseline(root: Path, update: bool = False) -> Path:
    """Ghi baseline USER CODE.

    update=False: lấy nguyên trạng hiện tại (chỉ dùng ngay sau khi CubeMX sinh code lần đầu, chưa có móc).
    update=True : dùng sau khi CubeMX sinh lại — cập nhật mã băm phần ngoài USER CODE, nhưng GIỮ nội dung
                  baseline cũ của các vùng USER CODE đã có, để các móc đã sửa vẫn được kiểm (A1).
                  Vùng mới xuất hiện lấy nội dung hiện tại (CubeMX vừa sinh, chưa ai sửa).
    """
    root = Path(root)
    out = root / BASELINE_REL
    new = make_baseline(root)
    if update and out.is_file():
        old = json.loads(out.read_text(encoding="utf-8"))
        for rel, entry in new.items():
            old_blocks = old.get(rel, {}).get("blocks", {})
            entry["blocks"] = {k: old_blocks.get(k, v) for k, v in entry["blocks"].items()}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(new, ensure_ascii=True, indent=1, sort_keys=True), encoding="utf-8")
    return out


def check_generated(root: Path, hidx: dict[str, str]) -> list[Violation]:
    gens = generated_files(root)
    if not gens:
        return []
    bpath = root / BASELINE_REL
    if not bpath.is_file():
        return [Violation("A1", BASELINE_REL, 0, "chưa có baseline USER CODE (chạy check_rules.py --baseline ngay sau khi CubeMX sinh code)")]
    base = json.loads(bpath.read_text(encoding="utf-8"))
    v: list[Violation] = []
    for p in gens:
        rel = p.relative_to(root).as_posix()
        text = p.read_text(encoding="utf-8", errors="replace")
        blocks, sha = parse_blocks(text)
        b = base.get(rel)
        if b is None:
            v.append(Violation("A1", rel, 0, "file sinh mới chưa có trong baseline (chạy --baseline sau khi sinh code)"))
            continue
        if sha != b["outside_sha"]:
            v.append(Violation("A1", rel, 0, "có sửa ngoài vùng USER CODE (CubeMX sẽ xóa khi sinh lại)"))
        for key, inner in blocks.items():
            if inner == b["blocks"].get(key, ""):
                continue
            line0 = text[: text.find(f"USER CODE BEGIN {key.split('#')[0]}")].count("\n") + 1
            v.extend(_check_block(rel, line0, key, inner, b["blocks"].get(key, ""), hidx))
    return v


def _check_block(rel: str, line0: int, key: str, inner: str, base_inner: str, hidx: dict[str, str]) -> list[Violation]:
    v: list[Violation] = []
    base_lines = {ln.strip() for ln in base_inner.split("\n") if ln.strip()}
    new = [ln for ln in inner.split("\n") if ln.strip() and ln.strip() not in base_lines]
    if any(ord(ch) > 127 for ch in inner):
        v.append(Violation("A1", rel, line0, f"USER CODE {key}: chỉ dùng ký tự ASCII trong file CubeMX"))
    code = [ln for ln in new if strip_code(ln).strip()]
    if len(code) > 3:
        v.append(Violation("A1", rel, line0, f"USER CODE {key}: {len(code)} dòng (tối đa 3); chuyển code vào App/"))
    for ln in code:
        s = strip_code(ln).strip()
        m = re.match(r'^#\s*include\s*"(\w+\.h)"$', ln.strip())
        if m and m.group(1) in hidx:
            continue
        if re.search(r"\b(app|bsp|svc|dev)_\w+\s*\(", s):
            continue
        v.append(Violation("A1", rel, line0, f"USER CODE {key}: chỉ được include header App/ hoặc gọi hàm App/: '{s}'"))
    return v


def check_freertos_config(root: Path) -> list[Violation]:
    p = root / "Core" / "Inc" / "FreeRTOSConfig.h"
    if not p.is_file():
        return []
    for ln in p.read_text(encoding="utf-8", errors="replace").split("\n"):
        if re.match(r"^\s*#\s*define\s+configASSERT\s*\(", ln) and re.search(r"\b(app|bsp)_\w+\s*\(", ln):
            return []
    return [Violation("D3", "Core/Inc/FreeRTOSConfig.h", 0, "configASSERT phải gọi hàm App/ (app_assert_fail)")]


# ----------------------------------------------------------------------------- .ioc

def check_ioc(root: Path) -> list[Violation]:
    iocs = sorted(root.glob("*.ioc"))
    if not iocs:
        return []
    p = iocs[0]
    rel = p.name
    kv: dict[str, str] = {}
    for ln in p.read_text(encoding="utf-8", errors="replace").split("\n"):
        if "=" in ln and not ln.startswith("#"):
            k, val = ln.split("=", 1)
            kv[k.strip()] = val.strip()
    v: list[Violation] = []
    pins = {k[: -len(".Signal")]: val for k, val in kv.items()
            if k.endswith(".Signal") and re.match(r"^P[A-E]\d+", k)}
    for pin, sig in EXPECTED_PINS.items():
        ok = PIN_ALTERNATIVES.get(pin, {sig})
        if pins.get(pin) not in ok:
            v.append(Violation("F5", rel, 0, f"{pin} phải là {sig} (đang là {pins.get(pin)})"))
    for pin, sig in pins.items():
        if pin not in EXPECTED_PINS and ALLOWED_EXTRA_PINS.get(pin) != sig:
            v.append(Violation("F5", rel, 0, f"chân {pin}={sig} không có trong bảng chân CLAUDE.md"))
    if kv.get("NVIC.TimeBaseIP") != "TIM4":
        v.append(Violation("F5", rel, 0, f"HAL timebase phải là TIM4 (đang là {kv.get('NVIC.TimeBaseIP')})"))
    for k, val in kv.items():
        m = re.match(r"^NVIC\.(\w+_IRQn)$", k)
        if not m or m.group(1) in SYSTEM_IRQS:
            continue
        f = val.split("\\:")
        if f and f[0] == "true" and len(f) > 1 and f[1].isdigit() and int(f[1]) < RTOS_MIN_IRQ_PRIO:
            v.append(Violation("D3", rel, 0, f"{m.group(1)} mức {f[1]} < {RTOS_MIN_IRQ_PRIO} (ngắt gọi RTOS phải ≥ 5)"))
    return v


# ----------------------------------------------------------------------------- C2: đồ thị gọi

EDGE_RE = re.compile(r'edge:\s*\{\s*sourcename:\s*"([^"]+)"\s*targetname:\s*"([^"]+)"')


def check_callgraph(ci_files: list[Path]) -> list[Violation]:
    graph: dict[str, set[str]] = {}
    where: dict[str, str] = {}
    for p in ci_files:
        for a, b in EDGE_RE.findall(p.read_text(encoding="utf-8", errors="replace")):
            graph.setdefault(a, set()).add(b)
            where.setdefault(a, p.name)
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    on: set[str] = set()
    sccs: list[list[str]] = []
    counter = [0]

    def strong(v0: str) -> None:            # Tarjan, viết vòng lặp để Python không đệ quy sâu
        work = [(v0, iter(sorted(graph.get(v0, ()))))]
        index[v0] = low[v0] = counter[0]
        counter[0] += 1
        stack.append(v0)
        on.add(v0)
        while work:
            node, it = work[-1]
            nxt = next(it, None)
            if nxt is not None:
                if nxt not in index:
                    index[nxt] = low[nxt] = counter[0]
                    counter[0] += 1
                    stack.append(nxt)
                    on.add(nxt)
                    work.append((nxt, iter(sorted(graph.get(nxt, ())))))
                elif nxt in on:
                    low[node] = min(low[node], index[nxt])
                continue
            work.pop()
            if work:
                low[work[-1][0]] = min(low[work[-1][0]], low[node])
            if low[node] == index[node]:
                comp = []
                while True:
                    w = stack.pop()
                    on.discard(w)
                    comp.append(w)
                    if w == node:
                        break
                sccs.append(comp)

    for node in sorted(graph):
        if node not in index:
            strong(node)
    v = []
    for comp in sccs:
        if len(comp) > 1 or comp[0] in graph.get(comp[0], ()):
            names = sorted(comp)
            v.append(Violation("C2", where.get(names[0], "?"), 0, "đệ quy: " + " -> ".join(names + [names[0]])))
    return v


# ----------------------------------------------------------------------------- tổng hợp

def _all(root: Path) -> tuple[list[Violation], list[Violation]]:
    files = app_files(root)
    hidx = header_index(root)
    rels = {f.rel for f in files}
    raw: list[Violation] = []
    exempt: dict[tuple[str, int], set[str]] = {}
    listed: list[Violation] = []
    for f in files:
        ex, bad, lst = scan_exceptions(f.rel, f.lines, f.stripped)
        for ln, ids in ex.items():
            exempt.setdefault((f.rel, ln), set()).update(ids)
        raw += bad
        listed += lst
        raw += check_includes(f, hidx)
        raw += check_file(f)
        raw += check_module(f, rels)
    raw += check_callbacks(root, files)
    raw += check_generated(root, hidx)
    raw += check_freertos_config(root)
    raw += check_ioc(root)
    out = [x for x in raw if x.rule not in exempt.get((x.path, x.line), set())]
    uniq = sorted(set(out), key=lambda x: (x.path, x.line, x.rule, x.msg))
    return uniq, listed


def check_tree(root: Path) -> list[Violation]:
    return _all(Path(root))[0]


def collect_exceptions(root: Path) -> list[Violation]:
    return _all(Path(root))[1]


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Kiểm quy tắc firmware NILM (docs/04).")
    ap.add_argument("--root", type=Path, default=ROOT_DEFAULT, help="thư mục firmware/NILM_FW")
    ap.add_argument("--list", action="store_true", help="in các quy tắc máy kiểm")
    ap.add_argument("--baseline", action="store_true", help="ghi baseline USER CODE từ Core/ hiện tại (lần đầu)")
    ap.add_argument("--update-baseline", action="store_true",
                    help="sau khi CubeMX sinh lại: cập nhật phần ngoài USER CODE, giữ baseline các vùng đã có")
    ap.add_argument("--callgraph", type=Path, metavar="BUILD_DIR", help="kiểm đệ quy từ các file .ci của App/")
    a = ap.parse_args(argv)
    if a.list:
        for k, t in RULES.items():
            print(f"{k}  {t}")
        return 0
    if a.baseline or a.update_baseline:
        print(f"Đã ghi {write_baseline(a.root, update=a.update_baseline)}")
        return 0
    if a.callgraph:
        cis = [p for p in sorted(a.callgraph.rglob("*.ci")) if "/App/" in p.as_posix()]
        if not cis:
            print(f"C2 {a.callgraph}:0: không thấy file .ci của App/ — App/app.cmake phải có cờ -fcallgraph-info=su")
            return 1
        vs = check_callgraph(cis)
        for x in vs:
            print(x)
        print(f"check_rules C2: {len(cis)} file .ci, {len(vs)} vi phạm")
        return 1 if vs else 0
    vs, listed = _all(a.root)
    for x in vs:
        print(x)
    print(f"check_rules: {len(vs)} vi phạm, {len(listed)} ngoại lệ RULE-OK")
    return 1 if vs else 0


if __name__ == "__main__":
    sys.exit(main())
