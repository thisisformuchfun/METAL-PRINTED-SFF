// MARROW V2 viewer: the frame is the manifold. Coolant runs inside the bones; the organs plug into it.
// Bundled with esbuild into v2.bundle.js (three.js r160 included). Data: data/v2.json; models: model/marrow_v2*.glb.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const $ = (s, r) => (r || document).querySelector(s);
const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const w2v = (p) => V(p[0] * 1e-3, p[2] * 1e-3, -p[1] * 1e-3);        // world mm (X right, Y back, Z up) -> viewer metres (Y up)
const d2v = (d) => V(d[0], d[2], -d[1]);
const f = (v, d) => (v == null || isNaN(v) ? '–' : Number(v).toFixed(d == null ? 0 : d));
const money = (v) => '$' + Math.round(v).toLocaleString('en-US');

// the five runs, in loop order from the pump
const RUNS = {
  P: { label: 'Heart → 4090', tube: 'P_heart_gpu', via: 'down the front spine' },
  K: { label: '4090 → radiator B', tube: 'K_gpu_radB', via: 'front spine, keel, rear spine, aorta' },
  R: { label: 'Radiator B → A', tube: 'R_radB_radA', via: 'up the aorta' },
  M: { label: 'Radiator A → CPU', tube: 'M_radA_mono', via: 'over the crown' },
  H: { label: 'CPU → heart', tube: 'H_mono_heart', via: 'spine head, front spine' },
};
const ORDER = ['P', 'K', 'R', 'M', 'H'];
// what moves when the organs are pulled off their hilums (prefix -> terminal whose direction it follows)
const DOCK = [
  ['gpu_block_v2', 'gpu_inlet', 1], ['gpu_4090', 'gpu_inlet', 1], ['riser', 'gpu_inlet', 0.5],
  ['monoblock_v2', 'mono_inlet', 1], ['m2_sink', 'mono_inlet', 1], ['itx_board', 'mono_inlet', 1], ['scr_', 'mono_inlet', 1],
  ['heart_v2', 'heart_inlet', 1], ['ddc_pump', 'heart_inlet', 1],
  ['radiator_240', 'radA_lo', 1], ['fan_120', 'radA_lo', 1], ['adapter_', 'radA_lo', 1],
  ['sleeve_gpu', 'gpu_inlet', 0.5], ['oring_gpu', 'gpu_inlet', 0.5], ['sleeve_core_gpu', 'gpu_inlet', 0.5],
  ['sleeve_mono', 'mono_inlet', 0.5], ['oring_mono', 'mono_inlet', 0.5], ['sleeve_core_mono', 'mono_inlet', 0.5],
  ['sleeve_heart', 'heart_inlet', 0.5], ['oring_heart', 'heart_inlet', 0.5], ['sleeve_core_heart', 'heart_inlet', 0.5],
];
const UNDOCK_MM = 55;

const S = { d: null, look: 'bone', host: false, undock: 0, undockT: 0, load: 'full', rpm: 1500, parts: [], tubes: {}, mats: {}, t: 0, labels: [] };

// ---------------------------------------------------------------- scene
const stage = $('#stage');
let renderer, scene, camera, controls;
let dirty = true;
const invalidate = () => { dirty = true; };
const loader = new GLTFLoader();
loader.setMeshoptDecoder(MeshoptDecoder);
const load = (name) => new Promise((res, rej) => loader.load('model/' + name + '.glb', res, undefined, rej));

