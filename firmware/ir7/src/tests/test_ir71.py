"""Host fixtures only. There is no second sensor on a production article."""
import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'firmware'))
import core,profile5
from test_service import rig_create,calibrated
from test_target import IDLE,ACK,DONE,IO
from panel4 import Panel,END,BASE
from witness import WitnessEngine
from engine4 import HOLD,DIRECTIONS
C=(32323,)*3
B=tuple(65535-x for x in C)
HELD=IDLE^HOLD
class Guard(unittest.TestCase):
    def setUp(self):
        self.old=core.TUNE,core.SPEED_CAP,core.SLOTS
        r=self.r=rig_create()
        x=calibrated();x[5]=[[9276,32323,55656]]*3
        self.calls=[]
        r.p.final_stop=lambda address:self.calls.append(address) or True
        self.e=r.e=WitnessEngine(r.hw,profile5.activate(x),Panel(r.screen),True)
        self.t=-1
    def tearDown(self):core.TUNE,core.SPEED_CAP,core.SLOTS=self.old
    def step(self,a=C,b=B,keys=IDLE,ok=True,offset=0):
        self.t+=1
        if b is not None:self.e.observe(self.t%65536,self.t+offset,b,ok)
        if self.e.links['CAM1'].replies.pending is not None:self.r.p.rx=ACK+DONE
        return self.e.tick(self.t,keys,a)
    def engage(self,slot):
        from engine4 import SLOW
        self.keys=HELD^DIRECTIONS[slot]
        for n,key in ((1050,IDLE),(1060,IDLE^SLOW),(570,IDLE),(16,IDLE^1),(605,IDLE),(160,HELD),(45,self.keys)):
            for _ in range(n):self.step(keys=key)
        assert self.e.ready and self.e.enabled and not self.e.fault,self.e.fault
    def move(self):
        self.engage(1)
        for i in range(75):
            d=min(4000,i*100);self.step((C[0]+d,*C[1:]),(B[0]-d,*B[1:]),self.keys)
        self.assertTrue(self.r.p.sent)
    def locked(self):
        self.assertTrue(self.e.fault);self.assertFalse(self.r.hw.power)
        n=len(self.r.p.sent)
        for _ in range(4000):self.step()
        self.assertEqual(n,len(self.r.p.sent));self.assertFalse(self.r.hw.power)
        self.assertFalse(any(x.sent for x in self.r.hw.ports[1:]))
    def test_common_mode_residual(self):
        # A correlated pair that mimics intentional motion is indistinguishable.
        self.move()
    def test_stop_on_inhibit(self):
        self.move();self.step(keys=self.keys,ok=False);self.locked()
        self.assertEqual(self.calls,[1]);self.assertEqual(self.e.trigger,'EXTERNAL TRIP')
    def test_no_cached_sample(self):
        self.move();self.step(keys=self.keys,b=None);self.locked();self.assertEqual(self.e.trigger,'NO WITNESS')
    def test_desync(self):
        self.step();self.step(offset=1);self.assertEqual(self.e.trigger,'WITNESS TIME')
    def test_stale(self):
        self.t=9;self.step(offset=-4);self.assertEqual(self.e.trigger,'WITNESS TIME')
    def test_duplicate(self):
        self.step();self.e.observe(0,1,B,True);self.locked()
    def test_overwrite(self):
        self.e.observe(0,0,B,True);self.step();self.locked()
    def test_wrap(self):
        self.t=65534;self.step();self.step();self.assertFalse(self.e.fault)
    def test_threshold(self):
        self.step((C[0]+384,*C[1:]));self.assertFalse(self.e.fault)
        self.step((C[0]+385,*C[1:]));self.assertEqual(self.e.trigger,'AXIS DISAGREEMENT')
    def test_neutral(self):
        self.step((C[0]+2700,*C[1:]),(B[0]-2500,*B[1:]));self.assertEqual(self.e.trigger,'NEUTRAL DISAGREEMENT')
    def test_malformed(self):
        self.step(b=[True,40000,41000]);self.assertEqual(self.e.trigger,'WITNESS MALFORMED')
    def test_no_echo(self):
        self.engage(1)
        for i in range(40):self.step((C[0]+100*i,*C[1:]),B,self.keys)
        self.locked();self.assertFalse(self.r.p.sent)
class PanelTest(unittest.TestCase):
    def setUp(self):
        self.u=IO();self.p=Panel(self.u,wire_timing=True)
        self.rows=[['ABC']*6]*3;self.p.cycle(0,self.rows)
        self.frame=b'q'+BASE.to_bytes(4,'little')+END
    def test_immediate_replay(self):
        self.u.rx=self.frame;self.assertFalse(self.p.cycle(1,self.rows));self.assertEqual(self.p.fail,'panel early reply')
    def test_good_split(self):
        self.u.rx=self.frame[:3];self.p.cycle(190,self.rows)
        self.u.rx=self.frame[3:];self.assertTrue(self.p.cycle(220,self.rows))
    def test_bad_clock(self):
        self.p.cycle(10,self.rows);self.p.cycle(9,self.rows);self.assertEqual(self.p.fail,'panel clock')
    def test_timeout_latch(self):
        self.u.rx=self.frame;self.p.cycle(220,self.rows)
        self.assertFalse(self.p.cycle(1320,self.rows));self.assertEqual(len(self.u.sent),1)
    def test_bad_text(self):
        u=IO();p=Panel(u);self.rows[0][1]='\\r';p.cycle(0,self.rows)
        self.assertTrue(p.fail);self.assertFalse(u.sent)
