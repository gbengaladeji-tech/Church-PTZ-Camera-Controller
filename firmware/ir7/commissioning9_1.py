"""Disconnected, host-only owner exercise for the recovered IR9 control contract.

No serial, sockets, GPIO, USB, target build, hardware access, or camera commands.
Only fictional scan words and ADC readings. Never use its output as a wiring
instruction, measured limit, deployment decision, or physical stop proof.
"""
from pathlib import Path
import argparse
import copy
import html
import json
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'/'firmware'))
from pins import INPUT, CHAIN_LOW
from core import Controls, KEY_MASK, scale_axes
from guard import CHAIN_HIGH_MASK
from panel4 import Panel, BASE, END
import profile5

IDLE=(1<<47)-1
CAL=tuple(tuple(v/65535 for v in (12000,32000,51000)) for _ in range(3))
MID=(32000,)*3
KEYS=tuple(n for i,n in enumerate(INPUT) if KEY_MASK & (1<<i))
PAGE_NAMES=('Home','Inputs','Status')

def word_for(*names):
    word=IDLE
    if len(set(names))!=len(names):raise ValueError('duplicate input names')
    for name in names:
        if name not in INPUT or name.startswith('SPARE_TIE_'):
            raise ValueError('not an operator input')
        word &= ~(1<<INPUT.index(name))
    return word

class Scanner:
    """Strictly offline observations; sticky data-quality errors, no grant path."""
    def __init__(self):
        self.control=Controls()
        self.last=None
        self.fault=None
        self.counts=[0,0,0]
        self.camera=None
        self.preset='None'
        self.raw=None
        self.percent=None
        self.nav=0
    def snapshot(self,stamp,word,axes,gate=False):
        if self.fault:return self.record(stamp,(),(),())
        try:
            if type(gate)!=bool or gate:
                raise ValueError('SIMULATED GATE NOT LOW')
            if type(stamp)!=int or stamp<0 or (self.last is not None and not 0<stamp-self.last<=20):
                raise ValueError('SCAN CLOCK / GAP')
            if (type(word)!=int or not 0<=word<1<<48 or (word>>CHAIN_LOW)&1
                    or word&CHAIN_HIGH_MASK!=CHAIN_HIGH_MASK):
                raise ValueError('SCAN WITNESS / WORD')
            if type(axes) not in (tuple,list) or len(axes)!=3 or any(type(v)!=int or not 0<=v<=65535 for v in axes):
                raise ValueError('ADC RECORD')
            self.raw=tuple(axes)
            self.percent=tuple(round(v*100,1) for v in scale_axes(tuple(v/65535 for v in axes),CAL))
            before=self.control.invalid_transitions
            keys,turns=self.control.sample(word,stamp)
            if self.control.invalid_transitions!=before:
                raise ValueError('ENCODER PHASE')
            self.last=stamp
            for i,n in enumerate(turns):self.counts[i]+=n
            self.nav=(self.nav+turns[2])%3
            cams=[k for k in keys if k.startswith('CAM')]
            presets=[k for k in keys if k.startswith('PRESET')]
            if len(cams)>1 or len(presets)>1:
                raise ValueError('CONFLICTING KEYS')
            if cams:
                n=int(cams[0][3:])
                if n<=4:self.camera=cams[0]
                else:self.preset=cams[0]+' reserved (preview)'
            if presets:self.preset=presets[0]+' preview only'
            pressed=[n for n in KEYS if not word&(1<<INPUT.index(n))]
            return self.record(stamp,pressed,keys,turns)
        except (ValueError,TypeError) as ex:
            self.fault=str(ex)
            # No stale fields are presented as trustworthy after a fault.
            self.raw=None
            self.percent=None
            return self.record(stamp,(),(),())
    def record(self,stamp,pressed,new,turns):
        return dict(ms=stamp,raw=self.raw,percent=self.percent,pressed=list(pressed),
                    new=list(new),turns=list(turns),counts=list(self.counts),
                    camera=self.camera or 'None',preset=self.preset,page=PAGE_NAMES[self.nav],
                    fault=self.fault or '',gate='HOLD / never connected',
                    data='STALE / INVALID' if self.fault else 'SYNTHETIC')

class MemoryUART:
    """Byte strings in memory only; deliberately no hardware object."""
    def __init__(self):
        self.rx=b''
        self.frames=[]
    def read(self,n):
        result,self.rx=self.rx[:n],self.rx[n:]
        return result
    def write(self,data):
        self.frames.append(bytes(data))
        return len(data)

