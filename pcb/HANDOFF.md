# Team - LAZARUS · ReGearArm · Rev E · Project handoff

Updated 17 December 2026 (IST) · PCB Cupid Hardware Hackathon 4.0 · Linux / KiCad 9.0.9

## Start here

**Rev E is the current two-layer carrier.** Schematic, routing, library checks, manufacturing exports and stock reconciliation are complete in the project directory. The recorded all-severity KiCad reports show zero ERC errors or warnings, zero DRC violations, zero unconnected pads and zero footprint parity errors. **Physical fit, actual power headroom, boot behaviour and loaded motion still need evidence.** No approval to order or claim a tested robot follows from those reports.

> **Engineering Handoff Note**  
> Read this full handoff and the newest project reports before changing anything. Continue from the next unresolved check. Preserve the user's inventory cap and Rev E wiring. Explain critical uncertainties and ask before making a critical design assumption. Work schematic first, then layout, verification and exports. Never silence a genuine violation to get a clean report. After each completed process refresh this summary, affected tables, risks and next steps, then append a dated checkpoint with evidence and remaining work. Keep all earlier history.

This file can be shared alone for context. For engineering changes also share the **entire ReGearArm directory**, including local libraries, tables, build sources, reports and exports. Paths below are relative to that directory unless stated otherwise. Check that both KiCad title blocks and board silkscreen say Rev E. Resolve any mismatch between files and this document before using the outputs.

**Transfer package** — ReGearArm-RevE.zip includes this cumulative handoff, the KiCad project, design sources, organiser library snapshot, checks and manufacturing files. Clean extraction passed ERC, DRC, parity, archive integrity and SHA-256 checks. The next step is physical fit verification. No hardware was ordered.

## Purpose and operating sequence

The project is a supervised tabletop robot for servicing a single-shaft BO motor gearbox. A base/shoulder stepper indexes the arm between fixtures and tool docks. The MG995 drives the parallel lift linkage. A wrist/spindle stepper turns the screwdriver or operates the spring-return gripper cam. The intended sequence is to home, dock the tool, undo captive screws, exchange tools, park the lid, remove the worn gear, transfer a donor gear, replace the lid and retighten. Confirm actual station angles, travel, tool seating and safe limits on the final mechanics.

The four dry switches support base and lift homing, tool seating and tool identification. They cannot confirm grip, gear mesh or screw torque. Firmware still needs supervised recovery for missing tools, travel timeouts, jams and resets. The exact task and motion timing of the installed MG90S remain unresolved. Its electrical assignment is AUX. Do not infer its job or simultaneous load from the simulation alone.

