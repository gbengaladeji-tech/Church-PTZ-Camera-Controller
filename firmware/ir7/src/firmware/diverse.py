"""IR8 host hypothesis. The board has no independent travel or supervisor input.
No frame synthesis on target. No software event is evidence of a stopped head.
"""
from witness import WitnessEngine
from core import scale_axes

class DiverseEngine(WitnessEngine):
    limit=192  # synthetic normalized shaft counts, not a device tolerance
    def __init__(self,*args,**kw):
        super().__init__(*args,**kw)
        self.shaft=None
        self.seq_c=None
        self.last_c=None
    def travel(self,sequence,at,position,power_good,stop_clear,link_good):
        if self.fault:return
        if self.shaft is not None:return self.trip('TRAVEL OVERWRITE')
        if power_good is not True or stop_clear is not True or link_good is not True:
            return self.trip('SUPERVISOR TRIP')
        if (type(sequence)!=int or not 0<=sequence<=65535 or
            type(at)!=int or at<0 or type(position) not in (list,tuple)
            or len(position)!=3 or any(type(x)!=int or not 5243<=x<=57670 for x in position)):
            return self.trip('TRAVEL DATA')
        if self.seq_c is not None and (sequence!=(self.seq_c+1)%65536 or not 0<at-self.last_c<=3):
            return self.trip('TRAVEL SEQUENCE')
        self.shaft=(sequence,at,tuple(position))
    def work(self,t,word,raw):
        if self.permit and not self.fault:
            x=self.shaft
            self.shaft=None
            if not x or type(t)!=int or not 0<=t-x[1]<=3:
                return self.trip('TRAVEL MISSING/LATE')
            if self.pending_b is None or abs(self.pending_b[1]-x[1])>1:
                return self.trip('TRAVEL SKEW')
            c=x[2]
            if (type(raw) not in (tuple,list) or len(raw)!=3 or
                any(type(z)!=int or not 5243<=z<=57670 for z in raw)):
                return self.trip('PRIMARY INVALID')
            a=scale_axes(tuple(z/65535 for z in raw),self.session.cal)
            d=scale_axes(tuple(z/65535 for z in c),self.session.cal)
            for i in range(3):
                if (abs(c[i]-raw[i])>self.limit or abs(c[i]+self.pending_b[2][i]-65535)>self.limit
                    or (a[i]==0)!=(d[i]==0) or a[i]*d[i]<0):
                    return self.trip('TRAVEL DISAGREEMENT')
            self.seq_c,self.last_c=x[:2]
        return super().work(t,word,raw)
