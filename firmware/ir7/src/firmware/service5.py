"""DIAG-only service. One physical session, one proposed change, then reset."""
import gc,os,time,json,binascii
import profile5 as prof
def status():
    from machine import Pin,ADC,reset_cause
    import edition
    g=Pin(15,Pin.OUT,value=0)
    if g():raise RuntimeError('gate mismatch')
    clk=Pin(10,Pin.OUT,value=0);l=Pin(11,Pin.OUT,value=0);d=Pin(12,Pin.IN,Pin.PULL_UP)
    time.sleep_us(2);l(1);w=0
    for i in range(48):
        w|=d()<<i
        clk(1);clk(0)
    from pins import INPUT
    stuck=[i for i,n in enumerate(INPUT) if n.startswith('SPARE_TIE_') and ((w>>i)&1)!=int(n.endswith('HIGH'))]
    gc.collect()
    return [edition.VERSION,'W55RP20-EVB-PICO / PCB unverified / software TX locked',reset_cause(),gc.mem_free(),health_snapshot(g,lambda:[ADC(i).read_u16() for i in (26,27,28)]),'%012x'%w,stuck]
def request(sock):
    b=b''
    while b'\r\n\r\n' not in b:
        a=sock.recv(384)
        if not a or len(b)+len(a)>2432:raise ValueError('headers')
        b+=a
    head,data=b.split(b'\r\n\r\n',1)
    if len(head)>2048:raise ValueError('headers')
    lines=head.split(b'\r\n')
    if len(lines)>30:raise ValueError('header count')
    method,route,version=lines[0].split(b' ')
    if version!=b'HTTP/1.1':raise ValueError('http')
    headers={}
    for line in lines[1:]:
        k,v=line.split(b':',1)
        k=k.lower()
        if not k or k.strip()!=k or k in headers or k==b'transfer-encoding':raise ValueError('header')
        headers[k]=v.strip()
    n=headers.get(b'content-length',b'0')
    if not 1<=len(n)<=3 or not all(48<=x<=57 for x in n) or int(n)>768:raise ValueError('size')
    n=int(n)
    while len(data)<n:
        a=sock.recv(n-len(data))
        if not a:raise ValueError('short')
        data+=a
    if len(data)!=n:raise ValueError('length')
    return method,route,headers,data
def dispatch(req,key,host,cfg,health):
    m,path,h,b=req
    if h.get(b'host')!=host or h.get(b'origin',b'http://'+host)!=b'http://'+host:raise ValueError('host')
    if m==b'GET' and path==b'/' and not b:
        import webpage
        return 'text/html',webpage.CONTENT,None
    auth=h.get(b'x-session',b'')
    if len(auth)!=32 or len(key)!=32:raise ValueError('auth')
    mismatch=0
    for i in range(32):mismatch|=key[i]^auth[i]
    if mismatch:raise ValueError('auth')
    if m==b'GET' and path==b'/state' and not b:
        return 'application/json',json.dumps([cfg,health,status()]).encode(),None
    if m==b'POST' and h.get(b'content-type')==b'application/json' and h.get(b'origin')==b'http://'+host:
        if path==b'/check':
            x=prof.parse(b)
            report='Valid. No changes staged. DIAG8.1 software TX locked. '
            report+=('Calibration absent. ' if not x[5] else 'Calibration format valid. ')
            report+='Serial emulator assignments complete. ' if all(r[2]==1 for r in x[4]) else 'OP locked by protocol. '
            report+=' '.join('C%d>P%d@%d'%(i+1,r[0],r[3]) for i,r in enumerate(x[4]))
            return 'text/plain',report.encode(),None
        if path==b'/stage':x=prof.parse(b)
        elif path==b'/reset' and b==b'[]':x=prof.factory()
        else:raise ValueError('route')
        return 'text/plain',b'USB confirmation required. Session closed.',x
    raise ValueError('route')
