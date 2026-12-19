#pragma once
// Diagnostics is the shipping build. Never guess these on a supported arm.
// Bench mode is for an isolated, unloaded drive with a known starting datum.
// After power-off setup, verify the initial lift pulse matches the actual supported pose.
// All travel is relative to that pose. Perform independent mechanical checks first.
#ifndef R7_BENCH
#define R7_BENCH 0
#endif
constexpr int LIFT_START_US=0, LIFT_MIN_US=0, LIFT_MAX_US=0;
constexpr int YAW_LIMIT_STEPS=0, SPIN_LIMIT_STEPS=0;
constexpr int DRIVER_ID_BIT=-1;
constexpr bool calibrated = LIFT_MIN_US>=800 && LIFT_MAX_US<=2200 &&
    LIFT_MIN_US<LIFT_START_US && LIFT_START_US<LIFT_MAX_US &&
    YAW_LIMIT_STEPS>0 && YAW_LIMIT_STEPS<=8192 &&
    SPIN_LIMIT_STEPS>0 && SPIN_LIMIT_STEPS<=8192 &&
    (DRIVER_ID_BIT==0 || DRIVER_ID_BIT==1);
