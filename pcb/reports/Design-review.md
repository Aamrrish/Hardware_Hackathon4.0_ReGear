# ReGearArm Rev E  /  Engineering review

## Organiser library and inventory

Reviewed the [organiser repository at be98503](https://github.com/pcbcupid/pcbcupid-hardware-library/tree/be98503f6d7ff7e765c072f400d04b3d41e73e23) against the local event catalogue and [33-line stock check](../assembly/Stock-check.csv). The library is a parts catalogue. Only components placed in the project count toward consumption.

- Included the original combined symbol library, MIT license and a KiCad 9 copy of the footprint set. The supplied 20260206 footprint format is newer than the installed reader. The copy uses compatible syntax, drops an unsupported disabled jumper option and normalizes non-electrical hole numbers and annuli. All 43 footprints load. See [import checks](Library-load.txt). Import success does not certify the electrical function of unused library parts.
- **GD001** uses a project symbol with direction-specific pins. The matching footprint rotates the organiser pattern 90° about pad 28 and uses socket models. Daughterboard screws were omitted. Verified 28 electrical pad numbers, centers, drills and nets. The [public drawing](https://files.pcbcupid.com/Documentation/Boards/glyph_c3/PCBCUPID_C3_DEVKIT_Pinout.pdf) numbers the physical headers differently. For instance, public pin 10 is organiser pad 19, VBUS. [Full correspondence](GD001-pin-map.csv). GPIO0–3 have mirrored contacts. Only one copy of each is wired. Leave MSR open. See the [GLYPH pinout](https://learn.pcbcupid.com/documentation/modules/glyph/glyph-esp32c3/pinouts).
- **GM015** stays outside. The combined and individual library agree on 1 IN, 2 GND, 3 OUT, 4 GND. Use the output pair only at J1. The [power guide](https://learn.pcbcupid.com/documentation/modules/glyph/glyph-esp32c3/power-management) describes applying 5 V at USB and GND. The [module schematic](https://files.pcbcupid.com/Documentation/Boards/glyph_c3/Glyph-C3-Schematic.pdf) shows the shared VBUS. Remove U1 for USB programming.
- **GEA011** is an existing motor and driver kit. No onboard ULN2003 is required. J4 and J5 provide six pins each, including ground on pin 6. Wire by the labels on the external driver, since module power pins may be separate from IN1–4. Connect the motors to those drivers. Check clamp common and logic compatibility against the fitted boards. The [TI ULN2003A datasheet](https://www.ti.com/lit/ds/symlink/uln2003a.pdf) describes the IC. Actual board LEDs, resistors and wiring may differ.
- **GEIN006** is the supplied contact switch. The GM005 powered module symbol has three contacts and is unsuitable here. The bare GEID009 LEDs differ from the GB006 module. Both LEDs and IR are unused. BO motors are mechanical donors. GM010 is excluded, including its ambiguous pin 11 and PWM direction fields. All servo connections use pin headers. One MG90S stays spare.
- The organiser set does not cover every generic kit part. Standard KiCad through-hole footprints cover R, C, strip sections, wire pads and M3 holes. GEE022, GEE045 and GEC025 are **event IDs**, including where KiCad exports them under MPN. Supplier-specific manufacturer codes are unknown. Use [BOM.csv](../assembly/BOM.csv) for assembly. The inventory file records even items with zero use.

## Eight resistors with two spares

| Reference | Connection | Purpose |
|---|---|---|
| R1 | 10 kΩ between J11 and GPIO18 | Base switch series resistance of 10 kΩ |
| R3 | 10 kΩ between J12 and GPIO19 | Lift switch series resistance of 10 kΩ |
| R5 and R6 | One 10 kΩ from each of GPIO2 and GPIO8 to 3.3 V | Defined high level with seat and ID contacts open |
| R7 and R8 | One 10 kΩ from each of GPIO10 and GPIO20 to ground | Bias lift and auxiliary PWM low while pins float |
| R9 | 10 kΩ from GPIO9 to 3.3 V | Helps keep BOOT high when J10 is empty |
| R10 | 10 kΩ from spindle B4 to ground | Holds the fourth driver input low when the TX jumper is open |

Rev D removed R2 and R4. GPIO18 and GPIO19 default to USB operation. Firmware must release the USB function and enable the weak pull-ups. The [ESP32-C3 datasheet, sections 2 and 5.4](https://documentation.espressif.com/esp32-c3_datasheet_en.pdf) specifies a typical 45 kΩ pull-up and a low-input ceiling of 0.25 × VDD. Each closed switch gives 3.3 × 10 / (45 + 10) = 0.60 V nominal. This leaves 0.225 V to the 0.825 V limit. An actively driven 3.3 V output would pass about 0.33 mA into a closed switch.

The weak pull-up has no guaranteed minimum in that table. For a low reading with some margin the pull-up resistance must exceed three times the total closed path resistance. This is over 30 kΩ for a nominal 10 kΩ resistor, or over 31.5 kΩ if the resistor is 5% high. Motor noise and ground shift reduce the margin further. Check both contacts at the MCU side of R1 and R3 before allowing movement. Verify both open and closed levels again under supervised, unloaded motor operation. A previously made Rev C PCB can be tested with R2 and R4 left empty. Fitting both again on that earlier PCB restores its original lower 0.33 V nominal level. Rev E has no R2 or R4 holes.

[Espressif's checklist](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c3/schematic-checklist.html) explains startup straps. GPIO2, 8 and 9 must retain suitable reset states. GPIO9 shares a physical BOOT switch. Keep J10 empty. Before any later third-servo test, verify reset levels, 3.3 V compatibility, pulse rise time and supply headroom. Use open-drain PWM with R9 to avoid driving the button high against ground. No guarantee of simultaneous three-servo operation.

## Supply and test limits

- The adapter nameplate is 24 W. The [Silergy SY81103 family](https://www.silergy.com/download/downloadFile?ftype=note&id=6044&type=product) has an IC ceiling of 3 A under suitable conditions. The assembled buck, thermal environment, wiring and contacts can limit this further. At 5 V, 3 A represents 15 W output.
- A [5 V 28BYJ-48 reference](https://robotix.ah-oui.org/user_docs/dos08/28BYJ-48.pdf) gives 50 Ω ±7% at 25 °C. Four energized windings total give about 4 × 5 / 46.5 = 0.43 A before driver losses. This estimate excludes board LEDs. Check motor labels and resistance. With a provisional 0.50 A allowance for logic, at most about 2.07 A remains for both servos and other losses before any margin. This calculation is conditional.
- The actual MG995 load current, [MG90S](https://towerpro.com.tw/product/mg90s-3/) transients and module thermal limit have not been measured. Check 5 V near J8 and 3.3 V near U1 during startup, lift, holding and reversal. Avoid stalls. Stop if the rail drops outside the fitted devices’ limits, the controller resets, a connector heats or unintended motion occurs. Stagger peaks when possible. Two 220 µF capacitors cannot sustain an overload. Ideal 440 µF loses about 0.45 V with a 2 A deficit lasting just 0.1 ms.
- 2.4 and 2.2 mm main supply tracks, 1.4 mm stepper feeds, copper ground pours on both sides, 0.25 mm control traces. Connect each external driver ground to pin 6 of its corresponding carrier header. Both use the shared ground planes. Keep them close to their corresponding cables. Verify ground continuity before energizing. No independent overcurrent or polarity protection was added.

## Verification scope

[ERC](ERC.txt), [DRC with parity](DRC.txt), [pad and trace checks](Connections.txt), [stock and contact checks](Inventory-check.txt), [drills](Drill.txt) and [fabrication data](Fabrication.txt) cover the digital design. No DRC exclusions were added. The carrier is a prototype pending physical fit, firmware, operating-current and motion tests. The arm geometry and auxiliary mechanical role are not fixed by this PCB.
