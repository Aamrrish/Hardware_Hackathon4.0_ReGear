# Lazarus | ReGear R7 software plan

The arm is assembled per the owner. Rev E wiring and R7 mechanics are the working assumptions until checked against the build. Hardware test results are still open.

## First milestone | See the arm without moving it

Build one Arduino C++ project for GLYPH ESP32-C3. Start with a diagnostics-only build that excludes motion commands, servo PWM and step generation. Use a password-protected local Wi-Fi access point serving a phone-friendly read-only page. No router or cloud required. Show uptime, reset reason, firmware version, connection freshness and raw and debounced switch states. Mark stale readings offline.

Check the installed wiring against [the pin map](../pcb_design/reports/GD001-pin-map.csv) and follow [carrier startup instructions](../pcb_design/README.md). Program off-carrier. Keep actuator power disconnected for this test. Keep J3 open, J10 empty and switches open at reset. USB shares the home inputs and UART TX shares a spindle phase. A firmware delay cannot suppress ROM activity.

| Connector | GPIO | First check |
|---|---|---|
| J11 base home | 18 | Press and release by hand |
| J12 lift home | 19 | Press and release by hand |
| J13 seated | 2 | Compare empty and seated |
| J14 identity | 8 | Record each tool with seat asserted |
| J4 base | 0,1,3,4 | Outputs low after initialization |
| J5 spindle | 5,6,7,21 | Outputs low after initialization |
| J8 lift | 10 | PWM off |
| J9 auxiliary | 20 | PWM off until function confirmed |

Pass when each switch changes only its own indicator for ten press/release cycles, returns to baseline, and meets the electrical checks in the carrier README. Verify a restart returns to idle and a disconnected phone shows stale data. Record actual polarity and tool identity mapping. One ID bit distinguishes at most two classes while seated.

## Build order and acceptance tests

1. **Manual control.** Add explicit arm/disarm and bounded single-axis jogs. Test unloaded with mechanical support. Use a nonblocking scheduler so stop, disconnect, switch events and deadlines are serviced during every move. Reject overlapping commands and stale retries. Verify direction and measured travel for each axis. Establish how to hold a loaded lift before enabling loaded tests. A browser stop depends on connectivity. Keep independent power isolation accessible.
2. **Homing.** Establish lift clearance first. A servo command gives no measured angle, so validate the initial pose and approach range before enabling automatic lift movement. Seek, release and slowly re-approach each reference with time and travel limits. Fault on stuck or missing switches. Repeat five times and record physical alignment spread against fixture clearance.
3. **Teach stations.** Record measured values in stations.csv. The [assembly guide](../others/ReGear-R7-Assembly/src/assembly-guide.js) shows 18-to-72 yaw gearing and 18-to-36 lift gearing. If the stepper output takes 4096 half-steps per turn, yaw takes roughly 16384 per turn. Verify experimentally. Record lift pulse widths directly. Check reach at each screw and nest, including any manual shuttle repositioning. Reject incomplete profiles. Store validated calibration with a version and checksum.
4. **Dry run.** Move above each fixture with no workpiece, one confirmed step at a time. Require clearance before yaw and correct seat and ID before tool use. Verify three passes without contact or drift. Recheck reference if holding torque is removed.
5. **Supervised service.** Home, collect driver, loosen each captive screw, exchange tools, park lid, move worn gear to its nest, install donor, replace lid, retrieve driver, tighten each screw and park. Confirm grip, gear seating and tightening manually. The four switches cannot measure these. Test each operation separately before chaining.

## Firmware boundaries

Keep pin assignments in one board profile. Separate input filtering, motion scheduling, calibration storage, sequence logic and web transport. Only the controller can authorize motion. Start disarmed on every boot. Require a fresh operator command after reset or fault. Never resume an interrupted job automatically.

Run host tests for missing calibration, stuck home, wrong tool, lost seat, motion timeout, link loss and reset mid-cycle. Reject new movement on fault, apply the tested axis-specific hold or stop response, record the reason and invalidate uncertain positions. Require inspection and re-homing before continuing.

## Existing code review

Use [course examples](../pcb_design/course/sketches/) as references. The [capstone](../pcb_design/course/sketches/09_regeararm_capstone/09_regeararm_capstone.ino) starts a cycle from setup, blocks during moves, discards tool ID, assumes an AUX function and uses unverified coordinates. Its sequence omits explicit worn-gear removal and lid retrieval. Keep it off the assembled arm.
