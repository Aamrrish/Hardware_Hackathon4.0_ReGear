"""Board client tests. HTTP and the local key file are mocked; nothing touches the network."""
import http.client
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs

from fastapi import HTTPException

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from server import Board

FAKE_TOKEN = "f" * 32
OFFLINE = "Board offline. Check the Lazarus-R7 Wi-Fi connection."


def status_body(**overrides: object) -> dict:
    body = {
        "board": "R7-RevE",
        "state": "disarmed",
        "boot": 7,
        "seq": 3,
        "yawSteps": 0,
        "liftUs": 1500,
        "spinSteps": 0,
        "raw": 0,
        "switches": 0,
        "uptime": 10,
        "armed": 0,
        "ready": 1,
        "bench": 1,
        "fault": 0,
        "busy": 0,
        "homed": 0,
    }
    body.update(overrides)
    return body


class FakeResponse:
    def __init__(self, payload: object, status: int = 200) -> None:
        self.status = status
        self._raw = json.dumps(payload).encode()

    def read(self, _n: int = -1) -> bytes:
        return self._raw


class TestBoard(unittest.TestCase):
    def setUp(self) -> None:
        self.conn = MagicMock(name="HTTPConnection")
        self.http = patch("http.client.HTTPConnection", return_value=self.conn)
        self.keys = patch("server.local_token", return_value=FAKE_TOKEN)
        self.HTTPConnection = self.http.start()
        self.local_token = self.keys.start()
        self.addCleanup(self.http.stop)
        self.addCleanup(self.keys.stop)

    def reply(self, payload: object, status: int = 200) -> None:
        self.conn.getresponse.side_effect = None
        self.conn.getresponse.return_value = FakeResponse(payload, status)

    def test_service_mode_has_no_arcade_motion(self):
        self.reply(status_body(repair=1,routeReady=1))
        board=Board(True)
        state=board.state()
        self.assertTrue(state["readOnly"])
        self.assertFalse(state["ready"])
        self.conn.reset_mock()
        for op in ("arm","home","jog","next","auto_repair"):
            with self.assertRaises(ValueError):
                board.command(dict(op=op,boot=7,seq=4))
        self.conn.request.assert_not_called()

    def test_stale_sequence_is_rejected_without_a_write(self) -> None:
        self.reply(status_body())
        board = Board(True)
        seen = board.state()
        self.assertEqual(seen["seq"], 3)
        self.assertIs(seen["ready"], True)
        self.local_token.assert_called_once_with()

        self.HTTPConnection.reset_mock()
        self.conn.reset_mock()
        for seq in (3, 5, 0):
            with self.subTest(seq=seq):
                with self.assertRaises(ValueError) as ctx:
                    board.command({"op": "arm", "boot": 7, "seq": seq})
                self.assertEqual(
                    str(ctx.exception),
                    "Check calibration and refresh the board state.",
                )
        self.HTTPConnection.assert_not_called()
        self.conn.request.assert_not_called()
        self.assertEqual(board.last["seq"], 3)

        self.reply(status_body(seq=4, armed=1))
        armed = board.command({"op": "arm", "boot": 7, "seq": 4})
        self.HTTPConnection.assert_called_once_with("192.168.4.1", 80, timeout=0.45)
        method, path, body, headers = self.conn.request.call_args.args
        self.assertEqual(method, "POST")
        self.assertEqual(path, "/v1/command")
        self.assertEqual(parse_qs(body), {"op": ["arm"], "boot": ["7"], "seq": ["4"]})
        self.assertEqual(headers["X-R7-Key"], FAKE_TOKEN)
        self.assertEqual(headers["Content-Type"], "application/x-www-form-urlencoded")
        self.assertEqual(armed["seq"], 4)
        self.assertIs(armed["armed"], True)
        self.conn.close.assert_called()

    def test_wrong_board_is_offline(self) -> None:
        self.reply(status_body())
        board = Board(True)
        self.assertEqual(board.state()["board"], "R7-RevE")

        for payload in (
            status_body(board="R7-RevD"),
            ["R7-RevE"],
            {"board": "R7-RevE"},
        ):
            with self.subTest(payload=payload):
                self.reply(status_body())
                board.state()
                self.assertIsNotNone(board.last)
                self.reply(payload)
                with self.assertRaises(HTTPException) as ctx:
                    board.state()
                self.assertEqual(ctx.exception.status_code, 503)
                self.assertEqual(ctx.exception.detail, OFFLINE)
                self.assertIsInstance(ctx.exception.__cause__, ValueError)
                self.assertIsNone(board.last)

        methods = [call.args[0] for call in self.conn.request.call_args_list]
        self.assertIn("GET", methods)
        self.assertNotIn("POST", methods)

    def test_offline_when_the_link_fails(self) -> None:
        board = Board(False)
        failures = (
            ("request", OSError("network unreachable")),
            ("response", OSError("timed out")),
            ("response", http.client.HTTPException("bad status line")),
        )
        for where, exc in failures:
            with self.subTest(where=where, exc=type(exc).__name__):
                self.conn.request.side_effect = None
                self.reply(status_body())
                board.state()
                self.assertIsNotNone(board.last)
                if where == "request":
                    self.conn.request.side_effect = exc
                else:
                    self.conn.getresponse.side_effect = exc
                with self.assertRaises(HTTPException) as ctx:
                    board.state()
                self.assertEqual(ctx.exception.status_code, 503)
                self.assertEqual(ctx.exception.detail, OFFLINE)
                self.assertIs(ctx.exception.__cause__, exc)
                self.assertIsNone(board.last)
                self.conn.close.assert_called()
                self.conn.request.side_effect = None

        methods = [call.args[0] for call in self.conn.request.call_args_list]
        self.assertIn("GET", methods)
        self.assertNotIn("POST", methods)

    def test_monitor_reads_status_and_never_writes(self) -> None:
        self.reply(status_body(ready=1, bench=1))
        board = Board(False)
        self.local_token.assert_not_called()
        self.assertIsNone(board.token)

        data = board.state()
        self.HTTPConnection.assert_called_once_with("192.168.4.1", 80, timeout=0.45)
        self.conn.request.assert_called_once_with("GET", "/v1/status")
        self.assertEqual(data["mode"], "board")
        self.assertIs(data["online"], True)
        self.assertIs(data["ready"], False)
        self.conn.close.assert_called_once()

        self.HTTPConnection.reset_mock()
        self.conn.reset_mock()
        commands = (
            {"op": "stop", "boot": 7, "seq": 4},
            {"op": "arm", "boot": 7, "seq": 4},
            {"op": "jog", "boot": 7, "seq": 4, "axis": 0, "delta": 1},
            {"op": "home", "boot": 7, "seq": 4},
            {"op": "reset", "boot": 7, "seq": 4},
            {"op": "pulse", "boot": 7, "seq": 4},
            {"op": "switch", "boot": 7, "seq": 4, "bit": 0},
        )
        for msg in commands:
            with self.subTest(op=msg["op"]):
                with self.assertRaises(ValueError) as ctx:
                    board.command(msg)
                self.assertEqual(str(ctx.exception), "Command disabled in this board mode.")
        self.HTTPConnection.assert_not_called()
        self.conn.request.assert_not_called()
        self.local_token.assert_not_called()


if __name__ == "__main__":
    unittest.main()
