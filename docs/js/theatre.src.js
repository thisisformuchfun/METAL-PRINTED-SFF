// MARROW theatre: full-screen 3-D views (whole, exploded, heat, flow, inside the 4090 block).
// Bundled with esbuild into theatre.bundle.js (three.js r160 included).
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const $ = (s, r) => (r || document).querySelector(s);
const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const LAYERS = ['steel', 'alu', 'loop', 'host'];
const MODES = ['whole', 'exploded', 'heat', 'flow', 'inside'];
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const w2v = (p) => V(p[0] * 1e-3, p[2] * 1e-3, -p[1] * 1e-3);        // world mm (X right, Y back, Z up) -> viewer metres (Y up)
const d2v = (d) => V(d[0], d[2], -d[1]);
const clamp01 = (t) => Math.min(1, Math.max(0, t));
const smooth = (t) => { t = clamp01(t); return t * t * (3 - 2 * t); };
const f = (v, d) => (v == null || isNaN(v) ? '–' : Number(v).toFixed(d == null ? 0 : d));

const S = {
  mode: 'whole', ex: 0, exTarget: 0, labels: true, insideLabels: true, load: 'full', rpm: 1500, sel: null,
  site: null, th: null, flowData: null, parts: [], mats: {}, t: 0, tween: null, tour: null, ready: false,
};

function inferno(t) {
  const c = [[0, 0, 4], [66, 10, 104], [147, 38, 103], [221, 81, 58], [252, 165, 10], [252, 255, 164]];
  const x = Math.min(0.9999, Math.max(0, t)) * 5, i = Math.floor(x), k = x - i;
  return [0, 1, 2].map((j) => (c[i][j] + (c[i + 1][j] - c[i][j]) * k) / 255);
}
function coolRamp(t) {            // cool blue -> pale -> ruby, for coolant temperature
  const c = [[90, 167, 224], [238, 242, 245], [255, 77, 109]];
  const x = Math.min(0.9999, Math.max(0, t)) * 2, i = Math.floor(x), k = x - i;
  return [0, 1, 2].map((j) => (c[i][j] + (c[i + 1][j] - c[i][j]) * k) / 255);
}
const col3 = (a) => new THREE.Color().setRGB(a[0], a[1], a[2], THREE.SRGBColorSpace);

// The hardware's render materials are procedural, so their colours do not survive the glTF export.
const FIX = [
  [/pcb_black/, { color: 0x0b0e12, roughness: 0.5, metalness: 0 }],
  [/pcb_(dark)?green/, { color: 0x0c2a1d, roughness: 0.5, metalness: 0 }],
  [/sleeve_black|ribbon_black|wire_black/, { color: 0x0b0b0d, roughness: 0.85, metalness: 0 }],
  [/mlcc_tan/, { color: 0x8f6f4c, roughness: 0.6, metalness: 0 }],
  [/mlcc_grey/, { color: 0x5d5f63, roughness: 0.6, metalness: 0 }],
  [/inductor_grey/, { color: 0x3a3d42, roughness: 0.7, metalness: 0.2 }],
  [/silicon_die/, { color: 0x1d2128, roughness: 0.12, metalness: 1 }],
  [/coolant_ruby/, { color: 0x8f0518, roughness: 0.22, metalness: 0, transmission: 0, transparent: true, opacity: 0.95 }],
  [/pvc_clear/, { color: 0xdfe8ee, roughness: 0.06, metalness: 0, transmission: 0, transparent: true, opacity: 0.12, depthWrite: false }],
];
function fixMaterial(m) {
  if (!m || m.userData.fixed) { return; }
  m.userData.fixed = true;
  let hit = false;
  FIX.forEach(([re, props]) => {
    if (!re.test(m.name)) { return; }
    hit = true;
    Object.keys(props).forEach((k) => { if (k === 'color') { m.color.setHex(props.color); } else { m[k] = props[k]; } });
  });
  if (!hit && m.roughness >= 0.99) { m.roughness = m.metalness > 0.7 ? 0.34 : 0.62; }
  if ('sheen' in m) { m.sheen = 0; }
  if ('clearcoat' in m) { m.clearcoat = Math.min(m.clearcoat, 0.3); }
  m.vertexColors = false;
  m.needsUpdate = true;
}

