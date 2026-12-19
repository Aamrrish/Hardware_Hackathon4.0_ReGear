import * as T from 'three';

// Exploded demonstration insert for the solid CAD motor and head-only screws.
// All stations use the same Y-up millimetre coordinates as the source assembly.
const Z=.907, rad=T.MathUtils.degToRad;
const paint=(color,metalness=.08)=>new T.MeshStandardMaterial({color,metalness,roughness:.44});
const yellow=paint(0xffc324), steel=paint(0xacb7ca,.66), dark=paint(0x263249,.34),
      teal=paint(0x239c99), white=paint(0xf5f4de), brass=paint(0xe69b3e,.48);
function put(parent,geometry,material,x,y,z){
  const m=new T.Mesh(geometry,material);
  m.position.set(x,y,z);
  m.castShadow=m.receiveShadow=true;
  parent.add(m);
  return m;
}
const block=(parent,mat,x,y,z,w,h,d)=>put(parent,new T.BoxGeometry(w,h,d),mat,x,y,z);
const cyl=(p,m,x,y,z,r,h)=>put(p,new T.CylinderGeometry(r,r,h,32),m,x,y,z);
function station(deg,height){
  const a=rad(deg),r=4+Math.sqrt(170**2-height**2);
  return [-60+r*Math.cos(a), Z-r*Math.sin(a)];
}
function fastener(base){
  const root=new T.Group();
  base.add(root);
  cyl(root,steel,0,-.6,0,1.7,1.2);
  cyl(root,dark,0,-3.5,0,.78,4.6);
  for(let i=0;i<8;i++)cyl(root,steel,0,-1.52-i*.56,0,1,.22);
  for(const d of [0,1])block(root,dark,0,.012,0,d?.44:2.46,.035,d?2.46:.44);
  block(root,brass,1.64,-.6,0,.16,1,.52);
  const ring=put(root,new T.RingGeometry(2.42,2.87,48),new T.MeshBasicMaterial({
    color:0x724bff,side:T.DoubleSide}),0,-1.15,0);
  ring.rotation.x=-Math.PI/2;
  return {root,ring};
}
function gear(jig,x,r,m,damaged=false){
  cyl(jig,m,x,37.35,Z,r,1.2);
  for(let i=0;i<18;i++){
    if(damaged && (i===2 || i===3))continue;
    const a=i*Math.PI/9;
    block(jig,m,x+r*Math.cos(a),37.35,Z-r*Math.sin(a),1.35,1.17,r*.17).rotation.y=a;
  }
  cyl(jig,dark,x,38,Z,1.45,.7);
  cyl(jig,steel,x,38.38,Z,.76,.2);
}

