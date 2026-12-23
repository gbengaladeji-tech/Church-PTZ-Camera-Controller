"""Offline check of one binary Nextion connect reply. No port access or upload."""
import re,sys
from pathlib import Path
def identify(packet):
    if type(packet)!=bytes or len(packet)>192:raise ValueError('length or type')
    m=re.fullmatch(rb'comok ([01]),[0-9]{1,10}(?:-[0-9]{1,10})?,(NX4024T032_011[RN]?),[0-9]{1,5},[0-9]{1,10},[0-9A-Fa-f]{8,32},[0-9]{1,10}\xff\xff\xff',packet)
    if not m:raise ValueError('unrecognized or incomplete record')
    touch,model=m.groups()
    suffix=b'R' if touch==b'1' else b'N'
    if not model.endswith(suffix):raise ValueError('missing suffix or conflicting touch flag')
    return model.decode('ascii')
if __name__=='__main__':
    if len(sys.argv)!=2:sys.exit('Pass one raw binary reply file')
    with Path(sys.argv[1]).open('rb') as f:packet=f.read(193)
    try:print(identify(packet),'candidate only. Compare against device records. No transfer.')
    except ValueError as e:sys.exit('HOLD. '+str(e))
