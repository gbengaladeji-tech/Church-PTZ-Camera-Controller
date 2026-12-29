"""Host experiment only. No pin mapping or connection to an actual head.
The fixture assumes an independently sensed, direction-specific operator
confirmation AFTER stick departure. Never derive this signal from ADC values.
"""
from diverse import DiverseEngine
from engine4 import DIRECTIONS

class ConfirmedEngine(DiverseEngine):
    # Placeholder host windows in ms. No physical acceptance values.
    minimum, maximum, burst = 40, 450, 180

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.sample=None
        self.history=None
        self.away=None
        self.run_at=None
        self.token=0
        self.selected_at_start=None
        # Host only. The real sensor evidence is checked before this command
        # limiter. Continue polling all links, scan timing and encoder phase.
        self.dispatch=self.router.cycle
        self.router.cycle=self.limited_cycle

    def confirm(self,seq,ms,token,healthy=True):
        # 0 is released. 1..6 correspond to the six signed directions.
        if self.fault:return
        if self.sample is not None:return self.trip('CONFIRM OVERWRITE')
        if (healthy is not True or type(seq)!=int or not 0<=seq<65536 or
            type(ms)!=int or ms<0 or type(token)!=int or not 0<=token<=6):
            return self.trip('CONFIRM DATA')
        if self.history:
            s,t=self.history
            if seq!=(s+1)%65536 or not 0<ms-t<=3:return self.trip('CONFIRM SEQUENCE')
        self.sample=(seq,ms,token)

    def work(self,t,word,raw):
        if self.permit and not self.fault:
            frame,self.sample=self.sample,None
            if frame is None or type(t)!=int or frame[1]!=t:
                return self.trip('CONFIRM AGE')
            self.history=frame[:2]
            self.token=frame[2]
            if self.token and self.away is None:return self.trip('CONFIRM EARLY')
            if self.run_at is not None and (not self.token or t-self.run_at>=self.burst):
                return self.trip('CONFIRM RELEASE' if not self.token else 'BURST END')
        return super().work(t,word,raw)

    def hold_scan(self,t,word,v):
        clean=super().hold_scan(t,word,v)
        if self.fault:return clean
        if not any(v):
            if self.away is not None:return self.trip('RETURN LOCK')
            return clean
        cam=self.session.operator.selected
        if self.away is None:
            self.away=t
            self.selected_at_start=cam
        if not cam or cam!=self.selected_at_start:return self.trip('TARGET CHANGE')
        if self.token and self.token!=DIRECTIONS.index(self.direction)+1:
            return self.trip('CONFIRM SIGN')
        if self.run_at is None:
            age=t-self.away
            if age>=self.maximum:return self.trip('CONFIRM EXPIRED')
            if self.token:
                if age<self.minimum:return self.trip('CONFIRM EARLY')
                self.run_at=t
        return clean

    def limited_cycle(self,word,axes,t):
        if self.away is None or self.run_at is not None:
            return self.dispatch(word,axes,t)
        # Do not build up a queue during the decision window.
        if (not self.hw.idle() or any(self.router.pending.values()) or
            any(l.live_axes or l.replies.pending is not None for l in self.links.values())):
            return self.trip('NOT QUIET')
        # Zero speed demand only. Do not feed these values to the witnesses.
        stopped=tuple(row[1] for row in self.session.cal)
        return self.dispatch(word,stopped,t)
