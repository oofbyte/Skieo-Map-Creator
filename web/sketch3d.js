/* The sketch view: draw a rough mountain in 3D with brushes; skieo_creator/fictional.py grows the real one from it.
   K.H holds the heights in metres above the valley floor on an n x n grid (row 0 = north = -Z). Mountain and ravine
   strokes are drawn from the ground as it was when the stroke began, so dragging back and forth never piles up. */
import * as THREE from 'three';
import { OrbitControls } from './vendor/three/OrbitControls.js';

const $ = (id) => document.getElementById(id);
const FT = 3.28084, EXAG = 1.5, UNDOS = 60, MIN_TOP = 100;
// size: brush radius as a share of the map; amount: metres as a share of the tallest mountain, or strength
const TOOLS = {
  mountain: { label: 'Mountain', tip: 'Click for a peak, drag for a ridge.', what: 'Height', metres: true, size: 0.2, amount: 0.35 },
  ravine: { label: 'Ravine', tip: 'Drag to cut a ravine. With a big brush: a valley.', what: 'Depth', metres: true, size: 0.05, amount: 0.15 },
  raise: { label: 'Raise', tip: 'Hold to push the ground up.', what: 'Strength', size: 0.1, amount: 0.4 },
  lower: { label: 'Lower', tip: 'Hold to press the ground down.', what: 'Strength', size: 0.1, amount: 0.4 },
  smooth: { label: 'Smooth', tip: 'Hold to round off peaks and edges.', what: 'Strength', size: 0.1, amount: 0.5 },
  flatten: { label: 'Flatten', tip: 'Drag to level the ground at the height where you start, for a base area or a plateau.', what: 'Strength', size: 0.08, amount: 0.6 },
  look: { label: 'Look around', tip: 'Drag with the left mouse button to rotate the view.' },
};
const MAX_BRUSH = 0.4, MIN_BRUSH = 0.012;
let renderer = null;      // one WebGL context for the app's lifetime, like the 3D view's
let K = null;

function toHeights(text, vert) {
  const raw = Uint8Array.from(atob(text), (c) => c.charCodeAt(0));
  return Float32Array.from(new Uint16Array(raw.buffer), (v) => v / 65535 * vert);
}
function toText(H) {
  const [lo, hi] = range(H), a = new Uint8Array(Uint16Array.from(H, (h) => Math.round((h - lo) / (hi - lo) * 65535)).buffer);
  let s = '';
  for (let i = 0; i < a.length; i += 8192) s += String.fromCharCode(...a.subarray(i, i + 8192));
  return btoa(s);
}
function range(H) {
  let lo = Infinity, hi = -Infinity;
  for (const h of H) { if (h < lo) lo = h; if (h > hi) hi = h; }
  return [lo, hi];
}
const metres = (m) => (K.opts.units === 'm' ? Math.round(m).toLocaleString('en-US') + ' m' : Math.round(m * FT).toLocaleString('en-US') + ' ft');
const smooth = (t) => { t = Math.max(0, Math.min(1, t)); return t * t * (3 - 2 * t); };

/* ------------------------------------------------------------ the ground */

const COLOUR = `
  float t = clamp(vH / uTop, 0.0, 1.0);
  vec3 c = mix(vec3(.10, .20, .10), vec3(.27, .30, .15), smoothstep(0.0, .4, t));
  c = mix(c, vec3(.29, .26, .23), smoothstep(.35, .65, t));
  c = mix(c, vec3(.80, .86, .92), smoothstep(.72, .9, t));
  float k = vH / uLine;                        // contour lines
  c *= mix(.55, 1.0, smoothstep(0.0, 1.0, abs(fract(k) - .5) / max(fwidth(k) * 1.3, 1e-5)));
  diffuseColor.rgb = c;`;

