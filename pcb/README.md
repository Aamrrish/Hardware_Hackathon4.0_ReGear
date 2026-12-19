# Team - LAZARUS  /  ReGearArm  /  Rev E

**For prototype review. Check physical fit before ordering and electrical behavior before loading the arm.** The carrier uses one regulated 5 V input. Both stepper drivers and the buck remain external. No added discrete diodes, capacitors or controller ICs.

Start with the [printable pin guide](assembly/Pin-guide.pdf), [schematic](preview/Schematic.pdf) and [history](HANDOFF.md). Open ReGearArm.kicad_pro in KiCad 9.0.9 with the standard footprint libraries. On the configured Linux machine use `~/.local/bin/regear-kicad9 ReGearArm.kicad_pro` from this directory. The two library tables use project-relative paths.

## Before ordering

1. Print [Fit-1to1.pdf](preview/Fit-1to1.pdf) at actual size without page scaling. Check hole centers 78 × 54 mm, actual GLYPH row spacing 20.35 mm, 2.54 mm header pitch and cable access. M3 holes are 3.2 mm unplated. The board measures 86 × 62 mm. Keep the antenna clear of metal and wiring. Confirm the enclosure, screw length, underside clearance and cable strain relief.
2. Check the kit capacitors against a 10 mm diameter, 5 mm lead spacing footprint. Verify lead fit in 1 mm finished holes. Resistors are axial 6.3 × 2.5 mm bodies on 10.16 mm centers with 0.8 mm holes. Verify pitch, wire size, current rating and contact dimensions. Measure all strips before cutting.
3. Confirm the motors are marked 5 V. Identify the buck output using the board labels and a meter. Check its voltage before connecting anything. Confirm that both external drivers accept 3.3 V logic and that the servo inputs neither drive 5 V back nor require logic above 3.3 V. Test the real power budget on the bench. See [electrical review](reports/Design-review.md).
4. For bare-board fabrication use only [Rev E Gerbers and drills](fabrication/ReGearArm-RevE-Gerbers.zip). Two layers, FR-4, 1.6 mm, 1 oz copper per side, mask and silkscreen both sides. Use the center of the outline. Review the fabricator preview, especially slots, holes and the 0.35 mm vias. No stencil or factory assembly required.

## Home switch check

Rev D removed R2 and R4. There is one 10 kΩ series resistor per home switch. Two parts remain spare. After the GPIOs are configured with USB off and their weak pull-ups enabled, measure the **controller side** of R1 and R3 with respect to GND. At 3.3 V, check that each closed contact stays below 0.825 V and each open contact above 2.475 V with margin. Check for noise with the motors operating unloaded while the arm is supported. Stop if a switch is unreliable.

## Cut and assemble from the existing kit

- **J2–J5 and J8–J14** need six 2-pin, three 3-pin and two 6-pin male sections. Total 33 positions on GEC025. J6 and J7 are retired. No separate stepper power connectors.
- **U1** needs one 12-way and one 16-way female row on the carrier. Cut from GEC024, allowing a sacrificial position per cut. For the bare GLYPH, take two matching lengths from the supplied 2×40 male strip GEC035. Remove the unused parallel row of pins and trim the excess plastic, keeping a straight single row. Dry-fit before soldering. If necessary, use individual recovered pins held in alignment by the sockets. Never fit a second conductive row. If stock differs, stop and recheck fit instead of adding parts.
- Solder R1, R3 and R5–R10 first, then headers, then C1 and C2. Positive leads go to square pads. Both capacitors have positive on the right with USB facing down. J1 is bare solder pads. The lower square pad gets regulated +5 V. The upper round pad gets GND.
- Use 14 female-to-female leads for two links and twelve driver wires. Use eight male-to-female leads for the switches, with female ends at the PCB and trimmed ends soldered to the switch contacts. Keep the driver returns short. The [full inventory](assembly/Stock-check.csv) lists wire length allowances. Use the supplied servo leads. The [assembly BOM](assembly/BOM.csv) distinguishes the cut sections from complete strips.
- The STEP and render show the carrier with sockets. The GD001, flexible wires, external hardware and mounting screws are outside this model. The J1 wire model is unavailable. Both J1 holes remain in the manufactured board. Use the physical module for height checks.

