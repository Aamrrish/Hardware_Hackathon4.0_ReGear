#pragma once
#include "Profile.h"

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
