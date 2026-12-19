"""Shipping firmware profile is disabled, safe, and pinned to Rev E.

Reads firmware/R7Controller/Profile.h only. No hardware, no LocalKeys, no secrets.
"""

from __future__ import annotations

import ast
import operator
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROFILE_H = ROOT / "firmware" / "R7Controller" / "Profile.h"

# ESP32-C3 GPIOs that are not bonded to the in-package SPI flash.
ALLOWED_GPIO = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 18, 19, 20, 21}
FLASH_GPIO = set(range(11, 18))

# ReGearArm Rev E. J9/J10 stay unused. One lift servo. USB pads are inputs only.
EXPECTED = {
    "PIN_HOME_YAW": 18,
    "PIN_HOME_LIFT": 19,
    "PIN_SEAT": 2,
    "PIN_ID": 8,
    "PIN_YAW": [0, 1, 3, 4],
    "PIN_SPIN": [5, 6, 7, 21],
    "PIN_LIFT_SERVO": 10,
    "PIN_AUX_UNUSED": 20,
    "PIN_SPARE_UNUSED": 9,
    "LIFT_START_US": 0,
    "LIFT_MIN_US": 0,
    "LIFT_MAX_US": 0,
    "YAW_LIMIT_STEPS": 0,
    "SPIN_LIMIT_STEPS": 0,
    "DRIVER_ID_BIT": -1,
    "HOME_YAW_ASSERTED_LOW": -1,
    "HOME_LIFT_ASSERTED_LOW": -1,
    "SEAT_ASSERTED_LOW": -1,
    "INPUT_DEBOUNCE_MS": 25,
    "INPUT_INCONSISTENT_MS": 150,
    "INPUT_CHATTER_WINDOW_MS": 400,
    "INPUT_CHATTER_MAX_EDGES": 16,
    "INPUT_SAMPLE_STALE_MS": 100,
    "ARM_BOOT_SETTLE_MS": 1500,
    "LEASE_TIMEOUT_MS": 1200,
    "COIL_ON_MAX_MS": 5000,
    "MANUAL_JOG_STEP_MS": 6,
    "MANUAL_JOG_LIFT_STEP_MS": 12,
    "MANUAL_JOG_TIMEOUT_MS": 950,
    "STA_POLL_INTERVAL_MS": 50,
    "CMD_WAIT_TIMEOUT_MS": 50,
    "HOME_ENABLED": False,
    "LIFT_HOME_SEEK_DIR": 0,
    "LIFT_CLEARANCE_US": 0,
    "LIFT_HOME_SEEK_BUDGET_US": 0,
    "LIFT_HOME_RELEASE_BUDGET_US": 0,
    "LIFT_HOME_REAPPROACH_BUDGET_US": 0,
    "LIFT_HOME_STEP_MS": 0,
    "LIFT_HOME_SLOW_STEP_MS": 0,
    "LIFT_HOME_STAGE_TIMEOUT_MS": 0,
    "YAW_HOME_SEEK_DIR": 0,
    "YAW_HOME_SEEK_BUDGET_STEPS": 0,
    "YAW_HOME_RELEASE_BUDGET_STEPS": 0,
    "YAW_HOME_REAPPROACH_BUDGET_STEPS": 0,
    "YAW_HOME_STEP_MS": 0,
    "YAW_HOME_SLOW_STEP_MS": 0,
    "YAW_HOME_STAGE_TIMEOUT_MS": 0,
    "HOME_TOTAL_TIMEOUT_MS": 0,
}

ASSIGN_RE = re.compile(
    r"constexpr\s+(?:bool|int|uint8_t|uint32_t)\s+"
    r"([A-Za-z_]\w*)\s*(?:\[\s*\d+\s*\])?\s*=\s*(.*?);",
    re.S,
)

_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
}
_CMPS = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}


def strip_line_comments(text: str) -> str:
    return re.sub(r"//.*?$", "", text, flags=re.M)