function build() {
  const { n, size } = K, half = size / 2, step = size / (n - 1);
  const pos = new Float32Array(n * n * 3), idx = new Uint32Array((n - 1) * (n - 1) * 6);
  for (let r = 0, k = 0; r < n; r++) for (let c = 0; c < n; c++, k++) { pos[k * 3] = c * step - half; pos[k * 3 + 2] = r * step - half; }
  for (let r = 0, k = 0; r < n - 1; r++) {
    for (let c = 0; c < n - 1; c++) { const a = r * n + c; idx.set([a, a + n, a + 1, a + 1, a + n, a + n + 1], k); k += 6; }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(n * n * 3), 3));
  g.setIndex(new THREE.BufferAttribute(idx, 1));
  const mat = new THREE.MeshStandardMaterial({ roughness: 0.95, metalness: 0 });
  mat.onBeforeCompile = (s) => {
    s.uniforms.uTop = K.uTop; s.uniforms.uLine = { value: 50 * EXAG };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying float vH;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvH = position.y;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vH; uniform float uTop, uLine;')
      .replace('#include <color_fragment>', COLOUR);
  };
  K.mesh = new THREE.Mesh(g, mat);
  K.mesh.frustumCulled = false;
  // walls round the edge, down below the valley floor
  K.rim = [];
  for (let c = 0; c < n; c++) K.rim.push(c);
  for (let r = 1; r < n; r++) K.rim.push(r * n + n - 1);
  for (let c = n - 2; c >= 0; c--) K.rim.push((n - 1) * n + c);
  for (let r = n - 2; r >= 0; r--) K.rim.push(r * n);
  const wall = new Float32Array(K.rim.length * 6), wi = [];
  K.rim.forEach((k, i) => {
    wall.set([pos[k * 3], 0, pos[k * 3 + 2], pos[k * 3], -size * 0.02, pos[k * 3 + 2]], i * 6);
    if (i) wi.push(i * 2 - 2, i * 2, i * 2 - 1, i * 2 - 1, i * 2, i * 2 + 1);
  });
  const w = new THREE.BufferGeometry();
  w.setAttribute('position', new THREE.BufferAttribute(wall, 3));
  w.setIndex(wi);
  K.wall = new THREE.Mesh(w, new THREE.MeshBasicMaterial({ color: 0x5b4030, side: THREE.DoubleSide }));
  K.wall.frustumCulled = false;
  K.ring = new THREE.LineLoop(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(72 * 3), 3)),
    new THREE.LineBasicMaterial({ color: 0xffffff, depthTest: false }));
  K.ring.frustumCulled = false;
  K.ring.renderOrder = 2;
  K.scene.add(K.mesh, K.wall, K.ring);
}

function refresh() {
  const { n, H } = K, p = K.mesh.geometry.attributes.position, q = K.mesh.geometry.attributes.normal, two = 2 * K.size / (n - 1);
  for (let r = 0, k = 0; r < n; r++) {
    for (let c = 0; c < n; c++, k++) {
      p.array[k * 3 + 1] = H[k] * EXAG;
      const x = (H[k - (c > 0)] - H[k + (c < n - 1)]) * EXAG, z = (H[k - (r > 0) * n] - H[k + (r < n - 1) * n]) * EXAG;
      const l = Math.hypot(x, two, z);
      q.array[k * 3] = x / l; q.array[k * 3 + 1] = two / l; q.array[k * 3 + 2] = z / l;
    }
  }
  p.needsUpdate = q.needsUpdate = true;
  const w = K.wall.geometry.attributes.position;
  K.rim.forEach((k, i) => { w.array[i * 6 + 1] = H[k] * EXAG; });
  w.needsUpdate = true;
  const [lo, hi] = range(H);
  K.uTop.value = Math.max(hi, 300) * EXAG;
  $('skInfo').textContent = `Highest point ${metres(hi - lo)} above the lowest`;
  K.dirty = false;
}

