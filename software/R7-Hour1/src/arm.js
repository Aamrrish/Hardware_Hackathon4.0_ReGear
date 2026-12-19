import { installParts } from './parts.js';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

// Kinematic constants from ReGear R7 CAD (Y-up, mm)
const YAW_KINGPIN_X = -60;
const YAW_KINGPIN_Z = 0.907;
const YAW_PINION_X = -116.45;
const SHOULDER_X = -86;
const UPPER_PIVOT_Y = 176;
const LOWER_PIVOT_Y = 148;
const LINK_LENGTH = 170;
const WRIST_X = SHOULDER_X + LINK_LENGTH; // 84
const LIFT_PINION_X = -118.4;
const LIFT_PINION_Y = 151.7;
const SPINDLE_X = 114;

const YAW_STEPS_PER_TURN = 16384;
const SPIN_STEPS_PER_TURN = 4096;
const LIFT_LEVEL_US = 1500;
const LIFT_DEG_PER_US = 0.05;

const BG_HEX = 0xececfb;

function createContactShadowTexture() {
  const size = 256;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');
  const cx = size / 2;
  const cy = size / 2;
  const grad = ctx.createRadialGradient(cx, cy, size * 0.08, cx, cy, size * 0.5);
  grad.addColorStop(0.0, 'rgba(20, 32, 48, 0.22)');
  grad.addColorStop(0.45, 'rgba(20, 32, 48, 0.11)');
  grad.addColorStop(0.78, 'rgba(20, 32, 48, 0.03)');
  grad.addColorStop(1.0, 'rgba(20, 32, 48, 0.0)');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, size, size);
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createMaterials() {
  const woodByGroup = {
    A: new THREE.MeshStandardMaterial({ color: 0xd9b27c, roughness: 0.72, metalness: 0.02 }),
    B: new THREE.MeshStandardMaterial({ color: 0xcf9f63, roughness: 0.74, metalness: 0.02 }),
    C: new THREE.MeshStandardMaterial({ color: 0xd7ab72, roughness: 0.72, metalness: 0.02 }),
    D: new THREE.MeshStandardMaterial({ color: 0xc49154, roughness: 0.75, metalness: 0.03 }),
    E: new THREE.MeshStandardMaterial({ color: 0xdcb47e, roughness: 0.70, metalness: 0.02 }),
    F: new THREE.MeshStandardMaterial({ color: 0xd1a368, roughness: 0.72, metalness: 0.02 }),
    G: new THREE.MeshStandardMaterial({ color: 0xc9985c, roughness: 0.74, metalness: 0.02 }),
    H: new THREE.MeshStandardMaterial({ color: 0xd6aa70, roughness: 0.73, metalness: 0.02 }),
  };
  const woodWeb = new THREE.MeshStandardMaterial({ color: 0xe2be8b, roughness: 0.70, metalness: 0.02 });
  const plaDark = new THREE.MeshStandardMaterial({ color: 0x2a313b, roughness: 0.46, metalness: 0.08 });
  const plaSleeve = new THREE.MeshStandardMaterial({ color: 0x3f4956, roughness: 0.42, metalness: 0.10 });
  const aluBody = new THREE.MeshStandardMaterial({ color: 0xadb7c4, roughness: 0.28, metalness: 0.80 });
  const stampedSteel = new THREE.MeshStandardMaterial({ color: 0x7e8896, roughness: 0.36, metalness: 0.72 });
  const stainlessSteel = new THREE.MeshStandardMaterial({ color: 0xdbe3ec, roughness: 0.20, metalness: 0.90 });
  const toolSteel = new THREE.MeshStandardMaterial({ color: 0x677280, roughness: 0.26, metalness: 0.86 });
  const servoBody = new THREE.MeshStandardMaterial({ color: 0x1e242d, roughness: 0.45, metalness: 0.15 });
  const servoHorn = new THREE.MeshStandardMaterial({ color: 0xf1f5f9, roughness: 0.40, metalness: 0.05 });
  const boMotor = new THREE.MeshStandardMaterial({ color: 0xeab308, roughness: 0.38, metalness: 0.08 });
  const springMat = new THREE.MeshStandardMaterial({
    color: 0x38bdf8,
    roughness: 0.28,
    metalness: 0.35,
    transparent: true,
    opacity: 0.62,
  });

  const edgeWood = new THREE.LineBasicMaterial({ color: 0x4b3419, transparent: true, opacity: 0.24 });
  const edgeMetal = new THREE.LineBasicMaterial({ color: 0x1e293b, transparent: true, opacity: 0.20 });

  function pick(part) {
    if (part.category === 'laser') {
      if (part.code === 'D03' || part.code === 'D04' || part.code === 'D05') {
        return { mat: woodWeb, edge: edgeWood };
      }
      return { mat: woodByGroup[part.group] || woodByGroup.A, edge: edgeWood };
    }
    if (part.category === 'print') {
      if (part.code === 'P04' || part.code === 'P05' || part.code === 'P06' || part.code === 'P07') {
        return { mat: plaSleeve, edge: edgeMetal };
      }
      return { mat: plaDark, edge: edgeMetal };
    }
    const n = part.name;
    if (n.includes('28BYJ spindle') || n.includes('output shaft') || n.includes('case screw')) {
      return { mat: stainlessSteel, edge: edgeMetal };
    }
    if (n.includes('28BYJ face')) return { mat: stampedSteel, edge: edgeMetal };
    if (n.includes('28BYJ')) return { mat: aluBody, edge: edgeMetal };
    if (n.includes('stock horn')) return { mat: servoHorn, edge: edgeMetal };
    if (n.includes('MG995') || n.includes('servo')) return { mat: servoBody, edge: edgeMetal };
    if (n.includes('BO motor')) return { mat: boMotor, edge: edgeMetal };
    if (n.includes('bit')) return { mat: toolSteel, edge: edgeMetal };
    if (n.includes('spring')) return { mat: springMat, edge: edgeMetal };
    return { mat: stainlessSteel, edge: edgeMetal };
  }

  return { pick };
}