def parse_literal(raw: str):
    compact = re.sub(r"\s+", " ", raw.strip())
    if compact in ("true", "false"):
        return compact == "true"
    if re.fullmatch(r"-?\d+", compact):
        return int(compact)
    if compact.startswith("{") and compact.endswith("}"):
        body = compact[1:-1].strip()
        if body == "":
            return []
        parts = [part.strip() for part in body.split(",")]
        if all(re.fullmatch(r"-?\d+", part) for part in parts):
            return [int(part) for part in parts]
    return raw.strip()


def parse_profile(text: str) -> dict:
    values = {}
    for match in ASSIGN_RE.finditer(strip_line_comments(text)):
        name = match.group(1)
        if name in values:
            raise AssertionError(f"duplicate constexpr {name}")
        values[name] = parse_literal(match.group(2))
    return values


def _eval_node(node: ast.AST, env: dict, stack: set[str]):
    if isinstance(node, ast.Expression):
        return _eval_node(node.body, env, stack)
    if isinstance(node, ast.Constant) and isinstance(node.value, (bool, int)):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in stack:
            raise ValueError(f"cyclic profile expression: {node.id}")
        if node.id not in env:
            raise KeyError(node.id)
        value = env[node.id]
        if isinstance(value, str):
            stack.add(node.id)
            try:
                return eval_cxx_bool(value, env, stack)
            finally:
                stack.discard(node.id)
        return value
    if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.And):
        return all(_eval_node(item, env, stack) for item in node.values)
    if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or):
        return any(_eval_node(item, env, stack) for item in node.values)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_eval_node(node.operand, env, stack)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return not _eval_node(node.operand, env, stack)
    if isinstance(node, ast.BinOp) and type(node.op) in _BINOPS:
        left = _eval_node(node.left, env, stack)
        right = _eval_node(node.right, env, stack)
        return _BINOPS[type(node.op)](left, right)
    if isinstance(node, ast.Compare) and len(node.ops) == len(node.comparators):
        left = _eval_node(node.left, env, stack)
        for op, comparator in zip(node.ops, node.comparators):
            if type(op) not in _CMPS:
                raise ValueError(f"unsupported compare: {type(op).__name__}")
            right = _eval_node(comparator, env, stack)
            if not _CMPS[type(op)](left, right):
                return False
            left = right
        return True
    raise ValueError(f"unsupported profile expression: {type(node).__name__}")


def eval_cxx_bool(expr: str, env: dict, stack: set[str] | None = None) -> bool:
    """Evaluate a Profile.h boolean constexpr. Rejects calls and other code."""
    python_expr = re.sub(r"\s+", " ", expr).strip()
    python_expr = python_expr.replace("&&", " and ").replace("||", " or ")
    python_expr = re.sub(r"\btrue\b", "True", python_expr)
    python_expr = re.sub(r"\bfalse\b", "False", python_expr)
    tree = ast.parse(python_expr, mode="eval")
    result = _eval_node(tree, env, set() if stack is None else stack)
    if not isinstance(result, bool):
        raise ValueError(f"profile gate did not yield a bool: {result!r}")
    return result


class TestShippingProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = PROFILE_H.read_text(encoding="utf-8")
        cls.values = parse_profile(cls.text)

    def test_public_header_only(self) -> None:
        self.assertEqual(PROFILE_H.name, "Profile.h")
        self.assertTrue(PROFILE_H.is_file())
        code = strip_line_comments(self.text)
        includes = re.findall(r'#include\s*[<"]([^>"]+)[>"]', code)
        self.assertEqual(includes, ["stdint.h"])
        defines = re.findall(r"^\s*#define\s+(\w+)\s+(\S+)\s*$", code, re.M)
        self.assertEqual(defines, [("R7_BENCH", "0")])
        self.assertIn("#ifndef R7_BENCH", code)
        for forbidden in ("R7_PASSWORD", "R7_TOKEN", "LocalKeys", "WiFi.h", "Serial."):
            self.assertNotIn(forbidden, code)
        self.assertNotIn('"', self.text)
        self.assertNotIn("'", self.text)

    def test_shipping_literals(self) -> None:
        literals = {key: value for key, value in self.values.items() if not isinstance(value, str)}
        self.assertEqual(literals, EXPECTED)

    def test_actuation_disabled(self) -> None:
        for name in (
            "LIFT_START_US",
            "LIFT_MIN_US",
            "LIFT_MAX_US",
            "YAW_LIMIT_STEPS",
            "SPIN_LIMIT_STEPS",
            "LIFT_CLEARANCE_US",
            "LIFT_HOME_SEEK_BUDGET_US",
            "LIFT_HOME_RELEASE_BUDGET_US",
            "LIFT_HOME_REAPPROACH_BUDGET_US",
            "YAW_HOME_SEEK_BUDGET_STEPS",
            "YAW_HOME_RELEASE_BUDGET_STEPS",
            "YAW_HOME_REAPPROACH_BUDGET_STEPS",
            "HOME_TOTAL_TIMEOUT_MS",
        ):
            self.assertEqual(self.values[name], 0, name)
        for name in (
            "DRIVER_ID_BIT",
            "HOME_YAW_ASSERTED_LOW",
            "HOME_LIFT_ASSERTED_LOW",
            "SEAT_ASSERTED_LOW",
        ):
            self.assertEqual(self.values[name], -1, name)
        self.assertIs(self.values["HOME_ENABLED"], False)
        self.assertEqual(self.values["LIFT_HOME_SEEK_DIR"], 0)
        self.assertEqual(self.values["YAW_HOME_SEEK_DIR"], 0)
        self.assertGreater(self.values["LEASE_TIMEOUT_MS"], 0)
        self.assertLessEqual(self.values["MANUAL_JOG_TIMEOUT_MS"], self.values["LEASE_TIMEOUT_MS"])
        self.assertGreater(self.values["COIL_ON_MAX_MS"], 0)
        self.assertLessEqual(self.values["COIL_ON_MAX_MS"], 10000)
        self.assertGreater(self.values["ARM_BOOT_SETTLE_MS"], 0)

    def test_calibration_gates_closed(self) -> None:
        for name in ("calibrated", "homingCalibrated"):
            self.assertIsInstance(self.values[name], str, name)
            self.assertNotIn("true", self.values[name])
            self.assertIs(eval_cxx_bool(self.values[name], self.values), False)

    def test_rev_e_pins_are_safe(self) -> None:
        yaw = self.values["PIN_YAW"]
        spin = self.values["PIN_SPIN"]
        self.assertEqual(yaw, [0, 1, 3, 4])
        self.assertEqual(spin, [5, 6, 7, 21])
        self.assertEqual(self.values["PIN_LIFT_SERVO"], 10)
        inputs = [
            self.values["PIN_HOME_YAW"],
            self.values["PIN_HOME_LIFT"],
            self.values["PIN_SEAT"],
            self.values["PIN_ID"],
        ]
        unused = [self.values["PIN_AUX_UNUSED"], self.values["PIN_SPARE_UNUSED"]]
        outputs = [*yaw, *spin, self.values["PIN_LIFT_SERVO"]]
        assigned = inputs + outputs + unused
        self.assertEqual(len(assigned), len(set(assigned)))
        self.assertEqual(set(assigned), ALLOWED_GPIO)
        self.assertTrue(set(assigned).isdisjoint(FLASH_GPIO))
        self.assertTrue(set(inputs).isdisjoint(outputs))
        self.assertTrue(set(unused).isdisjoint(inputs + outputs))
        # GPIO9 is the BOOT strap; GPIO18/19 are the native USB pads.
        self.assertEqual(unused, [20, 9])
        self.assertEqual(inputs[:2], [18, 19])
        self.assertNotIn(9, outputs)
        self.assertNotIn(18, outputs)
        self.assertNotIn(19, outputs)


if __name__ == "__main__":
    unittest.main()
