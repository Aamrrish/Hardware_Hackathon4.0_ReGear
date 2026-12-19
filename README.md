# ReGear (R7) — Automatic Assembler & Disassembler

**Repository:** `Hardware_Hackathon4.0_ReGear` · **Team LAZARUS (Team 25)** · *PCB Cupid Hardware Hackathon 4.0*

> A compact, high-precision tabletop robotic workcell engineered for **dark factory (lights-out) manufacturing, automated testing, disassembly, component replacement, and reassembly** of small electro-mechanical assemblies (demonstrated on single-shaft VIGOR BO geared motors) inside a space-saving `370 × 320 mm` footprint.

![PCB 3D Render](docs/previews/pcb-3d-render.png)

---

## 1. Team & Contributions — Team LAZARUS (Team 25)

| Team Member | Primary Contributions |
| :--- | :--- |
| **Aamrrish G R** | System architecture, 3D CAD mechanical design (`ReGear R7` 168-part assembly, laser-cut DXF nesting, 3D-printed gears & custom 30 mm stepper pinion redesign), interactive 3D assembly viewer & documentation, GitHub repository & integration |
| **Paramjeeth** | Custom 2-layer KiCad 9.0.9 PCB design (`ReGearArm Rev E` schematic, layout, ERC/DRC verification, Gerber generation), power distribution, soldering & hardware bring-up |
| **Hashim Farook** | Embedded firmware engineering (`GLYPH ESP32-C3` controller, FirmGen firmware workflow, actuator sequencing, limit/tool switch logic), bench calibration & motion testing |
| **Vibodh Ramanan** | Control software & offline 3D workcell simulator (`R7-Hour1` / `R7-Studio`), mechanical fabrication (laser cutting, 3D printing, precision subassembly), end-to-end validation & demo testing |

---

## 2. Problem Statement

Conventional assembly, disassembly, and end-of-line testing lines for small electro-mechanical modules rely on either manual bench labor (slow, inconsistent torque, easy loss of micro-fasteners) or oversized multi-axis industrial robot cells that consume huge floor space and capital cost. Meanwhile, millions of small geared motors (such as VIGOR BO gearboxes) are discarded when a single internal gear wears out because economical automated servicing does not exist at the benchtop scale.

**ReGear (R7)** solves this by unifying **precision automated disassembly, component inspection/swap, reassembly, and testing** into one compact, self-contained `370 × 320 mm` robotic station:
1. Automatically aligns to captive fasteners, unscrews them, and parks them in an indexed screw tray (`H09`).
2. Exchanges tools automatically via a passive mechanical **T-slot tool changer** (`P08` / `P09`), switching between a rotary hex driver and a cam-actuated spring-return gripper.
3. Lifts and parks the housing cover, extracts the worn gear into a dedicated reject nest (`H04`), transfers a fresh donor gear, refits the cover, and re-fastens the unit.

---

## 3. Applications

ReGear (R7) is built around the core requirements of modern **smart manufacturing and lights-out production**:

- **Dark Factory (Lights-Out) Manufacturing:** Operates repeatable, deterministic assembly and fastening sequences with minimal human intervention, bounded safety supervision, and automated tool swapping.
- **Automated End-of-Line Testing & Inspection:** Integrates fixture clamping, home/seat/tool-ID sensing, and repeatable station indexing so units can be mechanically mounted, tested, and verified in a single compact cell.
- **Precision Automated Disassembly & Reassembly:** Executes controlled screw extraction, cover removal, internal gear replacement, and re-fastening with repeatable kinematic accuracy (`~0.022°` yaw step resolution across a `4:1` 18T→72T gear reduction).
- **High-Efficiency, Compact Footprint:** Packs the entire robot arm, dual-station test fixtures, twin tool docks, screw tray, and gear nest into a **`370 × 320 × 205 mm`** envelope—delivering high workcell density with dramatically less floor space than conventional pick-and-place cells.
- **Remanufacturing & Circular Hardware Repair:** Extends the lifecycle of small gearboxes, actuators, and modular consumer/educational electronics by automating repair workflows that are uneconomical by hand.

---

## 4. Target Users

