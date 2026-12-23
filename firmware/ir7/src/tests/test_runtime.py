"""Call frozen entry and server loop on host doubles. No real link or flash."""
from unittest.mock import patch
import io,unittest,sys,types,runpy
from pathlib import Path
fw=Path(__file__).resolve().parents[1]/'firmware'
sys.path.insert(0,str(fw))
import service5 as s
class Pin:
    OUT=1;IN=0;PULL_UP=1
    history=[]
    def __init__(self,n,*a,value=0):self.n=n;self.v=value;Pin.history.append((self.n,value))
    def __call__(self,*a):
        if a:self.v=a[0];Pin.history.append((self.n,self.v))
        return self.v
class Channel(io.BytesIO):
    def recv(self,n):return self.read(n)
    def settimeout(self,t):pass
    def close(self):self.closed_by_test=True
class Nic:
    def __init__(self,status):self.link=iter(status);self.state=[]
    def active(self,b):self.state.append(b)
    def ifconfig(self,*x):
        if x:self.config=x[0]
        return self.config
    def isconnected(self):return next(self.link)
class Listener:
    def bind(self,x):self.addr=x
    def listen(self,x):pass
    def settimeout(self,t):pass
    def close(self):self.closed=True
    def accept(self):
        if self.request is None:raise OSError('timeout')
        return Channel(self.request),None
class TestRuntime(unittest.TestCase):
    def simulate(self,cmd=None,stuck=False,after=True):
        Pin.history=[];log=[];nic=Nic([True,False] if not cmd else [True,True,after])
        def spi(**kw):
            self.assertEqual([kw[x].n for x in ('sck','mosi','miso')],[21,23,22])
        def network(sp,cs,rst):
            self.assertEqual((cs.n,rst.n),(20,24));return nic
        def feed():log.append('feed')
        m=types.SimpleNamespace(Pin=Pin,WIZNET_PIO_SPI=spi,WDT=lambda **kw:types.SimpleNamespace(feed=feed),reset=lambda:log.append('reset'))
        listener=Listener();listener.request=None
        if cmd:listener.request=b'POST /reset HTTP/1.1\r\nHost: 192.168.55.2\r\nOrigin: http://192.168.55.2\r\nX-Session: '+b'11'*16+b'\r\nContent-Type: application/json\r\nContent-Length: 2\r\n\r\n[]'
        poll=types.SimpleNamespace(register=lambda *a:None,poll=lambda n:True)
        mods={'machine':m,'network':types.SimpleNamespace(WIZNET5K=network),'socket':types.SimpleNamespace(socket=lambda:listener),'select':types.SimpleNamespace(poll=lambda:poll,POLLIN=1)}
        clock=types.SimpleNamespace(ticks_ms=lambda:1,ticks_diff=lambda a,b:a-b,sleep_ms=lambda n:None)
        with patch.dict(sys.modules,mods),patch.object(sys,'stdin',io.StringIO(cmd or '')),patch.object(s,'time',clock),patch.object(s.os,'urandom',return_value=b'\x11'*16),patch.object(s.prof,'read',side_effect=ValueError),patch.object(s.prof,'save',side_effect=lambda v:log.append('save')),patch('builtins.print'):
            s.start()
        self.assertEqual(nic.state,[True,False]);self.assertEqual(log[-1],'reset')
        self.assertTrue(listener.closed);self.assertIn('feed',log)
        self.assertFalse(any(v for n,v in Pin.history if n==15))
        return log
    def test_disconnect(self):self.assertNotIn('save',self.simulate())
    def test_local_discard(self):self.assertNotIn('save',self.simulate('NO\n'))
    def test_link_drop_during_reply(self):self.assertNotIn("save",self.simulate("APPLY\r",after=False))
    def test_local_commit(self):self.assertEqual(self.simulate('APPLY\r').count('save'),1)
    def test_board_entry(self):
        for service in (False,True):
            Pin.history=[]
            with patch.dict(sys.modules,{'machine':types.SimpleNamespace(Pin=Pin,reset_cause=lambda:3),'diag_volume':types.SimpleNamespace(mount=lambda:'unmounted'),'edition':types.SimpleNamespace(VERSION='fixture',SERVICE=service),'board4':types.SimpleNamespace()}),patch('builtins.print'):
                runpy.run_path(str(fw/'banna_boot.py'))
            self.assertEqual(Pin.history,[(15,0)])
