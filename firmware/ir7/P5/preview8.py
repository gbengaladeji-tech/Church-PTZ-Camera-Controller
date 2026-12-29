"""Create a local display exercise using 3 actual OP8.1 frame payloads. No input transport."""
import sys,json
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/'src/tests'),str(here.parent/'src/firmware')]
from test_ir8 import Fixture
from test_target import IO
from panel4 import Panel,END
x=Fixture();x.setUp()
try:
 x.e.permit=False;x.e.enabled=False
 x.e.session.operator.selected='CAM2'
 x.e.raw=(32323,)*3
 frames=[]
 for idx in range(3):
  u=IO();p=Panel(u);p.cycle(0,x.e.rows(),idx)
  frame=u.sent[0];cmd=[z.decode() for z in frame.split(END) if z]
  assert cmd[0]=='page '+str(idx) and cmd[-2:]==['sys0=0','get sys1']
  frames.append(dict(page=idx,labels=[s.split('"')[1] for s in cmd[1:7]],tx=frame.hex(' ')))
finally:x.tearDown()
data=json.dumps(frames)
(here/'Bench_preview.html').write_text("""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>IR8.1 • display exercise</title><style>body{max-width:720px;margin:5vw auto;padding:16px;font:16px/1.5 system-ui;color:#151515}section{max-width:400px;aspect-ratio:5/3;background:#e4e6e2;display:grid;grid-template-rows:repeat(6,1fr);padding:3px 10px;box-sizing:border-box;gap:4px}div{font:bold clamp(12px,4vw,19px)/1.6 monospace;background:white;padding-left:7px}div:first-child,button:hover{background:black;color:white}button{margin:14px 6px 0 0;font:inherit;padding:7px;border:1px solid;background:white}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style><small>IR8.1   /   OFFLINE MODEL   /   400 × 240</small><h1>Read the controller</h1><section></section><button onclick="show(0)">Home</button><button onclick="show(1)">Inputs</button><button onclick="show(2)">Status</button><button onclick="show(-1)">Lose host</button><p id=help></p><details><summary>Inspect the OP8.1 UART frame</summary><pre></pre></details><p>Only this exercise has clickable page buttons. The panel uses the menu encoder. Settings and camera addresses belong to the separate service website. Reconnecting here resets the preview only. No hardware transport.</p><script>const pages="""+data+""";function show(i){let frame=pages[i],box=document.querySelector('section');box.replaceChildren();for(let s of (frame?frame.labels:['HOST LINK LOST','--','--','--','--','--'])){let d=document.createElement('div');d.textContent=s;box.append(d)}document.querySelector('pre').textContent=frame?frame.tx:'No host frame';document.getElementById('help').textContent=i<0?'After five missed 500 ms ticks, remove stale fields. Do not infer a stopped head.':['CAM2 is selected in a test double. Selection is not a reply or permission to move.','Equal samples are synthetic. A frozen sensor can appear centred.','A low gate command cannot prove the electrical state.'][i]}show(0)</script></html>""")
print([v['labels'][0] for v in frames])
