# ReGear (R7) — Automatic Assembler & Disassembler

**Repository:** `Hardware_Hackathon4.0_ReGear` · **Team LAZARUS (Team 25)** · *PCB Cupid Hardware Hackathon 4.0*

> A supervised tabletop robotic workcell that **automatically disassembles, replaces worn gears inside, and reassembles** single-shaft BO geared motors using a laser-cut 4-bar parallel linkage arm, interchangeable T-slot tools (screwdriver & spring-return gripper), a custom 2-layer KiCad Rev E ESP32-C3 carrier PCB, and an offline 3D simulator & commissioning console.

![PCB 3D Render](docs/previews/pcb-3d-render.png)

---

## 1. Problem Statement

Small DC geared motors (such as ubiquitous yellow **VIGOR BO** gearbox motors used in robotics kits, schools, and maker labs) frequently fail due to a single stripped internal plastic gear. Because manual disassembly is tedious and small screws/gears are easily lost, millions of otherwise functional motors are discarded as **e-waste** instead of being repaired.

**ReGear (R7)** demonstrates a low-cost, desktop **circular-repair automation cell** built from `3 mm` laser-cut sheet stock, 3D-printed PLA gears/couplers, and an ESP32-C3 controller that can:
1. Unscrew captive gearbox housing screws and park them in a dedicated tray,
2. Swap automatically from a hex driver to a spring-return gripper via a T-slot tool changer,
3. Lift and park the motor cover, remove the worn gear to a nest, drop in a donor gear,
4. Refit the cover, switch back to the driver, and re-fasten the gearbox.

---

## 2. Target Users

- **Maker labs, STEM schools & university robotics clubs** that go through dozens of BO geared motors every semester and want to refurbish stripped gearboxes instead of trashing them.
- **Small electronics repair workshops & circular-hardware initiatives** prototyping low-cost automated micro-assembly/disassembly workcells.
- **Robotics educators & students** studying 4-bar parallel kinematics, mechanical tool-changers, PCB hardware-in-the-loop safety, and supervised commissioning.

---

## 3. Direct Links to All Deliverables (CAD, PCB, Firmware, FirmGen)

### PCB Design Files (KiCad 9.0.9 — Rev E)
| Deliverable | File Link | Notes |
| :--- | :--- | :--- |
| **Order-Ready Gerbers (ZIP)** | [`pcb/gerbers/ReGearArm-RevE-Gerbers.zip`](pcb/gerbers/ReGearArm-RevE-Gerbers.zip) | 2-layer FR-4, 1.6 mm, 1 oz Cu, **0 ERC / 0 DRC** |
| **Extracted Gerber & Drill Layers** | [`pcb/gerbers/extracted/`](pcb/gerbers/extracted/) | `.gtl`, `.gbl`, `.gts`, `.gbs`, `.gto`, `.gbo`, `.gm1`, `.drl` + `.d356` |
| **KiCad Project, Schematic & Layout** | [`pcb/ReGearArm.kicad_pro`](pcb/ReGearArm.kicad_pro) · [`.kicad_sch`](pcb/ReGearArm.kicad_sch) · [`.kicad_pcb`](pcb/ReGearArm.kicad_pcb) | Uses project-relative [`pcb/libs/`](pcb/libs/) |
| **Printable Schematic, Layout & 1:1 Fit** | [`Schematic.pdf`](pcb/preview/Schematic.pdf) · [`Layout.pdf`](pcb/preview/Layout.pdf) · [`Fit-1to1.pdf`](pcb/preview/Fit-1to1.pdf) · [`Pin-guide.pdf`](pcb/assembly/Pin-guide.pdf) | Print `Fit-1to1.pdf` at 100% scale to verify fit |
| **PCB BOM & Verification Reports** | [`BOM.csv`](pcb/assembly/BOM.csv) · [`Stock-check.csv`](pcb/assembly/Stock-check.csv) · [`DRC.txt`](pcb/reports/DRC.txt) · [`ERC.txt`](pcb/reports/ERC.txt) · [`Design-review.md`](pcb/reports/Design-review.md) | Full inventory reconciliation & electrical review |

