"""HAL-independent, one boot / one arming attempt. Any running fault latches."""
from core import CAMERAS,KEY_MASK,scale_axes
from guard import Session,CHAIN_HIGH_MASK
from pins import INPUT
from camera_link import CameraLink,SerialWire
from routed_control import RoutedControl
from visca_preview import DATAVIDEO
from settings4 import cal
SLOW=1<<INPUT.index('SLOW')
def pack(data):
    # 3 x (start, eight LSB-first data, stop) per FIFO word. Idle high tail.
    if not 1<=len(data)<=12:raise ValueError('packet length')
    out=[]
    for i in range(0,len(data),3):
        n=0
        for j in range(3):
            n|=((data[i+j]<<1|512) if i+j<len(data) else 1023)<<(10*j)
        out.append(n)
    return out
class Inputs4(Session):
    # No unqualified LANC command or persistent preset store goes to a head.
    def step(self,*args,**kw):
        out=[]
        for cam,cmd in super().step(*args,**kw):
            op=cmd[0] if isinstance(cmd,tuple) else cmd
            if op in ('FOCUS','IRIS'):
                self.ui.count[int(op=='IRIS')]+=cmd[1]
            elif op in ('AUTO_FOCUS','AUTO_IRIS'):
                self.ui.local=op+' LOCK'
            elif op in ('PRESET_STORE','PRESET_RECALL'):
                import core
                self.ui.local=('%s %d LOCK'%('SAVE' if op=='PRESET_STORE' else 'CALL',core.SLOTS[cmd[1]-1]))
            else:out.append((cam,cmd))
        return out

