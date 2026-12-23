"""P5 bench checker. No serial port, camera, editor or GPIO access. Python >=3.9."""
from pathlib import Path
import csv, sys, struct, re, unittest
D=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
candidate='--candidate' in sys.argv
if candidate:sys.argv.remove('--candidate')
driver=(D.parent/'src/firmware') if candidate else (D/'reference')
if not (driver/'panel4.py').is_file():raise FileNotFoundError(driver/'panel4.py')
import hashlib
print(driver.name,'panel4.py',hashlib.sha256((driver/'panel4.py').read_bytes()).hexdigest(),flush=True)
sys.path.insert(0,str(driver))
from panel4 import Panel,END,BASE
NAMES=['home','inputs','status']
T=D/'transfer'
def need(test,msg):
    if not test: raise ValueError(msg)
def response(i):
    return b'\x71'+(BASE+i).to_bytes(4,'little')+END
def fixture():
    for part in (D/'reference/UART_examples.txt').read_text().strip().split('\n\n'):
        name,tx,rx=part.splitlines()
        yield NAMES.index(name),bytes.fromhex(tx[3:]),bytes.fromhex(rx[3:])
def decode(b,page=None):
    need(len(b)<=320 and b.endswith(END),'oversize TX or missing FF FF FF')
    cmds=b[:-3].split(END)
    if cmds[0].startswith(b'page '):
        need(cmds[0] in [b'page 0',b'page 1',b'page 2'],'unknown page')
        page=int(cmds.pop(0)[-1:])
    need(page is not None,'capture must begin at page selection')
    need(len(cmds)==8 and cmds[6:]==[b'sys0=0',b'get sys1'],'row count / heartbeat order')
    lines=[]
    for k,c in enumerate(cmds[:6]):
        m=re.fullmatch(rb't%d\.txt="([ -!#-~]{0,27})"'%k,c)
        need(m is not None and b'\\' not in c,'text encoding, escaping, order or length')
        lines.append(m[1].decode('ascii'))
    return page,lines
def validate(rows):
    # Time stamps describe first TX bit and final RX stop bit, in milliseconds.
    page=None; tx=None; last=-1000; n=0; end=-1; latest=None
    for t,d,h in rows:
        t=float(t); b=bytes.fromhex(h)
        need(t>=0 and t>=end,'timestamps must increase')
        if d=='TX':
            need(tx is None and t-last>=400,'overlapping or early update')
            if latest is not None: need(t-latest<1100,'stale panel at new update')
            page,_=decode(b,page)
            last=t; tx=b
        elif d=='RX':
            need(tx is not None,'unexpected RX')
            need(b==response(page),'invalid page, error, startup or corrupt reply')
            need((len(tx)+len(b))*10/9.6-1<=t-last<=650,'impossible wire time or late reply')
            if latest is not None: need(t-latest<1100,'stale panel between valid replies')
            latest=t; n+=1; tx=None
        else: raise ValueError('use TX or RX')
        end=t
    need(n>0 and tx is None,'empty or missing final RX')
    return n
class Wire:
    def __init__(self): self.inbox=b'';self.tx=[]
    def write(self,b): self.tx.append(b);return len(b)
    def read(self,n): b=self.inbox[:n];self.inbox=self.inbox[n:];return b