function heightAt(H, x, z) {
  const { n, size } = K, s = (n - 1) / size;
  const c = Math.max(0, Math.min(n - 1.001, (x + size / 2) * s)), r = Math.max(0, Math.min(n - 1.001, (z + size / 2) * s));
  const c0 = Math.floor(c), r0 = Math.floor(r), f = c - c0, g = r - r0, k = r0 * n + c0;
  return (H[k] * (1 - f) + H[k + 1] * f) * (1 - g) + (H[k + n] * (1 - f) + H[k + n + 1] * f) * g;
}

// the point of the ground under the mouse; while drawing, of the ground as it was when the stroke began
const ray = new THREE.Raycaster(), box = new THREE.Box3(), spot = new THREE.Vector3(), xy = new THREE.Vector2();
function pick() {
  if (!K.mouse) return null;
  const H = K.stroke ? K.stroke.from : K.H, half = K.size / 2, b = $('skCanvas').getBoundingClientRect();
  ray.setFromCamera(xy.set((K.mouse.x - b.left) / b.width * 2 - 1, 1 - (K.mouse.y - b.top) / b.height * 2), K.camera);
  box.min.set(-half, -1, -half); box.max.set(half, range(H)[1] * EXAG + 1, half);
  const { origin: o, direction: d } = ray.ray;
  if (!box.containsPoint(o)) { if (!ray.ray.intersectBox(box, spot)) return null; } else spot.copy(o);
  const step = K.size / (K.n - 1) * 0.7;
  let a = spot.distanceTo(o), under = false;
  const above = (t) => o.y + d.y * t - heightAt(H, o.x + d.x * t, o.z + d.z * t) * EXAG;
  for (let i = 0; i < 1500 && !under; i++) {
    const x = o.x + d.x * a, z = o.z + d.z * a;
    if (i > 1 && (Math.abs(x) > half + step || Math.abs(z) > half + step)) return null;
    under = above(a) <= 0;
    if (!under) a += step;
  }
  if (!under) return null;
  let lo = a - step, hi = a;
  for (let i = 0; i < 10; i++) { const m = (lo + hi) / 2; if (above(m) > 0) lo = m; else hi = m; }
  return { x: o.x + d.x * hi, z: o.z + d.z * hi };
}

/* ------------------------------------------------------------ brushes */

const radius = () => TOOLS[K.tool].size * K.size;
// every grid point within the brush of the way from a to b: f(index, 0 at the middle .. 1 at the rim)
function each(a, b, f) {
  const { n, size } = K, s = (n - 1) / size, R = radius(), g = (v) => (v + size / 2) * s;
  const c0 = Math.max(0, Math.ceil(g(Math.min(a.x, b.x) - R))), c1 = Math.min(n - 1, Math.floor(g(Math.max(a.x, b.x) + R)));
  const r0 = Math.max(0, Math.ceil(g(Math.min(a.z, b.z) - R))), r1 = Math.min(n - 1, Math.floor(g(Math.max(a.z, b.z) + R)));
  const vx = b.x - a.x, vz = b.z - a.z, vv = vx * vx + vz * vz;
  for (let r = r0; r <= r1; r++) {
    for (let c = c0; c <= c1; c++) {
      const x = c / s - size / 2 - a.x, z = r / s - size / 2 - a.z, t = vv ? Math.max(0, Math.min(1, (x * vx + z * vz) / vv)) : 0;
      const d = Math.hypot(x - t * vx, z - t * vz) / R;
      if (d < 1) f(r * n + c, d);
    }
  }
}
const keep = (h) => Math.max(0, Math.min(K.opts.top, h));

