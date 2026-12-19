import json
import math
from pathlib import Path
import unittest
from unittest.mock import patch
from server import Board
from simulator import Simulator
import workcell as wc


class WorkcellTests(unittest.TestCase):
    def setUp(self):
        self.now = 0.
        self.sim = Simulator(clock=lambda: self.now, fitted=True)
        self.cmd('arm')

    def cmd(self, op, **kwargs):
        s = self.sim.state()
        return self.sim.command(dict(op=op, seq=s['seq']+1, boot=s['boot'], **kwargs))

    def finish(self, op):
        s = self.cmd(op)
        for _ in range(900):
            if not s['busy']:
                return s
            self.now += .1
            s = self.cmd('pulse')
            self.assertLessEqual(abs(s['spinSteps']), 4096)
            self.assertLessEqual(abs(s['yawSteps']), 4096)
            self.assertTrue(1200 <= s['liftUs'] <= 1800)
        self.fail('Action timed out')

    def test_docks_and_driver_required(self):
        with self.assertRaises(ValueError):
            self.cmd('take_gripper')
        self.assertEqual(self.finish('drop_tool')['switches'], 0)
        self.assertEqual(self.finish('take_gripper')['switches'], 4)
        self.finish('adjust_jig')
        with self.assertRaises(ValueError):
            self.cmd('unscrew_a')
        with self.assertRaises(ValueError):
            self.cmd('fit')
        self.finish('drop_tool')
        self.assertEqual(self.finish('take_driver')['switches'], 12)

    def test_no_contact_without_alignment_and_independent_screws(self):
        with self.assertRaises(ValueError):
            self.cmd('unscrew_b')
        self.finish('adjust_jig')
        self.assertEqual(self.finish('unscrew_b')['screws'],[0,1])
        with self.assertRaises(ValueError):
            self.cmd('unscrew_b')
        self.assertEqual(self.finish('drop_screw')['places'],['case','tray'])
        self.assertEqual(self.finish('unscrew_a')['screws'],[1,1])
        self.assertEqual(self.finish('drop_screw')['places'],['tray','tray'])
        self.assertEqual(self.finish('screw_b')['screws'],[1,0])
        self.assertEqual(self.finish('screw_a')['screws'],[0,0])
        self.assertEqual(self.finish('restore_jig')['shift'],0)

    def test_tool_loss_stop_and_lease_cancel(self):
        for reason in ['stop','switch','timeout']:
            self.cmd('reset')
            self.cmd('arm')
            self.finish('adjust_jig')
            self.cmd('unscrew_a')
            self.now += 1
            self.cmd('pulse')
            self.now += .8
            if reason == 'timeout':
                self.now += 1
            else:
                self.cmd(reason, bit=3)
            s = self.sim.state()
            self.assertTrue(s['fault'])
            self.assertFalse(s['busy'])
            self.now += 10
            self.assertEqual(s['screws'], self.sim.state()['screws'])

    def test_contact_fit_against_cad(self):
        parts=json.loads((Path(__file__).parents[1]/'web/assembly-data.json').read_text())['parts']
        self.assertAlmostEqual(parts[131]['bbox'][1]+parts[78]['centroid'][1]-parts[127]['centroid'][1],wc.TIP)
        for i,op in enumerate(['unscrew_a','unscrew_b']):
            head = parts[148+i]
            x,_,z=head['centroid']
            y=head['bbox'][4]
            self.assertAlmostEqual(wc.RADIUS-math.hypot(x+60,z-.907),21.146,places=2)
            self.finish('adjust_jig')
            self.cmd(op)
            contact=self.sim.frames[3]
            angle=contact['yawSteps']*math.tau/16384
            lift=math.radians((contact['liftUs']-1500)*.05)
            r=4+170*math.cos(lift)
            error=math.dist((x+wc.SHIFT,y,z),(-60+r*math.cos(angle),wc.TIP+170*math.sin(lift),.907-r*math.sin(angle)))
            self.assertLess(error,.1)  # ideal quantized model only
            self.cmd('reset')
            self.cmd('arm')

    def test_board_never_sends_workcell_operations(self):
        with patch('server.local_token',return_value='fake'), patch.object(Board,'exchange') as exchange:
            board=Board(True)
            board.last=dict(boot=1,seq=1,ready=True)
            for op in wc.LABELS:
                with self.assertRaises(ValueError):
                    board.command(dict(op=op,seq=2,boot=1))
            exchange.assert_not_called()

    def test_full_cycle_and_partial_recovery(self):
        self.finish('adjust_jig')
        self.finish('unscrew_b')
        for forbidden in ('drop_tool','home','pick_cover','unscrew_a'):
            with self.assertRaises(ValueError):
                self.cmd(forbidden)
        opened=self.finish('auto_strip')
        self.assertEqual(opened['places'],['tray','tray'])
        self.assertEqual(opened['lid'],'pad')
        self.assertEqual(opened['tool'],'gripper')
        self.assertEqual(self.finish('pick_cover')['lid'],'held')
        with self.assertRaises(ValueError):
            self.cmd('drop_tool')
        closed=self.finish('auto_build')
        self.assertEqual(closed['lid'],'case')
        self.assertEqual(closed['places'],['case','case'])
        self.assertEqual(closed['screws'],[0,0])

    def test_fixed_motor_and_bit_contact_during_extraction(self):
        self.finish('adjust_jig')
        self.cmd('auto_strip')
        self.assertEqual(self.sim.frames[-1]['step'],8)
        samples=[wc.sample(self.sim.frames,t)[0] for t in range(0,31000,25)]
        self.assertTrue(all(s['shift']==wc.SHIFT for s in samples))
        for i in [0,1]:
            contact=[s for s in samples if 0<s['screws'][i]<1]
            self.assertGreater(len(contact),85)
            for s in contact:
                tip=wc.TIP+170*math.sin(math.radians((s['liftUs']-1500)*.05))
                self.assertAlmostEqual(s['turns'],-4*s['screws'][i])
                self.assertLess(abs(tip-(43.2+wc.RISE*s['screws'][i])),.16)
        self.assertTrue(all(s['lid']=='case' or s['places']==['tray','tray'] for s in samples))

    def test_repair_tracks_both_gears_and_minimizes_tool_changes(self):
        self.finish('adjust_jig')
        self.cmd('auto_repair')
        frames=self.sim.frames
        self.assertEqual(frames[-1]['step'],18)
        self.assertEqual([f['tool'] for p,f in zip(frames,frames[1:]) if p['tool']!=f['tool']],
                         ['none','gripper','none','driver'])
        self.assertTrue(all(f['liftUs']>=1200 and f['liftUs']<=1800 and abs(f['yawSteps'])<=4096 for f in frames))
        for f in frames:
            if f['worn']=='held' or f['donor']=='held':
                self.assertEqual((f['lid'],f['tool']),('pad','gripper'))
            if f['donor']!='donor':
                self.assertEqual(f['worn'],'nest')
        for _ in range(80):
            self.now+=1
            end=self.cmd('pulse')
            if not end['busy']: break
        self.assertFalse(end['busy'])
        self.assertEqual((end['lid'],end['places'],end['worn'],end['donor']),
                         ('case',['case','case'],'nest','motor'))
        with self.assertRaises(ValueError):
            self.cmd('auto_repair')

    def test_docking_slides_at_constant_height_with_empty_wrist(self):
        self.finish('adjust_jig')
        self.cmd('auto_repair')
        frames=self.sim.frames
        slides=[(p,f) for p,f in zip(frames,frames[1:]) if f['phase'].startswith('Slide key')]
        self.assertEqual(len(slides),4)
        for p,f in slides:
            self.assertEqual(p['tool'], 'none')
            self.assertEqual(f['tool'], 'none')
            self.assertEqual(p['liftUs'],f['liftUs'])
            self.assertEqual(f['liftUs'],wc.lift(-34))
            delta=(f['yawSteps']-p['yawSteps'])*360/16384
            self.assertGreater(abs(delta),5)
            self.assertAlmostEqual(delta,(f['spinSteps']-p['spinSteps'])*360/4096,delta=.06)
            self.assertEqual(delta>0, 'out' in f['phase'])

    def test_stop_during_transfer_does_not_install_gear(self):
        self.finish('adjust_jig')
        self.cmd('auto_repair')
        for _ in range(160):
            self.now+=.4
            if self.cmd('pulse')['donor']=='held': break
        self.assertEqual(self.cmd('stop')['donor'],'held')
        self.now+=100
        self.assertEqual(self.sim.state()['donor'],'held')
        self.assertFalse(self.sim.state()['busy'])
