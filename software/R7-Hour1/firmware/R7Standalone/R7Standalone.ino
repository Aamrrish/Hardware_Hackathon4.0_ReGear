// Lazarus ReGear R7 Rev E | GLYPH ESP32-C3 | Arduino-ESP32 3.3.11
// Native USB CDC on boot disabled. Flash off the carrier. J3 open at every reset.
// Standalone copy: enter a private 12-63 character Wi-Fi password and 40 hex
// characters for the command token. Blank values keep the radio service off.
// For the existing Arcade use the paired multi-file sketch with LocalKeys.h.
#define R7_PASSWORD ""
#define R7_TOKEN ""
#ifndef R7_BENCH
#define R7_BENCH 0
#endif
#ifndef R7_REPAIR
#define R7_REPAIR 0
#endif
struct CommandRequest;
struct StateSnapshot;
#include <WiFi.h>
#include <WebServer.h>
#include <driver/gpio.h>
#include <esp_log.h>
#include <esp_random.h>
#include <esp_system.h>
#include <soc/soc.h>
#include <soc/usb_serial_jtag_reg.h>
#include <freertos/FreeRTOS.h>
#include <freertos/semphr.h>
#include <freertos/task.h>
#include <errno.h>
#include <limits.h>
#include <stdlib.h>
#include <string.h>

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


#ifndef R7_REPAIR
#define R7_REPAIR 0
#endif
#if R7_REPAIR && !R7_BENCH
#error "Supervised service requires R7_BENCH=1 and R7_REPAIR=1"
#endif
#if R7_REPAIR