- [Shared Drive](https://drive.google.com/drive/folders/199cTvzd1cgsfXv5nFThdUz9MAUQK0Fba?usp=sharing) · [ReGearArm folder](https://drive.google.com/drive/folders/1F0uoEPfkczDQERCt72gHPov9jMBIm74Y) · [parts.js](https://drive.google.com/file/d/1O1_ep717RM3bGQmsePsfdU7j74SF_0ZB/view) · [motion.js](https://drive.google.com/file/d/1hGJQ5Cz-Mw2rnuabf2iRcoAcMWPHwNzj/view).
- Treat the earlier rotary-table concept, 142 × 65 mm illustration and BO motor RPM tests as historical. The owner said the 3D design was illustrative. M3 mounting is required. A separate simulation video has no documented verification here.

## Owner decisions and changes of scope

| Topic | Current decision |
|---|---|
| Inventory | Fabricator supplies the bare board. Hand assembly from listed stock only. At most **two additional through-hole diodes** are permitted. Rev E uses **zero**. No extra capacitors, expander, buffer, fuse, MOSFET, terminal block or other added parts. |
| Steppers | Both ULN2003 modules remain external. Each driver has a dedicated 5 V and ground pin on its six-pin header. Only the single supply pair runs from the buck to J1. |
| Completion beep | Omitted by owner preference to preserve every existing function. All 15 distinct GPIOs are assigned. No shared servo output or added driver. |
| Servos | Install one MG995 lift and one MG90S auxiliary. Keep the second MG90S as a spare. Provide three independently signalled ports. J10 stays empty in normal use. |
| BO motors | Both are for dismantling and donor parts only. Omit TB6612FNG and electrical BO testing. No VM input for that driver. VM5 is the regulated 5 V rail. |
| Sensing | Use four GEIN006 dry switches. Optional IR proximity sensing was omitted. All 15 distinct accessible GPIOs are assigned. |
| Power | 12 V 2 A adapter through an external adjustable GM015 buck only. Leave the 18650 disconnected. No battery charging circuit on this carrier. |
| PCB | Two layers, four M3 mounting holes, broad load paths and ground pours, thin signal traces. Current dimensions are a design choice awaiting final mechanical fit. |

Rev A used unavailable components and was retired outside the working project. Never order it, even if old checks passed. Rev B introduced the kit-only circuit and separate stepper supply headers. Rev C replaced those headers with the five-pin rows and external returns, retiring J6 and J7. Rev D removed the parallel resistors R2 and R4, preserving all GPIOs, connector assignments and other references. Rev E adds ground at the end of each driver header, aligns both capacitors, numbers the servo ports and simplifies the legends. Rev D remains archived separately. Entries 01–19 are historical.

## Connection reference for hardware and firmware

Numbers after U1 refer to **organiser GD001 pad numbers**. GPIO numbers refer to the ESP32-C3. Read [the complete 28-pad map](reports/GD001-pin-map.csv) for the conversion to the public drawing. See [README.md](README.md) for assembly and startup and the [printable pin guide](assembly/Pin-guide.pdf) for orientation. See the [engineering review and datasheets](reports/Design-review.md) for the switch thresholds, interface constraints and supply estimates. The physical pad order matters when adapting firmware or replacing a footprint.

| Reference | Rev E pin order by number | Destination / purpose |
|---|---|---|
| J1 | 1 VM5, 2 GND | Solder red regulated +5 V and black buck OUT− directly to the two wire pads. **Never apply 12 V here.** |
| J2 RUN | 1 VM5, 2 C3_5V | Removable female-to-female lead feeds U1.19 VBUS in standalone operation. Removing J2 leaves the actuator rail live. |
| J3 B4 | 1 TX21, 2 B4 | U1.15 GPIO21 to J5.5. Keep open during boot/reset to isolate UART traffic. R10 holds B4 low while open. |
| J4 BASE | 1 VM5, 2 A1, 3 A2, 4 A3, 5 A4, 6 GND | ULN2003 A supply and IN1–IN4. GPIO 0, 1, 3, 4 on U1 pads 5, 6, 8, 27. |
| J5 SPINDLE | 1 VM5, 2 B1, 3 B2, 4 B3, 5 B4, 6 GND | ULN2003 B supply and IN1–IN4. GPIO 5, 6, 7, 21 on U1 pads 28, 12, 13, 15. Last line passes through J3. |
| J6, J7 | Retired | No footprints or missing purchases. |
| J8 SERVO 1 | 1 GND, 2 VM5, 3 LIFT | MG995 PWM on GPIO10, U1.11. |
| J9 SERVO 2 | 1 GND, 2 VM5, 3 AUX | MG90S PWM on GPIO20, U1.14, also UART RX. |
| J10 SERVO 3 | 1 GND, 2 VM5, 3 SPARE | GPIO9, U1.25, shared with BOOT. Leave vacant. Future use requires open-drain PWM with R9, rise-time, BOOT and supply checks. |
| J11 BASE | 1 SW_A, 2 GND | Through R1 to HOME_A, GPIO18, U1.9, USB D−. |
| J12 LIFT | 1 SW_Z, 2 GND | Through R3 to HOME_Z, GPIO19, U1.10, USB D+. |
| J13 SEAT | 1 SEAT, 2 GND | GPIO2, U1.22, strap pin. |
| J14 ID | 1 ID, 2 GND | GPIO8, U1.26, strap pin. |

Viewed from the component side with the title upright, J4 and J5 start at the left square +5 V pad. The servo rows read **S, +, G** from left to right, corresponding to pins **3, 2, 1**. Check wire function against the actual plug. J11–J14 close signal to ground. U1.2 provides V3V3 and U1.4 and U1.16 are ground. Duplicate GPIO0–3 contacts are the same electrical signals. Unused U1 contacts are intentional.

### Why the board uses eight resistors

All eight are the supplied **10 kΩ through-hole** parts. Their functions explain the count.

| References | Quantity | Function |
|---|---:|---|
| R1, R3 | 2 | One 10 kΩ resistor per home switch sits **in series** with its USB-capable GPIO to limit contention current. Enable internal pull-ups in firmware and verify a valid low when closed. |
| R5, R6 | 2 | Pull SEAT and ID up to 3.3 V when the contacts are open. A closed switch can still force a boot strap low. |
| R7, R8 | 2 | Pull LIFT and AUX down while the MCU pins are high impedance. |
| R9 | 1 | Pull SPARE/BOOT up to 3.3 V so the spare signal defaults high. |
| R10 | 1 | Pull the spindle's fourth input down while J3 is open. |

One 10 kΩ part per switch meets the nominal input limits. A 45 kΩ internal pull-up gives 0.60 V closed at 3.3 V, with 0.225 V margin to the 0.825 V low-input limit. The pull-up is typical only. At the controller side of R1/R3 check below 0.825 V closed and above 2.475 V open, with margin, including motor noise. See [switch calculations](reports/Design-review.md). These resistors do not provide level shifting, hardware shutdown or guaranteed immunity to reset pulses. C1 and C2 are the only fitted capacitors, both 220 µF 50 V across VM5 and GND with positive lead at pad 1. Both positive leads face right. J1 lower square pad is +5 V, upper round pad is ground.

## Stock and assembly plan

[Stock-check.csv](assembly/Stock-check.csv) accounts for all 33 inventory lines plus the diode exception. [BOM.csv](assembly/BOM.csv) separates supplier IDs from manufacturer part numbers. Unknown generic MPNs remain unknown. The earlier shopping list in `../box.txt` is incomplete without the BO motors, TB6612FNG and two MG90S additions.

| Group | Stock and allocation |
|---|---|
| U1 | One GD001 GLYPH C3 supplied without headers. Cut 12 + 16 socket positions from GEC024 female strip. Recover 28 male contacts from GEC035 2×40 for the module. Verify pitch and cutting losses. Reserve GEC034 2×40 female. |
| Carrier connectors | One GEC025 2.54 mm male strip supplies 33 contacts across 11 cuts. Six 2-pin, three 3-pin, two 6-pin. J1 is a solder feature. Four M3 holes are mechanical features. |
| Passives | Both GEE022 capacitors used. Assumed 10 mm diameter, 5 mm lead pitch. Eight of ten GEE045 resistors used. Two spare. Assumed axial 6.3 × 2.5 mm body, 10.16 mm pitch. Five GEE036 1 µF SMD capacitors unused. |
| Drives and switches | GEA011 ×2 external driver/motor kits. GEA005 ×1 MG995. GEA003 ×2 MG90S, one installed. GEIN006 ×4 two-terminal switch connections. |
| Power wiring | One GEP019 adapter, one GEC018 jack with terminal and one HH4-GM015 converter off-board. Estimated 30 of 100 cm red and 30 of 100 cm black. Verify wire gauge, terminal capacity and actual runs. |
| Leads | 14 of 20 F-F jumpers for J2, J3 and two six-wire driver bundles. 8 of 20 M-F wires for four switch pairs. All 20 M-M leads unused. Check actual mating ends, insulation and current capability. |
| Mechanics | Four of 20 M3×6 screws and four of 15 M3 nuts budgeted, subject to stack height. Five 5 mm M3 inserts and five 5 × 10 mm springs reserved for mechanics. |
| Other stock | Two BO mechanical donors. Unused TB6612FNG, IR sensor, buzzer, five WS2812B, two push buttons, panel jack, female 2-pin JST cable and single 18650 cell. |

## Power, first start and remaining decisions

1. **Before ordering**, print [Fit-1to1.pdf](preview/Fit-1to1.pdf) at 100% and measure the 86 × 62 mm outline. Overlay the actual GD001, passives, headers and mounting hardware. Confirm clearances, plug orientation, antenna space, mounting positions, screw length, cable exits and the final arm envelope. Verify the physical stepper labels say 5 V and check both driver boards' power polarity and inputs.
2. **Before connecting the PCB**, check jack polarity and GM015 pin labels. Library order is 1 IN, 2 GND, 3 OUT, 4 GND. Route the adapter only to the buck input. Adjust and measure **5.00 V** at the disconnected output. With power off, connect OUT+ to J1.1 and OUT− to J1.2. Connect each driver ground to its own pin 6 at J4 or J5. Check continuity of all three returns, capacitor polarity and absence of a rail short. No onboard fuse or reverse-polarity protection is fitted.
3. **Program U1 off-board.** No firmware is bundled. Disconnect power before changing loads or removing or seating U1. USB-C faces the lower edge. No PC while installed for operation. J2 directly feeds VBUS and GPIO18/19 are reused. Disable native USB in application firmware, enable home input pull-ups and debounce switches. With a nominal 45 kΩ internal pull-up and 10 kΩ switch path, a closed home input is about 0.60 V. Verify on real hardware.
4. **Review boot isolation before motion.** Fit J2 for standalone power. Leave J3 open for startup and planned resets. Start with switches released and J10 empty. SEAT and ID must be open at reset. GPIO2, 8 and 9 have boot constraints. Disable UART output on GPIO21, establish all coil outputs low, then enable the J3 connection only after confirming GPIO21 is low. An unexpected reset with J3 fitted can still pulse B4. Verify recovery under supervision with mechanics unloaded. J3 is a manual link, with no automatic interlock.
5. **Qualify the shared rail.** Begin with logic and switches, then test each actuator separately and combinations under representative loads. Verify 3.3 V drive compatibility, inrush, holding current, voltage at the servo ports and U1, ground offset, connector heating, buck temperature and resets. The two electrolytics cannot cover sustained overload. Stop on unintended motion, overheating, out-of-range rails or resets. Disconnect the adapter to remove drive power. Avoid unvalidated simultaneous movement or prolonged stalls. Keep the lifting mechanism supported during tests.
6. **Resolve open questions** before claiming a working arm. Confirm MG90S task and overlap with lift holding, switch contact selection and boot states in real positions, homing directions, motion limits, tool detection, cable lengths and response to lost power or a jam. Record measured results and changes here. Ask the owner if a change would exceed stock, alter a required interface or materially change the mechanics.

**Planning estimate only.** Using the [SY81103 family](https://www.silergy.com/download/downloadFile?ftype=note&id=6044&type=product) 3 A IC ceiling, four energised windings at an assumed 46.5 Ω each draw about 0.43 A at 5 V. Reserving 0.50 A for logic leaves roughly 2.07 A for both servos before margin, or 1.47 A with 20% of the 3 A ceiling reserved. The actual converter's continuous capacity depends on cooling. Winding resistance, logic consumption and servo peaks need measurement. Neither the 12 V adapter rating nor a clean DRC establishes adequate motor power.

## Mechanical, copper and library details

- Face legend reads Team - LAZARUS. RUN = J2, B4 = J3. Three independent headers are labeled SERVO 1, SERVO 2 and SERVO 3. The supplied [Build Club graphic](libs/BuildClub.png) is single-color back silkscreen, approximately 17 × 11 mm. Verified reading direction in the underside render. Fine detail may merge during printing. The stored geometry in build/art.json is used by build/silk. Only rerun build/logo.py with OpenCV to reimport the artwork.

- 86 × 62 mm, 1.6 mm thick, FR-4 with two copper layers targeting 1 oz per side, 2 mm chamfers. Four 3.2 mm non-plated M3 bores at (4,4), (82,4), (82,58), (4,58) mm from upper left. Hole centres span 78 × 54 mm. The 86.1 × 62.1 mm Gerber plot bound includes the outline stroke.
- GND pours on both faces and a copper keepout under the antenna. VM5 uses 2.4 and 2.2 mm trunks, a 1.8 mm capacitor connection, dedicated 1.4 mm driver feeds and 0.9 mm to J2. C3_5V uses 0.8 mm, V3V3 0.4 mm and controls 0.25 mm. Minimum design clearance 0.20 mm. Vias 0.70 mm diameter, 0.35 mm drill. Recheck any changed path against actual copper weight, return path and load.
- [Organiser repository at the audited commit](https://github.com/pcbcupid/pcbcupid-hardware-library/tree/be98503f6d7ff7e765c072f400d04b3d41e73e23). Use the singular repository. The earlier plural repository has different conventions. Local combined library `libs/pcbcupid_symbol_lib.kicad_sym` contains 41 symbols. All 43 converted footprints loaded from `libs/pcbcupid_footprint.pretty/`. Retain licence, project `sym-lib-table`, `fp-lib-table`, `libs/ReGear.kicad_sym` and `libs/ReGear.pretty/`.
- U1 socket derivative `Glyph_C3.kicad_mod` rotates the organiser geometry 90° about the pad 28 reference and omits daughterboard mounting holes. Preserve the 2.54 mm pitch, 20.35 mm row spacing and 0.05 mm row stagger. Organiser pads 1–16 map to public pins 13–28, pads 17–28 to 12–1 descending. Never swap symbol or footprint independently. GM005 powered three-pin sensor differs from GEIN006 dry contacts. GM010 is excluded.
- Reference links for rechecking revisions and assumptions include [GLYPH pinouts](https://learn.pcbcupid.com/documentation/modules/glyph/glyph-esp32c3/pinouts), [GLYPH power management](https://learn.pcbcupid.com/documentation/modules/glyph/glyph-esp32c3/power-management) and [Espressif's ESP32-C3 schematic checklist](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c3/schematic-checklist.html). Obtain exact part data where markings permit. Generic kit references are insufficient to certify servo current or physical fit.

## Deliverables and evidence

| What to use | File / verified result |
|---|---|
| Transfer | [File hashes](reports/SHA256SUMS.txt) · [Assembly instructions](README.md) · [Design review](reports/Design-review.md) · [Generator sources](build/) |
| Editable sources | [Project](ReGearArm.kicad_pro) · [Schematic](ReGearArm.kicad_sch) · [PCB](ReGearArm.kicad_pcb) · keep the libraries and tables alongside them |
| Wiring and review | [Pin guide](assembly/Pin-guide.pdf) · [Schematic PDF](preview/Schematic.pdf) · [Layout PDF](preview/Layout.pdf) · [Fit sheet](preview/Fit-1to1.pdf) |
| Carrier preview | [Perspective](preview/ReGearArm.png) · [Top](preview/top.png) · [Bottom](preview/bottom.png) · [STEP](preview/ReGearArm.step). STEP shows the sockets. GD001, wires, screw hardware and external modules are absent. Check their clearances separately. |
| Bare-board exports | [Rev E fabrication ZIP](fabrication/ReGearArm-RevE-Gerbers.zip) · [Gerber and drill directory](fabrication/gerbers/) · [IPC-D-356 netlist](fabrication/ReGearArm.d356). Seven plot layers, job file and two metric Excellon files. No paste or stencil. |
| Assembly | [Kit BOM](assembly/BOM.csv) · [KiCad BOM](assembly/KiCad-BOM.csv) · [Stock](assembly/Stock-check.csv) · [All positions](assembly/Positions-All.csv) · [SMD positions](assembly/PickPlace-SMD.csv). SMD file deliberately contains only headings. All fitted parts are through-hole or socketed. Placement coordinates use mm from lower left, X right and Y up. |
| Electrical and routing evidence | [ERC](reports/ERC.txt) · [DRC and parity](reports/DRC.txt) · [Connections](reports/Connections.txt). At the 17 Dec 11:00 IST run, 22 routed nets, 83 numbered pads checked including unused ones, 133 orthogonal or 45° segments, 14 vias. All reported violation counts zero. |
| Library and parts evidence | [Library load](reports/Library-load.txt) · [U1 CSV](reports/GD001-pin-map.csv) · [Inventory audit](reports/Inventory-check.txt). All 28 U1 pad centres and drills checked, both six-pin rows verified, 27 footprints accounted for, 22 assembly anchors. |
| Fabrication evidence | [ZIP check](reports/Fabrication.txt) · [Drill report](reports/Drill.txt) · [PTH map](reports/ReGearArm-PTH-drl_map.pdf) · [NPTH map](reports/ReGearArm-NPTH-drl_map.pdf). 97 plated holes including vias and 4 non-plated holes. |

## How to resume without losing work

The original workspace is `/home/param/Downloads/pcb upid/ReGearArm`. The owner requested the `kicad-zero-error-pcb` skill throughout engineering work. On the original computer its instructions are in `/home/param/.codex/skills/kicad-zero-error-pcb/SKILL.md`. See [Linux toolchain](reports/Linux-toolchain.md) for provenance and dependencies. The private KiCad 9.0.9 install leaves system KiCad 6 unchanged.

```bash
cd "/home/param/Downloads/pcb upid/ReGearArm"
source "$HOME/.local/opt/regear-kicad9/env.sh"
kicad-cli version
python3 -c 'import pcbnew; print(pcbnew.Version())'
```

On another machine recreate the matching environment and verify library resolution first. The scripts use KiCad 9 Python bindings. A local compiled router helper may need rebuilding from `build/path.cpp` on a different platform.

The design opens directly in KiCad. For scripted rerouting in a separate copy, compile the included Linux routing source with `g++ -shared -fPIC -O3 build/path.cpp -o build/path.so`. Install NumPy, ReportLab and DejaVu fonts in addition to the KiCad Python environment for the generation scripts. No compiled helper is distributed.

1. Inspect current design files, latest reports, timestamps and history. Preserve a copy before regeneration. **The generation scripts overwrite design files.** Document any manual KiCad edits and reconcile them with generator sources first.
2. Library intake used `build/vendor/`, `build/cupid.py` and `build/glyph.py`. Avoid rerunning legacy library or revision migration scripts blindly. For a schematic change review `build/schematic.py` and `build/sch`. The latter regenerates the sheet, ERC, PDF and `build/nets.xml`. Check `build/parts.json` and UUIDs before board work.
3. Review `build/pcb.py`, `build/silk`, `build/route.py` and `build/signals.py`. Both `bash build/drc --place` and `bash build/drc` regenerate the board. Use placement mode only in a working copy during layout. Finish with full routing, zone fill, all-severity ERC and DRC, and schematic parity. Read the reports even if a script exits successfully.
4. Review `build/export`, `build/audit.py`, `build/crosscheck.py`, `build/stock.py`, `build/guide.py` and `build/check_fab.py` for relevant exports and audits. Regenerate dependent PDFs, BOM, stock counts, maps, renders, STEP, Gerbers, drills, ZIPs and any hashes after changes. Inspect the plots, orientation, silk and holes. Keep revision labels consistent.
5. Maintain this as a **cumulative handoff** after every process. Update the current sections first. `build/log` only appends a checkpoint. Include date, revision, completed work, evidence paths, failures, remaining questions and next action. Refresh copies of this file inside any full-project package before sharing.

## Process history

The entries below preserve earlier decisions and intermediate results. The current Rev E tables above supersede earlier pinouts. Keep new checkpoints in chronological order.

## 01 · Library intake complete
- Superseded Rev A was moved outside the project. Never order it.
- Verified the Git blob hashes of the [organiser archive](https://github.com/pcbcupid/pcbcupid-hardware-library/tree/be98503f6d7ff7e765c072f400d04b3d41e73e23). This is the singular repository name. It differs from the earlier plural repository.
- GD001 has 28 contacts, 2.54 mm pitch and 20.35 mm row spacing. The new symbol and footprint must be used as a pair. GM015 has four unique pins. GEIN006 switches are dry contacts, not GM005 modules.
- No Rev B files have been cleared for fabrication at this stage. Next check KiCad 9 compatibility and rebuild the schematic.

## 02 · Organiser library compatibility checked
- The organiser combined symbol library imports into KiCad 9 with 41 symbols. Kept the original file locally. Converted the newer footprint syntax and normalized non-electrical holes for KiCad 9. All 43 footprint files loaded.
- Cross-checked the combined and standalone pin maps for GD001, GM015, GM005 and GM010. See reports/Library-load.txt. The project socket derivative preserves the GD001 contact numbers, rotates the coordinate frame and omits the daughterboard screw holes.
- GM015 remains an external converter. Use its output only at the carrier. Next step is the parts-only schematic.

## 03 · Kit-only schematic complete
- ReGearArm.kicad_sch and preview/Schematic.pdf generated and visually checked. The 9.0.9 all-severity ERC reports zero errors and zero warnings. Exported the 22 connected nets before placement.
- J1 accepts regulated 5 V only. J2 is an F-F lead from the rail to GD001 VBUS. J3 isolates UART TX from the spindle at boot. Use kit jumpers. C1 and C2 are the two supplied 220 µF parts. R1–R10 use the ten supplied through-hole 10 kΩ resistors.
- All fifteen distinct GPIOs are allocated. Remove GD001 for programming. Verify boot with switches released. J10 shares BOOT and is intended as a spare. Proceed to placement, then routing.

## 04 · Placement verified
- The wire termination is a solder feature, so the schematic and board both exclude J1 from the component count. ERC ran again with zero violations.
- The 86 × 62 mm two-layer board has four 3.2 mm NPTH holes at (4,4), (82,4), (82,58) and (4,58) mm from the upper left. 2 mm corner cuts. USB faces the lower edge.
- Placement-only DRC passed with zero geometry and parity errors. 56 unrouted connections were expected at this point. Routing follows.

## 05 · Routing and initial DRC complete
- Corrected a J2 jumper clearance by orienting its power side toward the bus. Full DRC now reports zero violations, zero unconnected items and zero schematic parity issues. No exclusions.
- Ground pours on both sides, 2.4 mm and 2.2 mm load trunks, 1.4 mm stepper power branches and 0.25 mm control traces. Next review the copper, verify organiser pad mapping and generate fabrication files.

## 06 · Rev C schematic and inventory limits
- Updated the schematic and PDF. ERC passed. J4 is BASE and J5 is SPINDLE. Each header has 5 V and IN1 through IN4. J6 and J7 retired to preserve servo and switch references.
- Both existing ULN2003 drivers stay external. Return both grounds separately to GM015 OUT−, shared with J1 pin 2. Never operate without these wires.
- The stated inventory is a hard cap. At most two through-hole diodes were permitted. None used. No added capacitors or other parts. The PCB is being updated to Rev C.

## 07 · Rev C placement and routing complete
- Routed two five-pin stepper headers. Square pad at the left of each row carries regulated 5 V. Dedicated 1.4 mm 5 V branches. The PCB legend calls out the external ground returns.
- 131 routed segments, 13 vias, zero DRC violations, zero unconnected items and zero schematic parity issues. Next verify exports, contact mapping and inventory.

## 08 · Contact and footprint audit complete
- All 28 U1 centers and hole sizes match the rotated organiser GD001. Verified every J4 and J5 pin from the actual PCB. Each has exactly five contacts. See reports/GD001-pin-map.csv and reports/Inventory-check.txt.
- First renders exposed a potential ambiguity between the C2 polarity mark and the J1 ground label. Separate these and align the servo legend before packaging.

## 09 · Exports and stock reconciliation complete
- Moved the J1 GND marking above the round pad. Aligned S, + and G over the three servo columns. Reran ERC, full DRC, parity, pad and quantity checks. Regenerated fabrication data and previews.
- The two supplied 220 µF capacitors and ten 10 kΩ resistors are the only standalone passives. There are 31 male contacts on the carrier headers and a separate 28-pin pair of rows on the bare GD001 using the double strip. Check physical pitch and available strip length before cutting.
- assembly/Stock-check.csv covers all 33 listed items plus the two-diode exception. Zero diodes. assembly/BOM.csv separates kit IDs from unknown manufacturer codes. No SMT assembly.

## 10 · Pin guide and resistor review complete
- Printed guide at assembly/Pin-guide.pdf shows the board from above, left-to-right connection order, GPIOs and every resistor. Reviewed guide, schematic, five PCB layers and assembled carrier renders. Added plated and non-plated drill maps.
- R1–R4 make two 5 kΩ series paths. At the nominal 45 kΩ internal pull-up, each closed switch gives 0.33 V. Bench-test both switches after disabling native USB in firmware.

## 11 · Fabrication archive verified
- fabrication/ReGearArm-RevC-Gerbers.zip includes seven Gerber plots, one job and two drill files. Verified contour centerline, hole counts, M3 centers, revision, layer references and ZIP integrity. J1 is a pair of bare wire holes. The KiCad STEP library has no matching wire-body model. Pads and drills are present.

## 12 · Assembly and electrical review complete
- README.md contains the header cutting plan, wiring and startup procedure. reports/Design-review.md covers the library, switch thresholds, shared GPIOs and conditional power budget.
- Before fabrication verify actual header lengths, 2.54 mm pitch, capacitor dimensions and stepper labels. Before load testing confirm external ground continuity and 5 V polarity. Leave J3 open at boot. Remove U1 for USB.

## 13 · Rev C project package verified
- ReGearArm-RevC.zip contains the editable project, both local library tables, previews, assembly guide, inventory, fabrication ZIP, verification reports and this handoff. A clean extraction passed SHA-256 verification, all-severity ERC and full DRC with zero violations, unconnected items or parity issues. The nested fabrication ZIP passed integrity testing.
- No ordering or bench testing has taken place. This is a prototype package. The board makes no provision for additional parts beyond the stock list. The only stepper connections on the carrier are J4 and J5 with five pins each.
- Next physical checks are listed in README.md. Start with assembly/Pin-guide.pdf. Keep both external returns connected to the same buck OUT− as J1. Never apply 12 V to the carrier.

## 14 · 17 December 2026 · Rev C transfer
- Preserved the full project brief, physical pin map, inventory, remaining decisions and all checkpoints. Added generation sources and the original organiser library snapshot to the transfer ZIP. Temporary renders, caches and platform binaries stay local.
- Use the packaged sources for changes in a working copy. Verify the assembled hardware as described above before operating the arm.

## 15 · 17 December 2026 · Home switch review
- With a 10 kΩ series element and a typical 45 kΩ pull-up, a closed switch gives 0.60 V at 3.3 V. The input-low limit is 0.825 V. Measured margins under motor noise are still needed. The previous Rev C ZIP was verified before starting changes.

## 16 · 17 December 2026 · Rev D schematic
- Updated the schematic and PDF. R1 connects J11 to GPIO18 and R3 connects J12 to GPIO19. R2 and R4 removed. No connector changes. ERC passed. Reroute and audit next.

## 17 · 17 December 2026 · Rev D routed
- Initial R6 placement crowded R7 and R8 and clipped silkscreen. Spaced the four switch resistors evenly and repeated placement and routing. DRC and schematic parity now pass. No waivers. Generating manufacturing files and verifying switch nets next.

## 18 · 17 December 2026 · Rev D verification and exports
- Verified all eight resistor nets, all headers and the two spare resistors in the stock check. Reviewed the revised schematic and printable pin guide. Generated updated fabrication ZIP and drill maps, preview, STEP, placement data, BOM and reports.
- 27 footprints, 22 assembly locations, 81 numbered pads, 130 tracks, 13 vias, 94 plated and 4 unplated holes. ERC, DRC and parity pass. Verify real switch margins before motion.

## 19 · 17 December 2026 · Rev D transfer check
- ReGearArm-RevD.zip passed clean extraction, checksum, ERC, DRC, parity and fabrication ZIP tests. Rev C remains a separate archive. No additional parts, firmware or hardware tests. Continue with physical fit and both switch threshold checks in README.md.

## 20 · 17 December 2026 · Rev E decisions
- Preserve every assigned GPIO and omit the buzzer per the owner. The requested completion beep would need a switched channel and a shared or reassigned signal. Imported the supplied Build Club art as mirrored back silkscreen polygons. Retained the full Rev D archive.

## 21 · 17 December 2026 · Rev E schematic
- ERC passed. J4 and J5 gain GND at pin 6. Pins 1–5 and all servo assignments are unchanged. Servo 1, 2 and 3 now correspond to J8, J9 and J10.

## 22 · 17 December 2026 · Rev E routing and fabrication
- Placement and routed DRC passed. Both C1 and C2 centers are now at Y = 39 mm with positive on the right. 83 numbered pads, 133 segments, 14 vias. Silkscreen uses Team - LAZARUS and three numbered servo labels. Verifying previews and connector inventory.

## 23 · 17 December 2026 · Rev E visual and stock review
- Checked board front and back, schematic switch and driver connectivity and printable guide. Stock allows 33 male contacts for 11 carrier sections, assuming sufficient strip length, plus 14 F-F leads including two links. No new part types. Verify 5 V motor markings and the actual header lengths before ordering. Both J4.6 and J5.6 are GND. The external drivers no longer need individual wires to buck OUT−.

## 24 · 17 December 2026 · Team - LAZARUS transfer complete
- ReGearArm-RevE.zip passed extraction, checksums, all-severity ERC, DRC, parity and fabrication ZIP integrity. No hardware was ordered or tested. Next verify physical fit, logo printing limits, switch thresholds and loaded power margin.
