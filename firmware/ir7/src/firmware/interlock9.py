"""Independent supervisor *specification* for a separate processor / clock.
Never deployed on the W55. No I/O. All limits are illustrative test numbers.
A sticky trip deliberately has no clear method. After investigation and
isolated reset a new instance still requires the complete start sequence.
"""
class Supervisor:
    def __init__(self):
        self.observed=-1
        self.phase='RELEASE'
        self.fault=''
        self.last=self.seq=self.started=self.target=self.direction=None
        self.outputs=(False,False)
    def trip(self,why):
        if not self.fault: self.fault=why
        self.phase='LOCK'
        self.outputs=(False,False)
        return self.outputs
    def poll(self,now):
        # Independent local timer check even with no inbound messages
        if type(now)!=int or now<0 or now<self.observed or (self.last is not None and not 0<=now-self.last<=3):
            return self.trip('CLOCK OR LINK')
        self.observed=now
        if self.started is not None and now-self.started>=80:
            return self.trip('BURST')
        return self.outputs
    def sample(self,now,seq,target,request,travel,grip,stop,closed,reset=False,start=False,still=True,healthy=True):
        self.poll(now)
        if self.fault:return self.outputs
        if (any(type(x)!=int or not 0<=x<=m for x,m in
             ((seq,65535),(target,4),(request,6),(travel,6))) or target==0 or
             any(type(x)!=bool for x in (reset,start,still,healthy)) or
             any(type(pair)!=tuple or len(pair)!=2 or any(type(b)!=bool for b in pair)
                 for pair in (grip,stop,closed))):
            return self.trip('DATA')
        if self.last is not None and (now<=self.last or seq!=(self.seq+1)%65536):
            return self.trip('REPLAY')
        self.last,self.seq=now,seq
        if not healthy or stop!=(True,True):return self.trip('STOP OR HEALTH')
        if grip[0]!=grip[1]:return self.trip('GRIP DISAGREES')
        if closed!=self.outputs:return self.trip('ELEMENT FEEDBACK')
        if self.target is not None and self.target!=target:return self.trip('TARGET')
        self.target=target
        if self.phase=='RUN':
            if reset or start or not grip[0] or request!=self.direction or travel!=self.direction:
                return self.trip('RUN DISAGREEMENT')
            return self.outputs
        if not still:return self.trip('UNCOMMANDED TRAVEL')
        if self.phase=='READY':
            if reset or start or not grip[0]:return self.trip('RELEASE')
            if request!=travel:return self.trip('PHYSICAL DISAGREEMENT')
            if request:
                self.phase='RUN'
                self.started=now
                self.direction=request
                self.outputs=(True,True)
            return self.outputs
        if request or travel:return self.trip('NOT NEUTRAL')
        expected={'RELEASE':((False,False,False),'RESET'),
                  'RESET':((False,True,False),'RESET_UP'),
                  'RESET_UP':((False,False,False),'GRIP'),
                  'GRIP':((True,False,False),'START'),
                  'START':((True,False,True),'START_UP'),
                  'START_UP':((True,False,False),'READY')}
        event=(grip[0],reset,start)
        wanted,nxt=expected[self.phase]
        if event==wanted:self.phase=nxt
        elif not hasattr(self,'prev') or event!=self.prev:
            return self.trip('SEQUENCE')
        self.prev=event
        return self.outputs

def actual(outputs,welded):
    # Ideal series elements. No implication of load stopping or braking.
    # Reject incomplete or ambiguous evidence rather than allowing zip()
    # truncation (including all([]) == True) to produce a verdict.
    for pair in (outputs,welded):
        if type(pair)!=tuple or len(pair)!=2 or any(type(v)!=bool for v in pair):
            raise ValueError('two explicit boolean element states required')
    return all(out or weld for out,weld in zip(outputs,welded))

