#pragma once
#include <stdint.h>

// Diagnostics is the shipping default build (R7_BENCH=0).
// Never guess limits, polarities, clearance, travel budgets, or homing directions.
// Bench/motion mode is only for a manually verified profile on a supported setup.
// After power-off setup, verify the initial lift pulse matches the actual supported pose.
// All yaw/spindle travel is relative to that pose (or homed yaw origin after op=home).
// Perform independent mechanical and electrical checks per ../../../../pcb_design/README.md first.

#ifndef R7_BENCH
#define R7_BENCH 0
#endif

// ReGearArm Rev E pin map (single source of truth).
// Native USB Serial/JTAG shares GPIO18/19 (must be disabled); UART0 TX shares GPIO21 (J3 open at reset).
// Only one servo (J8 MG995 lift on GPIO10) is supported; J9 (GPIO20) and J10 (GPIO9/BOOT) remain unused.
constexpr uint8_t PIN_HOME_YAW = 18;      // J11 via R1 (10k series), weak pull-up enabled
constexpr uint8_t PIN_HOME_LIFT = 19;     // J12 via R3 (10k series), weak pull-up enabled
constexpr uint8_t PIN_SEAT = 2;           // J13, external R5 pull-up to 3.3V (strap pin)
constexpr uint8_t PIN_ID = 8;             // J14, external R6 pull-up to 3.3V (strap pin)
constexpr uint8_t PIN_YAW[4] = {0, 1, 3, 4};    // J4 base ULN2003
constexpr uint8_t PIN_SPIN[4] = {5, 6, 7, 21};  // J5 spindle ULN2003 (GPIO21 via J3)
constexpr uint8_t PIN_LIFT_SERVO = 10;    // J8 MG995 lift servo (ONLY servo used)
constexpr uint8_t PIN_AUX_UNUSED = 20;    // J9 unused (external R8 pulldown, UART0 RX)
constexpr uint8_t PIN_SPARE_UNUSED = 9;   // J10 unused (external R9 pull-up, BOOT strap)

// Manual measured motion profile. Zero / -1 keeps all hardware actuation disabled.
constexpr int LIFT_START_US = 0;
constexpr int LIFT_MIN_US = 0;
constexpr int LIFT_MAX_US = 0;
constexpr int YAW_LIMIT_STEPS = 0;
constexpr int SPIN_LIMIT_STEPS = 0;
// Physical raw/debounced bit value on GPIO8 (1 = pin LOW / closed to GND, 0 = pin HIGH / open)
// expected when the required tool class is seated. -1 = uncalibrated.
constexpr int DRIVER_ID_BIT = -1;

// Contact assertion polarity (-1 = uncalibrated; 1 = asserted when pin reads LOW / closed to GND;
// 0 = asserted when pin reads HIGH / open, e.g. NC switch to GND).
// Raw status bits always report physical LOW=1 regardless of logical polarity.
constexpr int HOME_YAW_ASSERTED_LOW = -1;
constexpr int HOME_LIFT_ASSERTED_LOW = -1;
constexpr int SEAT_ASSERTED_LOW = -1;

// Timing, debounce, lease, and watchdog bounds.
constexpr uint32_t INPUT_DEBOUNCE_MS = 25;
constexpr uint32_t INPUT_INCONSISTENT_MS = 150;
constexpr uint32_t INPUT_CHATTER_WINDOW_MS = 400;
constexpr uint8_t  INPUT_CHATTER_MAX_EDGES = 16;
constexpr uint32_t INPUT_SAMPLE_STALE_MS = 100;
constexpr uint32_t ARM_BOOT_SETTLE_MS = 1500;
constexpr uint32_t LEASE_TIMEOUT_MS = 1200;
constexpr uint32_t COIL_ON_MAX_MS = 5000;
constexpr uint32_t MANUAL_JOG_STEP_MS = 6;
constexpr uint32_t MANUAL_JOG_LIFT_STEP_MS = 12;
constexpr uint32_t MANUAL_JOG_TIMEOUT_MS = 950;
constexpr uint32_t STA_POLL_INTERVAL_MS = 50;
constexpr uint32_t CMD_WAIT_TIMEOUT_MS = 50;

// Opt-in bounded homing profile (op=home). Disabled and uncalibrated by default.
// Sequence: lift seek -> release -> slow reapproach -> move to verified LIFT_CLEARANCE_US ->
//           verify lift home released -> yaw seek -> release -> slow reapproach.
constexpr bool HOME_ENABLED = false;
constexpr int LIFT_HOME_SEEK_DIR = 0;                 // -1 or +1 (us step direction toward lift home)
constexpr int LIFT_CLEARANCE_US = 0;                  // Verified safe lift pulse required before yaw
constexpr int LIFT_HOME_SEEK_BUDGET_US = 0;           // Max lift travel for seek
constexpr int LIFT_HOME_RELEASE_BUDGET_US = 0;        // Max lift travel to release switch
constexpr int LIFT_HOME_REAPPROACH_BUDGET_US = 0;     // Max lift travel for slow reapproach
constexpr uint32_t LIFT_HOME_STEP_MS = 0;             // Lift seek/release/clearance tick (10..200 ms)
constexpr uint32_t LIFT_HOME_SLOW_STEP_MS = 0;        // Lift reapproach tick (>= seek, <=500 ms)
constexpr uint32_t LIFT_HOME_STAGE_TIMEOUT_MS = 0;    // Per-stage deadline (500..15000 ms)

