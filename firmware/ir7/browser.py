"""Run actual DIAG5 request parser, dispatcher and page against a local socket double."""
from pathlib import Path
import sys,io,json,os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'src/firmware'))
import service5 as s,profile5 as p,webpage
assert (root/'web/index.html').read_bytes()==webpage.CONTENT
class Stream(io.BytesIO):
    def recv(self,n):return self.read(min(n,96))
s.status=lambda:['DIAG8.1','W55RP20 test double',0,48000,[12345,32111,17654],'7fffffffffff',[]]
host='192.168.55.2';url='http://'+host+'/'
key='a'*32
staged=[]
def intercept(route):
    r=route.request
    headers=r.all_headers();headers['host']=host
    if r.post_data_buffer:headers.setdefault('content-length',str(len(r.post_data_buffer)))
    raw=(r.method+' /'+r.url[len(url):]+' HTTP/1.1\r\n'+''.join(k+': '+v+'\r\n' for k,v in headers.items())+'\r\n').encode()+(r.post_data_buffer or b'')
    c=Stream(raw);req=s.request(c)
    try:
        kind,body,change=s.dispatch(req,key.encode(),host.encode(),p.factory(),'fixture')
        if change:staged.append(change)
        out=Stream();s.reply(out,kind,body)
        head,b=out.getvalue().split(b'\r\n\r\n',1)
        h=dict(x.split(': ',1) for x in head.decode().split('\r\n')[1:])
        assert int(h['Content-Length'])==len(b)
        route.fulfill(status=200,headers=h,body=b)
    except ValueError:route.fulfill(status=400,body='Rejected')
def check(tab,expr):
    for _ in range(100):
        if tab.evaluate(expr):return
        tab.wait_for_timeout(25)
    raise AssertionError((expr,tab.locator("#msg").text_content()))
with sync_playwright() as a:
    browser=a.chromium.launch(executable_path=os.getenv('CHROME','/usr/bin/chromium'),args=['--no-sandbox'])
    for w in (360,1280):
        tab=browser.new_page(viewport={'width':w,'height':850});tab.set_default_timeout(4000)
        tab.route('**/*',intercept);tab.on('dialog',lambda d:d.accept())
        tab.goto(url);tab.fill('#key','x'*32);tab.click('#login');check(tab,"msg.textContent.includes('Rejected')")
        tab.fill('#key',key);tab.click('#login');tab.wait_for_selector('#axes button')
        assert tab.evaluate('document.documentElement.scrollWidth<=innerWidth')
        tab.locator('#axes button').first.click();check(tab,"a00.value=='12345'")
        check(tab,"drift.textContent.includes('samples 2')")
        assert '0 / 0 / 0' in tab.locator('#drift').inner_text()
        tab.fill('#a00','');tab.fill('#s0','17')
        with tab.expect_download() as result:tab.click('#backup')
        body=result.value.path().read_bytes()
        tab.fill('#s0','21')
        tab.set_input_files('#file',{'name':'copy.json','mimeType':'application/json','buffer':body})
        check(tab,"s0.value=='17'")
        tab.fill('#ip0',host);tab.click('#save');check(tab,"msg.textContent.includes('Rejected')")
        tab.fill('#ip0','192.168.55.11');tab.click('#verify');check(tab,"summary.textContent.includes('DIAG8.1 software TX locked')")
        tab.fill('#ip0','192.168.55.11');tab.click('#save');check(tab,"msg.textContent.includes('USB confirmation')")
        assert staged[-1][8][0]==17
        tab.fill('#key',key);tab.click('#login');tab.wait_for_selector('#reset');tab.click('#reset')
        check(tab,"msg.textContent.includes('USB confirmation')")
        assert staged[-1]==p.factory()
        print('PASS',w,'px, authentication, no overflow, ADC, export, restore, rejection, stage, reset')
        tab.close()
    browser.close()
