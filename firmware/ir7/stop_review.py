"""Offline instrument export checker. No I/O to hardware. Units and limits
are per independent reviewer. No assumed safe defaults or aggregate safety pass.
Positions must be unwrapped. Incremental travel columns are independent,
non-resetting totalizers, not positions, so a reversal cannot cancel travel.
"""
import csv,math,sys,json
axes=('pan','tilt','zoom')
fields=['ms','trip','inhibit_a','inhibit_b','motion','new_command','sensor_ok']+[a+'_total' for a in axes]
def fail(x,msg):
    if x:raise ValueError(msg)
def number(s):
    fail(isinstance(s,bool),'boolean number')
    x=float(s)
    fail(not math.isfinite(x) or x<0,'finite nonnegative values required')
    return x
def review(stream,limits):
    required=['deadline_ms','inhibit_ms','max_gap_ms','pre_ms','observe_ms','time_error_ms']
    for a in axes:required += [a+'_max',a+'_error']
    fail(set(limits)!=set(required),'limit fields')
    v={k:number(limits[k]) for k in required}
    fail(not all(v.values()),'positive signed limits and uncertainty required')
    gap=v['max_gap_ms'];err=2*v['time_error_ms']
    fail(not err<gap<v['inhibit_ms']<=v['deadline_ms'] or min(v['pre_ms'],v['observe_ms'])<=gap,'limits')
    for a in axes:fail(2*v[a+'_error']>=v[a+'_max'],'travel uncertainty')
    r=csv.reader(stream);fail(next(r,None)!=fields,'header')
    prev=t0=trip=still=inhibited=base=last=None
    latched=[False,False];history=None
    for row in r:
        fail(len(row)!=len(fields),'column count')
        t=number(row[0])
        fail(any(i not in ('0','1') for i in row[1:7]),'unknown logic')
        fault,a,b,moving,new,ok=map(int,row[1:7]);tot=list(map(number,row[7:]))
        fail(not ok,'sensor fault')
        if prev is not None:
            fail(not 0<t-prev<=gap-err,'sample gap or clock')
            fail(any(y<x for x,y in zip(last,tot)),'travel reset')
        if not fault:
            fail(trip is not None or a or b or not moving,'precondition or trip reset')
            if t0 is None:t0=t;history=tot
        else:
            fail(prev is None,'no baseline')
            if trip is None:
                fail(prev-t0-err<v['pre_ms'] or not any(x>y for x,y in zip(last,history)),'baseline')
                trip=prev;base=last
            fail(new,'command while tripped')
            for i,state in enumerate((a,b)):
                fail(latched[i] and not state,'inhibit dropped')
                latched[i]=bool(state)
            age=t-trip+err
            if a and b and inhibited is None:inhibited=age
            fail((inhibited or age)>v['inhibit_ms'],'late independent inhibit')
            if still is not None:fail(moving or last!=tot,'motion resumed')
            if not moving and still is None:still=t
            if still is not None and inhibited is not None:fail(max(still-trip+err,inhibited)>v['deadline_ms'],'late stop')
            else:fail(age>=v['deadline_ms'],'uncontained')
            travel={z:tot[i]-base[i]+2*v[z+'_error'] for i,z in enumerate(axes)}
            fail(any(travel[z]>v[z+'_max'] for z in axes),'excess travel')
        prev=t;last=tot
    fail(still is None or inhibited is None or prev-max(still,trip+inhibited)-err<v['observe_ms'],'short trace')
    return dict(inhibit_upper_ms=inhibited,stop_upper_ms=max(still-trip+err,inhibited),travel_upper=travel,
                disposition='Sampled limits only. Independence, coverage and physical release require separate review.')
if __name__=='__main__':
    if len(sys.argv)!=3:sys.exit('stop_review.py TRACE.csv SIGNED_LIMITS.json')
    with open(sys.argv[1]) as f,open(sys.argv[2]) as g:print(review(f,json.load(g)))