function drawTo(p) {                                      // mountain, ravine: the whole stroke is one shape
  const st = K.stroke, sign = K.tool === 'mountain' ? 1 : -1, m = TOOLS[K.tool].amount * K.opts.top * sign;
  each(st.at, p, (k, d) => {
    const f = (1 - d) ** 1.35;
    if (f > st.cover[k]) { st.cover[k] = f; K.H[k] = keep(st.from[k] + m * f); }
  });
  st.at = p;
  K.dirty = true;
}
function press(p, dt) {                                   // raise, lower, smooth, flatten: as long as the button is held
  const { n, H } = K, s = TOOLS[K.tool].amount, lift = s * 0.25 * K.opts.top * dt * (K.tool === 'lower' ? -1 : 1);
  if (K.tool === 'raise' || K.tool === 'lower') {
    each(p, p, (k, d) => { H[k] = keep(H[k] + lift * smooth(1 - d)); });
  } else if (K.tool === 'flatten') {
    each(K.stroke.at, p, (k, d) => { H[k] += (K.stroke.level - H[k]) * Math.min(1, dt * 12 * s) * smooth(2 - 2 * d); });
    K.stroke.at = p;
  } else {
    const w = Math.max(1, Math.round(radius() / K.size * n / 7)), was = H.slice();
    const at = (r, c) => was[Math.max(0, Math.min(n - 1, r)) * n + Math.max(0, Math.min(n - 1, c))];
    each(p, p, (k, d) => {
      const r = Math.floor(k / n), c = k % n;
      H[k] += ((at(r - w, c) + at(r + w, c) + at(r, c - w) + at(r, c + w)) / 4 - H[k]) * Math.min(1, dt * 14 * s) * smooth(1 - d);
    });
  }
  K.dirty = true;
}

function remember(was) {
  K.undo.push(was);
  if (K.undo.length > UNDOS) K.undo.shift();
  K.redo = [];
  K.changed = true;
  buttons();
}
function swap(from, to) {
  if (!K || K.stroke || !from.length) return;
  to.push(K.H);
  K.H = from.pop();
  K.dirty = K.changed = true;
  buttons();
}
const undo = () => swap(K.undo, K.redo), redo = () => swap(K.redo, K.undo);
function buttons() { $('skUndo').disabled = !K.undo.length; $('skRedo').disabled = !K.redo.length; }

/* ------------------------------------------------------------ mouse and keys */

function down(e) {
  if (e.button !== 0 || K.tool === 'look' || K.stroke) return;
  K.mouse = { x: e.clientX, y: e.clientY };
  const p = pick();
  if (!p) return;
  K.stroke = { from: K.H.slice(), cover: new Float32Array(K.H.length), at: p, level: heightAt(K.H, p.x, p.z) };
  if (TOOLS[K.tool].metres) drawTo(p);
}
function move(e) {
  K.mouse = { x: e.clientX, y: e.clientY };
  if (!K.stroke || !TOOLS[K.tool].metres) return;
  const p = pick();
  if (p) drawTo(p);
}
function up() {
  if (!K || !K.stroke) return;
  const { from } = K.stroke;
  K.stroke = null;
  if (K.dirty || from.some((h, i) => h !== K.H[i])) remember(from);
}
function leave() { if (!K.stroke) K.mouse = null; }
function key(e) {
  if (e.target.tagName === 'SELECT') return;
  const k = e.key.toLowerCase();
  if (k === 'escape') close(false);
  else if (e.ctrlKey && k === 'z' && !e.shiftKey) undo();
  else if (e.ctrlKey && (k === 'y' || k === 'z')) redo();
  else if ((k === '[' || k === ']') && TOOLS[K.tool].size) {
    TOOLS[K.tool].size = Math.max(MIN_BRUSH, Math.min(MAX_BRUSH, TOOLS[K.tool].size * (k === ']' ? 1.15 : 1 / 1.15)));
    sliders();
  } else return;
  e.preventDefault();
}

