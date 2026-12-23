"""Compare a single stationary input fault applied at different rates to an emulator.
No GPIO or serial device is opened. Keep assertions on."""
import sys,csv
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D/'src/firmware'),str(D/'src/tests')]
import test_screened as ref
from engine4 import IntentEngine,ScreenedEngine
from test_screened import Screen
def run(span,delta,axis):
 s=Screen('test_slow_drift_residual');s.setUp()
 try:
  r=s.r;first=None;peak=0
  for j in range(1,span+81):
   v=s.scan(32323+round(delta*min(1,j/span)),axis)
   if v and first is None:first=j
   peak=max(peak,abs(v))
   if not r.hw.power:break
  return span,delta,('pan','tilt','zoom')[axis],first if first is not None else '-',peak,len(r.p.sent),r.e.fault or 'consent still held',any(p.sent for p in r.hw.ports[1:])
 finally:s.tearDown()
if __name__=='__main__':
 if not __debug__:raise RuntimeError('assertions required')
 def trials(cls):
  ref.ScreenedEngine=cls
  return [run(n,d,a) for a in range(3) for d in [-4071,4002] for n in (1,2,3,4,8,16,32,64,128,256)]
 baseline=trials(ScreenedEngine)
 rows=trials(IntentEngine)
 assert sum(r[4]>0 for r in baseline)==48
 assert not any(r[4] or r[5] or r[-1] or r[6]=='consent still held' for r in rows)
 assert not any(r[-1] for r in rows)
 assert all(r[4]==0 and r[6]=='ADC STEP LOCK' for r in rows if r[0]<3)
 with (D/'Drift_lab.csv').open('w') as f:
  w=csv.writer(f);w.writerow(['Version','Ramp ms at 1 ms virtual scan','Raw delta','Axis','First demand ms','Peak magnitude','Frames on selected channel incl stop','End state','Other channel transmitted']);w.writerows([["IR6"]+list(r) for r in baseline]+[["IR7"]+list(r) for r in rows])
 print("IR6 nonzero",sum(r[4]>0 for r in baseline))
 print(len(rows),'simulations.',sum(r[4]>0 for r in rows),'with nonzero demand.',sum(r[6]=='ADC STEP LOCK' for r in rows),'step locks.')
