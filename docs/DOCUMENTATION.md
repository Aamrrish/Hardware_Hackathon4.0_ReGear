# ReGear (R7) — Technical Documentation

Complete engineering documentation for **ReGear (R7) — Automatic Assembler & Disassembler** (**Team LAZARUS / Team 25** · *PCB Cupid Hardware Hackathon 4.0*).

---

## 1. Team LAZARUS (Team 25) — Member Contributions

| Team Member | Engineering Responsibilities |
| :--- | :--- |
| **Aamrrish G R** | Overall system architecture, 168-part mechanical CAD (`ReGear-R7-Full-Assembly.step`), laser-cut nesting (`Team_25.dxf`), custom 30 mm 18T stepper gear redesign (`team25_yaw_18T_stepper_30mm.stl`), interactive 3D assembly viewer (`assembly.html`), and technical documentation |
| **Paramjeeth** | Custom 2-layer KiCad 9.0.9 carrier PCB (`ReGearArm Rev E`), schematic & layout capture, ERC/DRC sign-off, Gerber/drill fabrication package, power regulation & hardware assembly |
| **Hashim Farook** | Embedded firmware development (`GLYPH ESP32-C3`, `R7Controller.ino`), FirmGen firmware workflow, actuator scheduling, limit/tool-ID switch interfacing, and bench calibration |
| **Vibodh Ramanan** | Host control software & offline 3D simulator (`R7-Hour1` / `R7-Studio`), mechanical fabrication (laser cutting, 3D printing, precision gluing & alignment), workcell verification, and demo execution |

---

## 2. Industrial & Engineering Applications

ReGear (R7) is engineered as a scalable desktop prototype for next-generation **automated micro-manufacturing and dark-factory production**:

1. **Dark Factory (Lights-Out) Manufacturing:** Deterministic step-sequenced assembly and fastening designed for continuous, minimally supervised operation with automated tool exchange and fault-safe stop logic.
2. **Automated End-of-Line Testing & Inspection:** Rigidly clamped, indexed test fixtures (`H01–H04`, `H11`) combined with home, seat, and tool-ID switches enable repeatable loading, mechanical actuation, and functional testing inside a single station.
3. **Precision Automated Disassembly & Reassembly:** Executes repeatable screw removal, housing separation, internal gear extraction/insertion, cover replacement, and re-fastening without manual re-fixturing.
4. **High-Efficiency, Compact Footprint:** Fits the entire 4-bar parallel robotic arm, yaw turntable, twin angled tool docks, dual motor jigs, screw tray, and gear nest into **`370 × 320 × 205 mm`**, maximizing output per square meter compared to conventional industrial cells.
5. **Circular Electronics Remanufacturing:** Automates gearbox refurbishment on low-cost geared motors and modular assemblies, turning high-volume e-waste into reusable components.

---

## 3. Mechanical Design & Fabrication Files

### 3.1 Kinematics & Workcell Envelope
- **Overall Assembled Footprint:** `370 mm (W) × 320 mm (D) × 204.5 mm (H)` (centered on `A01` work deck).
- **Yaw Axis (Stage B):** `28BYJ-48` stepper driving an `18T → 72T` (`4:1`) gear reduction (`~16,384` half-steps per revolution, `~0.022°` nominal angular resolution; `~0.066 mm` arc step at `173 mm` tip radius).
- **Lift Axis (Stage C–D):** `MG995` high-torque servo driving an `18T → 36T` (`2:1`) lift sector coupled to a `170 mm` **4-bar parallel linkage** that keeps the wrist plate level throughout vertical travel.
- **Wrist / Spindle Axis (Stage E–F):** `28BYJ-48` stepper (`~4,096` half-steps/rev) driving a `P08` T-key coupler that rotates the hex driver bit or actuates the `P10` cam inside the spring-return gripper.

### 3.2 Laser-Cut Parts (`3.0 mm` Sheet)
- **Final Production Sheet:** [`mechanical/dxf/Team_25.dxf`](../mechanical/dxf/Team_25.dxf)
- **Sheet Dimensions:** `887.94 × 437.50 mm` (LightBurn cut layer `00`, see [`docs/previews/laser-sheet-lightburn.jpeg`](previews/laser-sheet-lightburn.jpeg))
- **Contour Reconciliation:** `137` outer contours = **`122 / 122`** matched 1-to-1 against all laser-cut STEP parts (uniform `3.00 mm` thickness) + **`15`** spare/extra cuts (`4× 5×14`, `4× 7×14`, `1× 12×12`, `2× 10×22`, `4× 18×34 mm`).
- **Archive:** Earlier split sheets (`TEAM25_1.dxf`, `TEAM25_2.dxf`) are retained in `mechanical/dxf/archive/`.