class Engine:
    hold_scan=None
    def __init__(self,hw,cfg,panel,permit=False):
        self.hw=hw
        self.hw.off()
        self.enabled=False
        self.permit=permit is True and hw.reset==0
        self.panel=panel
        self.session=Inputs4(cal(cfg),poll_limit_ms=20)
        self.session.ui=self
        self.quiet=max(1000,cfg[4]*2)
        self.links={k:CameraLink(DATAVIDEO,a,SerialWire(s),self.off,cfg[4])
                    for k,a,s in zip(CAMERAS,cfg[3],hw.ports)}
        if len(self.links)!=4:raise ValueError('missing ports')
        self.router=RoutedControl(self.session,self.links,self.off,max_queue_ms=cfg[4])
        self.last=None
        self.fault=None
        self.since=None
        self.release=None
        self.held=None
        self.clean=None
        self.rx='NO REPLY YET'
        self.completed={}
        self.cfg=cfg
        self.count=[0,0]
        self.local='-'
        self.view=0
        self.raw=(0,0,0)
        self.vec=(0,0,0)
        self.reset=hw.reset
        self.ack_hint='WAIT FOR QUIET'
    def off(self):
        self.hw.off()
        self.enabled=False
    def trip(self,why):
        self.off()
        if not self.fault:
            self.fault=why
            self.router.trip(why)
            self.hw.cancel()
        return []
    def last_stop(self, link):
        # One terminal attempt only, on an already enabled isolated emulator.
        # No completion can be associated with the original transaction now.
        reason='STOP UNVERIFIED'
        try:
            if (self.enabled and self.permit and self.hw.sense() and
                    not self.fault and not link.fault and link.live_axes):
                if link.transport.stream.final_stop(link.address):
                    reason='STOP SENT / LOCK'
        except (OSError,RuntimeError,ValueError,AttributeError):
            pass
        finally:
            self.trip(reason)
        return []
    def rows(self):
        s=self.session;o=s.operator
        state=self.fault or ('TX INHIBITED' if not self.permit else
                 (self.ack_hint if not self.enabled else ('ARMED' if o.armed else 'SELECT / CENTER')))
        if self.hold_scan and self.enabled and o.armed and not self.fault:
            state='C10 HELD' if self.ready else 'CENTER THEN HOLD C10'
        link='NO REPLY YET'
        if o.selected:
            ts=self.completed.get(o.selected)
            if self.fault or not self.enabled:link='LOCK'
            elif self.links[o.selected].replies.pending is not None:link='WAIT'
            elif ts is not None:link='STALE' if self.last-ts>=1000 else 'REPLY <1s'
            link=o.selected+' '+link
        return (('OP7.0 '+state, '%s   %s'%(o.selected or '--',o.speed),
                 'PTZ %d %d %d'%o.last_vector,'LINK '+link,
                 'PRESET '+self.local,'FOC %d IRIS %d LOCAL'%tuple(self.count)),
                ('CAL / %d / %dms'%(self.cfg[2],self.cfg[4]),'RAW P %d'%self.raw[0],'RAW T %d'%self.raw[1],
                 'RAW Z %d'%self.raw[2],'AXIS %d %d %d'%self.vec,state),
                ('DIAGNOSTICS / P5','BOOT '+str(self.reset),'GP15 CMD %d'%self.enabled,
                 self.fault or s.fault or 'SCAN OK','ADDR '+str(self.cfg[3]),'MENU ROTATE / 3 PAGES'))
    def tick(self,t,word,raw):
        try:return self.work(t,word,raw)
        except (OSError,RuntimeError,ValueError,TypeError,OverflowError) as ex:
            return self.trip('IO '+str(ex)[:19])
    def work(self,t,word,raw):
        if self.fault:
            self.off()
            self.panel.cycle(t,self.rows())
            return []
        if self.hw.sense()!=self.enabled:return self.trip('GP15 MISMATCH')
        if self.last is not None and not 0<=t-self.last<=20:return self.trip('LOOP LATE')
        self.last=t
        if type(word)!=int or not 0<=word<1<<47 or word&CHAIN_HIGH_MASK!=CHAIN_HIGH_MASK:
            return self.trip('CHAIN FAULT')
        if len(raw)!=3 or any(type(x)!=int or not 0<=x<=65535 for x in raw):
            return self.trip('ADC INVALID')
        self.raw=raw
        a=tuple(v/65535 for v in raw)
        v=scale_axes(a,self.session.cal)
        self.vec=tuple(int(100*x) for x in v)
        if self.enabled and self.hold_scan:
            word=self.hold_scan(t,word,v)
            if self.fault:return []
        keys=~word&KEY_MASK
        if keys:
            if self.held is None:self.held=t
            if t-self.held>3000:return self.trip('STUCK BUTTON')
        else:self.held=None
        # Refresh only at bounded intervals. Do not let a late reply clear a trip.
        ok=self.panel.cycle(t,self.rows() if t-self.panel.last_write>=400 else (),self.view)
        self.view=0
        if self.panel.fail or (self.enabled and not ok):return self.trip('DISPLAY LOST')
        if not self.enabled:
            for l in self.links.values():
                l.poll(t)
                if l.fault!='startup lock':return self.trip('RX STARTUP')
                if l.last_activity is None:l.last_activity=t
            self.session.step(word,a,t)
            self.view=self.session.menu_delta
            if not self.permit or not ok:return []
            if any(v) or self.session.input.encoder_moved or keys not in (0,SLOW) or any(t-l.last_activity<self.quiet for l in self.links.values()):
                self.since=self.release=self.clean=None
                self.ack_hint='WAIT FOR QUIET'
                return []
            # A key already held through the quiet interval is not consent.
            if self.clean is None or t-self.clean<30:
                if keys:self.clean=None
                elif self.clean is None:self.clean=t
                self.ack_hint='RELEASE ALL KEYS'
                return []
            self.ack_hint='HOLD SLOW 1S'
            if keys==SLOW:
                if self.release is not None:
                    self.since=self.release=self.clean=None
                    return []
                if self.since is None:self.since=t
                if t-self.since>=1000:self.ack_hint='RELEASE SLOW'
                return []
            if self.since is None:return []
            if self.release is None:
                if t-self.since<1000:
                    self.since=None
                    return []
                self.release=t
            self.ack_hint='STAY NEUTRAL'
            if t-self.release<550:return []
            for l in self.links.values():
                if not l.rearm(t,acknowledged=True,neutral=True,quiet_ms=self.quiet):
                    return self.trip('REARM FAILED')
            self.session.step(word,a,t,acknowledge=True)
            if self.session.fault or not self.hw.idle():return self.trip('STARTUP CHECK')
            self.hw.on()
            if not self.hw.sense():return self.trip('ENABLE FAILED')
            self.enabled=True
            return []
        # Do not let a missing reply prevent a final bounded STOP attempt.
        # Other faults retain immediate inhibition, never reassert an output.
        for cam,l in self.links.items():
            if not l.live_axes or l.replies.pending is None:continue
            if t>=l.replies.pending:return self.last_stop(l)
            for when,family,stop,_ in self.router.pending[cam]:
                affected=1 if family=='PAN_TILT' else 2 if family=='ZOOM' else 0
                if stop and (affected & l.live_axes) and t-when>=12:
                    return self.last_stop(l)
        before=self.session.input.invalid_transitions
        # Completion is observed in CameraLink.poll, even if the next packet starts now.
        sent=self.router.cycle(word,a,t)
        for name,port in self.links.items():
            if port.completed_at is not None:self.completed[name]=port.completed_at
        self.view=self.session.menu_delta
        if self.session.fault or not self.enabled:return self.trip(self.session.fault or 'ROUTE FAULT')
        if self.session.input.invalid_transitions!=before:return self.trip('ENCODER PHASE')
        if not self.hw.sense():return self.trip('ENABLE LOST')
        if sent:self.rx='WAIT '+sent[0][0]
        elif self.rx.startswith('WAIT') and all(l.replies.pending is None for l in self.links.values()):
            self.rx='COMPLETE '+self.rx[5:]
        return sent