- **Dark-factory & micro-manufacturing teams** deploying compact, high-density robotic assembly and test cells for small electro-mechanical products.
- **Hardware QA & test labs** needing repeatable, automated fixture loading, disassembly, and reassembly for endurance and failure-analysis workflows.
- **Electronics refurbishment & circular-repair workshops** restoring geared motors and modular assemblies at scale.
- **Engineering universities & robotics labs** teaching 4-bar parallel linkages, mechanical tool changers, PCB power/signal design, and supervised motion commissioning.

---

## 5. Direct Links to All Deliverables

### PCB Design Files (KiCad 9.0.9 — Rev E)
| Deliverable | File Link | Notes |
| :--- | :--- | :--- |
| **Order-Ready Gerbers (ZIP)** | [`pcb/gerbers/ReGearArm-RevE-Gerbers.zip`](pcb/gerbers/ReGearArm-RevE-Gerbers.zip) | 2-layer FR-4, 1.6 mm, 1 oz Cu, **0 ERC / 0 DRC** |
| **Extracted Gerber & Drill Layers** | [`pcb/gerbers/extracted/`](pcb/gerbers/extracted/) | `.gtl`, `.gbl`, `.gts`, `.gbs`, `.gto`, `.gbo`, `.gm1`, `.drl` + `.d356` |
| **KiCad Project, Schematic & Layout** | [`pcb/ReGearArm.kicad_pro`](pcb/ReGearArm.kicad_pro) · [`.kicad_sch`](pcb/ReGearArm.kicad_sch) · [`.kicad_pcb`](pcb/ReGearArm.kicad_pcb) | Project-relative libraries in [`pcb/libs/`](pcb/libs/) |
| **Printable Schematic, Layout & 1:1 Fit** | [`Schematic.pdf`](pcb/preview/Schematic.pdf) · [`Layout.pdf`](pcb/preview/Layout.pdf) · [`Fit-1to1.pdf`](pcb/preview/Fit-1to1.pdf) · [`Pin-guide.pdf`](pcb/assembly/Pin-guide.pdf) | Print `Fit-1to1.pdf` at 100% scale to verify fit |
| **PCB BOM & Verification Reports** | [`BOM.csv`](pcb/assembly/BOM.csv) · [`Stock-check.csv`](pcb/assembly/Stock-check.csv) · [`DRC.txt`](pcb/reports/DRC.txt) · [`ERC.txt`](pcb/reports/ERC.txt) · [`Design-review.md`](pcb/reports/Design-review.md) | Full inventory reconciliation & electrical review |

### 3D / CAD, Laser DXF & 3D-Print STL Files
| Deliverable | File Link | Notes |
| :--- | :--- | :--- |
| **Master 3D Assembly (`.STEP`)** | [`mechanical/cad/ReGear-R7-Full-Assembly.step`](mechanical/cad/ReGear-R7-Full-Assembly.step) | 168-part master CAD assembly (`39.8 MB`) |
| **PCB 3D Model (`.STEP`)** | [`pcb/preview/ReGearArm.step`](pcb/preview/ReGearArm.step) | Rev E carrier board 3D STEP model (`2.1 MB`) |
| **Final Laser-Cut Sheet (`.DXF`)** | [`mechanical/dxf/Team_25.dxf`](mechanical/dxf/Team_25.dxf) | Combined `887.94 × 437.50 mm` 3.0 mm sheet (137 contours: 122 STEP + 15 spare) |
| **3D-Printed PLA Parts (`.STL`)** | [`TEAM25_1.stl`](mechanical/stl/TEAM25_1.stl) (12 pcs) · [`TEAM25_2.stl`](mechanical/stl/TEAM25_2.stl) (13 pcs) | All 25 `P01–P13` PLA mechanical parts |
| **Re-Printed Missing 3 mm Parts (`.STL`)** | [`mechanical/stl/TEAM25_missing_3mm.stl`](mechanical/stl/TEAM25_missing_3mm.stl) | 43 small 3.0 mm parts (32 matched to STEP laser parts + 11 extra) |
| **Redesigned 30 mm Stepper Gear (`.STL`)** | [`mechanical/stl/team25_yaw_18T_stepper_30mm.stl`](mechanical/stl/team25_yaw_18T_stepper_30mm.stl) | 18T `29.88 × 29.99 × 9.00 mm` outer profile with `5.26 × 3.28 mm` 28BYJ-48 D-shaft |
| **Interactive 3D Assembly Guide** | [`mechanical/assembly-viewer/assembly.html`](mechanical/assembly-viewer/assembly.html) | Standalone browser manual: 168 steps, 18 Glue Groups, 3D Ruler & Protractor, Order Audit |

