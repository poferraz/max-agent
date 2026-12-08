import * as THREE from '../vendor/three.module.min.js';
import { isReducedMotion, observeResize, onFrame } from './scroll-engine.js';
import { clamp, dwellSteps, easeInOutCubic, easeOutCubic, lerp, range } from './scroll-math.js';

export const CONTROLS = [
  {
    id: 1,
    code: 'PREFIX',
    title: '01 · Contiguous Prefix Heap',
    metric: '357t / 480t Cap · 36 ICM Routes (<=4,710t)',
    tier: 'E1',
    detail: 'AGENTS.md and GEMINI.md pack flush inside 357 estimated tokens so prompt cache prefixes hold across long sessions.',
    pos: [-2.05, 0.42],
  },
  {
    id: 2,
    code: 'HOOKS',
    title: '02 · 4-Gate Hook Anvil & Probe',
    metric: '157 / 157 Live · 100.0% · 86.53ms p50',
    tier: 'E1',
    detail: 'Compiled 4-event guards reject nested rm -rf wrappers, .env reads, and runaway Stop loops outside the commit boundary.',
    pos: [-0.82, 0.35],
  },
  {
    id: 3,
    code: 'AUDIT',
    title: '03 · Zero-Dep Workspace Caliper',
    metric: '1.0000 Rule F1 · 33 Rules · 0 FP',
    tier: 'E1',
    detail: 'Python 3.12 stdlib static auditor verifies prefix bounds, lazy model_decision rules, and quiet test runners.',
    pos: [0.22, 0.46],
  },
  {
    id: 4,
    code: 'EVALS',
    title: '04 · Rotary Parity Lock & CI',
    metric: '214 Tests · 48/48 Corpus · 11,300.7 t/s',
    tier: 'E1',
    detail: 'Reconciles desired vs observed parity across 3-way 61,318 B compressed hooks, SHA-256 holdout traps, and monotonic floors.',
    pos: [1.32, 0.36],
  },
  {
    id: 5,
    code: 'PAPER',
    title: '05 · Provenance Monograph Slab',
    metric: '18 Pages · 49 Sources · Zero E0 Claims',
    tier: 'E2/E1',
    detail: 'Separates executable E1 measurements from E3-model sensitivity runs across sources/registry.json and the 18p report.',
    pos: [2.42, 0.44],
  },
];

// One camera keyframe per control: holds while dwelling, smoothly travels between stops.
const CAMERA_KEYFRAMES = [
  { theta: 0.48, phi: 0.92, radius: 10.8, look: [-0.45, 0.35, 0.05] },
  { theta: 0.24, phi: 0.86, radius: 10.2, look: [-0.25, 0.35, 0.12] },
  { theta: 0.04, phi: 0.82, radius: 9.8, look: [0.25, 0.40, 0.04] },
  { theta: -0.22, phi: 0.84, radius: 10.1, look: [0.85, 0.38, 0.02] },
  { theta: -0.44, phi: 0.90, radius: 10.6, look: [1.35, 0.36, 0.05] },
];

const STORY_START = 0.03;
const STORY_END = 0.88;
const LEG_DWELL = 0.32;
const ARRIVAL_EPS = 0.02;

function sampleCameraCrane(pos) {
  const last = CAMERA_KEYFRAMES.length - 1;
  const scaled = clamp(pos, 0, last);
  const idx = Math.min(last - 1, Math.floor(scaled));
  const t = scaled - idx;
  const a = CAMERA_KEYFRAMES[idx];
  const b = CAMERA_KEYFRAMES[idx + 1];
  return {
    theta: lerp(a.theta, b.theta, t),
    phi: lerp(a.phi, b.phi, t),
    radius: lerp(a.radius, b.radius, t),
    lx: lerp(a.look[0], b.look[0], t),
    ly: lerp(a.look[1], b.look[1], t),
    lz: lerp(a.look[2], b.look[2], t),
  };
}

