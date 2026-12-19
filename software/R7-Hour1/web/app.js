const $=id=>document.getElementById(id);
const paths={
  play:'M6 4l13 8-13 8z',
  help:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M9 9a3 3 0 1 1 5 2c-1 1-2 1-2 3 M12 17v.2',
  folder:'M2 7V5q0-1 2-1h5l3 3h8q2 0 2 2v9q0 2-2 2H4q-2 0-2-2z M2 10h20',
  stop:'M6 5h12q1 0 1 1v12q0 1-1 1H6q-1 0-1-1V6q0-1 1-1',
  game:'M8 6h8q4 0 5 5l1 6q0 5-5 1l-2-2H9l-2 2q-5 4-5-1l1-6q1-5 5-5z M6 11h4 M8 9v4 M15 12h.1 M18 10h.1',
  route:'M7 6a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0 M7 6h10a3 3 0 0 1 0 6H7a3 3 0 0 0 0 6h10 M22 18a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0',
  focus:'M3 8V3h5 M16 3h5v5 M21 16v5h-5 M8 21H3v-5 M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0',
  expand:'M4 9V4h5 M4 4l6 6 M15 20h5v-5 M20 20l-6-6',
  orbit:'M4 16c-4-1-2-6 6-9s14-2 12 2c-1 3-9 7-15 7l3-3 M7 16l3 3',
  driver:'M12 8l5-5q2-2 4 0t0 4l-5 5q-2 1-4-1t0-3z M12 12l-7 7 M6 20l-3 2-1-1 2-3',
  up:'M12 20V4 M4 12l8-8 8 8',down:'M12 4v16 M4 12l8 8 8-8',left:'M20 12H4 M12 4l-8 8 8 8',right:'M4 12h16 M12 4l8 8-8 8',
  cw:'M20 10a8 8 0 1 0-1 7 M20 4v6h-6',ccw:'M4 10a8 8 0 1 1 1 7 M4 4v6h6',
  home:'M3 11l9-8 9 8 M5 10v11h5v-7h4v7h5V10',
  settings:'M3 7h4m5 0h9M3 17h10m5 0h3 M12 7a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0 M18 17a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0',
  flag:'M5 22V4q4-3 8 0t8 0v11q-4 3-8 0t-8 0',
  close:'M6 6l12 12 M18 6L6 18', mic:'M9 5a3 3 0 1 1 6 0v7a3 3 0 0 1-6 0z M5 10v2a7 7 0 0 0 14 0v-2 M12 19v3'
};
function icon(key){
 const i=document.createElement('i');
 i.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.9" fill="'+(key==='stop'?'currentColor':'none')+'"><path d="'+paths[key]+'"/></svg>';return i
}
document.querySelectorAll('[data-icon]').forEach(i=>i.replaceWith(icon(i.dataset.icon)));
function node(tag,text,cls){const e=document.createElement(tag);e.textContent=text;if(cls)e.className=cls;return e}
function button(text,action,cls){const b=node('button',text,cls);b.type='button';b.onclick=action;return b}
let toastTimer;
function notify(msg){
 if($('dialog').open){$('alert').textContent=msg;return}
 $('toast').textContent=msg;$('toast').hidden=false;
 clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').hidden=true,3200);
}
const tab=crypto.randomUUID(), headers={'X-R7':'1','X-R7-Tab':tab,'Content-Type':'application/json'};
async function api(path,body,extra={}){
 const res=await fetch('/api/'+path,{method:body?'POST':'GET',headers:{...headers,...extra},
  body:body?JSON.stringify(body):undefined,cache:'no-store',signal:AbortSignal.timeout(2400)});
 const data=await res.json();
 if(!res.ok)throw new Error(typeof data.detail==='string'?data.detail:'Check the names and try again.');
 return data
}
function message(e){
 const s=e.message||'';
 if(/network|fetch|timeout|abort/i.test(s))return 'Lost connection. Check that the console is running.';
 if(/range|limit/.test(s))return 'That’s as far as it goes. Try the other direction.';
 if(/refused/.test(s))return 'The controller blocked that move. Check the tool and travel limits.';
 if(/lease/.test(s))return 'The connection paused. Reset the simulator to continue.';
 return s
}
let view,state,owner=false,flight=false,epoch=0,held,heartbeat=0,preview=null,draft={version:-1,steps:[]},saving=false,drawer='',speech;
const buttons=[...document.querySelectorAll('[data-move]')];
const moves={left:[0,-1],right:[0,1],up:[1,1],down:[1,-1],loosen:[2,-1],tighten:[2,1]};
const keys={arrowleft:'left',arrowright:'right',arrowup:'up',arrowdown:'down',a:'left',d:'right',w:'up',s:'down',q:'loosen',e:'tighten'};
const sizes={small:[8,2,8],normal:[40,10,40],large:[64,15,64]};
let size='normal',lastUpdate=0;
const sim=()=>state?.mode==='sim';
const driver=()=> (!state?.tool||state.tool==='driver')&&(state?.switches&12)===12;
let selected=0;
const target=()=>selected?'b':'a';
const jobButtons=[...document.querySelectorAll('[data-job]')];
for(const b of jobButtons)b.onclick=()=>run(b.dataset.job);
$('align').onclick=()=>run('adjust_jig');
$('screw').onclick=()=>run('screw_'+target());
$('unscrew').onclick=()=>run('unscrew_'+target());
$('repair').onclick=()=>run(state.donor==='motor'?'reset':'auto_repair');
$('strip').onclick=()=>run('auto_strip');
$('build').onclick=()=>run('auto_build');
$('cancelJob').onclick=stop;
function showPart(kind){
 view?.focusMotor(kind);
 $('stage').scrollIntoView({block:'nearest'})
}
$('look').onclick=()=>showPart('motor');
$('trayView').onclick=()=>showPart('tray');
$('coverView').onclick=()=>showPart('cover');
const targets=[$('targetA'),$('targetB')];
targets.forEach((b,i)=>b.onclick=()=>{selected=i;render()});
const carrying=()=>state?.places?.includes('bit')||state?.lid==='held';
let lastShot='';
function renderJobs(){
 const visible=sim()&&!!state.places;
 $('jobs').hidden=$('auto').hidden=!visible;
 $('activity').hidden=!visible||!state?.stage||!!preview;
 if(!visible)return;
 const blocked=!!(locked()||state.busy||held), aligned=state.shift>21.15;
 const part=state.places[selected], heldIndex=state.places.indexOf('bit');
 const assembled=state.places.every(p=>p==='case')&&state.lid==='case';
 const clear=state.places.every(p=>p==='tray'),gripper=state.tool==='gripper';
 const stage=state.stage;
 if(stage){
   const op=stage.action;
   if(op.endsWith('_b'))selected=1;
   if(op.endsWith('_a'))selected=0;
   $('progress').textContent=stage.step+' / '+stage.count+' · '+stage.title;
   $('phase').textContent=stage.phase;
   const dock=['take_gripper','take_driver','drop_tool'].includes(op);
   const slide=/Slide|Lock wrist|Unlock|receiver|Rest tool|Lift clear/.test(stage.phase);
   const shot=dock?(slide?(state.yawSteps>0?'driverDock':'gripDock'):'dock'):
    op.endsWith('_gear')?(stage.phase.startsWith('Move to')?'travel':
      ({remove_gear:'worn',park_gear:'nest',take_gear:'donor',install_gear:'worn'})[op]):
    op.includes('cover')?'cover':
    op==='drop_screw'||/tray|Pick up screw|Hold screw|Lift screw/.test(stage.phase)?'tray':'motor';
   if(lastShot!==shot&&view&&$('follow').checked){
    if(!lastShot)$('stage').scrollIntoView({block:'nearest'});
    view.focusMotor(shot);lastShot=shot
   }
 }else lastShot='';
 $('mounted').textContent={none:'Empty',driver:'Screwdriver',gripper:'Gripper'}[state.tool];
 $('dockHint').textContent=state.lid==='held'?'Cover in hand. Drop it on the pad or put it back.':
   clear&&!gripper?'Switch to the gripper to pick up the cover.':
   state.lid==='pad'?'Housing on the teal pad.':heldIndex>=0?'Drop the screw before changing tools.':
   state.tool==='none'?'Choose a tool to pick up.':'Drop the current tool before taking another.';
 $('drop').disabled=blocked||carrying()||state.tool==='none';
 $('takeDriver').disabled=$('takeGripper').disabled=blocked||state.tool!=='none';
 const fixed=state.donor==='motor';
 $('repair').disabled=blocked||!aligned||fixed&&!assembled;
 $('repair').querySelector('span').textContent=fixed&&!stage?'Load fresh motors':'Repair motor';
 $('repair').querySelector('small').textContent=fixed&&!stage?'Reset demo':'Replace gear';
 const status=state.worn==='held'?'Red gear on gripper':state.worn==='nest'?'Red gear in nest':'Red gear in motor';
 $('gearStatus').textContent=status+' · '+(fixed?'Green gear fitted':state.donor==='held'?'Green gear on gripper':'Green gear in donor');
 $('strip').disabled=blocked||!aligned||state.lid==='pad';
 $('build').disabled=blocked||!aligned||assembled;
 $('pick').disabled=blocked||!clear||!gripper||carrying();
 $('park').disabled=$('replace').disabled=blocked||state.lid!=='held';
 $('bin').disabled=blocked||heldIndex<0;
 $('bin').textContent=heldIndex<0?'Drop screw in tray':'Drop '+ 'AB'[heldIndex]+' in tray';
 targets.forEach((b,i)=>{
   b.setAttribute('aria-pressed',i===selected);
   b.querySelector('span').textContent=state.screws[i]>0&&state.screws[i]<1?'Turning':
    {case:'In motor',bit:'On bit',tray:'In tray'}[state.places[i]];
   b.disabled=!!(state.automatic||preview);
 });
 $('reach').textContent=state.fault?'Stopped':!aligned?'Out of reach':state.lid==='pad'?'Open':clear?'Screws out':'Aligned';
 $('reach').classList.toggle('ok',aligned&&!state.fault);
 $('reachHint').textContent=state.fault?'Reset to start again.':!aligned?'Choose the aligned position before starting.':
   heldIndex>=0?'Screw '+ 'AB'[heldIndex]+' is on the bit. Drop it into the tray.':state.lid!=='case'?'Replace the cover before installing screws.':
   clear?'Both screws are in the tray.':!driver()?'Take the screwdriver to work on the motor.':'Select A or B. Unscrew lifts it out on the bit.';
 $('align').hidden=aligned;$('align').disabled=blocked;
 const disable=blocked||!aligned||!driver()||state.lid!=='case';
 $('screw').disabled=disable||part==='case'||(heldIndex>=0&&heldIndex!==selected);
 $('unscrew').disabled=disable||part!=='case'||heldIndex>=0;
}
const locked=()=>!state?.online||state.fault||state.readOnly||preview||saving||(!sim()&&!state.armed)||(state.armed&&!owner);
const needsLevel=()=>sim()&&state.liftUs!==1500;
const toolMissing=()=>sim()&&!driver();
const hardStop=()=>!state?.online||state.readOnly||(!sim()&&!state.ready);
function updateView(){
 if(!view||preview||!sim()||!state.online)return;
 const key=[state.yawSteps,state.liftUs,state.spinSteps,state.switches,state.tool,state.shift,state.screws,state.places,state.lid,state.grip,state.fall,state.turns,state.worn,state.donor,state.wide,selected].join('/');
 if(view.pose!==key){view.pose=key;view.update({...state,selected})}
}
function render(){
 const live=state?.online;
 document.body.classList.toggle('offline',!live);
 document.body.classList.toggle('running',!!state?.armed);
 if(live&&!sim()){
  const labels=document.querySelectorAll('.pair strong');
  labels[0].textContent='Spin ?';labels[1].textContent='Spin +';
  buttons.filter(b=>moves[b.dataset.move][0]===2).forEach((b,i)=>{
    b.title=labels[i].textContent;b.setAttribute('aria-label',b.title)
  });
 }
 $('mode').textContent=preview?'Preview':!live?'Disconnected':sim()?'Simulator':state.readOnly?'Board monitor':'Physical arm';
 $('toolText').textContent=!live?'Waiting for connection':!sim()?'Reference model only':driver()?'Screwdriver ready':state.tool==='gripper'?'Gripper attached':state.tool==='none'?'No tool attached':'Check screwdriver';
 renderJobs();
 $('boardControls').hidden=!live||sim();
 $('enable').hidden=!live||state.armed||!state.ready||state.readOnly||state.fault;
 $('boardText').textContent=state?.readOnly?'Read-only. Movement is disabled.':state?.ready?'Unloaded bench only. Keep hands clear.':'Movement is locked until calibration.';
 $('stopBtn').disabled=hardStop()&&!preview;
 $('stopBtn').lastChild.textContent=state?.fault&&sim()?'Reset':'Stop';
 $('homeBtn').disabled=!!locked()||carrying()||state.busy||(!sim()&&!state.homeReady);
 $('finish').disabled=!!(saving||preview||state?.busy||held||state?.recording);
 $('clear').hidden=!draft.steps.length;
 $('clear').disabled=!!(saving||preview||state?.busy||held);
 for(const b of buttons){
  const axis=moves[b.dataset.move][0];
  b.disabled=!!(locked()||carrying()||state.automatic||(!sim()&&state.busy)||(axis===2&&toolMissing())||(axis===0&&needsLevel()&&!held));
 }
 let hint=sim()?'Tap to move. Hold to keep going.':'Choose one move at a time.';
 let assist='',action;
 if(preview)hint='Preview only. The arm stays where it is.';
 else if(!live)hint='Waiting for the controller…';
 else if(state.fault)hint=sim()?(state.state==='stopped'?'Stopped. Reset to continue.':'Movement paused. Reset to continue.'):'Isolate the drives and inspect the arm.';
 else if(state.armed&&!owner)hint='Another tab is in control. Stop to end its session.';
 else if(state.readOnly)hint='Use the board monitor to check switches.';
 else if(state.automatic)hint=state.state+'…';
 else if(carrying())hint=state.lid==='held'?'Choose Drop housing or Refit housing.':'Choose Drop screw in tray.';
 else if(toolMissing()&&state.tool==='driver'){hint='Check the screwdriver connection.';assist='Fit screwdriver';action='fit'}
 else if(state.lid==='pad')hint='Motor open. Choose Reassemble to put it back together.';
 else if(toolMissing()&&!needsLevel())hint=state.tool==='gripper'?'Drop the gripper to take the screwdriver.':'Choose a tool at the dock below.';
 else if(needsLevel()&&!state.busy){hint='Level the arm to turn sideways.';assist='Level arm';action='level'}
 else if(state.busy)hint=state.state.startsWith('homing')?'Returning home…':state.state==='levelling'?'Levelling the arm…':'Moving…';
 $('hint').textContent=hint;
 $('homeBtn').title=sim()?'Return the arm to its starting position':'Requires measured homing settings';
 $('assist').hidden=!assist;$('assist').textContent=assist;$('assist').onclick=()=>run(action);
 if(drawer==='settings')updateSettings();
 updateView()
}
let draftRequest=0;
async function loadDraft(){
 const token=++draftRequest;
 const next=await api('draft');if(token!==draftRequest)return;
 draft=next;$('total').textContent=draft.steps.length;
 $('empty').hidden=!!draft.steps.length;$('caption').hidden=!draft.steps.length;
 const row=$('steps');row.replaceChildren();
 draft.steps.forEach((s,i)=>{
  const key=s.op.startsWith('unscrew')?'ccw':s.op.startsWith('screw')?'cw':s.op.includes('jig')?'focus':s.op.includes('_')?'driver':s.op==='home'?'home':s.op==='level'?'focus':[['left','right'],['down','up'],['ccw','cw']][s.axis][+(s.delta>0)];
  const t=node('div','','tile');t.append(node('small',String(i+1)),icon(key),node('span',s.label));row.append(t)
 });
 row.scrollLeft=row.scrollWidth;render()
}
function accept(data,op){
 if(!data.armed||!data.online||data.boot!==state?.boot)owner=false;
 if(op==='arm'&&data.armed)owner=true;
 state=data;lastUpdate=performance.now();
 if(state.fault||!state.online)release();
 if(state.revision!=null&&state.revision!==draft.version)loadDraft().catch(e=>notify(message(e)));
 render()
}
async function exchange(op,params={},gesture=''){
 const ticket=epoch;
 const data=op==='poll'?await api('state'):await api('command',{op,boot:state.boot,seq:state.seq+1,...params},{'X-R7-Gesture':gesture});
 if(ticket!==epoch)return false;
 if(op==='arm'||op==='pulse')heartbeat=performance.now();
 accept(data,op);return true
}
let queued=null;
function run(op,params={},group=''){
 if(queued||!state?.online||preview||saving)return;
 if(state.busy&&op!=='switch'){notify('Wait for this move to finish.');return}
 queued={op,params,group};pump()
}
async function pump(){
 if(flight)return;
 const ticket=epoch;
 flight=true;
 try{
   if(owner&&state?.armed&&performance.now()-heartbeat>300)await exchange('pulse');
   else if(queued){
     const {op,params,group}=queued;queued=null;
     if(sim()&&!state.armed&&(['jog','home','level'].includes(op)||op.includes('_'))){
       if(!await exchange('arm')||!owner)return;
     }
     if(ticket===epoch)await exchange(op,params,group)
   }else await exchange('poll')
 }catch(e){
   if(ticket!==epoch)return;
   release();queued=null;
   if(/fetch|network|timeout|abort/i.test(e.message)||performance.now()-lastUpdate>1300){
    owner=false;state={...state,online:false};render()
   }else notify(message(e));
   try{if(ticket===epoch)await exchange('poll')}catch{}
 }finally{
   if(ticket===epoch){
     flight=false;
     if(held&&sim()&&!state?.busy&&!queued&&performance.now()-held.start>340&&!locked())jog(held);
     schedule()
   }
 }
}
let timer;
function schedule(){
 clearTimeout(timer);
 timer=setTimeout(pump,queued?0:state?.busy||held?55:state?.armed?150:450)
}
function stop(){
 if(preview){endPreview();return}
 if(hardStop())return;
 if(sim()&&state.fault){run('reset');return}
 release();queued=null;owner=false;epoch++;flight=true;clearTimeout(timer);
 exchange('stop').catch(e=>notify('Stop was not confirmed. '+message(e))).finally(()=>{flight=false;schedule()})
}
function jog(h){
 h.repeated=!!h.sent;h.sent=true;
 const [axis,dir]=moves[h.move];run('jog',{axis,delta:dir*sizes[size][axis]},h.id)
}
function press(move,key){
 if(held||carrying()||preview||$('dialog').open||locked()||state.busy||queued)return;
 if(moves[move][0]===0&&needsLevel()){notify('Choose Level arm first.');return}
 if(moves[move][0]===2&&toolMissing()){notify('Take the screwdriver at the tool dock first.');return}
 const btn=buttons.find(b=>b.dataset.move===move);
 held={move,btn,key,start:performance.now(),id:crypto.randomUUID()};
 btn.classList.add('pressed');jog(held)
}
function release(){
 // Never start a delayed repeat after the operator releases the button.
 if(held && queued?.group===held.id && held.repeated) queued=null;
 held?.btn.classList.remove('pressed');held=null
}
for(const b of buttons){
 b.onpointerdown=e=>{if(!e.isPrimary||e.button!==0)return;b.setPointerCapture(e.pointerId);press(b.dataset.move,e.pointerId)};
 b.onpointerup=b.onpointercancel=b.onlostpointercapture=e=>{if(held?.key===e.pointerId)release()};
 b.onclick=e=>{if(e.detail===0){press(b.dataset.move,'click');release()}};
 b.oncontextmenu=e=>e.preventDefault()
}
window.addEventListener('keydown',e=>{
 if(e.key==='Escape'&&(!sim()&&state?.armed||!$('dialog').open)){
  e.preventDefault();if(!e.repeat&&!state?.fault)stop();return
 }
 if($('dialog').open||e.target.type==='range'||e.ctrlKey||e.metaKey||e.altKey)return;
 const key=e.key.toLowerCase();if(keys[key]){e.preventDefault();if(!e.repeat)press(keys[key],key)}
});
window.addEventListener('keyup',e=>{if(held?.key===e.key.toLowerCase())release()});
window.addEventListener('blur',release);
document.addEventListener('visibilitychange',()=>{if(document.hidden){release();queued=null;if(owner&&!sim())stop()}});
$('stopBtn').onclick=stop;
$('homeBtn').onclick=()=>run('home');
$('enable').onclick=()=>{if(!sim()&&confirm('Enabling the physical arm starts the lift servo immediately. Is it supported, unloaded and clear?'))run('arm')};
$('size').onclick=e=>{if(e.target.dataset.size){size=e.target.dataset.size;for(const b of $('size').children)b.setAttribute('aria-pressed',b===e.target)}};
$('resetView').onclick=()=>view?.reset();
$('expand').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await $('stage').requestFullscreen()}catch{notify('Use two fingers to zoom the model.')}};

