import * as THREE from '../vendor/three.module.min.js';
import { isReducedMotion, observeResize, onFrame } from './scroll-engine.js';
import { clamp, dwellSteps, easeInOutCubic, easeOutCubic, lerp, range, sampleStops } from './scroll-math.js';

export const CONTROLS = [
  {
    id: 1,
    code: 'PREFIX',
    title: '01 · Bounded Always-On Prefix',
    metric: '465t / 480t Cap · 35 ICM Routes (<8,000t)',
    tier: 'E1',
    detail: 'Keep AGENTS.md + GEMINI.md lean at 465 estimated tokens so prompt caches stay warm across long coding sessions.',
    pos: [-2.45, 0.45],
  },
  {
    id: 2,
    code: 'HOOKS',
    title: '02 · 4-Event Execution Firewall',
    metric: '157 / 157 Live · 100.0% · 53.96ms p50',
    tier: 'E1',
    detail: 'Intercept nested rm -rf wrappers, .env reads, force-added plan drafts, and runaway Stop loops before execution.',
    pos: [-0.95, -0.82],
  },
  {
    id: 3,
    code: 'AUDIT',
    title: '03 · Zero-Dep Workspace Auditor',
    metric: '1.0000 Rule F1 · 33 Rules · 0 FP',
    tier: 'E1',
    detail: 'Diagnose prompt bloat, noisy test runners, session swaps, and subagent write risks across Python 3.12 stdlib.',
    pos: [0.55, -0.32],
  },
  {
    id: 4,
    code: 'EVALS',
    title: '04 · 5-Layer CI Regression Loop',
    metric: '115 Tests · 33/33 Corpus · 5,032.7 t/s',
    tier: 'E1',
    detail: 'Lock every PR behind SHA-256 immutable corpus cases, strict anti-slop prose checks, and monotonic metric floors.',
    pos: [1.62, 0.58],
  },
  {
    id: 5,
    code: 'PAPER',
    title: '05 · 12-Page Technical Report',
    metric: '12 Pages · 45 Sources · 0 E0 Claims',
    tier: 'E2/E1',
    detail: 'Reproducible methodology, formal shell-normalization proofs, and PaperOrchestra quality audits grounded in sources/registry.json.',
    pos: [2.72, 0.12],
  },
];

// One camera keyframe per control: the crane holds while the runner dwells on
// a control and moves only while the route travels to the next one.
const CAMERA_KEYFRAMES = [
  { theta: 0.56, phi: 0.85, radius: 15.6, look: [0.08, 0.24, 0.08] },
  { theta: 0.35, phi: 0.78, radius: 14.7, look: [-0.35, 0.28, -0.22] },
  { theta: 0.10, phi: 0.72, radius: 13.9, look: [0.35, 0.38, -0.12] },
  { theta: -0.08, phi: 0.76, radius: 14.3, look: [1.05, 0.42, 0.24] },
  { theta: -0.20, phi: 0.83, radius: 14.9, look: [1.55, 0.30, 0.12] },
];

// Scroll story timing (fractions of the pinned hero's scroll span).
const STORY_START = 0.03; // lead-in before leg 1 starts
const STORY_END = 0.88; // finish hold on control 5 after this
const LEG_DWELL = 0.32; // share of each leg spent resting on its control
const ARRIVAL_EPS = 0.02; // a control is "punched" when the head is this close

const OVERPRINT_OPACITY = 0.5;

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

function heightAt(x, z) {
  const n1 = Math.sin(x * 0.52 + 0.35) * Math.cos(z * 0.58 - 0.2);
  const n2 = 0.55 * Math.sin(x * 1.12 - z * 0.85);
  const summitNorth = 1.48 * Math.exp(-((x - 1.35) ** 2 / 4.2 + (z + 1.85) ** 2 / 2.8));
  const ridgeWest = 0.96 * Math.exp(-((x + 2.2) ** 2 / 3.8 + (z + 0.45) ** 2 / 3.4));
  const knollSE = 1.02 * Math.exp(-((x - 2.3) ** 2 / 2.6 + (z - 1.55) ** 2 / 2.2));
  const marshBasin = -0.82 * Math.exp(-((x + 1.45) ** 2 / 3.2 + (z - 1.35) ** 2 / 2.1));
  const centralPass = 0.25 * Math.exp(-((x - 0.15) ** 2 / 4.8 + (z - 0.1) ** 2 / 4.8));
  return Math.max(0.03, 0.52 + 0.22 * n1 + 0.14 * n2 + summitNorth + ridgeWest + knollSE + marshBasin + centralPass);
}

