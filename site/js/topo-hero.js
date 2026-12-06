import * as THREE from '../vendor/three.module.min.js';

export const CONTROLS = [
  {
    id: 1,
    code: 'PREFIX',
    title: 'Control 1: Always-On Context',
    metric: '465t / <=480t · 35 ICM Routes (<8,000t)',
    tier: 'E1',
    detail: 'AGENTS.md + GEMINI.md capped below 480 estimated tokens with 6,072t worst-case cold walk across all ICM routes.',
    pos: [-2.45, 0.45],
  },
  {
    id: 2,
    code: 'HOOKS',
    title: 'Control 2: PreToolUse Firewall',
    metric: '157 / 157 Live · 100.0% · 53.96ms p50',
    tier: 'E1',
    detail: 'Bounded recursive shell normalization across nested wrappers, .env secret protection, and 3-way byte-identical 33,149 B hooks.json parity.',
    pos: [-0.95, -0.82],
  },
  {
    id: 3,
    code: 'AUDIT',
    title: 'Control 3: Audit Detection CLI',
    metric: '1.0000 Rule F1 · 33 Rules · 0 FP',
    tier: 'E1',
    detail: 'Modular stdlib analyzer over prompt bloat, noisy runners, session swaps, route caps, and 32 polyglot fuzz mutation repos.',
    pos: [0.55, -0.32],
  },
  {
    id: 4,
    code: 'EVALS',
    title: 'Control 4: 5-Layer Eval Loop',
    metric: '115 Tests · 33/33 Corpus · 5,032.7 t/s',
    tier: 'E1',
    detail: 'Strict anti-slop prose, cross-doc metric sync, SHA-256 immutable dev/holdout corpus, and monotonic CI verification floors.',
    pos: [1.62, 0.58],
  },
  {
    id: 5,
    code: 'PAPER',
    title: 'Control 5: Technical Report & Sources',
    metric: '12 Pages · 45 Sources · 0 E0 Claims',
    tier: 'E2/E1',
    detail: 'PaperOrchestra Draft 2 technical report (Citation F1 = 1.0000, SxS = +2) grounded strictly in sources/registry.json.',
    pos: [2.72, 0.12],
  },
];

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
    vec3 marshBlue     = vec3(0.412, 0.678, 0.847);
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

    float scaleMinor = e * 9.5;
    float distMinor = abs(fract(scaleMinor) - 0.5);
    float minorLine = (1.0 - smoothstep(0.0, 0.062, distMinor)) * (1.0 - waterMask);

    float scaleMajor = e * (9.5 / 4.0);
    float distMajor = abs(fract(scaleMajor) - 0.5);
    float majorLine = (1.0 - smoothstep(0.0, 0.030, distMajor)) * (1.0 - waterMask);

    baseCol = mix(baseCol, contourInk, minorLine * 0.44);
    baseCol = mix(baseCol, contourInk * 0.72, majorLine * 0.74);

    vec3 lightDir = normalize(vec3(-0.55, 0.85, 0.42));
    float diff = clamp(dot(normalize(vNormalW), lightDir), 0.0, 1.0);
    float shade = 0.74 + 0.34 * diff;

    gl_FragColor = vec4(baseCol * shade, 1.0);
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
}) {
  const reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  } catch {
    renderer = null;
  }

  if (!renderer) {
    if (fallbackEl) fallbackEl.hidden = false;
    canvas.style.display = 'none';
    return;
  }

  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setClearColor(0x000000, 0);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(31, 1, 0.1, 60);

  const baseSpherical = { theta: 0.58, phi: 0.87, radius: 14.3 };
  const targetSpherical = { ...baseSpherical };
  const currentSpherical = { ...baseSpherical };

  const rig = new THREE.Group();
  rig.position.y = -0.14;
  scene.add(rig);

  scene.add(new THREE.HemisphereLight('#FFFDF7', '#7A5433', 0.92));
  const dirLight = new THREE.DirectionalLight('#FFFFFF', 0.95);
  dirLight.position.set(-5, 9, 5);
  scene.add(dirLight);

  const shadowGeo = new THREE.PlaneGeometry(8.6, 7.6);
  shadowGeo.rotateX(-Math.PI / 2);
  const shadowMat = new THREE.MeshBasicMaterial({
    color: '#151821',
    transparent: true,
    opacity: 0.08,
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
  });
  rig.add(new THREE.Mesh(planeGeo, terrainMat));

  const wallGeo = buildSideWallGeometry(W, D, segX, segZ);
  rig.add(new THREE.Mesh(wallGeo, new THREE.MeshLambertMaterial({ vertexColors: true })));

  const routeAnchors = CONTROLS.map((c) => {
    const [cx, cz] = c.pos;
    return new THREE.Vector3(cx, heightAt(cx, cz) + 0.16, cz);
  });
  const curve = new THREE.CatmullRomCurve3(routeAnchors, false, 'catmullrom', 0.45);

  const tubeGeo = new THREE.TubeGeometry(curve, 128, 0.056, 12, false);
  rig.add(new THREE.Mesh(tubeGeo, new THREE.MeshStandardMaterial({ color: '#6E24B3', emissive: '#340D59', roughness: 0.32 })));

  const pulseOrb = new THREE.Mesh(new THREE.SphereGeometry(0.10, 16, 16), new THREE.MeshBasicMaterial({ color: '#FFFFFF' }));
  const pulseHaloGeo = new THREE.RingGeometry(0.13, 0.21, 24);
  pulseHaloGeo.rotateX(-Math.PI / 2);
  const pulseHalo = new THREE.Mesh(
    pulseHaloGeo,
    new THREE.MeshBasicMaterial({ color: '#6E24B3', side: THREE.DoubleSide, transparent: true, opacity: 0.72 })
  );
  pulseOrb.add(pulseHalo);
  rig.add(pulseOrb);

  const markerMeshes = [];
  const pinButtons = [];
  let selectedId = 2;
  let hoverStabilized = false;

  if (pinsLayer) pinsLayer.innerHTML = '';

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

    if (pinsLayer) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'map-pin' + (ctrl.id === 1 ? ' is-start' : ctrl.id === 5 ? ' is-finish' : '');
      btn.dataset.controlId = String(ctrl.id);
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
      btn.addEventListener('click', () => {
        selectedId = ctrl.id;
        pinButtons.forEach((b) => b.setAttribute('aria-pressed', b.dataset.controlId === String(selectedId) ? 'true' : 'false'));
        targetSpherical.theta = baseSpherical.theta - ctrl.pos[0] * 0.085;
        targetSpherical.phi = baseSpherical.phi + ctrl.pos[1] * 0.035;
        if (onSelectControl) onSelectControl(ctrl);
      });
      pinsLayer.appendChild(btn);
      pinButtons.push(btn);
    }
  });

  let isDragging = false;
  let lastPtrX = 0;
  let lastPtrY = 0;
  let paused = Boolean(reducedMotion);

  canvas.addEventListener('pointerdown', (e) => {
    isDragging = true;
    lastPtrX = e.clientX;
    lastPtrY = e.clientY;
    canvas.setPointerCapture(e.pointerId);
  });

  canvas.addEventListener('pointermove', (e) => {
    if (!isDragging) return;
    const dx = e.clientX - lastPtrX;
    const dy = e.clientY - lastPtrY;
    lastPtrX = e.clientX;
    lastPtrY = e.clientY;
    targetSpherical.theta = Math.max(-0.55, Math.min(1.45, targetSpherical.theta - dx * 0.0065));
    targetSpherical.phi = Math.max(0.58, Math.min(1.16, targetSpherical.phi - dy * 0.0045));
  });

  const endDrag = (e) => {
    if (!isDragging) return;
    isDragging = false;
    try { canvas.releasePointerCapture(e.pointerId); } catch {}
  };
  canvas.addEventListener('pointerup', endDrag);
  canvas.addEventListener('pointercancel', endDrag);

  if (toggleMotionBtn) {
    const syncMotionLabel = () => {
      toggleMotionBtn.textContent = paused ? 'RESUME 3D' : 'PAUSE 3D';
      toggleMotionBtn.setAttribute('aria-pressed', paused ? 'true' : 'false');
    };
    syncMotionLabel();
    toggleMotionBtn.addEventListener('click', () => {
      paused = !paused;
      syncMotionLabel();
    });
  }

  if (resetViewBtn) {
    resetViewBtn.addEventListener('click', () => {
      targetSpherical.theta = baseSpherical.theta;
      targetSpherical.phi = baseSpherical.phi;
      targetSpherical.radius = baseSpherical.radius;
    });
  }

  function resize() {
    const rect = canvas.getBoundingClientRect();
    const w = Math.max(260, Math.round(rect.width));
    const h = Math.max(260, Math.round(rect.height));
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }

  const ro = new ResizeObserver(resize);
  ro.observe(canvas);
  resize();

  const tmpVec = new THREE.Vector3();
  const startMs = performance.now();
  let animTime = 0;
  let lastFrameMs = startMs;

  function renderFrame(nowMs) {
    if (!canvas.isConnected) return;
    const dt = Math.min(0.05, (nowMs - lastFrameMs) / 1000);
    lastFrameMs = nowMs;

    if (!paused && !hoverStabilized) {
      animTime += dt;
    }

    const idleYaw = paused || isDragging || hoverStabilized ? 0 : Math.sin(animTime * 0.42) * 0.11;
    const idlePitch = paused || isDragging || hoverStabilized ? 0 : Math.cos(animTime * 0.31) * 0.025;
    rig.position.y = -0.14 + (paused || hoverStabilized ? 0 : Math.sin(animTime * 0.85) * 0.04);

    const desiredTheta = targetSpherical.theta + idleYaw;
    const desiredPhi = targetSpherical.phi + idlePitch;
    currentSpherical.theta += (desiredTheta - currentSpherical.theta) * 0.09;
    currentSpherical.phi += (desiredPhi - currentSpherical.phi) * 0.09;

    const r = currentSpherical.radius;
    const sinPhi = Math.sin(currentSpherical.phi);
    camera.position.set(
      r * sinPhi * Math.sin(currentSpherical.theta),
      r * Math.cos(currentSpherical.phi),
      r * sinPhi * Math.cos(currentSpherical.theta)
    );
    camera.lookAt(0.05, 0.18, 0.1);
    camera.updateMatrixWorld();

    const u = ((animTime * 0.095) + 0.28) % 1.0;
    const beadPos = curve.getPointAt(u);
    pulseOrb.position.copy(beadPos);
    pulseHalo.scale.setScalar(1 + 0.18 * Math.sin(animTime * 4.2));

    renderer.render(scene, camera);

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
          btn.style.transform = `translate3d(${sx.toFixed(1)}px, ${sy.toFixed(1)}px, 0) translate(-50%, -100%)`;
        }
      });
    }

    requestAnimationFrame(renderFrame);
  }

  requestAnimationFrame(renderFrame);
}
