// Test harness only. Uses synthetic coordinates and mock drivers.
#include <cassert>
#include <initializer_list>
#include "Repair.h"
struct CommandRequest {bool hasPoint; unsigned point;};
unsigned pointIndex=0;
int pos[]={0,55,0};
bool repairReady=true,homed=true,busy=false,armed=true,fault=false;
bool yawOnHomeAtFinish=true,liftCleared=true;
uint8_t settledMask=15,rawBits=0,stableBits=0;
const char *reason="";
bool isAsserted(uint8_t b,int i,int pol){return ((b>>i)&1)==pol;}
bool driverOk(uint8_t b){return (b&12)==12;}
bool homeBothReleased(int i){return i==1 || !yawOnHomeAtFinish;}
bool homeBothAsserted(int i){return i==0 && yawOnHomeAtFinish;}
bool homeRawAsserted(int i){return homeBothAsserted(i);}
void trip(const char* why,uint32_t){fault=true;reason=why;busy=armed=false;}
bool stepLiftTo(int l,uint32_t){assert(spanSteps(pos[1],l)==1);pos[1]=l;return true;}
void stepStepper(int a,int d,uint32_t){pos[a]+=d;if(pos[0]>1)yawOnHomeAtFinish=false;}
void releaseCoils(){}
#include "RepairMotion.h"
int main(){
  assert(validateRoute());
  uint32_t now=0xffffff80u;
  assert(startPoint({true,1},now)==409);
  assert(startPoint({false,0},now)==409);
  for(unsigned i=0;i<routeSize;i++){
    const auto& w=route[i];
    assert(pointIndex==i);
    assert(startPoint({true,i},now)==200);
    assert(startPoint({true,i},now)==409);
    for(unsigned j=0;j<1000 && busy;j++){
      if(settling)rawBits=stableBits=w.tool==NO_TOOL?0:w.tool==DRIVER_TOOL?12:4;
      servicePoint(++now);
    }
    assert(!busy && !fault && pointIndex==i+1);
    assert(pos[0]==w.yaw && pos[1]==w.lift && pos[2]==w.spin);
  }
  assert(startPoint({true,pointIndex},now)==409);
  rawBits=0;servicePoint(++now);assert(fault && !armed);
  Waypoint invalid=route[0];invalid.verified=false;
  assert(!validPoint(invalid,0,55,0,NO_TOOL));
  invalid=route[0];invalid.duration=4999;
  assert(!validPoint(invalid,0,55,0,NO_TOOL));
  invalid=route[0];invalid.yaw=200;
  assert(!validPoint(invalid,0,55,0,NO_TOOL));
}