function initScene() {
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.95;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  stage.appendChild(renderer.domElement);
  scene = new THREE.Scene();
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
  camera = new THREE.PerspectiveCamera(32, 16 / 9, 0.02, 30);
  camera.position.set(-0.52, 0.4, 0.72);
  controls = new OrbitControls(camera, renderer.domElement);
  controls.target.set(0, 0.19, -0.17);
  controls.enableDamping = !reduce;
  controls.minDistance = 0.12;
  controls.maxDistance = 6;
  controls.addEventListener('change', invalidate);
  const key = new THREE.DirectionalLight(0xfff0e0, 1.6);
  key.position.set(-1.2, 1.6, 1.4);
  scene.add(key);
  const rim = new THREE.DirectionalLight(0xbfd8ff, 1.2);
  rim.position.set(1.4, 0.8, -1.6);
  scene.add(rim);
  S.mats = {
    alu: new THREE.MeshStandardMaterial({ color: 0xcdd4da, metalness: 1, roughness: 0.42 }),
    bone: new THREE.MeshStandardMaterial({ color: 0x9aa4ad, metalness: 1, roughness: 0.38 }),
    glass: new THREE.MeshStandardMaterial({ color: 0xcfe0ee, metalness: 0.1, roughness: 0.35, transparent: true, opacity: 0.16, depthWrite: false }),
    acrylic: new THREE.MeshStandardMaterial({ color: 0xe8f0f5, metalness: 0, roughness: 0.08, transparent: true, opacity: 0.28, depthWrite: false }),
    ruby: new THREE.MeshStandardMaterial({ color: 0xa8102a, emissive: 0x5a0410, metalness: 0, roughness: 0.25 }),
    rubber: new THREE.MeshStandardMaterial({ color: 0x0b0b0d, roughness: 0.7, metalness: 0 }),
    black: new THREE.MeshStandardMaterial({ color: 0x18191c, roughness: 0.25, metalness: 1 }),
  };
  new ResizeObserver(resize).observe(stage);
  resize();
}

function viewOffset() {
  const w = stage.clientWidth, h = stage.clientHeight, p = $('#panel'), b = $('.bar');
  if (!p || !w || !h) { return; }
  const r = p.getBoundingClientRect(), bar = b ? b.getBoundingClientRect().height : 0;
  let ox = 0, oy = -bar / 2;
  if (r.width >= w - 2) { oy = (Math.max(0, h - r.top) - bar) / 2; } else { ox = (w - r.left) / 2; }
  camera.setViewOffset(w, h, ox, oy, w, h);
}
function resize() {
  const w = stage.clientWidth, h = stage.clientHeight;
  if (!w || !h) { return; }
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  viewOffset();
  camera.updateProjectionMatrix();
  invalidate();
}

// ---------------------------------------------------------------- models
function dressPrinted(gltf) {
  scene.add(gltf.scene);
  gltf.scene.traverse((o) => {
    if (!o.isMesh) { return; }
    let top = o;
    while (top.parent && !/^(steel|alu|loop|host)$/.test(top.parent.name)) { top = top.parent; }
    const n = top.name || '';
    const mn = (o.material && o.material.name) || '';
    if (/^frame2_/.test(n)) { o.userData.frame = true; o.material = S.mats.bone; o.renderOrder = 2; }
    else if (/coolant_ruby/.test(mn)) { o.material = S.mats.ruby; }
    else if (/sleeve_acrylic/.test(mn)) { o.material = S.mats.acrylic; o.renderOrder = 3; }
    else if (/rubber/.test(mn)) { o.material = S.mats.rubber; }
    else if (/blacknickel/.test(mn)) { o.material = S.mats.black; }
    else if (/AlSi10Mg/.test(mn)) { o.material = S.mats.alu; }
  });
}
function fixHost(gltf) {
  scene.add(gltf.scene);
  gltf.scene.traverse((o) => {
    if (!o.isMesh || !o.material) { return; }
    const m = o.material;
    if (/pcb_black|pcb_(dark)?green/.test(m.name)) { m.color.setHex(/green/.test(m.name) ? 0x0c2a1d : 0x0b0e12); m.roughness = 0.5; m.metalness = 0; }
    if (m.roughness >= 0.99) { m.roughness = m.metalness > 0.7 ? 0.34 : 0.62; }
    m.vertexColors = false;
  });
  S.hostRoot = gltf.scene;
}
function collectParts(root) {
  const groups = ['steel', 'alu', 'loop', 'host'];
  groups.forEach((g) => {
    const grp = root.getObjectByName(g);
    if (!grp) { return; }
    grp.children.forEach((node) => {
      const row = DOCK.find(([p]) => node.name.indexOf(p) === 0);
      const part = { node, base: node.position.clone(), off: V(0, 0, 0) };
      if (row) {
        const t = S.d.geometry.terminals[row[1]];
        const w = d2v(t.dir).multiplyScalar(UNDOCK_MM * 1e-3 * row[2]);
        const inv = new THREE.Matrix3().setFromMatrix4(new THREE.Matrix4().copy(node.parent.matrixWorld).invert());
        part.off = w.applyMatrix3(inv);
      }
      S.parts.push(part);
    });
  });
}

