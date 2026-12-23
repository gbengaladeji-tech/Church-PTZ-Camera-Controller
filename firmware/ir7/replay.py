"""Repeated independent emulator starts. Fast virtual clock. No hardware ports."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path[:0]=[str(root/'src/tests'),str(root/'src/firmware')]
from test_service import calibrated,rig_create
from test_target import IDLE,ACK,DONE,Panel
from engine4 import IntentEngine,HOLD,DIRECTIONS
import profile5
def one(port,axis,sgn,fail):
    r=rig_create()
    x=calibrated()
    r.e=IntentEngine(r.hw,profile5.activate(x),Panel(r.screen),True)
    r.grant()
    r.runfor(16,IDLE^(1<<port))
    r.runfor(590)
    assert r.e.session.operator.selected=='CAM'+str(port+1)
    n=[0]
    def final(a):
        n[0]+=1
        return True
    p=r.hw.ports[port];p.final_stop=final
    for j in range(450):
        link=r.e.links['CAM'+str(port+1)]
        if link.replies.pending is not None and (not fail or not link.live_axes):p.rx=ACK+DONE
        raw=[32000]*3;raw[axis]+=min(16000,max(0,j-210)*800)*sgn
        r.runfor(1,IDLE^HOLD^(DIRECTIONS[axis*2+int(sgn>0)] if j>=160 else 0),tuple(raw))
        if not r.hw.power:break
    assert any((v[2:4]==bytes([6,1]) and (v[6]!=3 or v[7]!=3)) or (v[2:4]==bytes([4,7]) and v[4]) for v in p.sent),(port,axis,sgn,r.e.fault)
    if not fail:
        assert r.hw.power
        r.runfor(1,IDLE,tuple(raw))
    assert not r.hw.power and r.e.fault and n==[1], (port,r.e.fault,n)
    assert not any(v.sent for k,v in enumerate(r.hw.ports) if k!=port)
    count=len(p.sent);r.runfor(50);assert len(p.sent)==count
if __name__=='__main__':
    if not __debug__:raise RuntimeError('requires assertions')
    for channel in range(4):
        for axis in range(3):
            for sign in (-1,1):
                for missing in (False,True):one(channel,axis,sign,missing)
        print('CAM',channel+1,'12 simulated sessions, routed PTZ, consent release and lost reply checked')
