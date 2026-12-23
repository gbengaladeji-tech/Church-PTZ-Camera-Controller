from test_service import rig_create
from test_target import IDLE,MID,CFG,Panel,ACK,DONE
from engine4 import GuardedEngine,HOLD
import unittest
MOVE=(28252,32000,32000)
class Hold(unittest.TestCase):
    def setUp(self):
        r=self.r=rig_create()
        r.e=GuardedEngine(r.hw,CFG,Panel(r.screen),True)
        self.stops=[]
        r.p.final_stop=lambda a:self.stops.append(a) or True
        r.arm();r.runfor(70)
    def tick(self,raw=MID,word=IDLE^HOLD):
        r=self.r
        if r.e.links['CAM1'].replies.pending is not None:r.p.rx=ACK+DONE
        r.runfor(1,word,raw)
    def moving(self):
        for i in range(160):self.tick()
        for i in range(40):self.tick(MOVE)
        self.assertTrue(any(b[2:4]==b'\x06\x01' and b[6]!=3 for b in self.r.p.sent))
    def test_joystick_alone(self):
        self.r.runfor(40,IDLE,MOVE);self.assertFalse(self.r.p.sent);self.assertFalse(self.r.hw.power)
    def test_early_motion(self):
        self.tick();self.tick(MOVE);self.assertFalse(self.r.p.sent);self.assertFalse(self.r.hw.power)
    def test_no_hold_replay(self):
        self.tick();self.tick(word=IDLE);self.r.grant();self.assertFalse(self.r.hw.power)
    def test_stop_on_release(self):
        self.moving();self.tick(MOVE,IDLE);self.assertEqual(self.stops,[1]);self.assertFalse(self.r.hw.power)
    def test_timeout(self):
        self.moving()
        for i in range(1900):self.tick(MOVE)
        self.assertEqual(self.stops,[1]);self.assertFalse(self.r.hw.power)
    def test_conflict(self):
        self.moving();self.tick(MOVE,IDLE^HOLD^2);self.assertEqual(self.stops,[1]);self.assertFalse(self.r.hw.power)
    def test_stuck_before_arm(self):
        r=rig_create();r.e=GuardedEngine(r.hw,CFG,Panel(r.screen),True)
        r.runfor(3200,IDLE^HOLD);self.assertFalse(r.hw.power);self.assertTrue(r.e.fault)
