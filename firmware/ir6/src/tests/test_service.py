import unittest,sys,json,tempfile,io
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'firmware'))
import service5 as s, profile5 as p, core
from test_target import Bench as B,IDLE,MID
# Avoid discovering an imported TestCase twice.
Rig=B
del B
def rig_create(C=Rig):
    r=C();r.setUp();return r
del Rig
key=b'1'*32
host=b'192.168.55.2'
headers={b'x-session':key,b'host':host,b'origin':b'http://'+host,b'content-type':b'application/json'}
class Conn(io.BytesIO):
    def recv(self,n):return self.read(min(n,13))
def call(x,method=b'POST',route=b'/stage',h=headers):
    return s.dispatch((method,route,h,json.dumps(x).encode()),key,host,None,None)
def calibrated():
    x=p.factory();x[5]=[[12000,32000,51000]]*3
    for r in x[4]:r[2]=1
    return x
class Review(unittest.TestCase):
    def setUp(self):self.old=core.TUNE,core.SPEED_CAP,core.SLOTS
    def tearDown(self):core.TUNE,core.SPEED_CAP,core.SLOTS=self.old
    def test_ranges(self):
        for index,v in [(0,4),(1,'224.1.1.2'),(1,'10.0.0.0'),(2,19201),(3,0),(4,[]),(5,[[0,1,2]]*3),(6,[34]*3),(7,[101]*3),(8,[20,19,70]),(9,[1]*12)]:
            x=calibrated();x[index]=v
            with self.assertRaises(ValueError):p.check(x)
    def test_identity(self):
        for i,v in [(0,2),(1,'192.168.55.2'),(1,'192.168.55.12'),(2,3),(3,8),(0,True)]:
            x=calibrated();x[4][0][i]=v
            with self.assertRaises(ValueError):p.check(x)
    def test_factory_and_ip_inhibit(self):
        with self.assertRaises(ValueError):p.activate(p.factory())
        for mode in [0,2]:
            x=calibrated();x[4][3][2]=mode
            with self.assertRaises(ValueError):p.activate(x)
    def test_sensitivity(self):
        x=calibrated();x[7]=[40,70,85];x[6]=[80,80,80];c=p.activate(x)
        self.assertEqual(c[0],4)
        a=[[j/65535 for j in t] for t in c[1]]
        self.assertEqual(core.scale_axes([36500/65535]*3,a),(0,0,0))
        self.assertEqual(core.scale_axes([51000/65535]*3,a),(.4,.7,.85))
    def test_reset(self):
        self.assertEqual(call([],route=b'/reset')[2],p.factory())
    def test_no_write_from_web(self):
        with patch.object(p,'save',side_effect=AssertionError):
            self.assertEqual(call(calibrated())[2],calibrated())
    def test_rejection(self):
        for k in headers:
            with self.assertRaises(ValueError):call(p.factory(),h=dict(list(headers.items())+[(k,b'2'*32)]))
        for path in [b'/move',b'/arm',b'/../',b'/save',b'/reboot',b'/apply']:
            with self.assertRaises(ValueError):call([],route=path)
    def test_request(self):
        head=b'POST /reset HTTP/1.1\r\nHost: test\r\n'
        self.assertEqual(s.request(Conn(head+b'Content-Length: 2\r\n\r\n[]'))[-1],b'[]')
        for rest in [b'Host: other',b'Transfer-Encoding: chunked',b'Content-Length: 900',b'Content-Length: 1\r\nContent-Length: 2',b'A:'+b'x'*2100,b'Content-Length: 10']:
            with self.assertRaises(ValueError):s.request(Conn(head+rest+b'\r\n\r\n'))
    def test_invalid_profile(self):
        for b in [b'['*100,b'[]',b'[]\x00',b'0'*799,b'[[[[]]]]',b'{}']:
            with self.assertRaises(ValueError):p.parse(b)
    def test_interrupted_commit(self):
        with tempfile.TemporaryDirectory() as d:
            name=d+'/x';p.save(calibrated(),name)
            with patch.object(p.os,'rename',side_effect=OSError):
                with self.assertRaises(OSError):p.save(p.factory(),name)
            self.assertEqual(p.read(name),calibrated())
    def test_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/'cfg';p.save(calibrated(),str(a));raw=a.read_bytes()
            for i in range(len(raw)):
                for b in [raw[:i],raw[:i]+bytes([raw[i]^1])+raw[i+1:]]:
                    a.write_bytes(b)
                    with self.assertRaises(ValueError):p.read(a)
    def test_encoder_impossible_transition(self):
        r=rig_create();r.arm();r.runfor(1,IDLE^(3<<13));self.assertFalse(r.hw.power);self.assertEqual(r.e.fault,'ENCODER PHASE')
    def test_all_axes_in_deadband(self):
        p.activate(calibrated());r=rig_create();r.arm()
        for i in range(2500):r.runfor(1,raw=tuple(32000+((i*j)%4801)-2400 for j in (19,23,29)))
        self.assertTrue(r.hw.power);self.assertFalse(r.p.sent)
    def test_silence_latches(self):
        r=rig_create();r.move();r.runfor(110)
        r.grant();self.assertFalse(r.hw.power)
    def test_missing_p4(self):
        r=rig_create();r.screen.echo=False;r.grant();self.assertFalse(r.hw.power)
    def test_profile_preset(self):
        x=calibrated();x[9].reverse();p.activate(x)
        r=rig_create();r.arm();r.runfor(20,IDLE^(1<<24))
        self.assertIn('12 LOCK',r.e.local);self.assertFalse(r.p.sent)
