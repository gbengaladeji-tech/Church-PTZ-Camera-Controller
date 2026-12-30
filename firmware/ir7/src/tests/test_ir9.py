import itertools,sys,unittest
from pathlib import Path
from types import SimpleNamespace
sys.path[:0]=[str(Path(__file__).resolve().parents[2]),str(Path(__file__).resolve().parents[1]/'firmware')]
import test_board, scenarios9 as lab
from interlock9 import Supervisor,actual
class Monitor(unittest.TestCase):
    def test_starts(self):
        for pattern in itertools.product(range(8),repeat=4):
            s=Supervisor()
            for i,b in enumerate(pattern):
                self.assertEqual(s.sample(i,i,1,0,0,(bool(b&4),)*2,lab.ON,lab.OFF,bool(b&2),bool(b&1)),lab.OFF)
    def test_direction(self):
        for q,x in itertools.product(range(7),repeat=2):
            out=lab.demand(lab.prepared(),q,x)
            self.assertEqual(out==lab.ON,q==x and q!=0)
    def test_data(self):
        for kw in [dict(seq=True),dict(now=6.0),dict(target=0),dict(grip=(1,1)),dict(stop=(True,)),dict(closed=None),dict(start=1),dict(healthy=None),dict(still=False)]:
            s=lab.prepared()
            self.assertEqual(lab.demand(s,1,1,**kw),lab.OFF)
            self.assertTrue(s.fault)
    def test_silence(self):
        s=lab.prepared()
        self.assertEqual(lab.demand(s,2,2),lab.ON)
        self.assertEqual(s.poll(9),lab.ON)
        self.assertEqual(s.poll(10),lab.OFF)
        self.assertEqual(s.poll(11),lab.OFF)
    def test_clock_reversal(self):
        s=lab.prepared()
        lab.demand(s,2,2)
        s.poll(9)
        self.assertEqual(s.poll(8),lab.OFF)
    def test_weld(self):
        for w in itertools.product([False,True],repeat=2):
            self.assertEqual(actual(lab.OFF,w),all(w))
    def test_scan_guard(self):
        for word,adc in [(-1,[1,2,3]),(1<<48,[1,2,3]),(True,[1,2,3]),(0,[1,2]),(0,[0,None,0]),(0,[0,1,65536]),(0,[True,1,2])]:
            t=test_board.TestBoard();t.setUp()
            with self.assertRaises(RuntimeError):t.b.validate_scan(t.h,word,adc)
            self.assertFalse(t.h.sense() or any(p.rx.active() or p.tx.active() for p in t.h.ports))
    def test_port_identity(self):
        for edit in ('lost','swapped','duplicate','wrong'):
            t=test_board.TestBoard();t.setUp()
            h=t.h
            if edit=='lost':h.ports.pop()
            if edit=='duplicate':h.ports[3]=h.ports[1]
            if edit=='swapped':h.ports.reverse()
            if edit=='wrong':h.ports[3].mask=0
            with self.assertRaises(RuntimeError):t.b.check_observer(h,SimpleNamespace(permit=False,enabled=False))
    def test_legal_remap(self):
        t=test_board.TestBoard();t.setUp()
        h=t.h;h.ports.reverse();h.expected_order=(8,4,2,1)
        t.b.check_observer(h,SimpleNamespace(permit=False,enabled=False))
        t.b.validate_scan(h,(1<<48)-1,(65535,0,1))
    def test_latched_power(self):
        s=lab.prepared();lab.demand(s,2,2)
        self.assertEqual(s.sample(7,1,2,2,2,lab.ON,lab.ON,lab.ON,healthy=False),lab.OFF)
        self.assertEqual(s.sample(8,2,2,2,2,lab.ON,lab.ON,lab.ON),lab.OFF)
