"""R7 loopback console. Simulator, board monitor and supervised bench are separate launches."""
import argparse
import asyncio
from contextlib import asynccontextmanager
import http.client
import json
from pathlib import Path
import re
import threading
from typing import Literal
from urllib.parse import urlencode
import webbrowser

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, ConfigDict, Field
import uvicorn
from simulator import Simulator
from workcell import LABELS
from recorder import Recorder, Finish, Clear
import sqlite3

ROOT = Path(__file__).resolve().parent

class Input(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    op: Literal['stop','arm','jog','home','reset','pulse','switch','level','fit',
                'take_driver','take_gripper','drop_tool','adjust_jig','restore_jig',
                'screw_a','screw_b','unscrew_a','unscrew_b','drop_screw',
                'pick_cover','drop_cover','replace_cover','auto_strip','auto_build','auto_repair']
    seq: int = Field(ge=0,le=2**32)
    boot: int = Field(ge=0,le=2**32-1)
    axis: int | None = Field(default=None,ge=0,le=2)
    delta: int | None = Field(default=None,ge=-64,le=64)
    bit: int | None = Field(default=None,ge=0,le=3)

    def checked(self):
        msg=self.model_dump(exclude_none=True)
        extra=set(msg)-{'op','seq','boot'}
        if self.op=='jog':
            if extra!={'axis','delta'} or not self.delta or (self.axis==1 and abs(self.delta)>15):
                raise ValueError("Choose one axis and a valid jog increment.")
        elif extra!=({'bit'} if self.op=='switch' else set()):
            raise ValueError("Invalid command fields.")
        return msg

def local_token():
    keys=(ROOT/'firmware/R7Controller/LocalKeys.h').read_text('ascii')
    return re.search(r'#define R7_TOKEN "([a-f0-9]+)"',keys).group(1)

class Board:
    def __init__(self,bench):
        self.token=local_token() if bench else None
        self.last=None

    def exchange(self,cmd=None):
        conn=http.client.HTTPConnection("192.168.4.1",80,timeout=.45)
        try:
            if cmd is None:
                conn.request("GET","/v1/status")
            else:
                conn.request("POST","/v1/command",urlencode(cmd),
                             {"X-R7-Key":self.token,"Content-Type":"application/x-www-form-urlencoded"})
            res=conn.getresponse()
            if res.status != 200:
                self.last=None
                code=503 if cmd is None or res.status>=500 else 409
                raise HTTPException(code,f"Controller refused request ({res.status}). Check the board and limits.")
            data=json.loads(res.read(2048))
            if not isinstance(data,dict) or data.get('board')!='R7-RevE':
                raise ValueError
            for k in ['boot','seq','yawSteps','liftUs','spinSteps','raw','switches','uptime']:
                if type(data.get(k)) is not int: raise ValueError
            for k in ['armed','ready','bench','fault','busy','homed']:
                if type(data.get(k)) is not int or data[k] not in (0,1): raise ValueError
                data[k]=bool(data.get(k,0))
            # A service controller has a separate confirmation protocol.
            service = bool(data.get('repair', 0))
            data.update(mode='board',online=True,ready=bool(self.token and data['ready'] and data['bench'] and not service))
            if not isinstance(data.get('state'),str): raise ValueError
            data['homeReady']=bool(data['ready'] and data.get('homeReady')==1)
            data['readOnly']=not self.token or service
            self.last=data
            return data
        except (ValueError, OSError, http.client.HTTPException) as ex:
            self.last=None
            raise HTTPException(503,"Board offline. Check the Lazarus-R7 Wi-Fi connection.") from ex
        finally:
            conn.close()

    def state(self):
        return self.exchange()

    def command(self,msg):
        if not self.token or msg['op'] not in ('arm','stop','jog','home','pulse'):
            raise ValueError('Command disabled in this board mode.')
        if msg['op']!='stop':
            if not self.last or not self.last['ready'] or self.last['boot']!=msg['boot'] or self.last['seq']+1!=msg['seq']:
                raise ValueError('Check calibration and refresh the board state.')
        return self.exchange(msg)

def make_app(mode='sim',device=None,db_path=':memory:'):
    controller=device or (Simulator(fitted=True,aligned=True) if mode=='sim' else Board(mode=='bench'))
    book=Recorder(db_path,mode)
    def observe(data):
        book.observe(data)
        return dict(data,revision=book.version,recording=bool(book.pending))
    guard=asyncio.Lock()
    owner=None
    epoch=0
    stopping=False

    @asynccontextmanager
    async def lifespan(app):
        async def tick():
            while True:
                async with guard:
                    try:
                        observe(controller.state())
                    except sqlite3.Error:
                        # Keep servicing simulator timeouts. Surface storage errors on the next request.
                        pass
                await asyncio.sleep(.02)
        task=asyncio.create_task(tick()) if mode=='sim' else None
        try:
            yield
        finally:
            if task: task.cancel()
            book.db.close()

    app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=['localhost','127.0.0.1','testserver'])

    @app.exception_handler(sqlite3.Error)
    async def storage_error(req,err):
        return JSONResponse({'detail':'Cannot save to this computer. Check disk space and permissions.'},503)

    @app.middleware('http')
    async def protect(req:Request,call_next):
        if req.method=='POST':
            if (req.headers.get('x-r7')!='1' or
                req.headers.get('origin')!='http://'+req.headers.get('host','') or
                req.headers.get('content-type','').split(';')[0]!='application/json'):
                return JSONResponse({'detail':'Use the local R7 console.'},403)
        resp=await call_next(req)
        resp.headers['Cache-Control']='no-store'
        resp.headers['X-Frame-Options']='DENY'
        resp.headers['Content-Security-Policy']="default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'"
        return resp

    async def invoke(fn,*args):
        if mode=='sim':return fn(*args)
        return await asyncio.to_thread(fn,*args)

    @app.get('/api/state')
    async def state():
        nonlocal owner
        async with guard:
            try:
                data=await invoke(controller.state)
            except HTTPException as err:
                if err.status_code==503:
                    owner=None
                    book.pending=None
                    return dict(mode='board',online=False,armed=False,boot=0,seq=0,state=err.detail)
                raise
            if not data['armed']:owner=None
            return observe(data)

    @app.post('/api/command')
    async def command(req:Request,cmd:Input):
        nonlocal owner, epoch, stopping
        received_epoch=epoch
        tab=req.headers.get('x-r7-tab','')
        try:
            msg=cmd.checked()
            if mode!='sim' and cmd.op in LABELS:
                raise ValueError('Tool routines are available only in the simulator.')
            # Bypass queued status polls. Drop commands queued before this stop.
            if cmd.op=='stop':
                epoch+=1
                owner=None
                stopping=True
                book.pending=None
                try:
                    return observe(await invoke(controller.command,msg))
                finally:
                    stopping=False
            async with guard:
                if stopping or received_epoch!=epoch:
                    raise ValueError('Stop requested. Refresh controller state.')
                if cmd.op!='reset':
                    if not tab or (owner and tab!=owner):
                        raise ValueError('Another tab has control. Stop before changing operators.')
                    if (cmd.op in ('jog','home','pulse','level') or cmd.op in LABELS) and not owner:
                        raise ValueError('Arm from this tab first.')
                moving=cmd.op in ('jog','home','level') or cmd.op in LABELS
                if moving or cmd.op=='reset':
                    before=controller.state() if mode=='sim' else controller.last
                    if before: book.observe(before)
                    if moving and book.pending: raise ValueError('Wait for this move to finish.')
                    if moving and len(book.steps)+(20 if cmd.op=='auto_repair' else 10 if cmd.op.startswith('auto_') else 1)>1000: raise ValueError('Finish this routine before adding more moves.')
                try:
                    data=await invoke(controller.command,msg)
                except HTTPException as err:
                    if err.status_code==503:
                        owner=None
                        book.pending=None
                    raise
                if received_epoch!=epoch:
                    raise ValueError('Stop requested. Refresh controller state.')
                if cmd.op=='arm' and data['armed']:owner=tab
                if not data['armed']:owner=None
                if moving and before:
                    book.track(before,msg,req.headers.get('x-r7-gesture','')[:64],
                               controller.frames if cmd.op in LABELS else None)
                return observe(data)
        except ValueError as ex:
            raise HTTPException(409,str(ex)) from ex

    @app.get('/api/draft')
    async def draft():
        return dict(version=book.version,steps=book.steps)

    @app.get('/api/routines')
    async def library():
        return book.library()

    @app.post('/api/finish')
    @app.post('/api/clear')
    async def save(req:Request, body:Finish|Clear):
        async with guard:
            tab=req.headers.get('x-r7-tab')
            if not tab or (owner and owner!=tab):
                raise HTTPException(409,'Use the tab controlling the arm.')
            try:
                if req.url.path=='/api/finish' and isinstance(body,Finish):
                    key=book.finish(body)
                elif req.url.path=='/api/clear' and isinstance(body,Clear):
                    book.check(body.version)
                    key=book._commit([])
                else: raise ValueError('Review the steps and try again.')
                return dict(id=key,version=book.version)
            except ValueError as ex:
                raise HTTPException(409,str(ex)) from ex

    app.mount('/',StaticFiles(directory=ROOT/'web',html=True))
    return app

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',choices=['sim','observe','bench'],default='sim')
    parser.add_argument('--port',type=int)
    parser.add_argument('--no-browser',action='store_true')
    opts=parser.parse_args()
    if opts.mode=='bench' and input('Unloaded isolated bench only. Type BENCH to allow motion requests: ')!='BENCH':
        raise SystemExit('Cancelled')
    if opts.port is None:
        opts.port={'sim':8767,'observe':8768,'bench':8769}[opts.mode]
    app=make_app(opts.mode,db_path=ROOT/'routines.sqlite3')
    url=f'http://127.0.0.1:{opts.port}/'
    print(f'R7 {opts.mode}  {url}')
    if not opts.no_browser:
        threading.Timer(1.0,webbrowser.open,args=[url]).start()
    uvicorn.run(app,host='127.0.0.1',port=opts.port,access_log=False)
