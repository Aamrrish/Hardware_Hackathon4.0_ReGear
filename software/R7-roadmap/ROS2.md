# ROS 2 implementation track · ReGear R7

[Main roadmap and hardware gates](ROADMAP.md) · [Reach worksheet](reach.html) · [Assembly reference](../../others/ReGear-R7-Assembly/index.html)

**Demo goal** — Teach a VIGOR BO screw operation in the local website. Preview that exact recipe and fixture revision in RViz, inspect the approach in MoveIt, then run a supervised raised pass through the ESP32-C3 and compare the log with the preview. The first success criterion is a reachable, collision-checked path or a correctly rejected one. Avoid powering an arm to discover a bad trajectory.

## Milestones and dependencies

| Track | Start alongside | Extra effort | Deliverable and exit test |
|---|---|---:|---|
| R1 · Description and mock | A · diagnostics | 10–22 h | Launch an articulated model, both fixture positions and a mock job. Compare level pose, two screw targets and approach against CAD. Confirm physical coordinates before approving a job |
| R2 · Read-only bridge | B · jog and home | 6–14 h | Record status, job revision and fault events. Disconnect Wi-Fi and verify the pose becomes stale. Reconnect with zero motion commands |
| R3 · Action bridge | C · teach and replay | 8–18 h | Transfer exclusive control, run a simulated job, cancel during a spin and verify terminal state. Prove duplicate rejection before a raised hardware pass |
| R4 · Offline collision checks | Before second fixture | 8–18 h | Deliberately intersect a dock wall between two clear endpoints and reject the move. Check a valid raised path. Replay the browser job in RViz and on supervised hardware |
| **Total** | **In addition to non-ROS work** | **32–72 h** | **4–9 developer days, ₹16,000–36,000 at an illustrative ₹500/hour, ₹0 incremental software spend on an existing compatible laptop** |

One developer can interleave these tracks. Their hours add up. If the immediate priority is a live demo, finish the standalone B milestone before dedicating time to R2–R4. Do the RViz model first and defer the separate browser 3D renderer to save 32–56 hours. The teach page still works.

## Runtime and packages

