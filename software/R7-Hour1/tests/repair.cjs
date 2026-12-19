// Only run with the isolated test database.
const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const url='http://127.0.0.1:18773';
const api=async path=>(await fetch(url+'/api/'+path)).json();
(async()=>{
 assert.equal((await api('state')).mode,'sim');
 assert.equal((await api('draft')).steps.length,0);
 const browser=await chromium.launch({channel:'msedge',headless:true,args:['--enable-unsafe-swiftshader']});
 const p=await browser.newPage({viewport:{width:1350,height:975}});
 const errors=[];p.on('pageerror',e=>{errors.push(e.message);console.log(e.message)});
 p.on('console',m=>{if(m.type()==='error')console.log(m.text().slice(0,200))});
 const shot=name=>p.screenshot({path:'.tools/'+name+'.png'});
 try{
  await p.goto(url);await p.waitForSelector('#loading',{state:'hidden'});
  if((await api('state')).fault){await p.click('#stopBtn');await p.waitForTimeout(600)}
  await shot('ready');await p.click('#repair');await p.waitForSelector('#activity');
  for(const [name,part] of [['slide','Slide key out'],['slideIn','Slide key into'],['lift','Lift cover'],['red','Grip hub'],['nest','Seat gear'],['green','Grip hub'],['fit','Seat gear']]){
    await p.waitForFunction(t=>document.getElementById('phase').textContent.includes(t),part,{timeout:28000});
    await p.waitForTimeout(245);await shot(name);console.log(name,(await api('state')).stage)
  }
  await p.waitForFunction(()=>+document.querySelector('#total').textContent===18,null,{timeout:48000});
  const s=await api('state');console.log('Complete:',s);
  assert.equal(s.lid,'case');assert.equal(s.worn,'nest');assert.equal(s.donor,'motor');
  assert.deepEqual(s.places,['case','case']);assert(!s.fault);
  await shot('done');await p.setViewportSize({width:390,height:840});
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  assert.deepEqual(errors,[]);
 }catch(e){console.log(await api('state'));await shot('oops');throw e}
 finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})