// ---------------------------------------------------------------- the marrow: coolant in the canals, flowing
const flowVert = `
varying vec2 vUv; varying vec3 vN; varying vec3 vV;
void main() { vUv = uv; vec4 mv = modelViewMatrix * vec4(position, 1.0); vN = normalize(normalMatrix * normal); vV = normalize(-mv.xyz);
  gl_Position = projectionMatrix * mv; }`;
const flowFrag = `
uniform float uT; uniform float uLen; uniform float uSpeed; uniform vec3 uCol; uniform float uGlow;
varying vec2 vUv; varying vec3 vN; varying vec3 vV;
void main() {
  float s = vUv.x * uLen - uT * uSpeed;              // mm along the canal, moving with the coolant
  float band = 0.5 + 0.5 * sin(s * 6.2831 / 22.0);
  band = smoothstep(0.35, 1.0, band);
  float rim = pow(1.0 - abs(dot(vN, vV)), 1.6);
  vec3 c = uCol * (0.42 + 0.58 * band) + uCol * rim * 0.55;
  gl_FragColor = vec4(c * uGlow, 1.0);
  #include <colorspace_fragment>
}`;
function coolRamp(t) {
  const c = [[90, 167, 224], [238, 242, 245], [255, 77, 109]];
  const x = Math.min(0.9999, Math.max(0, t)) * 2, i = Math.floor(x), k = x - i;
  return [0, 1, 2].map((j) => (c[i][j] + (c[i + 1][j] - c[i][j]) * k) / 255);
}
function buildMarrow() {
  const g = S.d.geometry, r = (g.canal_r - 0.3) * 1e-3;
  Object.entries(g.runs).forEach(([k, run]) => {
    const pts = run.pts.map(w2v);
    const curve = new THREE.CatmullRomCurve3(pts, false, 'centripetal', 0.2);
    const geo = new THREE.TubeGeometry(curve, Math.max(24, pts.length * 3), r, 12, false);
    const mat = new THREE.ShaderMaterial({
      vertexShader: flowVert, fragmentShader: flowFrag,
      uniforms: { uT: { value: 0 }, uLen: { value: run.length_mm }, uSpeed: { value: 60 }, uCol: { value: new THREE.Color(0xff4d6d) }, uGlow: { value: 1 } },
    });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.renderOrder = 1;
    mesh.visible = false;
    scene.add(mesh);
    S.tubes[k] = { mesh, mat, run };
  });
}

