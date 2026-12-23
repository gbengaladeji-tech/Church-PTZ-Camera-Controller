"""Read already authorized USB CDC output only. No reset, transfer or command."""
import argparse,serial,time
p=argparse.ArgumentParser()
p.add_argument("port")
p.add_argument("edition",choices=["OP5.2","DIAG5.1"])
a=p.parse_args()
with serial.Serial(a.port,115200,timeout=.25) as s:
 deadline=time.monotonic()+12
 b=b''
 while time.monotonic()<deadline:
    b=(b+s.read(256))[-2048:]
    if b'TX LOCK' in b and a.edition.encode() in b:
        print('Expected boot banner observed. No hardware enable measurement.');break
 else:raise SystemExit('No matching banner. STOP. USB enumeration can miss early output.')