/** Procedural chamfered slab matching 3dviz-pro-max kit-core bevelledBox (100% core r170). */
function bevelledBoxGeo(w, h, d, radius = 0.04, bevel = 0.015) {
  const hw = Math.max(0.01, w / 2 - bevel);
  const hd = Math.max(0.01, d / 2 - bevel);
  const r = Math.min(radius, hw * 0.45, hd * 0.45);
  const shape = new THREE.Shape();
  shape.moveTo(-hw + r, -hd);
  shape.lineTo(hw - r, -hd);
  shape.quadraticCurveTo(hw, -hd, hw, -hd + r);
  shape.lineTo(hw, hd - r);
  shape.quadraticCurveTo(hw, hd, hw - r, hd);
  shape.lineTo(-hw + r, hd);
  shape.quadraticCurveTo(-hw, hd, -hw, hd - r);
  shape.lineTo(-hw, -hd + r);
  shape.quadraticCurveTo(-hw, -hd, -hw + r, -hd);

  const depth = Math.max(0.01, h - bevel * 2);
  const geo = new THREE.ExtrudeGeometry(shape, {
    depth,
    bevelEnabled: true,
    bevelThickness: bevel,
    bevelSize: bevel,
    bevelSegments: 2,
    curveSegments: 4,
  });
  geo.rotateX(-Math.PI / 2);
  geo.center();
  return geo;
}

function makeScaleTexture() {
  const c = document.createElement('canvas');
  c.width = 1024;
  c.height = 192;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#231C17';
  ctx.fillRect(0, 0, c.width, c.height);

  // Subtle horizontal datum rule
  ctx.strokeStyle = '#5C4D40';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(32, 46);
  ctx.lineTo(992, 46);
  ctx.stroke();

  const ticks = [
    [52, '0t'],
    [230, '120t'],
    [410, '240t'],
    [586, '357t'],
    [708, '420t'],
    [825, '480t CAP'],
    [940, 'DRIFT'],
  ];
  ctx.font = '600 22px monospace';
  ctx.textAlign = 'center';
  for (const [x, lbl] of ticks) {
    const isCap = lbl.includes('480t');
    const isDrift = lbl === 'DRIFT';
    ctx.fillStyle = isDrift ? '#E05A58' : isCap ? '#518DD2' : '#DED2C0';
    ctx.fillRect(x - 2, 26, 4, 24);
    ctx.fillText(lbl, x, 88);
  }
  ctx.font = '600 18px monospace';
  ctx.fillStyle = '#96826F';
  ctx.textAlign = 'left';
  ctx.fillText('ADDRESSABLE CONTEXT HEAP [0 .. 480t] · CONTIGUOUS PACKING', 44, 148);

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

function makeHatchTexture() {
  const c = document.createElement('canvas');
  c.width = 128;
  c.height = 128;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#2B1516';
  ctx.fillRect(0, 0, 128, 128);
  ctx.strokeStyle = '#E05A58';
  ctx.lineWidth = 10;
  for (let x = -128; x < 256; x += 28) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x + 128, 128);
    ctx.stroke();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(2, 2);
  return tex;
}