function decodePartGeometry(part, view) {
  const m = part.mesh;
  const vc = part.vertCount;
  const [minX, minY, minZ, maxX, maxY, maxZ] = part.bbox;
  const sx = maxX - minX || 1;
  const sy = maxY - minY || 1;
  const sz = maxZ - minZ || 1;

  const positions = new Float32Array(vc * 3);
  let off = m.posOffset;
  for (let i = 0; i < vc; i++) {
    const k = i * 3;
    const qx = view.getInt16(off, true);
    const qy = view.getInt16(off + 2, true);
    const qz = view.getInt16(off + 4, true);
    positions[k] = minX + ((qx + 32767) / 65534) * sx;
    positions[k + 1] = minY + ((qy + 32767) / 65534) * sy;
    positions[k + 2] = minZ + ((qz + 32767) / 65534) * sz;
    off += 6;
  }

  const normals = new Float32Array(vc * 3);
  off = m.normOffset;
  for (let i = 0; i < vc; i++) {
    const k = i * 3;
    normals[k] = view.getInt8(off) / 127;
    normals[k + 1] = view.getInt8(off + 1) / 127;
    normals[k + 2] = view.getInt8(off + 2) / 127;
    off += 3;
  }

  const idxArr = m.indexType === 'u32' ? new Uint32Array(m.idxCount) : new Uint16Array(m.idxCount);
  off = m.idxOffset;
  if (m.indexType === 'u32') {
    for (let i = 0; i < m.idxCount; i++) {
      idxArr[i] = view.getUint32(off, true);
      off += 4;
    }
  } else {
    for (let i = 0; i < m.idxCount; i++) {
      idxArr[i] = view.getUint16(off, true);
      off += 2;
    }
  }

  const geom = new THREE.BufferGeometry();
  geom.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geom.setAttribute('normal', new THREE.BufferAttribute(normals, 3));
  geom.setIndex(new THREE.BufferAttribute(idxArr, 1));
  geom.computeBoundingSphere();
  return geom;
}

