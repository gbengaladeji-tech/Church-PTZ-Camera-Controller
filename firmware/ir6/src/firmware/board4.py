"""W55RP20-EVB-PICO serial build. All PIO SMs dedicated to serial, no Ethernet."""
import time
from machine import ADC,Pin,UART,mem32,WDT
from rp2 import PIO,StateMachine,asm_pio
from pins import GPIO
from visca_preview import DATAVIDEO,reference_packets
from core import MAX_ACTIVE_SAMPLE_GAP_MS
from engine4 import ScreenedEngine as Engine,pack
from panel4 import Panel
import settings4
FDEBUG=0x50300008
@asm_pio(out_init=PIO.OUT_HIGH,out_shiftdir=PIO.SHIFT_RIGHT,fifo_join=PIO.JOIN_TX)
def send3():
    wrap_target()
    pull(block)
    set(x,29)
    label('bit')
    out(pins,1)
    jmp(x_dec,'bit')[6]
    wrap()
@asm_pio(in_shiftdir=PIO.SHIFT_RIGHT,fifo_join=PIO.JOIN_RX)
def listen():
    wrap_target()
    wait(1,pin,0)
    wait(0,pin,0)
    set(x,7)[10]
    label('sample')
    in_(pins,1)
    jmp(x_dec,'sample')[6]
    in_(pins,1)
    push(noblock)
    wrap()
class Port:
    def __init__(self,i,baud,hw):
        self.hw=hw
        self.mask=1<<i
        self.a=Pin(GPIO['cam%d_tx'%(i+1)],Pin.OUT,value=1)
        self.b=Pin(GPIO['cam%d_rx'%(i+1)],Pin.IN,Pin.PULL_UP)
        self.tx=StateMachine(i,send3,freq=baud*8,out_base=self.a)
        self.rx=StateMachine(i+4,listen,freq=baud*8,in_base=self.b)
        self.tx.active(1)
        self.rx.active(1)
    def read(self,n):
        if mem32[FDEBUG]&self.mask:raise OSError('RX overrun')
        data=bytearray()
        for _ in range(min(n,self.rx.rx_fifo())):
            value=self.rx.get()>>23
            if not value&256:raise OSError('framing')
            data.append(value&255)
        return data
    def write(self,data):
        if not 0<=time.ticks_diff(time.ticks_us(),self.hw.scanned)<=MAX_ACTIVE_SAMPLE_GAP_MS*1000:
            raise OSError('stale TX sample')
        if not self.hw.sense() or self.rx.rx_fifo() or self.tx.tx_fifo() or mem32[FDEBUG]&self.mask:
            raise OSError('TX boundary')
        for word in pack(data):self.tx.put(word)
        return len(data)
    def final_stop(self,address):
        # Two fixed VISCA STOPs occupy 5 joined FIFO words. A previous 9-byte
        # packet can occupy at most three more. No new GP15 assertion here.
        if not self.hw.sense() or self.tx.tx_fifo()>3:return False
        words=pack(reference_packets(DATAVIDEO,address,'PAN_TILT_STOP'))
        words.extend(pack(reference_packets(DATAVIDEO,address,'ZOOM_STOP')))
        if not self.hw.sense():return False
        start=time.ticks_us()
        for w in words:self.tx.put(w)
        # Clear stale stall after the enqueue. PIO0 TXSTALL is W1C, bits 24..27.
        # Empty FIFO alone does not prove the last word left the shifter.
        mask=self.mask<<24
        mem32[0x50200008]=mask
        while 0<=time.ticks_diff(time.ticks_us(),start)<35000:
            if not self.hw.sense():return False
            if not self.tx.tx_fifo() and mem32[0x50200008]&mask:return True
        return False

class Hardware:
    def __init__(self,cfg):
        self.gate=Pin(15,Pin.OUT,value=0)
        self.reset=mem32[0x40058008]&3
        self.load=Pin(11,Pin.OUT,value=1)
        self.clock=Pin(10,Pin.OUT,value=0)
        self.data=Pin(12,Pin.IN,Pin.PULL_UP)
        self.adcs=[ADC(i) for i in (26,27,28)]
        self.uart=UART(1,baudrate=9600,tx=Pin(4),rx=Pin(5),bits=8,parity=None,stop=1,
                       timeout=0,txbuf=512,rxbuf=128)
        mem32[FDEBUG]=15
        self.ports=[Port(i,cfg[2],self) for i in range(4)]
    def scan(self):
        self.load(0)
        time.sleep_us(2)
        self.load(1)
        w=0
        for i in range(48):
            w|=self.data()<<i
            self.clock(1)
            self.clock(0)
        return w,tuple(a.read_u16() for a in self.adcs)
    def idle(self):return all(p.a() and p.b() and not p.rx.rx_fifo() and not p.tx.tx_fifo() for p in self.ports)
    def sense(self):return bool(self.gate())
    def off(self):self.gate(0)
    def on(self):self.gate(1)
    def cancel(self):
        for p in self.ports:
            p.tx.active(0)
            p.rx.active(0)
started=False
def run(permit):
    global started
    if started:raise RuntimeError('cold restart required')
    started=True
    Pin(15,Pin.OUT,value=0)
    import profile5
    profile=profile5.read()
    cfg=profile5.activate(profile)
    h=Hardware(cfg)
    h.ports=[h.ports[r[0]-1] for r in profile[4]]
    try:
        e=Engine(h,cfg,Panel(h.uart),permit and not h.reset)
        timer=WDT(timeout=1000)
        origin=time.ticks_ms()
        elapsed=0
        previous=None
        while True:
            h.scanned=time.ticks_us()
            w,a=h.scan()
            op=e.session.operator
            if previous is not None and (any(op.last_vector) or op.pending_vector):
                if not 0<=time.ticks_diff(time.ticks_us(),previous)<=MAX_ACTIVE_SAMPLE_GAP_MS*1000:
                    e.trip('SAMPLE DEADLINE')
            previous=h.scanned
            stamp=time.ticks_ms()
            elapsed+=time.ticks_diff(stamp,origin)
            origin=stamp
            e.tick(elapsed,w,a)
            if e.enabled!=h.sense():raise RuntimeError('GP15 feedback')
            timer.feed()
    finally:
        h.off()
        h.cancel()

def observe():
    run(False)

def emulator():
    # Only for a controlled, isolated emulator after independent approval.
    run(True)

def measure(samples=100):
    """Stationary ADC capture, inhibited, before entering a session."""
    if type(samples)!=int or not 10<=samples<=500:raise ValueError('samples')
    g=Pin(15,Pin.OUT,value=0)
    axes=[ADC(i) for i in (26,27,28)]
    rows=[[] for _ in axes]
    for _ in range(samples):
        if g():raise RuntimeError('inhibit failed')
        for i,a in enumerate(axes):rows[i].append(a.read_u16())
        time.sleep_ms(5)
    return [(min(r),sum(r)//len(r),max(r)) for r in rows]
