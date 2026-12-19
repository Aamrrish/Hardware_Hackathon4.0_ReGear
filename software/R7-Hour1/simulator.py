"""Stdlib-only hardware simulator for Lazarus R7-Hour1."""

from __future__ import annotations

import time
import workcell
from typing import Any, Callable

_YAW_LIMIT = 4096
_SPIN_LIMIT = 4096
_LIFT_MIN_US = 1200
_LIFT_CLEARANCE_US = 1500
_LIFT_MAX_US = 1800

_STEP_JOG_MAX = 64
_LIFT_JOG_MAX = 15

_STEP_INTERVAL_S = 0.006
_LIFT_INTERVAL_S = 0.012
_LEASE_TIMEOUT_S = 1.5

_HOME_LIFT_MIN_S = 0.15
_HOME_LIFT_RATE_S = 0.002
_HOME_YAW_MIN_S = 0.15
_HOME_YAW_RATE_S = 0.003
_HOME_SETTLE_S = 0.10

_SEAT_ID_MASK = 0b1100
_VALID_OPS = frozenset({"arm", "stop", "reset", "home", "jog", "switch", "pulse", "level", "fit"}) | workcell.LABELS.keys()


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


class Simulator:
    """Deterministic on-demand simulator for the R7 controller bench state."""

    def __init__(self, clock: Callable[[], float] = time.monotonic, fitted=False, aligned=False) -> None:
        self._aligned = aligned
        self._fitted = fitted
        if not callable(clock):
            raise ValueError("clock must be callable")
        self._clock = clock
        self._boot = 1
        self._init_boot_state(self._clock())

    def _init_boot_state(self, now: float) -> None:
        self._boot_at = now
        self._seq = 0
        self._armed = False
        self._busy = False
        self._fault = False
        self._state = "disarmed"
        self._pos = [0, _LIFT_CLEARANCE_US, 0]
        self.frames = None
        self._tool = 'driver' if self._fitted else 'none'
        self._shift = workcell.SHIFT if self._aligned else 0.
        self._parts = dict(places=['case','case'], lid='case', grip=0, turns=0, fall=0, wide=0, worn='motor', donor='donor')
        self._stage = {}
        self._screws = [0., 0.]
        self._raw = _SEAT_ID_MASK if self._fitted else 0
        self._switches = self._raw
        self._homed = False
        self._lease_at: float | None = None
        self._move: dict[str, Any] | None = None
        self._homing: dict[str, Any] | None = None

    def _trip(self, reason: str) -> None:
        self._armed = False
        self._busy = False
        self._fault = True
        self._homed = False
        self.frames = None
        self._state = reason
        self._move = None
        self._homing = None

    def _driver_ok(self) -> bool:
        return self._tool == "driver" and (self._switches & _SEAT_ID_MASK) == _SEAT_ID_MASK

    def _advance_move(self, now: float) -> None:
        assert self._move is not None
        axis = self._move["axis"]
        if axis == 2 and not self._driver_ok():
            self._trip("tool lost")
            return

        start = self._move["start"]
        target = self._move["target"]
        t0 = self._move["t0"]
        duration = self._move["duration"]
        elapsed = max(0.0, now - t0)

        if elapsed + 1e-9 >= duration:
            self._pos[axis] = target
            self._move = None
            self._busy = False
            self._state = "holding"
            return

        step_dt = self._move["step_dt"]
        steps_done = int((elapsed + 1e-9) / step_dt)
        direction = 1 if target > start else -1
        self._pos[axis] = start + direction * min(abs(target - start), steps_done)

    def _start_homing_stage(self, stage: int, now: float) -> None:
        if stage == 0:
            start_lift = self._pos[1]
            duration = max(_HOME_LIFT_MIN_S, abs(_LIFT_CLEARANCE_US - start_lift) * _HOME_LIFT_RATE_S)
            self._homing = {
                "stage": 0,
                "t0": now,
                "duration": duration,
                "start": start_lift,
                "target": _LIFT_CLEARANCE_US,
            }
            self._state = "homing lift"
        elif stage == 1:
            start_yaw = self._pos[0]
            duration = max(_HOME_YAW_MIN_S, abs(start_yaw) * _HOME_YAW_RATE_S)
            self._homing = {
                "stage": 1,
                "t0": now,
                "duration": duration,
                "start": start_yaw,
                "target": 0,
            }
            self._state = "homing yaw"
        else:
            self._homing = {
                "stage": 2,
                "t0": now,
                "duration": _HOME_SETTLE_S,
                "start": 0,
                "target": 0,
            }
            self._state = "homing settle"

    def _advance_homing(self, now: float) -> None:
        while self._homing is not None:
            stage = self._homing["stage"]
            t0 = self._homing["t0"]
            duration = self._homing["duration"]
            start = self._homing["start"]
            target = self._homing["target"]
            elapsed = max(0.0, now - t0)

            if elapsed + 1e-9 < duration:
                ratio = elapsed / duration
                value = round(start + (target - start) * ratio)
                if stage == 0:
                    self._pos[1] = value
                elif stage == 1:
                    self._pos[0] = value
                return

            if stage == 0:
                self._pos[1] = target
                self._start_homing_stage(1, t0 + duration)
            elif stage == 1:
                self._pos[0] = target
                self._start_homing_stage(2, t0 + duration)
            else:
                self._pos[0] = 0
                self._pos[1] = _LIFT_CLEARANCE_US
                self._homing = None
                self._busy = False
                self._homed = True
                self._state = "homed"
                return

    def _tick(self, now: float | None = None) -> float:
        if now is None:
            now = self._clock()
        if not self._armed:
            return now

        lease_expired = self._lease_at is not None and (now - self._lease_at) > _LEASE_TIMEOUT_S
        eval_time = min(now, self._lease_at + _LEASE_TIMEOUT_S) if lease_expired and self._lease_at is not None else now

        if self.frames is not None:
            p, done = workcell.sample(self.frames, (eval_time-self._started)*1000)
            self._pos = [p[k] for k in workcell.AXES]
            if self._tool != p['tool']:
                self._tool = p['tool']
                self._raw = self._switches = {'driver':12,'gripper':4,'none':0}[self._tool]
            self._screws, self._shift = p['screws'], p['shift']
            self._parts = {k:p[k] for k in workcell.EXTRA}
            self._stage = dict(action=p['action'], phase=p['phase'], step=p['step'],
                               count=self.frames[-1]['step'],title=p['title'])
            self._state = p['phase']
            if done:
                self.frames = None
                self._busy = False
                self._state = "holding"
        elif self._move is not None:
            self._advance_move(eval_time)
            if self._fault:
                return now
        elif self._homing is not None:
            self._advance_homing(eval_time)
            if self._fault:
                return now

        if lease_expired:
            self._trip("lease lost")
        return now

    def _snapshot(self, now: float) -> dict[str, Any]:
        return {
            "mode": "sim",
            **self._parts,
            "stage": self._stage if self.frames else None,
            "tool": self._tool,
            "screws": self._screws.copy(),
            "shift": self._shift,
            "automatic": self.frames is not None,
            "online": True,
            "bench": True,
            "ready": True,
            "armed": self._armed,
            "busy": self._busy,
            "fault": self._fault,
            "boot": self._boot,
            "seq": self._seq,
            "state": self._state,
            "yawSteps": self._pos[0],
            "liftUs": self._pos[1],
            "spinSteps": self._pos[2],
            "raw": self._raw,
            "switches": self._switches,
            "homed": self._homed,
            "uptime": max(0, int((now - self._boot_at) * 1000)),
        }

    def state(self) -> dict[str, Any]:
        """Advance simulation to current clock and return state snapshot."""
        now = self._tick()
        return self._snapshot(now)

    def command(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Validate and execute a simulator command, returning updated state."""
        if not isinstance(payload, dict):
            raise ValueError("payload must be a dict")

        op = payload.get("op")
        if not isinstance(op, str) or op not in _VALID_OPS:
            raise ValueError(f"invalid op: {op!r}")

        now = self._tick()

        if op == "stop":
            self._trip("stopped")
            return self._snapshot(now)

        boot = payload.get("boot")
        seq = payload.get("seq")
        if not _is_int(boot) or boot != self._boot:
            raise ValueError("stale or invalid boot")
        if not _is_int(seq) or seq != self._seq + 1:
            raise ValueError("stale or invalid seq")

        if op == "reset":
            self._boot += 1
            self._init_boot_state(now)
            return self._snapshot(now)

        if op == "fit":
            if self._busy or self._fault:
                raise ValueError("Stop the simulator and reset before fitting the tool.")
            if self._tool != 'driver':
                raise ValueError('Use the dock to take the screwdriver.')
            self._raw |= _SEAT_ID_MASK
            self._switches |= _SEAT_ID_MASK
            self._seq += 1
            return self._snapshot(now)

        if op == "switch":
            bit = payload.get("bit")
            if not _is_int(bit) or bit not in (0, 1, 2, 3):
                raise ValueError("switch bit must be 0, 1, 2, or 3")
            if "value" in payload:
                val = payload["value"]
                if isinstance(val, bool):
                    closed = val
                elif _is_int(val) and val in (0, 1):
                    closed = bool(val)
                else:
                    raise ValueError("switch value must be bool or 0/1")
            else:
                closed = not bool((self._raw >> bit) & 1)

            if closed:
                self._raw |= 1 << bit
                self._switches |= 1 << bit
            else:
                self._raw &= ~(1 << bit)
                self._switches &= ~(1 << bit)

            self._seq += 1
            if self.frames and bit in (2,3):
                self._trip("tool contact changed")
            elif not self._fitted and self._tool == 'none' and self._switches & 12 == 12:
                self._tool = 'driver'
            if self._armed and self._switches & 3:
                self._trip("unexpected home contact")
            if self._armed and self._move is not None and self._move["axis"] == 2 and not self._driver_ok():
                self._trip("tool lost")
            return self._snapshot(now)

        if self._fault:
            raise ValueError("fault latched; reset required")

        if op == "arm":
            if self._armed or self._busy:
                raise ValueError("already armed")
            if self._switches & 3:
                raise ValueError("Open both home contacts before arming.")
            self._armed = True
            self._lease_at = now
            self._state = "armed"
            self._seq += 1
            return self._snapshot(now)

        if not self._armed:
            raise ValueError("simulator is disarmed")

        if op == "pulse":
            self._lease_at = now
            self._seq += 1
            return self._snapshot(now)

        if self._busy:
            raise ValueError("simulator is busy")

        if op in workcell.LABELS:
            if (self._switches & 12) != {'driver':12, 'none':0, 'gripper':4}[self._tool]:
                raise ValueError('Check tool switches in Settings or reset the simulator.')
            self.frames = workcell.plan(op, self._snapshot(now))
            self._stage = dict(action=self.frames[1]['action'],phase=self.frames[1]['phase'],
                               step=1,count=self.frames[-1]['step'],title=self.frames[1]['title'])
            self._started = now
            self._state = workcell.LABELS[op]
            self._busy = True
            self._seq += 1
            return self._snapshot(now)

        if self._parts['lid']=='held' or 'bit' in self._parts['places']:
            raise ValueError('Place the part before moving manually.')

        if op == "level":
            start = self._pos[1]
            if start == _LIFT_CLEARANCE_US:
                raise ValueError("The arm is already level.")
            self._busy=True
            self._state="levelling"
            self._move=dict(axis=1,start=start,target=_LIFT_CLEARANCE_US,t0=now,
                            step_dt=_LIFT_INTERVAL_S,duration=abs(_LIFT_CLEARANCE_US-start)*_LIFT_INTERVAL_S)
            self._seq+=1
            return self._snapshot(now)

        if op == "home":
            self._homed = False
            self._busy = True
            self._start_homing_stage(0, now)
            self._seq += 1
            return self._snapshot(now)

        if op == "jog":
            axis = payload.get("axis")
            delta = payload.get("delta")
            if not _is_int(axis) or axis not in (0, 1, 2):
                raise ValueError("axis must be 0, 1, or 2")
            if not _is_int(delta) or delta == 0:
                raise ValueError("delta must be a non-zero int")

            if axis == 1:
                if abs(delta) > _LIFT_JOG_MAX:
                    raise ValueError("lift jog delta exceeds ±15us")
                target = self._pos[1] + delta
                if target < _LIFT_MIN_US or target > _LIFT_MAX_US:
                    raise ValueError("lift target out of 1200..1800us range")
                step_dt = _LIFT_INTERVAL_S
            elif axis == 0:
                if abs(delta) > _STEP_JOG_MAX:
                    raise ValueError("yaw jog delta exceeds ±64 steps")
                if self._pos[1] != _LIFT_CLEARANCE_US:
                    raise ValueError("Choose Level arm before turning left or right.")
                target = self._pos[0] + delta
                if abs(target) > _YAW_LIMIT:
                    raise ValueError("yaw target out of ±4096 range")
                step_dt = _STEP_INTERVAL_S
            else:
                if abs(delta) > _STEP_JOG_MAX:
                    raise ValueError("spindle jog delta exceeds ±64 steps")
                if not self._driver_ok():
                    raise ValueError("Fit the screwdriver before turning it.")
                target = self._pos[2] + delta
                if abs(target) > _SPIN_LIMIT:
                    raise ValueError("spindle target out of ±4096 range")
                step_dt = _STEP_INTERVAL_S

            self._busy = True
            self._state = "moving"
            self._move = {
                "axis": axis,
                "start": self._pos[axis],
                "target": target,
                "t0": now,
                "step_dt": step_dt,
                "duration": abs(delta) * step_dt,
            }
            self._seq += 1
            return self._snapshot(now)

        raise ValueError(f"unsupported op: {op!r}")
