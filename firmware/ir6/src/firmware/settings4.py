"""Independent SRC4 record. No persisted permission to transmit."""
import os,json
from diag_config import checksum,validate
PATH='/banna4.cfg'
def check(x):
    if type(x)!=list or len(x)!=5 or type(x[0])!=int or x[0]!=4:
        raise ValueError('schema')
    version,axes,baud,addresses,deadline=x
    if not axes or type(baud)!=int or baud not in (9600,19200,38400):
        raise ValueError('calibration or rate')
    validate({'schema':1,'axes':axes})
    if type(addresses)!=list or len(addresses)!=4 or any(type(a)!=int or not 1<=a<=7 for a in addresses):
        raise ValueError('ports')
    if type(deadline)!=int or not 50<=deadline<=500:
        raise ValueError('deadline')
    return x
def encode(x):
    b=json.dumps(check(x)).encode()
    return checksum(b).encode()+b'\n'+b
def load(path=PATH):
    with open(path,'rb') as f:
        raw=f.read(385)
    if len(raw)>384 or raw[:9]!=checksum(raw[9:]).encode()+b'\n':
        raise ValueError('corrupt config')
    return check(json.loads(raw[9:].decode()))
def save(x,path=PATH):
    raw=encode(x)
    tmp=path+'.new'
    with open(tmp,'wb') as f:
        if f.write(raw)!=len(raw):raise OSError('short write')
        f.flush()
    if load(tmp)!=x:raise ValueError('readback')
    if hasattr(os,'sync'):os.sync()
    os.rename(tmp,path)
    if hasattr(os,'sync'):os.sync()
    if load(path)!=x:raise ValueError('commit')
def cal(x):
    return [[a/65535 for a in triple] for triple in check(x)[1]]
