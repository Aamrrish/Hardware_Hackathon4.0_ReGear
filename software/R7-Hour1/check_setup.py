"""Offline preflight for the R7 Hour 1 console.

Checks web assets, Python modules, the Arduino CLI path, and the ESP32-C3
core using only local files and local CLI queries. If a diagnostics image
is already in build/diagnostics, its .bin files are reported too.

This script does not open LocalKeys.h, a serial port, the network, or ROS.
It does not import server.py, which reads LocalKeys.h on use.
"""

from __future__ import annotations

import importlib
import json
import os
import shutil
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version as package_version
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
SKETCH = ROOT / "firmware" / "R7Controller"
DIAGNOSTICS = ROOT / "build" / "diagnostics"
PLATFORM = "esp32:esp32"
BOARD = "esp32c3"
CLI_TIMEOUT_S = 5

WEB_FILES = (
    "index.html",
    "style.css",
    "app.js",
    "arm.js",
    "assembly-data.json",
    "mesh-blob.bin.gz",
)
PY_MODULES = ("fastapi", "uvicorn", "pydantic", "httpx")


class Report:
    def __init__(self) -> None:
        self.problems = 0

    def section(self, title: str) -> None:
        print(f"\n{title}", flush=True)

    def ok(self, message: str) -> None:
        print(f"  OK      {message}", flush=True)

    def missing(self, message: str) -> None:
        self.problems += 1
        print(f"  MISSING {message}", flush=True)

    def note(self, message: str) -> None:
        print(f"  NOTE    {message}", flush=True)


def human_size(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size / (1024 * 1024):.1f} MB"


def refuse_secrets(path: Path) -> None:
    if path.name == "LocalKeys.h":
        raise RuntimeError("This check does not read LocalKeys.h.")


def file_size(path: Path) -> int | None:
    refuse_secrets(path)
    try:
        if path.is_file():
            return path.stat().st_size
    except OSError:
        return None
    return None


def read_text(path: Path) -> str:
    refuse_secrets(path)
    return path.read_text(encoding="utf-8", errors="replace")


def read_prefix(path: Path, count: int) -> bytes:
    refuse_secrets(path)
    with path.open("rb") as handle:
        return handle.read(count)


