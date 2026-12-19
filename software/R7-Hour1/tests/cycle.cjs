// Disposable simulator only. Never use the operator's port or database.
const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const url='http://127.0.0.1:'+(process.env.R7_TEST_PORT||18772);
const api=async path=>(await fetch(url+'/api/'+path)).json();
(async()=>{
 assert.equal((await api('state')).mode,'sim');
 assert.equal((await api('draft')).steps.length,0);
 const browser=await chromium.launch({channel:'msedge',headless:true,args:['--enable-unsafe-swiftshader']});
 const p=await browser.newPage({viewport:{width:1400,height:935}});
 const errors=[];p.on('pageerror',e=>{errors.push(e.message);console.log(e.message)});
 p.on('console',m=>{if(m.type()==='error') console.log(m.text().slice(0,200))});
 const shot=name=>p.screenshot({path:'.tools/'+name+'.png',fullPage:true});
 try{
  await p.goto(url);await p.waitForSelector('#loading',{state:'hidden',timeout:12000});
  if((await api('state')).fault){await p.click('#stopBtn');await p.waitForTimeout(600)}
  await shot('ready');
  await p.click('#strip');await p.waitForSelector('#activity');
  for(const [name,part] of [['engage','Back out'],['pickup','Lift screw'],['tray','Lower over tray'],['lid','Lift cover']]){
    await p.waitForFunction(t=>document.getElementById('phase').textContent.includes(t),part);
    await p.waitForTimeout(230);await shot(name)
  }
  const wait=async n=>p.waitForFunction(n=>+document.querySelector('#total').textContent===n,n,{timeout:45000});
  await wait(8);let s=await api('state');console.log('Open:',s);
  assert.equal(s.lid,'pad');assert.deepEqual(s.places,['tray','tray']);await shot('open');
  await p.click('#build');await wait(14);s=await api('state');console.log('Closed:',s);
  assert.equal(s.lid,'case');assert.deepEqual(s.places,['case','case']);
  await p.click('#finish');await p.fill('#name','Round trip');await p.click('[type=submit]');await wait(0);
  await p.setViewportSize({width:390,height:840});await shot('mobile');
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  assert.deepEqual(errors,[]);
 }catch(e){console.log(await api('state'));await shot('oops');throw e}
 finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})