def panel_exercise(mode,page=0):
    """Run the real IR9 Panel parser against synthetic receipts."""
    if type(page)!=int or not 0<=page<3:raise ValueError('P5 page')
    if mode not in ('good','fragmented','wrong_page','missing','early','late_after_fault'):
        raise ValueError('panel scenario')
    uart=MemoryUART()
    panel=Panel(uart,wire_timing=True)
    rows=tuple(tuple(x for x in (label+' / HOLD','CAM2 PREVIEW','SYNTHETIC INPUT','NO CAMERA LINK','NO PRESET WRITE','NO HARDWARE')) for label in PAGE_NAMES)
    records=[]
    def step(t,delta=0,rx=b''):
        uart.rx+=rx
        accepted=panel.cycle(t,rows,delta)
        records.append(dict(ms=t,accepted=accepted,confirmed=panel.confirmed,
                            fault=panel.fail or '',frames=len(uart.frames)))
    step(0,page)
    reply=b'q'+(BASE+page).to_bytes(4,'little')+END
    safe=min(390,len(uart.frames[0])+len(reply)+20)
    if mode=='good':step(safe,rx=reply)
    elif mode=='fragmented':
        step(safe,rx=reply[:3]);step(safe+2,rx=reply[3:])
    elif mode=='wrong_page':
        step(safe,rx=b'q'+(BASE+(page+1)%3).to_bytes(4,'little')+END)
    elif mode=='early':step(1,rx=reply)
    else:
        step(651)
        if mode=='late_after_fault':step(652,rx=reply)
    return dict(mode=mode,records=records,first_frame=uart.frames[0].hex(' '),
                labels=list(rows[page]),status='HOLD / no camera link')

def profile_exercise(kind):
    p=profile5.factory()
    if kind=='duplicate':p[4][1][0]=p[4][0][0]
    elif kind=='public_ip':p[1]='8.8.8.8'
    elif kind=='bad_baud':p[2]=115200
    elif kind!='factory':raise ValueError('profile exercise')
    try:
        checked=profile5.check(copy.deepcopy(p))
        return dict(kind=kind,valid=True,detail='Schema valid, calibration absent. No setting saved.',profile=checked)
    except ValueError as ex:return dict(kind=kind,valid=False,detail=str(ex),profile=None)

def exercises():
    out={}
    s=Scanner()
    rows=[s.snapshot(0,IDLE,MID),s.snapshot(1,word_for('CAM2'),MID),
          s.snapshot(12,word_for('CAM2'),MID),s.snapshot(13,IDLE,MID),
          s.snapshot(24,IDLE,MID),s.snapshot(25,word_for('PRESET3'),MID),
          s.snapshot(36,word_for('PRESET3'),MID),s.snapshot(37,IDLE,(38000,32000,32000))]
    out['Camera and preset (preview only)']=rows
    s=Scanner()
    out['Menu encoder']= [s.snapshot(i,word_for(*names),MID) for i,names in
                          enumerate([(),('MENU_A',),('MENU_A','MENU_B'),('MENU_B',),()])]
    for label,stamp,w,axes,gate in (
        ('Spare witness broken',1,IDLE^(1<<INPUT.index('SPARE_TIE_HIGH')),MID,False),
        ('ADC out of envelope',1,IDLE,(65535,32000,32000),False),
        ('Missed scan',21,IDLE,MID,False),
        ('Invalid encoder transition',1,word_for('FOCUS_A','FOCUS_B'),MID,False),
        ('Unexpected gate',1,IDLE,MID,True)):
        s=Scanner()
        out[label]=[s.snapshot(0,IDLE,MID),s.snapshot(stamp,w,axes,gate),
                    s.snapshot(stamp+1,IDLE,MID)]
    return dict(scan=out,panel=[panel_exercise(kind) for kind in
                 ('good','fragmented','wrong_page','missing','early','late_after_fault')],
                 profiles=[profile_exercise(kind) for kind in ('factory','duplicate','public_ip','bad_baud')],
                 keys=list(KEYS))

def render(data):
    embedded=json.dumps(data,ensure_ascii=True).replace('<','\\u003c')
    return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>BANNA 1 | Disconnected commissioning lab</title>