### 3D / CAD, Laser DXF & 3D-Print STL Files
| Deliverable | File Link | Notes |
| :--- | :--- | :--- |
| **Master 3D Assembly (`.STEP`)** | [`mechanical/cad/ReGear-R7-Full-Assembly.step`](mechanical/cad/ReGear-R7-Full-Assembly.step) | 168-part master CAD assembly (`39.8 MB`) |
| **PCB 3D Model (`.STEP`)** | [`pcb/preview/ReGearArm.step`](pcb/preview/ReGearArm.step) | Rev E carrier board 3D STEP model |
| **Final Laser-Cut Sheet (`.DXF`)** | [`mechanical/dxf/Team_25.dxf`](mechanical/dxf/Team_25.dxf) | Combined `887.94 × 437.50 mm` 3.0 mm sheet (137 contours: 122 STEP + 15 spare) |
| **3D-Printed PLA Parts (`.STL`)** | [`TEAM25_1.stl`](mechanical/stl/TEAM25_1.stl) (12 pcs) · [`TEAM25_2.stl`](mechanical/stl/TEAM25_2.stl) (13 pcs) | All 25 `P01–P13` PLA mechanical parts |
| **Re-Printed Missing 3 mm Parts (`.STL`)** | [`mechanical/stl/TEAM25_missing_3mm.stl`](mechanical/stl/TEAM25_missing_3mm.stl) | 43 small 3.0 mm parts (32 matched to STEP laser parts + 11 extra) |
| **Redesigned 30 mm Stepper Gear (`.STL`)** | [`mechanical/stl/team25_yaw_18T_stepper_30mm.stl`](mechanical/stl/team25_yaw_18T_stepper_30mm.stl) | 18T `29.88 × 29.99 × 9.00 mm` outer profile with `5.26 × 3.28 mm` 28BYJ-48 D-shaft |
| **Interactive 3D Assembly Guide** | [`mechanical/assembly-viewer/assembly.html`](mechanical/assembly-viewer/assembly.html) | Standalone browser manual: 168 steps, 18 Glue Groups, 3D Ruler & Protractor, Order Audit |

### Firmware, Simulator & FirmGen (CraftifAI) Deliverables
| Deliverable | File Link | Notes |
| :--- | :--- | :--- |
| **ESP32-C3 Firmware & Simulator** | [`software/R7-Hour1/`](software/R7-Hour1/) | Arduino C++ firmware (`R7Controller`), offline 3D simulator, commissioning UI & tests |
| **R7 Studio & Roadmap** | [`software/R7-Studio/`](software/R7-Studio/) · [`software/R7-roadmap/`](software/R7-roadmap/) | Studio controller UI, reachability study & ROS 2 plan |
| **FirmGen Exported Chat** | [`firmgen/chat-export/FirmGen-Chat-Export.html`](firmgen/chat-export/FirmGen-Chat-Export.html) | Exported CraftifAI / FirmGen firmware generation chat (`224 KB`) |
| **FirmGen Task List Screenshots** | [`firmgen/screenshots/`](firmgen/screenshots/) | *(Add FirmGen plan & iteration screenshots before final push)* |
| **Full Engineering Documentation** | [`docs/DOCUMENTATION.md`](docs/DOCUMENTATION.md) | Deep-dive on mechanics, assembly traps, PCB & software |

---

## 4. Build Instructions

### Step A — Mechanical Fabrication & Assembly (`168` Parts)
1. **Laser cut** [`mechanical/dxf/Team_25.dxf`](mechanical/dxf/Team_25.dxf) from `3.0 mm` sheet stock (`887.94 × 437.50 mm`).
2. **3D print** [`TEAM25_1.stl`](mechanical/stl/TEAM25_1.stl), [`TEAM25_2.stl`](mechanical/stl/TEAM25_2.stl), [`TEAM25_missing_3mm.stl`](mechanical/stl/TEAM25_missing_3mm.stl), and [`team25_yaw_18T_stepper_30mm.stl`](mechanical/stl/team25_yaw_18T_stepper_30mm.stl) in PLA.
3. Open [`mechanical/assembly-viewer/assembly.html`](mechanical/assembly-viewer/assembly.html) in any browser and follow the **Order** and **Glue** tabs:
   - **Pre-laminate flat stacks first:** `B06` (2× 72T), `C05` (3× 36T), `D01/D03` & `D02/D04` box beams, `G06` (2×), `H01` (4× 3-layer rails), `H09` (2×), `H04` (2×).
   - **Stage A (Upside-down):** Glue `A02` ribs & `A03` cross braces under `A01` work deck, cure flat, then flip upright.
   - **Stage B (Yaw Base):** Glue `B01/B02/B03` pedestal. **Bolt the `28BYJ-48` yaw stepper + pinion to `B04` BEFORE gluing `B04/B05` legs** (only `2.5 mm` bottom clearance!). Keep `P02` kingpin **un-glued** inside `B06/B07`; glue only cap `B08` to `P02`'s top tip.
   - **Stage C–E (Mast, 4-Bar Arm & Wrist):** Build `C01–C04` mast, bolt `MG995` + `P03` horn pinion, mesh `C05` 36T stack. Thread `D01/D02` beams + `E01–E03` wrist box (with `28BYJ-48` inside) using `P04/P05` rivets & `P06/P07` sleeves, verify full sweep, then dab glue only on outer face of `D05` lock collars.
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

