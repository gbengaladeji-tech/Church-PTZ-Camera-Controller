"""OP5.2 screen, always with a software port. No motion approval follows."""
import unittest
import test_target as sim
from test_service import rig_create, calibrated,call
import core,profile5
from engine4 import ScreenedEngine,HOLD
from panel4 import Panel
HELD=sim.IDLE^HOLD
class Screen(unittest.TestCase):
    def setUp(self):
        self.old=core.TUNE,core.SPEED_CAP,core.SLOTS
        x=calibrated()
        x[5]=[[9276,32323,55656]]*3
        self.r=r=rig_create()
        r.e=ScreenedEngine(r.hw,profile5.activate(x),Panel(r.screen),True)
        self.stops=[]
        r.p.final_stop=lambda a:self.stops.append(a) or True
        r.arm()
        r.runfor(75,raw=(32323,)*3)
        r.runfor(160,HELD,(32323,)*3)
        self.assertTrue(r.e.ready)
    def tearDown(self):
        core.TUNE,core.SPEED_CAP,core.SLOTS=self.old
    def scan(self,value,index=0):
        r=self.r
        if r.e.links['CAM1'].replies.pending is not None:r.p.rx=sim.ACK+sim.DONE
        raw=[32323]*3;raw[index]=value
        r.runfor(1,HELD,tuple(raw))
        return r.e.session.operator.last_vector[index]
    def test_fault(self):
        for i in range(40):self.scan(28252)
        self.assertFalse(self.r.p.sent)
        self.assertEqual(self.r.e.fault,'ADC STEP LOCK')
        self.assertFalse(self.r.hw.power)
    def test_tilt_jump(self):
        self.scan(36325,1);self.assertFalse(self.r.hw.power)
    def test_zoom_jump(self):
        self.scan(28252,2);self.assertFalse(self.r.hw.power)
    def test_boundary(self):
        self.scan(33923);self.assertTrue(self.r.hw.power)
        self.scan(32322);self.assertFalse(self.r.hw.power)
    def test_ramp(self):
        vs=[self.scan(min(52323,32323+1000*i)) for i in range(75)]
        self.assertTrue(max(vs)>5)
        self.assertTrue(all(0<=b-a<=5 for a,b in zip(vs,vs[1:])))
        for i in range(1,21):self.scan(52323-i*1000)
        self.assertEqual(self.scan(32323),0)
        self.assertTrue(self.r.hw.power)
        self.assertIn('REPLY',self.r.e.rows()[0][3])
        for i in range(1010):self.scan(32323)
        self.assertIn('STALE',self.r.e.rows()[0][3])
    def test_slow_drift_residual(self):
        for i in range(100):self.scan(max(28252,32323-100*i))
        # Record an adverse case. A passing test here demonstrates the limitation.
        self.assertTrue(any(p[2:4]==bytes([6,1]) and p[6]!=3 for p in self.r.p.sent))
        self.scan(41000)
        self.assertEqual(self.stops,[1]);self.assertFalse(self.r.hw.power)
    def test_status_is_not_measurement(self):
        self.assertIn('NO REPLY',self.r.e.rows()[0][3])
    def test_check_no_write(self):
        x=calibrated();x[4].reverse()
        _,report,proposal=call(x,route=b'/check')
        self.assertIsNone(proposal);self.assertIn(b'C1>P4@1',report)
        x[4][1]=x[4][0]
        with self.assertRaises(ValueError):call(x,route=b'/check')
    def test_decay(self):
        self.assertEqual(core.slew(-25,-10,5),-20)
        self.assertEqual(core.slew(-25,10,5),0)
        self.assertEqual(core.slew(25,0,5),0)