# Legacy differential tests use the following classes. The unguarded
# protocol engine is retained for differential tests with simulated transports.
HOLD=1<<INPUT.index('CAM10')
class GuardedEngine(Engine):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        self.pressed_at=None
        self.ready=False
        self.released_at=None
    def abort_hold(self,why):
        self.ready=False
        for link in self.links.values():
            if link.live_axes:return self.last_stop(link)
        return self.trip(why)
    def hold_scan(self,t,word,v):
        down=not word&HOLD
        other=~word&KEY_MASK&~HOLD
        op=self.session.operator
        if not down:
            if self.pressed_at is not None or any(v):
                return self.abort_hold('C10 RELEASE LOCK' if self.pressed_at is not None else 'HOLD C10 FIRST')
            if not op.armed or other:self.released_at=None
            elif self.released_at is None:self.released_at=t
            return word
        if other or not op.armed or self.released_at is None or t-self.released_at<50:
            return self.abort_hold('C10 SEQUENCE')
        if self.pressed_at is None:self.pressed_at=t
        dt=t-self.pressed_at
        if dt>=2000:return self.abort_hold('C10 TIME LIMIT')
        if not self.ready:
            if any(v):return self.abort_hold('C10 NOT NEUTRAL')
            if dt>=150:self.ready=True
        return word|HOLD

class ScreenedEngine(GuardedEngine):
    """OP5.2 emulator interlock. A single ADC channel cannot verify intent."""
    jump = 1600  # raw 16-bit counts per scan. Trial limit, not a measured rate.
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.previous_raw=None

    def work(self,t,word,raw):
        if self.enabled and not self.fault:
            self.session.operator.ramp_step=5
            if (not isinstance(raw,(tuple,list)) or len(raw)!=3 or
                    any(type(x)!=int or not 0<=x<=65535 for x in raw)):
                return self.abort_hold('ADC MALFORMED')
            if self.previous_raw is None or any(abs(x-y)>self.jump for x,y in zip(raw,self.previous_raw)):
                return self.abort_hold('ADC STEP LOCK')
            if any(x<5243 or x>57670 for x in raw):
                return self.abort_hold('ADC RANGE LOCK')
        result=super().work(t,word,raw)
        if not self.fault:self.previous_raw=tuple(raw)
        return result

# Only host doubles can supply a working on()/write() in IR7.
# Keys are a simulated direction witness, not independent electrical channels.
DIRECTIONS=tuple(1<<INPUT.index('PRESET'+str(i)) for i in range(1,7))
class IntentEngine(ScreenedEngine):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.direction=None
        self.chosen_at=None
        self.terminal=False
        self.trigger=None
    def last_stop(self,link):
        if self.terminal:return super().trip('STOP UNVERIFIED')
        self.terminal=True
        return super().last_stop(link)
    def trip(self,why):
        if self.trigger is None:self.trigger=why
        if not self.terminal and self.enabled and not self.fault:
            for link in self.links.values():
                if link.live_axes:return self.last_stop(link)
        return super().trip(why)
    def abort_hold(self,why):
        self.ready=False
        return self.trip(why)
    def hold_scan(self,t,word,v):
        other=~word&KEY_MASK&~HOLD
        if self.direction is not None and other!=self.direction:
            return self.abort_hold('DIRECTION RELEASE')
        if other and not word&HOLD:
            if not self.ready or other not in DIRECTIONS:
                return self.abort_hold('DIRECTION SEQUENCE')
            if self.direction is None:
                if any(v):return self.abort_hold('DIRECTION NOT CENTER')
                self.direction=other
                self.chosen_at=t
            word|=other
        if any(v):
            if self.direction is None or t-self.chosen_at<40:
                return self.abort_hold('DIRECTION REQUIRED')
            slot=DIRECTIONS.index(self.direction)
            for i,x in enumerate(v):
                if x and (i!=slot//2 or (x>0)!=bool(slot%2)):
                    return self.abort_hold('DIRECTION MISMATCH')
        return super().hold_scan(t,word,v)