## Connections and startup

RUN is J2 and B4 is J3. The numbered servo headers are J8–J10. The buzzer is intentionally omitted to preserve all three independent servo signals and all switch and motor controls. No automatic beep is available. The small back logo is a single-color silk graphic. Confirm fine-detail limits with the board shop.

**12 V goes only to the external converter. Never put 12 V on J1.** With power off, wire the adapter jack to GM015 IN and GND. With the carrier disconnected, set and measure 5.00 V across OUT and GND. Disconnect power before wiring the output to J1. Use J4 pin 6 for the base driver ground and J5 pin 6 for the spindle driver ground. Both join the common ground pours. Check continuity from J1 GND to both driver grounds. Never rely on signal leads for a ground return.

| Header | Function | Wiring with USB facing down |
|---|---|---|
| J1 | Power in | Lower square +5 V, upper round GND |
| J2 | Standalone power link | Female-to-female jumper between 5 V and U1 VBUS. Fit with power off. Removing J2 leaves the motor rail live. |
| J3 | Spindle input 4 | Left GPIO21, right B4. Keep open during every boot and reset. |
| J4 | Base ULN2003 | Left to right 5 V, IN1, IN2, IN3, IN4, GND. GPIO 0, 1, 3, 4. |
| J5 | Spindle ULN2003 | Left to right 5 V, IN1, IN2, IN3, IN4, GND. GPIO 5, 6, 7, 21 via J3. |
| J8 / J9 | Servo 1 / 2 • MG995 lift / one MG90S auxiliary | Left to right signal, 5 V, GND. GPIO10 / GPIO20. |
| J10 | Servo 3 • spare servo | Same order, GPIO9 shared with BOOT. Keep empty for this build. |
| J11 / J12 | Base / lift limit | Left signal, right GND. GPIO18 / GPIO19 through R1 and R3 respectively. |
| J13 / J14 | Seat / ID | Left signal, right GND. GPIO2 / GPIO8. |

1. Program the GLYPH **off the carrier**. Unplug USB before insertion. Leave the battery and MSR pads disconnected. Orient SCL top left, GND top right and USB at bottom. No computer USB connection while installed.
2. Start with the arm supported, actuator loads disconnected, J2 fitted, J3 open and all switches released. Check polarity, 5 V, 3.3 V, startup and switch behavior before motion. Do not plug or unplug loads with power applied.
3. Firmware must turn off native USB Serial/JTAG on GPIO18/19, enable internal pull-ups, debounce contacts and inhibit motion until validated. Use dry contacts to GND. A closed contact reads low. Choose switch logic for actual COM/NO or COM/NC wiring. Seat and ID must be open at reset. Verify limits manually before driving. No firmware is included.
4. Disable UART0 output and logs, configure GPIO21 low, keep other step outputs low and servo commands inactive. Only then bridge J3 as a logic link. Check GPIO21 with a meter or scope before linking. Open J3 before planned resets. An unexpected reset can still pulse a motor. The manual link cannot protect against that fault.
5. With power off between changes, add one unloaded actuator at a time. Repeat startup checks. Test simultaneous activity only after measuring supply margin. Keep hands clear and provide support against gravity. Disconnect the adapter to remove drive power. The carrier has no active safety interlock, fuse, reverse-polarity protection or independent emergency stop. Use only under supervision.

## Files

The [layout](preview/Layout.pdf) includes both legends, both copper layers and front fabrication. [Top](preview/top.png), [underside](preview/bottom.png), [perspective](preview/ReGearArm.png) and [STEP](preview/ReGearArm.step) show the carrier. [Positions](assembly/Positions-All.csv) use footprint anchors in mm with lower-left origin, X right and Y up. U1 represents both socket rows. The SMT pick file has only a heading because no SMT parts are populated. The IPC-D-356 netlist is separate from the fabrication ZIP. See reports for checks, pin correspondence and limitations.