### Firmware, Simulator & FirmGen Deliverables
| Deliverable | File Link | Notes |
| :--- | :--- | :--- |
| **ESP32-C3 Firmware & Simulator** | [`software/R7-Hour1/`](software/R7-Hour1/) | Arduino C++ firmware (`R7Controller`), offline 3D simulator, commissioning UI & tests |
| **R7 Studio & Roadmap** | [`software/R7-Studio/`](software/R7-Studio/) · [`software/R7-roadmap/`](software/R7-roadmap/) | Studio controller UI, reachability study & ROS 2 integration plan |
| **FirmGen Exported Chat** | [`firmgen/chat-export/FirmGen-Chat-Export.html`](firmgen/chat-export/FirmGen-Chat-Export.html) | Exported FirmGen firmware development session (`224 KB`) |
| **FirmGen Task List Screenshots** | [`firmgen/screenshots/`](firmgen/screenshots/) | FirmGen plan & iteration history screenshots |
| **Full Engineering Documentation** | [`docs/DOCUMENTATION.md`](docs/DOCUMENTATION.md) | Complete mechanical, kinematic, electrical, PCB & software reference |

---

## 6. Build Instructions

### Step A — Mechanical Fabrication & Assembly (`168` Parts)
1. **Laser cut** [`mechanical/dxf/Team_25.dxf`](mechanical/dxf/Team_25.dxf) from `3.0 mm` sheet stock (`887.94 × 437.50 mm`).
2. **3D print** [`TEAM25_1.stl`](mechanical/stl/TEAM25_1.stl), [`TEAM25_2.stl`](mechanical/stl/TEAM25_2.stl), [`TEAM25_missing_3mm.stl`](mechanical/stl/TEAM25_missing_3mm.stl), and [`team25_yaw_18T_stepper_30mm.stl`](mechanical/stl/team25_yaw_18T_stepper_30mm.stl) in PLA.
3. Open [`mechanical/assembly-viewer/assembly.html`](mechanical/assembly-viewer/assembly.html) in any browser and follow the **Order** and **Glue** tabs:
   - **Pre-laminate flat stacks first:** `B06` (2× 72T), `C05` (3× 36T), `D01/D03` & `D02/D04` box beams, `G06` (2×), `H01` (4× 3-layer rails), `H09` (2×), `H04` (2×).
   - **Stage A (Upside-down):** Glue `A02` ribs & `A03` cross braces under `A01` work deck, cure flat, then flip upright.
   - **Stage B (Yaw Base):** Glue `B01/B02/B03` pedestal. **Bolt the `28BYJ-48` yaw stepper + pinion to `B04` BEFORE gluing `B04/B05` legs** (only `2.5 mm` bottom clearance). Keep `P02` kingpin **un-glued** inside `B06/B07`; glue only cap `B08` to `P02`'s top tip.
   - **Stage C–E (Mast, 4-Bar Arm & Wrist):** Build `C01–C04` mast, bolt `MG995` + `P03` horn pinion, mesh `C05` 36T stack. Thread `D01/D02` beams + `E01–E03` wrist box (with `28BYJ-48` inside) using `P04/P05` rivets & `P06/P07` sleeves, verify full sweep, then apply glue only on the outer face of `D05` lock collars.
   - **Stage F (Gripper):** Glue `F01/F02` T-slot rail under `E02` and `P09` on `F03` palm (keep sliding slot **dry**). Seat `P10` cam, `F06/F07` jaws & return springs and test travel **BEFORE** gluing `F09/F10/F11` keeper windows.
   - **Stage G–H (Docks & Fixtures):** Use the viewer's **3D Protractor** to align tall docks (`G01`) at **±45°** and short docks (`G02`) at **+10°**. Pre-build removable driver tools on the bench. Keep `P13` BO stops removable.