function openDialog(type,title){
 release();drawer=type;$('dialogTitle').textContent=title;$('body').replaceChildren();$('alert').textContent='';
 if(!$('dialog').open)$('dialog').showModal();
 return $('body')
}
function closeDialog(){speech?.abort();speech=null;$('dialog').close();drawer=''}
$('close').onclick=closeDialog;
$('dialog').oncancel=e=>{e.preventDefault();if(!saving)closeDialog()};
$('help').onclick=()=>{
 const body=openDialog('help','How to play');
 const info=[
 ['Move the arm', 'Use the purple arrows, your keyboard arrows or W A S D. Up raises the arm. Down lowers it. In the simulator, choose Level arm before turning sideways.'],
 ['Turn the screwdriver',sim()?'Press Q to loosen or E to tighten. The screwdriver starts attached. Each press turns it a little.':'Use Q or E for a single turn increment. Confirm the direction on the unloaded bench first.'],
 ...(sim()?[
 ['Change tools','Drop tool returns the current tool to its stand. Then take the gripper or screwdriver. The second driver stand is beyond the simulated turn limit.'],
 ['Repair a motor','Repair motor opens the upper housing, parks the red gear, installs the green gear from the open second motor, and puts the first motor back together. Load fresh motors restarts the demo and keeps your draft.'],
 ['Run the demo','Select Disassemble to remove both screws, change tools and place the cover on the teal pad. Reassemble runs the reverse process. Stop cancels the job. Reset loads a fresh motor. This is a simulation with assumed magnetic pickup and a modeled housing.'],
 ['Work by hand','Select A or B, Unscrew, then Drop screw in tray. Repeat for the other screw. Drop the screwdriver, take the gripper, pick up the cover and drop it. Free spin only rotates the bit.']
 ]:[]),
 ['Make a routine','Completed moves appear under Your steps. Hold a button in the simulator to record a longer move. Choose Finish to name each step and save the routine on this computer.'],
 ['Stop movement','Press Stop or Escape. Reset restarts the simulator and keeps your recorded steps. On a physical arm, use independent emergency isolation. The website relies on Wi-Fi.']
 ];
 for(const [t,d] of info)body.append(node('h3',t),node('p',d))
};
$('settings').onclick=()=>{
 const body=openDialog('settings','Arm settings');
 body.append(node('p',sim()?'Test the virtual switches here. Opening the tool switches while the screwdriver turns will stop the simulator.':'Switches are read from the controller. Position values are commands, not measurements.'));
 ['Base limit','Lift limit','Tool attached','Tool identified'].forEach((n,i)=>{
   const row=node('div','','item'),b=button('',()=>run('switch',{bit:i}));
   b.id='bit'+i;row.append(node('div',n),b);body.append(row)
 });
 if(sim()&&state.places){
  const slider=node('input','');slider.type='range';slider.min=0;slider.max=1;slider.step=1;slider.id='fixture';
  slider.value=state.shift>21?1:0;slider.setAttribute('aria-label','Motor position');
  slider.onchange=()=>{const op=slider.value==='1'?'adjust_jig':'restore_jig';closeDialog();run(op)};
  body.append(node('h3','Motor position'),node('p','Drag left for the original CAD position or right for the aligned demo. Only an assembled motor can move.'),slider)
 }
 body.append(node('h3','Technical details'),node('p',''));
 body.lastChild.id='detail';updateSettings()
};
function updateSettings(){
 if($('fixture'))$('fixture').disabled=!!(locked()||state.busy||state.places.some(p=>p!=='case'));
 for(let i=0;i<4;i++){
   const b=$('bit'+i);if(!b)return;
   b.textContent=state?.online?((state.switches>>i)&1?'Closed':'Open'):'Offline';
   b.disabled=!sim()||!state.online||(state.armed&&!owner);
 }
 $('detail').textContent=state?.online?'Base '+state.yawSteps+' steps · Lift '+state.liftUs+' µs · Tool '+state.spinSteps+' steps. Raw switches '+state.raw.toString(2).padStart(4,'0')+'.':'No connection.'
}
const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition;
function nameField(label,text,id){
 const row=node('div','','field'),input=node('input');
 input.value=text;input.maxLength=100;input.required=true;input.id=id;input.setAttribute('aria-label',label);
 row.append(input);
 if(Recognition){
  const mic=button('',()=>{
   if(speech){speech.abort();return}
   const rec=new Recognition();speech=rec;rec.lang=navigator.language||'en-US';
   rec.onresult=e=>{input.value=e.results[0][0].transcript.slice(0,100);$('alert').textContent='';input.focus()};
   rec.onerror=()=>{if(speech===rec)$('alert').textContent='Voice input isn’t available. Type your label instead.'};
   rec.onend=()=>{if(speech===rec)speech=null;mic.replaceChildren(icon('mic'))};
   try{mic.textContent='Listening…';rec.start()}catch{rec.onend();$('alert').textContent='Type your label instead.'}
  });
  mic.setAttribute('aria-label','Dictate '+label);mic.title='Use browser voice input';mic.append(icon('mic'));row.append(mic)
 }
 return {row,input}
}
$('finish').onclick=async()=>{
 if(!draft.steps.length){notify('Make a move first, then choose Finish.');return}
 const body=openDialog('finish','Finish routine'),snap=draft;
 const form=node('form','');
 const name=nameField('Routine name','','name'); name.input.placeholder='For example, Open motor case';
 form.append(node('h3','Routine name'),name.row,node('h3','Step labels'),node('p','Keep these names or change them to your own.'));
 if(Recognition)form.append(node('p','Optional microphone buttons use browser dictation, which may send audio to your browser’s speech service.'));
 const labels=snap.steps.map((step,i)=>{
   const {row,input}=nameField('Step '+(i+1),step.label,'label'+i);
   row.prepend(node('b',String(i+1)));form.append(row);return input
 });
 const submit=node('button','Save routine','primary');submit.type='submit';form.append(submit);body.append(form);name.input.focus();
 form.onsubmit=async e=>{
   e.preventDefault();if(saving)return;
   if(!name.input.value.trim()||labels.some(i=>!i.value.trim())){notify('Give your routine and every step a name.');return}
   saving=true;submit.disabled=true;$('close').disabled=true;
   try{
    await api('finish',{version:snap.version,name:name.input.value,labels:labels.map(i=>i.value)});
    closeDialog();notify('Saved “'+name.input.value.trim()+'” on this computer.');
    await Promise.all([loadDraft(),loadLibrary()])
   }catch(err){notify(message(err))}finally{saving=false;submit.disabled=false;$('close').disabled=false;render()}
 }
};
$('clear').onclick=()=>{
 const body=openDialog('clear','Clear recorded steps?'),version=draft.version;
 body.append(node('p','Only the current list will be cleared. Your saved routines will stay.'),button('Clear steps',async()=>{
   try{await api('clear',{version});closeDialog();await loadDraft()}catch(e){notify(message(e))}
 },'primary'))
};
async function loadLibrary(show=false){
 const routines=await api('routines');$('count').textContent=routines.length;
 if(!show)return;
 const body=openDialog('saved','Saved routines');
 if(!routines.length)body.append(node('p','No routines yet. Try a few moves and choose Finish.'));
 for(const r of routines){
  const item=node('div','','item'),info=node('div','');
  info.append(node('strong',r.name),node('p',r.steps.length+' step'+(r.steps.length===1?'':'s')+' · '+new Date(r.saved).toLocaleString()));
  const list=node('ol','');for(const s of r.steps)list.append(node('li',s.label));info.append(list);
  item.append(info);
  if(sim())item.append(button('Preview',()=>play(r)));
  const link=node('a','Download');link.download='routine-'+r.id+'.json';
  link.href='data:application/json;charset=utf-8,'+encodeURIComponent(JSON.stringify(r,null,2));info.append(link);
  body.append(item)
 }
}
$('library').onclick=()=>loadLibrary(true).catch(e=>notify(message(e)));
function endPreview(){
 if(!preview)return;
 cancelAnimationFrame(preview.frame);preview=null;$('preview').hidden=true;$('tool').hidden=false;
 view.pose=null;render()
}
$('closePreview').onclick=endPreview;
function play(r){
 if(!view||state?.busy||!sim()||!state.online){notify('Wait until the simulator is ready.');return}
 closeDialog();const session=preview={};$('preview').hidden=false;$('tool').hidden=true;render();
 let start=performance.now(),idx=0;
 function frame(now){
  if(preview!==session)return;
  const step=r.steps[idx],p=Math.min(1,Math.max(0,(now-start)/Math.max(700,Math.min(9500,step.duration))));
  $('previewText').textContent=(idx+1)+' / '+r.steps.length+' · '+step.label;
  const frames=step.frames||[step.start,{...step.end,ms:1}];
  let time=p*frames.slice(1).reduce((sum,f)=>sum+f.ms,0),a=frames[0],b=frames[1];
  for(const f of frames.slice(1)){
    b=f;if(time<=f.ms)break;
    time-=f.ms;a=f
  }
  const t=Math.min(1,time/b.ms),lerp=(u,v)=>u+t*(v-u);
  const pose={tool:(t===1?b:a).tool||'driver',shift:lerp(a.shift||0,b.shift||0),
   screws:[0,1].map(i=>lerp(a.screws?.[i]||0,b.screws?.[i]||0)),
   selected:step.op.endsWith('_b')?1:0};
  for(const k of ['yawSteps','liftUs','spinSteps'])pose[k]=lerp(a[k],b[k]);
  const source=t===1?b:a;
  if(source.places){
    pose.places=source.places;pose.lid=source.lid;
    pose.worn=source.worn;pose.donor=source.donor;
    pose.wide=lerp(a.wide||0,b.wide||0);
    for(const k of ['grip','turns','fall'])pose[k]=b.ms===1?source[k]:lerp(a[k],b[k]);
  }
  view.update(pose);
  if(p>=1){idx++;start=now;if(idx===r.steps.length){endPreview();notify('Preview complete.');return}}
  session.frame=requestAnimationFrame(frame)
 }
 frame(start)
}
async function init(){
 try{
  const arm=await import('./arm.js');
  view=await arm.mountArm($('armViewport'));$('loading').hidden=true;updateView()
 }catch(e){$('loading').textContent='3D view unavailable. Try a browser with WebGL enabled.';console.error(e)}
}
pump();init();loadLibrary().catch(e=>notify(message(e)));
