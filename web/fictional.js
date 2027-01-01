'use strict';
/* Fictional mountains: the controls of step 1 for a made-up mountain. The values, their ranges and the regions come from
   skieo_creator/fictional.py (S.fan); what the player chose is S.made. app.js calls these functions. */

const FAN_NAMES = [
  ['Frostfang', 'Dragonspine', 'Stormcrown', 'Moonveil', 'Thunderhorn', 'Ravenspire', 'Silverthorn', 'Winterhold', 'Skyhammer',
    'Wolfcrest', 'Icewarden', 'Starfall', 'Grimstone', 'Whitewyrm', 'Eaglerest', 'Mistral'],
  ['Peak', 'Mountain', 'Ridge', 'Summit', 'Heights', 'Range'],
];
const fanOn = () => !!(S.made && S.made.on);
const fanStyle = () => S.fan.styles.find((s) => s.id === S.made.style);
const fanOwn = () => !!(S.made.own && S.made.sketch);              // the player's sketch, not a ready shape

// a value is what the player set, else the shape's own, the region's real one, or the general default
function fanValue(p) {
  if (p.id === 'slope' && fanOwn()) return S.made.set.slope ?? 0;       // a sketch is as steep as it was drawn
  return S.made.set[p.id] ?? fanStyle().defaults[p.id] ?? S.fan.regions[S.made.region][p.id] ?? p.value;
}
function fanArgs() {
  const m = S.made;
  return { region: m.region, style: m.style, face: m.face, seed: m.seed, ...m.set, sketch: fanOwn() ? m.sketch : null };
}
const fanKey = () => (fanOn() ? JSON.stringify(fanArgs()) : '');
const fanSeed = () => 1 + Math.floor(Math.random() * 999999);
function fanName() {
  const pick = (a) => a[Math.floor(Math.random() * a.length)];
  return pick(FAN_NAMES[0]) + ' ' + pick(FAN_NAMES[1]);
}

let fanTimer = null;
function fanChanged() {
  fanRender();
  areaChanged();
  clearTimeout(fanTimer);
  fanTimer = setTimeout(() => call('set_setting', 'made', S.made), 800);
}
function fanSwitch(on) {
  S.made.on = on;
  if (!S.touched.name) { S.suggestName = ''; $('name').value = ''; }
  fanChanged();
}

function fanInit(options, saved) {
  S.fan = options;
  S.made = { on: false, region: null, style: options.styles[0].id, face: 'any', seed: fanSeed(), set: {}, own: false, sketch: null };
  if (saved && typeof saved === 'object') Object.assign(S.made, saved);
  // settings of another version: a region, shape or value it no longer has
  if (!fanStyle()) S.made.style = options.styles[0].id;
  if (!options.faces.includes(S.made.face)) S.made.face = 'any';
  const ids = new Set(options.params.map((p) => p.id));
  S.made.set = Object.fromEntries(Object.entries(S.made.set || {}).filter(([k, v]) => ids.has(k) && isFinite(v)));
  if (!options.regions[S.made.region]) {                              // the one nearest to the square
    const far = (b) => map.distance(b.place, [S.sq.lat, S.sq.lon]);
    S.made.region = S.biomes.filter((b) => options.regions[b.id]).sort((a, b) => far(a) - far(b))[0].id;
  }
  const row = (p) => `<div id="fan_${p.id}_row" title="${esc(p.hint)}"><div class="row-label"><label for="fan_${p.id}">${esc(p.label)}</label>
    <span class="numval"><input class="num-in" id="fan_${p.id}_out" inputmode="decimal" autocomplete="off" spellcheck="false" aria-label="${esc(p.label)}"><span class="num-unit" id="fan_${p.id}_unit"></span></span></div>
    <input type="range" id="fan_${p.id}" min="${p.lo}" max="${p.hi}" step="${p.unit === 'm' ? 'any' : p.step}"></div>`;
  $('fan').innerHTML = `
    <label class="field">Region<select id="fanRegion">${S.biomes.filter((b) => options.regions[b.id])
    .map((b) => `<option value="${esc(b.id)}">${esc(b.label)}</option>`).join('')}</select></label>
    <div class="meta">Starts with the height and steepness of the region's real mountains, and gets its trees and snow.</div>
    <div class="pair"><label class="field">Shape<select id="fanStyle"></select></label>
    <label class="field">Facing<select id="fanFace">${options.faces
    .map((f) => `<option value="${f}">${f[0].toUpperCase() + f.slice(1)}${f === 'any' ? ' way' : ''}</option>`).join('')}</select></label></div>
    <div class="btn-row"><button class="gbtn slate" id="fanSketch">Sketch it in 3D</button></div>
    ${options.params.filter((p) => !p.more).map(row).join('')}
    <details><summary>More controls</summary>${options.params.filter((p) => p.more).map(row).join('')}</details>
    <div class="row-label"><label for="fanSeed">Variation</label><span><input class="num-in" id="fanSeed" inputmode="numeric" autocomplete="off" spellcheck="false" title="The same number and settings always make the same mountain">
      <button class="link" id="fanDice">new one</button> &middot; <button class="link" id="fanReset">reset the values</button></span></div>`;
  for (const p of options.params) {
    const key = 'fan_' + p.id, set = (v) => {
      const step = p.unit === 'm' ? 0.1 : p.step;                       // 3,000 ft typed stays 3,000 ft
      S.made.set[p.id] = Math.min(+$(key).max, Math.max(p.lo, Math.round(v / step) * step));
    };
    NUMS[key] = {
      box: key + '_out', unit: key + '_unit', zero: p.zero,
      show: () => {
        const v = Math.min(fanValue(p), +$(key).max);
        if (p.zero && !v) return [p.zero, ''];
        return p.unit === 'm' ? [Math.round(toUnits(v)).toLocaleString('en-US'), unitName()]
          : [String(Math.round(v)), { deg: '°', '%': '%' }[p.unit] || ''];
      },
      apply: (v) => { set(p.unit === 'm' ? fromUnits(v) : v); fanChanged(); },
    };
    bindNum(key);
    $(key).oninput = () => { set(+$(key).value); showNum(key); };
    $(key).onchange = fanChanged;
  }
  document.querySelectorAll('[data-made]').forEach((b) => { b.onclick = () => { if (fanOn() !== !!b.dataset.made) fanSwitch(!!b.dataset.made); }; });
  $('fanRegion').onchange = () => {
    S.made.region = $('fanRegion').value;
    const [lat, lon] = S.biomes.find((b) => b.id === S.made.region).place;
    moveSquare(lat, lon);                                             // its sunlight and default treeline
    fitSquare();
    fanChanged();
  };
  $('fanStyle').onchange = () => {
    S.made.own = $('fanStyle').value === 'own';
    if (!S.made.own) S.made.style = $('fanStyle').value;
    fanChanged();
  };
  $('fanFace').onchange = () => { S.made.face = $('fanFace').value; fanChanged(); };
  $('fanSeed').onchange = () => { S.made.seed = Math.max(1, Math.round(parseNum($('fanSeed').value)) || fanSeed()) % 2 ** 31; fanChanged(); };
  $('fanDice').onclick = () => { S.made.seed = fanSeed(); fanChanged(); $('loadBtn').click(); };
  $('fanReset').onclick = () => { S.made.set = {}; fanChanged(); };
  $('fanSketch').onclick = fanSketch;
  fanRender();
}