// ---------------------------------------------------------------- state -> scene
function row() {
  return S.d.loop.sweep.find((r) => r.case === 'v2' && r.load === S.load && r.rpm === S.rpm);
}
function applyTemps() {
  const r = row();
  if (!r) { return; }
  const ts = ORDER.map((k) => r.tubes_c[RUNS[k].tube]);
  const lo = Math.min(...ts), hi = Math.max(...ts);
  const v = r.flow_lpm / 60000 / (S.d.hydraulics.section.teardrop_area_mm2 * 1e-6);           // m/s in the canals
  ORDER.forEach((k) => {
    const t = S.tubes[k];
    const c = coolRamp(hi - lo > 1e-6 ? (r.tubes_c[RUNS[k].tube] - lo) / (hi - lo) : 0.5);
    t.mat.uniforms.uCol.value.setRGB(c[0], c[1], c[2], THREE.SRGBColorSpace);
    t.mat.uniforms.uSpeed.value = v * 1000 * 0.25;                        // shown at a quarter of real speed
    const li = $(`#run-${k} .t`);
    if (li) { li.textContent = f(r.tubes_c[RUNS[k].tube], 1) + ' °C'; }
    const sw = $(`#run-${k} .sw`);
    if (sw) { sw.style.background = `rgb(${c.map((x) => Math.round(x * 255)).join(',')})`; }
  });
  $('#ro-flow').innerHTML = `${f(r.flow_lpm, 1)}<small>L/min</small>`;
  $('#ro-gpu').innerHTML = `${f(r.gpu_hotspot_c, 0)}<small>°C</small>`;
  $('#ro-cpu').innerHTML = `${f(r.cpu_tj_c, 0)}<small>°C</small>`;
  $('#ro-dp').innerHTML = `${f(r.loop_dp_kpa, 0)}<small>kPa</small>`;
  $('#rpm-v').textContent = S.rpm + ' rpm';
  $('#t-lo').textContent = f(lo, 1) + ' °C';
  $('#t-hi').textContent = f(hi, 1) + ' °C';
  invalidate();
}
function applyLook() {
  const glass = S.look === 'glass';
  scene.traverse((o) => { if (o.isMesh && o.userData.frame) { o.material = glass ? S.mats.glass : S.mats.bone; } });
  Object.values(S.tubes).forEach((t) => { t.mesh.visible = glass; });
  $$('[data-look]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.look === S.look)));
  $('#legend-flow').hidden = !glass;
  invalidate();
}
function applyHost() {
  if (S.hostRoot) { S.hostRoot.visible = S.host; }
  invalidate();
}
function applyUndock(k) {
  S.parts.forEach((p) => { p.node.position.copy(p.base).addScaledVector(p.off, k); });
  invalidate();
}

// ---------------------------------------------------------------- labels
function buildLabels() {
  const g = S.d.geometry, box = $('#labels');
  const add = (at, text, cls) => {
    const el = document.createElement('div');
    el.className = 'lab ' + (cls || '');
    el.textContent = text;
    box.appendChild(el);
    S.labels.push({ el, at });
  };
  const mid = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2];
  const T = g.terminals;
  add(mid(T.gpu_inlet.face, T.gpu_outlet.face), '4090 hilum');
  add(mid(T.mono_inlet.face, T.mono_outlet.face), 'CPU hilum');
  add(mid(T.heart_inlet.face, T.heart_outlet.face), 'Heart');
  add(mid(T.radA_hi.face, T.radB_lo.face), 'Aorta');
  Object.entries(g.flanges).forEach(([jn, fl]) => add(fl.c, 'Vertebra ' + jn, 'steel'));
}
function placeLabels() {
  const w = stage.clientWidth, h = stage.clientHeight;
  S.labels.forEach((l) => {
    const p = w2v(l.at).project(camera);
    const vis = p.z < 1 && Math.abs(p.x) < 1.05 && Math.abs(p.y) < 1.05;
    l.el.style.opacity = vis && S.showLabels !== false ? '1' : '0';
    l.el.style.transform = `translate(-50%, -50%) translate(${((p.x + 1) / 2) * w}px, ${((1 - p.y) / 2) * h}px)`;
  });
}

