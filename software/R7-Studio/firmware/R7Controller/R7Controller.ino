#include <WiFi.h>
#include <WebServer.h>
#include "Profile.h"
#include "LocalKeys.h"
#if ARDUINO_USB_CDC_ON_BOOT
#error "Rev E requires USB CDC on boot disabled"
#endif
#if !CONFIG_IDF_TARGET_ESP32C3
#error "Select ESP32-C3"
#endif

WebServer server(80);
const uint8_t inputs[]={18,19,2,8}, yawPins[]={0,1,3,4}, spinPins[]={5,6,7,21};
uint8_t rawBits=0, stableBits=0;
uint32_t changed[4]={}, bootId, lastSeq=0, lastSample=0;
bool ready=false,armed=false, busy=false, fault=false;
int pos[3]={0,LIFT_START_US,0};
const char* reason="disarmed";

void sampleInputs(){
  uint32_t now=millis();
  for(int i=0;i<4;i++){
    bool v=digitalRead(inputs[i])==LOW;
    if(v!=bitRead(rawBits,i)){ bitWrite(rawBits,i,v); changed[i]=now; }
    if(now-changed[i]>=25) bitWrite(stableBits,i,v);
  }
  lastSample=now;
}
void status(){
  char data[520];
  snprintf(data,sizeof(data),
    "{\"board\":\"R7-RevE\",\"boot\":%lu,\"uptime\":%lu,\"reset\":%d,\"raw\":%d,\"switches\":%d,"
    "\"bench\":%d,\"ready\":%d,\"armed\":%d,\"busy\":%d,\"fault\":%d,\"seq\":%lu,"
    "\"yawSteps\":%d,\"liftUs\":%d,\"spinSteps\":%d,\"state\":\"%s\"}",
    (unsigned long)bootId,(unsigned long)millis(),int(esp_reset_reason()),rawBits,stableBits,
    int(R7_BENCH),ready,armed,busy,fault,(unsigned long)lastSeq,pos[0],pos[1],pos[2],reason);
  server.sendHeader("Cache-Control","no-store");
  server.send(200,"application/json",data);
}

#if R7_BENCH
// No automatic boot motion, homing, recipe execution or network-triggered rearm after fault.
const uint8_t phases[]={1,3,2,6,4,12,8,9};
int axis=0, target=0, phase[3]={};
uint32_t deadline=0,nextTick=0,leaseAt=0,coilAt=0;
bool coils=false;
void releaseCoils(){
  for(int i=0;i<4;i++){digitalWrite(yawPins[i],LOW); digitalWrite(spinPins[i],LOW);}
  coils=false;
}
void trip(const char* message){
  armed=false; busy=false; fault=true; reason=message;
  releaseCoils(); // Unloaded bench only. Lift holds its last commanded pulse.
}
bool driverOk(uint8_t bits){return (bits&4) && int(bitRead(bits,3))==DRIVER_ID_BIT;}
void serviceBench(){
  if(!armed)return;
  uint32_t now=millis();
  if(now-leaseAt>1200 || !WiFi.softAPgetStationNum()){trip("lease lost");return;}
  if((rawBits|stableBits)&3){trip("home contact");return;}
  if(coils && now-coilAt>5000){trip("coil time limit");return;}
  if(!busy)return;
  if(axis==2 && (!driverOk(rawBits)||!driverOk(stableBits))){trip("tool lost");return;}
  if(int32_t(now-deadline)>=0){trip("timeout");return;}
  if(int32_t(now-nextTick)<0)return;
  int dir=target>pos[axis]?1:-1;
  pos[axis]+=dir;
  if(axis==1){
    ledcWrite(10,(uint32_t(pos[1])*16383+10000)/20000);
  }else{
    if(!coils){coils=true;coilAt=now;}
    phase[axis]=(phase[axis]+dir+8)%8;
    const uint8_t* pins=axis==0?yawPins:spinPins;
    for(int i=0;i<4;i++) digitalWrite(pins[i],bitRead(phases[phase[axis]],i));
  }
  nextTick=now+(axis==1?12:6);
  if(pos[axis]==target){busy=false;reason="holding";}
}
void command(){
  if(server.header("X-R7-Key")!=R7_TOKEN){server.send(403);return;}
  String op=server.arg("op");
  if(op=="stop"){trip("stopped");status();return;}
  if(!ready||fault||server.arg("boot")!=String(bootId)||server.arg("seq")!=String(lastSeq+1)){
    server.send(409);return;
  }
  lastSeq++;
  if(op=="arm" && !armed && millis()>1500 && !((rawBits|stableBits)&3)){
    if(!ledcAttach(10,50,14)){trip("PWM failed");status();return;}
    ledcWrite(10,(uint32_t(LIFT_START_US)*16383+10000)/20000);
    armed=true;leaseAt=millis();reason="bench armed";
  }else if(armed && op=="pulse"){
    leaseAt=millis();
  }else if(armed && !busy && op=="jog"){
    int a=server.arg("axis").toInt(),d=server.arg("delta").toInt();
    if(a<0||a>2||String(a)!=server.arg("axis")||String(d)!=server.arg("delta")||
       d==0||d < -64||d>64||(a==1 && (d < -15 || d>15))){server.send(400);return;}
    int t=pos[a]+d;
    if((a==0 && (abs(t)>YAW_LIMIT_STEPS || pos[1]!=LIFT_START_US)) ||
       (a==1 && (t<LIFT_MIN_US||t>LIFT_MAX_US)) ||
       (a==2 && (abs(t)>SPIN_LIMIT_STEPS || !driverOk(stableBits)||!driverOk(rawBits)))){
       server.send(409);return;}
    axis=a;target=t;busy=true;reason="moving";nextTick=millis();deadline=nextTick+950;
  }else{server.send(409);return;}
  status();
}
#endif
void setup(){
  for(int i=0;i<4;i++){
    pinMode(inputs[i],INPUT_PULLUP);
    pinMode(yawPins[i],OUTPUT);digitalWrite(yawPins[i],LOW);
    pinMode(spinPins[i],OUTPUT);digitalWrite(spinPins[i],LOW);
  }
  pinMode(10,INPUT_PULLDOWN);
  WiFi.mode(WIFI_AP);
  if(!WiFi.softAP("Lazarus-R7",R7_PASSWORD,1,0,1))return;
  bootId=esp_random();
  server.on("/v1/status",HTTP_GET,status);
  server.on("/",HTTP_GET,[]{server.send(200,"text/html",R"PAGE(<meta name="viewport" content="width=device-width"><style>body{background:#142020;color:#c8f8df;font:18px system-ui;padding:18px}</style><h2>Lazarus / R7</h2><p>Read-only diagnostics</p><pre id="readout">Connecting</pre><script>setInterval(async()=>{try{let s=await(await fetch('/v1/status',{signal:AbortSignal.timeout(800)})).json();readout.textContent=['Base home','Lift home','Seat','ID'].map((n,i)=>n+'   '+(s.switches>>i&1?'CLOSED':'open')).join('\n')+'\n\n'+JSON.stringify(s,null,2)}catch{readout.textContent='OFFLINE'}},1000)</script>)PAGE");});
#if R7_BENCH
  const char* keys[]={"X-R7-Key"};
  server.collectHeaders(keys,1);
  server.on("/v1/command",HTTP_POST,command);
  ready=calibrated;
#endif
  server.begin();
}
void loop(){
  sampleInputs();
#if R7_BENCH
  serviceBench();
#endif
  server.handleClient();
#if R7_BENCH
  if(armed && millis()-lastSample>100) trip("service overrun");
#endif
  delay(1);
}