function fanRender() {
  if (!S.fan) return;
  const own = fanOwn();
  document.body.classList.toggle('fan-on', fanOn());
  document.querySelectorAll('[data-made]').forEach((b) => b.setAttribute('aria-pressed', String(fanOn() === !!b.dataset.made)));
  $('loadBtn').querySelector('.lbl').textContent = fanOn() ? 'Grow the Mountain' : 'Load Terrain';
  $('fanRegion').value = S.made.region;
  $('fanStyle').innerHTML = (S.made.sketch ? '<option value="own">My sketch</option>' : '')
    + S.fan.styles.map((s) => `<option value="${s.id}">${esc(s.label)}</option>`).join('');
  $('fanStyle').value = own ? 'own' : S.made.style;
  $('fanFace').value = S.made.face;
  $('fanFace').disabled = own;
  if (document.activeElement !== $('fanSeed')) $('fanSeed').value = S.made.seed;
  $('fanSketch').textContent = own ? 'Change the sketch in 3D' : 'Sketch it in 3D';
  $('fan_vert_m').max = fanTop();
  for (const p of S.fan.params) {
    const key = 'fan_' + p.id, off = own && !!p.shape;                 // a sketch already has its peaks and valley
    $(key).value = fanValue(p);
    $(key).disabled = $(key + '_out').disabled = off;
    $(key + '_row').classList.toggle('off', off);
    showNum(key);
  }
}
// the highest mountain the map's size has room for
function fanTop() {
  const v = S.fan.params.find((p) => p.id === 'vert_m');
  return Math.floor(Math.min(v.hi, S.fan.steepest * S.sq.km * 1000) / v.step) * v.step;
}

async function fanSketch() {
  const shape = async (style) => {
    const r = await call('sketch', { ...fanArgs(), style }, S.sq.km);
    if (!r.ok) { errorBox(r.error); return null; }
    return r;
  };
  const vert = Math.min(fanValue(S.fan.params.find((p) => p.id === 'vert_m')), fanTop());
  const first = fanOwn() ? { sketch: S.made.sketch, vert_m: vert } : await shape(S.made.style);
  if (!first) return;
  window.sketch3d.open({
    n: S.fan.n, size_m: S.sq.km * 1000, top: fanTop(), units: S.units, styles: S.fan.styles, first, shape,
    onError: errorBox, note: (text) => toast(text, true),
    // the sketch's own height becomes the vertical drop
    done: (sketch, vert_m, grow) => {
      Object.assign(S.made, { own: true, sketch });
      S.made.set.vert_m = vert_m;
      fanChanged();
      if (grow) { S.show3d = true; $('loadBtn').click(); }
    },
  });
}

// "Show" on a made-up map of My Maps: back to the settings it was grown from
async function fanShow(slug) {
  const r = await call('made_of', slug);
  if (!r.ok) { errorBox(r.error); return false; }
  const { region, style, face = 'any', seed = 1, sketch, ...set } = r.made;
  Object.assign(S.made, { on: true, region, style, face, seed, set, own: !!sketch, sketch: sketch || S.made.sketch });
  fanChanged();
  showTab('create');
  return true;
}
