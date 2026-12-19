"""Offline fault drill for the R7-Hour1 simulator.

Stdlib only. No network and no hardware. A virtual clock drives three scenes:
normal arm / home / jog, lost tool during spindle spin with the fault latch,
and armed-lease timeout.

Run from anywhere:

    python examples/fault_drill.py
    python examples/fault_drill.py --scene timeout
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from simulator import Simulator


class DrillError(Exception):
    """A scene did not match the simulator contract."""


class VirtualClock:
    """Monotonic stand-in for time.monotonic. Tests advance it by hand."""

    def __init__(self, start: float = 0.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, dt: float) -> float:
        if dt < 0:
            raise DrillError("virtual clock cannot go backwards")
        self.now += dt
        return self.now


class Session:
    def __init__(self) -> None:
        self.clock = VirtualClock()
        self.sim = Simulator(clock=self.clock)

    def call(self, op: str, **fields: Any) -> dict[str, Any]:
        snap = self.sim.state()
        payload: dict[str, Any] = {"op": op, "boot": snap["boot"], "seq": snap["seq"] + 1}
        payload.update(fields)
        return self.sim.command(payload)

    def rejected(self, op: str, **fields: Any) -> str:
        try:
            self.call(op, **fields)
        except ValueError as exc:
            return str(exc)
        raise DrillError(f"{op} was accepted while a fault was latched")


def expect(ok: bool, detail: str) -> None:
    if not ok:
        raise DrillError(detail)


def show(label: str, session: Session, state: dict[str, Any]) -> None:
    print(
        f"  {label:<16} t={session.clock.now:6.3f}s  "
        f"state={state['state']:<14} "
        f"armed={int(state['armed'])} busy={int(state['busy'])} "
        f"fault={int(state['fault'])} homed={int(state['homed'])}  "
        f"yaw={state['yawSteps']} lift={state['liftUs']} spin={state['spinSteps']}"
    )


def scene_normal() -> None:
    """Arm, jog yaw off zero, then staged home back to clearance."""
    session = Session()
    state = session.call("arm")
    expect(state["armed"] and not state["fault"] and state["state"] == "armed", "arm")
    show("arm", session, state)

    state = session.call("jog", axis=0, delta=16)
    expect(state["busy"] and state["state"] == "moving" and state["yawSteps"] == 0, "jog start")
    show("jog yaw +16", session, state)

    session.clock.advance(0.048)
    state = session.sim.state()
    expect(state["busy"] and state["yawSteps"] == 8, f"mid jog yaw={state['yawSteps']}")
    show("jog mid", session, state)

    session.clock.advance(0.048)
    state = session.sim.state()
    expect(
        not state["busy"] and state["yawSteps"] == 16 and state["state"] == "holding",
        "jog done",
    )
    show("jog done", session, state)

    state = session.call("home")
    expect(state["busy"] and state["state"] == "homing lift" and not state["homed"], "home start")
    show("home", session, state)

    session.clock.advance(0.15)
    state = session.sim.state()
    expect(
        state["state"] == "homing yaw" and state["liftUs"] == 1500 and state["yawSteps"] == 16,
        "homing yaw",
    )
    show("home yaw", session, state)

    session.clock.advance(0.15)
    state = session.sim.state()
    expect(
        state["state"] == "homing settle" and state["yawSteps"] == 0 and state["liftUs"] == 1500,
        "home settle",
    )
    show("home settle", session, state)

    session.clock.advance(0.10)
    state = session.sim.state()
    expect(
        state["armed"]
        and not state["busy"]
        and not state["fault"]
        and state["homed"]
        and state["state"] == "homed"
        and state["yawSteps"] == 0
        and state["liftUs"] == 1500,
        "homed",
    )
    show("homed", session, state)


def scene_lost_tool() -> None:
    """Spin with seat and ID present, drop the seat, and show the latch."""
    session = Session()
    session.call("arm")
    session.call("switch", bit=2)
    state = session.call("switch", bit=3)
    expect(state["switches"] == 0b1100 and state["armed"] and not state["fault"], "tool seated")
    show("tool seated", session, state)

    state = session.call("jog", axis=2, delta=40)
    expect(state["busy"] and state["state"] == "moving" and state["spinSteps"] == 0, "spin start")
    show("spin +40", session, state)

    session.clock.advance(0.06)
    state = session.sim.state()
    expect(state["busy"] and not state["fault"] and state["spinSteps"] == 10, "mid spin")
    show("spin mid", session, state)

    state = session.call("switch", bit=2)
    expect(
        state["fault"]
        and not state["armed"]
        and not state["busy"]
        and state["state"] == "tool lost"
        and state["spinSteps"] == 10,
        "tool lost",
    )
    show("seat open", session, state)

    for op, fields in (("arm", {}), ("home", {}), ("jog", {"axis": 0, "delta": 1})):
        reason = session.rejected(op, **fields)
        expect(reason == "fault latched; reset required", f"{op} latch: {reason}")
        print(f"  latch {op:<4} rejected: {reason}")

    state = session.call("reset")
    expect(
        not state["fault"]
        and not state["armed"]
        and state["state"] == "disarmed"
        and state["seq"] == 0
        and state["spinSteps"] == 0,
        "reset",
    )
    show("reset", session, state)


def scene_timeout() -> None:
    """Pulse inside the 1.5s lease, then let the lease expire."""
    session = Session()
    state = session.call("arm")
    show("arm", session, state)

    session.clock.advance(1.0)
    state = session.call("pulse")
    expect(state["armed"] and not state["fault"] and state["state"] == "armed", "pulse holds lease")
    show("pulse", session, state)

    session.clock.advance(1.50)
    state = session.sim.state()
    expect(state["armed"] and not state["fault"], "boundary still inside lease")
    show("lease +1.50s", session, state)

    session.clock.advance(0.02)
    state = session.sim.state()
    expect(
        state["fault"] and not state["armed"] and not state["busy"] and state["state"] == "lease lost",
        "lease timeout",
    )
    show("lease lost", session, state)

    reason = session.rejected("arm")
    expect(reason == "fault latched; reset required", f"timeout latch: {reason}")
    print(f"  latch arm  rejected: {reason}")


SCENES = {
    "normal": scene_normal,
    "lost-tool": scene_lost_tool,
    "timeout": scene_timeout,
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Offline R7-Hour1 fault drill. Uses the in-process simulator and a virtual clock."
    )
    parser.add_argument(
        "--scene",
        choices=("all", *SCENES),
        default="all",
        help="scene to run (default: all)",
    )
    args = parser.parse_args(argv)
    selected = list(SCENES) if args.scene == "all" else [args.scene]

    print("R7-Hour1 fault drill (offline, virtual clock)")
    try:
        for name in selected:
            print(f"\n== {name} ==")
            SCENES[name]()
    except DrillError as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        return 1
    print("\ndrill complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())