const TERRAIN_VERT = `
  varying float vElev;
  varying vec3 vNormalW;
  varying vec2 vWorldXZ;
  void main() {
    vec4 worldPos = modelMatrix * vec4(position, 1.0);
    vElev = position.z;
    vWorldXZ = vec2(position.x, -position.y);
    vNormalW = normalize(mat3(modelMatrix) * normal);
    gl_Position = projectionMatrix * viewMatrix * worldPos;
  }
`;

const TERRAIN_FRAG = `
  varying float vElev;
  varying vec3 vNormalW;
  varying vec2 vWorldXZ;

  void main() {
    float x = vWorldXZ.x;
    float z = vWorldXZ.y;
    float e = vElev;

    vec3 runnableWhite = vec3(0.969, 0.961, 0.922);
    vec3 oliveThicket  = vec3(0.620, 0.690, 0.400);
    vec3 openGold      = vec3(0.941, 0.776, 0.294);
    vec3 contourInk    = vec3(0.478, 0.302, 0.145);

    float clearingField = sin(x * 0.82 - 0.6) * cos(z * 0.74 + 0.4) + 0.45 * sin(x * 1.4 + z * 0.9);
    float forestField   = cos(x * 0.72 + z * 0.92) + 0.35 * sin(z * 1.6);

    vec3 baseCol = runnableWhite;
    float forestMask = smoothstep(0.10, 0.52, forestField) * (1.0 - smoothstep(1.22, 1.56, e));
    baseCol = mix(baseCol, oliveThicket, forestMask * 0.86);

    float goldMask = smoothstep(0.25, 0.64, clearingField) * (1.0 - smoothstep(0.95, 1.38, e));
    baseCol = mix(baseCol, openGold, goldMask * 0.90);

    float summitMask = smoothstep(1.38, 1.72, e);
    baseCol = mix(baseCol, vec3(0.985, 0.980, 0.952), summitMask);

    float pondFront = exp(-(pow((x + 1.32) / 1.02, 2.0) + pow((z - 1.32) / 0.80, 2.0)));
    float pondEast = exp(-(pow((x - 1.62) / 0.70, 2.0) + pow((z - 0.96) / 0.56, 2.0)));
    float basinZone = clamp(pondFront + pondEast * 0.85, 0.0, 1.0);
    float waterMask = smoothstep(0.42, 0.65, basinZone) * (1.0 - smoothstep(0.46, 0.72, e));
    float dashGrid = smoothstep(0.72, 0.94, sin(z * 42.0)) * smoothstep(0.08, 0.62, sin(x * 18.0));
    vec3 waterCol = mix(vec3(0.427, 0.698, 0.867), vec3(0.251, 0.525, 0.722), dashGrid * 0.34);
    baseCol = mix(baseCol, waterCol, waterMask * 0.92);

    // Screen-space derivative anti-aliased ISOM contours (zero slope moire)
    float scaleMinor = e * 9.5;
    float fwMinor = max(fwidth(scaleMinor), 0.002);
    float distMinor = abs(fract(scaleMinor + 0.5) - 0.5);
    float minorAA = clamp(1.0 - smoothstep(fwMinor * 0.35, fwMinor * 1.15, distMinor), 0.0, 1.0);
    float minorLine = minorAA * (1.0 - smoothstep(0.32, 0.72, fwMinor)) * (1.0 - waterMask);

    float scaleMajor = e * (9.5 / 4.0);
    float fwMajor = max(fwidth(scaleMajor), 0.0015);
    float distMajor = abs(fract(scaleMajor + 0.5) - 0.5);
    float majorAA = clamp(1.0 - smoothstep(fwMajor * 0.45, fwMajor * 1.35, distMajor), 0.0, 1.0);
    float majorLine = majorAA * (1.0 - smoothstep(0.35, 0.78, fwMajor)) * (1.0 - waterMask);

    baseCol = mix(baseCol, contourInk, minorLine * 0.34);
    baseCol = mix(baseCol, contourInk * 0.72, majorLine * 0.64);

    vec3 lightDir = normalize(vec3(-0.55, 0.85, 0.42));
    float diff = clamp(dot(normalize(vNormalW), lightDir), 0.0, 1.0);
    float shade = 0.74 + 0.34 * diff;

    gl_FragColor = vec4(baseCol * shade, 1.0);
  }
`;