### Step B — PCB Assembly & Safe First Power-Up (`Rev E`)
1. Solder resistors `R1, R3, R5–R10` (`10 kΩ`) first, then pin headers (`J2–J5`, `J8–J14`, `U1` female sockets), then `C1, C2` (`220 µF 50 V`, positive leads to square pads facing right with USB down).
2. Adjust the external `GM015` buck converter **off-board** to exactly **`5.00 V`** from the `12 V 2 A` adapter. **Never apply 12 V to `J1`.**
3. Program the **GLYPH ESP32-C3** **off the carrier** via USB-C; disconnect USB before seating onto `U1`.
4. With power off, verify `J3` is **open**, `J10` is **empty**, all switches are released, and actuators are disconnected. Power on and verify switch readings via the diagnostics page (`http://192.168.4.1/`) before connecting actuators one by one. See [`pcb/README.md`](pcb/README.md) for the full safety checklist.

### Step C — Running the Software & Simulator
1. On Windows, run `software/R7-Hour1/Setup.cmd` once (Python 3.12+), then launch `software/R7-Hour1/Start Simulator.cmd` and open **`http://127.0.0.1:8767/`**.
2. To compile ESP32-C3 diagnostics firmware: `python build_firmware.py` inside `software/R7-Hour1/` (generates local Wi-Fi credentials in `LocalKeys.h`, which is `.gitignore`d).

---

## 7. Wiring & Bill of Materials (BOM)

### Rev E Carrier Pinout (`GLYPH ESP32-C3`)
| Header | Function | ESP32-C3 GPIO | Wiring (USB Facing Down) |
| :--- | :--- | :--- | :--- |
| `J1` | Regulated Power In | `VM5`, `GND` | Lower square `+5.00 V` (from buck), upper round `GND` |
| `J2` (`RUN`) | Standalone Power Link | `VM5` → `U1 VBUS` | F-F jumper (fit with power off; no PC USB when installed) |
| `J3` (`B4`) | Spindle Phase 4 Link | `GPIO 21` → `J5.5` | **Keep open during every boot/reset** (shared with UART TX) |
| `J4` (`BASE`) | Yaw `28BYJ-48` (`ULN2003`) | `GPIO 0, 1, 3, 4` | Left → right: `5V, IN1, IN2, IN3, IN4, GND` |
| `J5` (`SPINDLE`) | Wrist `28BYJ-48` (`ULN2003`) | `GPIO 5, 6, 7, 21` | Left → right: `5V, IN1, IN2, IN3, IN4, GND` |
| `J8` (`SERVO 1`) | Lift Servo (`MG995`) | `GPIO 10` | `S, +, G` (`R7` 10 kΩ pull-down) |
| `J9` (`SERVO 2`) | Auxiliary Servo (`MG90S`) | `GPIO 20` | `S, +, G` (`R8` 10 kΩ pull-down) |
| `J10` (`SERVO 3`) | Spare Servo | `GPIO 9` (BOOT) | Keep empty (`R9` 10 kΩ pull-up) |
| `J11` / `J12` | Base / Lift Home Switches | `GPIO 18` / `19` | `Signal, GND` via `10 kΩ` series (`R1`/`R3`); disable USB in FW |
| `J13` / `J14` | Tool Seat / Tool ID Switches | `GPIO 2` / `8` | `Signal, GND` with `10 kΩ` pull-ups (`R5`/`R6`); open at reset |