function classifyPartGroup(index) {
  if ((index >= 0 && index <= 15) || index === 18 || (index >= 97 && index <= 167)) return 'base';
  if (index === 16 || index === 17) return 'yawPinion';
  if (index >= 19 && index <= 30) return 'yaw';
  if (index === 31 || index === 32) return 'liftPinion';
  if ((index >= 33 && index <= 39) || (index >= 51 && index <= 56)) return 'upperArm';
  if ((index >= 40 && index <= 43) || (index >= 57 && index <= 60)) return 'lowerArm';
  if ((index >= 44 && index <= 49) || (index >= 61 && index <= 70)) return 'wrist';
  if (index === 50 || (index >= 71 && index <= 96)) return 'spindle';
  return 'base';
}

import meshBytes from '../web/mesh-blob.bin.gz';
import meta from '../web/assembly-data.json';

async function fetchAssemblyAssets() {
  const rawStream = new Blob([meshBytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  const ab = await new Response(rawStream).arrayBuffer();
  return { meta, view: new DataView(ab) };
}

export async function mountArm(container) {
  if (!container) throw new Error('mountArm(container) requires a valid DOM container');

  const initW = Math.max(1, container.clientWidth || 640);
  const initH = Math.max(1, container.clientHeight || 480);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(BG_HEX);

  const camera = new THREE.PerspectiveCamera(40, initW / initH, 1, 4500);

  const renderer = new THREE.WebGLRenderer({
    antialias: true,
    powerPreference: 'high-performance',
  });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(initW, initH);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.04;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.domElement.style.display = 'block';
  renderer.domElement.style.width = '100%';
  renderer.domElement.style.height = '100%';
  container.appendChild(renderer.domElement);

  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new RoomEnvironment();
  const envRT = pmrem.fromScene(envScene, 0.04);
  scene.environment = envRT.texture;
  scene.environmentIntensity = 0.42;
  envScene.dispose();
  pmrem.dispose();

  // Studio lighting
  const hemi = new THREE.HemisphereLight(0xf3f7fc, 0xc7bfb2, 0.85);
  scene.add(hemi);

  const keyLight = new THREE.DirectionalLight(0xfffaf0, 1.5);
  keyLight.position.set(260, 440, 290);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(1024, 1024);
  keyLight.shadow.camera.near = 60;
  keyLight.shadow.camera.far = 1300;
  const sc = 310;
  keyLight.shadow.camera.left = -sc;
  keyLight.shadow.camera.right = sc;
  keyLight.shadow.camera.top = sc;
  keyLight.shadow.camera.bottom = -sc;
  keyLight.shadow.bias = -0.0005;
  keyLight.shadow.normalBias = 0.25;
  scene.add(keyLight);

  const rimLight = new THREE.DirectionalLight(0xcbe0f8, 0.62);
  rimLight.position.set(-290, 210, -250);
  scene.add(rimLight);

  // Subtle floor grid and contact shadows
  const grid = new THREE.GridHelper(900, 36, 0xb4c2d0, 0xcfd9e3);
  grid.position.y = -0.22;
  if (Array.isArray(grid.material)) {
    for (const m of grid.material) {
      m.transparent = true;
      m.opacity = 0.45;
    }
  } else {
    grid.material.transparent = true;
    grid.material.opacity = 0.45;
  }
  scene.add(grid);

  const contactTex = createContactShadowTexture();
  const contactGeo = new THREE.PlaneGeometry(520, 560);
  const contactMat = new THREE.MeshBasicMaterial({
    map: contactTex,
    transparent: true,
    depthWrite: false,
  });
  const contactMesh = new THREE.Mesh(contactGeo, contactMat);
  contactMesh.rotation.x = -Math.PI / 2;
  contactMesh.position.set(0, -0.18, 0.907);
  scene.add(contactMesh);

  const shadowFloorGeo = new THREE.PlaneGeometry(1800, 1800);
  const shadowFloorMat = new THREE.ShadowMaterial({ color: 0x1e293b, opacity: 0.16 });
  const shadowFloor = new THREE.Mesh(shadowFloorGeo, shadowFloorMat);
  shadowFloor.rotation.x = -Math.PI / 2;
  shadowFloor.position.y = -0.14;
  shadowFloor.receiveShadow = true;
  scene.add(shadowFloor);

  // Articulated kinematic hierarchy
  const assemblyRoot = new THREE.Group();
  scene.add(assemblyRoot);

  const baseGroup = new THREE.Group();
  assemblyRoot.add(baseGroup);

  const yawPinionGroup = new THREE.Group();
  yawPinionGroup.position.set(YAW_PINION_X, 0, YAW_KINGPIN_Z);
  assemblyRoot.add(yawPinionGroup);

  const yawGroup = new THREE.Group();
  yawGroup.position.set(YAW_KINGPIN_X, 0, YAW_KINGPIN_Z);
  assemblyRoot.add(yawGroup);

  const liftPinionGroup = new THREE.Group();
  liftPinionGroup.position.set(LIFT_PINION_X - YAW_KINGPIN_X, LIFT_PINION_Y, 0);
  yawGroup.add(liftPinionGroup);

  const upperArmGroup = new THREE.Group();
  upperArmGroup.position.set(SHOULDER_X - YAW_KINGPIN_X, UPPER_PIVOT_Y, 0);
  yawGroup.add(upperArmGroup);

  const lowerArmGroup = new THREE.Group();
  lowerArmGroup.position.set(SHOULDER_X - YAW_KINGPIN_X, LOWER_PIVOT_Y, 0);
  yawGroup.add(lowerArmGroup);

  const wristGroup = new THREE.Group();
  wristGroup.position.set(WRIST_X - SHOULDER_X, 0, 0); // +170 in X
  upperArmGroup.add(wristGroup);

  const spindleGroup = new THREE.Group();
  spindleGroup.position.set(SPINDLE_X - WRIST_X, 0, 0); // +30 in X
  wristGroup.add(spindleGroup);

  const groupDefs = {
    base: { group: baseGroup, worldPivot: new THREE.Vector3(0, 0, 0) },
    yawPinion: { group: yawPinionGroup, worldPivot: new THREE.Vector3(YAW_PINION_X, 0, YAW_KINGPIN_Z) },
    yaw: { group: yawGroup, worldPivot: new THREE.Vector3(YAW_KINGPIN_X, 0, YAW_KINGPIN_Z) },
    liftPinion: { group: liftPinionGroup, worldPivot: new THREE.Vector3(LIFT_PINION_X, LIFT_PINION_Y, YAW_KINGPIN_Z) },
    upperArm: { group: upperArmGroup, worldPivot: new THREE.Vector3(SHOULDER_X, UPPER_PIVOT_Y, YAW_KINGPIN_Z) },
    lowerArm: { group: lowerArmGroup, worldPivot: new THREE.Vector3(SHOULDER_X, LOWER_PIVOT_Y, YAW_KINGPIN_Z) },
    wrist: { group: wristGroup, worldPivot: new THREE.Vector3(WRIST_X, UPPER_PIVOT_Y, YAW_KINGPIN_Z) },
    spindle: { group: spindleGroup, worldPivot: new THREE.Vector3(SPINDLE_X, UPPER_PIVOT_Y, YAW_KINGPIN_Z) },
  };

  // Load and decode CAD meshes
  const { meta, view } = await fetchAssemblyAssets();
  const materials = createMaterials();

  // Attach the CAD driver to the same receiver plane as the original gripper.
  const gripper=[], driver = new THREE.Group();
  const rack = new THREE.Group(), jig = new THREE.Group(), jaws = [];
  rack.rotation.y = -Math.PI/4;
  const dockOffset = (4 + Math.sqrt(170**2 - 34**2))/Math.SQRT2;
  rack.position.set(-60+dockOffset,85,YAW_KINGPIN_Z+dockOffset);
  baseGroup.add(rack,jig);
  rack.visible = false;
  spindleGroup.add(driver);
  driver.position.y = 119 - UPPER_PIVOT_Y;
  driver.rotation.y = -THREE.MathUtils.degToRad(80);
  driver.visible=false;
  for (const part of meta.parts) {
    const geom = decodePartGeometry(part, view);
    const { mat, edge } = materials.pick(part);
    const mesh = new THREE.Mesh(geom, mat);
    if(part.index===71)mesh.material=new THREE.MeshStandardMaterial({color:0xff8135,metalness:.3});
    if(part.index===78||part.index===127)mesh.material=new THREE.MeshStandardMaterial({
      color:0x188e97, transparent:true,opacity:.52,depthWrite:false,side:THREE.DoubleSide});
    mesh.castShadow = true;
    mesh.receiveShadow = true;

    const edgesGeom = new THREE.EdgesGeometry(geom, 34);
    const edges = new THREE.LineSegments(edgesGeom, edge);
    mesh.add(edges);

    const key = classifyPartGroup(part.index);
    const { group, worldPivot } = groupDefs[key];
    mesh.position.set(-worldPivot.x, -worldPivot.y, -worldPivot.z);
    group.add(mesh);
    if (part.index >= 72 && part.index <= 96) {
      gripper.push(mesh);
      if (part.index===85||part.index===91) jaws.push(mesh);
      const parked = mesh.clone();
      parked.position.set(-114,-119,-YAW_KINGPIN_Z);
      if(part.index===85||part.index===91)parked.position.x+=part.index===85?-1.7:1.7;
      rack.add(parked);
    }
    if (part.index >= 137 && part.index <= 149) jig.add(mesh);
    if (part.index === 148 || part.index === 149) mesh.visible=false;
    if (part.index>=156 && part.index<=160){
      mesh.position.x+=21.16025346*Math.cos(THREE.MathUtils.degToRad(38));
      mesh.position.z-=21.16025346*Math.sin(THREE.MathUtils.degToRad(38));
    }
    if(part.index===161||part.index===162)mesh.visible=false;
    if(part.index===146||part.index===159){mesh.scale.y=.6;mesh.position.y=8.8;}
    if (part.index >= 127 && part.index <= 131) {

      const fitted=mesh.clone();
      fitted.position.set(30.382,-85,167.067);
      mesh.visible=false;
      if(part.index!==131) driver.add(fitted);
    }
  }

  const updateParts=installParts(baseGroup,jig,driver,jaws);

  // Identical geometry on both sides of the handoff. Parent of the parked tool
  // defines its receiver centre and local slide direction.
  const parkedDriver=driver.clone();
  parkedDriver.position.set(-30.382,85,-167.067);
  parkedDriver.rotation.y=0;
  baseGroup.add(parkedDriver);
  // Compute rest bounding sphere for auto-fit
  assemblyRoot.updateMatrixWorld(true);
  const restBox = new THREE.Box3().setFromObject(assemblyRoot);
  const restCenter = new THREE.Vector3();
  restBox.getCenter(restCenter);
  const restSphere = new THREE.Sphere();
  restBox.getBoundingSphere(restSphere);

  // OrbitControls + render-on-demand loop
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.minDistance = 60;
  controls.maxDistance = 1800;
  controls.maxPolarAngle = Math.PI * 0.492;

  const prevCamPos = new THREE.Vector3();
  const prevTarget = new THREE.Vector3();
  let rafId = 0;

  function renderFrame() {
    rafId = 0;
    const damped = controls.update();
    renderer.render(scene, camera);
    if (
      damped ||
      prevCamPos.distanceToSquared(camera.position) > 1e-6 ||
      prevTarget.distanceToSquared(controls.target) > 1e-6
    ) {
      prevCamPos.copy(camera.position);
      prevTarget.copy(controls.target);
      requestRender();
    }
  }

  function requestRender() {
    if (!rafId) {
      rafId = requestAnimationFrame(renderFrame);
    }
  }

  controls.addEventListener('change', requestRender);

  const VIEW_DIR = new THREE.Vector3(0.74, 0.56, 0.84).normalize();

  let transition=0;
  function fitCamera() {
    cancelAnimationFrame(transition);
    const vFov = THREE.MathUtils.degToRad(camera.fov);
    const hFov = 2 * Math.atan(Math.tan(vFov / 2) * camera.aspect);
    const minFov = Math.min(vFov, hFov);
    const dist = (restSphere.radius / Math.sin(minFov / 2)) * (camera.aspect < 1.2 ? 1.03 : 0.86);

    controls.target.set(restCenter.x, restCenter.y - 43, restCenter.z);
    camera.position.copy(controls.target).addScaledVector(VIEW_DIR, dist);
    controls.saveState();
    controls.reset();
    prevCamPos.copy(camera.position);
    prevTarget.copy(controls.target);
    requestRender();
  }

  let previousAspect = camera.aspect;
  function handleResize() {
    const w = container.clientWidth;
    const h = container.clientHeight;
    if (w <= 0 || h <= 0) return;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
    if (Math.abs(camera.aspect - previousAspect) > 0.2) {
      previousAspect = camera.aspect;
      fitCamera();
    } else {
      requestRender();
    }
  }

  if (typeof ResizeObserver !== 'undefined') {
    const ro = new ResizeObserver(handleResize);
    ro.observe(container);
  }
  window.addEventListener('resize', handleResize);

  const pose = {
    yawSteps: 0,
    liftUs: LIFT_LEVEL_US,
    spinSteps: 0,
  };

  function applyPose() {
    const yawRad = (pose.yawSteps / YAW_STEPS_PER_TURN) * Math.PI * 2;
    const liftRad = THREE.MathUtils.degToRad((pose.liftUs - LIFT_LEVEL_US) * LIFT_DEG_PER_US);
    const spinRad = (pose.spinSteps / SPIN_STEPS_PER_TURN) * Math.PI * 2;

    yawGroup.rotation.y = yawRad;
    yawPinionGroup.rotation.y = -4 * yawRad;

    upperArmGroup.rotation.z = liftRad;
    lowerArmGroup.rotation.z = liftRad;
    wristGroup.rotation.z = -liftRad;
    liftPinionGroup.rotation.z = -2 * liftRad;

    spindleGroup.rotation.y = -spinRad - (pose.turns||0)*Math.PI*2;
  }

  function update(next = {}) {
    if (next && typeof next === 'object') {
      if (Number.isFinite(next.yawSteps)) pose.yawSteps = next.yawSteps;
      if (Number.isFinite(next.liftUs)) pose.liftUs = next.liftUs;
      if (Number.isFinite(next.spinSteps)) pose.spinSteps = next.spinSteps;
      if (next.tool || Number.isInteger(next.switches)) {
        driver.visible=next.tool ? next.tool==='driver' : (next.switches & 12)===12;
        rack.visible=next.tool!=='gripper';
        for(const mesh of gripper) mesh.visible=!rack.visible;
        parkedDriver.visible=!driver.visible;
        jig.position.x=next.shift||0;
        updateParts(next);
        pose.turns=next.turns||0;
      }
    }
    applyPose();
    requestRender();
  }

  function reset() {
    fitCamera();
  }

  applyPose();
  fitCamera();

  function focusMotor(kind='motor'){
    cancelAnimationFrame(transition);
    const [point,offset]={
      motor:[[109,48,3],[47,47,43]],
      tray:[[111,49,20],[89,72,72]],
      cover:[[101,48,37],[136,108,74]],
      worn:[[112,44,1],[55,60,44]],
      nest:[[47,39,-132],[57,71,78]],
      donor:[[76,44,-105],[59,66,36]],
      travel:[[86,54,-62],[182,157,57]],
      driverDock:[[-36,86,-168],[-68,10,-58]],
      gripDock:[[65,86,117],[85,10,-26]],
      dock:[[0,94,1],[300,260,368]]
    }[kind];
    const start=performance.now(), from=camera.position.clone(), origin=controls.target.clone();
    const look=new THREE.Vector3(...point),to=look.clone().add(new THREE.Vector3(...offset));
    const duration=matchMedia('(prefers-reduced-motion: reduce)').matches?1:480;
    function tick(now){
      const t=Math.min(1,Math.max(0,(now-start)/duration)),p=t*t*(3-2*t);
      controls.target.lerpVectors(origin,look,p);
      camera.position.lerpVectors(from,to,p);
      controls.update();requestRender();
      if(t<1)transition=requestAnimationFrame(tick);
    }
    transition=requestAnimationFrame(tick);
  }
  controls.addEventListener('start',()=>cancelAnimationFrame(transition));
  return { update, reset, focusMotor };
}