// Supervised repair sequence. Every row is an absolute measured endpoint.
// No simulator numbers. All motion remains locked with the shipped blanks.
// Confirm spindle index, passive screw transfer and the shared cam mechanism,
// retention with coils released, tool clearances and independent isolation first.
constexpr bool MECHANISM_VERIFIED = false;
enum ToolClass : uint8_t { NO_TOOL, DRIVER_TOOL, GRIPPER_TOOL };
enum MoveKind : uint8_t { TRAVEL, VERTICAL, SLIDE, ACTUATE, TRANSFER };
struct Waypoint {
  uint8_t stage;
  const char* name;
  MoveKind kind;
  ToolClass tool;  // Expected AFTER this waypoint
  int yaw, lift, spin;  // absolute half-steps, microseconds, absolute half-steps
  uint32_t duration;    // measured motion duration in milliseconds, excludes settle
  bool verified;
};
constexpr Waypoint route[] = {
// Stage, name, movement, tool after, yaw, lift, spin, duration ms, verified
  {0, "driver dock approach", TRAVEL, NO_TOOL, 0, 0, 0, 0, false},
  {0, "driver dock height", VERTICAL, NO_TOOL, 0, 0, 0, 0, false},
  {0, "driver slide in", SLIDE, DRIVER_TOOL, 0, 0, 0, 0, false},
  {0, "driver lift clear", VERTICAL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {1, "unscrew A approach", TRAVEL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {1, "unscrew A lower", VERTICAL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {1, "unscrew A", ACTUATE, DRIVER_TOOL, 0, 0, 0, 0, false},
  {1, "unscrew A lift clear", VERTICAL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {2, "deposit A approach", TRAVEL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {2, "deposit A lower", VERTICAL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {2, "deposit A", TRANSFER, DRIVER_TOOL, 0, 0, 0, 0, false},
  {2, "deposit A lift clear", VERTICAL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {3, "unscrew B approach", TRAVEL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {3, "unscrew B lower", VERTICAL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {3, "unscrew B", ACTUATE, DRIVER_TOOL, 0, 0, 0, 0, false},
  {3, "unscrew B lift clear", VERTICAL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {4, "deposit B approach", TRAVEL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {4, "deposit B lower", VERTICAL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {4, "deposit B", TRANSFER, DRIVER_TOOL, 0, 0, 0, 0, false},
  {4, "deposit B lift clear", VERTICAL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {5, "driver dock approach", TRAVEL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {5, "driver dock height", VERTICAL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {5, "driver slide out", SLIDE, NO_TOOL, 0, 0, 0, 0, false},
  {5, "driver lift clear", VERTICAL, NO_TOOL, 0, 0, 0, 0, false},
  {6, "gripper dock approach", TRAVEL, NO_TOOL, 0, 0, 0, 0, false},
  {6, "gripper dock height", VERTICAL, NO_TOOL, 0, 0, 0, 0, false},
  {6, "gripper slide in", SLIDE, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {6, "gripper lift clear", VERTICAL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {7, "grip housing approach", TRAVEL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {7, "grip housing lower", VERTICAL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {7, "grip housing", ACTUATE, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {7, "grip housing lift clear", VERTICAL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {8, "park housing approach", TRAVEL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {8, "park housing lower", VERTICAL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {8, "park housing", ACTUATE, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {8, "park housing lift clear", VERTICAL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {9, "extract worn gear approach", TRAVEL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {9, "extract worn gear lower", VERTICAL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {9, "extract worn gear", ACTUATE, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {9, "extract worn gear lift clear", VERTICAL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {10, "park worn gear approach", TRAVEL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {10, "park worn gear lower", VERTICAL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {10, "park worn gear", ACTUATE, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {10, "park worn gear lift clear", VERTICAL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {11, "extract donor gear approach", TRAVEL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {11, "extract donor gear lower", VERTICAL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {11, "extract donor gear", ACTUATE, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {11, "extract donor gear lift clear", VERTICAL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {12, "fit good gear approach", TRAVEL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {12, "fit good gear lower", VERTICAL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {12, "fit good gear", ACTUATE, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {12, "fit good gear lift clear", VERTICAL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {13, "retrieve housing approach", TRAVEL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {13, "retrieve housing lower", VERTICAL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {13, "retrieve housing", ACTUATE, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {13, "retrieve housing lift clear", VERTICAL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {14, "refit housing approach", TRAVEL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {14, "refit housing lower", VERTICAL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {14, "refit housing", ACTUATE, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {14, "refit housing lift clear", VERTICAL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {15, "gripper dock approach", TRAVEL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {15, "gripper dock height", VERTICAL, GRIPPER_TOOL, 0, 0, 0, 0, false},
  {15, "gripper slide out", SLIDE, NO_TOOL, 0, 0, 0, 0, false},
  {15, "gripper lift clear", VERTICAL, NO_TOOL, 0, 0, 0, 0, false},
  {16, "driver dock approach", TRAVEL, NO_TOOL, 0, 0, 0, 0, false},
  {16, "driver dock height", VERTICAL, NO_TOOL, 0, 0, 0, 0, false},
  {16, "driver slide in", SLIDE, DRIVER_TOOL, 0, 0, 0, 0, false},
  {16, "driver lift clear", VERTICAL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {17, "retrieve A approach", TRAVEL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {17, "retrieve A lower", VERTICAL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {17, "retrieve A", TRANSFER, DRIVER_TOOL, 0, 0, 0, 0, false},
  {17, "retrieve A lift clear", VERTICAL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {17, "fasten A approach", TRAVEL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {17, "fasten A lower", VERTICAL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {17, "fasten A", ACTUATE, DRIVER_TOOL, 0, 0, 0, 0, false},
  {17, "fasten A lift clear", VERTICAL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {18, "retrieve B approach", TRAVEL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {18, "retrieve B lower", VERTICAL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {18, "retrieve B", TRANSFER, DRIVER_TOOL, 0, 0, 0, 0, false},
  {18, "retrieve B lift clear", VERTICAL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {18, "fasten B approach", TRAVEL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {18, "fasten B lower", VERTICAL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {18, "fasten B", ACTUATE, DRIVER_TOOL, 0, 0, 0, 0, false},
  {18, "fasten B lift clear", VERTICAL, DRIVER_TOOL, 0, 0, 0, 0, false},
  {19, "park clear", TRAVEL, DRIVER_TOOL, 0, 0, 0, 0, false},
};
constexpr unsigned routeSize = sizeof(route)/sizeof(route[0]);
constexpr uint32_t SETTLE_MS = 200;
constexpr uint32_t ROUTE_MARGIN_MS = 450;

inline int spanSteps(int a, int b) { return a>b?a-b:b-a; }
inline int lineTarget(int from, int to, unsigned tick, unsigned total) {
  return from + int((int64_t(to-from) * tick) / total);
}

// Each stepper changes at most one phase per tick. A late tick never catches
// up by skipping phases. No relative drift from rounding successive targets.
inline bool validPoint(const Waypoint& w, int y, int l, int s, ToolClass before) {
  if (!w.verified || w.yaw < -YAW_LIMIT_STEPS || w.yaw > YAW_LIMIT_STEPS ||
      w.spin < -SPIN_LIMIT_STEPS || w.spin > SPIN_LIMIT_STEPS ||
      w.lift < LIFT_MIN_US || w.lift > LIFT_MAX_US ||
      w.duration < 50 || w.duration > 15000) return false;
  const int dy=spanSteps(y,w.yaw), dl=spanSteps(l,w.lift), ds=spanSteps(s,w.spin);
  if ((dy||ds) && w.duration+SETTLE_MS+ROUTE_MARGIN_MS >= COIL_ON_MAX_MS) return false;
  // A combined spindle/lift row must also respect the slower lift tick.
  if (dl && ds && uint32_t(ds)*MANUAL_JOG_LIFT_STEP_MS>w.duration) return false;
  if (uint32_t(dy)*MANUAL_JOG_STEP_MS>w.duration ||
      uint32_t(ds)*MANUAL_JOG_STEP_MS>w.duration ||
      uint32_t(dl)*MANUAL_JOG_LIFT_STEP_MS>w.duration) return false;
  if (w.kind!=SLIDE && w.tool!=before) return false;
  if (w.kind==TRAVEL)
    return l==LIFT_CLEARANCE_US && w.lift==l && (before==NO_TOOL || ds==0);
  if (w.kind==VERTICAL) return !dy && !ds;
  if (w.kind==SLIDE)
    return ((before==NO_TOOL)!=(w.tool==NO_TOOL)) && dy && ds && !dl && l!=LIFT_CLEARANCE_US;
  if (w.kind==ACTUATE) return !dy && ds && before!=NO_TOOL;
  return w.kind==TRANSFER && !dy && !ds && before==DRIVER_TOOL;
}
inline bool validateRoute() {
  if (!MECHANISM_VERIFIED || !homingCalibrated) return false;
  int y=0, l=LIFT_CLEARANCE_US, s=0;
  ToolClass tool=NO_TOOL;
  for (unsigned i=0; i<routeSize; ++i) {
    const Waypoint& w=route[i];
    if (!validPoint(w,y,l,s,tool)) return false;
    if (w.yaw*YAW_HOME_SEEK_DIR>=0) return false;
    if (!i && spanSteps(0,w.yaw)<=YAW_HOME_RELEASE_BUDGET_STEPS) return false;
    y=w.yaw; l=w.lift; s=w.spin; tool=w.tool;
  }
  return true;
}

#endif
static bool repairReady=false;
static unsigned pointIndex=0;
static bool bootContactsClear=false;
static_assert(PIN_YAW[0]==0 && PIN_YAW[1]==1 && PIN_YAW[2]==3 && PIN_YAW[3]==4, "J4 pin order");
static_assert(PIN_SPIN[0]==5 && PIN_SPIN[1]==6 && PIN_SPIN[2]==7 && PIN_SPIN[3]==21, "J5 pin order");
static_assert(PIN_LIFT_SERVO==10 && PIN_AUX_UNUSED==20 && PIN_SPARE_UNUSED==9, "J8-J10 Rev E");
static_assert(PIN_HOME_YAW==18 && PIN_HOME_LIFT==19 && PIN_SEAT==2 && PIN_ID==8, "J11-J14 Rev E");

#if ARDUINO_USB_CDC_ON_BOOT
#error "Rev E requires USB CDC on boot disabled"
#endif
#if !CONFIG_IDF_TARGET_ESP32C3
#error "Select ESP32-C3"
#endif

// Arduino's sketch preprocessor emits prototypes before these definitions.
struct CommandRequest;
enum HomeStage : uint8_t;
static WebServer server(80);
static const uint8_t INPUT_PINS[4] = {PIN_HOME_YAW, PIN_HOME_LIFT, PIN_SEAT, PIN_ID};

// Shared state snapshot copied under stateMux so HTTP handlers never race or block motion/lease service.
struct StateSnapshot {
  uint32_t boot;
  uint32_t uptime;
  int resetReason;
  uint8_t settled;
  unsigned point;
  const char* next;
  unsigned stage;
  unsigned total;
  uint8_t rawBits;
  uint8_t stableBits;
  bool ready;
  bool armed;
  bool busy;
  bool fault;
  bool homed;
  uint32_t seq;
  int pos[3];
  const char* state;
};

static portMUX_TYPE stateMux = portMUX_INITIALIZER_UNLOCKED;
static StateSnapshot sharedSnap = {};
static TaskHandle_t motionTaskHandle = nullptr;
static bool apStarted = false;

// Motion-task-owned state (sole writer to actuators and input debounce state).
static uint8_t rawBits = 0;
static uint8_t stableBits = 0;
static uint8_t settledMask = 0;
static uint32_t changedAt[4] = {};
static uint32_t lastAgreeAt[4] = {};
static uint32_t edgeWinStart[4] = {};
static uint8_t edgeCount[4] = {};
static bool inputsSeeded = false;
static uint32_t bootId = 0;
static uint32_t lastSeq = 0;
static uint32_t lastSampleAt = 0;
static bool ready = false;
static bool armed = false;
static bool busy = false;
static bool fault = false;
static bool homed = false;
static int pos[3] = {0, calibrated ? LIFT_START_US : 0, 0};
static const char* reason = "disarmed";

static void disableBoardSerialAndUsb() {
  esp_log_level_set("*", ESP_LOG_NONE);
  Serial.end();
  // Release native USB Serial/JTAG pads so GPIO18/19 serve solely as dry-contact inputs (J11/J12).
  CLEAR_PERI_REG_MASK(
      USB_SERIAL_JTAG_CONF0_REG,
      USB_SERIAL_JTAG_USB_PAD_ENABLE |
          USB_SERIAL_JTAG_DP_PULLUP |
          USB_SERIAL_JTAG_DM_PULLUP |
          USB_SERIAL_JTAG_DP_PULLDOWN |
          USB_SERIAL_JTAG_DM_PULLDOWN);
  gpio_reset_pin((gpio_num_t)PIN_HOME_YAW);
  gpio_reset_pin((gpio_num_t)PIN_HOME_LIFT);
  // Release UART0 TX from GPIO21 (J5 IN4 via J3) and keep J9/J10 unused.
  gpio_reset_pin(GPIO_NUM_21);
}

static void configurePinsSafe() {
  for (int i = 0; i < 4; i++) {
    pinMode(INPUT_PINS[i], INPUT_PULLUP);
    // Drive output latches LOW before enabling drivers to avoid startup pulses.
    gpio_set_level((gpio_num_t)PIN_YAW[i], 0);
    pinMode(PIN_YAW[i], OUTPUT);
    digitalWrite(PIN_YAW[i], LOW);
    gpio_set_level((gpio_num_t)PIN_SPIN[i], 0);
    pinMode(PIN_SPIN[i], OUTPUT);
    digitalWrite(PIN_SPIN[i], LOW);
  }
  // Single lift servo on J8 (GPIO10) stays inactive until a calibrated arm command succeeds.
  pinMode(PIN_LIFT_SERVO, INPUT_PULLDOWN);
  // J9 (GPIO20, external R8 pulldown) and J10 (GPIO9/BOOT, external R9 pull-up) remain unused.
  pinMode(PIN_AUX_UNUSED, INPUT);
  pinMode(PIN_SPARE_UNUSED, INPUT);
}

static void publishSnapshot(uint32_t now) {
  portENTER_CRITICAL(&stateMux);
  sharedSnap.boot = bootId;
  sharedSnap.uptime = now;
  sharedSnap.settled=settledMask;
  sharedSnap.point=pointIndex;
  sharedSnap.next="";
#if R7_REPAIR
  sharedSnap.total=routeSize;
  sharedSnap.stage=pointIndex<routeSize ? route[pointIndex].stage : 0;
  if (pointIndex<routeSize) sharedSnap.next=route[pointIndex].name;
#endif
  sharedSnap.resetReason = int(esp_reset_reason());
  sharedSnap.rawBits = rawBits;
  sharedSnap.stableBits = stableBits;
  sharedSnap.ready = ready;
  sharedSnap.armed = armed;
  sharedSnap.busy = busy;
  sharedSnap.fault = fault;
  sharedSnap.homed = homed;
  sharedSnap.seq = lastSeq;
  sharedSnap.pos[0] = pos[0];
  sharedSnap.pos[1] = pos[1];
  sharedSnap.pos[2] = pos[2];
  sharedSnap.state = reason;
  portEXIT_CRITICAL(&stateMux);
}

static StateSnapshot readSnapshot() {
  StateSnapshot copy;
  portENTER_CRITICAL(&stateMux);
  copy = sharedSnap;
  portEXIT_CRITICAL(&stateMux);
  return copy;
}

static void sampleInputs(uint32_t now) {
  if (!inputsSeeded) {
    for (int i = 0; i < 4; i++) {
      bool v = digitalRead(INPUT_PINS[i]) == LOW;
      bitWrite(rawBits, i, v);
      bitWrite(stableBits, i, 0);
      changedAt[i] = now;
      lastAgreeAt[i] = now;
      edgeWinStart[i] = now;
      edgeCount[i] = 0;
    }
    settledMask = 0;
    inputsSeeded = true;
    lastSampleAt = now;
    return;
  }

  for (int i = 0; i < 4; i++) {
    bool v = digitalRead(INPUT_PINS[i]) == LOW;
    bool prevRaw = bitRead(rawBits, i) != 0;
    if (v != prevRaw) {
      bitWrite(rawBits, i, v);
      changedAt[i] = now;
      bitWrite(settledMask, i, 0);
      if (uint32_t(now - edgeWinStart[i]) > INPUT_CHATTER_WINDOW_MS) {
        edgeWinStart[i] = now;
        edgeCount[i] = 1;
      } else if (edgeCount[i] < 255) {
        edgeCount[i]++;
      }
    } else if (uint32_t(now - edgeWinStart[i]) > INPUT_CHATTER_WINDOW_MS) {
      edgeWinStart[i] = now;
      edgeCount[i] = 0;
    }

    if (uint32_t(now - changedAt[i]) >= INPUT_DEBOUNCE_MS) {
      bitWrite(stableBits, i, v);
      bitWrite(settledMask, i, 1);
    }

    bool stableV = bitRead(stableBits, i) != 0;
    if ((settledMask & (1U << i)) && v == stableV) {
      lastAgreeAt[i] = now;
    }
  }
  lastSampleAt = now;
}

static void sendStatusJson(const StateSnapshot& s) {
  char data[900];
  int n = snprintf(
      data, sizeof(data),
      "{\"board\":\"R7-RevE\",\"boot\":%lu,\"uptime\":%lu,\"reset\":%d,\"raw\":%d,\"switches\":%d,"
      "\"bench\":%d,\"ready\":%d,\"armed\":%d,\"busy\":%d,\"fault\":%d,\"homed\":%d,\"seq\":%lu,"
      "\"firmware\":\"R7-E-2\",\"settled\":%u,\"bootContactsClear\":%d,\"calibrated\":%d,"
      "\"repair\":%d,\"routeReady\":%d,\"point\":%u,\"total\":%u,\"stage\":%u,\"next\":\"%s\","
      "\"homeReady\":%d,\"yawSteps\":%d,\"liftUs\":%d,\"spinSteps\":%d,\"state\":\"%s\"}",
      (unsigned long)s.boot, (unsigned long)s.uptime, s.resetReason, s.rawBits, s.stableBits,
      int(R7_BENCH), s.ready ? 1 : 0, s.armed ? 1 : 0, s.busy ? 1 : 0, s.fault ? 1 : 0,
      s.homed ? 1 : 0, (unsigned long)s.seq, unsigned(s.settled),int(bootContactsClear),
      int(calibrated),int(R7_REPAIR),int(repairReady),s.point,s.total,s.stage,s.next,
      int(s.ready && homingCalibrated), s.pos[0], s.pos[1], s.pos[2], s.state);
  server.sendHeader("Cache-Control", "no-store");
  if (n <= 0 || size_t(n) >= sizeof(data)) {
    server.send(500, "application/json", "{\"error\":\"status overflow\"}");
    return;
  }
  server.send(200, "application/json", data);
}

static void handleStatus() {
  sendStatusJson(readSnapshot());
}

static void handleRoot() {
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "text/html", R"PAGE(<meta name="viewport" content="width=device-width"><style>body{background:#142020;color:#c8f8df;font:18px system-ui;padding:18px}</style><h2>Lazarus / R7</h2><p>Read-only diagnostics</p><pre id="readout">Connecting</pre><script>setInterval(async()=>{try{let s=await(await fetch('/v1/status',{signal:AbortSignal.timeout(800)})).json();readout.textContent=['Base home','Lift home','Seat','ID'].map((n,i)=>n+'   '+(s.switches>>i&1?'CLOSED':'open')).join('\n')+'\nHomed       '+(s.homed?'YES':'no')+'\n\n'+JSON.stringify(s,null,2)}catch{readout.textContent='OFFLINE'}},1000)</script>)PAGE");
}

#if R7_BENCH
// No motion on boot. Supervised service advances only one verified endpoint per explicit request.
enum CmdOp : uint8_t {
  CMD_NONE = 0,
  CMD_STOP,
  CMD_ARM,
  CMD_PULSE,
  CMD_JOG,
  CMD_HOME,
  CMD_NEXT,
  CMD_UNKNOWN
};

enum HomeStage : uint8_t {
  HOME_NONE = 0,
  HOME_LIFT_SEEK,
  HOME_LIFT_RELEASE,
  HOME_LIFT_REAPPROACH,
  HOME_LIFT_CLEARANCE,
  HOME_YAW_SEEK,
  HOME_YAW_RELEASE,
  HOME_YAW_REAPPROACH
};

struct CommandRequest {
  uint32_t id;
  CmdOp op;
  bool hasBoot;
  bool hasSeq;
  uint32_t queuedAt;
  uint32_t point;
  bool hasPoint;
  bool hasAxis;
  bool hasDelta;
  uint32_t boot;
  uint32_t seq;
  int axis;
  int delta;
};

struct CommandReply {
  uint32_t id;
  int httpCode;
  StateSnapshot snap;
};

static SemaphoreHandle_t cmdDoneSem = nullptr;
static bool cmdPending = false;
static uint32_t nextCmdId = 1;
static CommandRequest cmdReq = {};
static CommandReply cmdReply = {};

static uint32_t staDisconnectCount = 0;
static uint32_t armDisconnectCount = 0;
static uint32_t lastStaPollAt = 0;

static const uint8_t PHASES[8] = {1, 3, 2, 6, 4, 12, 8, 9};
static int axis = 0;
static int target = 0;
static int phase[3] = {};
static uint32_t deadline = 0;
static uint32_t lastTickAt = 0;
static uint32_t leaseAt = 0;
static uint32_t coilAt = 0;
static bool coils = false;
static bool pwmAttached = false;

static HomeStage homeStage = HOME_NONE;
static uint32_t homeStartAt = 0;
static uint32_t stageStartAt = 0;
static uint32_t stageTravel = 0;
static bool liftCleared = false;
static bool liftLeftHome = false;
static bool yawOnHomeAtFinish = false;

static void onWifiEvent(arduino_event_t* event) {
  if (event && event->event_id == ARDUINO_EVENT_WIFI_AP_STADISCONNECTED) {
    __atomic_add_fetch(&staDisconnectCount, 1U, __ATOMIC_RELAXED);
  }
}

static bool secureEquals(const String& provided, const char* expected) {
  if (!expected) return false;
  size_t expectedLen = strlen(expected);
  if (expectedLen == 0) return false;
  size_t providedLen = provided.length();
  uint8_t diff = (providedLen == expectedLen) ? 0 : 1;
  for (size_t i = 0; i < expectedLen; i++) {
    uint8_t a = (i < providedLen) ? uint8_t(provided[i]) : 0;
    diff |= a ^ uint8_t(expected[i]);
  }
  return diff == 0;
}

static bool parseStrictUInt32(const String& s, uint32_t& out) {
  size_t len = s.length();
  if (len == 0 || len > 10) return false;
  uint64_t val = 0;
  for (size_t i = 0; i < len; i++) {
    char c = s[i];
    if (c < '0' || c > '9') return false;
    val = val * 10 + uint64_t(c - '0');
    if (val > UINT32_MAX) return false;
  }
  out = uint32_t(val);
  return true;
}

static bool parseStrictInt(const String& s, int& out) {
  size_t len = s.length();
  if (len == 0 || len > 11) return false;
  size_t i = 0;
  bool neg = false;
  if (s[0] == '-') {
    neg = true;
    i = 1;
    if (len == 1) return false;
  }
  int64_t val = 0;
  for (; i < len; i++) {
    char c = s[i];
    if (c < '0' || c > '9') return false;
    val = val * 10 + int64_t(c - '0');
    if ((!neg && val > INT_MAX) || (neg && -val < INT_MIN)) return false;
  }
  out = int(neg ? -val : val);
  return true;
}

static uint32_t pulseToDuty(int pulseUs) {
  return (uint32_t(pulseUs) * 16383U + 10000U) / 20000U;
}

static bool isAsserted(uint8_t bits, uint8_t idx, int assertedLow) {
  if (assertedLow == 1) return bitRead(bits, idx) != 0;
  if (assertedLow == 0) return bitRead(bits, idx) == 0;
  return false;
}

static bool homeRawAsserted(uint8_t idx) {
  int pol = (idx == 0) ? HOME_YAW_ASSERTED_LOW : HOME_LIFT_ASSERTED_LOW;
  return isAsserted(rawBits, idx, pol);
}

static bool homeStableAsserted(uint8_t idx) {
  int pol = (idx == 0) ? HOME_YAW_ASSERTED_LOW : HOME_LIFT_ASSERTED_LOW;
  return isAsserted(stableBits, idx, pol);
}

static bool homeAnyAsserted(uint8_t idx) {
  return homeRawAsserted(idx) || homeStableAsserted(idx);
}

static bool homeBothAsserted(uint8_t idx) {
  return (settledMask & (1U << idx)) && homeRawAsserted(idx) && homeStableAsserted(idx);
}

static bool homeBothReleased(uint8_t idx) {
  return (settledMask & (1U << idx)) && !homeRawAsserted(idx) && !homeStableAsserted(idx);
}

static bool driverOk(uint8_t bits) {
  return isAsserted(bits, 2, SEAT_ASSERTED_LOW) &&
         (DRIVER_ID_BIT == 0 || DRIVER_ID_BIT == 1) &&
         int(bitRead(bits, 3)) == DRIVER_ID_BIT;
}

static void releaseCoils() {
  for (int i = 0; i < 4; i++) {
    digitalWrite(PIN_YAW[i], LOW);
    digitalWrite(PIN_SPIN[i], LOW);
  }
  coils = false;
}

static void trip(const char* message, uint32_t now) {
  armed = false;
  busy = false;
  fault = true;
  ready = false;
  homed = false;
  homeStage = HOME_NONE;
  liftCleared = false;
  liftLeftHome = false;
  yawOnHomeAtFinish = false;
  reason = message;
  releaseCoils(); // Unloaded bench only. Lift holds its last commanded pulse if attached.
  publishSnapshot(now);
}

static bool stepLiftTo(int nextUs, uint32_t now) {
  if (!calibrated || !pwmAttached || nextUs<LIFT_MIN_US || nextUs>LIFT_MAX_US ||
      !ledcWrite(PIN_LIFT_SERVO, pulseToDuty(nextUs))) {
    trip("lift PWM error",now);
    return false;
  }
  pos[1]=nextUs;
  return true;
}

static void stepStepper(int a, int dir, uint32_t now) {
  if (!calibrated || (a != 0 && a != 2)) return;
  if (a == 0 && abs(pos[a] + dir) > YAW_LIMIT_STEPS) {
    trip("yaw travel limit", now);
    return;
  }
  if (a==2 && abs(pos[a]+dir)>SPIN_LIMIT_STEPS) {
    trip("spindle travel limit",now); return;
  }
  if (!coils) {
    coils = true;
    coilAt = now;
  }
  pos[a] += dir;
  phase[a] = (phase[a] + dir + 8) % 8;
  const uint8_t* pins = (a == 0) ? PIN_YAW : PIN_SPIN;
  for (int i = 0; i < 4; i++) {
    digitalWrite(pins[i], bitRead(PHASES[phase[a]], i));
  }
}

static bool checkContactHealth(uint32_t now) {
  for (int i = 0; i < 4; i++) {
    if (edgeCount[i] >= INPUT_CHATTER_MAX_EDGES) {
      trip("contact chatter", now);
      return false;
    }
  }
  if (uint32_t(now - lastAgreeAt[0]) > INPUT_INCONSISTENT_MS ||
      uint32_t(now - lastAgreeAt[1]) > INPUT_INCONSISTENT_MS) {
    trip("home contact unstable", now);
    return false;
  }
  return true;
}

static void enterHomeStage(HomeStage next, uint32_t now) {
  homeStage = next;
  stageStartAt = now;
  stageTravel = 0;
  lastTickAt = now;
}

static void serviceHoming(uint32_t now) {
  if (!homingCalibrated || !calibrated) {
    trip("homing uncalibrated", now);
    return;
  }
  if (uint32_t(now - homeStartAt) >= HOME_TOTAL_TIMEOUT_MS) {
    trip("home total timeout", now);
    return;
  }
  if (!checkContactHealth(now)) return;

  switch (homeStage) {
    case HOME_LIFT_SEEK: {
      if (uint32_t(now - stageStartAt) >= LIFT_HOME_STAGE_TIMEOUT_MS) {
        trip("lift seek timeout", now);
        return;
      }
      if (homeBothAsserted(1)) {
        enterHomeStage(HOME_LIFT_RELEASE, now);
        return;
      }
      if (homeRawAsserted(1)) return; // Wait for debounce before driving further.
      if (uint32_t(now - lastTickAt) < LIFT_HOME_STEP_MS) return;
      if (stageTravel >= uint32_t(LIFT_HOME_SEEK_BUDGET_US)) {
        trip("lift home missing", now);
        return;
      }
      int nextUs = pos[1] + LIFT_HOME_SEEK_DIR;
      if (nextUs < LIFT_MIN_US || nextUs > LIFT_MAX_US) {
        trip("lift seek limit", now);
        return;
      }
      if (!stepLiftTo(nextUs,now)) return;
      stageTravel++;
      lastTickAt = now;
      break;
    }

    case HOME_LIFT_RELEASE: {
      if (uint32_t(now - stageStartAt) >= LIFT_HOME_STAGE_TIMEOUT_MS) {
        trip("lift release timeout", now);
        return;
      }
      if (homeBothReleased(1)) {
        enterHomeStage(HOME_LIFT_REAPPROACH, now);
        return;
      }
      if (!homeRawAsserted(1)) return; // Wait for debounce release.
      if (uint32_t(now - lastTickAt) < LIFT_HOME_STEP_MS) return;
      if (stageTravel >= uint32_t(LIFT_HOME_RELEASE_BUDGET_US)) {
        trip("lift home stuck", now);
        return;
      }
      int nextUs = pos[1] - LIFT_HOME_SEEK_DIR;
      if (nextUs < LIFT_MIN_US || nextUs > LIFT_MAX_US) {
        trip("lift release limit", now);
        return;
      }
      if (!stepLiftTo(nextUs,now)) return;
      stageTravel++;
      lastTickAt = now;
      break;
    }

    case HOME_LIFT_REAPPROACH: {
      if (uint32_t(now - stageStartAt) >= LIFT_HOME_STAGE_TIMEOUT_MS) {
        trip("lift reapproach timeout", now);
        return;
      }
      if (homeBothAsserted(1)) {
        if (pos[1] == LIFT_CLEARANCE_US) {
          trip("lift clearance on home", now);
          return;
        }
        if ((LIFT_CLEARANCE_US > pos[1] ? 1 : -1) == LIFT_HOME_SEEK_DIR) {
          trip("lift clearance direction", now);
          return;
        }
        liftLeftHome = false;
        enterHomeStage(HOME_LIFT_CLEARANCE, now);
        return;
      }
      if (homeRawAsserted(1)) return;
      if (uint32_t(now - lastTickAt) < LIFT_HOME_SLOW_STEP_MS) return;
      if (stageTravel >= uint32_t(LIFT_HOME_REAPPROACH_BUDGET_US)) {
        trip("lift reapproach miss", now);
        return;
      }
      int nextUs = pos[1] + LIFT_HOME_SEEK_DIR;
      if (nextUs < LIFT_MIN_US || nextUs > LIFT_MAX_US) {
        trip("lift reapproach limit", now);
        return;
      }
      if (!stepLiftTo(nextUs,now)) return;
      stageTravel++;
      lastTickAt = now;
      break;
    }

    case HOME_LIFT_CLEARANCE: {
      if (uint32_t(now - stageStartAt) >= LIFT_HOME_STAGE_TIMEOUT_MS) {
        trip("lift clearance timeout", now);
        return;
      }
      if (homeBothReleased(1)) {
        liftLeftHome = true;
      } else if (liftLeftHome && homeAnyAsserted(1)) {
        trip("lift home contradictory", now);
        return;
      }
      if (pos[1] == LIFT_CLEARANCE_US) {
        if (homeBothReleased(1)) {
          liftLeftHome = true;
          liftCleared = true;
          releaseCoils();
          enterHomeStage(HOME_YAW_SEEK, now);
          return;
        }
        if (!homeRawAsserted(1)) return; // Wait for debounce settle (bounded by stage deadline).
        trip("lift clearance blocked", now);
        return;
      }
      if (uint32_t(now - lastTickAt) < LIFT_HOME_STEP_MS) return;
      if (!liftLeftHome && stageTravel >= uint32_t(LIFT_HOME_RELEASE_BUDGET_US)) {
        if (!homeRawAsserted(1)) return; // allow release debounce, never advance
        trip("lift switch stuck", now);
        return;
      }
      if (stageTravel >= uint32_t(LIFT_MAX_US - LIFT_MIN_US)) {
        trip("lift clearance budget", now);
        return;
      }
      int dir = (LIFT_CLEARANCE_US > pos[1]) ? 1 : -1;
      int nextUs = pos[1] + dir;
      if (nextUs < LIFT_MIN_US || nextUs > LIFT_MAX_US) {
        trip("lift clearance limit", now);
        return;
      }
      if (!stepLiftTo(nextUs,now)) return;
      stageTravel++;
      lastTickAt = now;
      break;
    }

    case HOME_YAW_SEEK: {
      if (!liftCleared || pos[1] != LIFT_CLEARANCE_US || !homeBothReleased(1)) {
        trip("lift clearance lost", now);
        return;
      }
      if (uint32_t(now - stageStartAt) >= YAW_HOME_STAGE_TIMEOUT_MS) {
        trip("yaw seek timeout", now);
        return;
      }
      if (homeBothAsserted(0)) {
        enterHomeStage(HOME_YAW_RELEASE, now);
        return;
      }
      if (homeRawAsserted(0)) return;
      if (uint32_t(now - lastTickAt) < YAW_HOME_STEP_MS) return;
      if (stageTravel >= uint32_t(YAW_HOME_SEEK_BUDGET_STEPS)) {
        trip("yaw home missing", now);
        return;
      }
      stepStepper(0, YAW_HOME_SEEK_DIR, now);
      stageTravel++;
      lastTickAt = now;
      break;
    }

    case HOME_YAW_RELEASE: {
      if (!liftCleared || pos[1] != LIFT_CLEARANCE_US || !homeBothReleased(1)) {
        trip("lift clearance lost", now);
        return;
      }
      if (uint32_t(now - stageStartAt) >= YAW_HOME_STAGE_TIMEOUT_MS) {
        trip("yaw release timeout", now);
        return;
      }
      if (homeBothReleased(0)) {
        enterHomeStage(HOME_YAW_REAPPROACH, now);
        return;
      }
      if (!homeRawAsserted(0)) return;
      if (uint32_t(now - lastTickAt) < YAW_HOME_STEP_MS) return;
      if (stageTravel >= uint32_t(YAW_HOME_RELEASE_BUDGET_STEPS)) {
        trip("yaw home stuck", now);
        return;
      }
      stepStepper(0, -YAW_HOME_SEEK_DIR, now);
      stageTravel++;
      lastTickAt = now;
      break;
    }

    case HOME_YAW_REAPPROACH: {
      if (!liftCleared || pos[1] != LIFT_CLEARANCE_US || !homeBothReleased(1)) {
        trip("lift clearance lost", now);
        return;
      }
      if (uint32_t(now - stageStartAt) >= YAW_HOME_STAGE_TIMEOUT_MS) {
        trip("yaw reapproach timeout", now);
        return;
      }
      if (homeBothAsserted(0)) {
        pos[0] = 0;
        homed = true;
        yawOnHomeAtFinish = true;
        busy = false;
        homeStage = HOME_NONE;
        releaseCoils();
        reason = "homed";
        return;
      }
      if (homeRawAsserted(0)) return;
      if (uint32_t(now - lastTickAt) < YAW_HOME_SLOW_STEP_MS) return;
      if (stageTravel >= uint32_t(YAW_HOME_REAPPROACH_BUDGET_STEPS)) {
        trip("yaw reapproach miss", now);
        return;
      }
      stepStepper(0, YAW_HOME_SEEK_DIR, now);
      stageTravel++;
      lastTickAt = now;
      break;
    }

    default:
      trip("home state error", now);
      break;
  }
}

#if R7_REPAIR

// Included only in the motion task translation unit, after the pin helpers.
// Route data are immutable. The network cannot provide a raw motion target.
static int origin[3];
static uint32_t pointStart, lastRouteTick, settleStart;
static unsigned routeTick, routeTicks;
static bool settling = false;

static bool matchesTool(uint8_t bits, ToolClass tool) {
  const bool seated=isAsserted(bits,2,SEAT_ASSERTED_LOW);
  if (tool==NO_TOOL) return !seated;
  return seated && (tool==DRIVER_TOOL ? driverOk(bits) : !driverOk(bits));
}
static bool toolStable(ToolClass tool) {
  return (settledMask & 12)==12 && matchesTool(rawBits,tool) && matchesTool(stableBits,tool);
}
static ToolClass currentTool() {
  return pointIndex ? route[pointIndex-1].tool : NO_TOOL;
}
static int startPoint(const CommandRequest& req, uint32_t now) {
  if (!repairReady || !homed || busy || !armed || pointIndex>=routeSize ||
      !req.hasPoint || req.point!=pointIndex || !toolStable(currentTool()) ||
      !homeBothReleased(1)) return 409;
  const Waypoint& w=route[pointIndex];
  if (!validPoint(w,pos[0],pos[1],pos[2],currentTool())) return 409;
  if (pointIndex && !homeBothReleased(0)) return 409;
  if (!pointIndex && (!yawOnHomeAtFinish || !homeBothAsserted(0))) return 409;
  for (unsigned i=0;i<3;++i) origin[i]=pos[i];
  routeTicks=1;
  for (int n : {spanSteps(w.yaw,pos[0]),spanSteps(w.lift,pos[1]),spanSteps(w.spin,pos[2])})
    if (unsigned(n)>routeTicks) routeTicks=unsigned(n);
  routeTick=0;
  pointStart=lastRouteTick=now;
  settling=false;
  busy=true;
  reason=w.name;
  return 200;
}

static void servicePoint(uint32_t now) {
  if (!homed) return;
  if (!busy) {
    if (!toolStable(currentTool())) trip("tool changed at rest",now);
    return;
  }
  if (pointIndex>=routeSize) { trip("invalid point",now); return; }
  const Waypoint& w=route[pointIndex];
  if (w.kind!=SLIDE && !toolStable(currentTool())) { trip("tool lost",now); return; }
  if (uint32_t(now-pointStart)>w.duration+SETTLE_MS+ROUTE_MARGIN_MS) {
    trip("point deadline",now); return;
  }
  if (yawOnHomeAtFinish && spanSteps(pos[0],0)>=YAW_HOME_RELEASE_BUDGET_STEPS) {
    if (!homeRawAsserted(0)) return; // wait for debounce with no further movement
    trip("yaw home stuck",now); return;
  }
  if (settling) {
    if (uint32_t(now-settleStart)<SETTLE_MS || !toolStable(w.tool)) return;
    releaseCoils();
    liftCleared=pos[1]==LIFT_CLEARANCE_US;
    busy=false;
    ++pointIndex;
    reason=pointIndex==routeSize ? "inspect completed job" : "inspect before next";
    return;
  }
  const unsigned next=routeTick+1;
  if (uint32_t(now-pointStart)<(w.duration*next)/routeTicks ||
      uint32_t(now-lastRouteTick)<w.duration/routeTicks) return;
  const int y=lineTarget(origin[0],w.yaw,next,routeTicks);
  const int l=lineTarget(origin[1],w.lift,next,routeTicks);
  const int s=lineTarget(origin[2],w.spin,next,routeTicks);
  if (l!=pos[1] && !stepLiftTo(l,now)) return;
  if (y!=pos[0]) stepStepper(0,y>pos[0]?1:-1,now);
  if (fault) return;
  if (s!=pos[2]) stepStepper(2,s>pos[2]?1:-1,now);
  if (fault) return;
  lastRouteTick=now;
  routeTick=next;
  if (next==routeTicks) {settling=true;settleStart=now;}
}

#endif
static void serviceBench(uint32_t now) {
  if (!armed) return;
  if (!calibrated || !ready) {
    trip("uncalibrated", now);
    return;
  }
  if (uint32_t(now - leaseAt) > LEASE_TIMEOUT_MS) {
    trip("lease lost", now);
    return;
  }
  if (__atomic_load_n(&staDisconnectCount, __ATOMIC_RELAXED) != armDisconnectCount) {
    trip("station lost", now);
    return;
  }
  if (uint32_t(now - lastStaPollAt) >= STA_POLL_INTERVAL_MS) {
    lastStaPollAt = now;
    if (WiFi.softAPgetStationNum() < 1) {
      trip("station lost", now);
      return;
    }
  }
  if (coils && uint32_t(now - coilAt) > COIL_ON_MAX_MS) {
    trip("coil time limit", now);
    return;
  }
  if (!checkContactHealth(now)) return;

  if (homeStage != HOME_NONE) {
    serviceHoming(now);
    return;
  }

  if (homeAnyAsserted(1)) {
    trip("home contact", now);
    return;
  }
  if (homeBothReleased(0)) {
    yawOnHomeAtFinish = false;
  } else if (homeAnyAsserted(0)) {
    if (!yawOnHomeAtFinish) {
      trip("home contact", now);
      return;
    }
    if (!R7_REPAIR && busy && axis == 0 && homingCalibrated &&
        abs(pos[0]) > YAW_HOME_RELEASE_BUDGET_STEPS) {
      trip("yaw home stuck", now);
      return;
    }
  }
#if R7_REPAIR
  servicePoint(now);
  return;
#endif
  if (!busy) return;
  if (axis == 2 && (!driverOk(rawBits) || !driverOk(stableBits))) {
    trip("tool lost", now);
    return;
  }
  if (int32_t(now - deadline) >= 0) {
    trip("timeout", now);
    return;
  }
  uint32_t interval = (axis == 1) ? MANUAL_JOG_LIFT_STEP_MS : MANUAL_JOG_STEP_MS;
  if (uint32_t(now - lastTickAt) < interval) return;

  if (pos[axis]==target) {
    releaseCoils();
    busy=false;
    reason="jog complete";
    return;
  }
  int dir = (target > pos[axis]) ? 1 : -1;
  if (axis == 1) {
    int nextUs = pos[1] + dir;
    if (nextUs < LIFT_MIN_US || nextUs > LIFT_MAX_US) {
      trip("lift limit", now);
      return;
    }
    if (!stepLiftTo(nextUs,now)) return;
    if (homingCalibrated) {
      liftCleared = homed && pos[1] == LIFT_CLEARANCE_US && homeBothReleased(1);
    }
  } else {
    stepStepper(axis, dir, now);
  }
  lastTickAt = now;
  if (axis == 1 && pos[axis] == target) {
    busy = false;
    reason = "lift holding";
  }
}

static int applyCommand(const CommandRequest& req, uint32_t now) {
  if (req.op == CMD_STOP) {
    trip("stopped", now);
    return 200;
  }
  if (uint32_t(now-req.queuedAt)>=CMD_WAIT_TIMEOUT_MS) return 503;
  if (!ready || !calibrated || fault || !req.hasBoot || !req.hasSeq ||
      req.boot != bootId || lastSeq == UINT32_MAX || req.seq != lastSeq + 1) {
    return 409;
  }

  if (req.op == CMD_ARM && !armed && now > ARM_BOOT_SETTLE_MS &&
      settledMask == 0x0F && !homeAnyAsserted(0) && !homeAnyAsserted(1) &&
      edgeCount[0] < INPUT_CHATTER_MAX_EDGES && edgeCount[1] < INPUT_CHATTER_MAX_EDGES &&
      edgeCount[2] < INPUT_CHATTER_MAX_EDGES && edgeCount[3] < INPUT_CHATTER_MAX_EDGES &&
      uint32_t(now - lastAgreeAt[0]) <= INPUT_INCONSISTENT_MS &&
      uint32_t(now - lastAgreeAt[1]) <= INPUT_INCONSISTENT_MS &&
      WiFi.softAPgetStationNum() >= 1) {
#if R7_REPAIR
    if (!toolStable(NO_TOOL)) return 409;
#endif
    if (!pwmAttached) {
      if (!ledcAttach(PIN_LIFT_SERVO, 50, 14)) {
        trip("PWM failed", now);
        return 200;
      }
      pwmAttached = true;
    }
    if (!stepLiftTo(LIFT_START_US,now)) return 200;
    armed = true;
    homed = false;
    liftCleared = false;
    liftLeftHome = false;
    yawOnHomeAtFinish = false;
    homeStage = HOME_NONE;
    armDisconnectCount = __atomic_load_n(&staDisconnectCount, __ATOMIC_RELAXED);
    lastStaPollAt = now;
    leaseAt = now;
    reason = "bench armed";
    return 200;
  }

  if (armed && req.op == CMD_PULSE) {
    leaseAt = now;
    return 200;
  }

#if R7_REPAIR
  if (req.op==CMD_NEXT) return startPoint(req,now);
  if (req.op==CMD_JOG || (req.op==CMD_HOME && (homed || pointIndex || !toolStable(NO_TOOL)))) return 409;
#endif
  if (armed && !busy && req.op == CMD_JOG) {
    if (!req.hasAxis || !req.hasDelta) return 400;
    int a = req.axis;
    int d = req.delta;
    if (a < 0 || a > 2 || d == 0 || d < -64 || d > 64 || (a == 1 && (d < -15 || d > 15))) {
      return 400;
    }
    int64_t t64 = int64_t(pos[a]) + int64_t(d);
    if (a == 0) {
      bool clearOk = (homed && homingCalibrated)
                         ? (liftCleared && pos[1] == LIFT_CLEARANCE_US && homeBothReleased(1))
                         : (pos[1] == LIFT_START_US);
      if (!clearOk || t64 < -YAW_LIMIT_STEPS || t64 > YAW_LIMIT_STEPS) return 409;
      if (yawOnHomeAtFinish && homeAnyAsserted(0) && homingCalibrated) {
        int dir = (d > 0) ? 1 : -1;
        if (dir == YAW_HOME_SEEK_DIR) return 409; // Refuse driving further into base home stop.
      }
    } else if (a == 1) {
      if (t64 < LIFT_MIN_US || t64 > LIFT_MAX_US) return 409;
    } else if (a == 2) {
      if (t64 < -SPIN_LIMIT_STEPS || t64 > SPIN_LIMIT_STEPS ||
          !driverOk(stableBits) || !driverOk(rawBits)) {
        return 409;
      }
    }
    axis = a;
    target = int(t64);
    busy = true;
    reason = "moving";
    lastTickAt = now;
    deadline = now + MANUAL_JOG_TIMEOUT_MS;
    return 200;
  }

  if (armed && !busy && req.op == CMD_HOME) {
    if (!HOME_ENABLED || !homingCalibrated || settledMask != 0x0F ||
        uint32_t(now - leaseAt) > LEASE_TIMEOUT_MS ||
        WiFi.softAPgetStationNum() < 1) {
      return 409;
    }
    if (edgeCount[0] >= INPUT_CHATTER_MAX_EDGES || edgeCount[1] >= INPUT_CHATTER_MAX_EDGES ||
        uint32_t(now - lastAgreeAt[0]) > INPUT_INCONSISTENT_MS ||
        uint32_t(now - lastAgreeAt[1]) > INPUT_INCONSISTENT_MS) {
      return 409;
    }
    releaseCoils();
    homed = false;
    liftCleared = false;
    liftLeftHome = false;
    yawOnHomeAtFinish = false;
    busy = true;
    reason = "homing";
    homeStartAt = now;
    enterHomeStage(HOME_LIFT_SEEK, now);
    return 200;
  }

  return 409;
}

static void processPendingCommand(uint32_t now) {
  CommandRequest req = {};
  bool hasReq = false;
  portENTER_CRITICAL(&stateMux);
  if (cmdPending) {
    req = cmdReq;
    cmdPending = false;
    hasReq = true;
  }
  portEXIT_CRITICAL(&stateMux);
  if (!hasReq) return;

  int code = applyCommand(req, now);
  if (code == 200 && req.op != CMD_STOP) lastSeq = req.seq;
  publishSnapshot(now);
  CommandReply rep = {};
  rep.id = req.id;
  rep.httpCode = code;
  rep.snap = readSnapshot();
  portENTER_CRITICAL(&stateMux);
  cmdReply = rep;
  portEXIT_CRITICAL(&stateMux);
  if (cmdDoneSem) xSemaphoreGive(cmdDoneSem);
}

static void handleCommand() {
  if (!secureEquals(server.header("X-R7-Key"), R7_TOKEN)) {
    server.sendHeader("Cache-Control", "no-store");
    server.send(403);
    return;
  }

  CommandRequest req = {};
  String op = server.arg("op");
  if (op == "stop") req.op = CMD_STOP;
  else if (op == "arm") req.op = CMD_ARM;
  else if (op == "pulse") req.op = CMD_PULSE;
  else if (op == "jog") req.op = CMD_JOG;
  else if (op == "home") req.op = CMD_HOME;
  else if (op == "next") req.op = CMD_NEXT;
  else req.op = CMD_UNKNOWN;
  if (server.hasArg("point")) req.hasPoint=parseStrictUInt32(server.arg("point"),req.point);

  if (server.hasArg("boot")) req.hasBoot = parseStrictUInt32(server.arg("boot"), req.boot);
  if (server.hasArg("seq")) req.hasSeq = parseStrictUInt32(server.arg("seq"), req.seq);
  if (server.hasArg("axis")) req.hasAxis = parseStrictInt(server.arg("axis"), req.axis);
  if (server.hasArg("delta")) req.hasDelta = parseStrictInt(server.arg("delta"), req.delta);

  if (!cmdDoneSem || !motionTaskHandle) {
    server.sendHeader("Cache-Control", "no-store");
    server.send(503);
    return;
  }

  // Drain any stale completion token before queuing this request.
  xSemaphoreTake(cmdDoneSem, 0);
  req.queuedAt=millis();
  uint32_t myId = 0;
  portENTER_CRITICAL(&stateMux);
  bool accepted = !cmdPending;
  if (accepted) {
    myId = nextCmdId++;
    if (myId == 0) myId = nextCmdId++;
    req.id = myId;
    cmdReq = req;
    cmdPending = true;
  }
  portEXIT_CRITICAL(&stateMux);
  if (!accepted) {
    server.sendHeader("Cache-Control", "no-store");
    server.send(409);
    return;
  }

  xTaskNotifyGive(motionTaskHandle);
  uint32_t waitStart = millis();
  CommandReply rep = {};
  bool gotReply = false;
  while (uint32_t(millis() - waitStart) < CMD_WAIT_TIMEOUT_MS) {
    uint32_t elapsed = uint32_t(millis() - waitStart);
    uint32_t remain = (elapsed < CMD_WAIT_TIMEOUT_MS) ? (CMD_WAIT_TIMEOUT_MS - elapsed) : 0;
    if (xSemaphoreTake(cmdDoneSem, pdMS_TO_TICKS(remain)) != pdTRUE) break;
    portENTER_CRITICAL(&stateMux);
    rep = cmdReply;
    portEXIT_CRITICAL(&stateMux);
    if (rep.id == myId) {
      gotReply = true;
      break;
    }
  }
  if (!gotReply) {
    portENTER_CRITICAL(&stateMux);
    if (cmdPending && cmdReq.id==myId && cmdReq.op!=CMD_STOP) cmdPending=false;
    portEXIT_CRITICAL(&stateMux);
    server.sendHeader("Cache-Control", "no-store");
    server.send(503);
    return;
  }

  if (rep.httpCode == 200) {
    sendStatusJson(rep.snap);
  } else {
    server.sendHeader("Cache-Control", "no-store");
    server.send(rep.httpCode);
  }
}
#endif

static void motionTaskFn(void*) {
  for (;;) {
    uint32_t now = millis();
#if R7_BENCH
    if (armed && inputsSeeded && uint32_t(now - lastSampleAt) > INPUT_SAMPLE_STALE_MS) {
      trip("service overrun", now);
    }
#endif
    sampleInputs(now);
#if R7_BENCH
    // Service stop before another step. Check interlocks before accepting anything else.
    portENTER_CRITICAL(&stateMux);
    bool stopping = cmdPending && cmdReq.op == CMD_STOP;
    portEXIT_CRITICAL(&stateMux);
    if (!stopping) serviceBench(now);
    processPendingCommand(now);
#endif
    publishSnapshot(now);
    ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(1));
  }
}

void setup() {
  disableBoardSerialAndUsb();
  configurePinsSafe();
  bootId = 0;

  sampleInputs(millis());
  bootContactsClear = (rawBits & 12)==0;
  publishSnapshot(millis());

#if R7_BENCH
  cmdDoneSem = xSemaphoreCreateBinary();
  WiFi.onEvent(onWifiEvent);
#endif
  WiFi.mode(WIFI_AP);
  if (strlen(R7_PASSWORD)<12 || strlen(R7_PASSWORD)>63 || strlen(R7_TOKEN)<32) {
    reason="configure local credentials";
    publishSnapshot(millis());
    return;
  }
  apStarted = WiFi.softAP("Lazarus-R7", R7_PASSWORD, 1, 0, 1);
  if (apStarted) {
    do { bootId = esp_random(); } while (!bootId);
    publishSnapshot(millis());
  }
  if (!apStarted) {
    reason = "ap failed";
    publishSnapshot(millis());
  }

  server.on("/v1/status", HTTP_GET, handleStatus);
  server.on("/", HTTP_GET, handleRoot);
#if R7_BENCH
  const char* keys[] = {"X-R7-Key"};
  server.collectHeaders(keys, 1);
  server.on("/v1/command", HTTP_POST, handleCommand);
#if R7_REPAIR
  repairReady=validateRoute();
#endif
  ready = apStarted && calibrated && bootContactsClear && cmdDoneSem && (!R7_REPAIR || repairReady);
  if (apStarted && !ready) {
    reason = !bootContactsClear ? "seat or ID closed at boot" :
             !calibrated ? "uncalibrated" : !cmdDoneSem ? "command task unavailable" : "route unverified";
  }
#else
  if (apStarted) reason="diagnostics only";
#endif
  publishSnapshot(millis());
  if (apStarted) {
    server.begin();
  }

  // Higher priority than loopTask (1) so slow/stalled Wi-Fi clients cannot block motion, inputs, or leases.
  if (xTaskCreate(motionTaskFn, "r7_motion", 4096, nullptr, 3, &motionTaskHandle) != pdPASS) {
    ready = false;
    fault = true;
    reason = "motion task failed";
    publishSnapshot(millis());
  }
}

void loop() {
  if (apStarted) {
    server.handleClient();
  }
  delay(1);
}
