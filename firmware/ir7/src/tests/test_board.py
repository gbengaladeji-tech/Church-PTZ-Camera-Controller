"""Execute actual board wrapper against API doubles. No PIO instruction execution."""
import unittest,sys,types,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'firmware'))
from unittest.mock import patch
class Pin:
    IN=0;OUT=1;PULL_UP=2
    def __init__(self,n,*a,value=0):
        self.n=n;self.v=1 if a==(Pin.IN,Pin.PULL_UP) else value;self.writes=[];self.inputs=[]
    def __call__(self,*a):
        if a:self.v=a[0];self.writes.append(self.v)
        return self.inputs.pop(0) if self.inputs else self.v
    def read_u16(self):return self.n*1000
class SM:
    def __init__(self,id,*args,**kwargs):
        self.id=id;self.words=[]
    def active(self,b=None):
        if b is None:return self.act
        self.act=b
    def tx_fifo(self):return len(self.words)
    rx_fifo=tx_fifo
    def put(self,w):self.words.append(w)
    def get(self):return self.words.pop(0)
class TestBoard(unittest.TestCase):
    def setUp(self):
        self.reg={0x40058008:0}
        machine=types.SimpleNamespace(ADC=Pin,Pin=Pin,UART=lambda *a,**kw:kw,mem32=self.reg,WDT=None)
        rp2=types.SimpleNamespace(StateMachine=SM,asm_pio=lambda **kw:lambda fn:fn,
            PIO=types.SimpleNamespace(OUT_HIGH=1,SHIFT_RIGHT=1,JOIN_TX=8,JOIN_RX=8))
        with patch.dict(sys.modules,{'machine':machine,'rp2':rp2}):
            import board4
            self.b=board4
            self.h=board4.Hardware([4,None,9600])
        self.reg[board4.FDEBUG]=0
        self.p=self.h.ports[0];self.h.scanned=0
    def test_pins(self):
        h=self.h
        self.assertEqual([(p.a.n,p.b.n,p.tx.id,p.rx.id) for p in h.ports],[(0,1,0,4),(2,3,1,5),(6,7,2,6),(8,9,3,7)])
        self.assertEqual([h.uart['tx'].n,h.uart['rx'].n,h.clock.n,h.load.n,h.data.n,h.gate.n],[4,5,10,11,12,15])
        self.assertTrue(h.idle());self.assertFalse(h.sense())
    def test_scan(self):
        w=0x112233445566;h=self.h
        h.data.inputs=[(w>>i)&1 for i in range(48)]
        with patch.object(time,'sleep_us',lambda x:None,create=True):
            self.assertEqual(h.scan(),(w,(26000,27000,28000)))
        self.assertEqual(h.clock.writes,[1,0]*48);self.assertEqual(h.load.writes,[0,1])
    def test_bad_stop(self):
        self.p.rx.words=[0x90<<23]
        with self.assertRaises(OSError):self.p.read(64)
    def test_overrun(self):
        self.reg[self.b.FDEBUG]=1
        with self.assertRaises(OSError):self.p.read(64)
    def test_rx(self):
        self.p.rx.words=[x<<23 for x in [0x190,0x141,0x1ff]]
        self.assertEqual(self.p.read(64),b'\x90A\xff')
    def test_tx(self):
        with patch.object(time,'ticks_us',lambda:3100,create=True),patch.object(time,'ticks_diff',lambda a,b:a-b,create=True):
            with self.assertRaises(OSError):self.p.write(b'123')
            with self.assertRaises(RuntimeError):self.h.on()
            self.assertFalse(self.h.sense())
            self.h.scanned=500
            self.h.gate(1)  # model a stuck-high request
            with self.assertRaises(OSError):self.p.write(b'123456789')
            self.assertFalse(self.p.final_stop(1))
            self.assertEqual(self.p.tx.words,[])
            self.assertFalse(self.p.tx.act)
            self.h.off()
            self.h.cancel();self.assertFalse(self.p.rx.act)
