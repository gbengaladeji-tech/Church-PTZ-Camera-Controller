import unittest,tempfile,sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'firmware'))
from engine4 import Engine,pack,SLOW
from pins import INPUT
import settings4
from panel4 import Panel,BASE,END
CFG=[4,[[12000,32000,51000]]*3,9600,[1]*4,100]
IDLE=(1<<47)-1
MID=(32000,)*3
ACK=b'\x90\x41\xff'
DONE=b'\x90\x51\xff'
class IO:
    def __init__(self):
        self.rx=b'';self.sent=[];self.power=False;self.reset=0
    def read(self,n):
        r,self.rx=self.rx[:n],self.rx[n:]
        return r
    def write(self,p):self.sent.append(p);return len(p)
    def off(self):self.power=False
    def sense(self):return self.power
    def on(self):self.power=True
    def idle(self):return True
    def cancel(self):self.cancelled=True
class Screen(IO):
    echo=True
    page=0
    def write(self,p):
        for cmd in p.split(END):
            if cmd.startswith(b'page '):self.page=int(cmd[5:])
        if self.echo:self.rx=b'q'+(BASE+self.page).to_bytes(4,'little')+END
        return super().write(p)
class Bench(unittest.TestCase):
    def init(self,permit=True,reset=0):
        self.hw=h=IO();h.reset=reset;h.ports=[IO() for _ in range(4)]
        self.screen=Screen()
        self.e=Engine(h,CFG,Panel(self.screen),permit)
        self.p=h.ports[0];self.t=-1
    def setUp(self):self.init()
    def runfor(self,n,word=IDLE,raw=MID):
        for _ in range(n):
            self.t+=1
            self.e.tick(self.t,word,raw)
    def grant(self):
        self.runfor(1050);self.runfor(1060,IDLE^SLOW);self.runfor(570)
    def arm(self):
        self.grant()
        self.assertTrue(self.e.enabled,self.e.fault)
        self.runfor(16,IDLE^1);self.runfor(530)
        self.assertTrue(self.e.session.operator.armed,self.e.fault)
    def move(self):
        self.arm()
        self.runfor(12,raw=(32000,32000,50500))
        self.assertTrue(self.p.sent,self.e.fault)
    def test_diag(self):
        self.init(False);self.grant();self.assertFalse(self.hw.power)
    def test_watchdog(self):
        self.init(True,2);self.grant();self.assertFalse(self.hw.power)
    def test_restart(self):
        self.arm();self.e=Engine(self.hw,CFG,Panel(Screen()),True)
        self.assertFalse(self.hw.power);self.assertTrue(self.e.session.fault)
    def test_held_before_ready(self):
        self.runfor(1650,IDLE^SLOW);self.runfor(600);self.assertFalse(self.hw.power)
    def test_long_preheld_must_release_first(self):
        self.runfor(2350,IDLE^SLOW);self.runfor(600);self.assertFalse(self.hw.power)
    def test_consent_cancel(self):
        self.runfor(1100);self.runfor(1200,IDLE^SLOW);self.runfor(2,IDLE^1)
        self.runfor(600);self.assertFalse(self.hw.power)
    def test_stuck(self):
        self.arm();self.runfor(3100,IDLE^1);self.assertEqual(self.e.fault,'STUCK BUTTON')
    def test_unplug(self):
        self.arm();self.runfor(1,(1<<48)-1);self.assertFalse(self.hw.power)
    def test_spare(self):
        self.arm();self.runfor(1,IDLE^(1<<20));self.assertFalse(self.hw.power)
    def test_adc(self):
        self.arm();self.runfor(1,raw=(0,0,0));self.assertFalse(self.hw.power)
    def test_gate_high(self):
        self.hw.power=True;self.runfor(1);self.assertEqual(self.e.fault,'GP15 MISMATCH')
    def test_gate_low(self):
        self.arm();self.hw.power=False;self.runfor(1);self.assertTrue(self.e.fault)
    def test_delay(self):
        self.arm();self.t+=22;self.runfor(1);self.assertFalse(self.hw.power)
    def test_panel_failure(self):
        self.arm();self.screen.echo=False;self.runfor(1150);self.assertEqual(self.e.fault,'DISPLAY LOST')
    def test_panel_mismatch(self):
        self.runfor(1);self.screen.rx=b'q'+bytes(4)+END;self.runfor(1);self.assertTrue(self.e.fault)
    def test_pages(self):
        s=self.e.panel
        for i in range(3):
            t=i*420;s.cycle(t,self.e.rows(),int(i!=0));self.assertTrue(s.cycle(t+1,self.e.rows()))
            self.assertEqual(s.confirmed,i)
    def test_stale(self):
        self.arm();self.p.rx=ACK[:2];self.runfor(1);self.assertFalse(self.hw.power)
    def test_timeout(self):
        self.move();self.runfor(105);self.assertFalse(self.hw.power)
    def test_no_ack(self):
        self.move();self.p.rx=DONE;self.runfor(1);self.assertFalse(self.hw.power)
    def test_late(self):
        self.move();self.runfor(105);self.p.rx=ACK+DONE;self.runfor(2);self.assertFalse(self.hw.power)
    def test_reply(self):
        self.move();self.p.rx=ACK+DONE;self.runfor(1);self.assertTrue(self.hw.power)
    def test_select(self):
        self.arm();self.runfor(16,IDLE^2);self.assertEqual(self.e.session.operator.selected,'CAM2')
        self.assertTrue(self.p.sent);self.assertFalse(self.hw.ports[1].sent)
    def test_reversal(self):
        self.move()
        for z in [50500]*3+[13000]*18:
            if self.e.links['CAM1'].replies.pending is not None:self.p.rx=ACK+DONE
            self.runfor(1,raw=(32000,32000,z))
        z=[p[4] for p in self.p.sent if p[2:4]==b'\x04\x07']
        self.assertEqual([x>>4 for x in z],[2,0,3])
    def test_focus_local(self):
        self.arm()
        for mask in [1,3,2,0]:self.runfor(1,IDLE^(mask<<13))
        self.assertEqual(abs(self.e.count[0]),1);self.assertFalse(self.p.sent)
    def test_pack(self):
        for n in range(1,13):
            data=bytes(range(n));words=pack(data)
            chunks=[(w>>s)&1023 for w in words for s in [0,10,20]]
            self.assertEqual(chunks[:n],[512+x*2 for x in data])
            self.assertTrue(all(a==1023 for a in chunks[n:]))
    def test_bad_config(self):
        for bad in [[],[4,[[1,1,1]]*3,*CFG[2:]],[4,CFG[1],True,[1]*4,100],CFG[:3]+[[1,2,3,8],100]]:
            with self.assertRaises(ValueError):settings4.encode(bad)
    def test_config(self):
        with tempfile.TemporaryDirectory() as root:
            p=root+'/new.cfg';settings4.save(CFG,p);self.assertEqual(settings4.load(p),CFG)
            b=Path(p).read_bytes()
            for i in range(len(b)):
                Path(p).write_bytes(b[:i]+bytes([b[i]^1])+b[i+1:])
                with self.assertRaises(ValueError):settings4.load(p)
