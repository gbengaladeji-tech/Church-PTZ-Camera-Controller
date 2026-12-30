// Local, isolated browser simulation. No device access.
const {chromium}=require('playwright'),path=require('path'),{pathToFileURL}=require('url'),assert=require('assert/strict'),fs=require('fs');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME,headless:true});
 try{
 for(const width of [360,1280]){
  const t=await browser.newPage({viewport:{width,height:840}});t.setDefaultTimeout(3500);
  let external=0;const errors=[];
  t.on('pageerror',e=>errors.push(e.message));
  await t.route(/^https?:/,r=>{external++;return r.abort()});
  await t.goto(pathToFileURL(path.join(__dirname,'web/index.html')).href);
  await t.click('#demo');await t.waitForSelector('#name0');
  assert(await t.isDisabled('#save')&&await t.isDisabled('#reset'));
  assert(await t.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await t.fill('#name0','Platform');await t.fill('#ip0','192.168.55.13');await t.click('#verify');
  assert.match(await t.innerText('#summary'),/unique/);
  await t.fill('#ip0','192.168.55.35');await t.click('#verify');
  assert.match(await t.innerText('#summary'),/passed/);
  const [dl]=await Promise.all([t.waitForEvent('download'),t.click('#backup')]);
  const bytes=fs.readFileSync(await dl.path());
  assert.equal(JSON.parse(bytes).names[0],'Platform');
  await t.click('#undo');assert.equal(await t.inputValue('#name0'),'Camera 1');
  await t.setInputFiles('#file',{name:'test.json',mimeType:'application/json',buffer:bytes});
  await t.waitForFunction(()=>document.querySelector('#name0').value==='Platform');
  const test=await t.evaluate(()=>{
   const list=[v=>v[1]='127.0.0.1',v=>v[1]='192.168.01.2',v=>v[2]=115200,v=>v[3]=501,v=>v[4][1][0]=1,v=>v[4][1][1]=v[1],v=>v[4][1][2]=3,v=>v[4][1][3]=8,v=>v[5]=[[0,0,0]],v=>v[6][0]=34,v=>v[7][2]=101,v=>v[8][0]=50,v=>v[9][0]=12];
   for(const fn of list){let v=fixture()[0];fn(v);let rejected=false;try{restore(v)}catch(e){rejected=true}if(!rejected)throw Error('profile accepted')}
   for(const name of ['Camera 2','<test>','', 'x'.repeat(25)]){let v=defaults();v[0]=name;let rejected=false;try{labels(v)}catch(e){rejected=true}if(!rejected)throw Error('name accepted')}
   restore(fixture()[0]);return list.length+4
  });
  assert.equal(test,17);assert.equal(external,0);assert.deepEqual(errors,[]);
  console.log(width,'px PASS. Demo, disabled writes, duplicate IP, backup restore, undo, v5, 17 rejected inputs, zero remote requests.');
  await t.close()
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
