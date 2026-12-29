import sys,unittest,types
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[2]),str(Path(__file__).resolve().parents[1]/'firmware')]
import test_board,service5
from experiment81 import Fixture
from dvip81 import ResponseStream

class Interlock(unittest.TestCase):
    def setUp(self):
        f=self.f=Fixture()
        f.setUp()
        self.addCleanup(f.tearDown)
    def begin(self):
        f=self.f
        f.engage(1)
        for i in range(100):f.pose(1,min(i*100,4000))
        self.assertFalse(f.e.fault or f.r.p.sent)
    def active(self):
        self.begin()
        for i in range(40):self.f.pose(1,4000,2)
        self.assertTrue(self.f.r.p.sent)
    def test_cannot_preconfirm(self):
        self.f.step(token=1)
        self.assertEqual(self.f.e.trigger,'CONFIRM EARLY')
    def test_non_boolean(self):
        self.f.step(token=True)
        self.assertEqual(self.f.e.trigger,'CONFIRM DATA')
    def test_release_and_replay(self):
        self.active()
        f=self.f
        f.pose(1,4000)
        self.assertEqual(f.e.trigger,'CONFIRM RELEASE')
        self.assertEqual(f.calls,[1])
        n=len(f.r.p.sent)
        for i in range(500):f.pose(1,4000,2)
        self.assertFalse(f.r.hw.power)
        self.assertEqual(len(f.r.p.sent),n)
    def test_stale(self):
        self.active()
        self.f.step(skip=True)
        self.assertEqual(self.f.e.trigger,'CONFIRM AGE')
        self.assertFalse(self.f.r.hw.power)
    def test_link_trip(self):
        self.active()
        self.f.pose(1,4000,2,link=False)
        self.assertEqual(self.f.e.trigger,'SUPERVISOR TRIP')
    def test_power_trip(self):
        self.active()
        self.f.pose(1,4000,2,power=False)
        self.assertFalse(self.f.r.hw.power)
    def test_repeated_seq(self):
        self.begin()
        f=self.f
        f.e.confirm(f.e.history[0],f.t+1,2)
        self.assertEqual(f.e.trigger,'CONFIRM SEQUENCE')
    def test_duplicate(self):
        self.f.e.confirm(1,0,0)
        self.f.e.confirm(2,0,0)
        self.assertEqual(self.f.e.trigger,'CONFIRM OVERWRITE')
    def test_selection_change(self):
        self.begin()
        self.f.e.session.operator.selected='CAM2'
        self.f.pose(1,4000,2)
        self.assertEqual(self.f.e.trigger,'TARGET CHANGE')
    def test_neutral_is_terminal(self):
        self.active()
        for i in range(4):self.f.pose(1,3000-i*1000,2)
        self.assertTrue(self.f.e.fault)
        self.assertFalse(self.f.r.hw.power)
    def test_after_reset_held(self):
        f=self.f
        f.r.hw.reset=3
        f.e.permit=False
        for i in range(1200):f.step(token=2)
        self.assertFalse(f.r.hw.power or f.r.p.sent)

class BoardGuard(unittest.TestCase):
    def test_inhibit(self):
        for mode in ['idle','command','both','gate','running','fifo','permit']:
            b=test_board.TestBoard()
            b.setUp()
            e=types.SimpleNamespace(enabled=mode in ('both','command'),permit=mode=='permit')
            if mode in ('both','gate'):b.h.gate(1)
            if mode=='running':b.p.tx.active(1)
            if mode=='fifo':b.p.tx.put(1)
            if mode=='idle':b.b.check_observer(b.h,e)
            else:
                with self.assertRaises(RuntimeError):b.b.check_observer(b.h,e)
                self.assertFalse(b.h.sense())
                self.assertTrue(all(not p.tx.active() for p in b.h.ports))
    def test_diag_samples(self):
        check=service5.health_snapshot
        self.assertEqual(check(lambda:0,lambda:[0,10,65535]),[0,10,65535])
        for arr in [[-1,0,0],[0,65536,0],[True,1,2],None,[1,2]]:
            with self.assertRaises(ValueError):check(lambda:0,lambda:arr)
        for seq in [(1,0),(0,1)]:
            with self.assertRaises(RuntimeError):check(iter(seq).__next__,lambda:[1,2,3])

class Stream(unittest.TestCase):
    frame=bytes.fromhex('00059041ff00059051ff')
    def test_all_partitions(self):
        for mask in range(512):
            r=ResponseStream(1)
            r.feed(0,b'')
            pos=0
            for i in range(1,10):
                if mask & (1<<(i-1)):
                    self.assertFalse(r.feed(i,self.frame[pos:i]))
                    pos=i
            self.assertTrue(r.feed(10,self.frame[pos:]))
    def test_bad_packets(self):
        for bad in ['0001','ffff','00059051ff','00059041ee','0005a041ff','0006906102ff',
                    '00059041ff00059052ff','00059041ff00059041ff',self.frame.hex()+'00']:
            r=ResponseStream(1)
            with self.assertRaises(ValueError):r.feed(0,bytes.fromhex(bad))
            with self.assertRaises(ValueError):r.feed(1,self.frame)
            self.assertFalse(r.completed)
    def test_no_extension(self):
        r=ResponseStream(1)
        r.feed(0,b'')
        r.feed(199,self.frame[:9])
        with self.assertRaises(ValueError):r.feed(200,self.frame[9:])
    def test_cut_or_clock(self):
        for t,link in [(3,False),(1,True)]:
            r=ResponseStream(1)
            r.feed(2,b'')
            with self.assertRaises(ValueError):r.feed(t,self.frame,link)