const SHADOW_VERT = `
  varying vec2 vUv;
  void main() {
    vUv = uv;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;

const SHADOW_FRAG = `
  varying vec2 vUv;
  void main() {
    vec2 p = abs(vUv - 0.5) * 2.0;
    vec2 q = max(p - vec2(0.58, 0.58), 0.0);
    float d = length(q) / 0.42;
    float alpha = (1.0 - smoothstep(0.0, 1.0, d)) * 0.13;
    gl_FragColor = vec4(0.082, 0.094, 0.129, alpha);
  }
`;

function buildSideWallGeometry(W, D, segX, segZ) {
  const positions = [];
  const normals = [];
  const colors = [];
  const topSoil = new THREE.Color('#9B6A3A');
  const deepEarth = new THREE.Color('#66411F');
  const yFloor = -0.52;

  function addStrip(pts, nx, ny, nz) {
    for (let i = 0; i < pts.length - 1; i++) {
      const [x0, y0, z0] = pts[i];
      const [x1, y1, z1] = pts[i + 1];
      positions.push(x0, y0, z0, x0, yFloor, z0, x1, y1, z1);
      positions.push(x1, y1, z1, x0, yFloor, z0, x1, yFloor, z1);
      for (let k = 0; k < 6; k++) {
        normals.push(nx, ny, nz);
      }
      colors.push(
        topSoil.r, topSoil.g, topSoil.b,
        deepEarth.r, deepEarth.g, deepEarth.b,
        topSoil.r, topSoil.g, topSoil.b,
        topSoil.r, topSoil.g, topSoil.b,
        deepEarth.r, deepEarth.g, deepEarth.b,
        deepEarth.r, deepEarth.g, deepEarth.b
      );
    }
  }

  const front = [];
  for (let i = 0; i <= segX; i++) {
    const x = -W / 2 + (i / segX) * W;
    front.push([x, heightAt(x, D / 2), D / 2]);
  }
  addStrip(front, 0, 0, 1);

  const right = [];
  for (let i = 0; i <= segZ; i++) {
    const z = D / 2 - (i / segZ) * D;
    right.push([W / 2, heightAt(W / 2, z), z]);
  }
  addStrip(right, 1, 0, 0);

  const back = [];
  for (let i = 0; i <= segX; i++) {
    const x = W / 2 - (i / segX) * W;
    back.push([x, heightAt(x, -D / 2), -D / 2]);
  }
  addStrip(back, 0, 0, -1);

  const left = [];
  for (let i = 0; i <= segZ; i++) {
    const z = -D / 2 + (i / segZ) * D;
    left.push([-W / 2, heightAt(-W / 2, z), z]);
  }
  addStrip(left, -1, 0, 0);

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('normal', new THREE.Float32BufferAttribute(normals, 3));
  geo.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  return geo;
}

export function initTopoHero({
  canvas,
  pinsLayer,
  fallbackEl,
  toggleMotionBtn,
  resetViewBtn,
  onSelectControl,
  onTelemetry,
  registerFrame = onFrame,
  pinned: initialPinned = true,
}) {
  let reducedMotion = isReducedMotion();

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  } catch {
    renderer = null;
  }

  if (!renderer) {
    if (fallbackEl) fallbackEl.hidden = false;
    canvas.style.display = 'none';
    return {
      setScrollProgress() {},
      setPinned() {},
      setReducedMotion() {},
      selectControl() {},
    };
  }

  let contextLost = false;
  canvas.addEventListener('webglcontextlost', (e) => {
    e.preventDefault();
    contextLost = true;
    if (fallbackEl) fallbackEl.hidden = false;
    canvas.style.display = 'none';
  });
  canvas.addEventListener('webglcontextrestored', () => {
    contextLost = false;
    if (fallbackEl) fallbackEl.hidden = true;
    canvas.style.display = '';
    dirty = true;
  });

  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setClearColor(0x000000, 0);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(31, 1, 0.1, 60);

  const dragOffset = { theta: 0, phi: 0 };
  // Deep copy: the smoothed camera state must never alias keyframe arrays.
  const start = CAMERA_KEYFRAMES[0];
  const currentSpherical = { theta: start.theta, phi: start.phi, radius: start.radius, look: [...start.look] };

  const rig = new THREE.Group();
  rig.position.y = -0.14;
  scene.add(rig);

  scene.add(new THREE.HemisphereLight('#FFFDF7', '#7A5433', 0.92));
  const dirLight = new THREE.DirectionalLight('#FFFFFF', 0.95);
  dirLight.position.set(-5, 9, 5);
  scene.add(dirLight);

  const shadowGeo = new THREE.PlaneGeometry(9.6, 8.4);
  shadowGeo.rotateX(-Math.PI / 2);
  const shadowMat = new THREE.ShaderMaterial({
    vertexShader: SHADOW_VERT,
    fragmentShader: SHADOW_FRAG,
    transparent: true,
    depthWrite: false,
  });
  const shadowPlane = new THREE.Mesh(shadowGeo, shadowMat);
  shadowPlane.position.y = -0.66;
  rig.add(shadowPlane);

  const W = 8.0;
  const D = 6.8;
  const segX = 148;
  const segZ = 128;
  const planeGeo = new THREE.PlaneGeometry(W, D, segX, segZ);
  const posAttr = planeGeo.attributes.position;
  for (let i = 0; i < posAttr.count; i++) {
    const px = posAttr.getX(i);
    const pyAsZ = -posAttr.getY(i);
    posAttr.setZ(i, heightAt(px, pyAsZ));
  }
  planeGeo.computeVertexNormals();
  planeGeo.rotateX(-Math.PI / 2);

  const terrainMat = new THREE.ShaderMaterial({
    vertexShader: TERRAIN_VERT,
    fragmentShader: TERRAIN_FRAG,
    extensions: { derivatives: true },
  });
  rig.add(new THREE.Mesh(planeGeo, terrainMat));

  const wallGeo = buildSideWallGeometry(W, D, segX, segZ);
  rig.add(new THREE.Mesh(wallGeo, new THREE.MeshLambertMaterial({ vertexColors: true })));

  const routeAnchors = CONTROLS.map((c) => {
    const [cx, cz] = c.pos;
    return new THREE.Vector3(cx, heightAt(cx, cz) + 0.16, cz);
  });
  const curve = new THREE.CatmullRomCurve3(routeAnchors, false, 'catmullrom', 0.45);

  // Arc-length fraction of every control along the route. TubeGeometry and
  // getPointAt() are both arc-length parameterised, so these line up exactly
  // with the tube's draw range and the rider position.
  const LENGTH_DIVISIONS = 400;
  const routeLengths = curve.getLengths(LENGTH_DIVISIONS);
  const routeTotal = routeLengths[LENGTH_DIVISIONS] || 1;
  const anchorU = CONTROLS.map((_, i) => {
    const k = Math.round((i / (CONTROLS.length - 1)) * LENGTH_DIVISIONS);
    return routeLengths[k] / routeTotal;
  });

  // Course overprint: the planned course in thin ISOM purple (always visible)
  const ghostGeo = new THREE.TubeGeometry(curve, 128, 0.028, 8, false);
  const ghostMat = new THREE.MeshBasicMaterial({
    color: '#6E24B3',
    transparent: true,
    opacity: OVERPRINT_OPACITY,
    depthWrite: false,
  });
  rig.add(new THREE.Mesh(ghostGeo, ghostMat));

  // Runner track: bold tube drawn control-to-control by the scroll story
  const TUBULAR_SEGS = 220;
  const RADIAL_SEGS = 12;
  const TRIS_PER_SEG = RADIAL_SEGS * 6;
  const tubeGeo = new THREE.TubeGeometry(curve, TUBULAR_SEGS, 0.058, RADIAL_SEGS, false);
  rig.add(
    new THREE.Mesh(
      tubeGeo,
      new THREE.MeshStandardMaterial({ color: '#6E24B3', emissive: '#340D59', roughness: 0.30 })
    )
  );

  const pulseOrb = new THREE.Mesh(
    new THREE.SphereGeometry(0.11, 16, 16),
    new THREE.MeshBasicMaterial({ color: '#FFFFFF' })
  );
  const pulseHaloGeo = new THREE.RingGeometry(0.14, 0.23, 24);
  pulseHaloGeo.rotateX(-Math.PI / 2);
  const pulseHalo = new THREE.Mesh(
    pulseHaloGeo,
    new THREE.MeshBasicMaterial({ color: '#6E24B3', side: THREE.DoubleSide, transparent: true, opacity: 0.78 })
  );
  pulseOrb.add(pulseHalo);
  rig.add(pulseOrb);

  // Control punch: one expanding ink ring fired when the runner reaches a control
  const punchGeo = new THREE.RingGeometry(0.17, 0.215, 40);
  punchGeo.rotateX(-Math.PI / 2);
  const punchMat = new THREE.MeshBasicMaterial({
    color: '#6E24B3',
    side: THREE.DoubleSide,
    transparent: true,
    opacity: 0,
    depthWrite: false,
  });
  const punchRing = new THREE.Mesh(punchGeo, punchMat);
  punchRing.visible = false;
  rig.add(punchRing);
  let punchT = -1;

  function firePunch(idx) {
    if (reducedMotion) return;
    punchRing.position.copy(routeAnchors[idx]);
    punchRing.visible = true;
    punchT = 0;
  }

  const markerMeshes = [];
  const markerScales = [];
  const pinButtons = [];
  const pinLast = [];
  let selectedId = 1;
  let manualOverride = false;
  let manualScrollAccum = 0;
  let recentering = false;
  let hoverStabilized = false;
  let scrollP = 0;
  let pinned = Boolean(initialPinned);
  let storyPos = 0;
  let dirty = true;

  if (pinsLayer) pinsLayer.innerHTML = '';

  function activateControl(ctrl, { fromClick = false, punched = false } = {}) {
    if (!ctrl) return;
    const direction = ctrl.id === selectedId ? 0 : ctrl.id > selectedId ? 1 : -1;
    selectedId = ctrl.id;
    pinButtons.forEach((b) =>
      b.setAttribute('aria-pressed', b.dataset.controlId === String(selectedId) ? 'true' : 'false')
    );
    if (fromClick) {
      manualOverride = true;
      manualScrollAccum = 0;
      recentering = false;
      dragOffset.theta = -ctrl.pos[0] * 0.085;
      dragOffset.phi = ctrl.pos[1] * 0.035;
    }
    if (punched || fromClick) firePunch(ctrl.id - 1);
    dirty = true;
    if (onSelectControl) onSelectControl(ctrl, { direction, fromClick });
  }

  CONTROLS.forEach((ctrl, idx) => {
    const anchor = routeAnchors[idx];
    const ringGeo = new THREE.TorusGeometry(0.16, 0.034, 10, 28);
    ringGeo.rotateX(-Math.PI / 2);
    const ringMesh = new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({ color: '#6E24B3' }));
    ringMesh.position.copy(anchor);
    rig.add(ringMesh);
    if (ctrl.id === 5) {
      const outerGeo = new THREE.TorusGeometry(0.24, 0.022, 8, 32);
      outerGeo.rotateX(-Math.PI / 2);
      const outerMesh = new THREE.Mesh(outerGeo, new THREE.MeshBasicMaterial({ color: '#6E24B3' }));
      outerMesh.position.copy(anchor);
      rig.add(outerMesh);
    }
    markerMeshes.push(ringMesh);
    markerScales.push(ctrl.id === selectedId ? 1.32 : 1.0);

    if (pinsLayer) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'map-pin' + (ctrl.id === 1 ? ' is-start' : ctrl.id === 5 ? ' is-finish' : '');
      btn.dataset.controlId = String(ctrl.id);
      btn.style.setProperty('--i', String(idx));
      btn.setAttribute('aria-label', `${ctrl.title} (${ctrl.metric})`);
      btn.setAttribute('aria-pressed', ctrl.id === selectedId ? 'true' : 'false');
      const circleMarkup =
        ctrl.id === 1
          ? `<span class="map-pin-circle"><svg class="map-pin-tri" viewBox="0 0 38 34" aria-hidden="true"><polygon points="19,2 36,32 2,32" fill="#6E24B3" stroke="#FFFFFF" stroke-width="2.5" stroke-linejoin="round"/></svg><span class="map-pin-num">${ctrl.id}</span></span>`
          : `<span class="map-pin-circle">${ctrl.id}</span>`;
      btn.innerHTML = `${circleMarkup}<span class="map-pin-label">${ctrl.code}</span>`;
      btn.addEventListener('pointerenter', () => { hoverStabilized = true; });
      btn.addEventListener('pointerleave', () => { hoverStabilized = false; });
      btn.addEventListener('focus', () => { hoverStabilized = true; });
      btn.addEventListener('blur', () => { hoverStabilized = false; });
      btn.addEventListener('click', () => activateControl(ctrl, { fromClick: true }));
      pinsLayer.appendChild(btn);
      pinButtons.push(btn);
      pinLast.push('');
    }
  });

  activateControl(CONTROLS[0]);

  let isDragging = false;
  let lastPtrX = 0;
  let lastPtrY = 0;
  let paused = Boolean(reducedMotion);
  let userUnpaused = false;

  canvas.addEventListener('pointerdown', (e) => {
    isDragging = true;
    recentering = false;
    lastPtrX = e.clientX;
    lastPtrY = e.clientY;
    canvas.setPointerCapture(e.pointerId);
  });

  canvas.addEventListener('pointermove', (e) => {
    if (!isDragging) return;
    const dx = e.clientX - lastPtrX;
    const dy = e.pointerType === 'touch' ? 0 : e.clientY - lastPtrY; // touch: vertical stays page scroll
    lastPtrX = e.clientX;
    lastPtrY = e.clientY;
    dragOffset.theta = clamp(dragOffset.theta - dx * 0.0065, -0.95, 0.95);
    dragOffset.phi = clamp(dragOffset.phi - dy * 0.0045, -0.32, 0.32);
    dirty = true;
  });

  const endDrag = (e) => {
    if (!isDragging) return;
    isDragging = false;
    try { canvas.releasePointerCapture(e.pointerId); } catch {}
  };
  canvas.addEventListener('pointerup', endDrag);
  canvas.addEventListener('pointercancel', endDrag);

  const syncMotionLabel = () => {
    if (!toggleMotionBtn) return;
    toggleMotionBtn.textContent = paused ? 'RESUME 3D' : 'PAUSE 3D';
    toggleMotionBtn.setAttribute('aria-pressed', paused ? 'true' : 'false');
  };
  if (toggleMotionBtn) {
    syncMotionLabel();
    toggleMotionBtn.addEventListener('click', () => {
      paused = !paused;
      userUnpaused = !paused;
      syncMotionLabel();
      dirty = true;
    });
  }

  if (resetViewBtn) {
    resetViewBtn.addEventListener('click', () => {
      manualOverride = false;
      recentering = true;
      dirty = true;
    });
  }

  function resize() {
    const rect = canvas.getBoundingClientRect();
    const w = Math.max(260, Math.round(rect.width));
    const h = Math.max(260, Math.round(rect.height));
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    // Prevent Pin 4 (EVALS) label from colliding with Pin 3 (AUDIT) on narrow viewports.
    const narrow = w < 460;
    if (pinButtons[3]) {
      pinButtons[3].classList.toggle('is-label-below', narrow);
    }
    dirty = true;
  }

  observeResize(canvas, resize);
  resize();

  let lastHud = '';
  function emitHud(headU) {
    if (!onTelemetry) return;
    const azDeg = Math.round(((currentSpherical.theta * 180) / Math.PI + 360) % 360);
    const elDeg = (90 - (currentSpherical.phi * 180) / Math.PI).toFixed(1);
    const routePct = Math.round(headU * 100);
    const key = `${azDeg}|${elDeg}|${routePct}`;
    if (key !== lastHud) {
      lastHud = key;
      onTelemetry({ azDeg, elDeg, routePct, selectedId });
    }
  }

  function syncStoryFromScroll() {
    storyPos = dwellSteps(range(scrollP, STORY_START, STORY_END), CONTROLS.length, LEG_DWELL);
    if (manualOverride) return;
    const idx = Math.min(CONTROLS.length - 1, Math.floor(storyPos + ARRIVAL_EPS));
    if (CONTROLS[idx].id !== selectedId) {
      const forward = CONTROLS[idx].id > selectedId;
      activateControl(CONTROLS[idx], { punched: forward });
    }
  }

  function setScrollProgress(p) {
    if (!pinned) return;
    const next = clamp(p);
    const delta = Math.abs(next - scrollP);
    if (delta < 1e-6) return;
    scrollP = next;
    dirty = true;
    if (manualOverride) {
      // Accumulate so slow, smoothed scrolling also hands control back.
      manualScrollAccum += delta;
      if (manualScrollAccum > 0.015) {
        manualOverride = false;
        recentering = true;
      }
    } else if (!isDragging && (dragOffset.theta || dragOffset.phi)) {
      recentering = true;
    }
    syncStoryFromScroll();
    // Keep HUD route percentage synchronized even if the hero scrolled offscreen during a fast jump.
    if (scrollP >= STORY_END) {
      emitHud(sampleStops(anchorU, storyPos));
    }
  }

  function setPinned(next) {
    const v = Boolean(next);
    if (v === pinned) return;
    pinned = v;
    dirty = true;
    if (pinned) syncStoryFromScroll();
  }

  function setReducedMotion(next) {
    reducedMotion = Boolean(next);
    if (reducedMotion) {
      paused = true;
      userUnpaused = false;
    }
    syncMotionLabel();
    dirty = true;
  }

  const tmpVec = new THREE.Vector3();
  let animTime = 0;
  let idleWeight = 0;
  let introT = reducedMotion ? 1 : 0;
  let routeIntroT = reducedMotion ? 1 : 0;
  let hasInitialPaint = false;

  function tick(nowMs, dt) {
    if (contextLost || !canvas.isConnected) return;
    const cRect = canvas.getBoundingClientRect();
    const vh = window.innerHeight || 900;
    if (hasInitialPaint && (cRect.height === 0 || cRect.bottom < -120 || cRect.top > vh + 120)) {
      return;
    }

    const motionOn = !paused && (!reducedMotion || userUnpaused);
    if (motionOn && !hoverStabilized) animTime += dt;

    // Intro: course overprint inks in and the rider appears once the map is on screen
    let introActive = false;
    if (introT < 1) {
      introT = Math.min(1, introT + dt / 0.9);
      introActive = true;
    }
    const introE = easeOutCubic(introT);
    ghostMat.opacity = OVERPRINT_OPACITY * introE;

    // Route head (arc-length fraction)
    let headU;
    if (pinned) {
      headU = sampleStops(anchorU, storyPos);
    } else {
      // Unpinned (tablet/phone/reduced): no scroll story, so the course draws once on arrival
      if (routeIntroT < 1) {
        routeIntroT = reducedMotion ? 1 : Math.min(1, routeIntroT + dt / 1.6);
        introActive = true;
      }
      headU = easeInOutCubic(routeIntroT);
    }
    const activeSegs = Math.round(headU * TUBULAR_SEGS);
    tubeGeo.setDrawRange(0, activeSegs * TRIS_PER_SEG);

    // Camera crane, with idle sway that fades in/out instead of switching
    const cam = sampleCameraCrane(pinned ? storyPos : 0);
    const idleAllowed = motionOn && !isDragging && !hoverStabilized && (!pinned || scrollP <= 0.02);
    const idleTarget = idleAllowed ? 1 : 0;
    idleWeight += (idleTarget - idleWeight) * clamp(1 - Math.exp(-3 * dt));
    if (Math.abs(idleTarget - idleWeight) < 0.01) idleWeight = idleTarget; // end the tail so idle frames stop
    const idleYaw = Math.sin(animTime * 0.42) * 0.09 * idleWeight;
    const idlePitch = Math.cos(animTime * 0.31) * 0.022 * idleWeight;
    rig.position.y = -0.14 + Math.sin(animTime * 0.85) * 0.035 * idleWeight;

    if (recentering && !isDragging) {
      const k = clamp(1 - Math.exp(-4 * dt));
      dragOffset.theta -= dragOffset.theta * k;
      dragOffset.phi -= dragOffset.phi * k;
      if (Math.abs(dragOffset.theta) < 1e-3 && Math.abs(dragOffset.phi) < 1e-3) {
        dragOffset.theta = 0;
        dragOffset.phi = 0;
        recentering = false;
      }
    }

    const desiredTheta = cam.theta + dragOffset.theta + idleYaw;
    const desiredPhi = clamp(cam.phi + dragOffset.phi + idlePitch, 0.56, 1.18);
    const camErr = Math.max(
      Math.abs(desiredTheta - currentSpherical.theta),
      Math.abs(desiredPhi - currentSpherical.phi),
      Math.abs(cam.radius - currentSpherical.radius) * 0.1,
      Math.abs(cam.lx - currentSpherical.look[0]) * 0.1,
      Math.abs(cam.ly - currentSpherical.look[1]) * 0.1,
      Math.abs(cam.lz - currentSpherical.look[2]) * 0.1
    );
    const camBlend = (reducedMotion && !userUnpaused) || camErr < 5e-4 ? 1.0 : clamp(1 - Math.exp(-8 * dt)); // sub-pixel: settle

    currentSpherical.theta += (desiredTheta - currentSpherical.theta) * camBlend;
    currentSpherical.phi += (desiredPhi - currentSpherical.phi) * camBlend;
    currentSpherical.radius += (cam.radius - currentSpherical.radius) * camBlend;
    currentSpherical.look[0] += (cam.lx - currentSpherical.look[0]) * camBlend;
    currentSpherical.look[1] += (cam.ly - currentSpherical.look[1]) * camBlend;
    currentSpherical.look[2] += (cam.lz - currentSpherical.look[2]) * camBlend;

    // Rider: rides the route head; when the course is fully drawn and unpinned it
    // patrols with eased turnarounds (no teleporting loop).
    let riderU = headU;
    if (!pinned && routeIntroT >= 1 && motionOn) {
      riderU = (1 - Math.cos(animTime * 0.5)) / 2;
    }
    pulseOrb.position.copy(curve.getPointAt(clamp(riderU, 0, 1)));
    pulseOrb.scale.setScalar(Math.max(0.001, introE));
    const haloPulse = motionOn && !hoverStabilized;
    pulseHalo.scale.setScalar(haloPulse ? 1 + 0.18 * Math.sin(animTime * 4.2) : 1.05);

    // Control punch ring
    let punchActive = false;
    if (punchT >= 0) {
      punchT = Math.min(1, punchT + dt / 0.7);
      const e = easeOutCubic(punchT);
      punchRing.scale.setScalar(1 + 1.7 * e);
      punchMat.opacity = 0.7 * (1 - punchT);
      punchActive = true;
      if (punchT >= 1) {
        punchT = -1;
        punchRing.visible = false;
      }
    }

    // Spring the active control ring (frame-rate independent)
    let markersMoving = false;
    const mk = reducedMotion && !userUnpaused ? 1 : clamp(1 - Math.exp(-14 * dt));
    markerMeshes.forEach((mesh, idx) => {
      const targetS = CONTROLS[idx].id === selectedId ? 1.32 : 1.0;
      const diff = targetS - markerScales[idx];
      if (Math.abs(diff) > 0.002) markersMoving = true;
      markerScales[idx] += diff * mk;
      mesh.scale.setScalar(markerScales[idx]);
    });

    const animating =
      introActive || punchActive || markersMoving || recentering || isDragging ||
      camErr > 5e-4 || idleWeight > 0 || haloPulse || (riderU !== headU);

    if (!animating && !dirty && hasInitialPaint) return;
    dirty = false;

    const r = currentSpherical.radius;
    const sinPhi = Math.sin(currentSpherical.phi);
    camera.position.set(
      r * sinPhi * Math.sin(currentSpherical.theta),
      r * Math.cos(currentSpherical.phi),
      r * sinPhi * Math.cos(currentSpherical.theta)
    );
    camera.lookAt(currentSpherical.look[0], currentSpherical.look[1], currentSpherical.look[2]);
    camera.updateMatrixWorld();

    renderer.render(scene, camera);
    if (!hasInitialPaint && pinsLayer) pinsLayer.classList.add('is-ready');
    hasInitialPaint = true;

    const w = canvas.clientWidth;
    const h = canvas.clientHeight;
    if (w > 0 && h > 0) {
      markerMeshes.forEach((mesh, idx) => {
        mesh.getWorldPosition(tmpVec);
        tmpVec.y += 0.18;
        tmpVec.project(camera);
        const sx = (tmpVec.x * 0.5 + 0.5) * w;
        const sy = (-tmpVec.y * 0.5 + 0.5) * h;
        const btn = pinButtons[idx];
        if (btn) {
          const anchorY = btn.classList.contains('is-label-below') ? '-17px' : '-100%';
          const t = `translate3d(${sx.toFixed(1)}px, ${sy.toFixed(1)}px, 0) translate(-50%, ${anchorY})`;
          if (t !== pinLast[idx]) {
            pinLast[idx] = t;
            btn.style.transform = t;
          }
        }
      });
    }

    emitHud(headU);
  }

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