export function initTopoHero({
  canvas,
  pinsLayer,
  fallbackEl,
  toggleMotionBtn,
  resetViewBtn,
  registerFrame,
  onSelectControl,
  pinned: initialPinned = true,
  onTelemetry,
}) {
  if (!canvas) return null;

  let glAvailable = false;
  try {
    const probe = document.createElement('canvas');
    glAvailable = Boolean(probe.getContext('webgl2') || probe.getContext('webgl'));
  } catch {
    glAvailable = false;
  }

  let renderer;
  if (!glAvailable) {
    if (fallbackEl) fallbackEl.hidden = false;
    canvas.style.display = 'none';
    return null;
  }
  try {
    renderer = new THREE.WebGLRenderer({
      canvas,
      antialias: true,
      alpha: false,
      powerPreference: 'high-performance',
    });
  } catch {
    if (fallbackEl) fallbackEl.hidden = false;
    canvas.style.display = 'none';
    return null;
  }

  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  const scene = new THREE.Scene();
  // Warm Basalt Studio Monochrome backdrop (3dviz-pro-max knowledge.style-monochrome-study)
  scene.background = new THREE.Color(0x14100d);
  scene.fog = new THREE.FogExp2(0x3a3028, 0.015);

  const camera = new THREE.PerspectiveCamera(40, 1.5, 0.1, 80);

  // Lighting rig: 6:1 warm key:fill + mineral bone rim
  const keyLight = new THREE.DirectionalLight(0xf3e6d2, 2.8);
  keyLight.position.set(-4.8, 6.8, 5.2);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(2048, 2048);
  keyLight.shadow.camera.near = 1;
  keyLight.shadow.camera.far = 24;
  keyLight.shadow.camera.left = -5;
  keyLight.shadow.camera.right = 5;
  keyLight.shadow.camera.top = 4;
  keyLight.shadow.camera.bottom = -4;
  keyLight.shadow.bias = -0.0002;
  keyLight.shadow.normalBias = 0.02;
  scene.add(keyLight);

  const hemiLight = new THREE.HemisphereLight(0x6b5a4a, 0x14100d, 0.45);
  scene.add(hemiLight);

  const rimLight = new THREE.DirectionalLight(0xded2c0, 1.15);
  rimLight.position.set(5.2, 2.4, -4.8);
  scene.add(rimLight);

  const rig = new THREE.Group();
  rig.position.set(0, -0.35, 0);
  scene.add(rig);

  // Warm basalt monochrome materials (5-step ramp: #14100d, #2f261f, #5c4d40, #96826f, #ded2c0)
  const matVoid = new THREE.MeshStandardMaterial({ color: 0x1a1512, roughness: 0.72, metalness: 0.15 });
  const matPlinth = new THREE.MeshStandardMaterial({ color: 0x2f261f, roughness: 0.62, metalness: 0.08 });
  const matBlockMid = new THREE.MeshStandardMaterial({ color: 0x5c4d40, roughness: 0.54, metalness: 0.06 });
  const matStone = new THREE.MeshStandardMaterial({ color: 0x96826f, roughness: 0.50, metalness: 0.05 });
  const matBone = new THREE.MeshStandardMaterial({ color: 0xded2c0, roughness: 0.45, metalness: 0.04 });
  const matPass = new THREE.MeshStandardMaterial({ color: 0x0e352c, roughness: 0.42, metalness: 0.12 });
  const matPassRim = new THREE.MeshStandardMaterial({ color: 0x4db89c, roughness: 0.35, metalness: 0.15 });
  const matBlue = new THREE.MeshStandardMaterial({ color: 0x518dd2, roughness: 0.35, metalness: 0.18 });
  const matHatch = new THREE.MeshStandardMaterial({
    map: makeHatchTexture(),
    roughness: 0.58,
    metalness: 0.08,
  });

  // 0. Floor datum plane + Main Monolithic Address Bed [0 .. 480t]
  const floorPlane = new THREE.Mesh(new THREE.PlaneGeometry(34, 24), matVoid);
  floorPlane.rotation.x = -Math.PI / 2;
  floorPlane.position.y = -0.32;
  floorPlane.receiveShadow = true;
  rig.add(floorPlane);

  const plinthSub = new THREE.Mesh(bevelledBoxGeo(6.9, 0.28, 2.85, 0.04, 0.02), matVoid);
  plinthSub.position.set(0.15, -0.18, 0);
  plinthSub.castShadow = true;
  plinthSub.receiveShadow = true;
  rig.add(plinthSub);

  const plinthMain = new THREE.Mesh(bevelledBoxGeo(6.55, 0.32, 2.45, 0.04, 0.02), matPlinth);
  plinthMain.position.set(0.15, 0.12, 0);
  plinthMain.castShadow = true;
  plinthMain.receiveShadow = true;
  rig.add(plinthMain);

  // Front engraved [0 .. 480t] address rail strip
  const scaleMat = new THREE.MeshStandardMaterial({ map: makeScaleTexture(), roughness: 0.52, metalness: 0.06 });
  const scalePlate = new THREE.Mesh(new THREE.PlaneGeometry(6.1, 0.62), scaleMat);
  scalePlate.rotation.x = -Math.PI / 2;
  scalePlate.position.set(0.15, 0.286, 0.86);
  scalePlate.receiveShadow = true;
  rig.add(scalePlate);

  // Control groups for subtle vertical highlight elevation
  const controlGroups = [new THREE.Group(), new THREE.Group(), new THREE.Group(), new THREE.Group(), new THREE.Group()];
  controlGroups.forEach((g) => rig.add(g));

  // 1. Control 1: Contiguous Prefix Blocks (AGENTS, GEMINI, QUIET) packed before 480t guard
  const blkAgents = new THREE.Mesh(bevelledBoxGeo(0.95, 0.62, 1.05, 0.04, 0.02), matBlockMid);
  blkAgents.position.set(-2.35, 0.59, -0.14);
  blkAgents.castShadow = true;
  blkAgents.receiveShadow = true;
  controlGroups[0].add(blkAgents);

  const blkGemini = new THREE.Mesh(bevelledBoxGeo(0.76, 0.62, 1.05, 0.04, 0.02), matStone);
  blkGemini.position.set(-1.45, 0.59, -0.14);
  blkGemini.castShadow = true;
  blkGemini.receiveShadow = true;
  controlGroups[0].add(blkGemini);

  // 2. Control 2: 4-Gate Hook Anvil + Hard 480t Guard Wall + Blocked Hatched Drift Probe
  const hookBase = new THREE.Mesh(bevelledBoxGeo(0.92, 0.50, 1.05, 0.04, 0.02), matPass);
  hookBase.position.set(-0.56, 0.53, -0.14);
  hookBase.castShadow = true;
  hookBase.receiveShadow = true;
  controlGroups[1].add(hookBase);

  for (let i = 0; i < 4; i++) {
    const fin = new THREE.Mesh(bevelledBoxGeo(0.14, 0.24, 0.88, 0.02, 0.01), matPassRim);
    fin.position.set(-0.88 + i * 0.21, 0.88, -0.14);
    fin.castShadow = true;
    controlGroups[1].add(fin);
  }

  // Hard 480t boundary wall separating packed E1 slabs from rejected drift
  const capWall = new THREE.Mesh(bevelledBoxGeo(0.14, 1.24, 1.48, 0.02, 0.015), matBone);
  capWall.position.set(1.62, 0.90, -0.10);
  capWall.castShadow = true;
  capWall.receiveShadow = true;
  rig.add(capWall);

  const capRule = new THREE.Mesh(bevelledBoxGeo(0.16, 0.10, 1.50, 0.01, 0.008), matBlue);
  capRule.position.set(1.62, 1.48, -0.10);
  rig.add(capRule);

  // Rejected unpruned/malicious drift probe quarantined outside the 480t wall
  const driftProbe = new THREE.Mesh(bevelledBoxGeo(0.68, 0.72, 0.96, 0.04, 0.02), matHatch);
  driftProbe.position.set(2.48, 0.64, -0.14);
  driftProbe.castShadow = true;
  driftProbe.receiveShadow = true;
  controlGroups[1].add(driftProbe);

  // 3. Control 3: 33-Rule Workspace Audit Caliper Span
  const caliperBlock = new THREE.Mesh(bevelledBoxGeo(0.76, 0.76, 1.05, 0.04, 0.02), matBone);
  caliperBlock.position.set(0.34, 0.66, -0.14);
  caliperBlock.castShadow = true;
  caliperBlock.receiveShadow = true;
  controlGroups[2].add(caliperBlock);

  const caliperJaw = new THREE.Mesh(bevelledBoxGeo(0.92, 0.14, 1.22, 0.02, 0.01), matStone);
  caliperJaw.position.set(0.34, 1.10, -0.14);
  caliperJaw.castShadow = true;
  controlGroups[2].add(caliperJaw);

  // 4. Control 4: Rotary Parity Lock Ring (reconciliation control loop)
  const lockGroup = new THREE.Group();
  lockGroup.position.set(1.16, 0.78, -0.14);
  const lockBase = new THREE.Mesh(bevelledBoxGeo(0.68, 0.34, 1.05, 0.04, 0.02), matBlockMid);
  lockBase.position.set(1.16, 0.45, -0.14);
  lockBase.castShadow = true;
  controlGroups[3].add(lockBase);

  const lockRing = new THREE.Mesh(new THREE.TorusGeometry(0.34, 0.075, 16, 40), matBone);
  lockRing.castShadow = true;
  lockGroup.add(lockRing);

  const lockPin = new THREE.Mesh(bevelledBoxGeo(0.11, 0.46, 0.11, 0.02, 0.008), matBlue);
  lockPin.position.set(0, 0.16, 0.03);
  lockGroup.add(lockPin);
  controlGroups[3].add(lockGroup);

  // 5. Control 5: Elevated Provenance Monograph Slab (stacked on right datum bay)
  const monoLower = new THREE.Mesh(bevelledBoxGeo(0.92, 0.24, 1.06, 0.03, 0.015), matStone);
  monoLower.position.set(2.48, 0.40, 0.56);
  monoLower.castShadow = true;
  controlGroups[4].add(monoLower);

  const monoUpper = new THREE.Mesh(bevelledBoxGeo(0.84, 0.18, 0.96, 0.03, 0.015), matBone);
  monoUpper.position.set(2.48, 0.62, 0.56);
  monoUpper.castShadow = true;
  controlGroups[4].add(monoUpper);

  // Anchor coordinates for floating HTML pins 01..05
  const anchorPoints = [
    new THREE.Vector3(-1.90, 0.96, -0.14),
    new THREE.Vector3(-0.56, 1.38, -0.14),
    new THREE.Vector3(0.34, 1.06, -0.14),
    new THREE.Vector3(1.16, 1.36, -0.14),
    new THREE.Vector3(2.48, 0.80, 0.56),
  ];

  // Active halo ring beneath selected control
  const activeBeacon = new THREE.Mesh(
    new THREE.RingGeometry(0.28, 0.38, 32),
    new THREE.MeshBasicMaterial({ color: 0x518dd2, side: THREE.DoubleSide })
  );
  activeBeacon.rotation.x = -Math.PI / 2;
  activeBeacon.position.set(-1.90, 0.295, -0.14);
  rig.add(activeBeacon);

  // Build interactive pin DOM overlays
  const pinButtons = [];
  if (pinsLayer) {
    pinsLayer.innerHTML = '';
    CONTROLS.forEach((ctrl, idx) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'map-pin';
      btn.style.setProperty('--i', String(idx));
      btn.setAttribute('aria-pressed', idx === 0 ? 'true' : 'false');
      btn.setAttribute('aria-label', `${ctrl.title}: ${ctrl.metric}`);
      btn.innerHTML = `<span class="map-pin-circle">${ctrl.id}</span><span class="map-pin-label">${ctrl.code}</span>`;
      btn.addEventListener('click', () => activateControl(ctrl, { fromClick: true }));
      pinsLayer.appendChild(btn);
      pinButtons.push(btn);
    });
  }

  let pinned = initialPinned;
  let reducedMotion = isReducedMotion();
  let userPaused = false;
  let userUnpaused = false;
  let scrollP = 0;
  let selectedId = 1;
  let manualLock = false;
  let canvasInView = true;
  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver(
      (entries) => {
        canvasInView = entries.some((e) => e.isIntersecting);
        if (canvasInView) dirty = true;
      },
      { rootMargin: '120px 0px', threshold: 0.01 }
    );
    io.observe(canvas);
  }
  let dirty = true;
  let hasInitialPaint = false;
  let animTime = 0;
  let idleWeight = 0;
  let isDragging = false;
  let recentering = false;
  let lastPointer = { x: 0, y: 0 };
  const dragOffset = { theta: 0, phi: 0 };
  const currentSpherical = {
    theta: CAMERA_KEYFRAMES[0].theta,
    phi: CAMERA_KEYFRAMES[0].phi,
    radius: CAMERA_KEYFRAMES[0].radius,
    look: [...CAMERA_KEYFRAMES[0].look],
  };
  const groupLift = [0.06, 0, 0, 0, 0];

  function activateControl(ctrl, { fromClick = false } = {}) {
    if (!ctrl) return;
    if (fromClick) manualLock = true;
    const prevId = selectedId;
    selectedId = ctrl.id;
    pinButtons.forEach((b, i) => {
      b.setAttribute('aria-pressed', CONTROLS[i].id === selectedId ? 'true' : 'false');
    });
    const pt = anchorPoints[ctrl.id - 1];
    activeBeacon.position.set(pt.x, 0.295, pt.z);
    dirty = true;
    if (typeof onSelectControl === 'function') {
      onSelectControl(ctrl, { direction: ctrl.id - prevId, fromClick });
    }
  }

  // Pointer orbit interaction
  canvas.addEventListener('pointerdown', (e) => {
    isDragging = true;
    recentering = false;
    lastPointer = { x: e.clientX, y: e.clientY };
    try { canvas.setPointerCapture(e.pointerId); } catch {}
    dirty = true;
  });

  canvas.addEventListener('pointermove', (e) => {
    if (!isDragging) return;
    const dx = e.clientX - lastPointer.x;
    const dy = e.clientY - lastPointer.y;
    lastPointer = { x: e.clientX, y: e.clientY };
    dragOffset.theta = clamp(dragOffset.theta - dx * 0.006, -1.1, 1.1);
    dragOffset.phi = clamp(dragOffset.phi - dy * 0.005, -0.42, 0.36);
    dirty = true;
  });

  const endDrag = (e) => {
    if (!isDragging) return;
    isDragging = false;
    try { canvas.releasePointerCapture(e.pointerId); } catch {}
    dirty = true;
  };
  canvas.addEventListener('pointerup', endDrag);
  canvas.addEventListener('pointercancel', endDrag);

  if (toggleMotionBtn) {
    const syncMotionBtn = () => {
      const paused = userPaused || (reducedMotion && !userUnpaused);
      toggleMotionBtn.setAttribute('aria-pressed', paused ? 'true' : 'false');
      toggleMotionBtn.textContent = paused ? 'RESUME 3D' : 'PAUSE 3D';
    };
    toggleMotionBtn.addEventListener('click', () => {
      if (reducedMotion && !userUnpaused) {
        userUnpaused = true;
        userPaused = false;
      } else {
        userPaused = !userPaused;
      }
      syncMotionBtn();
      dirty = true;
    });
    syncMotionBtn();
  }

  if (resetViewBtn) {
    resetViewBtn.addEventListener('click', () => {
      manualLock = false;
      recentering = true;
      activateControl(CONTROLS[0]);
      dirty = true;
    });
  }

  canvas.addEventListener('webglcontextlost', (e) => {
    e.preventDefault();
    if (fallbackEl) fallbackEl.hidden = false;
    canvas.style.display = 'none';
  });

  function resizeCanvas() {
    const w = Math.max(1, canvas.clientWidth);
    const h = Math.max(1, canvas.clientHeight);
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    dirty = true;
  }
  observeResize(canvas, resizeCanvas);
  resizeCanvas();

  function setScrollProgress(p) {
    const next = clamp(p, 0, 1);
    if (Math.abs(next - scrollP) > 1e-4) {
      if (Math.abs(next - scrollP) > 0.012) {
        manualLock = false;
      }
      scrollP = next;
      dirty = true;
    }
  }

  function setPinned(v) {
    pinned = Boolean(v);
    dirty = true;
  }

  function setReducedMotion(v) {
    reducedMotion = Boolean(v);
    dirty = true;
  }

  const tmpVec = new THREE.Vector3();
  const pinLast = CONTROLS.map(() => '');

  function emitHud(storyRatio) {
    if (typeof onTelemetry !== 'function') return;
    const azDeg = ((Math.round((currentSpherical.theta * 180) / Math.PI) % 360) + 360) % 360;
    const elDeg = Math.round(90 - (currentSpherical.phi * 180) / Math.PI);
    const routePct = Math.round(clamp(storyRatio, 0, 1) * 100);
    onTelemetry({ azDeg, elDeg, routePct });
  }

  function tick(_now, dt) {
    if (!canvasInView && hasInitialPaint) return;
    const motionOn = !userPaused && (!reducedMotion || userUnpaused);
    if (motionOn) animTime += dt;

    const storyFrac = pinned ? range(scrollP, STORY_START, STORY_END) : 0;
    const rawStoryPos = pinned ? dwellSteps(storyFrac, CONTROLS.length, LEG_DWELL) : selectedId - 1;
    const storyPos = (pinned && !manualLock) ? rawStoryPos : selectedId - 1;
    const activeCtrlIdx = clamp(Math.round(storyPos), 0, CONTROLS.length - 1);

    if (pinned && !manualLock && CONTROLS[activeCtrlIdx].id !== selectedId && Math.abs(storyPos - activeCtrlIdx) < ARRIVAL_EPS) {
      activateControl(CONTROLS[activeCtrlIdx]);
    }

    // Rotate the Parity Lock Ring smoothly across scroll & motion
    const targetRotZ = -(storyPos / Math.max(1, CONTROLS.length - 1)) * Math.PI * 1.5;
    lockGroup.rotation.z = lerp(lockGroup.rotation.z, targetRotZ, reducedMotion ? 1 : clamp(1 - Math.exp(-8 * dt)));

    // Subtle lift on currently active slab group
    let groupsMoving = false;
    const gk = reducedMotion && !userUnpaused ? 1 : clamp(1 - Math.exp(-12 * dt));
    controlGroups.forEach((grp, idx) => {
      const tgt = CONTROLS[idx].id === selectedId ? 0.08 : 0.0;
      const diff = tgt - groupLift[idx];
      if (Math.abs(diff) > 0.001) groupsMoving = true;
      groupLift[idx] += diff * gk;
      grp.position.y = groupLift[idx];
    });

    // Camera crane + idle drift
    const cam = sampleCameraCrane(storyPos);
    const idleAllowed = motionOn && !isDragging && (!pinned || scrollP <= 0.02);
    const idleTarget = idleAllowed ? 1 : 0;
    idleWeight += (idleTarget - idleWeight) * clamp(1 - Math.exp(-3 * dt));
    if (Math.abs(idleTarget - idleWeight) < 0.01) idleWeight = idleTarget;
    const idleYaw = Math.sin(animTime * 0.45) * 0.07 * idleWeight;
    const idlePitch = Math.cos(animTime * 0.34) * 0.018 * idleWeight;

    if (recentering && !isDragging) {
      const rk = clamp(1 - Math.exp(-5 * dt));
      dragOffset.theta *= (1 - rk);
      dragOffset.phi *= (1 - rk);
      if (Math.abs(dragOffset.theta) < 1e-3 && Math.abs(dragOffset.phi) < 1e-3) {
        dragOffset.theta = 0;
        dragOffset.phi = 0;
        recentering = false;
      }
    }

    const desiredTheta = cam.theta + dragOffset.theta + idleYaw;
    const desiredPhi = clamp(cam.phi + dragOffset.phi + idlePitch, 0.56, 1.22);
    const camErr = Math.max(
      Math.abs(desiredTheta - currentSpherical.theta),
      Math.abs(desiredPhi - currentSpherical.phi),
      Math.abs(cam.radius - currentSpherical.radius) * 0.1,
      Math.abs(cam.lx - currentSpherical.look[0]) * 0.1,
      Math.abs(cam.ly - currentSpherical.look[1]) * 0.1,
      Math.abs(cam.lz - currentSpherical.look[2]) * 0.1
    );
    const blend = (reducedMotion && !userUnpaused) || camErr < 5e-4 ? 1.0 : clamp(1 - Math.exp(-8 * dt));
    currentSpherical.theta += (desiredTheta - currentSpherical.theta) * blend;
    currentSpherical.phi += (desiredPhi - currentSpherical.phi) * blend;
    currentSpherical.radius += (cam.radius - currentSpherical.radius) * blend;
    currentSpherical.look[0] += (cam.lx - currentSpherical.look[0]) * blend;
    currentSpherical.look[1] += (cam.ly - currentSpherical.look[1]) * blend;
    currentSpherical.look[2] += (cam.lz - currentSpherical.look[2]) * blend;

    const beaconPulse = motionOn ? 1 + 0.12 * Math.sin(animTime * 3.4) : 1.0;
    activeBeacon.scale.setScalar(beaconPulse);

    const animating = groupsMoving || recentering || isDragging || camErr > 5e-4 || idleWeight > 0 || motionOn;
    if (!animating && !dirty && hasInitialPaint) return;
    dirty = false;

    const r = currentSpherical.radius;
    const sinPhi = Math.sin(currentSpherical.phi);
    camera.position.set(
      currentSpherical.look[0] + r * sinPhi * Math.sin(currentSpherical.theta),
      currentSpherical.look[1] + r * Math.cos(currentSpherical.phi),
      currentSpherical.look[2] + r * sinPhi * Math.cos(currentSpherical.theta)
    );
    camera.lookAt(currentSpherical.look[0], currentSpherical.look[1], currentSpherical.look[2]);
    camera.updateMatrixWorld();

    renderer.render(scene, camera);
    if (!hasInitialPaint && pinsLayer) pinsLayer.classList.add('is-ready');
    hasInitialPaint = true;

    const w = canvas.clientWidth;
    const h = canvas.clientHeight;
    if (w > 0 && h > 0) {
      anchorPoints.forEach((anchor, idx) => {
        tmpVec.copy(anchor);
        tmpVec.y += groupLift[idx] + 0.16;
        rig.localToWorld(tmpVec);
        tmpVec.project(camera);
        const sx = (tmpVec.x * 0.5 + 0.5) * w;
        const sy = (-tmpVec.y * 0.5 + 0.5) * h;
        const btn = pinButtons[idx];
        if (btn) {
          const t = `translate3d(${sx.toFixed(1)}px, ${sy.toFixed(1)}px, 0) translate(-50%, -100%)`;
          if (t !== pinLast[idx]) {
            pinLast[idx] = t;
            btn.style.transform = t;
          }
        }
      });
    }

    emitHud(0.88125);
  }

  activateControl(CONTROLS[0]);
  tick(performance.now(), 0.016);
  registerFrame(tick);

  return {
    setScrollProgress,
    setPinned,
    setReducedMotion,
    selectControl(id) {
      const found = CONTROLS.find((c) => c.id === id);
      if (found) activateControl(found, { fromClick: true });
    },
  };
}