### Hardware & Electronics BOM Summary
*(Full line-item CSVs: [`pcb/assembly/BOM.csv`](pcb/assembly/BOM.csv) & [`pcb/assembly/Stock-check.csv`](pcb/assembly/Stock-check.csv))*
- **Controller:** 1× GLYPH ESP32-C3 (`GD001`)
- **Actuators:** 2× `28BYJ-48` 5 V steppers + external `ULN2003` drivers (`GEA011`), 1× `MG995` lift servo (`GEA005`), 1× `MG90S` auxiliary servo (`GEA003`)
- **Power:** 1× `12 V 2 A` adapter (`GEP019`), 1× `GM015` adjustable buck converter (set to `5.00 V`), 2× `220 µF 50 V` electrolytic capacitors (`C1, C2`)
- **Passives & Connectors:** 8× `10 kΩ` through-hole resistors (`R1, R3, R5–R10`), 2.54 mm male/female headers (`GEC024/025/035`), 14× F-F & 8× M-F jumper leads
- **Sensing:** 4× dry limit/tool switches (`GEIN006`)
- **Mechanics:** 122× `3.0 mm` laser-cut parts (`Team_25.dxf`), 25× PLA 3D-printed parts + 43× re-printed 3 mm parts + 1× redesigned 30 mm stepper gear, 2× `5×10 mm` gripper return springs, 2× `25 mm` hex driver bits, 2× VIGOR BO test motors, M3 fasteners.

---

## 8. Demo Video

- **Demo Walkthrough Video:** [`media/demo/ReGear-Demo.mp4`](media/demo/ReGear-Demo.mp4) (`15.4 MB` — click to view/download directly from the repository)

---

## 9. FirmGen Deliverables & Task List

- **Exported FirmGen Chat:** [`firmgen/chat-export/FirmGen-Chat-Export.html`](firmgen/chat-export/FirmGen-Chat-Export.html)
- **Task List Screenshots:** [`firmgen/screenshots/`](firmgen/screenshots/)

---

## 10. Project Photos & Previews

### Built Hardware Prototype (Clear 3 mm Laser-Cut Acrylic + PLA Gears)
| Side View (4-Bar Linkage, 36T Lift & Yaw) | Front View (Wrist Stepper & Parallel Arm) | Overhead View (Work Deck & BO Motor Jig) |
| :---: | :---: | :---: |
| ![Prototype Side](media/photos/01-prototype-side-view.jpeg) | ![Prototype Front](media/photos/02-prototype-front-view.jpeg) | ![Prototype Top](media/photos/03-prototype-top-view.jpeg) |

### PCB, Laser Sheet & 3D CAD Previews
| PCB Top (`Rev E`) | Final Laser Sheet (`Team_25.dxf`) | 3D Full Assembly (`168` Parts) |
| :---: | :---: | :---: |
| ![PCB Top](docs/previews/pcb-top.png) | ![Laser Sheet](docs/previews/laser-sheet-lightburn.jpeg) | ![Full Assembly](docs/previews/assembly/verify-step-168.png) |

### Presentation Deck
- **Pitch Deck (`.pptx`):** [`ReGear_R7_Pitch.pptx`](ReGear_R7_Pitch.pptx) *(9-slide visual pitch deck)*

---

## 11. Current Limitations & Future Work

- **Open-Loop Actuation & Sensing:** The four dry switches detect base/lift home, tool seating, and a 1-bit tool ID, but do not directly measure screw torque, gear mesh, or gripper clamping force. Full unattended operation is intentionally gated in firmware; bench testing is supervised.
- **Shared Boot/UART Pins (`GLYPH ESP32-C3`):** `GPIO 18/19` share native USB and `GPIO 21` shares UART0 TX (`J3` manual jumper must remain open during boot/reset to prevent a spindle pulse). A future Rev F carrier will add a dedicated I/O expander or hardware isolation latch.
- **Power Rail Headroom:** Both steppers and servos share a single `5 V` rail from an external `GM015` buck (`~3 A` ceiling) with no onboard fuse or reverse-polarity protection; simultaneous stalled loads must be avoided until characterized under full load.
- **Yaw Gear Center Distance Adjustment:** During physical assembly, the yaw stepper mount was aligned to the `30 mm` `P03` pinion envelope; a custom redesigned `30 mm` 18T gear with the `28BYJ-48` D-shaft (`team25_yaw_18T_stepper_30mm.stl`) was engineered to restore exact center-to-center mesh.
- **Closed-Loop QA & Vision:** Next revisions will integrate optical alignment verification, torque-limited driver feedback, and automated electrical pass/fail testing for full lights-out dark-factory deployment.
