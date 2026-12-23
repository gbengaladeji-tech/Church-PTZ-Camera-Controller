"""Independent simulated inputs. No physical serial or motion evidence."""
import unittest,sys
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'firmware')]
import core,profile5
from test_service import rig_create,calibrated
from test_target import IDLE,ACK,DONE,Panel
from engine4 import IntentEngine,HOLD,DIRECTIONS
HELD=IDLE^HOLD
CENTER=(32323,)*3
ALLOW=HELD^DIRECTIONS[1]
class Intent(unittest.TestCase):
    def setUp(self):
        self.old=core.TUNE,core.SPEED_CAP,core.SLOTS
        self.r=r=rig_create()
        x=calibrated();x[5]=[[9276,32323,55656]]*3
        self.calls=[]
        r.p.final_stop=lambda address:self.calls.append(address) or True
        self.e=r.e=IntentEngine(r.hw,profile5.activate(x),Panel(r.screen),True)
        r.arm();r.runfor(75,IDLE,CENTER)
    def tearDown(self):
        core.TUNE,core.SPEED_CAP,core.SLOTS=self.old
    def engage(self):
        self.r.runfor(160,HELD,CENTER)
        self.r.runfor(45,ALLOW,CENTER)
        self.assertTrue(self.e.ready)
    def ramp(self,axis=0,side=1):
        r=self.r
        for j in range(1,81):
            raw=list(CENTER)
            raw[axis]+=side*min(4002,j*100)
            if self.e.links['CAM1'].replies.pending is not None:r.p.rx=ACK+DONE
            r.runfor(1,ALLOW,tuple(raw))
    def locked(self):
        r=self.r; n=len(r.p.sent)
        self.assertTrue(self.e.fault)
        r.p.rx=ACK+DONE
        r.runfor(3000);r.runfor(250,ALLOW)
        self.assertFalse(r.hw.power);self.assertEqual(n,len(r.p.sent))
        self.assertFalse(any(p.sent for p in r.hw.ports[1:]))
    def test_already_held_direction(self):
        self.r.runfor(1,ALLOW,CENTER);self.locked()
    def test_two_keys(self):
        self.engage();self.r.runfor(1,ALLOW^DIRECTIONS[4],CENTER);self.locked()
    def test_wrong_axis(self):
        self.engage();self.ramp(1);self.locked();self.assertFalse(self.r.p.sent)
    def test_wrong_sign(self):
        self.engage();self.ramp(0,-1);self.locked();self.assertFalse(self.r.p.sent)
    def test_authorized_same_side_residual(self):
        self.engage();self.ramp()
        self.assertTrue(any(p[2:4]==bytes([6,1]) and p[6]!=3 for p in self.r.p.sent))
        self.r.runfor(1,HELD,(36325,32323,32323))
        self.locked();self.assertEqual(self.calls,[1])
    def test_panel_loss(self):
        self.engage();self.ramp()
        self.r.screen.rx=b'!';self.r.runfor(1,ALLOW,(36325,32323,32323))
        self.locked();self.assertEqual(self.calls,[1]);self.assertEqual(self.e.trigger,'DISPLAY LOST')
    def test_chain(self):
        self.engage();self.ramp()
        self.r.runfor(1,ALLOW^(1<<46),(36325,32323,32323))
        self.locked();self.assertEqual(self.calls,[1])
    def test_no_stop_reassertion(self):
        self.engage();self.ramp()
        self.r.hw.off()
        self.r.runfor(1,ALLOW,(36325,32323,32323));self.locked()
        self.assertFalse(self.calls)
    def test_rejected_terminal_stop(self):
        self.engage();self.ramp()
        self.r.p.final_stop=lambda a:self.calls.append(a) or False
        self.r.runfor(1,HELD,(36325,32323,32323));self.locked()
        self.assertEqual(self.calls,[1]);self.assertEqual(self.e.fault,'STOP UNVERIFIED')
    def test_reply_noise(self):
        self.engage();self.ramp()
        self.r.p.rx=b'\x99\x00\xff'
        self.r.runfor(1,ALLOW,(36325,32323,32323))
        self.locked()
    def test_clock_late(self):
        self.engage();self.ramp()
        self.e.tick(self.r.t+22,ALLOW,(36325,32323,32323))
        self.locked();self.assertEqual(self.calls,[1])
    def test_consent_expires(self):
        self.engage();self.r.runfor(1900,ALLOW,CENTER)
        self.locked();self.assertFalse(self.r.p.sent)
