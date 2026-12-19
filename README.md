# Lazarus — Automatic Assembler & Disassembler (ReGear R7)

**Team LAZARUS (Team 25)** · *PCB Cupid Hardware Hackathon 4.0*

A supervised tabletop robotic workcell designed to automatically **disassemble, replace worn gears in, and reassemble** single-shaft VIGOR BO geared motors using a laser-cut 4-bar parallel linkage arm, interchangeable T-slot tools (screwdriver & spring-return gripper), a custom 2-layer KiCad Rev E ESP32-C3 carrier PCB, and an offline 3D simulator & commissioning console.

![PCB 3D Render](docs/previews/pcb-3d-render.png)

---

## Quick Links

| Deliverable | Location | Description |
| :--- | :--- | :--- |
| **PCB Gerber Files (Order-Ready)** | [`pcb/gerbers/ReGearArm-RevE-Gerbers.zip`](pcb/gerbers/ReGearArm-RevE-Gerbers.zip) | 2-layer FR-4, 1.6 mm, 1 oz Cu, 0 ERC / 0 DRC violations (`Rev E`) |
| **Extracted Gerbers & Drills** | [`pcb/gerbers/extracted/`](pcb/gerbers/extracted/) | Individual `.gtl`, `.gbl`, `.gts`, `.gbs`, `.gto`, `.gbo`, `.gm1`, `.drl` + `.d356` netlist |
| **KiCad 9 PCB & Schematic** | [`pcb/ReGearArm.kicad_pro`](pcb/ReGearArm.kicad_pro) | Full schematic, layout, BOM, pin guide PDF, 1:1 fit PDF, and reports |
| **Final Laser-Cut Sheet (DXF)** | [`mechanical/dxf/Team_25.dxf`](mechanical/dxf/Team_25.dxf) | Combined `887.94 × 437.50 mm` 3.0 mm sheet (137 contours: 122 STEP + 15 spare) |
| **3D-Printed Parts (STL)** | [`mechanical/stl/`](mechanical/stl/) | `TEAM25_1.stl`, `TEAM25_2.stl`, `TEAM25_missing_3mm.stl`, and redesigned `team25_yaw_18T_stepper_30mm.stl` |
| **Master 3D CAD Assembly** | [`mechanical/cad/ReGear-R7-Full-Assembly.zip`](mechanical/cad/ReGear-R7-Full-Assembly.zip) | 168-part master STEP assembly (`ReGear-R7-Full-Assembly.step`) |
| **Interactive 3D Assembly Guide** | [`mechanical/assembly-viewer/assembly.html`](mechanical/assembly-viewer/assembly.html) | Standalone browser app: 168 steps, 18 Glue Groups, 3D Ruler & Protractor, Order Audit |
| **Firmware & Control Console** | [`software/R7-Hour1/`](software/R7-Hour1/) | GLYPH ESP32-C3 Arduino firmware, offline 3D simulator, commissioning console & tests |
| **Full Engineering Docs** | [`docs/DOCUMENTATION.md`](docs/DOCUMENTATION.md) | Complete mechanical, electrical, assembly feasibility & software documentation |
| **Chat Exports** | [`docs/chat-exports/`](docs/chat-exports/) | Folder reserved for exported AI/design chat transcripts |

---

## Repository Structure

```text
Lazarus-Automatic-Assembler-and-Disassembler/
├── README.md                              # Project overview & quick links
├── .gitignore                             # Excludes build outputs, .venv, node_modules, LocalKeys.h
├── docs/
│   ├── DOCUMENTATION.md                   # Complete mechanical, PCB, assembly & software documentation
│   ├── chat-exports/                      # Drop exported design/prompting chat logs here
│   └── previews/                          # PCB renders, LightBurn laser sheet photo, 3D assembly previews
├── mechanical/
│   ├── dxf/
│   │   ├── Team_25.dxf                    # Final combined 3.0 mm laser-cut sheet (137 contours)
│   │   └── archive/                       # Earlier split DXFs (TEAM25_1.dxf, TEAM25_2.dxf)
│   ├── stl/
│   │   ├── TEAM25_1.stl                   # 3D-printed PLA plate 1 (12 parts)
│   │   ├── TEAM25_2.stl                   # 3D-printed PLA plate 2 (13 parts)
│   │   ├── TEAM25_missing_3mm.stl         # Re-printed missed small 3.0 mm laser parts (43 parts)
│   │   └── team25_yaw_18T_stepper_30mm.stl# Redesigned 30 mm 18T stepper gear (P03 outer + 28BYJ D-shaft)
│   ├── cad/
│   │   └── ReGear-R7-Full-Assembly.zip    # Master 168-part STEP assembly
│   └── assembly-viewer/
│       └── assembly.html                  # Zero-dependency 3D interactive assembly manual
├── pcb/
│   ├── ReGearArm.kicad_{pro,sch,pcb,prl}  # KiCad 9.0.9 Rev E carrier project
│   ├── gerbers/                           # Ready-to-order Gerber ZIP + extracted layers + IPC-D-356
│   ├── assembly/                          # BOM.csv, KiCad-BOM.csv, Pin-guide.pdf, Positions-All.csv, Stock-check.csv
│   ├── preview/                           # Schematic.pdf, Layout.pdf, Fit-1to1.pdf, top/bottom/3D renders, STEP
│   ├── reports/                           # DRC.txt, ERC.txt, Design-review.md, GD001-pin-map.csv
│   ├── libs/                              # Project-relative KiCad symbol & footprint libraries
│   ├── README.md                          # Carrier build, wiring & startup checklist
│   └── HANDOFF.md                         # Revision history (Rev A–E) & engineering handoff
└── software/
    ├── PLAN.md                            # Commissioning & firmware architecture plan
    ├── stations.csv                       # Workcell station coordinates
    ├── R7-Hour1/                          # ESP32-C3 firmware, 3D simulator, commissioning UI & unit tests
    ├── R7-Studio/                         # R7 Studio web UI + controller firmware
    └── R7-roadmap/                        # ROADMAP.md, ROS2.md, reach.html, trials.csv
```