## 5. Wiring & Bill of Materials (BOM)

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

## 6. FirmGen Task List Screenshots (CraftifAI)

- **Exported FirmGen Chat:** [`firmgen/chat-export/FirmGen-Chat-Export.html`](firmgen/chat-export/FirmGen-Chat-Export.html)

> **Before final submission:** Add your FirmGen plan & iteration screenshots into [`firmgen/screenshots/`](firmgen/screenshots/), then uncomment them below:

```markdown
<!-- Uncomment after dropping your screenshots into firmgen/screenshots/ -->
<!-- ![FirmGen Task List](firmgen/screenshots/firmgen-plan-01.png) -->
<!-- ![FirmGen Iteration History](firmgen/screenshots/firmgen-iteration-02.png) -->
```

---

## 7. Project Photos & Previews

### CAD, Laser & PCB Previews (Included)
| PCB Top (`Rev E`) | Final Laser Sheet (`Team_25.dxf`) | 3D Full Assembly (`168` Parts) |
| :---: | :---: | :---: |
| ![PCB Top](docs/previews/pcb-top.png) | ![Laser Sheet](docs/previews/laser-sheet-lightburn.jpeg) | ![Full Assembly](docs/previews/assembly/verify-step-168.png) |

### Hardware Prototype & Team Photos (`media/photos/`)
> **Before final submission:** Drop **4–6 prototype/progress photos + your team group photo** into [`media/photos/`](media/photos/) and uncomment the table below:

```markdown
<!-- Uncomment after dropping your photos into media/photos/ -->
<!-- | Prototype Overview | Populated Rev E PCB | Team LAZARUS Group Photo | -->
<!-- | :---: | :---: | :---: | -->
<!-- | ![Prototype](media/photos/01-prototype-overview.jpg) | ![PCB](media/photos/02-pcb-populated.jpg) | ![Team Photo](media/photos/06-team-group-photo.jpg) | -->
```

---

## 8. Demo Video (1–2 min)

> **Before final submission:** Add your 1–2 min demo walkthrough link below (and/or upload to [`media/demo/`](media/demo/)):
- **Demo Video Link:** *(Paste your YouTube / Shorts / Drive demo link here)*

---

## 9. Current Limitations & Future Work

- **Open-Loop Actuation & Sensing:** The four dry switches detect base/lift home, tool seating, and a 1-bit tool ID, but cannot directly measure screw torque, gear mesh, or gripper clamping force. Full unattended operation is intentionally locked in firmware; bench testing is supervised.
- **Shared Boot/UART Pins (`GLYPH ESP32-C3`):** `GPIO 18/19` share native USB and `GPIO 21` shares UART0 TX (`J3` manual jumper must stay open during boot/reset to prevent a spindle pulse). A future Rev F board could add an I/O expander or dedicated isolation latch.
- **Power Rail Headroom:** Both steppers and servos share a single `5 V` rail from an external `GM015` buck (`~3 A` ceiling) with no onboard fuse or reverse-polarity protection; simultaneous stalled loads must be avoided until measured under full load.
- **Yaw Gear Center Distance Adjustment:** During physical assembly, the yaw stepper mount was aligned to the `30 mm` `P03` pinion envelope; a custom redesigned `30 mm` 18T gear with the `28BYJ-48` D-shaft (`team25_yaw_18T_stepper_30mm.stl`) was created to match the exact center distance.
- **Vision & Closed-Loop Verification:** Future revisions will add camera-based screw/gear verification and torque-limited screwdriver feedback before enabling fully autonomous multi-motor batch repair.
