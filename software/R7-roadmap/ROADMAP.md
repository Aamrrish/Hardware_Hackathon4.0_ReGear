# Lazarus · ReGear R7 software build plan
19 December 2026 · Rev E carrier · one MG995 lift servo · two 28BYJ-48 steppers · local operation

**First deliverable** — With a supervisor present, approach one marked screw on a clamped VIGOR BO motor, loosen it by a bounded amount, retract, park and record the operator’s inspection. Start with a dummy screw and a manually fitted driver. Keep the first fixture and tool fixed. Only expand after proving that the bit reaches and can turn the fastener without slipping.

[Check the geometry](reach.html) · [Open the existing 3D assembly](../../others/ReGear-R7-Assembly/index.html) · [Record bench trials](trials.csv) · [Original bring-up plan](../PLAN.md)

## 1 · Make the reach decision first

The CAD names the specimens **VIGOR BO motors**. Confirm that “Viva” refers to these specimens before making a jig. The files show two specimens of the same type. A multimeter will need its own measured fixture, exact model/revision and service procedure. Assume one existing laptop or phone and interpret the three headers as servo connections. No paid server, internet dependency, vision controls or image pipeline are planned.

**Why this matters.** The base turns, the lift traces an arc, and the wrist spins the tool. The wrist cannot move the tip towards the pedestal. At a particular height the tip has a constrained radius. Two apparently nearby screws can require different part placement. Even a reachable endpoint can have a bad insertion path.

### CAD check, in millimetres

From [the 168-part assembly data](../../others/ReGear-R7-Assembly/tmp/assembly-data.json), with Y up and the deck top at Y = 19. The [assembly guide](../../others/ReGear-R7-Assembly/src/assembly-guide.js) describes the linkage, tools and H02 sliding shuttle.

| Feature | CAD observation | Inference |
|---|---|---|
| P02 yaw centre | X = −60, Z = 0.907 | Measure all working radii from this axis |
| Long pivots and spindle | Shoulder X = −86, wrist X = 84, spindle X = 114 | 170 mm links, net offset −26 + 30 = 4 mm |
| Both BO fixtures | First pair X = 92, Z = 0.907 ± 6, screw top Y = 43.2. Second pair rotated about 38° | Both pairs are about 152.12 mm from yaw, 24.2 mm above the deck |
| Driver seating assumption | Mounted gripper P09 centre Y = 119. Docked driver P09 centre Y = 85, exposed bit bottom Y = 25 | If the receivers seat alike, level bit tip Y = 119 − (85 − 25) = 59, or 40 mm above deck |

For an ideal parallelogram near horizontal, with angle θ above level, radius = 4 + 170 cos θ and tip height above deck = 40 + 170 sin θ. At the screw top, predicted radius = 4 + √(170² − (24.2 − 40)²) = **173.26 mm**. Predicted tool centre is **21.15 mm outside** the screw circle. This estimate assumes an aligned driver and identical receiver seating. No physical measurements were supplied. It is a reason to check the jig, never a motor command or a drilling dimension.

### First bench session

1. Isolate power, support the arm against gravity and use a blunt alignment pin with the same stick-out as the bit. Do not force the servo or gears. Check the real linkage dimensions, receiver orientation, bit profile and mounting depth. Measure all heights from the same deck surface.
2. Mark the screw centres on a paper or scrap template. Measure yaw-axis to screw radius, screw height, and level tip height. Enter them in [the calculator](reach.html). Check the predicted tip path against a supported physical mock-up through approach, engagement, screw rise and retraction. Include the tool body, wiring, tray, shaft, dock walls and clamp.
3. If it misses, test an adjustable fixture with positive stops on scrap first. Try moving the specimen radially, changing its height or indexing it between screws. Check deck-edge clearance. H02 is a slide with no confirmed actuator or position sensing. Treat any index change as an operator step with motion inhibited. Recheck every target. If simultaneous alignment fails, design a guided compliant driver, indexed fixture or an additional axis before expanding software.
4. Separately establish screw breakaway torque, required axial preload, thread travel and bit fit on a sacrificial sample with a suitable gauge. Compare to measured spindle capability without deliberately stalling the motor. If the driver slips or cannot loosen a real screw, demonstrate alignment only and resolve tooling. A slow motor or more steps cannot guarantee torque.

