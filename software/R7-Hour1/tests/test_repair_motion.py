"""Compile the real waypoint engine with mock GPIO on a temporary host.
No board connection, real credentials or changes to the Arduino project.
"""
from pathlib import Path
import os, re, shutil, subprocess, tempfile, unittest

ROOT=Path(__file__).resolve().parents[1]
FW=ROOT/'firmware/R7Controller'
VC=Path('C:/Program Files/Microsoft Visual Studio/2022/Community/VC/Auxiliary/Build/vcvars64.bat')

class MotionTest(unittest.TestCase):
    def test_endpoint_engine(self):
        with tempfile.TemporaryDirectory() as td:
            here=Path(td)
            shutil.copy(FW/'RepairMotion.h',here)
            # Synthetic method test. No real-world positions are generated.
            (here/'Profile.h').write_text("""#include <stdint.h>
constexpr bool homingCalibrated=true;
constexpr int YAW_LIMIT_STEPS=100, SPIN_LIMIT_STEPS=60, LIFT_MIN_US=1, LIFT_MAX_US=120;
constexpr int LIFT_CLEARANCE_US=55, YAW_HOME_RELEASE_BUDGET_STEPS=4, YAW_HOME_SEEK_DIR=-1;
constexpr int MANUAL_JOG_STEP_MS=6, MANUAL_JOG_LIFT_STEP_MS=12, COIL_ON_MAX_MS=5000;
constexpr int SEAT_ASSERTED_LOW=1;
""")
            src=(FW/'Repair.h').read_text()
            src=src.replace('MECHANISM_VERIFIED = false','MECHANISM_VERIFIED = true')
            y,l,s=0,55,0
            def endpoint(match):
                nonlocal y,l,s
                kind=match[2]
                if kind=='TRAVEL':y=20 if y!=20 else 30
                if kind=='VERTICAL':l=45 if l==55 else 55
                if kind=='SLIDE':y+=2;s+=1
                if kind=='ACTUATE':s-=1
                return f'{match[1]} {y}, {l}, {s}, 150, true}},'
            src,count=re.subn(r'^(  \{\d+, "[^"]+", (\w+), \w+,) 0, 0, 0, 0, false\},',endpoint,src,flags=re.M)
            self.assertEqual(count,85)
            (here/'Repair.h').write_text(src)
            shutil.copy(ROOT/'tests/route_host.cpp',here)
            if shutil.which('g++'):
                subprocess.run(['g++','-std=c++17','route_host.cpp','-o','host.exe'],cwd=here,check=True)
            elif os.name=='nt' and VC.exists():
                (here/'test.cmd').write_text(f'@call "{VC}" >nul\n@cl /nologo /EHsc /std:c++17 route_host.cpp /Fe:host.exe\n')
                subprocess.run(['cmd.exe','/d','/c',str(here/'test.cmd')],cwd=here,check=True)
            else:
                self.skipTest('Install g++ or Visual Studio 2022 C++ to run the host test.')
            subprocess.run([str(here/'host.exe')],cwd=here,check=True)
