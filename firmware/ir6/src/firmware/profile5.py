"""Only calibration and routing cross the DIAG -> OP boundary. No consent bit."""
import os,json,binascii,hashlib
from diag_config import validate
FILE='/profile5.dat'
def factory():
    return [5,'192.168.55.2',9600,200,[[i,'192.168.55.'+str(10+i),0,1] for i in range(1,5)],None,[40]*3,[80]*3,[20,45,70],list(range(1,13))]
def seq(x,n):
    if type(x)!=list or len(x)!=n:raise ValueError('list length')
    return x
def num(x,a,b):
    if type(x)!=int or not a<=x<=b:raise ValueError('range')
def ip(s):
    if type(s)!=str or len(s)>15:raise ValueError('IPv4')
    a=s.split('.')
    if len(a)!=4:raise ValueError('IPv4')
    for i in a:
        if not i or len(i)>3 or not all('0'<=v<='9' for v in i) or str(int(i))!=i or int(i)>255:raise ValueError('octet')
    if not (a[0]=='10' or a[:2]==['192','168'] or (a[0]=='172' and 16<=int(a[1])<=31)) or a[-1] in ('0','255'):raise ValueError('private /24 only')
def check(x):
    v,host,baud,deadline,ports,axes,dead,gain,speed,slots=seq(x,10)
    num(v,5,5);ip(host);num(baud,9600,38400);num(deadline,50,500)
    if baud not in (9600,19200,38400):raise ValueError('baud')
    used=[host];ids=[]
    for row in seq(ports,4):
        port,addr,protocol,target=seq(row,4)
        num(port,1,4);ip(addr);num(protocol,0,2);num(target,1,7)
        if port in ids or addr in used:raise ValueError('duplicate assignment')
        used.append(addr);ids.append(port)
    validate({'schema':1,'axes':axes})
    for i,z in enumerate(seq(dead,3)):
        num(z,35,100)
        if axes:
            a,b,c=axes[i]
            if min(b-a,c-b)*1000<=(z+20)*65535:raise ValueError('calibration span')
    for g in seq(gain,3):num(g,25,100)
    for n,limit in zip(seq(speed,3),(30,65,100)):num(n,1,limit)
    if not speed[0]<speed[1]<speed[2]:raise ValueError('speed order')
    for n in seq(slots,12):num(n,1,50)
    if len(set(slots))!=12:raise ValueError('duplicate preset')
    return x
def parse(b):
    if not b or len(b)>768 or any(c not in b'0123456789",. []nul' for c in b):raise ValueError('encoding')
    depth=0
    for c in b:
        depth+=(c==91)-(c==93)
        if not 0<=depth<=3:raise ValueError('depth')
    if depth or b.count(b',')>64:raise ValueError('shape')
    x=check(json.loads(b.decode()))
    if json.dumps(x).replace(' ','').encode()!=b.replace(b' ',b''):raise ValueError('encoding')
    return x
def digest(b):
    return binascii.hexlify(hashlib.sha256(b).digest())
def read(path=FILE):
    with open(path,'rb') as f:r=f.read(834)
    if len(r)>833 or r[:65]!=digest(r[65:])+b'\n':raise ValueError('damaged profile')
    return parse(r[65:])
def save(x,path=FILE):
    b=json.dumps(check(x)).encode()
    parse(b)
    raw=digest(b)+b'\n'+b
    tmp=path+'.tmp'
    with open(tmp,'wb') as f:
        if f.write(raw)!=len(raw):raise OSError('short write')
        f.flush()
    if hasattr(os,'sync'):os.sync()
    if read(tmp)!=x:raise ValueError('verify')
    os.rename(tmp,path)
    if hasattr(os,'sync'):os.sync()
    if read(path)!=x:raise ValueError('commit')
def activate(x):
    import core
    check(x)
    if not x[5] or any(r[2]!=1 for r in x[4]):raise ValueError('requires measured axes and 4 serial emulator channels')
    core.TUNE=(x[6],x[7])
    core.SPEED_CAP=dict(zip(core.SPEEDS,x[8]))
    core.SLOTS=x[9]
    return [4,x[5],x[2],[r[3] for r in x[4]],x[3]]