## 2 · Implementation choices

| Option | Best use | Expected result | Limitation |
|---|---|---|---|
| Fixed station recipe | Fastest demo on one fixture | A reviewed sequence ships with firmware. Calibration stays separate | Every new fixture requires physical validation |
| Browser teach and replay | Best fit for multiple products | Jog, capture named stations, add actions, preview, dry-run and approve revisions | Repeats intended moves and needs repeatable loading |
| Verified replay with feedback | Best accuracy path | Add output-joint sensing, fixture and process confirmation, then reject bad cycles | Requires sensor mounting, I/O, calibration and a hardware safety review |
| ROS 2 on the laptop | Planned from day one for 3D, collision tests, logging and integration | Visualize the same jobs and coordinate other devices | Adds engineering time. Software cannot remove backlash, flex or inaccessible geometry |

**Recommendation** — Build fixed jobs, teaching and feedback in sequence. Start the [ROS 2 track](ROS2.md) at the same time as the controller, using a mock arm first. Use the same controller, job representation and validation for every path. A taught point and a hand-entered point with identical values have the same physical accuracy.

### Controller and host

- **ESP32-C3, Arduino C++** owns step timing, servo PWM, limits, position validity, job execution and fault handling. Pin the tested Arduino-ESP32 version and exact GLYPH flash/board settings after confirming the module. Build a diagnostics target with actuator code excluded. Add a separate motion target only after checks. No movement from setup, network connect or restored state.
- **Local web interface** starts as a small HTML/TypeScript page served by the controller over a password-protected [Wi-Fi access point](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/wifi.html). One authenticated operator holds an expiring control lease. Other sessions observe. Serve same-origin requests, check request origin, use a per-session token, prohibit public exposure and reject stale commands. No browser controls real-time pulses.
- **One laptop for teaching and 3D** can later serve the larger Three.js assets, hold a SQLite recipe/history database and proxy the same protocol over local Wi-Fi. A single Python/FastAPI process is enough. Keep a small diagnostics page on the device. Export versioned JSON for portability. The laptop or phone remains connected during supervised work.
- **Storage** uses [Preferences/NVS](https://docs.espressif.com/projects/arduino-esp32/en/latest/tutorials/preferences.html) for small, versioned calibration records with integrity checks, two slots and verified readback. Keep live counters in RAM. Commit settings only when disarmed. Load one bounded, validated recipe into RAM. Store logs and recipe revisions on the host. Reject partial uploads and stale calibration references.

### Pin and startup contract

Source of truth for this design is the [Rev E schematic](../../pcb_design/preview/Schematic.pdf), [GPIO map](../../pcb_design/reports/GD001-pin-map.csv), [stock list](../../pcb_design/assembly/Stock-check.csv), [electrical review](../../pcb_design/reports/Design-review.md) and [carrier startup instructions](../../pcb_design/README.md). Confirm the physical revision and wiring before energizing.

| Connection | GPIO | Build decision |
|---|---|---|
| J4 base via ULN2003 | 0, 1, 3, 4 | Yaw half-steps from a repeatable reference |
| J5 spindle via ULN2003 | 5, 6, 7, 21 via J3 | Relative turns for driver, bounded cam stroke only after checking the mechanical coupling |
| J8 MG995 | 10 | Only lift servo. Use calibrated pulse widths and slew limits |
| J9 and J10 | 20 and 9 | Empty. No AUX commands. GPIO9 shares BOOT |
| J11 / J12 | 18 / 19 | Base and lift home, shared with native USB. Disable USB Serial/JTAG and verify pull-ups |
| J13 / J14 | 2 / 8 | Seat and one tool-class bit. Both are strapping pins. Record actual switch truth table |

- Follow the board instructions for off-carrier programming. No USB while installed. J1 takes regulated 5 V only. J2 leaves motor power live when removed. Support the lift, disconnect loads with power off for diagnostics and keep switches released and J3 open at startup. **Fit the manual driver only after startup under a reviewed safe setup procedure** if it closes the seat switch. If this requires entering an energized workspace, provide independent actuator isolation first.
- [Espressif’s datasheet](https://documentation.espressif.com/esp32-c3_datasheet_en.pdf) and [GPIO reference](https://docs.espressif.com/projects/esp-idf/en/stable/esp32c3/api-reference/peripherals/gpio.html) explain the boot and USB conflicts. GPIO21 is UART TX. Suppress serial logging, verify the line low, and follow the documented J3 procedure only under supervision. An unexpected reset with J3 linked can pulse the spindle before firmware starts. A startup delay cannot fix this. Require a reviewed default-off hardware inhibit or redesign before unattended use.
- The four inputs cannot confirm screw removal, thread seating, grip, part presence or continuous angle. With the tool seated, one bit identifies at most two classes. A second driver bit requires independent verification. No spindle index is documented. Do not assume the T-key returns to docking orientation after spinning.
- The [course capstone](../../pcb_design/course/sketches/09_regeararm_capstone/09_regeararm_capstone.ino) starts a cycle at boot, uses blocking moves, assumes an auxiliary servo, ignores the tool ID and contains unverified coordinates. Its initial lift variable can skip the first homing move. Reuse the phase table only after checking winding order. Keep the sketch off the assembled arm.

## 3 · What to code

| Proposed module | Responsibility | First test |
|---|---|---|
| firmware/board_rev_e | Pin profile, startup, reset reason, monotonic clock, build flags | Cold start with zero generated pulses |
| firmware/inputs | Raw and debounced contacts, expected polarity, edge timestamps and contradictory states | Ten presses and releases per switch, one input changes each time |
| firmware/motion | Independent stepper phase counters, acceleration bounds, servo ramp, time and travel budgets | Mock clock tests then supported unloaded single-axis jog |
| firmware/supervisor | Arming, references, clearance, lease, per-axis stop/hold, watchdog, faults | Stop or link loss during every motion type |
| firmware/jobs | Typed instructions, preconditions, limits, calibration binding, single-step and run | Reject missing values, wrong tool, unsafe sequence or bad version before movement |
| host/api and web | Control ownership, station capture, recipe editor, estimated pose and audit history | Refresh or duplicate request cannot repeat a turn |
| sim and tests | Fake board, replay recorded events, CAD kinematics, collision envelopes | Compare predicted and measured tips at clearance and contact |

Use the [hardware timer API](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/timer.html) for bounded phase scheduling and [LEDC](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/ledc.html) for the calibrated servo signal. Keep interrupts short. No network, logging, storage or blocking waits in the motion path. Benchmark worst timing under Wi-Fi traffic. A missed deadline faults the job without a catch-up burst. Start with one moving axis at a time.

**State machine** — BOOT → DISARMED → ARMED_UNREFERENCED → HOMING → READY → JOG or DRY_RUN or RUN → READY. Only bounded commissioning moves are allowed before referencing. WAIT_FOR_CHECK blocks the next action. A stop, timeout, stale lease, contradictory input, lost tool, invalid position or reset cancels future actions. Enter a latched fault or boot disarmed, invalidate uncertain positions and require inspection, explicit acknowledgement, re-arming and re-homing. Never resume a partially completed spin. Do not drop lift power blindly. Validate an axis-specific stop and gravity restraint under load. A software stop is operational only.

**Homing** — Establish a known, supported lift pose before enabling PWM. Confirm low-risk travel direction manually. Approach the lift reference within a proven window, back off until released, then re-approach slowly. Confirm clearance before yaw. Repeat for yaw with travel and time limits. Detect stuck open and stuck closed switches. A lift switch confirms a reference only at its trip point. A commanded pulse does not prove clearance. Require operator verification until independently sensed. Re-reference after lost holding torque or uncertain motion.

### Minimal protocol

- GET /v1/status returns boot ID, firmware, calibration revision, mode, active step, raw and filtered inputs, homing validity, **commanded** yaw and lift, tool class, faults and data age. Mark stale displays offline. Never render a successful movement solely because a request was accepted.
- POST /v1/lease and a periodic heartbeat manage single-writer ownership. POST /v1/commands accepts a bounded jog, home, capture, dry run, run, confirmation or disarm. Use boot ID, lease ID, monotonic sequence, job ID, step ID and expiry. Cache previous results. A duplicate gets its prior result. Reject old IDs, concurrent jobs and mismatched revisions.
- POST /v1/stop has priority over ownership and normal queues for authenticated local operators. The controller handles hardware inputs and timeouts autonomously. Use status polling first, then WebSocket telemetry if useful. Tune heartbeat and stopping distance from measured latency and coast. Test background tabs, power interruption, double taps and reconnects.
- POST /v1/jobs stages an entire versioned job while disarmed. Validate schema, finite ranges, maximum count, cumulative spindle travel, tool, station, fixture, calibration, action order, deadlines and safe end state. Safety constraints reside in firmware. No arbitrary code, raw pin writes or infinite loops.

### Teach once, replay a reviewed job

1. **Set up** a keyed jig, specimen revision, tool, calibration and operator. Home and choose Teach. Inhibit execution if the fixture, tool or calibration changes.
2. **Jog** using small finite increments with release-to-stop and a short renewable lease. Only permit yaw on a validated clear path. Capture the controller’s settled commanded setpoints after completion. The existing hardware cannot record hand-guided motion. Never replay touch durations or packet timing.
3. **Capture** named approach, work and retreat points, final approach direction, allowable speeds, required switch state and any manual checkpoint. Store spindle action separately as signed half-steps with a maximum duration, applicable tool and expected result. Keep the original [stations.csv](../stations.csv) as a seed. All nine rows are unverified. Add screw_2, tool offsets, fixture index and calibration IDs.
4. **Edit and preview** a timeline. Collapse exploratory jogs into named moves. Keep required clearance and inspection steps locked. Simulate every transition, then do a raised dry run and single-step test. An instructor approves an immutable revision after successful trials. Re-teaching creates a draft.
5. **Replay** one supervised unit at a time. Record timestamps, outcome, intervention, material and fault reason. Show separate states for command completed and result verified. Each new part requires confirmation of loading and correct fixture. After uncertainty, stop and inspect instead of retrying.

Example draft for a BO screw. Null values deliberately block execution. Do not turn this into motor constants until measured.

```json
{
  "schema": 1,
  "recipe": "vigor-bo/loosen-A",
  "revision": 1,
  "status": "draft",
  "fixture": "bo-index-A",
  "calibration": null,
  "max_units": 1,
  "steps": [
    {"op":"require","tool":"driver-A","seat":true,"class_bit":null},
    {"op":"move","point":"screw_1.approach"},
    {"op":"move","point":"screw_1.contact"},
    {"op":"confirm","check":"bit seated"},
    {"op":"spin","signed_half_steps":null,"timeout_ms":null},
    {"op":"move","point":"screw_1.retreat"},
    {"op":"move","point":"park"},
    {"op":"confirm","check":"loosened without damage"}
  ]
}
```

Before spin, verify that the screw is captive or retained and the mechanism can follow its axial travel. Use a limited loosening increment for the first test. If continued backing out would jam the bit, stop before that point. A housing screw that can fall out needs a pickup and retention method plus confirmation.

## 4 · Product roadmap

**BO motor, first service** — Prove screw A, then B. Capture separate approaches. Keep the driver fitted between screws if clearance permits. For loose screws add a retained transfer to a known tray slot. Require inspection before lid lift. If the gripper cannot pick and hold the lid, stop the job at screws.

**Full BO service** — Validate dock entry, T-key alignment, seat and ID, cam travel, jaw force and release as individual experiments. Only then add driver return → gripper pickup → lid to park → worn gear to worn nest → donor to shaft → verify seating and mesh → retrieve and replace lid → return gripper → collect driver → start and tighten each screw to its validated specification → inspect and park. The wrist is shared. Prove how it drives the cam with one servo installed. Keep exchanges manual under isolation until indexing and retention work. Assembly has its own recipe, checks and thread-start recovery.

**Multimeter** — Start with an empty, de-energized training shell, with leads and batteries removed. Use a separate keyed nest and screw map by depth, type, length and tray slot. Check hidden fasteners, clips, leads and access. Restrict v1 to visible accessible case screws. Stop for manual separation where clips or wires resist. Use a separate reassembly sequence and product-specific tightening and inspection requirements. Never claim electrical safety or return a serviced meter to live use based solely on this motion test.

**Batching** — For the current board, finish each unit with a stop for inspection and safe unloading. A later automatic cell requires a positively indexed feed or pallet, loaded/clamped and empty checks, tool and part retention, reject handling, finite job count, traceability and fault recovery. Do not infer a successful part from a completed loop.

## 5 · 3D and ROS 2

**[ROS 2 implementation plan](ROS2.md)** — Start RViz with a simulated BO job alongside A, read telemetry during B, test actions during C and integrate MoveIt collision checks before accepting the second fixture. Prefer the RViz model first if time is limited. Milestone D adds the browser-native viewport.

**Use the existing CAD.** The [project context](../../others/CONTEXT.md) and [viewer](../../others/ReGear-R7-Assembly/src/viewer.js) already contain 168 meshes, metadata and assembly playback. The cut sheets in 3d_design are useful for fabrication. Use the assembly meshes for motion. Install project-local three, esbuild and playwright-core and replace the missing sibling dependency path in the viewer build and test scripts in a separate copy. Leave the assembly instructions intact.

1. Start with a read-only **estimated pose** viewport. Group the stationary deck, pedestal and fixtures separately from the yaw rotor and mast, upper and lower links, wrist, tool and specimen. Split groups by pivot and part. Reparent a tool only after a verified change. Drive the tip trace from measured lift pulse-to-angle samples in both directions and calibrated yaw steps.
2. Overlay the current fixture, desired screw centre, tool tip, reachable arc, commanded path, collision envelopes, unconfirmed checks and telemetry age. Include the off-axis sweep of jaws, dock lips and bit. Show the pose as unknown after a fault. Keep a numerical station table usable without WebGL.
3. Validate the four-bar geometry against real positions. Check swept segments between waypoints at a spacing finer than the smallest relevant clearance. Treat a preview hit as a blocker. A clear preview alone cannot authorize motion. Check against actual tool dimensions and loading.
4. Run [ROS 2 Jazzy and MoveIt 2 on Ubuntu 24.04](https://moveit.ai/install-moveit2/binary/) on the same host. Convert CAD points to metres in a Z-up deck frame using (X + 60, 0.907 − Z, Y − 19) / 1000. Export rigid visual meshes and [simplified collision shapes](https://moveit.picknik.ai/main/doc/examples/urdf_srdf/urdf_srdf_tutorial.html). Represent the closed four-bar as an open tree with a counter-rotating wrist and matching lower bar using [mimic joints](https://control.ros.org/jazzy/doc/ros2_control/hardware_interface/doc/joints_userdoc.html). Verify signs against CAD. Only yaw, lift and tool spin are independently actuated.
5. Run a single bridge over the existing API. Publish estimated joints to a namespaced visualizer and expose [ROS 2 actions](https://design.ros2.org/articles/actions.html) for Home and RunRecipe with progress, cancellation and fault results. Use RViz and rosbag for review. Validate in joint space with actual limits. Start MoveIt in offline collision-checking mode. All execution still passes through the same controller checks and ownership lease. No independent ROS motor writer is needed.

## 6 · Accuracy and verification

**Resolution is only one contributor.** With the 18-to-72 yaw pair and an assumed 4,096 half-steps per motor output revolution, the ideal yaw scale is 16,384 per turn, about 0.022° or 0.066 mm per increment at 173 mm. Verify the scale experimentally. A 1° yaw error there gives roughly 3 mm lateral error. The 18-to-36 lift pair halves the servo angle ideally. Gear play, flex, servo deadband, tool runout and lost steps remain unknown.

- Measure the actual nozzle or bit centre relative to a repeatable jig datum. Record lateral error, height, loading direction, tool seating and load. Repeat after a cold start and after warm operation. Approach from the same direction to take up backlash. Use solid stops, a clamped jig, guided bit and appropriate axial compliance before attempting software correction.
- Find the usable engagement margin on sacrificial parts with a gauge. Test increasing offsets under supervision until engagement is no longer reliable, without forcing a damaged fastener. Use the smaller of the X and Y tolerances and a separate axial limit. A conservative prototype target is worst measured lateral error plus measurement uncertainty below half the reliable capture radius, and every height within the validated window. Record maximum, median and failure count. Repeatability is the spread, accuracy is offset from the intended target.
- For each fixture and tool, run five repeated homes, three raised dry passes, then 30 independently re-homed and reloaded alignment trials before repeated contact. Require zero collisions and no missed engagement in the subsequent 30 supervised process trials. Log failures and restart the affected test after fixes. These are engineering gates, not statistical evidence for unattended operation.
- **If error is inconsistent**, measure yaw and lift at the driven joints after the gears, for example with [AS5600 absolute angle sensors](https://look.ams-osram.com/m/3ac60b27c91075b5/original/AS5600-FS000133-2-00.pdf). Compare commanded versus measured position and fault on persistent error before trying correction. Two fixed-address sensors need a compatible interface design, such as a multiplexer or separate acquisition board. Rev E has no proven spare bus. Do not assume two unused servo headers provide one.
- **If engagement succeeds but screws fail**, improve axial guidance and bit retention, add indexed spindle sensing and a driver capable of monitoring torque and angle. Check real removal and seating outcomes independently. [Atlas Copco’s tightening guide](https://www.atlascopco.com/content/dam/atlas-copco/industrial-technique/mvi/documents/PF6000_Pocket%20Guide%209833864801_L.pdf#page=17) explains joint faults that simple turn counts cannot detect. A force sensor for downward load alone cannot certify tightening torque.

### Release tests and stop conditions

| Test | Required outcome |
|---|---|
| Inputs only, actuator power isolated | Verify each input ten times and check closed/open levels at controller side per Rev E README. Loss of connection shows stale data |
| Supported unloaded movement | Prove directions and bounded travel, no brownouts, no unintended movement. Verify power margin and stop response at every pose before contact |
| Host fault injection | Wrong tool, lost seat, invalid calibration, stuck home, duplicate spin, lease expiry, timeout or reset all prevent further job motion. No automatic retry |
| Hardware reset review | Investigate startup signals with actuators isolated. Do not intentionally reset a linked live spindle. Block autonomous release while reset can energize a motor |
| Product qualification | Inspect every fastener and part outcome. Keep separate job results for each fixture, tool and revision. Revalidate after mechanical changes |

**Unattended release remains blocked.** A qualified machinery safety review must cover a default-off drive inhibit independent of firmware, power loss and gravity restraint, guarding, access interlocks, independent emergency stopping, restart prevention, safe setup and validation under foreseeable faults. The arm also needs part and process feedback, reliable feeding, reject handling and maintenance procedures. Apply applicable local requirements. [OSHA robotics guidance](https://www.osha.gov/otm/section-4-safety-hazards/chapter-4) and [ISO 10218-2 scope](https://www.iso.org/standard/73934.html) are design references. This plan does not establish compliance.

## 7 · Effort, cost and throughput

Estimates assume one developer familiar with embedded C++ and web development, an assembled functional arm, a laptop, ready tools, available bench time and no major redesign. Each row adds to the previous one. Eight focused hours count as one engineering day. Procurement, external safety work, mechanical rebuilds and time waiting for parts are extra. Labour below illustrates a chosen ₹500/hour rate, not a market quote.

| Deliverable | Added hours | Total hours | Total illustrative labour |
|---|---:|---:|---:|
| A · Reach check and input-only Wi-Fi dashboard | 6–12 | 6–12 | ₹3,000–6,000 |
| B · Supported jog, home, first fixed one-screw demo | 18–36 | 24–48 | ₹12,000–24,000 |
| C · Teach, validate, save, replay, inspection log | 40–64 | 64–112 | ₹32,000–56,000 |
| D · Existing CAD integrated as a 3D motion preview | 32–56 | 96–168 | ₹48,000–84,000 |
| E · Second fixture, multimeter shell and supervised two-product trials | 40–80 | 136–248 | ₹68,000–124,000 |

**Planned ROS 2 work** — Allow 32–72 additional hours across A–E for the mock, bridge, actions and collision checks. Total for two fixtures, browser 3D and ROS 2 is **168–320 hours** (21–40 developer days). With an existing Ubuntu-capable laptop, added software cost is ₹0. At ₹500/hour this is ₹84,000–160,000 labour or **₹84,500–163,500** with the two prototype jigs. With RViz only and no browser-native 3D viewport, allow 136–264 hours. These estimates assume the same fixtures and no additional machinery.

Optional additions after the physical checks

- Add **60–140 hours** for supervised tool changing, lid and gear service if mechanics pass. This is independent of the second product and excludes hardware redesign.
- Joint feedback and logging add roughly **24–64 hours** after sensor interfaces are available. A qualified automatic production cell needs separate quotations for safety engineering, feed/indexing, tooling, controls and validation. Quoting a turnkey amount before the process works would be misleading.

### Incremental purchases in India

Existing arm, controller, switches, laptop and tools are treated as already paid for. Software licences and hosting can start at **₹0** for this local prototype. Cost ranges below are planning allowances, not vendor offers. Verify stock, delivery and any event kit restrictions before purchasing.

| Item | Allowance | Basis |
|---|---:|---|
| BO template, adjustable fixture, sacrificial screws and bits | ₹0–1,500 | Reuse stock or make a small jig. No major rebuild included |
| Second product nest and sample hardware | ₹500–2,000 | Depends on enclosure and indexing |
| Two optional output sensors and two presence switches | ₹624 | 2 × [₹280 sensor with magnet](https://robokits.co.in/sensors/encoders/as5600-absolute-encoder-12-bit-precision-angle-measurement-sensor-with-magnet-wheel) + 2 × [₹32 switch](https://robu.in/product/kw1-103-z6a100-spdt-roller-lever-micro-switch1n/). Ordinary process sensors only |
| Sensor interfaces, harnesses and mounts | ₹500–2,000 | Conditional on a workable I/O redesign. Excludes replacement carrier |
| Measuring tools if unavailable | Borrow or quote separately | [Robu’s measuring tool catalogue](https://robu.in/product-category/measuring-scales-and-tapes/) lists a ₹2,349 digital caliper. Torque instrumentation is separate |

**Cash scenarios** — BO prototype ₹0–1,500. Two fixtures ₹500–3,500. Two fixtures plus the proposed sensor experiment ₹1,624–6,124 before shipping, measurement tools, drive isolation, guarding, feeder, torque driver and labour. At the example paid rate, milestone E with two fixtures comes to ₹68,500–127,500 before those exclusions. Do not use the prototype allowance as a safety budget. If event rules restrict extra electronics, keep the sensor work as a later revision.

**Speed** — Hard-coding saves development time. With identical settings, replay runs the same motion sequence at the same speed. Measure complete cycles from loading to unloading. Log home, moves, engagement, spin, inspections, tool change, intervention and reset separately. Good units/hour = 3,600 × accepted units / elapsed seconds, counting failed units and downtime in elapsed time. For illustration, 18 accepted units in 30 minutes means 36 good units/hour. This is not a prediction for this arm. Reduce unnecessary tool swaps and indexing first. Never remove checks to improve a cycle time.

## 8 · Start of implementation

1. Use [trials.csv](trials.csv) to record real measurements. Keep CAD estimates separate from validated calibration. Establish whether a simple BO fixture change is enough.
2. Start the ROS 2 mock and RViz model. Create the diagnostics-only build, a fake-input test harness, a read-only status page and a commissioning checklist. Exit only after verifying the carrier, contacts and power behavior.
3. Add the motion supervisor, finite jog commands, fault injection and homing. Verify clearance and stopped-load behavior before enabling any work action.
4. Capture one solution as a fixed draft. Run raised tests, then supervised loosening on a sacrificial fixture. Use the approved job as the first replay regression test.
5. Add teaching, motion preview and the second fixture. Choose feedback upgrades based on the recorded error or failure mode. Keep unattended operation disabled pending a separately reviewed design.

This is a software and commissioning plan. No firmware was flashed and no fitted hardware, mechanical travel, process torque, safety function or operating speed has been verified.
