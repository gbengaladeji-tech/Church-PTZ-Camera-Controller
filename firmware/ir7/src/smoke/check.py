import sys
sys.path.insert(0,sys.argv[1]+'/ports/rp2/modules')
sys.path.insert(0,sys.argv[2])
import board4
print('TX',list(board4.send3[0]))
print('RX',list(board4.listen[0]))
from engine4 import Engine,SLOW
import settings4
from panel4 import Panel,BASE,END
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
cfg=[4,[[12000,32000,51000]]*3,9600,[1]*4,100]
h=IO()
h.ports=[IO() for i in range(4)]
p=Panel(Screen())
e=Engine(h,cfg,p,True)
idle=(1<<47)-1
for t in range(3300):
    keys=SLOW if 1050<=t<2110 else 1 if 2700<=t<2716 else 0
    e.tick(t,idle^keys,(32000,32000,32000))
    if e.fault:raise ValueError(e.fault)
assert h.power and e.session.operator.armed
print('Synthetic consent and CAM1 OK')
for t in range(3300,3320):
    e.tick(t,idle,(32000,32000,50500))
    if e.fault:raise ValueError(e.fault)
assert h.ports[0].sent
print('Serial emulator',h.ports[0].sent)
assert list(board4.send3[0])==[32928,57405,24577,1602]
assert list(board4.listen[0])==[8352,8224,59943,16385,1603,16385,32768]
calls=[]
h.ports[0].final_stop=lambda a:calls.append(a) or True
h.ports[0].rx=b'\x90\x41\xff\x90\x51\xff'
e.tick(3320,idle,(32000,32000,50500))
assert h.ports[0].sent[-1][2:4]==b'\x04\x07'
for t in range(3321,3340):
    e.tick(t,idle,(32000,32000,32000))
assert calls==[1] and not h.power and e.fault
print('Terminal stop handler called on synthetic release without reply',e.fault)
