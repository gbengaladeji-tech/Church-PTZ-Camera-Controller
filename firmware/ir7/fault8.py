"""Replays real engine with simulated streams. A request is not head motion."""
import sys,csv
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D/'src/tests'),str(D/'src/firmware')]
from test_ir8 import Fixture,C,B
import dual_lab
def drive(case,slot,n):
    x=Fixture();x.setUp()
    try:
        x.engage(slot);j=slot//2
        for i in range(1,n+81):
            a,b,c=map(list,(C,B,C));d=round(min(1,i/n)*4000)*(-1 if slot%2==0 else 1)
            a[j]+=d;b[j]-=d
            params={}
            if case=='A only':b=list(B)
            if case=='B only':a=list(C)
            if case in ('real travel','all track fault','C stuck away'):c[j]+=d
            if case=='C stuck away':a=list(C);b=list(B)
            if case=='common offset':b[j]=B[j]+d
            if case=='reference gain':
                a=[round(z*(1+d/32768)) for z in C]
                b=[round(z*(1+d/32768)) for z in B]
            if case=='A open rail':a[j]=65535
            if case=='ground short':a[j]=0;b[j]=0
            if case=='supervisor supply':params['power']=False
            if case=='link gone':params['link']=False
            if case=='inhibit':params['inhibit']=False
            if case=='C cable':c=None
            x.step(tuple(a),tuple(b),x.keys,c=c,**params)
            if x.e.fault:break
        assert not any(p.sent for p in x.r.hw.ports[1:])
        return int(bool(x.r.p.sent)),x.e.trigger or 'continued',i
    finally:x.tearDown()
if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    with (D/'Evidence8.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['Case','Direction slot','Ramp ms','Request','Reason','Samples after consent'])
        for case in ['IR71 correlated','AB drift','all track fault','real travel','A only','B only','C stuck away','common offset','reference gain','A open rail','ground short','supervisor supply','link gone','inhibit','C cable']:
            total=0
            for slot in range(6):
                for n in (1,2,3,4,8,16,32,64,128,256):
                    if case=='IR71 correlated':r=dual_lab.run('correlated',slot,n)[4:]+['']
                    else:r=drive(case,slot,n)
                    total+=r[0];w.writerow([case,slot,n,*r])
            print(case,total,'/ 60',flush=True)
            assert total==(48 if case in ('IR71 correlated','all track fault','real travel') else 0)
