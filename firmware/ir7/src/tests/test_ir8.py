"""No hardware. Independent shaft evidence is supplied by a host test double."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'firmware'))
import test_ir71 as base
from test_target import IDLE
from diverse import DiverseEngine
from engine4 import HOLD,DIRECTIONS
from panel4 import Panel
import profile5
C,B=base.C,base.B
class Fixture(unittest.TestCase):
    tearDown=base.Guard.tearDown
    engage=base.Guard.engage
    def setUp(self):
        base.Guard.setUp(self)
        config=base.calibrated();config[5]=[[9276,32323,55656]]*3
        self.e=self.r.e=DiverseEngine(self.r.hw,profile5.activate(config),Panel(self.r.screen),True)
    def step(self,a=C,b=B,keys=IDLE,ok=True,offset=0,c=C,power=True,inhibit=True,link=True,delay=0):
        if c is not None:self.e.travel((self.t+387)%65536,self.t+1+delay,c,power,inhibit,link)
        return base.Guard.step(self,a,b,keys,ok,offset)
    def move(self):
        self.engage(1)
        for i in range(75):
            d=min(4000,i*100)
            a=(C[0]+d,*C[1:])
            self.step(a,(B[0]-d,*B[1:]),self.keys,c=a)
        assert self.r.p.sent
# Reuse fixture methods without inheriting any IR7.1 test expectations.
class TestIR8(unittest.TestCase):
    def setUp(self):
        self.f=Fixture();self.f.setUp();self.addCleanup(self.f.tearDown)
    def test_start_held(self):
        f=self.f
        for i in range(1100):f.step(keys=IDLE^HOLD^DIRECTIONS[1])
        self.assertFalse(f.e.enabled or f.r.p.sent)
    def test_lease(self):
        f=self.f;f.move();n=len(f.r.p.sent);f.step(keys=f.keys,c=None)
        self.assertEqual(f.e.trigger,'TRAVEL MISSING/LATE')
        for i in range(1200):f.step()
        self.assertFalse(f.e.enabled);self.assertEqual(len(f.r.p.sent),n)
    def test_same_stamp(self):
        f=self.f;f.step();f.step(delay=-1);self.assertEqual(f.e.trigger,'TRAVEL SEQUENCE')
    def test_missing_start(self):
        self.f.step(c=None);self.assertTrue(self.f.e.fault)
    def test_boundary(self):
        f=self.f;f.step(c=(C[0]+192,*C[1:]));self.assertFalse(f.e.fault)
        f.step(c=(C[0]+193,*C[1:]));self.assertTrue(f.e.fault)
    def test_invalid(self):
        self.f.step(c=[True,32000,32000]);self.assertTrue(self.f.e.fault)
    def test_clock_freeze(self):
        f=self.f;f.move();f.t+=200;f.step(keys=f.keys);self.assertFalse(f.e.enabled)
    def test_wrong_sign(self):
        f=self.f;f.engage(1)
        for d in range(0,4000,40):
            a=(C[0]-d,*C[1:]);f.step(a,(B[0]+d,*B[1:]),f.keys,c=a)
        self.assertTrue(f.e.fault);self.assertFalse(f.r.p.sent)
