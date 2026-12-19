"""Local simulator and persistent recipe library. No hardware command proxy."""
import json,sqlite3,os,sys,time,threading,webbrowser,socket,asyncio
from pathlib import Path
from urllib.request import build_opener,ProxyHandler
from contextlib import asynccontextmanager
from fastapi import FastAPI,HTTPException,Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from engine import Recipe,Step,Twin,Strict,Field,samples,preflight
import uvicorn

ROOT=Path(__file__).resolve().parent
db=sqlite3.connect(os.getenv("R7_DB",str(ROOT/"studio.sqlite")),check_same_thread=False)
db.row_factory=sqlite3.Row
db.executescript("""
CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY, name TEXT, revision INTEGER, data TEXT, UNIQUE(name,revision));
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, stamp TEXT DEFAULT CURRENT_TIMESTAMP, name TEXT, revision INTEGER, run TEXT, cycle INTEGER, event TEXT);
CREATE TABLE IF NOT EXISTS requests(uid TEXT PRIMARY KEY);
""")
def save(r):
    v=db.execute("select coalesce(max(revision),0)+1 from jobs where name=?",(r.name,)).fetchone()[0]
    with db:
        q=db.execute("insert into jobs(name,revision,data) values(?,?,?)",(r.name,v,r.model_dump_json()))
    return q.lastrowid
if not db.execute("select 1 from jobs").fetchone():
    for r in samples(): save(r)
def log(t,event):
    with db:db.execute("insert into events(name,revision,run,cycle,event) values(?,?,?,?,?)",
        (t.name,t.revision,t.run_id,t.cycle,event))
twin=Twin(log)
@asynccontextmanager
async def lifespan(app):
    async def loop():
        while True:
            twin.tick()
            await asyncio.sleep(.025)
    task=asyncio.create_task(loop())
    yield
    task.cancel()
app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1","testserver"])
@app.middleware("http")
async def local(request:Request,call_next):
    origin=request.headers.get("origin")
    if request.method=="POST" and (request.headers.get("X-Studio")!="R7" or
        (origin and origin!="http://"+request.headers.get("host",""))):
        return JSONResponse({"detail":"Local Studio only"},403)
    resp=await call_next(request)
    resp.headers["Cache-Control"]="no-store"
    resp.headers["X-Frame-Options"]="DENY"
    return resp
@app.exception_handler(ValueError)
async def fail(request,e):return JSONResponse({"detail":str(e)},409)

@app.get("/api/jobs")
async def jobs():
    return [dict(id=row["id"],revision=row["revision"],recipe=json.loads(row["data"])) for row in db.execute("select * from jobs order by id desc")]
@app.post("/api/jobs")
async def create(r:Recipe):return {"id":save(r)}
@app.post("/api/check")
async def check(r:Recipe):return {"issues":preflight(r)}
@app.get("/api/state")
async def state():return twin.state()
@app.get("/api/history")
async def history():return [dict(r) for r in db.execute("select * from events order by id desc limit 200")]
class Run(Strict):
    uid:str=Field(min_length=6,max_length=70)
    job:int|None=None
    recipe:Recipe|None=None
    count:int=Field(default=1,ge=1,le=50)
    speed:float=Field(default=1,ge=.25,le=4)
@app.post("/api/run")
async def start(req:Run):
    v=0
    if req.job is not None:
        row=db.execute("select * from jobs where id=?",(req.job,)).fetchone()
        if row is None:raise ValueError("Missing recipe")
        v=row["revision"]
        r=Recipe.model_validate_json(row["data"])
    elif req.recipe:r=req.recipe
    else:raise ValueError("Specify a recipe")
    if twin.state()["mode"] in ("Playing","Paused","Confirm"):raise ValueError("Simulation already active")
    try:
        with db:db.execute("insert into requests values(?)",(req.uid,))
    except sqlite3.IntegrityError: raise ValueError("Duplicate start rejected")
    twin.start(r,req.count,req.speed,req.uid,v)
    return twin.state()
class Control(Strict):
    uid:str
    action:str
@app.post("/api/control")
async def control(cmd:Control):
    twin.control(cmd.action,cmd.uid)
    return twin.state()
@app.get("/api/board")
def board():
    try:
        # Fixed endpoint, no environment proxies or redirections.
        import http.client
        conn=http.client.HTTPConnection("192.168.4.1",80,timeout=1)
        conn.request("GET","/v1/status")
        res=conn.getresponse()
        if res.status!=200:raise ValueError()
        data=json.loads(res.read(2048))
        if data.get("board")!="R7-RevE":raise ValueError()
        return data
    except Exception:raise HTTPException(503,"No R7 board detected. Join the Lazarus-R7 Wi-Fi network.")
    finally:conn.close()
app.mount("/",StaticFiles(directory=ROOT/"web",html=True),name="studio")
if __name__=="__main__":
    port=int(os.environ.get("R7_PORT",8747))
    url=f"http://127.0.0.1:{port}/"
    if "--no-browser" not in sys.argv:
        def show():
            for i in range(80):
                try:
                    with build_opener(ProxyHandler({})).open(url+"api/state",timeout=.4) as f:
                        if "pose" in json.load(f):webbrowser.open(url);return
                except Exception:time.sleep(.15)
        threading.Thread(target=show,daemon=True).start()
    print("Lazarus Studio  "+url)
    uvicorn.run(app,host="127.0.0.1",port=port,access_log=False)