// the brush slider is finer for small brushes
const toSlider = (v) => Math.sqrt((v - MIN_BRUSH) / (MAX_BRUSH - MIN_BRUSH));
function sliders() {
  const t = TOOLS[K.tool];
  $('skBrush').disabled = $('skAmount').disabled = !t.size;
  $('skAmountName').textContent = t.what || 'Strength';
  if (!t.size) { $('skBrushOut').textContent = $('skAmountOut').textContent = ''; return; }
  $('skBrush').value = toSlider(t.size);
  $('skBrushOut').textContent = metres(2 * t.size * K.size);
  $('skAmount').value = t.amount;
  $('skAmountOut').textContent = t.metres ? metres(t.amount * K.opts.top) : Math.round(t.amount * 100) + '%';
}
function setTool(id) {
  K.tool = id;
  document.querySelectorAll('[data-tool]').forEach((b) => { b.classList.toggle('on', b.dataset.tool === id); b.setAttribute('aria-pressed', String(b.dataset.tool === id)); });
  $('skTip').textContent = TOOLS[id].tip;
  $('skCanvas').style.cursor = id === 'look' ? 'grab' : '';
  K.controls.mouseButtons = { LEFT: id === 'look' ? THREE.MOUSE.ROTATE : -1, MIDDLE: THREE.MOUSE.PAN, RIGHT: THREE.MOUSE.ROTATE };
  sliders();
}

/* ------------------------------------------------------------ open, draw, close */

function resetView() {
  const s = K.size;
  K.controls.target.set(0, 0, 0);
  K.camera.position.set(-s * 0.5, s * 0.95, s * 1.15);
  K.controls.update();
}
function resize() {
  renderer.setSize(window.innerWidth, window.innerHeight);
  K.camera.aspect = window.innerWidth / window.innerHeight;
  K.camera.updateProjectionMatrix();
}
function loop(now) {
  K.raf = requestAnimationFrame(loop);
  const dt = Math.min(0.05, (now - K.last) / 1000 || 0), p = pick();
  K.last = now;
  if (K.stroke && p && !TOOLS[K.tool].metres) press(p, dt);
  if (K.dirty) refresh();
  K.controls.update();
  K.ring.visible = !!p && K.tool !== 'look';
  if (K.ring.visible) {
    const a = K.ring.geometry.attributes.position, half = K.size / 2, in_ = (v) => Math.max(-half, Math.min(half, v));
    for (let i = 0; i < 72; i++) {
      const x = in_(p.x + Math.cos(i / 36 * Math.PI) * radius()), z = in_(p.z + Math.sin(i / 36 * Math.PI) * radius());
      a.setXYZ(i, x, heightAt(K.H, x, z) * EXAG + K.size / 900, z);
    }
    a.needsUpdate = true;
  }
  const v = K.camera.position, t = K.controls.target;
  $('skCompass').style.transform = `rotate(${Math.atan2(v.x - t.x, v.z - t.z) * 180 / Math.PI}deg)`;
  renderer.render(K.scene, K.camera);
}

/* opts: { n, size_m, top (tallest mountain, m), units, styles, first: {sketch, vert_m}, shape(style) -> the same,
   done(sketch, vert_m, grow), onError(text), note(text) } */
