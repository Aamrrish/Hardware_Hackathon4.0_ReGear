#pragma once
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
