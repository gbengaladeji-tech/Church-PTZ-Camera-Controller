"""Synthetic independent clock and hardware gate logic. No connection to any device.
Outputs represent permission at a modeled gate only. A running head can coast or latch.
"""
import csv
from pathlib import Path
class External:
    def __init__(self):
        self.trip=True;self.reset_seen=False;self.allow=False;self.last=None;self.count=None
    def drop(self):
        self.trip=True;self.allow=False;self.reset_seen=False
    def cycle(self,t,frame,clear=True,neutral=False,reset=False,start=False,held=False):
        if not clear or self.last is not None and (t-self.last<0 or t-self.last>=15):
            self.drop();self.last=self.count=None;return
        if frame is not None:
            if self.last is not None and (t-self.last<2 or frame!=(self.count+1)%65536):
                self.drop();self.last=self.count=None;return
            self.count=frame;self.last=t
        if self.last is None:return
        if reset and neutral and not start and not held and frame is not None:
            self.trip=False;self.reset_seen=True;self.allow=False
        elif not self.trip and self.reset_seen and start and neutral and held and not reset and frame is not None:
            self.allow=True;self.reset_seen=False
        elif self.allow and not held:self.drop()
def run():
    for phase in range(5):
        for kind in ['freeze','replayed count','loss of link','early strobes','opened contact','rail loss','stuck command with healthy pulses','one gate welded','two gates welded']:
            obj=External();first=None;last_good=None
            for t in range(120):
                f=t//5 if not t%5 else None
                age=t-40-phase
                clear=True
                if age>=0:
                    if kind in ('freeze','one gate welded','two gates welded'):f=None
                    elif kind=='replayed count' and f!=None:f=obj.count
                    elif kind=='early strobes' and age==1:f=65000
                    elif kind in ('loss of link','opened contact','rail loss'):clear=False
                if age<0 and f!=None:last_good=t
                obj.cycle(t,f,clear,t<=10,t==0,t==10,t>=10)
                if t==35:assert obj.allow
                wire=(obj.allow or kind in ('one gate welded','two gates welded')) and (obj.allow or kind=='two gates welded')
                if age>=0 and not wire and first==None:first=age
            blind=kind in ('two gates welded','stuck command with healthy pulses')
            assert (first is None)==blind
            if not blind:assert first<=15
            yield kind,phase,first if not blind else 'not inhibited','blind' if blind else 'simulated gate only'
    # Simulated 24 h count wrap and liveness under a separate clock. Expired lease,
    # restored signals and reset without a fresh start must not resurrect permission.
    e=External()
    for i in range(17280001):
        e.cycle(i*5,i%65536,True,i<2,i==0,i==1,i>0)
        assert e.allow==(i>0)
    t=i*5+15;e.cycle(t,None);assert not e.allow
    for j in range(5000):
        e.cycle(t+5*(j+1),j,True,True,j==100,False,j<75)
        assert not e.allow
if __name__=='__main__':
    if not __debug__:raise SystemExit('assertions required')
    rows=list(run());assert len(rows)==45
    with (Path(__file__).parent/'Lease8.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['Hypothesis','Phase ms','To model inhibit ms','Disposition']);w.writerows(rows)
    print('Passed assertions for 45 synthetic cases with',sum(r[3]=='blind' for r in rows),'blind outcomes. 24h modeled heartbeat, 5000 recovery frames. No physical stop data.')
