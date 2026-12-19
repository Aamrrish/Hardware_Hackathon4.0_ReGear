"""Create a one-file Arduino IDE sketch without exporting local secrets."""
from pathlib import Path

ROOT=Path(__file__).resolve().parent
SKETCH=ROOT/'firmware/R7Controller'

def export(dest):
    def header(name):
        return (SKETCH/name).read_text(encoding='utf8').replace('#pragma once','').replace('#include "Profile.h"','')
    body=(SKETCH/'R7Controller.ino').read_text(encoding='utf8')
    body=body.replace('#include "LocalKeys.h"','')
    for name in ('Profile.h','Repair.h','RepairMotion.h'):
        body=body.replace('#include "'+name+'"',header(name))
    # Arduino generates forward declarations before the first function.
    # Keep every custom type it references visible to that pass.
    intro="""// Lazarus ReGear R7 Rev E | GLYPH ESP32-C3 | Arduino-ESP32 3.3.11
// Native USB CDC on boot disabled. Flash off the carrier. J3 open at every reset.
// Standalone copy: enter a private 12-63 character Wi-Fi password and 40 hex
// characters for the command token. Blank values keep the radio service off.
// For the existing Arcade use the paired multi-file sketch with LocalKeys.h.
#define R7_PASSWORD ""
#define R7_TOKEN ""
#ifndef R7_BENCH
#define R7_BENCH 0
#endif
#ifndef R7_REPAIR
#define R7_REPAIR 0
#endif
struct CommandRequest;
struct StateSnapshot;
"""
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(intro+body,encoding='utf8')

if __name__=='__main__':
    export(ROOT/'firmware/R7Standalone/R7Standalone.ino')
