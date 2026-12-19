const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
require('node:fs').mkdirSync('.tools',{recursive:true});
const root='http://127.0.0.1:'+(process.env.R7_TEST_PORT || 18771);
const api=async endpoint=>(await fetch(root+'/api/'+endpoint)).json();
const wait=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{
 assert.equal((await api('state')).mode,'sim');
 assert(!(await api('draft')).steps.length,'Use a dedicated simulator with an empty draft');
 const b=await chromium.launch({channel:'msedge',headless:true,args:['--enable-unsafe-swiftshader']});
 const p=await b.newPage({viewport:{width:1440,height:900}});
 let errors=[];
 p.on('pageerror',e=>{errors.push(e.message);console.log(e)});
 p.on('console',m=>{if(m.type()==='error') console.log(m.text().slice(0,160))});
 p.setDefaultTimeout(6500);
 try{
  await p.goto(root,{waitUntil:'domcontentloaded',timeout:30000});
  await p.waitForSelector('#loading',{state:'hidden',timeout:40000});
  await wait(700);
  if ((await api('state')).fault) {await p.click('#stopBtn');await wait(600)}
  await p.screenshot({path:'.tools/desktop.png',fullPage:true});
  const steps=async n=>p.waitForFunction(n=>Number(document.querySelector('#total').textContent)===n,n);
  await p.click('[data-move="loosen"]');await steps(1);
  assert((await api('state')).spinSteps<0);
  await p.keyboard.press('ArrowRight');await steps(2);
  await p.click('[data-move="up"]');await steps(3);
  await p.click('#assist');await steps(4);
  await p.keyboard.down('e');await wait(1250);await p.keyboard.up('e');await wait(600);await steps(5);
  await p.screenshot({path:'.tools/moves.png',fullPage:true});
  const draft=await api('draft');assert(draft.steps[4].parts>1);
  await p.click('#finish');await p.fill('#name','Motor service');await p.fill('#label0','Back out first screw');
  await p.screenshot({path:'.tools/finish.png'});
  await p.click('button[type=submit]');await steps(0);
  const saved=(await api('routines'))[0];
  assert.equal(saved.name,'Motor service');assert.equal(saved.steps[0].label,'Back out first screw');
  await p.click('#library');await p.getByRole('button',{name:'Preview',exact:true}).first().click();await wait(450);await p.click('#closePreview');
  await p.keyboard.press('Escape');await wait(650);assert((await api('state')).fault);
  await p.click('#stopBtn');await wait(600);assert(!(await api('state')).fault);
  await p.setViewportSize({width:390,height:844});await wait(550);
  await p.screenshot({path:'.tools/mobile.png',fullPage:true});
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  assert.deepEqual(errors,[]);console.log('Arcade test passed',saved.steps.map(x=>[x.label,x.parts]));
 }catch(e){console.log(await api('state'),await api('draft'));await p.screenshot({path:'.tools/error.png',fullPage:true});throw e}finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