### 3.3 3D-Printed Parts (STL)
| File | Pieces | Engineering Specification |
| :--- | :---: | :--- |
| [`TEAM25_1.stl`](../mechanical/stl/TEAM25_1.stl) | 12 | PLA mechanical parts (`P01–P13` plate 1, including `P03` 18T horn pinion) |
| [`TEAM25_2.stl`](../mechanical/stl/TEAM25_2.stl) | 13 | PLA mechanical parts (`P01–P13` plate 2, including `P01` 18T yaw pinion & `P02` kingpin) |
| [`TEAM25_missing_3mm.stl`](../mechanical/stl/TEAM25_missing_3mm.stl) | 43 | Re-printed small `3.0 mm` parts: **32** matched to STEP (`4× F01`, `2× F02`, `2× F04`, `2× F05`, `2× F08`, `2× F11`, `2× G03`, `3× G04`, `12× G05`, `1× H03`) + **11** extra small pieces |
| [`team25_yaw_18T_stepper_30mm.stl`](../mechanical/stl/team25_yaw_18T_stepper_30mm.stl) | 1 | **Custom 30 mm 18T Stepper Gear** — combines `P03`'s exact 18T outer profile (`29.879 × 29.991 × 9.000 mm`) with `P01`'s centered `28BYJ-48` double-flat D-shaft slot (`5.260 × 3.280 mm`). Watertight manifold (`2,768` faces, `4,801.56 mm³`). |

### 3.4 Subassembly Breakdown (`168` STEP Parts)
- **Stage A — Base & Work Deck (6 pcs):** `A01` work deck (`370 × 320 × 3 mm`), `A02` ribs (×2), `A03` cross braces (×3).
- **Stage B — Pedestal & Yaw Turntable (17 pcs):** `B01–B05` pedestal/motor shelf, `28BYJ-48` yaw stepper, `P01` / redesigned `30 mm` 18T pinion, `P02` kingpin, `B06` laminated 72T yaw gear (×2), `B07` rotor, `B08` kingpin cap.
- **Stage C — Shoulder Mast & Lift Drive (13 pcs):** `C01–C04` mast cheeks/bridges/foot ties, `MG995` lift servo + horn, `P03` 18T horn pinion, `C05` 3-layer laminated 36T lift sector gear.
- **Stage D — 4-Bar Parallel Linkage (28 pcs):** `D01/D03` upper box beam, `D02/D04` lower box beam, `P04/P05` pivot rivets, `P06/P07` bearing sleeves, `D05` lock collars (×8).
- **Stage E — Wrist & Tool Coupler (8 pcs):** `E01–E03` wrist cheeks/shelf/tie, `28BYJ-48` wrist stepper, `P08` T-key coupler.
- **Stage F — Gripper Tool (27 pcs):** `F01/F02` wrist T-slot rail, `P09` T-receivers, `F03–F05` palm & guide flanges, `P10` jaw cam, `F06/F07` sliding jaws, `F08` spring walls, `F09–F11` keeper windows, 2× return springs.
- **Stage G — Tool Docks & Driver Bits (38 pcs):** Tall docks (`G01/G03/G04/G05` at **−45.0° / +45.0°** vs `A01`), Short docks (`G02/G03/G04/G05` at **+10.0° / −80.0°** vs `A01`), removable driver tools (`G06` collars + `P09` + `P11` ferrules + 25 mm hex bits).
- **Stage H — Test Fixtures, BO Jigs & Trays (31 pcs):** Straight BO motor #1 cradle (`H01/H11/P13`), angled BO motor #2 shuttle jig (`H01/H02/H03`), `H09` screw tray, `H04` twin gear nest, `P12` lid stud.

---

## 4. Physical Assembly Order & Feasibility Audit

Six critical physical-assembly traps were identified and resolved in the build sequence (embedded interactively in [`mechanical/assembly-viewer/assembly.html`](../mechanical/assembly-viewer/assembly.html) under the **Order** and **Glue** tabs):