export function open(opts) {
  if (K) return;
  try {
    if (!renderer) {
      renderer = new THREE.WebGLRenderer({ canvas: $('skCanvas'), antialias: true });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    }
  } catch (e) {
    return opts.onError('The 3D sketch could not be shown (' + (e && e.message || e) + '). The ready shapes still work.');
  }
  const s = opts.size_m;
  K = { opts, n: opts.n, size: s, H: toHeights(opts.first.sketch, opts.first.vert_m), undo: [], redo: [], tool: 'mountain', stroke: null,
    mouse: null, dirty: true, changed: false, uTop: { value: 1 }, last: 0, scene: new THREE.Scene(), camera: new THREE.PerspectiveCamera(42, 1, s / 2000, s * 8) };
  K.scene.background = new THREE.Color(0xb6cfe2);
  K.scene.add(new THREE.HemisphereLight(0xe3eef7, 0x6a5a4c, 1.5));
  const sun = new THREE.DirectionalLight(0xfff3e0, 3);
  sun.position.set(-1, 0.9, -0.45);
  K.scene.add(sun);
  build();
  K.controls = new OrbitControls(K.camera, $('skCanvas'));
  Object.assign(K.controls, { enableDamping: true, dampingFactor: 0.12, screenSpacePanning: false, maxPolarAngle: Math.PI * 0.48,
    minDistance: s * 0.05, maxDistance: s * 3, zoomSpeed: 1.2 });
  $('skTools').innerHTML = Object.entries(TOOLS).map(([k, t]) => `<button class="hud-btn" data-tool="${k}">${t.label}</button>`).join('');
  document.querySelectorAll('[data-tool]').forEach((b) => { b.onclick = () => setTool(b.dataset.tool); });
  $('skFrom').innerHTML = '<option value="">Choose...</option><option value="flat">Flat ground</option>'
    + opts.styles.map((x) => `<option value="${x.id}">${x.label}</option>`).join('');
  $('skSize').textContent = `${(s / 1000).toFixed(1)} km × ${(s / 1000).toFixed(1)} km`;
  $('sk').classList.remove('hidden');
  resize();
  resetView();
  setTool('mountain');
  buttons();
  const c = $('skCanvas');
  c.addEventListener('pointerdown', down); c.addEventListener('pointermove', move); c.addEventListener('pointerleave', leave);
  window.addEventListener('pointerup', up); window.addEventListener('blur', up);
  window.addEventListener('resize', resize); window.addEventListener('keydown', key);
  loop(performance.now());
}

export function close(grow) {
  if (!K) return;
  up();
  const [lo, hi] = range(K.H), { opts, changed, H } = K;
  if (grow && hi - lo < MIN_TOP) return opts.note(`The sketch is still too flat: raise a mountain of at least ${metres(MIN_TOP)} first.`);
  cancelAnimationFrame(K.raf);
  K.controls.dispose();
  const c = $('skCanvas');
  c.removeEventListener('pointerdown', down); c.removeEventListener('pointermove', move); c.removeEventListener('pointerleave', leave);
  window.removeEventListener('pointerup', up); window.removeEventListener('blur', up);
  window.removeEventListener('resize', resize); window.removeEventListener('keydown', key);
  [K.mesh, K.wall, K.ring].forEach((o) => { o.geometry.dispose(); o.material.dispose(); });
  $('sk').classList.add('hidden');
  K = null;
  if (hi - lo >= MIN_TOP && (grow || changed)) opts.done(toText(H), Math.round(hi - lo), grow);
}

async function shape(style) {
  const k = K, r = await k.opts.shape(style);
  return r && K === k && !K.stroke ? toHeights(r.sketch, r.vert_m) : null;        // closed or drawing meanwhile: dropped
}
function replace(H) { remember(K.H); K.H = H; K.dirty = true; }

$('skUndo').onclick = () => undo();
$('skRedo').onclick = () => redo();
$('skView').onclick = () => resetView();
$('skClose').onclick = () => close(false);
$('skDone').onclick = () => close(true);
$('skBrush').oninput = () => { TOOLS[K.tool].size = MIN_BRUSH + (MAX_BRUSH - MIN_BRUSH) * (+$('skBrush').value) ** 2; sliders(); };
$('skAmount').oninput = () => { TOOLS[K.tool].amount = Math.max(0.01, +$('skAmount').value); sliders(); };
$('skFrom').onchange = async () => {
  const v = $('skFrom').value;
  $('skFrom').value = '';
  $('skFrom').blur();
  const H = v === 'flat' ? new Float32Array(K.H.length) : v && await shape(v);
  if (H) replace(H);
};
$('skFill').onclick = async () => {
  const H = await shape('range');
  if (!H) return;
  const top = Math.max(range(K.H)[1], K.opts.top * 0.3) * 0.6 / range(H)[1];
  replace(K.H.map((h, i) => Math.max(h, H[i] * top)));
};

window.sketch3d = { open, close };
