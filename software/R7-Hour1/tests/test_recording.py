import tempfile
import unittest
from pathlib import Path
import httpx
from simulator import Simulator
from server import make_app


class RecordingTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path=Path(folder.name)/'test.sqlite3'
        self.time=1.
        self.sim=Simulator(clock=lambda:self.time,fitted=True)
        await self.connect()

    async def connect(self):
        self.app=make_app(device=self.sim,db_path=self.path)
        self.life=self.app.router.lifespan_context(self.app)
        await self.life.__aenter__()
        self.api=httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app),
            base_url='http://localhost:8767',headers={'Origin':'http://localhost:8767',
            'X-R7':'1','X-R7-Tab':'abc'})

    async def asyncTearDown(self):
        await self.disconnect()

    async def disconnect(self):
        await self.api.aclose()
        await self.life.__aexit__(None,None,None)

    async def command(self,op,gesture='',**kwargs):
        s=(await self.api.get('/api/state')).json()
        return await self.api.post('/api/command',headers={'X-R7-Gesture':gesture},
            json={'op':op,'boot':s['boot'],'seq':s['seq']+1,**kwargs})

    async def draft(self):
        await self.api.get('/api/state')
        return (await self.api.get('/api/draft')).json()

    async def test_first_spin_hold_labels_and_restart(self):
        await self.command('arm')
        for _ in range(2):
            r=await self.command('jog','button-1',axis=2,delta=-40)
            self.assertEqual(r.status_code,200)
            self.time+=.3
        await self.command('pulse')
        steps=await self.draft()
        self.assertEqual(len(steps['steps']),1)
        self.assertEqual(steps['steps'][0]['delta'],-80)
        self.assertEqual(steps['steps'][0]['end']['spinSteps'],-80)
        await self.disconnect()
        await self.connect()
        self.assertEqual(await self.draft(),steps)
        payload=dict(name='Motor #1',labels=['Loosen left screw ✓'],version=steps['version'])
        for bad in (dict(labels=[]),dict(labels=[' ']),dict(name=' '),dict(version=-1)):
            self.assertEqual((await self.api.post('/api/finish',json=payload|bad)).status_code,409)
        self.assertEqual((await self.api.post('/api/finish',json=payload)).status_code,200)
        self.assertEqual((await self.api.post('/api/finish',json=payload)).status_code,409)
        await self.disconnect()
        await self.connect()
        self.assertEqual((await self.draft())['steps'],[])
        saved=(await self.api.get('/api/routines')).json()
        self.assertEqual(len(saved),1)
        self.assertEqual(saved[0]['steps'][0]['label'],payload['labels'][0])
        self.assertEqual(saved[0]['name'],payload['name'])

    async def test_interlocks_and_interrupted_actions(self):
        await self.command('arm')
        await self.command('switch',bit=3)
        self.assertEqual((await self.command('jog',axis=2,delta=8)).status_code,409)
        await self.command('fit')
        self.assertEqual((await self.command('jog',axis=2,delta=64)).status_code,200)
        await self.command('stop')
        self.time+=.7
        self.assertFalse((await self.draft())['steps'])
        await self.command('reset')
        await self.command('arm')
        await self.command('jog',axis=1,delta=10)
        self.time+=.2
        self.assertEqual((await self.command('jog',axis=0,delta=8)).status_code,409)
        await self.command('level')
        self.time+=.2
        await self.command('home')
        self.time+=.6
        self.assertEqual([s['label'] for s in (await self.draft())['steps']],
                         ['Raise arm','Level arm','Return home'])

    async def test_aborted_dock_action_and_saved_frames(self):
        await self.command('arm')
        await self.command('drop_tool')
        self.time+=.6
        await self.command('stop')
        self.assertFalse((await self.draft())['steps'])
        await self.command('reset')
        await self.command('arm')
        for op in ('adjust_jig','unscrew_a'):
            self.assertEqual((await self.command(op)).status_code,200)
            for _ in range(5):
                self.time+=1
                await self.command('pulse')
        draft=await self.draft()
        self.assertEqual([s['op'] for s in draft['steps']],['adjust_jig','unscrew_a'])
        payload=dict(name='Motor',labels=['Position motor','Back out A'],version=draft['version'])
        self.assertEqual((await self.api.post('/api/finish',json=payload)).status_code,200)
        await self.disconnect()
        await self.connect()
        saved=(await self.api.get('/api/routines')).json()[0]['steps'][1]
        self.assertEqual(saved['label'],'Back out A')
        self.assertEqual(saved['end']['screws'],[1,0])
        self.assertEqual(min(f['turns'] for f in saved['frames']),-4)
        self.assertEqual(saved['end']['places'],['bit','case'])

    async def test_interrupt_automatic_job_before_cover(self):
        await self.command('arm')
        await self.command('adjust_jig')
        for _ in range(2):
            self.time+=1
            await self.command('pulse')
        before=await self.draft()
        self.assertEqual((await self.command('auto_strip')).status_code,200)
        for _ in range(11):
            self.time+=1
            await self.command('pulse')
        self.assertEqual(self.sim.state()['places'][0],'tray')
        await self.command('stop')
        self.time+=60
        self.assertTrue(self.sim.state()['fault'])
        self.assertEqual(await self.draft(),before)
        self.assertEqual(self.sim.state()['lid'],'case')