// ---------------------------------------------------------------- what each part is
const NAMES = [
  ['frame_pelvis', 'Pelvis', 'steel'], ['frame_lumbar', 'Lumbar', 'steel'], ['frame_thoracic', 'Thoracic', 'steel'],
  ['frame_dorsal', 'Dorsal', 'steel'], ['frame_cervical', 'Cervical', 'steel'],
  ['gpu_block', 'Organ I · 4090 block', 'alu'], ['monoblock', 'Organ II · CPU + VRM block', 'alu'],
  ['heart', 'Organ III · heart', 'alu'], ['m2_sink', 'Organ IV · M.2 sink', 'alu'],
  ['gpu_4090', 'RTX 4090', 'host'], ['itx_board', 'Mini-ITX board', 'host'], ['psu_atx', 'Power supply', 'host'],
  ['radiator_240', 'Radiators', 'host'], ['fan_120', 'Fans', 'host'], ['ddc_pump', 'Pump', 'host'],
];
const CARDS = {
  frame_pelvis: ['Bone · 316L steel', 'Pelvis', 'The keel and four feet. It cradles the power supply low down as ballast and carries the shelf for the PCIe riser.'],
  frame_lumbar: ['Bone · 316L steel', 'Lumbar', 'The lower front spine, leaning back 25°. Its ribs reach the four mounting points of the graphics card.'],
  frame_thoracic: ['Bone · 316L steel', 'Thoracic', 'The upper front spine. Its ribs carry the motherboard and the pump.'],
  frame_dorsal: ['Bone · 316L steel', 'Dorsal', 'The lower rear spine. Rib pairs wrap the two radiators like lungs.'],
  frame_cervical: ['Bone · 316L steel', 'Cervical', 'The upper rear spine and the crown that closes the ring over the top.'],
  gpu_block: ['Organ I · AlSi10Mg', 'Full-cover block for the RTX 4090', 'Coolant drops through a slot nozzle onto the die, spreads through a 5 mm gyroid core over GPU and memory, and returns through a coarser gallery. Wings reach the 26 VRM stages.'],
  monoblock: ['Organ II · AlSi10Mg', 'CPU and VRM monoblock', 'One print over the processor and both VRM banks. A solid tail runs down to the M.2 sink, so the drive and the chipset are on the loop too.'],
  heart: ['Organ III · AlSi10Mg', 'Pump top with a 41 mL atrium', 'A printed top for a DDC-class pump. The capsule over the volute is the whole reservoir and carries the fill port at the high point of the loop.'],
  m2_sink: ['Organ IV · AlSi10Mg', 'M.2 and chipset sink', 'A spreader under a 3-D Voronoi lattice. Alone in still air it holds about 3 W, so it clamps under the monoblock tail and gives its heat to the coolant.'],
  gpu_4090: ['Hardware', 'MSI RTX 4090 SUPRIM LIQUID', 'The card with its stock cooler removed (PCB MS-V510). It hangs fingers-down and connects through a riser that runs behind it.'],
  itx_board: ['Hardware', 'Mini-ITX AM5 board', 'A representative layout: the exact board is not known, so the VRM positions under the monoblock must be set from the real one.'],
  psu_atx: ['Hardware', 'ATX power supply', 'The bay takes an ATX unit up to 180 mm long. MSI asks for 850 W or more with this card.'],
  radiator_240: ['Hardware', 'Two slim 240 mm radiators', 'Aluminium, because the cold plates are aluminium. Four 120 mm fans pull room air through the machine and out of the back.'],
  fan_120: ['Hardware', 'Four 120 mm fans', 'Mounted inside the radiators, exhausting backwards.'],
  ddc_pump: ['Hardware', 'DDC-class pump', 'Bolts under the printed heart.'],
};
const TEXT = {
  whole: ['Plate IX · Theatre', 'The whole machine', 'Drag to turn it. Choose a view above, select a part, or play the tour.'],
  exploded: ['Plate IX · Anatomy', 'Taken apart', 'Five steel bones, four aluminium organs and the hardware they carry.'],
  heat: ['Plate IX · Heat', 'Where the heat goes', 'Simulated metal temperature on the organs and coolant temperature in the tubes. Move the fans and watch the loop respond.'],
  flow: ['Plate IX · Blood', 'One loop', 'Pump, 4090, processor and VRM, upper radiator, lower radiator, pump.'],
  inside: ['Plate IX · Section', 'Inside the 4090 block', 'Organ I cut through the die: nozzle, gyroid core, divider, gallery.'],
};

// ---------------------------------------------------------------- scene
const stage = $('#stage');
let renderer, scene, camera, controls;
let dirty = true;
const invalidate = () => { dirty = true; };
const loader = new GLTFLoader();
loader.setMeshoptDecoder(MeshoptDecoder);

function progress(p, text) {
  const b = $('#load-bar');
  if (b) { b.style.width = Math.round(p * 100) + '%'; }
  if (text) { $('#load-text').textContent = text; }
}
function loadModel(name) {
  return new Promise((resolve, reject) => {
    if (!window.MARROW_MODEL_B64) { loader.load('model/' + name + '.glb', resolve, undefined, reject); return; }
    fetch('model/' + name + '.b64.json').then((r) => r.json()).then((j) => {
      const bin = atob(j.b64), buf = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) { buf[i] = bin.charCodeAt(i); }
      loader.parse(buf.buffer, '', resolve, reject);
    }).catch(reject);
  });
}
const getJSON = (u) => fetch(u).then((r) => { if (!r.ok) { throw new Error(u); } return r.json(); });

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
  camera.position.set(-0.62, 0.42, 0.92);
  controls = new OrbitControls(camera, renderer.domElement);
  controls.target.set(0, 0.185, -0.16);
  controls.enableDamping = !reduce;
  controls.minDistance = 0.12;
  controls.maxDistance = 6;
  controls.autoRotateSpeed = 0.7;
  controls.addEventListener('change', invalidate);
  controls.addEventListener('start', () => { S.tween = null; stopTour(); });
  const key = new THREE.DirectionalLight(0xfff0e0, 1.6);
  key.position.set(-1.2, 1.6, 1.4);
  scene.add(key);
  const rim = new THREE.DirectionalLight(0xbfd8ff, 1.2);
  rim.position.set(1.4, 0.8, -1.6);
  scene.add(rim);
  S.mats = {
    alu: new THREE.MeshStandardMaterial({ color: 0xcdd4da, metalness: 1, roughness: 0.42 }),
    steel: new THREE.MeshStandardMaterial({ color: 0x77828d, metalness: 1, roughness: 0.3 }),
    heat: new THREE.MeshStandardMaterial({ color: 0xffffff, vertexColors: true, metalness: 0, roughness: 0.75 }),
    ghost: new THREE.MeshStandardMaterial({ color: 0xcfd8df, metalness: 0.2, roughness: 0.5, transparent: true, opacity: 0.13, depthWrite: false }),
    dim: new THREE.MeshStandardMaterial({ color: 0x1a232c, metalness: 0.1, roughness: 0.8, transparent: true, opacity: 0.22, depthWrite: false }),
    faint: new THREE.MeshStandardMaterial({ color: 0x8ea5b8, metalness: 0.1, roughness: 0.8, transparent: true, opacity: 0.06, depthWrite: false }),
    wall: new THREE.MeshStandardMaterial({ color: 0xdfe8ee, metalness: 0, roughness: 0.1, transparent: true, opacity: 0.1, depthWrite: false }),
    flat: {},
  };
  new ResizeObserver(resize).observe(stage);
  resize();
}

