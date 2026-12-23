"""SRC4.1 escalation path and release regression. No target I/O."""
import unittest,time
from unittest.mock import patch
import test_board as board
import test_target as base
from test_target import IDLE,ACK,DONE,MID
from pins import INPUT
from core import Controls
ZOOM=(32000,32000,50500)
PTZ=(50500,50500,50500)

class StopLogic(unittest.TestCase):
    def setUp(self):
        b=self.b=base.Bench()
        b.init()
        self.calls=[]
        b.p.final_stop=lambda a:self.calls.append((a,b.hw.power)) or True
    def moving(self,raw=ZOOM):
        b=self.b
        b.arm()
        b.runfor(12,raw=raw)
        if raw==ZOOM: # the initial cross-axis STOP must complete first
            b.p.rx=ACK+DONE
            b.runfor(1,raw=raw)
        self.assertTrue(b.e.links['CAM1'].live_axes)
        self.assertTrue(b.e.links['CAM1'].replies.pending)
    def terminal(self):
        b=self.b
        self.assertEqual(self.calls,[(1,True)])
        self.assertFalse(b.hw.power)
        self.assertTrue(b.hw.cancelled)
        self.assertTrue(b.e.fault)
        self.assertTrue(all(not x for x in b.e.router.pending.values()))
        self.assertFalse(any(p.sent for p in b.hw.ports[1:]))
        old=len(b.p.sent)
        b.p.rx=ACK+DONE
        b.grant()
        self.assertEqual(len(b.p.sent),old)
        self.assertFalse(b.hw.power)
        self.assertEqual(len(self.calls),1)
    def test_unanswered_zoom_release(self):
        self.moving()
        self.b.runfor(14)
        self.terminal()
    def test_unanswered_pan_release(self):
        self.moving(PTZ)
        self.b.runfor(14)
        self.terminal()
    def test_ack_no_completion(self):
        self.moving()
        self.b.p.rx=ACK
        self.b.runfor(14)
        self.terminal()
    def test_timeout_during_sustained_demand(self):
        self.moving()
        self.b.runfor(101,raw=ZOOM)
        self.terminal()
    def test_unresponsive_old_camera(self):
        self.moving()
        self.b.runfor(28,IDLE^2,ZOOM)
        self.terminal()
    def test_io_error_still_inhibits(self):
        self.moving()
        def broken(a):
            self.calls.append((a,self.b.hw.power))
            raise OSError('test')
        self.b.p.final_stop=broken
        self.b.runfor(14)
        self.terminal()
        self.assertEqual(self.b.e.fault,'STOP UNVERIFIED')
    def test_gate_loss_never_reenables(self):
        self.moving()
        self.b.hw.power=False
        self.b.runfor(20)
        self.assertFalse(self.calls)
        self.assertFalse(self.b.hw.power)
    def test_no_tx_without_motion(self):
        self.b.move()
        self.b.runfor(110)
        self.assertFalse(self.calls)
        self.assertFalse(self.b.hw.power)
    def test_normal_zoom_stop_clears_live(self):
        self.moving()
        b=self.b
        for _ in range(4):
            if b.e.links['CAM1'].replies.pending is not None:b.p.rx=ACK+DONE
            b.runfor(1)
        self.assertEqual(b.e.links['CAM1'].live_axes,0)
        self.assertFalse(self.calls)
        self.assertTrue(b.hw.power)
    def test_preset_write_and_recall_local_only(self):
        b=self.b
        b.arm()
        for name,expected in [('PRESET2','CALL'),('STORE',None),('PRESET1','SAVE')]:
            b.runfor(12,IDLE^(1<<INPUT.index(name)))
            b.runfor(12)
            if expected:self.assertTrue(b.e.local.startswith(expected),b.e.local)
        self.assertFalse(any(p.sent for p in b.hw.ports))
    def test_quick_adc_spike_suppressed(self):
        self.b.arm()
        self.b.runfor(9,raw=ZOOM)
        self.b.runfor(15)
        self.assertFalse(self.b.p.sent)
    def test_key_bounce(self):
        c=Controls()
        for t in range(10):
            self.assertEqual(c.sample(IDLE^(t%2),t)[0],[])
        self.assertEqual(c.sample(IDLE^1,18)[0],[])
        self.assertEqual(c.sample(IDLE^1,19)[0],['CAM1'])

class StopWire(unittest.TestCase):
    def setUp(self):
        self.b=board.TestBoard()
        self.b.setUp()
        self.p=self.b.p
        self.h=self.b.h
    def test_low_rx_blocks_start(self):
        self.assertTrue(self.h.idle())
        self.p.b(0)
        self.assertFalse(self.h.idle())
    def test_overfull_tx_blocks_stop(self):
        self.h.on()
        self.p.tx.words=[0]*4
        self.assertFalse(self.p.final_stop(1))
        self.assertEqual(self.p.tx.words,[0]*4)
    def test_held_low(self):
        self.assertFalse(self.p.final_stop(1))
        self.assertFalse(self.p.tx.words)
    def test_stalled_serializer_times_out(self):
        self.h.on()
        with patch.object(time,'ticks_us',side_effect=[0,500,35000],create=True),patch.object(time,'ticks_diff',lambda a,b:a-b,create=True):
            self.assertFalse(self.p.final_stop(1))
        self.assertEqual(len(self.p.tx.words),5)
    def test_two_literal_stop_frames_no_reply(self):
        self.h.on()
        for a in range(1,8):
            self.p.tx.words=[]
            with patch.object(time,'ticks_us',return_value=5,create=True),patch.object(time,'ticks_diff',lambda a,b:a-b,create=True),patch.object(self.p.tx,'tx_fifo',side_effect=[3,0]):
                self.assertTrue(self.p.final_stop(a))
            bits=[(w>>n)&1023 for w in self.p.tx.words for n in (0,10,20)]
            self.assertTrue(all((c&513)==512 for c in bits))
            self.assertEqual([(c>>1)&255 for c in bits],[128+a,1,6,1,1,1,3,3,255,128+a,1,4,7,0,255])

class PanelResponse(unittest.TestCase):
    def setUp(self):
        self.b=base.Bench()
        self.b.init()
    def test_four_byte_error_immediately_latches(self):
        b=self.b
        b.runfor(1)
        b.screen.rx=b'\x1a'+base.END
        b.runfor(1)
        self.assertEqual(b.e.fault,'DISPLAY LOST')
    def test_fragmented_response(self):
        b=self.b
        b.runfor(1)
        response=b.screen.rx
        for byte in response:
            b.screen.rx=bytes((byte,))
            b.runfor(1)
        self.assertFalse(b.e.fault)
        self.assertEqual(b.e.panel.confirmed,0)
    def test_extra_tail_faults(self):
        b=self.b
        b.runfor(1)
        b.screen.rx+=b'q'
        b.runfor(1)
        self.assertEqual(b.e.fault,'DISPLAY LOST')
    def test_unsolicited_startup_faults(self):
        b=self.b
        b.screen.rx=b'\x88'+base.END
        b.runfor(1)
        self.assertEqual(b.e.fault,'DISPLAY LOST')
