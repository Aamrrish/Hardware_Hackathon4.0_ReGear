# Lazarus R7 · Rev E controller

Use **R7Controller/R7Controller.ino** in this project for the paired Wi-Fi console. Keep Profile.h, Repair.h, RepairMotion.h and the private LocalKeys.h beside the sketch. If you extracted a clean source ZIP, run `python build_firmware.py` from the project root to generate LocalKeys.h and compile. Keep this file private. ESP32 Arduino board package 3.3.11 and Arduino CLI are required for that command.

For Arduino IDE without the Python project, open **R7Standalone/R7Standalone.ino**. It contains the same code and settings in a single sketch. Fill in the two empty credentials at the top, using a unique Wi-Fi password of 12–63 characters and a random 40-character hexadecimal token. The blank standalone copy keeps the access point off. If using the PC controller, match both values to your local LocalKeys.h. Regenerate the standalone file with `python export_ino.py` only after saving your edits elsewhere. Regeneration intentionally clears credentials.

## First upload and wiring

Use ESP32C3 Dev Module with USB CDC On Boot disabled. Program the GLYPH off the carrier. Disconnect USB before fitting it. Firmware releases USB Serial/JTAG on 18/19 and UART TX on 21. There is no serial monitor output. Use the physical BOOT/reset sequence off the carrier to enter download mode again if necessary.

The table uses **KiCad pad numbers**. Match the silkscreen and actual pad numbers. The physical left-to-right order depends on the rotation of the header.

| Rev E header | Pad numbers in ascending order |
|---|---|
| J1 | 1 regulated +5 V, 2 GND. Never apply 12 V directly. |
| J2 | 1 motor 5 V rail, 2 GLYPH VBUS. Removing J2 leaves the motor rail live. |
| J3 | 1 GPIO21, 2 B4. Keep open through every reset. |
| J4 base ULN2003 | 1 +5 V, 2–5 GPIO 0 / 1 / 3 / 4, 6 GND |
| J5 tool ULN2003 | 1 +5 V, 2–5 GPIO 5 / 6 / 7 / 21 via J3, 6 GND |
| J8 MG995 lift | 1 GND, 2 +5 V, 3 GPIO10, 50 Hz PWM |
| J9 / J10 | Leave empty. GPIO20 and GPIO9 are inputs. |
| J11 / J12 | 1 yaw home GPIO18 via R1 / lift home GPIO19 via R3, 2 GND |
| J13 / J14 | 1 seat GPIO2 / tool ID GPIO8, 2 GND |

Follow the carrier startup procedure in the project’s pcb_design/README.md. Support the arm against gravity, begin with actuator loads disconnected and keep J13/J14 open at reset. Verify GPIO21 low before bridging J3. UART boot activity can occur before setup or on unexpected reset. Firmware cannot remove that hazard. Provide independent power isolation. The Wi-Fi stop releases stepper coils and retains the last lift pulse when PWM is attached. It does not remove power.

## Three separate builds

| Build from software/R7-Hour1 | R7_BENCH | R7_REPAIR | Capability |
|---|---|---|---|
| `python build_firmware.py` | 0 | 0 | Read-only GPIO diagnostics, motion code excluded |
| `python build_firmware.py --bench` | 1 | 0 | Calibrated unloaded manual jogging, optional homing |
| `python build_firmware.py --repair` | 1 | 1 | Supervised measured waypoint control, manual jog disabled |

Commands compile only. For the standalone IDE sketch, set the two mode defines at the top. Leave both at zero until diagnostics pass. With credentials configured, join **Lazarus-R7**, open http://192.168.4.1/ and check each switch individually. Status at /v1/status includes raw and debounced masks. Bits 0–3 mean yaw home, lift home, seat and ID. A set bit means a low pin. settled must become 15. Verify the home voltages on the controller side of R1 and R3. Record independent results in commissioning/switch-checks.csv.

## Physical calibration

1. Record actual pulse range, supported start pose, travel limits, direction, switch wiring and driver identity in commissioning/profile.csv. Copy verified values to Profile.h. Confirm J8 motion and both ULN2003 phase orders separately. A command position is an estimate. The board has no position feedback on the lift or steppers.
2. Verify clearance, directions, release distances, budgets and stage times with mechanical support before enabling HOME_ENABLED. Validate repeated homing unloaded. Never use the simulator's shift, angles, turn counts or timings as physical calibration.
3. For service, the wrist must begin at a reproducible, manually verified zero with no tool. The profile assumes the two seated tools report opposite ID levels. The board has no separate jaw or magnet actuator. A physical gripper cam driven by the spindle and a passive pickup/release mechanism must be demonstrated. If the tool spins instead of gripping, cannot hold with coils released, or needs another actuator, leave service locked.
4. In Repair.h fill each row with measured absolute base half-steps from home, lift pulse in microseconds, absolute signed spindle half-steps from its indexed zero, and duration in milliseconds. Check the complete path, then mark only verified rows true. The shipped 85 rows include initial screwdriver pickup, the 18 repair actions and parking. The donor is already open. Mark MECHANISM_VERIFIED only after checking tool retention, engagement, clearance, approach and retraction, and the electrical budget under load.
5. TRAVEL requires clearance. VERTICAL moves only the lift. SLIDE coordinates the base and wrist at fixed dock height and checks the new tool after settling. ACTUATE permits a spindle turn with lift feed. TRANSFER permits a vertical release or pickup at the tray. It cannot command a missing magnet or verify a screw. Use intermediate rows for measured paths that need more than one segment. Preserve the correct tool, total travel, clearances and thermal limits. Do not split a move merely to defeat a thermal cutoff. A 6 ms half-step and the 5 s coil cap allow at most 724 half-steps per fully timed segment with the current margins. Long rotations and transfers may require mechanical changes. A route with any unverified or out-of-bounds row stays locked.
6. Run the matching **service_console.py** on Windows only for a supervised, verified setup. It checks the firmware variant, waits for explicit ARM and HOME, and requires NEXT followed by the displayed number for each point. Inspect actual engagement before confirming. Escape requests stop. A fault requires inspection and a controlled restart. A completed route is a record of commanded positions only. The Arcade remains simulator-only for the automatic demo. Never run the service client and Arcade bench as concurrent operators.

## Validation

`python verify_pcb.py` checks the schematic using KiCad CLI, compares PCB pad nets and the project GLYPH pin CSV to Profile.h. It needs the original pcb_design directory. `python -m unittest discover -s tests` includes a mock C++ waypoint test with synthetic positions when g++ or Visual Studio 2022 C++ is available. This does not verify physical wiring, current, collision clearance or mechanical calibration.

Sources include the project Rev E schematic and layout, [Espressif GPIO documentation](https://docs.espressif.com/projects/esp-idf/en/stable/esp32c3/api-reference/peripherals/gpio.html) and [Arduino-ESP32 LEDC documentation](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/ledc.html).
