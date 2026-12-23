"""Supply MAIN R4D, KEY-L R3B and KEY-R R3B native KiCad 10 .kicad_pcb paths in that order."""
from pathlib import Path
import sys,hashlib,csv,re,runpy
def board(path):
    raw=Path(path).read_bytes()
    print('SHA256',hashlib.sha256(raw).hexdigest(),Path(path).name)
    parts={}
    for fp in raw.decode().split('\n\t(footprint ')[1:]:
        fp=fp.split('\n\t)',1)[0]
        ref=re.search(r'\(property "Reference" "([^"]+)"',fp)
        if not ref:continue
        pads={}
        for item in fp.split('\n\t\t(pad "')[1:]:
            name=item.split('"',1)[0]
            net=re.search(r'\(net "([^"]+)"',item.split('\n\t\t)',1)[0])
            if net:pads[name]=net[1]
        parts[ref[1]]=pads
        if fp.startswith('"PTZ:W55RP20_EVB_SOCKET"'):parts['WIZnet']=pads
    return parts
if not __debug__:raise RuntimeError('assertions required')
main,left,right=[board(p) for p in sys.argv[1:]]
assert main['R90']=={'1':'/01_Module/RS_REQUEST','2':'RS_ENABLE'}
assert main['U10']['1']==main['R1']['1']=='RS_ENABLE'
db={'KEY-L':left,'KEY-R':right}
for name in ('src',):
    root=Path(__file__).resolve().parent/name
    m=runpy.run_path(str(root/'firmware/pins.py'))
    with (root/'MCU_GPIO_Pinout.csv').open() as f:
        rows=list(csv.reader(f))[1:]
    assert len(rows)==len(m['GPIO'])==len(set(m['GPIO'].values()))==17
    for kind,pad,gp,net in rows:
        assert main['WIZnet'][pad]==net,(kind,pad,net,main['WIZnet'][pad])
        assert m['GPIO'][kind]==int(gp)
        assert str(int(gp)+1+((int(gp)+2)//4))==pad if int(gp)<16 else {26:'31',27:'32',28:'34'}[int(gp)]==pad
    with (root/'Scan_48_Bit_Pinout.csv').open() as f:
        rows=list(csv.reader(f))[1:]
    assert len(rows)==len(m['INPUT'])==48
    for i,(bit,bd,ref,pad,net,control) in enumerate(rows):
        assert i==int(bit) and m['INPUT'][i]==control
        assert db[bd][ref][pad]==net,(i,bd,ref,pad,net,db[bd][ref][pad])
    print(name,'PASS 17 mapped module pads and GPIOs, 48 register pins and bit labels. No physical chain timing inferred.')
