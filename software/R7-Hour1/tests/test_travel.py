"""Cumulative yaw, lift, and spindle travel limits under many small jogs.

Uses a fake clock so jog completion and the arm lease stay deterministic.
No hardware.
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from simulator import Simulator

YAW_LIMIT = 4096
SPIN_LIMIT = 4096
LIFT_MIN_US = 1200
LIFT_MAX_US = 1800

# Well under the per-command caps (±64 steps, ±15 us).
SMALL_STEP = 3
SMALL_LIFT_US = 5

_STEP_INTERVAL_S = 0.006
_LIFT_INTERVAL_S = 0.012


class FakeClock:
    def __init__(self, start: float = 100.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, dt: float) -> float:
        self.now += dt
        return self.now


class TestTravelLimits(unittest.TestCase):
    def setUp(self) -> None:
        self.clock = FakeClock()
        self.sim = Simulator(clock=self.clock)

    def _next(self, op: str, **kwargs):
        s = self.sim.state()
        payload = {"op": op, "boot": s["boot"], "seq": s["seq"] + 1}
        payload.update(kwargs)
        return self.sim.command(payload)

    def _complete(self, axis: int, delta: int):
        step_dt = _LIFT_INTERVAL_S if axis == 1 else _STEP_INTERVAL_S
        self.clock.advance(abs(delta) * step_dt)
        return self._next("pulse")

    def _creep(self, axis: int, delta: int, count: int, key: str) -> int:
        """Apply count identical jogs and return the axis position."""
        expected = self.sim.state()[key]
        seen = None
        for _ in range(count):
            self._next("jog", axis=axis, delta=delta)
            seen = self._complete(axis, delta)
            expected += delta
            self.assertEqual(seen[key], expected)
            self.assertIs(seen["busy"], False)
            self.assertIs(seen["fault"], False)
        assert seen is not None
        return seen[key]

    def _reject_cross(self, axis: int, delta: int, key: str, boundary: int) -> None:
        before = self.sim.state()
        self.assertEqual(before[key], boundary)
        seq = before["seq"]
        with self.assertRaises(ValueError):
            self._next("jog", axis=axis, delta=delta)
        after = self.sim.state()
        self.assertEqual(after[key], boundary)
        self.assertEqual(after["seq"], seq)
        self.assertIs(after["armed"], True)
        self.assertIs(after["fault"], False)
        self.assertIs(after["busy"], False)

    def test_yaw_small_jogs_stop_at_both_limits(self) -> None:
        self._next("arm")
        self.assertEqual(self.sim.state()["liftUs"], 1500)

        steps, remainder = divmod(YAW_LIMIT, SMALL_STEP)
        self._creep(0, SMALL_STEP, steps, "yawSteps")
        if remainder:
            self._creep(0, remainder, 1, "yawSteps")
        self.assertEqual(self.sim.state()["yawSteps"], YAW_LIMIT)
        self._reject_cross(0, 1, "yawSteps", YAW_LIMIT)
        self._reject_cross(0, SMALL_STEP, "yawSteps", YAW_LIMIT)

        # Reverse across the full span and stop on the negative boundary.
        span_steps, span_rem = divmod(YAW_LIMIT * 2, SMALL_STEP)
        self._creep(0, -SMALL_STEP, span_steps, "yawSteps")
        if span_rem:
            self._creep(0, -span_rem, 1, "yawSteps")
        self.assertEqual(self.sim.state()["yawSteps"], -YAW_LIMIT)
        self._reject_cross(0, -1, "yawSteps", -YAW_LIMIT)

        # A jog back inside the range is still accepted.
        self._next("jog", axis=0, delta=1)
        held = self._complete(0, 1)
        self.assertEqual(held["yawSteps"], -YAW_LIMIT + 1)

    def test_lift_small_jogs_stop_at_both_limits(self) -> None:
        self._next("arm")
        start = self.sim.state()["liftUs"]
        self.assertEqual(start, 1500)

        up_steps, up_rem = divmod(LIFT_MAX_US - start, SMALL_LIFT_US)
        self._creep(1, SMALL_LIFT_US, up_steps, "liftUs")
        if up_rem:
            self._creep(1, up_rem, 1, "liftUs")
        self.assertEqual(self.sim.state()["liftUs"], LIFT_MAX_US)
        self._reject_cross(1, 1, "liftUs", LIFT_MAX_US)
        self._reject_cross(1, SMALL_LIFT_US, "liftUs", LIFT_MAX_US)

        down_steps, down_rem = divmod(LIFT_MAX_US - LIFT_MIN_US, SMALL_LIFT_US)
        self._creep(1, -SMALL_LIFT_US, down_steps, "liftUs")
        if down_rem:
            self._creep(1, -down_rem, 1, "liftUs")
        self.assertEqual(self.sim.state()["liftUs"], LIFT_MIN_US)
        self._reject_cross(1, -1, "liftUs", LIFT_MIN_US)

        self._next("jog", axis=1, delta=1)
        held = self._complete(1, 1)
        self.assertEqual(held["liftUs"], LIFT_MIN_US + 1)

    def test_spin_small_jogs_stop_at_both_limits(self) -> None:
        self._next("arm")
        seated = self._next("switch", bit=2)
        seated = self._next("switch", bit=3)
        self.assertEqual(seated["switches"] & 0b1100, 0b1100)

        steps, remainder = divmod(SPIN_LIMIT, SMALL_STEP)
        self._creep(2, -SMALL_STEP, steps, "spinSteps")
        if remainder:
            self._creep(2, -remainder, 1, "spinSteps")
        self.assertEqual(self.sim.state()["spinSteps"], -SPIN_LIMIT)
        self._reject_cross(2, -1, "spinSteps", -SPIN_LIMIT)
        self._reject_cross(2, -SMALL_STEP, "spinSteps", -SPIN_LIMIT)

        span_steps, span_rem = divmod(SPIN_LIMIT * 2, SMALL_STEP)
        self._creep(2, SMALL_STEP, span_steps, "spinSteps")
        if span_rem:
            self._creep(2, span_rem, 1, "spinSteps")
        self.assertEqual(self.sim.state()["spinSteps"], SPIN_LIMIT)
        self._reject_cross(2, 1, "spinSteps", SPIN_LIMIT)

        self._next("jog", axis=2, delta=-1)
        held = self._complete(2, -1)
        self.assertEqual(held["spinSteps"], SPIN_LIMIT - 1)


if __name__ == "__main__":
    unittest.main()