---

## System Overview

### 1. Mechanical Design (`168` Parts · 8 Subassemblies `A–H`)
- **Structure:** 122 laser-cut `3.0 mm` parts (`Team_25.dxf`) forming the work deck (`370 × 320 mm`), yaw pedestal & 72T turntable, shoulder mast & 36T lift sector, 4-bar parallel linkage, wrist coupler, detachable gripper, angled tool docks (`±45°` tall, `+10°` short), and dual BO motor test jigs.
- **3D-Printed Parts:** 25 PLA mechanical parts (`P01–P13`) across `TEAM25_1.stl` & `TEAM25_2.stl`, plus 43 small `3.0 mm` replacement parts in `TEAM25_missing_3mm.stl` (32 matched to STEP laser parts + 11 extra) and the redesigned 30 mm 18T stepper gear (`team25_yaw_18T_stepper_30mm.stl`: `29.88 × 29.99 × 9.00 mm` outer profile with centered `5.26 × 3.28 mm` 28BYJ-48 double-flat D-shaft slot).
- **Interactive Manual:** Open [`mechanical/assembly-viewer/assembly.html`](mechanical/assembly-viewer/assembly.html) directly in any browser for 1-by-1 / Grouped / **18 Glue Group** views, **Isolate** mode, **3D Graduated Ruler**, **3D Protractor**, and the **Assembly Order Feasibility Audit**.

### 2. Electronics & PCB (`Rev E` — `86 × 62 mm`, 2-Layer FR-4)
- **Controller:** GLYPH ESP32-C3 (`U1`, off-carrier programming recommended; USB-C facing bottom edge).
- **Power:** External `12 V → 5.00 V` buck converter (`GM015`) feeding `J1` (`+5 V` regulated only — **never apply 12 V to `J1`**).
- **Actuators:**
  - `J4` (`GPIO 0, 1, 3, 4`) — Base Yaw `28BYJ-48` via external `ULN2003`
  - `J5` (`GPIO 5, 6, 7, 21` via `J3`) — Wrist/Spindle `28BYJ-48` via external `ULN2003` (**keep `J3` open during boot/reset**)
  - `J8` (`GPIO 10`) — Shoulder Lift `MG995` servo
  - `J9` (`GPIO 20`) — Auxiliary `MG90S` servo (`J10` spare kept empty)
- **Sensors:** 4 dry switches to GND — `J11` Base Home (`GPIO 18`), `J12` Lift Home (`GPIO 19`), `J13` Tool Seat (`GPIO 2`), `J14` Tool ID (`GPIO 8`).
- **Verification:** `0` ERC errors/warnings, `0` DRC violations, `0` unconnected pads. See [`pcb/README.md`](pcb/README.md) before powering on.

### 3. Software & Simulator
- **Offline 3D Simulator:** Run `software/R7-Hour1/Start Simulator.cmd` (after `Setup.cmd`) and open `http://127.0.0.1:8767/`. Supports manual jogs, tool-dock exchange, automated 2-screw disassembly/reassembly, and full gear-repair sequence preview.
- **Controller Firmware:** `software/R7-Hour1/firmware/R7Controller/` — builds via `build_firmware.py` (diagnostics-only by default; `--bench` for supervised bench testing). `LocalKeys.h` is intentionally excluded from Git and generated locally on first compile.

---

## Previews

| Final Laser Sheet (`Team_25.dxf`) | Assembled 3D Model (`168` Parts) |
| :---: | :---: |
| ![Laser Sheet](docs/previews/laser-sheet-lightburn.jpeg) | ![3D Assembly](docs/previews/assembly/verify-step-168.png) |
