import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from simulator import Simulator


class FakeClock:
    def __init__(self, start: float = 100.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, dt: float) -> float:
        self.now += dt
        return self.now


class TestSimulator(unittest.TestCase):
    def setUp(self) -> None:
        self.clock = FakeClock()
        self.sim = Simulator(clock=self.clock)

    def _next(self, op: str, **kwargs):
        s = self.sim.state()
        payload = {"op": op, "boot": s["boot"], "seq": s["seq"] + 1}
        payload.update(kwargs)
        return self.sim.command(payload)

    def test_initial_state_and_uptime(self) -> None:
        s = self.sim.state()
        expected_keys = {
            "mode",
            "online",
            "bench",
            "ready",
            "armed",
            "busy",
            "fault",
            "boot",
            "seq",
            "state",
            "yawSteps",
            "liftUs",
            "spinSteps",
            "raw",
            "switches",
            "homed",
            "uptime", "worn", "donor", "wide", "places", "stage", "grip", "fall", "lid", "turns", "tool", "automatic", "screws", "shift",
        }
        self.assertEqual(set(s.keys()), expected_keys)
        self.assertEqual(s["mode"], "sim")
        self.assertIs(s["online"], True)
        self.assertIs(s["bench"], True)
        self.assertIs(s["ready"], True)
        self.assertIs(s["armed"], False)
        self.assertIs(s["busy"], False)
        self.assertIs(s["fault"], False)
        self.assertIsInstance(s["boot"], int)
        self.assertEqual(s["seq"], 0)
        self.assertEqual(s["state"], "disarmed")
        self.assertEqual(s["yawSteps"], 0)
        self.assertEqual(s["liftUs"], 1500)
        self.assertEqual(s["spinSteps"], 0)
        self.assertEqual(s["raw"], 0)
        self.assertEqual(s["switches"], 0)
        self.assertIs(s["homed"], False)
        self.assertEqual(s["uptime"], 0)

        self.clock.advance(0.25)
        self.assertEqual(self.sim.state()["uptime"], 250)

    def test_reject_stale_boot_seq_and_invalid_payloads(self) -> None:
        s = self.sim.state()
        boot = s["boot"]

        for bad in (
            "not a dict",
            {},
            {"op": "unknown", "boot": boot, "seq": 1},
            {"op": "arm", "boot": boot + 1, "seq": 1},
            {"op": "arm", "boot": boot, "seq": 0},
            {"op": "arm", "boot": boot, "seq": 2},
            {"op": "arm", "boot": True, "seq": 1},
            {"op": "arm", "boot": boot, "seq": True},
        ):
            with self.assertRaises(ValueError):
                self.sim.command(bad)  # type: ignore[arg-type]

        # Failed commands do not mutate seq.
        self.assertEqual(self.sim.state()["seq"], 0)

        # Arm succeeds with valid boot/seq.
        armed = self._next("arm")
        self.assertIs(armed["armed"], True)
        self.assertEqual(armed["seq"], 1)

        # Replaying seq=1 is rejected.
        with self.assertRaises(ValueError):
            self.sim.command({"op": "pulse", "boot": boot, "seq": 1})

    def test_stop_bypasses_boot_seq_latches_fault_and_reset_recovers(self) -> None:
        self._next("arm")
        self._next("jog", axis=1, delta=10)

        # Stop works even with stale boot/seq or omitted boot/seq.
        stopped = self.sim.command({"op": "stop", "boot": 9999, "seq": 9999})
        self.assertIs(stopped["fault"], True)
        self.assertIs(stopped["armed"], False)
        self.assertIs(stopped["busy"], False)
        self.assertEqual(stopped["state"], "stopped")

        for op, extra in (
            ("arm", {}),
            ("home", {}),
            ("pulse", {}),
            ("jog", {"axis": 0, "delta": 5}),
        ):
            with self.assertRaises(ValueError):
                self._next(op, **extra)

        old_boot = stopped["boot"]
        self.clock.advance(1.0)
        reset_state = self._next("reset")
        self.assertGreater(reset_state["boot"], old_boot)
        self.assertEqual(reset_state["seq"], 0)
        self.assertIs(reset_state["fault"], False)
        self.assertIs(reset_state["armed"], False)
        self.assertIs(reset_state["busy"], False)
        self.assertEqual(reset_state["state"], "disarmed")
        self.assertEqual(reset_state["yawSteps"], 0)
        self.assertEqual(reset_state["liftUs"], 1500)
        self.assertEqual(reset_state["spinSteps"], 0)
        self.assertEqual(reset_state["raw"], 0)
        self.assertEqual(reset_state["switches"], 0)
        self.assertIs(reset_state["homed"], False)
        self.assertEqual(reset_state["uptime"], 0)

        # Old boot rejected after reset.
        with self.assertRaises(ValueError):
            self.sim.command({"op": "arm", "boot": old_boot, "seq": 1})

    def test_heartbeat_pulse_required_while_armed(self) -> None:
        self._next("arm")

        # Keep alive across multiple 1.0s intervals with pulse.
        self.clock.advance(1.0)
        s = self._next("pulse")
        self.assertIs(s["armed"], True)
        self.assertIs(s["fault"], False)

        self.clock.advance(1.5)
        s = self.sim.state()
        self.assertIs(s["armed"], True)
        self.assertIs(s["fault"], False)

        self._next("pulse")
        self.clock.advance(1.51)
        expired = self.sim.state()
        self.assertIs(expired["fault"], True)
        self.assertIs(expired["armed"], False)
        self.assertEqual(expired["state"], "lease lost")

        with self.assertRaises(ValueError):
            self._next("pulse")

    def test_nonblocking_timed_jog_and_overlapping_rejection(self) -> None:
        self._next("arm")

        s0 = self._next("jog", axis=0, delta=20)
        self.assertIs(s0["busy"], True)
        self.assertEqual(s0["state"], "moving")
        self.assertEqual(s0["yawSteps"], 0)

        # Overlapping motion command while busy must fail.
        with self.assertRaises(ValueError):
            self._next("jog", axis=0, delta=1)
        with self.assertRaises(ValueError):
            self._next("home")

        # Heartbeat pulse is allowed while busy.
        self.clock.advance(0.06)  # 10 steps * 6ms
        mid = self._next("pulse")
        self.assertIs(mid["busy"], True)
        self.assertEqual(mid["yawSteps"], 10)

        # Complete remaining 10 steps (60ms).
        self.clock.advance(0.06)
        done = self.sim.state()
        self.assertIs(done["busy"], False)
        self.assertEqual(done["yawSteps"], 20)
        self.assertEqual(done["state"], "holding")

    def test_jog_delta_and_position_limits(self) -> None:
        self._next("arm")

        # Invalid axis / zero or oversized deltas.
        for bad in (
            {"axis": 3, "delta": 1},
            {"axis": True, "delta": 1},
            {"axis": 0, "delta": 0},
            {"axis": 0, "delta": 65},
            {"axis": 0, "delta": -65},
            {"axis": 1, "delta": 16},
            {"axis": 1, "delta": -16},
            {"axis": 2, "delta": 65},
        ):
            with self.assertRaises(ValueError):
                self._next("jog", **bad)

        # Push lift to 1800 in 15us steps (20 steps of +15us = +300us).
        for _ in range(20):
            self._next("jog", axis=1, delta=15)
            self.clock.advance(0.2)
            self._next("pulse")
        self.assertEqual(self.sim.state()["liftUs"], 1800)

        # Exceeding 1800 fails.
        with self.assertRaises(ValueError):
            self._next("jog", axis=1, delta=1)

        # Return lift to 1200 (40 steps of -15us = -600us) and verify lower bound.
        for _ in range(40):
            self._next("jog", axis=1, delta=-15)
            self.clock.advance(0.2)
            self._next("pulse")
        self.assertEqual(self.sim.state()["liftUs"], 1200)
        with self.assertRaises(ValueError):
            self._next("jog", axis=1, delta=-1)

        # Return to 1500 clearance and verify yaw ±4096 limit.
        for _ in range(20):
            self._next("jog", axis=1, delta=15)
            self.clock.advance(0.2)
            self._next("pulse")
        self.assertEqual(self.sim.state()["liftUs"], 1500)

        for _ in range(64):  # 64 * 64 = 4096
            self._next("jog", axis=0, delta=64)
            self.clock.advance(0.4)
            self._next("pulse")
        self.assertEqual(self.sim.state()["yawSteps"], 4096)
        with self.assertRaises(ValueError):
            self._next("jog", axis=0, delta=1)

    def test_yaw_clearance_interlock(self) -> None:
        self._next("arm")

        # Move lift off 1500us clearance.
        self._next("jog", axis=1, delta=10)
        self.clock.advance(0.15)
        self.assertEqual(self.sim.state()["liftUs"], 1510)

        # Yaw must be rejected when liftUs != 1500.
        with self.assertRaises(ValueError):
            self._next("jog", axis=0, delta=10)

        # Return lift to 1500us.
        self._next("jog", axis=1, delta=-10)
        self.clock.advance(0.15)
        self.assertEqual(self.sim.state()["liftUs"], 1500)

        # Yaw succeeds again.
        self._next("jog", axis=0, delta=10)
        self.clock.advance(0.10)
        self.assertEqual(self.sim.state()["yawSteps"], 10)

    def test_switches_spindle_interlock_and_lost_tool_fault(self) -> None:

        # Toggle home bits 0 and 1, verify bitmask.
        s = self._next("switch", bit=0)
        self.assertEqual(s["switches"], 0b0001)
        self.assertEqual(s["raw"], 0b0001)
        s = self._next("switch", bit=1)
        self.assertEqual(s["switches"], 0b0011)
        s = self._next("switch", bit=0)
        self.assertEqual(s["switches"], 0b0010)
        s = self._next("switch", bit=1)
        self.assertEqual(s["switches"], 0)

        self._next("arm")
        # Spindle rejected with neither bit, only bit 2, or only bit 3.
        with self.assertRaises(ValueError):
            self._next("jog", axis=2, delta=10)

        self._next("switch", bit=2)  # seat only
        with self.assertRaises(ValueError):
            self._next("jog", axis=2, delta=10)

        self._next("switch", bit=2)  # clear seat
        self._next("switch", bit=3)  # ID only
        with self.assertRaises(ValueError):
            self._next("jog", axis=2, delta=10)

        # Set seat + ID (bits 2 and 3).
        s = self._next("switch", bit=2)
        self.assertEqual(s["switches"], 0b1100)

        # Spindle jog succeeds and runs nonblocking.
        spin = self._next("jog", axis=2, delta=40)
        self.assertIs(spin["busy"], True)
        self.clock.advance(0.06)  # 10 steps
        mid = self.sim.state()
        self.assertEqual(mid["spinSteps"], 10)

        # Losing seat (or ID) mid-spin trips fault immediately.
        lost = self._next("switch", bit=2)
        self.assertIs(lost["fault"], True)
        self.assertIs(lost["armed"], False)
        self.assertIs(lost["busy"], False)
        self.assertEqual(lost["state"], "tool lost")
        self.assertEqual(lost["spinSteps"], 10)

    def test_spindle_limit_4096(self) -> None:
        self._next("arm")
        self._next("switch", bit=2)
        self._next("switch", bit=3)
        for _ in range(64):
            self._next("jog", axis=2, delta=-64)
            self.clock.advance(0.4)
            self._next("pulse")
        self.assertEqual(self.sim.state()["spinSteps"], -4096)
        with self.assertRaises(ValueError):
            self._next("jog", axis=2, delta=-1)

    def test_simulated_staged_homing(self) -> None:
        self._next("arm")

        # Move yaw to 30, then lift off clearance to 1515.
        self._next("jog", axis=0, delta=30)
        self.clock.advance(0.25)
        self._next("jog", axis=1, delta=15)
        self.clock.advance(0.25)
        self._next("pulse")

        pre = self.sim.state()
        self.assertEqual(pre["yawSteps"], 30)
        self.assertEqual(pre["liftUs"], 1515)
        self.assertIs(pre["homed"], False)

        # Start staged homing.
        h0 = self._next("home")
        self.assertIs(h0["busy"], True)
        self.assertIs(h0["homed"], False)
        self.assertEqual(h0["state"], "homing lift")

        # Mid stage 1 (lift moving toward 1500, yaw still at 30).
        self.clock.advance(0.075)
        h1 = self.sim.state()
        self.assertEqual(h1["state"], "homing lift")
        self.assertLess(h1["liftUs"], 1515)
        self.assertEqual(h1["yawSteps"], 30)

        # Stage 2 (lift reached 1500 clearance, yaw moving toward 0).
        self.clock.advance(0.15)
        h2 = self.sim.state()
        self.assertEqual(h2["state"], "homing yaw")
        self.assertEqual(h2["liftUs"], 1500)
        self.assertLess(h2["yawSteps"], 30)
        self.assertGreater(h2["yawSteps"], 0)

        # Stage 3 (settle).
        self.clock.advance(0.12)
        h3 = self.sim.state()
        self.assertEqual(h3["state"], "homing settle")
        self.assertEqual(h3["yawSteps"], 0)
        self.assertEqual(h3["liftUs"], 1500)
        self.assertIs(h3["busy"], True)

        # Completion.
        self.clock.advance(0.10)
        done = self.sim.state()
        self.assertIs(done["busy"], False)
        self.assertIs(done["homed"], True)
        self.assertEqual(done["state"], "homed")
        self.assertEqual(done["yawSteps"], 0)
        self.assertEqual(done["liftUs"], 1500)


if __name__ == "__main__":
    unittest.main()