def rel(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def check_web(report: Report) -> None:
    report.section("Web assets")
    for name in WEB_FILES:
        path = WEB / name
        size = file_size(path)
        if size is None:
            hint = ""
            if name == "arm.js":
                hint = " — bundle it with: npm run build"
            report.missing(f"web/{name}{hint}")
            continue
        if size <= 0:
            report.missing(f"web/{name} is empty")
            continue
        if name == "assembly-data.json":
            try:
                json.loads(read_text(path))
            except (OSError, json.JSONDecodeError) as exc:
                report.missing(f"web/{name} is not valid JSON ({exc.__class__.__name__})")
                continue
        elif name == "mesh-blob.bin.gz":
            try:
                magic = read_prefix(path, 2)
            except OSError as exc:
                report.missing(f"web/{name} could not be read ({exc.__class__.__name__})")
                continue
            if magic != b"\x1f\x8b":
                report.missing(f"web/{name} is not gzip data")
                continue
        report.ok(f"web/{name} ({human_size(size)})")

    index = WEB / "index.html"
    if file_size(index):
        text = read_text(index)
        if "./style.css" not in text or "./app.js" not in text:
            report.missing("web/index.html does not link style.css and app.js")
    app = WEB / "app.js"
    if file_size(app) and "./arm.js" not in read_text(app):
        report.missing("web/app.js does not import ./arm.js")


def module_label(name: str) -> str:
    try:
        return f"{name} {package_version(name)}"
    except PackageNotFoundError:
        module = sys.modules.get(name)
        found = getattr(module, "__version__", "") if module else ""
        return f"{name} {found}".strip()


def check_python(report: Report) -> None:
    report.section("Python modules")
    print(f"  NOTE    interpreter {sys.version.split()[0]} ({sys.executable})")
    for name in PY_MODULES:
        try:
            importlib.import_module(name)
        except Exception as exc:
            detail = str(exc).splitlines()[0] if str(exc) else exc.__class__.__name__
            report.missing(f"{name} — {detail}")
            continue
        report.ok(module_label(name))

    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    try:
        simulator = importlib.import_module("simulator")
    except Exception as exc:
        detail = str(exc).splitlines()[0] if str(exc) else exc.__class__.__name__
        report.missing(f"simulator — {detail}")
        return
    if not hasattr(simulator, "Simulator"):
        report.missing("simulator.py has no Simulator class")
        return
    report.ok("simulator.Simulator (local, stdlib only)")


def cli_candidates() -> list[Path]:
    found: list[Path] = []
    which = shutil.which("arduino-cli")
    if which:
        found.append(Path(which))
    local = os.environ.get("LOCALAPPDATA")
    program = os.environ.get("ProgramFiles")
    program_x86 = os.environ.get("ProgramFiles(x86)")
    tails = (
        Path("Programs/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe"),
        Path("Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe"),
    )
    if local:
        found.append(Path(local) / tails[0])
    if program:
        found.append(Path(program) / tails[1])
    if program_x86:
        found.append(Path(program_x86) / tails[1])
    unique: list[Path] = []
    seen: set[str] = set()
    for path in found:
        try:
            if not path.is_file():
                continue
            key = str(path.resolve()).lower()
        except OSError:
            continue
        if key in seen:
            continue
        seen.add(key)
        unique.append(path)
    return unique


def run_cli(cli: Path, args: list[str]) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(
            [str(cli), *args],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=CLI_TIMEOUT_S,
            stdin=subprocess.DEVNULL,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None


def parse_json(text: str) -> object | None:
    raw = text.strip()
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def cli_version(cli: Path) -> str | None:
    proc = run_cli(cli, ["version", "--format", "json"])
    if proc is None:
        return None
    data = parse_json(proc.stdout)
    if isinstance(data, dict):
        value = data.get("VersionString") or data.get("version")
        if value:
            return str(value)
    if proc.returncode == 0 and proc.stdout.strip():
        return proc.stdout.strip().splitlines()[0]
    plain = run_cli(cli, ["version"])
    if plain and plain.returncode == 0 and plain.stdout.strip():
        return plain.stdout.strip().splitlines()[0]
    return None


def data_directories() -> list[Path]:
    dirs: list[Path] = []
    local = os.environ.get("LOCALAPPDATA")
    home = Path.home()
    if local:
        dirs.append(Path(local) / "Arduino15")
    dirs.append(home / ".arduino15")
    dirs.append(home / "Arduino15")
    unique: list[Path] = []
    seen: set[str] = set()
    for path in dirs:
        try:
            key = str(path.resolve()).lower()
        except OSError:
            key = str(path).lower()
        if key in seen:
            continue
        seen.add(key)
        unique.append(path)
    return unique


def file_has_marker(path: Path, marker: bytes) -> bool:
    refuse_secrets(path)
    overlap = b""
    try:
        with path.open("rb") as handle:
            while True:
                chunk = handle.read(65536)
                if not chunk:
                    return marker in overlap
                data = overlap + chunk
                if marker in data:
                    return True
                overlap = data[-(len(marker) - 1) :]
    except OSError:
        return False


def platform_version(boards: Path) -> str:
    platform = boards.parent / "platform.txt"
    try:
        refuse_secrets(platform)
        with platform.open("r", encoding="utf-8", errors="replace") as handle:
            for _ in range(80):
                line = handle.readline()
                if not line:
                    break
                if line.startswith("version="):
                    found = line.split("=", 1)[1].strip()
                    if found:
                        return found
    except OSError:
        pass
    return boards.parent.name


def board_files(directories: list[Path]) -> list[Path]:
    hits: list[Path] = []
    marker = f"{BOARD}.name".encode("ascii")
    for directory in directories:
        root = directory / "packages" / "esp32" / "hardware" / "esp32"
        if not root.is_dir():
            continue
        for boards in sorted(root.glob("*/boards.txt")):
            if file_has_marker(boards, marker):
                hits.append(boards)
    return hits


def check_arduino(report: Report) -> None:
    report.section("Arduino CLI and core")
    candidates = cli_candidates()
    cli = candidates[0] if candidates else None
    if cli is None:
        report.missing(
            "arduino-cli was not on PATH or in the Arduino IDE resources folder"
        )
    else:
        version = cli_version(cli)
        if version:
            report.ok(f"CLI {cli} ({version})")
        else:
            report.missing(f"CLI at {cli} did not answer a local version query")
            cli = None

    files = board_files(data_directories())
    if files:
        for boards in files:
            shown = rel(boards) if boards.is_relative_to(ROOT) else str(boards)
            report.ok(f"{PLATFORM} {platform_version(boards)} board {BOARD} in {shown}")
    else:
        report.missing(
            f"{PLATFORM} with the {BOARD} board file was not found in the local Arduino data folder"
        )

    for name in ("R7Controller.ino", "Profile.h"):
        path = SKETCH / name
        size = file_size(path)
        if size:
            report.ok(f"sketch {rel(path)} ({human_size(size)})")
        else:
            report.missing(f"sketch firmware/R7Controller/{name}")
    report.note("LocalKeys.h is not opened by this check.")


def check_diagnostics(report: Report) -> None:
    report.section("Diagnostics build")
    if not DIAGNOSTICS.is_dir():
        report.note(
            "build/diagnostics is not here yet. That is optional until you compile."
        )
        return
    bins = sorted(path for path in DIAGNOSTICS.glob("*.bin") if path.is_file())
    if not bins:
        report.note("build/diagnostics is present and has no .bin yet.")
        return
    for path in bins:
        size = file_size(path)
        if not size:
            report.missing(f"{rel(path)} is empty")
            continue
        report.ok(f"{rel(path)} ({human_size(size)})")


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass
    print("R7 Hour 1 setup check", flush=True)
    print(
        "Offline preflight. No board, no network, no ROS, and no LocalKeys.h.",
        flush=True,
    )
    report = Report()
    check_web(report)
    check_python(report)
    check_arduino(report)
    check_diagnostics(report)
    print()
    if report.problems:
        noun = "item" if report.problems == 1 else "items"
        print(
            f"Not ready yet. {report.problems} {noun} need a look (MISSING above).",
            flush=True,
        )
        return 1
    print(
        "All set. Web assets, Python modules, and the ESP32-C3 core are in place.",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
