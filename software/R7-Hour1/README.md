# Lazarus · ReGear R7 control console

**Hour one** covers manual commissioning of the Rev E arm with the J8 MG995 lift, two external ULN2003 drives and four contacts. It includes an offline simulator and an interactive model based on your 168 CAD meshes. The simulator works without the controller, internet, Node.js or ROS 2 once Python dependencies are installed.

## Run it on Windows

Open **Start Simulator.cmd**. The local site is [http://127.0.0.1:8767/](http://127.0.0.1:8767/). On a fresh copy, run **Setup.cmd** with Python 3.12 or uv and internet access first. Use the extracted folder, not the ZIP viewer. Keep the console window open. Ctrl+C stops a foreground server.

1. Confirm **Simulator**. Tap an arrow to start. Hold for a longer move. Switch between Small, Normal and Large as needed.
2. Choose **Loosen** or **Tighten**. The simulator starts with the screwdriver fitted. If you change the test switches, choose **Fit screwdriver** to reconnect it. After moving the lift, choose **Level arm** before turning sideways.
3. Watch **Your steps**. Each completed motion appears automatically. Press **Finish**, name the routine, edit the labels and select **Save routine**. Optional microphone buttons use browser speech recognition where supported. Your browser may send audio to its speech service. The local server stores text only.
4. Open **Saved routines** to see the steps, download a JSON copy or preview the simulated movement. Preview is visual only. It never commands a physical motor.
5. Press **Stop** or Escape to stop motion. **Reset** clears simulator faults without deleting the draft. Clear discards only the current draft, after confirmation. The keyboard and touch controls work in the local browser on this computer.

## Tool dock and two-screw demo

Use **Drop tool** to return the mounted tool to its own stand. Then **Take gripper** or **Take screwdriver**. Returning the gripper and taking the driver again is required for screw work. The first driver dock is at +80 degrees, the gripper at -45 degrees. The second driver at +100 degrees is outside the simulated ±90 degree travel. Tool exchange animates placement at the dock and a change of attachment. The T-key slide, locking mechanism, physical tool ID, grip and collision clearance remain unverified.

### Gear repair demo

Choose **Repair motor** with Follow arm enabled. The aligned motor stays in place while the arm removes both screws, changes tools and lifts the upper housing by its sides. The red gear goes to the 51° nest. The arm collects the green gear from a second, already-open motor on the 38° shuttle and seats it in the first motor. It refits the housing and both screws. A complete repair records 18 actions and takes about 64 seconds. Load fresh motors resets the simulated parts and keeps recorded steps.

The dock supports the tool before release. The empty wrist sweeps 5.4° at constant lift while the spindle counter-rotates to keep the orange key aligned with the translucent receiver. Pickup reverses that path. In the repair sequence the wrist goes directly between docks at clearance and keeps the gripper through the entire gear exchange.

This is an animation with assumed jaw travel, spindle fit, a prepared donor and adjusted fixture positions. The curved slide is an approximation. Actual T-slot clearance, latch release, gear mesh and housing grip require measurement. There is no physical repair command.

### Automated demo

Choose **Disassemble** in the simulator. The preprogrammed sequence in [workcell.py](workcell.py) removes A, deposits it in the H09 screw tray, repeats for B, returns the screwdriver, collects the gripper, lifts the cover and sets it on the teal pad. **Reassemble** retrieves the cover, changes tools, and retrieves and drives each screw. The arm can continue from a completed manual step. The first motor stays fixed throughout either operation. **Follow arm** changes the 3D view during the job. Disable this to orbit freely. A complete cycle takes about one minute.

For manual operation, select **A**, **Unscrew**, then **Drop A in tray**. Repeat for B. Choose **Drop tool**, **Take gripper**, **Pick up cover**, then **Drop cover**. To install the lid again use **Pick up cover** and **Replace cover**. Swap back to the screwdriver and choose **Screw** for each fastener. A held part must be placed before changing tools or using the free controls. Free spin only turns the bit.

A completed automated job adds separate editable actions to the current draft. Use **Finish** to save them. Stop, loss of the browser heartbeat or unexpected tool contact changes cancel the current job. Interrupted jobs add no steps. Reset loads a fresh assembled motor and keeps the existing draft. Settings → Motor position switches between the original CAD placement and the aligned demo placement when the motor is fully assembled.

**Simulation assumptions.** The source mesh is a solid motor with screw heads only. The removable upper housing, wide jaw motion, gear insert, tray pockets and threaded shanks are illustrative. The sequence assumes a releasable magnetic pickup, four turns over 4.8 mm, and a working gripper. None of those details has been measured or verified on the physical machine. The simulated timing is accelerated. The board rejects these operations.

### Why the demo uses an adjusted fixture

For the first flat VIGOR motor, CAD parts 148 and 149 are at X 92 and Z 0.907 ± 6 mm with top Y 43.2 mm. The yaw pivot is X −60 and Z 0.907 mm. Both screws are at radius 152.12 mm. Assuming the driver uses the same P09 seat as the gripper, the level tip is at Y 59 mm. The 170 mm parallelogram couples radius and height. At the screw heads its tip radius is 4 + √(170² − 15.8²) = 173.26 mm. Wrist spin cannot correct this difference.

Moving fixture parts 137–149 outward along X by √(173.26² − 6²) − 152 ≈ 21.16 mm aligns both nominal centres at roughly ±1.98 degrees. This leaves just 0.34 mm between the outer rail end and the deck edge. The simulated shift does not relocate mounting slots or validate attachment. Check with an adjustable mock-up, actual bit seating, and full approach and retraction before committing to any change. Lifting 5 mm from contact also moves the bit roughly 0.39 mm radially. The second motor is unchanged.

The server automatically creates **routines.sqlite3** beside server.py. Completed actions survive reloads and restarts. The simulator, monitor and bench have separate libraries. Anyone using the same local console can read saved routines. Back up the database before moving the project. Routine names and step labels are editable on Finish. Each action includes commanded start and end positions, a signed increment, and observed elapsed time. A held button groups repeated increments into one step. A failed or interrupted increment is excluded. A reset, restart or manual interruption can leave a discontinuity between recorded positions. These are teaching records, not validated motion programs.

[Operator reference](commissioning/controls.md) · [Switch log](commissioning/switch-checks.csv) · [Profile worksheet](commissioning/profile.csv)

The simulation assumes 16,384 yaw half-steps and 4,096 spindle half-steps per turn, 1500 µs level and 0.05° lift per µs. The tool model illustrates shaft rotation. It does not solve cam movement or gear contact. The switch controls and staged simulated home are synthetic. Board mode shows a static CAD reference and commanded values only. No encoder, force, position, torque or screw verification is implied.

## Controller setup

**No automatic flashing. No movement on boot.** This project uses Arduino CLI and Espressif Arduino core 3.3.11, generic ESP32-C3 with CDC on boot disabled. Confirm the GLYPH board, flash size, installed parts and actual wiring before using any binary. The installed project has compiled output in build. A clean source copy deliberately excludes all local credentials and binaries.

- Compile diagnostics with `.venv\Scripts\python.exe build_firmware.py`. This creates local Wi-Fi credentials in firmware/R7Controller/LocalKeys.h on first build. Keep this file, the local build directory and credentials private. The SSID is Lazarus-R7. The password is the local R7_PASSWORD value. The command token stays on the backend and controller.
- Follow the Rev E carrier instructions in the original project under pcb_design/README.md. Program only off-carrier with USB disconnected before insertion. Verify regulated 5 V at J1, J3 open during every boot/reset, J9/J10 unused, switches released at startup. USB shares GPIO18/19, TX shares GPIO21. J2 does not isolate motor power. A reset with J3 connected can pulse the spindle before firmware starts.
- Start with the lift supported and all actuator loads disconnected with power off. Connect to the board access point and open **Monitor Board.cmd** on the same PC. The browser uses port 8768. The controller status page is also available at http://192.168.4.1/ on its Wi-Fi. The monitor has no command token and cannot issue a stop or move. Verify each input ten times, checking actual switch polarity and voltage at the controller. A set bit means a low electrical level. Base home, lift home, seat and ID use bits 0–3 respectively.
- **Supervised Bench.cmd** uses port 8769 and requires explicit confirmation. It is for supported unloaded bench testing only. Both firmware variants ship with motion locked. The bench variant compiles using `.venv\Scripts\python.exe build_firmware.py --bench`. The measured settings in firmware/R7Controller/Profile.h must be configured and recompiled for actuation. Never import the simulation limits. Homing is separately disabled until the home profile is measured and enabled. The sum of all worst-case yaw home step times plus debounce and margin must fit the 5 s coil limit.
- Arming a calibrated bench applies the starting servo pulse immediately. The hardware heartbeat expires after 1.2 s. Stepper coils release after jogging and homing. Lift PWM can stay active after a stop. Position estimates can be lost when holding torque is removed. Inspect and re-reference after any uncertainty. No software button replaces independent drive isolation, restraint against gravity or guarding. Do not run unattended. No physical safety functions or live movements have been validated.

| Rev E function | Header | GPIO |
|---|---|---|
| Yaw | J4 | 0, 1, 3, 4 |
| Spindle | J5 | 5, 6, 7, 21 via J3 |
| Lift | J8 | 10 |
| Home contacts | J11, J12 | 18, 19 |
| Seat and ID | J13, J14 | 2, 8 |

## Development

The server binds to loopback only. GET /api/state reads status. POST /api/command requires the local Origin, X-R7, per-tab identifier, boot identifier and next sequence. Stop bypasses stale sequence checks and pending reads. The browser has no arbitrary endpoint or pin command. The backend talks only to the controller's fixed local address. The simulator has no hardware transport.

From PowerShell in this folder

```powershell
.\.venv\Scripts\python.exe check_setup.py
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe examples\fault_drill.py
npm.cmd ci --no-audit --no-fund
npm.cmd run build
# In an isolated test copy with an empty draft, run in a separate terminal
.\.venv\Scripts\python.exe server.py --port 18771 --no-browser
# In the first terminal
node tests/browser.cjs
node tests/tools.cjs
$env:R7_TEST_PORT="18771"
node tests/cycle.cjs
```

The browser test uses Edge, changes simulator state and saves screenshots under .tools. The production viewer is already bundled. Use Node only for editing src/arm.js or running the browser test. The original assembly remains untouched. ROS 2 installation is deferred. No ROS service is required or started. Physical routine replay, automated screw cycles, vision and batch operation are outside this release.