1. **Yaw Stepper Clearance Trap (`B04/B05/28BYJ-48`):** Only `2.5 mm` exists below the stepper once glued to `A01`. Bolt the `28BYJ-48` + pinion to `B04` **before** gluing `B04/B05` legs to the deck.
2. **Trapped Gripper Jaws & Springs (`P10/F06/F07/F09–F11`):** Seat `P10` cam, both sliding jaws, and both return springs and verify smooth travel **before** gluing `F09/F10/F11` keeper windows.
3. **4-Bar Linkage + Wrist Interleaving (`D ↔ E`):** Pre-glue `D01/D03` and `D02/D04` box beams flat. Assemble `E01–E03` wrist box (with its `28BYJ-48` inside) together with the beams, slide all `P04/P05` rivets + `P06/P07` sleeves through, test full arm sweep, then glue **only** the outer cap face of `D05` lock collars.
4. **Turntable Kingpin (`P02` vs `B06/B07`):** Keep `P02` dry inside `B03/B06/B07` so the turntable rotates freely; glue only `B08` cap onto the top tip of `P02`.
5. **Detachable Tool Coupler (`F01/F02` vs `P09`):** Glue `F01/F02` rail under wrist shelf `E02` and `P09` onto gripper palm `F03`; keep the sliding T-slot **dry**.
6. **Bench Pre-Lamination:** Pre-glue all flat multi-layer stacks with clamps before installation (`B06` 2×, `C05` 3×, `G06` 2×, `H01` 4× 3-layer rails, `H09` 2×, `H04` 2×), and glue Stage A (`A02/A03`) with `A01` flipped upside-down first.

---

## 5. PCB Design & Fabrication (`ReGearArm Rev E`)

- **Board Spec:** `86 × 62 mm`, 2-layer FR-4, `1.6 mm` thickness, `1 oz` copper per side, four `3.2 mm` unplated M3 mounting holes (`78 × 54 mm` centers).
- **Fabrication Package:** [`pcb/gerbers/ReGearArm-RevE-Gerbers.zip`](../pcb/gerbers/ReGearArm-RevE-Gerbers.zip) (no stencil or SMD assembly required; all through-hole hand assembly).
- **Verification:** `0` ERC errors/warnings, `0` DRC violations, `0` unconnected pads (see [`pcb/reports/ERC.txt`](../pcb/reports/ERC.txt) and [`pcb/reports/DRC.txt`](../pcb/reports/DRC.txt)).

### Pinout Summary (`GLYPH ESP32-C3`)
| Header | Function | ESP32-C3 GPIOs | Notes |
| :--- | :--- | :--- | :--- |
| `J1` | Power Input | `VM5`, `GND` | Regulated **5.00 V** from external `GM015` buck only (**never 12 V**) |
| `J2` | Standalone Power (`RUN`) | `VM5` → `U1 VBUS` | Fit with power off; no PC USB while installed |
| `J3` | Spindle Phase 4 (`B4`) | `GPIO 21` → `J5.5` | **Keep open during every boot/reset** (UART TX shared) |
| `J4` | Base Stepper (`ULN2003`) | `GPIO 0, 1, 3, 4` | 6-pin: `5V, IN1, IN2, IN3, IN4, GND` |
| `J5` | Spindle Stepper (`ULN2003`) | `GPIO 5, 6, 7, 21` | 6-pin: `5V, IN1, IN2, IN3, IN4, GND` |
| `J8` | Lift Servo (`MG995`) | `GPIO 10` | `S, +, G` (`R7` 10 kΩ pull-down) |
| `J9` | Auxiliary Servo (`MG90S`) | `GPIO 20` | `S, +, G` (`R8` 10 kΩ pull-down) |
| `J10` | Spare Servo | `GPIO 9` (BOOT) | Keep empty (`R9` 10 kΩ pull-up) |
| `J11` / `J12` | Base / Lift Home | `GPIO 18` / `19` | `10 kΩ` series (`R1`/`R3`); disable native USB in firmware |
| `J13` / `J14` | Tool Seat / Tool ID | `GPIO 2` / `8` | `10 kΩ` pull-ups (`R5`/`R6`); keep open at reset |

For complete assembly, resistor tables, and power safety checks, see [`pcb/README.md`](../pcb/README.md) and [`pcb/HANDOFF.md`](../pcb/HANDOFF.md).

---

## 6. Software & Firmware Architecture

- **`software/R7-Hour1/`:** Commissioning console, offline 3D WebGL simulator (`http://127.0.0.1:8767/`), automated workcell demo (`workcell.py`), unit test suite (`tests/`), and Arduino C++ firmware (`firmware/R7Controller/`).
  - *Security note:* `LocalKeys.h` (local Wi-Fi credentials) and compiled `.bin`/`.elf` outputs are excluded via `.gitignore` and generated locally when running `build_firmware.py`.
- **`software/R7-Studio/`:** Companion studio server (`server.py`, `engine.py`) and controller sketch.
- **`software/R7-roadmap/`:** Reachability study (`reach.html`), trial logs (`trials.csv`), and ROS 2 integration plan (`ROS2.md`).
- **`firmgen/chat-export/FirmGen-Chat-Export.html`:** Full exported FirmGen firmware session.