// ---------------------------------------------------------------- panel
function fillPanel() {
  const d = S.d, c = d.cost, b = c.builds;
  const a = c.delta_vs_v1.v2_alu.total.slice().sort((x, y) => x - y), s = c.delta_vs_v1.v2_316l.total.slice().sort((x, y) => x - y);
  const sg = (v) => (v < 0 ? '−' : '+') + money(Math.abs(v));
  const rng = (r) => {
    if (Math.sign(r[0]) !== Math.sign(r[1])) { return `${sg(r[0])} to ${sg(r[1])}`; }
    const m = r.map(Math.abs).sort((x, y) => x - y);
    return `${r[0] < 0 ? '−' : '+'}${money(m[0])}–${Math.round(m[1]).toLocaleString('en-US')}`;
  };
  $('#price').innerHTML = `<div><div class="mono">V2, aluminium frame (default)</div><div class="v">${rng(a)}</div></div>`
    + `<div><div class="mono">V2, steel frame</div><div class="v">${rng(s)}</div></div>`;
  $('#price-note').textContent = `Against V1 (${money(b.v1.total_low)}–${Math.round(b.v1.total_high).toLocaleString('en-US')} for prints and plumbing). `
    + `The aluminium frame weighs ${b.v2_alu.frame_mass_kg} kg; V1's steel one, ${b.v1.frame_mass_kg} kg.`;
  const ul = $('#runs');
  ORDER.forEach((k) => {
    const run = d.geometry.runs[k];
    const li = document.createElement('li');
    li.id = 'run-' + k;
    li.innerHTML = `<span class="sw"></span><span><b>${RUNS[k].label}</b><br><small>${RUNS[k].via} · ${Math.round(run.length_mm)} mm</small></span><span class="t">–</span>`;
    ul.appendChild(li);
  });
  const rpms = Array.from(new Set(d.loop.sweep.map((r) => r.rpm))).sort((x, y) => x - y);
  const sl = $('#rpm');
  sl.min = 0; sl.max = rpms.length - 1; sl.step = 1; sl.value = rpms.indexOf(S.rpm);
  sl.addEventListener('input', () => { S.rpm = rpms[+sl.value]; applyTemps(); });
  $$('[data-load]').forEach((bt) => bt.addEventListener('click', () => {
    S.load = bt.dataset.load;
    $$('[data-load]').forEach((x) => x.setAttribute('aria-pressed', String(x === bt)));
    applyTemps();
  }));
  $$('[data-look]').forEach((bt) => bt.addEventListener('click', () => { S.look = bt.dataset.look; applyLook(); }));
  $('#host').addEventListener('change', (e) => { S.host = e.target.checked; applyHost(); });
  $('#labels-on').addEventListener('change', (e) => { S.showLabels = e.target.checked; invalidate(); });
  $('#undock').addEventListener('input', (e) => { S.undock = +e.target.value; });
}

// ---------------------------------------------------------------- loop
let last = performance.now();
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(0.05, (now - last) / 1000);
  last = now;
  let moving = false;
  if (controls.update()) { moving = true; }
  if (Math.abs(S.undockT - S.undock) > 1e-4) {
    S.undockT += (S.undock - S.undockT) * (reduce ? 1 : Math.min(1, dt * 8));
    applyUndock(S.undockT);
    moving = true;
  }
  if (S.look === 'glass' && !reduce) {
    S.t += dt;
    Object.values(S.tubes).forEach((t) => { t.mat.uniforms.uT.value = S.t; });
    moving = true;
  }
  if (moving || dirty) {
    renderer.render(scene, camera);
    placeLabels();
    dirty = false;
  }
}

async function main() {
  initScene();
  try {
    S.d = await fetch('data/v2.json').then((r) => r.json());
    $('#load-text').textContent = 'Loading the skeleton…';
    const parts = await load('marrow_v2');
    dressPrinted(parts);
    scene.updateMatrixWorld(true);
    collectParts(parts.scene);
    $('#load-text').textContent = 'Loading the hardware…';
    const host = await load('marrow_v2_host');
    fixHost(host);
    scene.updateMatrixWorld(true);
    collectParts(host.scene);
    buildMarrow();
    applyHost();
    buildLabels();
    fillPanel();
    S.look = /bone/.test(location.hash) ? 'bone' : 'glass';
    applyLook();
    applyTemps();
    $('#loading').hidden = true;
    window.MARROW_V2 = {
      S, ready: true,
      setLook: (l) => { S.look = l; applyLook(); },
      setUndock: (k) => { S.undock = k; S.undockT = k; applyUndock(k); $('#undock').value = k; },
      setHost: (on) => { S.host = on; $('#host').checked = on; applyHost(); },
    };
  } catch (e) {
    $('#load-text').textContent = 'Could not load the model: ' + e.message;
    return;
  }
  requestAnimationFrame(frame);
}
main();
