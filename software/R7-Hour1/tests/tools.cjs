// Only run against the disposable simulator with an empty draft.
const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const root='http://127.0.0.1:'+(process.env.R7_TEST_PORT||18771);
const api=async endpoint=>(await fetch(root+'/api/'+endpoint)).json();
(async()=>{
 assert.equal((await api('state')).mode,'sim');
 assert.equal((await api('draft')).steps.length,0,'Use an isolated test database');
 const browser=await chromium.launch({channel:'msedge',headless:true,args:['--enable-unsafe-swiftshader']});
 const p=await browser.newPage({viewport:{width:1440,height:940}});
 let errors=[];
 p.on('pageerror',e=>errors.push(e.message));
 try {
  await p.goto(root);
  await p.waitForSelector('#loading',{state:'hidden'});
  p.setDefaultTimeout(9500);
  let n=0;
  async function move(selector){
    await p.click(selector);
    await p.waitForFunction(n=>Number(document.querySelector('#total').textContent)===n,++n);
    const s=await api('state');
    assert(!s.busy&&!s.fault);
    console.log(selector,s.tool,s.screws,s.shift);
    return s
  }
  if((await api('state')).fault){await p.click('#stopBtn');await p.waitForTimeout(600)}
  assert(await p.isEnabled('#unscrew'));
  assert.equal((await move('#drop')).tool,'none');
  assert.equal((await move('#takeGripper')).tool,'gripper');
  assert(await p.isDisabled('[data-move=loosen]'));
  await move('#drop');await move('#takeDriver');

  await p.click('#look');
  assert.deepEqual((await move('#unscrew')).screws,[1,0]);
  assert(await p.isDisabled('#drop'));
  await move('#bin');
  await p.click('#targetB');
  await p.screenshot({path:'.tools/motor.png',fullPage:true});
  assert.deepEqual((await move('#unscrew')).screws,[1,1]);
  await move('#bin');
  await move('#drop');await move('#takeGripper');
  await move('#pick');await move('#park');await move('#pick');await move('#replace');
  await move('#drop');await move('#takeDriver');
  await move('#screw');await p.click('#targetA');
  assert.deepEqual((await move('#screw')).screws,[0,0]);
  await p.click('#finish');await p.fill('#name','Test the two screws');
  await p.fill('#label4','Loosen first screw');await p.click('[type=submit]');
  await p.waitForFunction(()=>document.querySelector('#total').textContent==='0');
  const routine=(await api('routines'))[0];
  assert.equal(routine.steps[4].label,'Loosen first screw');
  assert(routine.steps.every(s=>s.frames.length>2));
  await p.click('#library');await p.getByText('Preview',{exact:true}).first().click();
  await p.waitForTimeout(2600);await p.click('#closePreview');
  await p.setViewportSize({width:375,height:812});
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  assert.deepEqual(errors,[]);console.log('Tool workflow passed');
 } catch(e){console.log(await api('state'));await p.screenshot({path:'.tools/tool-error.png',fullPage:true});throw e}
 finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
