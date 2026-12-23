"""Compare A-only, B-only and correlated input faults on host test doubles."""
import sys,csv
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D/'src/tests'),str(D/'src/firmware')]
from test_ir71 import Guard,C,B
from test_ir7 import Intent
from test_target import ACK,DONE
from engine4 import DIRECTIONS,HOLD
from test_target import IDLE
def run(kind,slot,span):
 old=kind=='IR7 A only'
 x=Intent() if old else Guard()
 x.setUp()
 try:
  if old:
   x.r.runfor(160,IDLE^HOLD,C);keys=IDLE^HOLD^DIRECTIONS[slot]
   x.r.runfor(45,keys,C)
  else:x.engage(slot)
  assert x.e.ready and x.e.enabled and not x.r.p.sent
  for i in range(1,span+81):
   d=round(4000*min(1,i/span))*(-1 if slot%2==0 else 1)
   a=list(C);b=list(B);ax=slot//2
   if kind!='B only':a[ax]+=d
   if kind in ('B only','correlated'):b[ax]-=d
   if old:
    if x.e.links['CAM1'].replies.pending is not None:x.r.p.rx=ACK+DONE
    x.r.runfor(1,keys,tuple(a))
   else:x.step(tuple(a),tuple(b),x.keys)
   if x.e.fault:break
  assert not any(p.sent for p in x.r.hw.ports[1:])
  return [kind,'PTZ'[ax],'-' if slot%2==0 else '+',span,int(bool(x.r.p.sent)),x.e.trigger or 'ongoing simulated input']
 finally:x.tearDown()
if __name__=='__main__':
 if not __debug__:raise RuntimeError('enable assertions')
 with (D/'Dual_results.csv').open('w') as f:
  w=csv.writer(f);w.writerow(['Synthetic profile','Axis','Sign','Ramp ms','Any wire request in double','First fault'])
  for kind in ['IR7 A only','A only','B only','correlated']:
   rows=[run(kind,slot,n) for slot in range(6) for n in (1,2,3,4,8,16,32,64,128,256)]
   w.writerows(rows);print(kind,len(rows),sum(r[4] for r in rows),flush=True)
   if kind in ('A only','B only'):assert all(r[4]==0 and r[5]=='AXIS DISAGREEMENT' for r in rows)
   else:assert any(r[4] for r in rows)
