"""Offline UF2 structural and partition readback, ELF extraction and SHA-256."""
from pathlib import Path
import hashlib,struct,tempfile,subprocess,sys
if not __debug__:raise RuntimeError('run without -O')
def verify(folder,version):
    path=folder/'firmware'
    elf=path.with_suffix('.elf').read_bytes()
    assert elf[:6]==b'\x7fELF\x01\x01' and struct.unpack_from('<HH',elf,16)==(2,40)
    assert 0x10000000<=struct.unpack_from('<I',elf,24)[0]<0x100a0000
    raw=path.with_suffix('.bin').read_bytes()
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)/'extract.bin'
        subprocess.run(['arm-none-eabi-objcopy','-O','binary',str(path.with_suffix('.elf')),str(tmp)],check=True)
        assert raw==tmp.read_bytes()
    assert b'W55RP20-EVB-Pico with RP2040' in raw
    assert version.encode() in raw
    shared='banna_boot pins core diag_volume diag_config profile5 edition'.split()
    op='diverse witness engine4 board4 settings4 panel4 camera_link guard routed_control visca_preview'.split()
    diag=['service5','webpage']
    assert version in ('DIAG8.1','OP8.1')
    extra,exclude=(op,diag) if version=='OP8.1' else (diag,op)
    for module in shared+extra:assert (module+'.py').encode() in raw,module
    for module in exclude:assert (module+'.py').encode() not in raw,module
    uf=path.with_suffix('.uf2').read_bytes()
    assert uf and len(uf)%512==0
    blocks=len(uf)//512
    assert blocks==(len(raw)+255)//256
    for i in range(blocks):
        b=uf[512*i:512*(i+1)]
        assert struct.unpack_from('<8I',b)==(0x0a324655,0x9e5d5157,0x2000,0x10000000+256*i,256,i,blocks,0xe48bff56)
        assert struct.unpack_from('<I',b,508)[0]==0x0ab16f30
        assert b[32:288]==raw[i*256:(i+1)*256].ljust(256,b'\x00')
    assert blocks*256<=640*1024
    print(version,'PASS, ELF32 ARM -> BIN -> all RP2040 UF2 payload blocks match. W55RP20 and module separation verified.')
    print(len(raw),'BIN bytes,',blocks,'blocks. Exclusive end',hex(0x10000000+blocks*256),'to VFS start 0x100a0000:',640*1024-blocks*256,'bytes free.')
    for f in sorted(folder.glob('firmware.*')):
        print(hashlib.sha256(f.read_bytes()).hexdigest(),f.name)
if len(sys.argv)==3:
    verify(Path(sys.argv[1]),sys.argv[2])
elif len(sys.argv)==1:
    for v in ('OP8.1','DIAG8.1'):verify(Path(__file__).resolve().parent/v/'artifacts',v)
else:
    raise SystemExit('verify_images.py [build_dir OP8.1]')
