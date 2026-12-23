"""IR7.1 experiment. A second, oppositely sloped instrument is REQUIRED for
an enabled simulation. The real board has no such path. Never synthesize this
reading from the stick in hardware. This is not a safety-rated function.
"""
from engine4 import IntentEngine
from core import scale_axes

class WitnessEngine(IntentEngine):
    # Trial agreement in raw 16-bit ADC counts after independent calibration.
    # The test fixture normalizes B into the complementary range of A.
    tolerance=384
    freshness=3
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.pending_b=None
        self.prev_seq=None
        self.prev_ms=None
    def observe(self,seq,stamp,b,inhibit_clear):
        if self.fault:return
        if self.pending_b is not None:return self.trip('WITNESS OVERWRITE')
        if (type(seq)!=int or not 0<=seq<=65535 or type(stamp)!=int or stamp<0
            or type(b) not in (tuple,list) or len(b)!=3
            or any(type(x)!=int or not 0<=x<=65535 for x in b)):
            return self.trip('WITNESS MALFORMED')
        if inhibit_clear is not True:return self.trip('EXTERNAL TRIP')
        if self.prev_seq is not None and (seq!=(self.prev_seq+1)%65536
            or not 0<stamp-self.prev_ms<=self.freshness):
            return self.trip('WITNESS SEQUENCE')
        self.pending_b=(seq,stamp,tuple(b))
    def work(self,t,word,raw):
        if self.permit and not self.fault:
            frame=self.pending_b
            self.pending_b=None
            if frame is None:return self.trip('NO WITNESS')
            seq,stamp,b=frame
            if type(t)!=int or not 0<=t-stamp<=self.freshness:
                return self.trip('WITNESS TIME')
            if (type(raw) not in (list,tuple) or len(raw)!=3 or
                any(type(x)!=int or not 5243<=x<=57670 for x in raw)):
                return self.trip('PRIMARY RANGE')
            for i in range(3):
                mirror=65535-b[i]
                if not 5243<=mirror<=57670 or abs(raw[i]-mirror)>self.tolerance:
                    return self.trip('AXIS DISAGREEMENT')
            # Both channels must also agree on crossing neutral and on sign.
            other=scale_axes(tuple((65535-y)/65535 for y in b),self.session.cal)
            main=scale_axes(tuple(x/65535 for x in raw),self.session.cal)
            for x,y in zip(main,other):
                if (x==0)!=(y==0) or x*y<0:return self.trip('NEUTRAL DISAGREEMENT')
            self.prev_seq,self.prev_ms=seq,stamp
        return super().work(t,word,raw)