class P5Test(unittest.TestCase):
    def setUp(self):
        self.v=list(fixture());self.rows=[decode(tx)[1] for i,tx,rx in self.v]
        self.u=Wire();self.p=Panel(self.u)
    @unittest.skipUnless(any(T.glob("*.bmp")), "Private transfer backgrounds absent from source mirror")
    def test_private_backgrounds(self):
        for page in NAMES:
            b=(T/(page+'.bmp')).read_bytes()
            self.assertEqual(b[:2],b'BM')
            self.assertEqual(struct.unpack_from('<ii',b,18),(400,240))
    def test_components(self):
        with (T/'Components.csv').open() as f: objects=list(csv.DictReader(f))
        self.assertEqual(len(objects),21)
        for i,page in enumerate(NAMES):
            group=[r for r in objects if r['Page']==page and int(r['Page ID'])==i]
            self.assertEqual([r['Name'] for r in group],['t%d'%j for j in range(6)]+['tmLoss'])
            self.assertEqual([int(r['Local id expected']) for r in group],list(range(1,8)))
            for j,r in enumerate(group[:-1]):
                x,y,w,h,l=[int(r[k]) for k in ('x','y','width','height','txt_maxl')]
                self.assertTrue(0<=x<=400-w and 0<=y<=240-h and w>=27*13 and l>=27)
                self.assertEqual((x,y,w,h),(10,3+37*j,380,32))
            pre=(T/(page+'_Preinitialize.txt')).read_text().splitlines()
            self.assertEqual(pre,['bkcmd=2','sys0=0','sys1=%d'%(BASE+i)])
        timer=(T/'tmLoss_Timer.txt').read_text()
        self.assertIn('if(sys0==5)',timer)
        for j in range(6): self.assertIn('t%d.txt="%s"'%(j,'--' if j else 'HOST LINK LOST'),timer)
        self.assertEqual((T/'Program_s_template.txt').read_text().splitlines()[-3:],['baud=9600','bkcmd=2','page 0'])
    def test_exact_vectors_and_split_reply(self):
        for i,tx,rx in self.v:
            u=Wire();p=Panel(u)
            self.assertFalse(p.cycle(0,self.rows,i))
            self.assertEqual(u.tx,[tx])
            self.assertEqual(rx,response(i))
            u.inbox=rx[:4];self.assertFalse(p.cycle(300,self.rows))
            u.inbox=rx[4:];self.assertTrue(p.cycle(320,self.rows))
            self.assertEqual(p.confirmed,i)
    def test_pacing_and_menu(self):
        p,u=self.p,self.u
        p.cycle(0,self.rows)
        u.inbox=response(0);self.assertTrue(p.cycle(280,self.rows))
        p.cycle(399,self.rows);self.assertEqual(len(u.tx),1)
        p.cycle(400,self.rows);self.assertTrue(u.tx[-1].startswith(b't0.txt='))
        p.cycle(500,self.rows,-1);u.inbox=response(0);p.cycle(660,self.rows)
        p.cycle(800,self.rows);self.assertEqual(decode(u.tx[-1])[0],2)
    def test_latched_rejection(self):
        for bad in [response(1),b'\x88'+END+response(0),b'\x1a'+END+response(0),b'\x71'+b'\0'*7,response(0)*2]:
            u=Wire();p=Panel(u);p.cycle(0,self.rows);u.inbox=bad
            self.assertFalse(p.cycle(280,self.rows));self.assertIsNotNone(p.fail)
            u.inbox=response(0);self.assertFalse(p.cycle(500,self.rows));self.assertEqual(len(u.tx),1)
    def test_timeout_boundary(self):
        for tm in [650,651]:
            u=Wire();p=Panel(u);p.cycle(0,self.rows);u.inbox=response(0)
            self.assertEqual(p.cycle(tm,self.rows),tm==650)
        self.p.cycle(0,self.rows);self.u.inbox=b'\x1a'+END
        self.p.cycle(300,self.rows)
        if candidate:self.assertEqual(self.p.fail,'panel response')
        else:
            self.assertIsNone(self.p.fail)
            self.p.cycle(651,self.rows)
            self.assertEqual(self.p.fail,'panel timeout')
    def test_no_overflow(self):
        self.p.cycle(0,[['A'*60]*6]*3)
        b=self.u.tx[0];self.assertEqual(decode(b)[1],['A'*27]*6)
        self.assertLess((len(b)+8)*10/9.6,400)
    def test_capture_screen(self):
        s=[(t,d,b.hex()) for i,tx,rx in self.v for t,d,b in [(400*i,'TX',tx),(400*i+310,'RX',rx)]]
        self.assertEqual(validate(s),3)
        for bad in [s[:-1],s[1:],s[:1]+[(651,'RX',s[1][2])],s[:1]+[(10,'RX',s[1][2])],s[:1]+[(310,'RX',s[3][2])],s[:2]+[(385,'TX',s[2][2])]+s[3:]]:
            with self.assertRaises(ValueError):validate(bad)
if __name__=='__main__':
    if len(sys.argv)==2 and sys.argv[1].lower().endswith('.csv'):
        with open(sys.argv[1],encoding='utf-8-sig') as f:
            reader=csv.reader(f); need(next(reader)==['ms','direction','hex'],'header must be ms,direction,hex')
            print(validate(reader),'complete P5 transactions. Format and timing screen only.')
    else: unittest.main(verbosity=2)