constexpr int YAW_HOME_SEEK_DIR = 0;                  // -1 or +1 (half-step direction toward base home)
constexpr int YAW_HOME_SEEK_BUDGET_STEPS = 0;         // Max yaw steps for seek (<= 2*YAW_LIMIT_STEPS)
constexpr int YAW_HOME_RELEASE_BUDGET_STEPS = 0;      // Max yaw steps to release switch
constexpr int YAW_HOME_REAPPROACH_BUDGET_STEPS = 0;   // Max yaw steps for slow reapproach
constexpr uint32_t YAW_HOME_STEP_MS = 0;              // Yaw seek/release tick (2..100 ms)
constexpr uint32_t YAW_HOME_SLOW_STEP_MS = 0;         // Yaw reapproach tick (>= seek, <=250 ms)
constexpr uint32_t YAW_HOME_STAGE_TIMEOUT_MS = 0;     // Per-stage deadline (500..30000 ms)

constexpr uint32_t HOME_TOTAL_TIMEOUT_MS = 0;         // Hard overall homing deadline (2000..60000 ms)

constexpr bool calibrated =
    LIFT_MIN_US >= 800 && LIFT_MAX_US <= 2200 &&
    LIFT_MIN_US < LIFT_START_US && LIFT_START_US < LIFT_MAX_US &&
    YAW_LIMIT_STEPS > 0 && YAW_LIMIT_STEPS <= 8192 &&
    SPIN_LIMIT_STEPS > 0 && SPIN_LIMIT_STEPS <= 8192 &&
    (DRIVER_ID_BIT == 0 || DRIVER_ID_BIT == 1) &&
    (HOME_YAW_ASSERTED_LOW == 0 || HOME_YAW_ASSERTED_LOW == 1) &&
    (HOME_LIFT_ASSERTED_LOW == 0 || HOME_LIFT_ASSERTED_LOW == 1) &&
    (SEAT_ASSERTED_LOW == 0 || SEAT_ASSERTED_LOW == 1);

constexpr bool homingCalibrated =
    calibrated && HOME_ENABLED &&
    (LIFT_HOME_SEEK_DIR == -1 || LIFT_HOME_SEEK_DIR == 1) &&
    LIFT_CLEARANCE_US > LIFT_MIN_US && LIFT_CLEARANCE_US < LIFT_MAX_US &&
    LIFT_HOME_SEEK_BUDGET_US > 0 && LIFT_HOME_SEEK_BUDGET_US <= (LIFT_MAX_US - LIFT_MIN_US) &&
    LIFT_HOME_RELEASE_BUDGET_US > 0 && LIFT_HOME_RELEASE_BUDGET_US <= (LIFT_MAX_US - LIFT_MIN_US) &&
    LIFT_HOME_REAPPROACH_BUDGET_US > 0 && LIFT_HOME_REAPPROACH_BUDGET_US <= (LIFT_MAX_US - LIFT_MIN_US) &&
    LIFT_HOME_STEP_MS >= 10 && LIFT_HOME_STEP_MS <= 200 &&
    LIFT_HOME_SLOW_STEP_MS >= LIFT_HOME_STEP_MS && LIFT_HOME_SLOW_STEP_MS <= 500 &&
    LIFT_HOME_STAGE_TIMEOUT_MS >= 500 && LIFT_HOME_STAGE_TIMEOUT_MS <= 15000 &&
    (YAW_HOME_SEEK_DIR == -1 || YAW_HOME_SEEK_DIR == 1) &&
    YAW_HOME_SEEK_BUDGET_STEPS > 0 && YAW_HOME_SEEK_BUDGET_STEPS <= (YAW_LIMIT_STEPS * 2) &&
    YAW_HOME_RELEASE_BUDGET_STEPS > 0 && YAW_HOME_RELEASE_BUDGET_STEPS <= YAW_LIMIT_STEPS &&
    YAW_HOME_REAPPROACH_BUDGET_STEPS > 0 && YAW_HOME_REAPPROACH_BUDGET_STEPS <= YAW_LIMIT_STEPS &&
    YAW_HOME_STEP_MS >= 2 && YAW_HOME_STEP_MS <= 100 &&
    YAW_HOME_SLOW_STEP_MS >= YAW_HOME_STEP_MS && YAW_HOME_SLOW_STEP_MS <= 250 &&
    YAW_HOME_STAGE_TIMEOUT_MS >= 500 && YAW_HOME_STAGE_TIMEOUT_MS <= 30000 &&
    // One uninterrupted coil budget covers all three yaw stages and debounce.
    (YAW_HOME_SEEK_BUDGET_STEPS + YAW_HOME_RELEASE_BUDGET_STEPS) * YAW_HOME_STEP_MS +
      YAW_HOME_REAPPROACH_BUDGET_STEPS * YAW_HOME_SLOW_STEP_MS +
      3 * INPUT_DEBOUNCE_MS + 100 < COIL_ON_MAX_MS &&
    HOME_TOTAL_TIMEOUT_MS >= 2000 && HOME_TOTAL_TIMEOUT_MS <= 60000;