export function installParts(base,jig,driver,jaws){
  // Replace the reference cylinder end with a tapered, striped screwdriver bit.
  cyl(driver,dark,0,-45,0,2.48,20);
  put(driver,new T.CylinderGeometry(2.48,1.05,4,24),steel,0,-57,0);
  cyl(driver,dark,0,-59.5,0,.92,1);
  put(driver,new T.CylinderGeometry(2.52,2.52,19,10,1,true,0,.62),
      paint(0x60ffe6),0,-45,0);
  const screws=[fastener(base),fastener(base)];
  const pockets=[-8,-11].map(a=>station(a,29.5-59));
  block(base,teal,115,20.95,29.407,39,3.9,14.8);
  for(const [x,z] of pockets)cyl(base,dark,x,23.2,z,1.8,.6);
  const pad=new T.Group(),lid=new T.Group();
  base.add(pad,lid);
  const [px,pz]=station(-23,28.3-59.116);
  pad.position.set(px,19,pz);pad.rotation.y=rad(-23);
  block(pad,teal,0,2.25,0,73,4.5,26);
  for(const side of [-1,1])block(pad,dark,0,3.6,side*12.7,73,3,1);
  // Rounded top with through holes for the stationary shaft and both fasteners.
  const outline=new T.Shape();
  outline.moveTo(-32,-11.15).lineTo(32,-11.15).quadraticCurveTo(35,-11.15,35,-8)
    .lineTo(35,8).quadraticCurveTo(35,11.15,32,11.15).lineTo(-32,11.15)
    .quadraticCurveTo(-35,11.15,-35,8).lineTo(-35,-8).quadraticCurveTo(-35,-11.15,-32,-11.15);
  for(const [x,z,r] of [[22,0,3.35],[0,6,1.15],[0,-6,1.15]]){
    const hole=new T.Path();
    hole.absarc(x,z,r,0,Math.PI*2,true);outline.holes.push(hole);
  }
  const cover=put(lid,new T.ExtrudeGeometry(outline,{depth:3.6,bevelSize:.18,
    bevelThickness:.2,bevelSegments:2}),yellow,0,-3.8,0);
  cover.rotation.x=-Math.PI/2;
  // Take the full upper housing by its side walls. The output shaft stays on the base.
  for(const side of [-1,1]){
    block(lid,yellow,0,-6,side*10.4,65,4,1.5);
    block(lid,yellow,side*33.6,-6,0,2.6,4,17);
  }
  for(let i=0;i<5;i++)block(lid,dark,-26+i*2.6,.04,0,1.2,.1,10);
  // Prepare the open donor on the second shuttle. Each carrier stays fixed for the job.
  const donorBase=new T.Group();
  const [dx,dz]=station(38,37.5-59.116);
  donorBase.position.set(dx,0,dz);donorBase.rotation.y=rad(38);base.add(donorBase);
  const [gx,gz]=station(0,37.5-59.116), [nx,nz]=station(51,21.2-59.116);
  const hub=gx-21.16025346;
  function gearbox(group,center){
    block(group,dark,center,34.3,0,66,.6,20);
    for(const side of [-1,1]){
      block(group,yellow,center,34.6,side*9.1,64,1.2,1.0);
      cyl(group,brass,center,36,6*side,1.85,3.1);
      cyl(group,dark,center,37.59,6*side,1.12,.12);
    }
    const cluster=new T.Group();cluster.position.z=-Z;group.add(cluster);
    gear(cluster,center+22,7.35,white);gear(cluster,center+9,5,brass);
    gear(cluster,center-9,4.1,white);gear(cluster,center-19,5,brass);
    for(const offset of [22,9,-9,-19])cyl(group,steel,center+offset,35.65,0,1.75,2.35);
    cyl(group,steel,center+22,40.2,0,2.6,4.5);
    cyl(group,steel,0,36,0,.77,3);
    cyl(group,dark,0,35,0,3.15,.82);
  }
  const motorBase=new T.Group();motorBase.position.set(hub,0,Z);jig.add(motorBase);
  gearbox(motorBase,92-hub);gearbox(donorBase,92-hub);
  const c=92-hub;
  for(const side of [-1,1])block(donorBase,yellow,c,36,side*10.4,65,4,1.45);
  cyl(base,dark,nx,19.4,nz,7,.8);
  cyl(base,steel,nx,20.3,nz,.78,1.8);
  const gears=['worn','donor'].map((key,i)=>{
    const holder=new T.Group(),wheel=new T.Group();base.add(holder);holder.add(wheel);
    wheel.position.set(0,-37.35,-Z);
    gear(wheel,0,3.5,paint(i?0x00c194:0xef553b),!i);
    cyl(holder,steel,0,.7,0,1.56,.93);
    return {key,holder};
  });
  function update(s){
    const a=s.yawSteps*Math.PI/8192, dy=170*Math.sin(rad((s.liftUs-1500)*.05));
    const r=4+Math.sqrt(170**2-dy**2), x=-60+r*Math.cos(a), z=Z-r*Math.sin(a);
    const shift=s.shift||0;
    const target=s.stage?.action||'';
    const selected=target.endsWith('_b')?1:target.endsWith('_a')?0:s.selected;
    screws.forEach(({root,ring},i)=>{
      const fraction=s.screws?.[i]||0,place=s.places?.[i]||'case';
      if(place==='bit'){
        root.position.set(x,59+dy-6.5*(s.fall||0)**2,z);
      }else if(place==='tray'){
        root.position.set(pockets[i][0],29.5,pockets[i][1]);
      }else{
        root.position.set(92+shift,43.2+fraction*(s.places?4.8:.6),Z+(i?-6:6));
      }
      root.rotation.y=fraction*8*Math.PI;
      ring.visible=i===selected && place==='case' && !fraction;
    });
    const opening=9.6*(s.wide||0)+1.7*(1-(s.grip||0));
    for(const [i,m] of jaws.entries())m.position.x=-114+(i?1:-1)*opening;
    for(const {key,holder} of gears){
      const place=s[key]||(key==='worn'?'motor':'donor');
      if(place==='held')holder.position.set(x,59.116+dy-.15,z);
      if(place==='motor')holder.position.set(hub+shift,37.35,Z);
      if(place==='donor')holder.position.set(dx,37.35,dz);
      if(place==='nest')holder.position.set(nx,21.05,nz);
      holder.rotation.y=place==='held'?a:place==='nest'?rad(51):place==='donor'?rad(38):0;
    }
    if(s.lid==='held'){
      lid.position.set(x,59.116+dy+(s.wide?3.2:-.45),z);lid.rotation.y=a;
    }else if(s.lid==='pad'){
      lid.position.set(px,31.5,pz);lid.rotation.y=pad.rotation.y;
    }else{
      lid.position.set(92+shift,42,Z);lid.rotation.y=0;
    }
  }
  update({yawSteps:0,liftUs:1500});
  return update;
}