def reply(c,mime,data,code='200 OK'):
    h=('HTTP/1.1 '+code+'\r\nContent-Type: '+mime+'; charset=utf-8\r\nCache-Control: no-store\r\nConnection: close\r\nX-Content-Type-Options: nosniff\r\nReferrer-Policy: no-referrer\r\nContent-Security-Policy: default-src \'none\'; script-src \'unsafe-inline\'; style-src \'unsafe-inline\'; connect-src \'self\'; frame-ancestors \'none\'; base-uri \'none\'; form-action \'none\'\r\nContent-Length: %d\r\n\r\n'%len(data))
    header=h.encode()
    if c.write(header)!=len(header):raise OSError('short header')
    for i in range(0,len(data),1024):
        part=data[i:i+1024]
        if c.write(part)!=len(part):raise OSError('short response')
def health_snapshot(read_gate,read_axes):
    if read_gate():
        raise RuntimeError('inhibit before ADC')
    samples=read_axes()
    if read_gate():
        raise RuntimeError('inhibit after ADC')
    if type(samples) not in (list,tuple) or len(samples)!=3 or any(type(v)!=int or not 0<=v<=65535 for v in samples):
        raise ValueError('ADC record')
    return samples
def start():
    import machine,network,socket,select,sys
    from machine import Pin
    g=Pin(15,Pin.OUT,value=0)
    try:cfg=prof.read();health='verified'
    except (ValueError,OSError):cfg=prof.factory();health='missing or damaged - defaults in RAM'
    host=cfg[1].encode()
    key=binascii.hexlify(os.urandom(16))
    timer=machine.WDT(timeout=6000)
    spi=machine.WIZNET_PIO_SPI(baudrate=20000000,sck=Pin(21),mosi=Pin(23),miso=Pin(22))
    nic=network.WIZNET5K(spi,Pin(20),Pin(24))
    nic.active(True)
    nic.ifconfig((cfg[1],'255.255.255.0','0.0.0.0','0.0.0.0'))
    srv=socket.socket()
    proposal=None
    try:
        if nic.ifconfig()[0]!=cfg[1] or g():raise RuntimeError('network or gate')
        srv.bind((cfg[1],80));srv.listen(1);srv.settimeout(0.3)
        print('Isolated service http://'+cfg[1]+'   USB key',key.decode())
        begin=time.ticks_ms();bad=0;up=False
        while time.ticks_diff(time.ticks_ms(),begin)<300000 and bad<10:
            if g():raise RuntimeError('inhibit')
            timer.feed();gc.collect()
            linked=nic.isconnected()
            if up and not linked:break
            up=up or linked
            try:c,_=srv.accept()
            except OSError:continue
            try:
                c.settimeout(1)
                req=request(c)
                if not nic.isconnected() or g() or time.ticks_diff(time.ticks_ms(),begin)>=300000:break
                if req[1]==b'/favicon.ico':reply(c,'text/plain',b'','404 Not Found');continue
                kind,body,new=dispatch(req,key,host,cfg,health)
                reply(c,kind,body)
                if new is not None:
                    if not nic.isconnected() or g():break
                    proposal=new;break
            except (OSError,ValueError,TypeError,IndexError,OverflowError):
                bad+=1
                try:reply(c,'text/plain',b'Rejected','400 Bad Request')
                except OSError:pass
            finally:c.close()
    finally:
        g(0);srv.close();nic.active(False)
    if proposal is not None and not g():
        print('Review full proposed record below. Type APPLY then Enter in 60 s or leave to discard.')
        print(json.dumps(proposal))
        p=select.poll();p.register(sys.stdin,select.POLLIN)
        begin=time.ticks_ms();line=''
        while time.ticks_diff(time.ticks_ms(),begin)<60000 and not g():
            timer.feed()
            if not p.poll(150):continue
            ch=sys.stdin.read(1)
            if ch in ('\r','\n'):
                if line=='APPLY' and not g() and time.ticks_diff(time.ticks_ms(),begin)<60000:
                    prof.save(proposal)
                    print('Profile committed and read back.')
                break
            line+=ch
            if len(line)>5:break
    print('Returning to locked boot')
    time.sleep_ms(300);machine.reset()