<style>*{box-sizing:border-box}body{font:16px/1.5 system-ui;color:#e7edf2;background:#111c24;margin:0}main{max-width:1000px;margin:auto;padding:28px}h1{font-size:clamp(27px,4vw,42px);margin:8px 0}h2{margin-top:0}p,small{color:#bdcbd4}.hold{color:#ffd38a;border:1px solid #a76e33;padding:12px;border-radius:10px;background:#392719}.layout{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:20px}section{background:#1a2935;border:1px solid #3e5160;border-radius:12px;padding:20px}label{display:block;margin:10px 0 4px}select,input{width:100%;font:inherit;color:inherit;background:#10202c;border:1px solid #5e7180;border-radius:6px;padding:8px}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#0c1720;padding:10px;border-radius:7px;font-size:13px}.screen{max-width:400px;aspect-ratio:5/3;background:#b9c3c4;border:5px solid #07131b;padding:6px;display:grid;gap:4px;grid-template-rows:repeat(6,1fr);color:#101d26;font:600 clamp(11px,2vw,16px) monospace}.screen div{background:#eef3ef;padding:4px}.screen div:first-child{background:#152935;color:white}.bad{color:#ffbb9b}.ok{color:#8be0bb}@media(max-width:720px){.layout{grid-template-columns:1fr}main{padding:16px}}</style>
<main><small>IR9 source contract · owner learning supplement</small><h1>Disconnected commissioning lab</h1><p class="hold"><strong>HOLD.</strong> Synthetic data only. No hardware, network, serial, firmware upload or camera motion.</p><div class="layout">
<section><h2>Inspect input scans</h2><label for="case">Exercise</label><select id="case"></select><label for="step">Replay step</label><input id="step" type="range" min="0" value="0"><pre id="scan"></pre><p>Predict the next observation before moving the slider. Find why a GPIO or ADC value is not proof of a stopped camera.</p></section>
<section><h2>P5 display link</h2><label for="mode">Response scenario</label><select id="mode"></select><div class="screen" id="screen"></div><pre id="panel"></pre><details><summary>Raw synthetic UART frame</summary><pre id="frame"></pre></details></section>
<section><h2>Configuration review</h2><label for="profile">Example record</label><select id="profile"></select><pre id="configuration"></pre><p>No profile is written. A schema-valid profile is not calibrated or ready for deployment.</p></section>
<section><h2>Read → Do → Teach</h2><ol><li>Read the difference between a raw active-low bit and a debounced button event.</li><li>Replay the CAM2 exercise. Which sample becomes a new event?</li><li>Try the encoder and explain Gray-code phase order.</li><li>Compare a correct panel reply and a lost reply. Explain why neither verifies a physical stop.</li><li>Explain why a duplicate private IP or invalid port assignment must be rejected.</li></ol></section></div></main>
<script>const D=DATA;const q=id=>document.getElementById(id);function opt(el,keys){for(const k of keys){const o=document.createElement('option');o.value=o.textContent=k;el.append(o)}}opt(q('case'),Object.keys(D.scan));opt(q('mode'),D.panel.map(x=>x.mode));opt(q('profile'),D.profiles.map(x=>x.kind));
function scan(reset=false){let a=D.scan[q('case').value];q('step').max=a.length-1;if(reset)q('step').value=0;let v=a[+q('step').value];q('scan').textContent=JSON.stringify(v,null,2);q('scan').className=v.fault?'bad':'ok'}
function panel(){let a=D.panel.find(x=>x.mode===q('mode').value);let last=a.records.at(-1);q('screen').replaceChildren();for(let s of (last.fault?['HOST LINK LOST','--','--','--','--','--']:a.labels)){let e=document.createElement('div');e.textContent=s;q('screen').append(e)}q('panel').textContent=JSON.stringify(a.records,null,2);q('panel').className=last.fault?'bad':'ok';q('frame').textContent=a.first_frame}
function profile(){let a=D.profiles.find(x=>x.kind===q('profile').value);q('configuration').textContent=JSON.stringify(a,null,2);q('configuration').className=a.valid?'ok':'bad'}q('case').onchange=()=>scan(true);q('step').oninput=()=>scan();q('mode').onchange=panel;q('profile').onchange=profile;scan(true);panel();profile();</script></html>""".replace('DATA;',embedded+';')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=Path('Commissioning_Exercise.html'))
    args=parser.parse_args()
    args.out.write_text(render(exercises()),encoding='utf-8')
    print('Created disconnected exercise:',args.out)

if __name__=='__main__':main()