Use one Ubuntu 24.04 laptop with [ROS 2 Jazzy](https://github.com/ros2/ros2_documentation/blob/jazzy/source/Installation/Ubuntu-Install-Debs.rst), RViz, colcon, rosdep, Xacro, tf2, robot_state_publisher, rosbag2 and [MoveIt 2 Jazzy binaries](https://moveit.ai/install-moveit2/binary/). Native Ubuntu is the planning assumption. The supplied project is on Windows. A Linux environment must be provisioned and its networking and graphics checked separately. Download dependencies before connecting to an isolated robot access point. No second computer is required.

```text
Browser editor ─── validated recipe + fixture + calibration revision
                              │
           ┌──────────────────┴───────────────────┐
           │                                      │
Standalone local client                   ROS 2 host / r7_bridge
           │                           ├─ status → RViz + rosbag2
           │                           ├─ dry run → mock + MoveIt
           │                           └─ Home / RunRecipe actions
           └───────────── one control lease ──────┘
                              │ Wi-Fi API
                 ESP32-C3 motion supervisor
                 timers • limits • stop • watchdog
```

Use one writer only. The browser either commands the controller directly in standalone mode or asks the host to submit a ROS action in integrated mode. It never sends both. The board enforces lease ownership and local checks in either case. ROS transport runs on the laptop, restricted to the local machine for the prototype. ROS discovery and message delivery are outside the real-time control path.

| Proposed workspace package | Implementation |
|---|---|
| r7_description | Xacro, visual meshes, simple collision geometry, tool offsets, fixture frames and RViz configuration |
| r7_interfaces | Typed status and fault messages, Home.action and RunRecipe.action |
| r7_mock | Fake firmware transport with the same status, preconditions, step results and faults as hardware. Default for tests and demos |
| r7_bridge | Python rclpy node and shared Wi-Fi client. One transport selected at launch. Read-only by default |
| r7_moveit_config | SRDF, planning groups, collision matrix, fixture objects and offline PlanningScene checks |
| r7_bringup | Launch profiles for mock, observe and supervised dry run. Integration tests for reconnect, stale data and action cancellation |

### R1 · Give the model the right joints

Set deck_origin at the yaw centre on the top of A01. Transform Y-up viewer millimetres to ROS metres as (X + 60, 0.907 − Z, Y − 19) / 1000. With level links the spindle should project to (0.174, 0, z). The first two screw tops should be at (0.152, ±0.006, 0.0242). Compare tip radius with the [worksheet](reach.html). Do not shift the model merely to make the screw look reachable.

Use a yaw joint about deck Z and a lift joint with a defined positive-up convention. Choose consistent axes so the wrist counter-rotates by −lift and a separate lower bar follows +lift. Represent the four-bar by an open tree with [mimic joints](https://control.ros.org/jazzy/doc/ros2_control/hardware_interface/doc/joints_userdoc.html). Check pivot coincidence over the operating interval. The tool spindle rotates about its own axis. Use a separate tip transform for each driver and gripper. Keep clamp, tray, donor, worn nest and dock frames fixed unless an index change is positively confirmed.

Publish estimated yaw and lift in radians from calibrated setpoints through [robot_state_publisher](https://github.com/ros/robot_state_publisher). Spindle phase is relative until mechanically indexed. Mark unknown values explicitly. Never synthesize a measured angle for an unreferenced joint. Use visual markers for intended targets, approach and actual inspection status. Validate a synthetic reachable test fixture separately from the real unverified one.

### R2 · Observe and record

| Interface | Content |
|---|---|
| /r7/status | Boot ID, firmware, sequence, machine state, reference validity, switches, commanded values, fixture and calibration revision, job, step, age |
| /r7/estimated_joint_states | sensor_msgs/JointState with known estimated joints. Remap the model publisher input here. Never mix future measured states into this stream |
| /r7/faults and /r7/events | Fault code, monotonic device time, host receipt time, job ID, intervention and terminal result |
| /tf, /tf_static, /r7/markers | Estimated model, fixture and tool frames, target points and preview |

Start at 10 Hz for display telemetry, tune against Wi-Fi load and flag stale after three missed display periods. The controller’s tested motion timeout is independent. Stop publishing fresh transforms for stale data, obscure outdated markers and show last valid time. Record a topic allowlist with [rosbag2](https://github.com/ros2/rosbag2). Keep credentials, control requests and lease tokens out of bags. Replay only in an isolated simulation namespace with hardware transport disabled.

### R3 · Supervised control

Implement [ROS 2 actions](https://design.ros2.org/articles/actions.html) for operations that need feedback or cancellation.

- **Home** accepts a request ID and calibration revision. Feedback gives stage, switch state and time. Success requires both references and verified clearance.
- **RunRecipe** accepts a request ID, immutable recipe ID and revision, fixture revision, calibration revision, content digest and mode. Begin with PREVIEW and RAISED_DRY_RUN. Permit one supervised work unit only after the main roadmap gates. Return the last completed step, controller fault, process-verification state and run log ID.
- Resolve the same immutable recipe stored by the browser, validate it and send one bounded job. Use the request ID across reconnects to query results. Never resubmit an uncertain start. If the browser owns control, refuse the ROS goal. A human confirmation at a checkpoint must refer to the active job and step.
- On cancel, issue the board stop and wait for stopped or held acknowledgement. If acknowledgement is missing, report unknown state and require inspection. A ROS action cancellation alone does not establish a physical stop. Verify loss of lease, power cycle, delayed status, mismatched revisions, duplicate starts and wrong tool in mock mode first.

### R4 · Collision and demonstration

Use the [MoveIt Planning Scene](https://moveit.picknik.ai/main/doc/examples/planning_scene/planning_scene_tutorial.html) with the correct fixture, attached bit, holder, clamps, deck and link geometry. Model the same interpolated joint sequence that firmware will execute. Evaluate intermediate states, joint limits, clearance and permitted contacts. Allow only a narrowly defined tool-to-target contact during a validated work step. Check the actual tip trajectory and engagement separately. Reject stale models and missing offsets. Disable trajectory execution plugins during offline checks.

For the demonstration, save the job ID, calibration and fixture revisions, RViz trace, predicted minimum clearances, dry-run results and signed-off inspection. A passing simulation cannot detect a slipping bit, loose jig, lost steps or stripped threads. If contact geometry fails, show the rejected path and test a revised fixture offline. Keep physical execution inhibited until the fixture is measured again.

Scope excludes a ROS motor driver on the MCU, arbitrary Cartesian teleoperation, vision, autonomous loading and safety-rated control. Those are unnecessary for this milestone. ROS 2 gives the project a reusable robot model, inspectable command history and preflight checks.
