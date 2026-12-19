"""Generate local credentials once and compile only. Never opens a serial device."""
from pathlib import Path
import os, secrets, shutil, subprocess, argparse

ROOT = Path(__file__).resolve().parent
SKETCH = ROOT / "firmware/R7Controller"

def build(bench=False, repair=False):
    cli = shutil.which("arduino-cli") or str(Path(os.environ["LOCALAPPDATA"]) /
          "Programs/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe")
    keys = SKETCH / "LocalKeys.h"
    if not keys.exists():
        with keys.open("x", encoding="ascii") as f:
            f.write('#pragma once\n#define R7_PASSWORD "' + secrets.token_hex(10) +
                    '"\n#define R7_TOKEN "' + secrets.token_hex(20) + '"\n')
    name = 'repair' if repair else 'bench' if bench else 'diagnostics'
    args = [cli, 'compile', '--jobs', '4', '--fqbn', 'esp32:esp32:esp32c3:CDCOnBoot=default',
            '--output-dir', str(ROOT/'build'/name)]
    if bench or repair:
        args += ['--build-property', 'compiler.cpp.extra_flags=-DR7_BENCH=1'+(' -DR7_REPAIR=1' if repair else '')]
    subprocess.run([*args, str(SKETCH)], check=True)

if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--bench',action='store_true')
    mode.add_argument('--repair',action='store_true')
    build(**vars(parser.parse_args()))