function barHeight() { const b = document.querySelector('.bar'); return b ? b.getBoundingClientRect().height : 0; }
function viewOffset() {
  // keep the model centred in the part of the stage that the panel does not cover
  const w = stage.clientWidth, h = stage.clientHeight, p = $('#panel');
  if (!p || !w || !h) { return; }
  const r = p.getBoundingClientRect(), bar = barHeight();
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

// ---------------------------------------------------------------- parts, explosion
function adopt(gltf) {
  scene.add(gltf.scene);
  scene.updateMatrixWorld(true);
  const th = S.th, EN = V(...th.explode.basis.en), ES = V(...th.explode.basis.es);
  LAYERS.forEach((layer) => {
    const g = gltf.scene.getObjectByName(layer);
    if (!g) { return; }
    g.children.slice().forEach((node) => {
      const row = th.explode.parts.find((r) => node.name.indexOf(r.match) === 0);
      const part = { node, layer, name: node.name, base: node.position.clone(), off: V(0, 0, 0), fade: !!(row && row.fade), meshes: [], len: 0 };
      if (row && !row.fade) {
        const w = V(row.x || 0, row.y || 0, (row.z || 0) + (row.nolift ? 0 : th.explode.lift || 0))
          .addScaledVector(EN, row.en || 0).addScaledVector(ES, row.es || 0);
        part.len = w.length();
        const inv = new THREE.Matrix3().setFromMatrix4(new THREE.Matrix4().copy(node.parent.matrixWorld).invert());
        part.off = w2v([w.x, w.y, w.z]).applyMatrix3(inv);
      }
      node.traverse((o) => {
        if (!o.isMesh) { return; }
        part.meshes.push(o);
        o.userData.part = part;
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        if (layer === 'host' || layer === 'loop') { mats.forEach(fixMaterial); }
        o.userData.kind = /coolant/.test(mats[0].name) ? 'liquid' : (/pvc_clear/.test(mats[0].name) ? 'wall' : 'solid');
        o.userData.hasHeat = layer === 'alu' && !!o.geometry.getAttribute('color');
        if (layer === 'alu') { o.material = S.mats.alu; }
        if (layer === 'steel') { o.material = S.mats.steel; }
        o.userData.orig = o.material;
      });
      const box = new THREE.Box3().setFromObject(node);
      part.radius = box.getSize(V(0, 0, 0)).length() / 2;
      part.anchor = node.worldToLocal(box.getCenter(V(0, 0, 0)));
      S.parts.push(part);
    });
  });
}
function stagger() {
  const max = Math.max(1, ...S.parts.map((p) => p.len));
  S.parts.forEach((p) => { p.delay = 0.3 * (1 - p.len / max); });        // the parts that travel furthest leave first
}
function layerOn(layer) {
  if (S.mode !== 'whole' && S.mode !== 'exploded') { return true; }
  const cb = $('[data-layer="' + layer + '"]');
  return !cb || cb.checked;
}
function applyExplode() {
  S.parts.forEach((p) => {
    if (p.fade) { return; }
    p.node.position.copy(p.base).addScaledVector(p.off, smooth((S.ex - p.delay) / 0.7));
  });
}
function worldAnchor(p) { return p.node.localToWorld(p.anchor.clone()); }
function boundsAt(ex) {
  const keep = S.ex;
  S.ex = ex;
  applyExplode();
  scene.updateMatrixWorld(true);
  const box = new THREE.Box3();
  S.parts.forEach((p) => { if (!p.fade) { box.expandByObject(p.node); } });
  S.ex = keep;
  applyExplode();
  scene.updateMatrixWorld(true);
  const s = new THREE.Sphere();
  box.getBoundingSphere(s);
  return s;
}

// ---------------------------------------------------------------- camera
function fitFrom(centre, radius, dir, pad) {
  const vf = camera.fov * Math.PI / 180, hf = 2 * Math.atan(Math.tan(vf / 2) * camera.aspect);
  const w = stage.clientWidth, h = stage.clientHeight, r = $('#panel').getBoundingClientRect();
  // the free part of the stage is narrower (or shorter) than the stage itself
  const bar = barHeight();
  const fx = r.width >= w - 2 ? 1 : Math.max(0.4, r.left / w), fy = r.width >= w - 2 ? Math.max(0.3, (r.top - bar) / h) : (h - bar) / h;
  const d = radius / Math.sin(Math.min(vf * fy, hf * fx) / 2) * (pad || 1.0);
  return { tgt: centre.clone(), pos: centre.clone().addScaledVector(dir.clone().normalize(), d) };
}
function preset(mode) {
  const th = S.th;
  if (mode === 'inside') {
    // look into the cut from in front and a little above it; no sideways offset, so the block lies level on screen
    const c = w2v(th.anchors.gpu_block_centre), en = d2v(th.show.e_n), es = d2v(th.show.e_s);
    const dir = en.clone().multiplyScalar(0.78).addScaledVector(es, 0.62);
    return fitFrom(c, 0.1, dir);
  }
  if (mode === 'exploded') { return fitFrom(S.sphere1.center, S.sphere1.radius * 0.66, V(-0.797, 0.342, 0.498)); }
  if (mode === 'heat' || mode === 'flow') { return fitFrom(S.sphere0.center, S.sphere0.radius * 0.98, V(-0.42, 0.26, 1)); }
  return fitFrom(S.sphere0.center, S.sphere0.radius * 0.98, V(-0.62, 0.3, 1.0));
}
function flyTo(p, seconds) {
  if (reduce || !seconds) { camera.position.copy(p.pos); controls.target.copy(p.tgt); controls.update(); invalidate(); return; }
  S.tween = { t: 0, dur: seconds, p0: camera.position.clone(), t0: controls.target.clone(), p1: p.pos, t1: p.tgt };
}

// ---------------------------------------------------------------- loop model at a fan speed
function loopAt(load, rpm) {
  const sw = S.site.sims.loop.sweep.filter((r) => r.material === 'AlSi10Mg' && r.load === load).sort((a, b) => a.rpm - b.rpm);
  let a = sw[0], b = sw[sw.length - 1];
  for (let i = 0; i < sw.length - 1; i++) { if (rpm >= sw[i].rpm && rpm <= sw[i + 1].rpm) { a = sw[i]; b = sw[i + 1]; break; } }
  const k = a === b || b.rpm === a.rpm ? 0 : clamp01((rpm - a.rpm) / (b.rpm - a.rpm));
  const mix = (key) => a[key] + (b[key] - a[key]) * k;
  const tubes = {};
  Object.keys(a.tubes_c || {}).forEach((t) => { tubes[t] = a.tubes_c[t] + (b.tubes_c[t] - a.tubes_c[t]) * k; });
  return { gpu: mix('gpu_hotspot_c'), cpu: mix('cpu_tj_c'), cool: mix('coolant_max_c'), heat: mix('heat_w'), flow: a.flow_lpm, dp: a.loop_dp_kpa, tubes };
}

// ---------------------------------------------------------------- coolant dots in the tubes, flow lines in the blocks
function buildTubes() {
  const names = Object.keys(S.th.tubes);
  S.tubes = names.map((n) => {
    const pts = S.th.tubes[n].map(w2v), cum = [0];
    for (let i = 1; i < pts.length; i++) { cum.push(cum[i - 1] + pts[i].distanceTo(pts[i - 1])); }
    return { name: n, pts, cum, len: cum[cum.length - 1], count: Math.max(3, Math.round(cum[cum.length - 1] / 0.024)), temp: 0 };
  });
  const total = S.tubes.reduce((s, t) => s + t.count, 0);
  const mesh = new THREE.InstancedMesh(new THREE.SphereGeometry(0.0036, 12, 8), new THREE.MeshBasicMaterial({ color: 0xffffff }), total);
  mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  mesh.frustumCulled = false;
  mesh.visible = false;
  scene.add(mesh);
  S.dots = mesh;
  moveDots(0);
}
function along(tube, s) {
  const { pts, cum } = tube;
  let i = 1;
  while (i < cum.length - 1 && cum[i] < s) { i++; }
  const k = (s - cum[i - 1]) / Math.max(1e-9, cum[i] - cum[i - 1]);
  return pts[i - 1].clone().lerp(pts[i], clamp01(k));
}
const _m4 = new THREE.Matrix4();
function moveDots(t) {
  if (!S.dots) { return; }
  let j = 0;
  S.tubes.forEach((tube) => {
    for (let i = 0; i < tube.count; i++) {
      const s = ((i / tube.count) * tube.len + t * 0.09) % tube.len;
      const p = along(tube, s);
      _m4.makeTranslation(p.x, p.y, p.z);
      S.dots.setMatrixAt(j++, _m4);
    }
  });
  S.dots.instanceMatrix.needsUpdate = true;
}
function colourLoop() {
  if (!S.tubes) { return; }
  const row = loopAt(S.load, S.rpm);
  const ts = Object.values(row.tubes);
  const lo = Math.min(...ts), hi = Math.max(...ts);
  let j = 0;
  S.tubes.forEach((tube) => {
    tube.temp = row.tubes[tube.name];
    const c = col3(coolRamp((tube.temp - lo) / Math.max(1e-6, hi - lo)));
    for (let i = 0; i < tube.count; i++) { S.dots.setColorAt(j++, c); }
    let m = S.mats.flat['tube_' + tube.name];
    if (!m) { m = S.mats.flat['tube_' + tube.name] = new THREE.MeshStandardMaterial({ roughness: 0.3, metalness: 0, transparent: true, opacity: 0.55, depthWrite: false }); }
    m.color.copy(c);
    m.emissive.copy(c).multiplyScalar(0.25);
  });
  if (S.dots.instanceColor) { S.dots.instanceColor.needsUpdate = true; }
  S.row = row;
  S.range = [lo, hi];
}

function buildFlow(data, keys, keep) {
  const pos = [], col = [], uu = [];
  let tmax = 1e-6;
  const packs = keys.filter((k) => data[k]).map((k) => {
    const d = data[k], bin = atob(d.b64), buf = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) { buf[i] = bin.charCodeAt(i); }
    const a = new Float32Array(buf.buffer);
    for (let i = 3; i < a.length; i += d.stride) { tmax = Math.max(tmax, a[i]); }
    return { a, counts: d.counts, stride: d.stride };
  });
  packs.forEach(({ a, counts, stride }) => {
    let o = 0;
    counts.forEach((n) => {
      let len = Math.random() * 0.07;
      for (let i = 0; i < n - 1; i++) {
        const p = (o + i) * stride, q = (o + i + 1) * stride;
        const wa = [a[p], a[p + 1], a[p + 2]], wb = [a[q], a[q + 1], a[q + 2]];
        const A = w2v(wa), B = w2v(wb), seg = A.distanceTo(B);
        if (!keep || (keep(wa) && keep(wb))) {
          const ca = inferno(0.25 + 0.75 * a[p + 3] / tmax), cb = inferno(0.25 + 0.75 * a[q + 3] / tmax);
          pos.push(A.x, A.y, A.z, B.x, B.y, B.z);
          col.push(ca[0], ca[1], ca[2], cb[0], cb[1], cb[2]);
          uu.push(len, len + seg);
        }
        len += seg;
      }
      o += n;
    });
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.setAttribute('u', new THREE.Float32BufferAttribute(uu, 1));
  const m = new THREE.ShaderMaterial({
    uniforms: { time: { value: 0 } }, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
    vertexShader: 'attribute float u; attribute vec3 color; varying float vu; varying vec3 vc; void main(){ vu=u; vc=color; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }',
    fragmentShader: 'uniform float time; varying float vu; varying vec3 vc; void main(){ float p=fract(vu*14.0-time*0.9); float k=0.28+0.72*smoothstep(0.55,1.0,p); gl_FragColor=vec4(vc*k*1.5, 0.9*k); }',
  });
  const lines = new THREE.LineSegments(g, m);
  lines.frustumCulled = false;
  lines.visible = false;
  scene.add(lines);
  return lines;
}
function needFlow() {
  if (S.flowAll || S.flowLoading) { return; }
  S.flowLoading = true;
  getJSON('data/flow.json').then((d) => {
    const sh = S.th.show, g = S.th.gpu;
    const sOf = (w) => (w[0] - sh.origin[0]) * sh.e_s[0] + (w[1] - sh.origin[1]) * sh.e_s[1] + (w[2] - sh.origin[2]) * sh.e_s[2];
    S.flowAll = buildFlow(d, ['gpu', 'mono'], null);
    S.flowCut = buildFlow(d, ['gpu'], g ? (w) => sOf(w) - g.origin_show[1] <= g.cy + 0.6 : null);
    applyMode();
  }).catch(() => {});
}
function needCut() {
  if (S.cut || S.cutLoading) { return; }
  S.cutLoading = true;
  loadModel('marrow_cut').then((gltf) => {
    S.cut = gltf.scene;
    S.cut.traverse((o) => {
      if (!o.isMesh) { return; }
      if (!o.geometry.getAttribute('normal')) { o.geometry.computeVertexNormals(); }
      o.material = S.mats.heat;
    });
    S.cut.visible = false;
    scene.add(S.cut);
    applyMode();
  }).catch(() => {});
}

// ---------------------------------------------------------------- labels
const labelBox = $('#labels');
const LAB = { parts: [], inside: [], heat: [] };
function mkLabel(cls, html) {
  const e = document.createElement('div');
  e.className = 'lab ' + cls;
  e.innerHTML = html;
  e.style.display = 'none';
  labelBox.appendChild(e);
  return e;
}
function buildLabels() {
  const seen = {};
  NAMES.forEach(([prefix, text, cls]) => {
    const part = S.parts.find((p) => p.name.indexOf(prefix) === 0);
    if (!part || seen[prefix]) { return; }
    seen[prefix] = 1;
    const el = mkLabel(cls, text);
    el.addEventListener('click', () => select(part));
    LAB.parts.push({ el, part });
  });
  // features of the cut block: a dot on the feature, a stem, and the name set off above or below it
  const DY = { inlet: -112, nozzle: -64, outlet: -76, gallery: -76, divider: 70, die: 62, core: 104 };
  (S.th.anchors.inside || []).forEach((a) => {
    const dy = DY[a.key] || -70, el = mkLabel('lead', '');
    el.innerHTML = '<i class="stem" style="height:' + Math.abs(dy) + 'px;top:' + Math.min(0, dy) + 'px"></i><span class="tag" style="top:' + dy + 'px"></span>';
    el.lastChild.textContent = a.label;
    LAB.inside.push({ el, at: w2v(a.at) });
    const li = document.createElement('li'), b = document.createElement('b');
    b.textContent = a.label;
    li.appendChild(b);
    li.appendChild(document.createTextNode(' ' + a.note));
    $('#in-feat').appendChild(li);
  });
  const part = (n) => S.parts.find((p) => p.name.indexOf(n) === 0);
  const port = (a, b) => { const P = S.th.ports; return P[a] && P[b] ? w2v(P[a].p).lerp(w2v(P[b].p), 0.5) : null; };
  S.stations = [
    { key: 'gpu', part: part('gpu_block'), el: mkLabel('heat', '') }, { key: 'mono', part: part('monoblock'), el: mkLabel('heat', '') },
    { key: 'radA', at: port('radA_hi', 'radA_lo'), el: mkLabel('cool', '') }, { key: 'radB', at: port('radB_hi', 'radB_lo'), el: mkLabel('cool', '') },
    { key: 'pump', part: part('heart'), el: mkLabel('heat', '') },
  ].filter((s) => s.part || s.at);
  S.chips = (S.tubes || []).map((t) => ({ tube: t, el: mkLabel('chip', ''), at: along(t, t.len * 0.5) }));
}
function updateHeatText() {
  if (!S.row || !S.stations) { return; }
  const lp = S.site.sims.loop, ld = lp.loads[S.load], as = lp.assumptions, row = S.row;
  const C = row.flow / 60000 * as.rho * as.cp, t = row.tubes;
  const q = {
    gpu: '4090 +' + f(ld.gpu) + ' W', mono: 'CPU, VRM, M.2 +' + f(ld.cpu + ld.vrm + (ld.aux || 0)) + ' W',
    radA: 'Radiator −' + f(C * (t.T3_mono_radA - t.T4_radA_radB)) + ' W', radB: 'Radiator −' + f(C * (t.T4_radA_radB - t.T5_radB_heart)) + ' W',
    pump: 'Pump +' + f(as.pump_heat_w) + ' W',
  };
  S.stations.forEach((s) => { s.el.textContent = q[s.key]; });
  S.chips.forEach((c) => { c.el.textContent = f(c.tube.temp, 1) + ' °C'; });
  $$('[data-r]').forEach((e) => {
    const k = e.getAttribute('data-r');
    if (k === 'gpu') { e.textContent = f(row.gpu); }
    if (k === 'cpu') { e.textContent = f(row.cpu); }
    if (k === 'cool') { e.textContent = f(row.cool); }
    if (k === 'heat') { e.textContent = f(row.heat); }
    if (k === 'flow') { e.textContent = f(row.flow, 1); }
    if (k === 'dp') { e.textContent = f(row.dp); }
    if (k === 'cmin') { e.textContent = f(S.range[0], 1) + ' °C'; }
    if (k === 'cmax') { e.textContent = f(S.range[1], 1) + ' °C'; }
    if (k === 'tscale') { e.textContent = '+' + f(S.site.sims.gpu_thermal_scale_K) + ' K'; }
    if (k === 'cnote') {
      e.textContent = 'The coolant warms by only ' + f(S.range[1] - S.range[0], 1) + ' K around the loop. Nearly all of the temperature rise sits between metal and coolant, and inside the chips.';
    }
  });
}
const _v = V(0, 0, 0);
function project(world) {
  _v.copy(world).project(camera);
  if (_v.z > 1 || Math.abs(_v.x) > 1.02 || Math.abs(_v.y) > 1.02) { return null; }
  return [(_v.x * 0.5 + 0.5) * stage.clientWidth, (-_v.y * 0.5 + 0.5) * stage.clientHeight];
}
function setAt(el, xy) {
  el.style.display = '';
  el.style.transform = 'translate(-50%,-50%) translate(' + xy[0].toFixed(1) + 'px,' + xy[1].toFixed(1) + 'px)';
}
function put(el, world, show) {
  const xy = show ? project(world) : null;
  if (!xy) { el.style.display = 'none'; return; }
  setAt(el, xy);
}
function spread(live) {
  // push apart the labels that would sit on top of each other (top to bottom, a few passes)
  live.sort((a, b) => a.y - b.y);
  for (let pass = 0; pass < 3; pass++) {
    for (let i = 0; i < live.length; i++) {
      for (let j = i + 1; j < live.length; j++) {
        const a = live[i], b = live[j];
        if (Math.abs(a.x - b.x) < (a.w + b.w) / 2 + 6 && Math.abs(a.y - b.y) < 21) { b.y = a.y + 21; }
      }
    }
  }
  live.forEach((l) => setAt(l.el, [l.x, l.y]));
}
function placeLabels() {
  const narrow = stage.clientWidth < 700;
  const exOn = S.mode === 'exploded' && S.labels && S.ex > 0.55;
  let live = [];
  LAB.parts.forEach((l) => {
    const on = exOn && layerOn(l.part.layer) && !(narrow && l.part.layer === 'host');
    const xy = on ? project(worldAnchor(l.part)) : null;
    if (!xy) { l.el.style.display = 'none'; return; }
    l.el.style.display = '';
    l.el.style.opacity = String(smooth((S.ex - 0.55) / 0.3));
    live.push({ el: l.el, x: xy[0], y: xy[1], w: l.el.offsetWidth || 90 });
  });
  spread(live);
  live = [];
  const heatOn = S.mode === 'heat';
  (S.stations || []).concat(S.chips || []).forEach((s) => {
    const on = heatOn && !(narrow && s.tube);
    const xy = on ? project(s.at || worldAnchor(s.part)) : null;
    if (!xy) { s.el.style.display = 'none'; return; }
    s.el.style.display = '';
    live.push({ el: s.el, x: xy[0], y: xy[1], w: s.el.offsetWidth || 80 });
  });
  spread(live);
  LAB.inside.forEach(({ el, at }) => put(el, at, S.mode === 'inside' && S.insideLabels && !!S.cut));
}

// ---------------------------------------------------------------- what is drawn in each mode
function flatHeat(key, v) {
  let m = S.mats.flat[key];
  if (!m) { m = S.mats.flat[key] = new THREE.MeshStandardMaterial({ metalness: 0, roughness: 0.75 }); }
  m.color.copy(col3(inferno(v)));
  return m;
}
function applyMode() {
  if (!S.ready) { return; }
  const m = S.mats, mode = S.mode, sims = S.site.sims, scale = sims.gpu_thermal_scale_K || 30;
  let sinkV = 0.7;
  const cp = sims.m2_sink && sims.m2_sink.coupled;
  if (cp) { sinkV = clamp01(((cp.sink_at_ssd_c + cp.sink_at_chipset_c) / 2 - cp.coolant_mono_in_c) / scale); }
  S.parts.forEach((p) => {
    let vis = layerOn(p.layer);
    if (p.fade) { vis = vis && S.ex < 0.02 && (mode === 'whole' || mode === 'exploded'); }
    if (mode === 'inside') { vis = p.name.indexOf('gpu_4090') === 0; }
    p.node.visible = vis;
    if (!vis) { return; }
    const focusOut = (mode === 'whole' || mode === 'exploded') && S.sel && S.sel !== p;
    p.meshes.forEach((o) => {
      const kind = o.userData.kind;
      if (mode === 'whole' || mode === 'exploded') { o.material = focusOut ? (p.layer === 'alu' || p.layer === 'steel' ? m.ghost : m.dim) : o.userData.orig; return; }
      if (mode === 'inside') { o.material = m.dim; return; }
      if (p.layer === 'loop') {
        if (kind === 'liquid') { o.material = mode === 'heat' ? (m.flat['tube_' + p.name] || m.wall) : m.wall; } else { o.material = kind === 'wall' ? m.wall : m.dim; }
        return;
      }
      if (p.layer === 'alu') {
        if (mode === 'heat') {
          o.material = o.userData.hasHeat ? m.heat : (p.name.indexOf('m2_sink') === 0 ? flatHeat('sink', sinkV) : flatHeat('heart', 0.04));
        } else { o.material = m.ghost; }
        return;
      }
      o.material = p.layer === 'steel' ? m.faint : m.dim;
    });
  });
  if (S.dots) { S.dots.visible = mode === 'heat' || mode === 'flow'; }
  if (S.flowAll) { S.flowAll.visible = mode === 'flow'; }
  if (S.flowCut) { S.flowCut.visible = mode === 'inside'; }
  if (S.cut) { S.cut.visible = mode === 'inside'; }
  invalidate();
}

// ---------------------------------------------------------------- selection + card
function select(part) {
  if (S.sel === part) { part = null; }
  S.sel = part;
  const card = $('#card');
  $$('#partlist button').forEach((b) => b.setAttribute('aria-current', String(!!part && b.dataset.part === part.name)));
  if (!part) { card.hidden = true; applyMode(); return; }
  const key = Object.keys(CARDS).find((k) => part.name.indexOf(k) === 0);
  const c = CARDS[key] || ['Part', part.name, ''];
  $('#c-kicker').textContent = c[0];
  $('#c-title').textContent = c[1];
  $('#c-text').textContent = c[2];
  const dl = $('#c-data');
  dl.innerHTML = '';
  const add = (k, v) => { const dt = document.createElement('dt'), dd = document.createElement('dd'); dt.textContent = k; dd.textContent = v; dl.appendChild(dt); dl.appendChild(dd); };
  const meta = S.site.parts[key], sims = S.site.sims, mac = sims.macro || {};
  if (meta) {
    add('Mass', f(meta.mass_g) + ' g');
    add('Size', meta.bbox_mm.map((v) => f(v)).join(' × ') + ' mm');
    add('Print', '$' + f(meta.cost_usd_jlc_pcbway[0]) + ' – $' + f(meta.cost_usd_jlc_pcbway[1]));
  }
  const g = mac.gpu_block_AlSi10Mg_3, mo = mac.monoblock_AlSi10Mg_3, cp = sims.m2_sink && sims.m2_sink.coupled, fe = sims.fea;
  if (key === 'gpu_block' && g) { add('Die, 390 W', '+' + f(g.heaters['1'].T_mean_rise_K, 1) + ' K over coolant'); add('Drop', f(g.dp_Pa / 1000, 1) + ' kPa at 3 L/min'); }
  if (key === 'monoblock' && mo) { add('CPU pad', '+' + f(mo.heaters['1'].T_mean_rise_K, 1) + ' K over coolant'); add('VRM', '+' + f(mo.heaters['2'].T_mean_rise_K, 1) + ' K'); }
  if (key === 'm2_sink' && cp) { add('SSD', f(cp.ssd_c) + ' °C at 7 W'); add('Chipset', f(cp.chipset_c) + ' °C at 6 W'); }
  if (key === 'heart') { add('Reservoir', '41 mL'); }
  if (key && key.indexOf('frame_') === 0 && fe) { add('Frame, worst case', f(fe.cases[1].vm_max_smoothed_MPa) + ' MPa, ' + f(fe.cases[1].safety_factor_yield) + '× margin'); }
  card.hidden = false;
  applyMode();
  const c0 = worldAnchor(part), dir = camera.position.clone().sub(controls.target);
  flyTo(fitFrom(c0, Math.max(0.05, part.radius) * 1.15, dir), 0.9);
}
function pick(ev) {
  if (S.mode !== 'whole' && S.mode !== 'exploded') { return; }
  const r = renderer.domElement.getBoundingClientRect();
  const ndc = new THREE.Vector2(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
  const ray = new THREE.Raycaster();
  ray.setFromCamera(ndc, camera);
  const meshes = [];
  S.parts.forEach((p) => { if (p.node.visible) { p.meshes.forEach((o) => meshes.push(o)); } });
  const hit = ray.intersectObjects(meshes, false).find((h) => h.object.userData.kind !== 'wall');
  if (hit) { select(hit.object.userData.part); } else if (S.sel) { select(null); }
}

// ---------------------------------------------------------------- modes, tour, wiring
function setMode(mode, opt) {
  opt = opt || {};
  if (MODES.indexOf(mode) < 0) { mode = 'whole'; }
  S.mode = mode;
  if (S.sel) { S.sel = null; $('#card').hidden = true; }
  $$('.modes [data-mode]').forEach((b) => b.setAttribute('aria-selected', String(b.dataset.mode === mode)));
  $$('#panel section[data-for]').forEach((s) => { s.hidden = s.dataset.for.split(' ').indexOf(mode) < 0; });
  const t = TEXT[mode];
  $('#p-kicker').textContent = t[0];
  $('#p-title').textContent = t[1];
  $('#p-lede').textContent = t[2];
  S.exTarget = mode === 'exploded' ? Number($('#ex').value) / 100 : 0;
  if (mode === 'exploded' && S.exTarget < 0.05) { S.exTarget = 1; $('#ex').value = 100; }
  $('#ex-play').textContent = S.exTarget > 0.5 ? 'Assemble' : 'Take apart';
  if (reduce) { S.ex = S.exTarget; applyExplode(); }
  if (mode === 'flow' || mode === 'inside') { needFlow(); }
  if (mode === 'inside') { needCut(); }
  $('#hint').textContent = mode === 'whole' || mode === 'exploded' ? 'Drag to orbit · scroll or pinch to zoom · click a part' : 'Drag to orbit · scroll or pinch to zoom';
  applyMode();
  viewOffset();
  camera.updateProjectionMatrix();
  if (!opt.keepCamera) { flyTo(preset(mode), opt.instant ? 0 : 1.1); }
  if (!opt.silent && window.history && history.replaceState) { history.replaceState(null, '', '#' + mode); }
}
const TOUR = [
  ['whole', 6.5, 'MARROW', 'An open chassis for a mini-ITX board and a liquid-cooled RTX 4090.'],
  ['exploded', 8.5, 'Anatomy', 'Five steel bones, four aluminium organs, one loop. Nine printed parts, each inside a 300 mm printer.'],
  ['heat', 8, 'Heat', () => 'Full load, ' + f(loopAt('full', 1500).heat) + ' W. The 4090 settles at ' + f(loopAt('full', 1500).gpu) + ' °C at its hot spot.'],
  ['flow', 8, 'Blood', () => f(loopAt('full', 1500).flow, 1) + ' litres a minute through gyroid cores. The coolant warms under 2 K on the way round.'],
  ['inside', 9, 'Section', 'Inside the 4090 block: a slot nozzle onto the die, then a 5 mm gyroid.'],
];
function showStep(i) {
  const s = TOUR[i];
  S.tour = { i, t: 0, dur: s[1] };
  setMode(s[0], { silent: true });
  $('#cap-k').textContent = (i + 1) + ' / ' + TOUR.length + ' · ' + s[2];
  $('#cap-t').textContent = typeof s[3] === 'function' ? s[3]() : s[3];
  $('#caption').hidden = false;
  controls.autoRotate = !reduce;
}
function stopTour() {
  if (!S.tour) { return; }
  S.tour = null;
  controls.autoRotate = false;
  $('#caption').hidden = true;
  $('#tour').setAttribute('aria-pressed', 'false');
  $('#tour').textContent = 'Play tour';
  $('#panel').classList.remove('folded');
  viewOffset();
  camera.updateProjectionMatrix();
}
function startTour() {
  $('#tour').setAttribute('aria-pressed', 'true');
  $('#tour').textContent = 'Stop tour';
  if (window.matchMedia('(max-width: 820px)').matches) { $('#panel').classList.add('folded'); }
  S.rpm = 1500; S.load = 'full';
  $('#rpm').value = 1500; $('#rpm-v').textContent = '1500';
  $$('[data-load]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.load === 'full')));
  colourLoop(); updateHeatText();
  showStep(0);
}

function wire() {
  $$('.modes [data-mode]').forEach((b) => b.addEventListener('click', () => { stopTour(); setMode(b.dataset.mode); }));
  $$('[data-layer]').forEach((c) => c.addEventListener('change', applyMode));
  $('#ex').addEventListener('input', (e) => { S.exTarget = Number(e.target.value) / 100; S.ex = S.exTarget; applyExplode(); $('#ex-play').textContent = S.exTarget > 0.5 ? 'Assemble' : 'Take apart'; applyMode(); });
  $('#ex-play').addEventListener('click', () => {
    S.exTarget = S.exTarget > 0.5 ? 0 : 1;
    $('#ex-play').textContent = S.exTarget > 0.5 ? 'Assemble' : 'Take apart';
    if (reduce) { S.ex = S.exTarget; applyExplode(); applyMode(); }
  });
  $('#lab-on').addEventListener('change', (e) => { S.labels = e.target.checked; invalidate(); });
  $('#in-lab').addEventListener('change', (e) => { S.insideLabels = e.target.checked; invalidate(); });
  $$('[data-load]').forEach((b) => b.addEventListener('click', () => {
    S.load = b.dataset.load;
    $$('[data-load]').forEach((o) => o.setAttribute('aria-pressed', String(o === b)));
    colourLoop(); updateHeatText(); invalidate();
  }));
  $('#rpm').addEventListener('input', (e) => { S.rpm = Number(e.target.value); $('#rpm-v').textContent = e.target.value; colourLoop(); updateHeatText(); invalidate(); });
  $('#card-x').addEventListener('click', () => select(null));
  $('#tour').addEventListener('click', () => { if (S.tour) { stopTour(); } else { startTour(); } });
  $('#fold').addEventListener('click', () => {
    const p = $('#panel'), folded = p.classList.toggle('folded');
    $('#fold').textContent = folded ? 'Show' : 'Hide';
    $('#fold').setAttribute('aria-expanded', String(!folded));
    viewOffset(); camera.updateProjectionMatrix(); invalidate();
  });
  let down = null;
  renderer.domElement.addEventListener('pointerdown', (e) => { down = { x: e.clientX, y: e.clientY, t: performance.now() }; });
  renderer.domElement.addEventListener('pointerup', (e) => {
    if (down && Math.hypot(e.clientX - down.x, e.clientY - down.y) < 6 && performance.now() - down.t < 500) { pick(e); }
    down = null;
  });
  window.addEventListener('hashchange', () => { const m = location.hash.slice(1); if (MODES.indexOf(m) >= 0 && m !== S.mode) { stopTour(); setMode(m, { silent: true }); } });
  window.addEventListener('keydown', (e) => { if (e.key === 'Escape') { if (S.sel) { select(null); } stopTour(); } });
}
function partList() {
  const ul = $('#partlist');
  ['gpu_block', 'monoblock', 'heart', 'm2_sink', 'frame_pelvis', 'frame_lumbar', 'frame_thoracic', 'frame_dorsal', 'frame_cervical'].forEach((k) => {
    const part = S.parts.find((p) => p.name.indexOf(k) === 0), meta = S.site.parts[k];
    if (!part || !meta) { return; }
    const li = document.createElement('li'), b = document.createElement('button');
    b.type = 'button';
    b.dataset.part = part.name;
    b.innerHTML = '<span class="sw" style="background:' + (meta.material === '316L' ? '#70808f' : '#cdd6dd') + '"></span><span></span><span class="m"></span>';
    b.children[1].textContent = CARDS[k][1];
    b.children[2].textContent = f(meta.mass_g) + ' g';
    b.addEventListener('click', () => select(part));
    li.appendChild(b);
    ul.appendChild(li);
  });
}

function frame(dt, real) {
  S.t += dt;
  let moving = false;
  if (Math.abs(S.ex - S.exTarget) > 1e-4) {
    const step = dt / 1.6;
    S.ex = S.ex < S.exTarget ? Math.min(S.exTarget, S.ex + step) : Math.max(S.exTarget, S.ex - step);
    $('#ex').value = Math.round(S.ex * 100);
    applyExplode();
    if (S.ex < 0.03 || S.exTarget < 0.03) { applyMode(); }
    moving = true;
  }
  if (S.tween) {
    const w = S.tween;
    w.t = Math.min(1, w.t + dt / w.dur);
    const k = w.t < 0.5 ? 4 * w.t * w.t * w.t : 1 - Math.pow(-2 * w.t + 2, 3) / 2;
    camera.position.lerpVectors(w.p0, w.p1, k);
    controls.target.lerpVectors(w.t0, w.t1, k);
    if (w.t >= 1) { S.tween = null; }
    moving = true;
  }
  if (S.tour) {
    S.tour.t += real;                 // wall-clock, so a slow device does not stretch the tour
    $('#cap-p').style.width = (100 * clamp01(S.tour.t / S.tour.dur)).toFixed(1) + '%';
    if (S.tour.t >= S.tour.dur) { if (S.tour.i + 1 < TOUR.length) { showStep(S.tour.i + 1); } else { stopTour(); setMode('whole'); } }
    moving = true;
  }
  const animated = !reduce && (S.mode === 'heat' || S.mode === 'flow' || S.mode === 'inside');
  if (animated) {
    moveDots(S.t);
    if (S.flowAll) { S.flowAll.material.uniforms.time.value = S.t; }
    if (S.flowCut) { S.flowCut.material.uniforms.time.value = S.t; }
  }
  if (controls.update()) { moving = true; }
  if (dirty || moving || animated) {
    renderer.render(scene, camera);
    placeLabels();
    dirty = false;
  }
}

function start() {
  try { initScene(); } catch (e) {
    $('#load-text').textContent = 'This view needs WebGL, which is not available here.';
    return;
  }
  progress(0.06);
  Promise.all([getJSON('data/site.json'), getJSON('data/theatre.json')]).then(([site, th]) => {
    S.site = site;
    S.th = th;
    progress(0.14, 'Loading the printed parts');
    return loadModel('marrow');
  }).then((gltf) => {
    adopt(gltf);
    progress(0.62, 'Loading the hardware');
    return loadModel('marrow_host').catch(() => null);
  }).then((host) => {
    if (host) { adopt(host); }
    stagger();
    S.sphere0 = boundsAt(0);
    S.sphere1 = boundsAt(1);
    buildTubes();
    colourLoop();
    buildLabels();
    updateHeatText();
    partList();
    wire();
    S.ready = true;
    progress(1, '');
    const m = location.hash.slice(1);
    setMode(MODES.indexOf(m) >= 0 ? m : 'whole', { instant: true, silent: true });
    if (S.mode === 'exploded') { S.ex = S.exTarget; applyExplode(); applyMode(); }
    $('#loading').classList.add('done');
    const clock = new THREE.Clock();
    renderer.setAnimationLoop(() => { const real = clock.getDelta(); frame(Math.min(0.1, real), Math.min(1.5, real)); });
    window.MARROW_THEATRE = { S, setMode, startTour, stopTour };
  }).catch((e) => {
    $('#load-text').textContent = 'The model could not be loaded.';
    if (window.console) { console.error(e); }
  });
}
start();
