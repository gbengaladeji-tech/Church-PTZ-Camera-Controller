"""Repeatable motion-request experiment. Uses software ports only."""
import sys,csv
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D/'src/firmware'),str(D/'src/tests')]
import test_ir8 as ref
from consent81 import ConfirmedEngine
from panel4 import Panel
from test_target import IDLE
import profile5

class Fixture(ref.Fixture):
    def setUp(self):
        super().setUp()
        cfg=ref.base.calibrated()
        cfg[5]=[[9276,32323,55656]]*3
        self.e=self.r.e=ConfirmedEngine(self.r.hw,profile5.activate(cfg),Panel(self.r.screen),True)
    def step(self,*args,token=0,skip=False,**kwargs):
        if not skip:self.e.confirm((self.t+64000)%65536,self.t+1,token)
        return super().step(*args,**kwargs)
    def pose(self,slot,d,token=0,**kw):
        a,b=list(ref.C),list(ref.B)
        j=slot//2
        delta=d if slot%2 else -d
        a[j]+=delta
        b[j]-=delta
        self.step(tuple(a),tuple(b),self.keys,c=tuple(a),token=token,**kw)

def trial(mode,slot,n):
    f=Fixture();f.setUp()
    first=None
    try:
        f.engage(slot)
        for i in range(1,n+510):
            token=0
            if mode=='held early':token=slot+1
            if i>=n+60 and mode in ('genuine + confirmation','coherent + false confirmation','wrong confirmation'):
                token=1+(slot+int(mode=='wrong confirmation'))%6
            f.pose(slot,round(min(1,i/n)*4000),token)
            if f.r.p.sent and first is None:first=f.t
            if f.e.fault:break
        assert not any(p.sent for p in f.r.hw.ports[1:])
        assert f.e.fault and not f.e.enabled and not f.r.hw.power
        if first is not None:
            assert 0<=f.t-first<=180 and len(f.calls)==1,(f.t,first,f.calls)
        else:assert not f.calls
        return [int(first is not None),f.e.trigger,first,f.t,len(f.calls)]
    finally:f.tearDown()

if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    with (D/'Confirmation81.csv').open('w',newline='') as out:
        w=csv.writer(out)
        w.writerow(['Scenario','Slot','Ramp ms','Requested','Reason','First request ms','Trip ms','Mock final stop calls'])
        for mode,count in [('coherent without confirmation',0),('held early',0),('wrong confirmation',0),
                            ('genuine + confirmation',48),('coherent + false confirmation',48)]:
            hits=0
            for s in range(6):
                for n in (1,2,3,4,8,16,32,64,128,256):
                    row=trial(mode,s,n)
                    hits+=row[0]
                    w.writerow([mode,s,n,*row])
            print(mode,hits,'/ 60',flush=True)
            assert hits==count
