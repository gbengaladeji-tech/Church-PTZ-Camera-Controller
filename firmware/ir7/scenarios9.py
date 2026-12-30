"""Offline replay of the 60 identified rows, not an estimate of field rates."""
from pathlib import Path
import sys,csv,itertools
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'src/firmware'))
from interlock9 import Supervisor,actual
OFF=(False,False)
ON=(True,True)
def prepared():
    s=Supervisor()
    for i,(g,r,t) in enumerate([(0,0,0),(0,1,0),(0,0,0),(1,0,0),(1,0,1),(1,0,0)]):
        assert s.sample(i,65530+i,2,0,0,(bool(g),)*2,ON,OFF,bool(r),bool(t))==OFF and not s.fault
    assert s.phase=='READY'
    return s
def demand(s,q,x,**kw):
    arg=dict(now=6,seq=0,target=2,request=q,travel=x,grip=ON,stop=ON,closed=OFF)
    arg.update(kw)
    return s.sample(**arg)
def main():
    if not __debug__:raise RuntimeError('requires assertions')
    src=[v for v in csv.DictReader((D/'Confirmation81.csv').open()) if v['Scenario']=='coherent + false confirmation']
    assert len(src)==len({(v['Slot'],v['Ramp ms']) for v in src})==60
    results=[]
    for case in ['stationary witness','grip absent','common cause incl. witness','intentional identical input']:
        total=0
        for row in src:
            s=prepared()
            q=int(row['Requested'])*(1+int(row['Slot']))
            x=0 if case=='stationary witness' else q
            out=demand(s,q,x,grip=OFF if case=='grip absent' else ON)
            allowed=int(actual(out,OFF))
            results.append([case,row['Slot'],row['Ramp ms'],int(q!=0),x,allowed,s.fault or s.phase])
            total+=allowed
        print(case,total,'/60 series permissions')
        assert total==(48 if case.startswith(('common','intentional')) else 0)
    with (D/'Results9.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['Case','Slot','Ramp ms','Upstream request','Travel channel','Series permission','State']);w.writerows(results)
    rows=[]
    for q in range(1,7):
        for change in [dict(stop=(False,True)),dict(stop=(True,False)),dict(grip=OFF),dict(grip=(True,False)),dict(healthy=False),dict(travel=0),dict(target=3),dict(seq=0),dict(seq=2),dict(now=6),dict(now=10),dict(closed=(False,True)),dict(closed=(True,False)),dict(start=True),dict(reset=True),dict(request=0),{},dict(timeout=True)]:
            for weld in itertools.product([False,True],repeat=2):
                s=prepared()
                assert demand(s,q,q)==ON
                p=dict(now=7,seq=1,request=q,travel=q,target=2,grip=ON,stop=ON,closed=ON)
                p.update(change)
                if not change:
                    for i in range(1,80):
                        p.update(now=i+6,seq=i)
                        assert s.sample(**p)==ON
                    out=s.poll(86)
                elif 'timeout' in p:out=s.poll(10)
                else:out=s.sample(**p)
                assert out==OFF and s.fault and actual(out,weld)==all(weld)
                assert s.sample(100,0,2,0,0,OFF,ON,OFF)==OFF and s.phase=='LOCK'
                rows.append([q,str(change) or 'burst',*weld,s.fault,actual(out,weld)])
    with (D/'Trips9.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['Direction','Injection (empty = burst)','Weld A','Weld B','Latch','Still conducting']);w.writerows(rows)
    print(len(rows),'trip cases;',sum(r[-1] for r in rows),'both-weld paths remain conducting')
if __name__=='__main__':main()
