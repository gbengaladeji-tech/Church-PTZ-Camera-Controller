"""Offline DVIP stream checker for short VISCA command responses only.
No sockets, addresses or command sender. Not part of a live transport.
A clean response never attests to mechanical stopping.
"""
class ResponseStream:
    def __init__(self,unit,timeout=200):
        if type(unit)!=int or not 1<=unit<=7 or type(timeout)!=int or not 1<=timeout<=500:
            raise ValueError('configuration')
        self.source=(8+unit)<<4
        self.timeout=timeout
        self.deadline=None
        self.last=-1
        self.buf=bytearray()
        self.fault=None
        self.channel=None
        self.completed=False
    def fail(self,reason):
        self.fault=self.fault or reason
        self.completed=False
        self.buf.clear()
        raise ValueError(self.fault)
    def feed(self,t,data,link=True):
        # One transaction per instance. Start the timer at the simulated
        # request with feed(t0,b''). Partial reads never renew the deadline.
        if self.fault:self.fail(self.fault)
        if link is not True:self.fail('link')
        if type(t)!=int or t<self.last or t<0:self.fail('time')
        self.last=t
        if self.deadline is None:self.deadline=t+self.timeout
        if self.completed or t>=self.deadline:self.fail('closed or late')
        if not isinstance(data,(bytes,bytearray)) or len(data)>12:self.fail('chunk')
        self.buf.extend(data)
        while len(self.buf)>=2:
            length=256*self.buf[0]+self.buf[1]
            if length not in (5,6):self.fail('length')
            if len(self.buf)<length:break
            frame=self.buf[:length]
            del self.buf[:length]
            if frame[2]!=self.source or frame[-1]!=255:self.fail('envelope')
            family,sock=divmod(frame[3],16)
            if family==6 and length==6:self.fail('camera error '+str(frame[4]))
            if length!=5 or sock not in (1,2):self.fail('format')
            if family==4 and self.channel is None:
                self.channel=sock
            elif family==5 and sock==self.channel and not self.buf:
                self.completed=True
            else:self.fail('order or socket')
        return self.completed
