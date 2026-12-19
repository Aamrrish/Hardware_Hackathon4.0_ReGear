"""Commit only completed controller actions. The browser supplies labels, never positions."""
import json
from workcell import LABELS, POSE
import sqlite3
from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, Field

class Finish(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    version: int
    name: str = Field(min_length=1,max_length=100)
    labels: list[str] = Field(max_length=1000)

class Clear(BaseModel):
    version: int

def pose(s):
    return {k:s[k] for k in POSE if k in s}

def label(cmd):
    if cmd['op'] in LABELS: return LABELS[cmd['op']]
    if cmd['op']=='home': return 'Return home'
    if cmd['op']=='level': return 'Level arm'
    return [('Turn left','Turn right'),('Lower arm','Raise arm'),
            ('Loosen','Tighten')][cmd['axis']][cmd['delta']>0]

class Recorder:
    def __init__(self, path, mode):
        self.mode=mode
        self.db=sqlite3.connect(str(path),check_same_thread=False,timeout=.25)
        self.db.executescript("""
          CREATE TABLE IF NOT EXISTS draft (
            mode TEXT PRIMARY KEY, version INTEGER NOT NULL, data TEXT NOT NULL);
          CREATE TABLE IF NOT EXISTS routines (
            id INTEGER PRIMARY KEY, mode TEXT NOT NULL, name TEXT NOT NULL,
            saved TEXT NOT NULL, data TEXT NOT NULL);
        """)
        row=self.db.execute('SELECT version,data FROM draft WHERE mode=?',(mode,)).fetchone()
        self.version, self.steps = (row[0],json.loads(row[1])) if row else (0,[])
        self.pending=None

    def track(self, before, command, group, frames=None):
        self.pending=(before,command,group,frames)

    def observe(self,s):
        if not self.pending:return
        before,cmd,group,frames=self.pending
        if s['fault'] or not s['armed'] or before['boot']!=s['boot']:
            self.pending=None
            return
        if s['busy']:return
        if cmd['op']=='home' and not s['homed']:
            self.pending=None
            return
        if cmd['op']=='jog':
            key=('yawSteps','liftUs','spinSteps')[cmd['axis']]
            if s[key]!=before[key]+cmd['delta']:
                self.pending=None
                return
        title=label(cmd)
        if self.mode!='sim' and cmd['op']=='jog' and cmd['axis']==2:
            title='Spin +' if cmd['delta']>0 else 'Spin ?'
        step=dict(label=title,start=pose(before),end=pose(s),group=group,
                  op=cmd['op'],axis=cmd.get('axis'),delta=cmd.get('delta',0),
                  duration=max(0,s['uptime']-before['uptime']),parts=1)
        if frames:
            # Commit one editable step per operation only after the job succeeds.
            steps=self.steps.copy()
            for n in range(1,frames[-1]['step']+1):
                segment=[f for f in frames[1:] if f['step']==n]
                begin=frames[0] if n==1 else prior
                prior=segment[-1]
                steps.append(dict(step,label=prior['title'],op=prior['action'],
                                  start=pose(begin),end=pose(prior),
                                  frames=[dict(pose(begin),ms=0),*segment],
                                  duration=sum(f['ms'] for f in segment)))
            self._commit(steps)
            self.pending=None
            return
        # One held button produces a single named move, even across several bounded jogs.
        steps=self.steps.copy()
        last=steps[-1] if steps else None
        if (group and last and step['op']=='jog' and last['group']==group
               and last['label']==step['label'] and last['end']==step['start']):
            step.update(start=last['start'],delta=last['delta']+step['delta'],
                        duration=last['duration']+step['duration'],parts=last['parts']+1)
            steps.pop()
        steps.append(step)
        self._commit(steps)
        self.pending=None

    def _commit(self, steps, name=None):
        result=None
        with self.db:
            if name:
                result=self.db.execute("INSERT INTO routines(mode,name,saved,data) VALUES(?,?,?,?)",
                    (self.mode,name,datetime.now(timezone.utc).isoformat(),json.dumps(steps))).lastrowid
                steps=[]
            self.db.execute("INSERT OR REPLACE INTO draft VALUES(?,?,?)",
                            (self.mode,self.version+1,json.dumps(steps)))
        self.steps=steps
        self.version+=1
        return result

    def check(self,version):
        if self.pending: raise ValueError('Wait for the arm to finish moving.')
        if version!=self.version: raise ValueError('Your steps changed. Open Finish again to review them.')

    def finish(self,req):
        self.check(req.version)
        if not self.steps or len(req.labels)!=len(self.steps):
            raise ValueError('Check all recorded steps before saving.')
        if not req.name.strip(): raise ValueError('Give your routine a name.')
        if any(not s.strip() or len(s)>100 for s in req.labels):
            raise ValueError('Each step needs a name up to 100 characters.')
        steps=[dict(step,label=title.strip()) for step,title in zip(self.steps,req.labels)]
        return self._commit(steps,req.name.strip())

    def library(self):
        rows=self.db.execute("SELECT id,name,saved,data FROM routines WHERE mode=? ORDER BY id DESC",(self.mode,))
        return [dict(id=i,name=n,saved=t,steps=json.loads(data)) for i,n,t,data in rows]
