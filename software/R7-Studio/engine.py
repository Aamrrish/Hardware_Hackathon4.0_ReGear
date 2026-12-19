"""Time-based digital twin. It deliberately has no device transport."""
from math import cos, sin, radians, hypot
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict
from time import monotonic

class Strict(BaseModel):
    model_config=ConfigDict(extra="forbid",allow_inf_nan=False,str_strip_whitespace=True)

class Step(Strict):
    label:str=Field(min_length=1,max_length=70)
    op:Literal["move","spin","wait","check"]
    yaw:float=Field(default=0,ge=-100,le=110)
    lift:float=Field(default=12,ge=-10,le=25)
    turns:float=Field(default=0,ge=-8,le=8)
    seconds:float=Field(default=1,ge=.2,le=30)

class Recipe(Strict):
    name:str=Field(min_length=1,max_length=56)
    product:str=Field(min_length=1,max_length=45)
    steps:list[Step]=Field(min_length=1,max_length=100)

def move(label,yaw,lift):
    return Step(op="move",label=label,yaw=yaw,lift=lift)
def sample(name,product,angles,assembly):
    steps=[move("Raise to clearance",0,12)]
    for i,angle in enumerate(angles):
        k=chr(65+i)
        steps += [move("Align · "+k,angle,12),move("Lower driver · "+k,angle,-5.33),
            Step(op="spin",label=("Tighten" if assembly else "Loosen")+" · "+k,turns=1 if assembly else -1.5),
            move("Retract · "+k,angle,12)]
    steps += [move("Return to park",0,12)]
    return Recipe(name=name,product=product,steps=steps)
def samples():
    return [sample("Housing removal","VIGOR BO motor",[-2.26,2.26],False),
            sample("Housing assembly","VIGOR BO motor",[2.26,-2.26],True),
            sample("Rear cover removal","Multimeter mock-up",[24,36,48,60],False),
            sample("Rear cover assembly","Multimeter mock-up",[60,48,36,24],True)]

def tip(yaw,lift):
    r=4+170*cos(radians(lift))
    return [round(r*cos(radians(yaw)),3),round(r*sin(radians(yaw)),3),round(40+170*sin(radians(lift)),3)]

def preflight(recipe):
    issues=[]
    yaw,lift=0,12
    for i,s in enumerate(recipe.steps,1):
        if s.op=="move":
            if s.yaw!=yaw and min(lift,s.lift)<10: issues.append(f"{i} · Yaw below nominal clearance")
            yaw,lift=s.yaw,s.lift
        if s.op=="spin":
            x,y,z=tip(yaw,lift)
            if recipe.product=="VIGOR BO motor":
                err=min(hypot(x-152,y-d) for d in (-6,6))
                if err>.5 or abs(z-24.2)>.5:issues.append(f"{i} · BO centre miss {err:.1f} mm XY, {abs(z-24.2):.1f} mm Z")
            else:issues.append(f"{i} · Unmeasured fixture")
    return issues

class Twin:
    def __init__(self,log,clock=monotonic):
        self.log=log
        self.clock=clock
        self.pose=[0.,12.,0.]
        self.mode="Idle"
        self.name=""
        self.index=-1
        self.cycle=0
        self.count=1
        self.steps=[]
        self.revision=0
        self.speed=1
        self.run_id=""
    def active(self):
        return self.mode in ("Playing","Paused","Confirm")
    def start(self,r,count,speed,uid,revision=0):
        self.tick()
        if self.active():raise ValueError("Stop the active simulation first")
        self.name=r.name
        self.steps=r.steps
        self.index=0
        self.cycle=1
        self.count=count
        self.speed=speed
        self.run_id=uid
        self.revision=revision
        self.log(self,"Started")
        self.begin(self.clock())
    def begin(self,now):
        step=self.steps[self.index]
        self.mode="Confirm" if step.op=="check" else "Playing"
        self.origin=self.pose.copy()
        self.goal=self.pose.copy()
        self.t0=now
        dt=step.seconds
        if step.op=="move":
            self.goal[:2]=[step.yaw,step.lift]
            dt=max(.35,abs(step.yaw-self.pose[0])/32,abs(step.lift-self.pose[1])/13)
        if step.op=="spin":
            self.goal[2]+=step.turns
            dt=max(.25,abs(step.turns)/.8)
        self.duration=dt/self.speed
    def advance(self,now):
        self.index+=1
        if self.index==len(self.steps):
            self.log(self,"Cycle simulated")
            if self.cycle>=self.count:
                self.mode="Complete"
                self.index-=1
                return
            self.index=0
            self.cycle+=1
        self.begin(now)
    def tick(self):
        now=self.clock()
        while self.mode=="Playing":
            p=max(0,min(1,(now-self.t0)/self.duration))
            if p<1:
                k=p*p*(3-2*p)
                self.pose=[a+(b-a)*k for a,b in zip(self.origin,self.goal)]
                return
            self.pose=self.goal.copy()
            self.advance(self.t0+self.duration)
    def control(self,action,uid):
        self.tick()
        if not self.active() or uid!=self.run_id: raise ValueError("No matching live run")
        now=self.clock()
        if action=="stop":
            self.mode="Stopped"
            self.log(self,"Stopped")
        elif action=="pause" and self.mode=="Playing":
            self.mode="Paused"
            self.paused=now
        elif action=="resume" and self.mode=="Paused":
            self.t0+=now-self.paused
            self.mode="Playing"
        elif action=="confirm" and self.mode=="Confirm":
            self.log(self,"Checkpoint confirmed")
            self.advance(now)
        else: raise ValueError("Action unavailable")
    def state(self):
        self.tick()
        return dict(mode=self.mode,pose=self.pose,tip=tip(*self.pose[:2]),name=self.name,revision=self.revision,
            step=self.index,cycle=self.cycle,count=self.count,run=self.run_id,
            label=self.steps[self.index].label if self.steps else "Ready to teach",total=len(self.steps))
