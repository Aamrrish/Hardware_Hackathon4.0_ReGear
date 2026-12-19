import sys
import unittest
from pathlib import Path

from pydantic import ValidationError

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from server import Input

SEQ_MAX = 2**32
BOOT_MAX = 2**32 - 1
JOG_MSG = "Choose one axis and a valid jog increment."
FIELD_MSG = "Invalid command fields."
BARE = ("stop", "arm", "home", "reset", "pulse")


def payload(op="stop", seq=1, boot=1, **fields):
    body = {"op": op, "seq": seq, "boot": boot}
    body.update(fields)
    return body


class TestInput(unittest.TestCase):
    def accept(self, raw, expected=None):
        got = Input.model_validate(raw).checked()
        self.assertEqual(got, raw if expected is None else expected)

    def reject_schema(self, raw):
        with self.assertRaises(ValidationError):
            Input.model_validate(raw)

    def reject_command(self, raw, message):
        cmd = Input.model_validate(raw)
        with self.assertRaises(ValueError) as caught:
            cmd.checked()
        self.assertEqual(str(caught.exception), message)

    def test_bare_ops_accept_inclusive_seq_and_boot_bounds(self) -> None:
        for op in BARE:
            for seq, boot in ((0, 0), (SEQ_MAX, BOOT_MAX)):
                with self.subTest(op=op, seq=seq, boot=boot):
                    self.accept(payload(op, seq=seq, boot=boot))

    def test_jog_accepts_axis_limits_and_tighter_lift_increment(self) -> None:
        cases = (
            (0, -64),
            (0, -1),
            (0, 1),
            (0, 64),
            (2, -64),
            (2, 64),
            (1, -15),
            (1, -1),
            (1, 1),
            (1, 15),
        )
        for axis, delta in cases:
            with self.subTest(axis=axis, delta=delta):
                self.accept(payload("jog", axis=axis, delta=delta))

    def test_switch_accepts_bits_zero_through_three(self) -> None:
        for bit in range(4):
            with self.subTest(bit=bit):
                self.accept(payload("switch", bit=bit))

    def test_explicit_null_optionals_are_omitted(self) -> None:
        self.accept(
            payload(axis=None, delta=None, bit=None),
            {"op": "stop", "seq": 1, "boot": 1},
        )
        self.accept(
            payload("jog", axis=2, delta=-64, bit=None),
            {"op": "jog", "seq": 1, "boot": 1, "axis": 2, "delta": -64},
        )

    def test_schema_rejects_malformed_types_bounds_and_extra_fields(self) -> None:
        samples = (
            {},
            {"op": "stop"},
            {"seq": 1, "boot": 1},
            payload(op="STOP"),
            payload(op=""),
            payload(op="move"),
            payload(op=None),
            payload(op=1),
            payload(seq=-1),
            payload(seq=SEQ_MAX + 1),
            payload(seq=1.0),
            payload(seq=True),
            payload(seq="1"),
            payload(seq=None),
            payload(boot=-1),
            payload(boot=SEQ_MAX),
            payload(boot=0.0),
            payload(boot=False),
            payload(boot="0"),
            payload("jog", axis=-1, delta=1),
            payload("jog", axis=3, delta=1),
            payload("jog", axis=1.0, delta=1),
            payload("jog", axis=True, delta=1),
            payload("jog", axis="0", delta=1),
            payload("jog", axis=0, delta=-65),
            payload("jog", axis=0, delta=65),
            payload("jog", axis=0, delta=1.0),
            payload("jog", axis=0, delta=False),
            payload("switch", bit=-1),
            payload("switch", bit=4),
            payload("switch", bit=0.0),
            payload("switch", bit=True),
            payload("switch", bit="1"),
            payload(extra=1),
            payload(mode="board"),
            [],
            "stop",
            None,
        )
        for raw in samples:
            with self.subTest(raw=raw):
                self.reject_schema(raw)

    def test_checked_rejects_wrong_fields_and_jog_increments(self) -> None:
        jog_bad = (
            payload("jog"),
            payload("jog", axis=0),
            payload("jog", delta=1),
            payload("jog", axis=0, delta=0),
            payload("jog", axis=1, delta=0),
            payload("jog", axis=2, delta=0),
            payload("jog", axis=1, delta=16),
            payload("jog", axis=1, delta=-16),
            payload("jog", axis=1, delta=64),
            payload("jog", axis=1, delta=-64),
            payload("jog", axis=0, delta=1, bit=0),
            payload("jog", axis=None, delta=1),
            payload("jog", axis=None, delta=None, bit=0),
        )
        for raw in jog_bad:
            with self.subTest(raw=raw):
                self.reject_command(raw, JOG_MSG)

        field_bad = [
            payload("switch"),
            payload("switch", axis=0, bit=1),
            payload("switch", delta=1, bit=1),
            payload("switch", axis=0, delta=1, bit=1),
            payload("switch", bit=None),
        ]
        for op in BARE:
            field_bad.extend(
                (
                    payload(op, axis=0),
                    payload(op, delta=1),
                    payload(op, bit=0),
                    payload(op, axis=0, delta=1),
                )
            )
        for raw in field_bad:
            with self.subTest(raw=raw):
                self.reject_command(raw, FIELD_MSG)

    def test_json_text_uses_the_same_strict_rules(self) -> None:
        self.assertEqual(
            Input.model_validate_json('{"op":"pulse","seq":0,"boot":0}').checked(),
            {"op": "pulse", "seq": 0, "boot": 0},
        )
        self.assertEqual(
            Input.model_validate_json(
                '{"op":"jog","seq":4294967296,"boot":4294967295,"axis":1,"delta":-15}'
            ).checked(),
            {"op": "jog", "seq": SEQ_MAX, "boot": BOOT_MAX, "axis": 1, "delta": -15},
        )
        self.assertEqual(
            Input.model_validate_json(
                '{"op":"arm","seq":1,"boot":1,"axis":null,"delta":null,"bit":null}'
            ).checked(),
            {"op": "arm", "seq": 1, "boot": 1},
        )

        for text in (
            "",
            "{",
            "[]",
            "null",
            '{"op":"stop","seq":1.0,"boot":0}',
            '{"op":"stop","seq":true,"boot":0}',
            '{"op":"stop","seq":0,"boot":4294967296}',
            '{"op":"stop","seq":4294967297,"boot":0}',
            '{"op":"stop","seq":0,"boot":0,"cmd":"stop"}',
            '{"op":"switch","seq":0,"boot":0,"bit":4}',
        ):
            with self.subTest(text=text):
                with self.assertRaises(ValidationError):
                    Input.model_validate_json(text)

        jog = Input.model_validate_json(
            '{"op":"jog","seq":0,"boot":0,"axis":1,"delta":16}'
        )
        with self.assertRaises(ValueError) as caught:
            jog.checked()
        self.assertEqual(str(caught.exception), JOG_MSG)

        bare = Input.model_validate_json('{"op":"home","seq":0,"boot":0,"axis":0}')
        with self.assertRaises(ValueError) as caught:
            bare.checked()
        self.assertEqual(str(caught.exception), FIELD_MSG)


if __name__ == "__main__":
    unittest.main()
