/* Formkurve · Avatar-Labor
   Testseite, nicht Teil der App. Gezeigt werden Nicos mit Google Gemini erstellte Avatar-Bilder (./assets).
   Die Muskelgruppen liegen als Masken daneben (werkzeug/masken.py). Ein WebGL2-Shader rechnet daraus
   Leuchten je Übung, Auswahl beim Antippen, Muskel- und Fettregler (leichte Bildverformung und Definition). */

/* ---------- Muskelgruppen wie in der App (GROUPS in src/app/02_library.js), Reihenfolge = Maskenkanäle ---------- */
const GROUPS = ['Brust', 'Rücken', 'Schultern', 'Bizeps', 'Trizeps', 'Beine', 'Po & Beinbeuger', 'Waden', 'Rumpf'];
const gLabel = g => (g === 'Rumpf' ? 'Bauch' : g);
const EXERCISES = {
  bench: { name: 'Bankdrücken', w: { Brust: 1, Trizeps: 0.55, Schultern: 0.5 } },
  squat: { name: 'Kniebeugen', w: { Beine: 1, 'Po & Beinbeuger': 0.65, Rumpf: 0.3, 'Rücken': 0.25, Waden: 0.2 } },
  pullup: { name: 'Klimmzüge', w: { 'Rücken': 1, Bizeps: 0.6, Schultern: 0.3, Rumpf: 0.2 } },
};
const DEF = { muscle: 60, fat: 22, group: 50 };
const ASSET_V = '4';
const DW = 250, DH = 140;            // Raster der Verformung
const BG = [5 / 255, 7 / 255, 6 / 255];

/* Ansichten. w/h: Bildgröße, focus: Ausschnitt [x0, y0, x1, y1] in Bildpixeln */
const VIEWS = {
  stand: {
    base: 'front.jpg', blur: 'front_blur.jpg', masks: 'front', w: 2000, h: 1116,
    focus: [715, 35, 1295, 1105],
  },
  q34: {
    base: 'q34.webp', blur: 'q34_blur.jpg', masks: 'q34', w: 1344, h: 756,
    focus: [500, 20, 850, 745],
  },
  side: {
    base: 'side.webp', blur: 'side_blur.jpg', masks: 'side', w: 1344, h: 756,
    focus: [520, 20, 860, 745],
  },
  back: {
    base: 'back.webp', blur: 'back_blur.jpg', masks: 'back', w: 1344, h: 756,
    focus: [500, 20, 845, 745],
  },
  bench: {
    base: 'bench_off.jpg', orig: 'bench.jpg', blur: 'bench_blur.jpg', masks: 'bench', w: 2000, h: 1116,
    focus: [350, 300, 1365, 1065],
  },
};

const state = { muscle: DEF.muscle, fat: DEF.fat, groups: Object.fromEntries(GROUPS.map(g => [g, DEF.group])), ex: '', sel: null, view: 'stand' };
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
let dirty = true, glowK = 0, selK = 0, last = performance.now(), dpr = 1;

/* ---------- WebGL2 ---------- */
const canvas = document.getElementById('c');
const loadTxt = document.getElementById('loadTxt');
const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, premultipliedAlpha: false, powerPreference: 'high-performance' });
if (!gl) throw new Error('Dieser Browser kann WebGL2 nicht anzeigen.');

const VS = `#version 300 es
void main(){ vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2)); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`;
const FS = `#version 300 es
precision highp float;
uniform sampler2D uBase, uBlur, uOrig, uM0, uM1, uM2, uM3, uDisp;
uniform vec2 uRes, uOff, uImg;
uniform float uScale, uGain, uOrigK, uSelK, uHalo, uFade;
uniform vec3 uGlowA, uGlowB, uGlowC, uSelA, uSelB, uSelC, uGainA, uGainB, uGainC, uBg;
out vec4 o;
// Leuchtfarbe nach dem Vorbild des Gemini-Bankdrückbilds: Rot hochziehen (weich begrenzt), Grün/Blau leicht senken
vec3 glowCol(vec3 c) {
  float r = 1.0 - pow(1.0 - clamp(c.r * 1.12 + 0.03, 0.0, 1.0), 1.5);
  return vec3(r, c.g * 0.74, c.b * 0.72);
}
vec3 soft(sampler2D t, vec2 q) { return 0.5 * (textureLod(t, q, 3.5).rgb + textureLod(t, q, 5.0).rgb); }
void main() {
  vec2 px = vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y);
  vec2 ip = (px - uOff) / uScale;
  vec2 uv = ip / uImg;
  vec2 q = uv - texture(uDisp, uv).xy;
  vec3 base = texture(uBase, q).rgb, bl = texture(uBlur, q).rgb;
  vec3 a = texture(uM0, q).rgb, b = texture(uM1, q).rgb, c = texture(uM2, q).rgb;
  vec2 sk = texture(uM3, q).rg;
  float skin = sk.r;
  // Muskeldefinition: Feinzeichnung gegenüber der unscharfen Fassung verstärken oder glätten
  float gain = uGain + dot(a, uGainA) + dot(b, uGainB) + dot(c, uGainC);
  vec3 col = bl + (base - bl) * mix(1.0, gain, skin);
  col += (texture(uOrig, q).rgb - base) * uOrigK;           // Original-Leuchten aus dem Gemini-Bild
  float gw = clamp(dot(a, uGlowA) + dot(b, uGlowB) + dot(c, uGlowC), 0.0, 1.0) * skin;
  col = mix(col, glowCol(col), gw);
  vec3 ha = soft(uM0, q), hb = soft(uM1, q), hc = soft(uM2, q);
  float halo = clamp(dot(ha, uGlowA) + dot(hb, uGlowB) + dot(hc, uGlowC), 0.0, 1.0);
  col += vec3(0.62, 0.07, 0.04) * halo * uHalo * (1.0 - 0.85 * skin) * (1.0 - 0.75 * sk.g * (1.0 - skin));   // Schein vor allem neben dem Körper, auf den Shorts nur ein Hauch
  // Auswahl: Muskel hervorheben, Rest abdunkeln, türkise Kante
  float s = dot(a, uSelA) + dot(b, uSelB) + dot(c, uSelC);
  col *= 1.0 - 0.4 * uSelK * (1.0 - smoothstep(0.15, 0.6, s));
  col = mix(col, col * 1.1 + vec3(0.0, 0.025, 0.025), smoothstep(0.3, 0.8, s) * uSelK);
  float so = dot(textureLod(uM0, q, 1.0).rgb, uSelA) + dot(textureLod(uM1, q, 1.0).rgb, uSelB) + dot(textureLod(uM2, q, 1.0).rgb, uSelC);
  float edge = 1.0 - smoothstep(0.0, 1.6 * max(fwidth(so), 1e-4), abs(so - 0.5));   // feine Linie, unabhängig vom Zoom
  col += vec3(0.22, 0.88, 0.82) * edge * uSelK * 0.75;
  vec2 e = min(ip, uImg - ip);
  o = vec4(mix(uBg, col, smoothstep(0.0, uFade, min(e.x, e.y))), 1.0);
}`;
function compile(type, src) {
  const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
  return s;
}
const prog = gl.createProgram();
gl.attachShader(prog, compile(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, FS));
gl.linkProgram(prog);
if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
gl.useProgram(prog);
const U = {};
for (let i = 0, n = gl.getProgramParameter(prog, gl.ACTIVE_UNIFORMS); i < n; i++) {
  const name = gl.getActiveUniform(prog, i).name; U[name] = gl.getUniformLocation(prog, name);
}
['uBase', 'uBlur', 'uOrig', 'uM0', 'uM1', 'uM2', 'uM3', 'uDisp'].forEach((n, i) => gl.uniform1i(U[n], i));
gl.bindVertexArray(gl.createVertexArray());

function loadImg(name) {
  return new Promise((res, rej) => {
    const im = new Image(); im.decoding = 'async';
    im.onload = () => res(im); im.onerror = () => rej(new Error('Bild fehlt: ' + name));
    im.src = './assets/' + name + '?v=' + ASSET_V;
  });
}
function texFrom(img, raw) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, raw ? gl.NONE : gl.BROWSER_DEFAULT_WEBGL);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, img);
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  return t;
}
function pixelsOf(img) {      // Maske für das Antippen auf der CPU
  const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(img, 0, 0);
  return { w: c.width, h: c.height, d: x.getImageData(0, 0, c.width, c.height).data };
}
async function loadView(key) {
  const v = VIEWS[key];
  const names = [v.base, v.blur, v.orig || v.base, ...[0, 1, 2, 3].map(i => `${v.masks}_m${i}.png`), `${v.masks}_wm.png`];
  const imgs = await Promise.all(names.map(loadImg));
  v.tex = imgs.slice(0, 7).map((im, i) => texFrom(im, i >= 3));
  v.cpu = imgs.slice(3, 6).map(pixelsOf);
  v.wm = pixelsOf(imgs[7]);
  v.disp = new Float32Array(DW * DH * 2);
  v.dispTex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, v.dispTex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RG16F, DW, DH, 0, gl.RG, gl.FLOAT, v.disp);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  prepFields(v);
  v.ready = true;
  updateWarp(key);
  return v;
}

/* ---------- Körper: Verformung und Definition aus den Reglern ----------
   Jede Muskelgruppe wird aus ihrer eigenen Maske aufgebläht oder geschrumpft: Das Bild wird entlang des Gefälles der
   weichgezeichneten Maske verschoben, der Umriss wandert nach außen bzw. innen. Körperfett bläht vor allem den Bauch. */
const FAT_W = { Rumpf: 1, 'Po & Beinbeuger': 0.7, 'Rücken': 0.5, Brust: 0.35, Beine: 0.35, Bizeps: 0.25, Trizeps: 0.3, Schultern: 0.1, Waden: 0.1 };
function blurGrid(a, s) {          // Gauß-Weichzeichner auf dem Verformungsraster (s in Rasterzellen)
  const r = Math.max(1, Math.ceil(2.5 * s)), k = [];
  let sum = 0; for (let i = -r; i <= r; i++) { const v = Math.exp(-i * i / (2 * s * s)); k.push(v); sum += v; }
  const t = new Float32Array(DW * DH), o = new Float32Array(DW * DH);
  for (let j = 0; j < DH; j++) for (let i = 0; i < DW; i++) {
    let acc = 0; for (let q = -r; q <= r; q++) acc += a[j * DW + clamp(i + q, 0, DW - 1)] * k[q + r];
    t[j * DW + i] = acc / sum;
  }
  for (let j = 0; j < DH; j++) for (let i = 0; i < DW; i++) {
    let acc = 0; for (let q = -r; q <= r; q++) acc += t[clamp(j + q, 0, DH - 1) * DW + i] * k[q + r];
    o[j * DW + i] = acc / sum;
  }
  return o;
}
function gradField(B) {            // Gefälle, auf 1 normiert (zeigt ins Innere der Gruppe)
  const f = new Float32Array(DW * DH * 2); let mx = 1e-6;
  for (let j = 0; j < DH; j++) for (let i = 0; i < DW; i++) {
    const gx = (B[j * DW + Math.min(i + 1, DW - 1)] - B[j * DW + Math.max(i - 1, 0)]) / 2;
    const gy = (B[Math.min(j + 1, DH - 1) * DW + i] - B[Math.max(j - 1, 0) * DW + i]) / 2;
    f[(j * DW + i) * 2] = gx; f[(j * DW + i) * 2 + 1] = gy; mx = Math.max(mx, Math.hypot(gx, gy));
  }
  for (let n = 0; n < f.length; n++) f[n] /= mx;
  return f;
}
function prepFields(v) {
  // Verformungsmasken: Raster DW x DH, drei Kacheln nebeneinander mit je drei Gruppen (werkzeug/masken.py)
  const cs = v.w / DW, { w, d: px } = v.wm;          // cs: Bildpixel je Rasterzelle
  const G = GROUPS.map((_, g) => {
    const a = new Float32Array(DW * DH), t = Math.floor(g / 3), c = g % 3;
    for (let j = 0; j < DH; j++) for (let i = 0; i < DW; i++) a[j * DW + i] = px[(j * w + t * DW + i) * 4 + c] / 255;
    return a;
  });
  // Dicke je Gruppe = Fläche / Umfang (beim Kreis der halbe Radius, beim Streifen die halbe Breite), in Rasterzellen
  const thick = G.map(a => {
    let area = 0, per = 0;
    for (let j = 1; j < DH - 1; j++) for (let i = 1; i < DW - 1; i++) {
      const n = j * DW + i; area += a[n];
      per += Math.hypot((a[n + 1] - a[n - 1]) / 2, (a[n + DW] - a[n - DW]) / 2);
    }
    return area > 2 ? area / Math.max(per, 1) : 0;
  });
  v.fields = G.map((a, g) => thick[g] ? { f: gradField(blurGrid(a, clamp(thick[g], 0.8, 6))), t: thick[g] * cs } : null);
  const F = new Float32Array(DW * DH);
  GROUPS.forEach((g, gi) => { const wt = FAT_W[g] || 0; if (wt) for (let n = 0; n < F.length; n++) F[n] += wt * G[gi][n]; });
  const tr = thick[8] || 4;
  v.fatField = { f: gradField(blurGrid(F, clamp(1.6 * tr, 2, 10))), t: tr * cs };
}
const muscleSize = () => state.muscle >= DEF.muscle ? (state.muscle - DEF.muscle) / (100 - DEF.muscle) : (state.muscle - DEF.muscle) / DEF.muscle;
function groupSize(gi) { return clamp(0.6 * muscleSize() + 0.6 * (state.groups[GROUPS[gi]] - DEF.group) / 50, -1, 1); }
function fatAmount() { return state.fat >= DEF.fat ? (state.fat - DEF.fat) / (100 - DEF.fat) : (state.fat - DEF.fat) / DEF.fat * 0.6; }
const WARP = { muscle: 0.85, fat: 1.1 };   // Stärke: Verschiebung am Rand in Vielfachen der Dicke
const GROW = [1, 0.8, 1, 1, 1, 1, 0.9, 1, 0.35];   // je Gruppe; der Bauch wird mit mehr Muskeln kaum breiter
function updateWarp(key) {
  const v = VIEWS[key]; if (!v.ready) return;
  const d = v.disp; d.fill(0);
  const add = (fl, amp) => {
    if (!fl || Math.abs(amp) < 0.05) return;
    const f = fl.f; for (let n = 0; n < f.length; n += 2) { d[n] -= amp * f[n] / v.w; d[n + 1] -= amp * f[n + 1] / v.h; }
  };
  v.fields.forEach((fl, gi) => fl && add(fl, groupSize(gi) * WARP.muscle * GROW[gi] * fl.t));
  add(v.fatField, fatAmount() * WARP.fat * v.fatField.t);
  gl.bindTexture(gl.TEXTURE_2D, v.dispTex);
  gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, DW, DH, gl.RG, gl.FLOAT, d);
  dirty = true;
}
function relDef(m, f) { return clamp(1.25 - 1.6 * f, 0.05, 1.15) * (0.75 + 0.3 * m); }
function gains() {
  const rel = relDef(state.muscle / 100, state.fat / 100) / relDef(DEF.muscle / 100, DEF.fat / 100);
  const per = GROUPS.map(g => (state.groups[g] - DEF.group) / 100 * 0.25);
  per[8] -= Math.max(0, fatAmount()) * 0.35;       // Bauch verliert mit Körperfett zuerst die Zeichnung
  return { base: clamp(0.35 + 0.65 * rel, 0.3, 1.4), per };
}
function applyBody() { for (const k in VIEWS) updateWarp(k); dirty = true; }

/* ---------- Kamera: Bildausschnitt, Zoom, Verschieben ---------- */
const panel = document.getElementById('panel'), grip = document.getElementById('grip');
const phone = () => innerWidth < 900;
const safeProbe = document.createElement('div');
safeProbe.style.cssText = 'position:fixed;left:0;bottom:0;width:1px;height:env(safe-area-inset-bottom,0px);pointer-events:none;visibility:hidden';
document.body.appendChild(safeProbe);
const head = document.querySelector('.top');
function area() {
  const top = head.getBoundingClientRect().bottom + 10;
  let right = innerWidth, bottom = innerHeight - 10;
  if (phone()) bottom = innerHeight - (parseFloat(panel.style.getPropertyValue('--peek')) || 34) - safeProbe.offsetHeight - 8;
  else if (!panel.classList.contains('closed')) right = innerWidth - 416;
  return { x0: 10, y0: top, x1: right - 10, y1: Math.max(top + 100, bottom) };
}
const cam = { cx: 0, cy: 0, z: 1, tcx: 0, tcy: 0, tz: 1 };
function fitScale(A, F) { return Math.min((A.x1 - A.x0) / (F[2] - F[0]), (A.y1 - A.y0) / (F[3] - F[1])); }
function clampCam(c, A) {
  const F = VIEWS[state.view].focus, s = fitScale(A, F) * c.z;
  const hw = (A.x1 - A.x0) / 2 / s, hh = (A.y1 - A.y0) / 2 / s;
  const mx = (F[0] + F[2]) / 2, my = (F[1] + F[3]) / 2;
  c.cx = F[2] - F[0] > 2 * hw ? clamp(c.cx, F[0] + hw, F[2] - hw) : mx;
  c.cy = F[3] - F[1] > 2 * hh ? clamp(c.cy, F[1] + hh, F[3] - hh) : my;
}
function resetCam(instant) {
  const F = VIEWS[state.view].focus;
  cam.tcx = (F[0] + F[2]) / 2; cam.tcy = (F[1] + F[3]) / 2; cam.tz = 1;
  if (instant) { cam.cx = cam.tcx; cam.cy = cam.tcy; cam.z = 1; }
  dirty = true;
}
function screenMap(c = cam) {     // Bildpixel -> CSS-Pixel
  const A = area(), F = VIEWS[state.view].focus, s = fitScale(A, F) * c.z;
  return { s, ax: (A.x0 + A.x1) / 2, ay: (A.y0 + A.y1) / 2, cx: c.cx, cy: c.cy, A };
}
const toImage = (x, y, m = screenMap()) => [(x - m.ax) / m.s + m.cx, (y - m.ay) / m.s + m.cy];
function zoomAt(x, y, factor) {
  const m = screenMap({ cx: cam.tcx, cy: cam.tcy, z: cam.tz });
  const [ix, iy] = toImage(x, y, m);
  const t = { cx: 0, cy: 0, z: clamp(cam.tz * factor, 1, 5) };
  const s = m.s / cam.tz * t.z;
  t.cx = ix - (x - m.ax) / s; t.cy = iy - (y - m.ay) / s;
  clampCam(t, m.A);
  cam.tcx = t.cx; cam.tcy = t.cy; cam.tz = t.z; cam.cx = t.cx; cam.cy = t.cy; cam.z = t.z; dirty = true;
}
function panBy(dx, dy) {
  const m = screenMap({ cx: cam.tcx, cy: cam.tcy, z: cam.tz });
  const t = { cx: cam.tcx - dx / m.s, cy: cam.tcy - dy / m.s, z: cam.tz };
  clampCam(t, m.A);
  cam.tcx = cam.cx = t.cx; cam.tcy = cam.cy = t.cy; dirty = true;
}

/* ---------- Antippen, Ziehen, Zoomen ---------- */
const pts = new Map();
let gesture = null, lastTap = 0;
const TURN = ['stand', 'q34', 'side', 'back'];   // Drehreihenfolge beim Wischen
canvas.addEventListener('pointerdown', e => {
  canvas.setPointerCapture(e.pointerId);
  pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (pts.size === 1) gesture = { x: e.clientX, y: e.clientY, t: performance.now(), moved: false };
  else if (gesture) gesture.moved = true;
});
canvas.addEventListener('pointermove', e => {
  const p = pts.get(e.pointerId); if (!p) return;
  if (pts.size === 2) {
    const [a, b] = [...pts.values()];
    const d0 = Math.hypot(a.x - b.x, a.y - b.y), m0 = [(a.x + b.x) / 2, (a.y + b.y) / 2];
    p.x = e.clientX; p.y = e.clientY;
    const d1 = Math.hypot(a.x - b.x, a.y - b.y), m1 = [(a.x + b.x) / 2, (a.y + b.y) / 2];
    panBy(m1[0] - m0[0], m1[1] - m0[1]);
    if (d0 > 0) zoomAt(m1[0], m1[1], d1 / d0);
    return;
  }
  const dx = e.clientX - p.x, dy = e.clientY - p.y;
  p.x = e.clientX; p.y = e.clientY;
  if (gesture && !gesture.moved && Math.hypot(e.clientX - gesture.x, e.clientY - gesture.y) > 8) gesture.moved = true;
  if (gesture && gesture.moved) panBy(dx, dy);
});
function up(e) {
  if (!pts.delete(e.pointerId)) return;
  if (pts.size || !gesture) return;
  const g = gesture; gesture = null;
  if (e.type === 'pointercancel') return;
  // Wischen nach links/rechts (nicht gezoomt): Avatar weiterdrehen, vorne -> schräg -> Seite -> hinten
  const sx = e.clientX - g.x, sy = e.clientY - g.y, ti = TURN.indexOf(state.view);
  if (g.moved && ti >= 0 && cam.tz < 1.05 && Math.abs(sx) > 60 && Math.abs(sx) > 1.6 * Math.abs(sy) && performance.now() - g.t < 900) {
    setView(TURN[(ti + (sx < 0 ? 1 : TURN.length - 1)) % TURN.length]); return;
  }
  if (g.moved || performance.now() - g.t > 500) return;
  const now = performance.now();
  if (now - lastTap < 320) { resetCam(false); lastTap = 0; return; }   // Doppeltippen: Ausschnitt zurücksetzen
  lastTap = now;
  select(groupAt(e.clientX, e.clientY));
}
canvas.addEventListener('pointerup', up);
canvas.addEventListener('pointercancel', up);
canvas.addEventListener('wheel', e => { e.preventDefault(); zoomAt(e.clientX, e.clientY, Math.exp(-e.deltaY * 0.0015)); }, { passive: false });

function groupAt(x, y) {
  const v = VIEWS[state.view]; if (!v.ready) return null;
  let [ix, iy] = toImage(x, y);
  const IW = v.w, IH = v.h;
  if (ix < 0 || iy < 0 || ix >= IW || iy >= IH) return null;
  const i = clamp(Math.floor(ix / IW * DW), 0, DW - 1), j = clamp(Math.floor(iy / IH * DH), 0, DH - 1);
  ix -= v.disp[(j * DW + i) * 2] * IW; iy -= v.disp[(j * DW + i) * 2 + 1] * IH;
  const { w, h } = v.cpu[0];
  const mx = clamp(Math.round(ix / IW * w), 0, w - 1), my = clamp(Math.round(iy / IH * h), 0, h - 1), o = (my * w + mx) * 4;
  const vals = [];
  for (const c of v.cpu) vals.push(c.d[o] / 255, c.d[o + 1] / 255, c.d[o + 2] / 255);
  const best = vals.indexOf(Math.max(...vals));
  return vals[best] > 0.45 ? GROUPS[best] : null;
}
const tip = document.getElementById('tip');
function select(g) {
  state.sel = g; dirty = true;
  document.querySelectorAll('.sl[data-g]').forEach(el => el.classList.toggle('sel', el.dataset.g === g));
  if (!g) { tip.hidden = true; return; }
  tip.hidden = false;
  document.getElementById('tipName').textContent = gLabel(g);
  document.getElementById('tipVal').textContent = state.groups[g] + ' %';
}

/* ---------- Bedienung ---------- */
function setEx(ex) {
  state.ex = ex; dirty = true;
  document.querySelectorAll('[data-ex]').forEach(b => b.classList.toggle('on', b.dataset.ex === ex));
}
document.querySelectorAll('[data-ex]').forEach(b => b.addEventListener('click', () => setEx(b.dataset.ex)));
let switching = false;
function setView(key) {
  document.querySelectorAll('[data-view]').forEach(x => x.classList.toggle('on', x.dataset.view === key));
  if (key === state.view || switching) return;
  switching = true;
  canvas.classList.add('fade');
  setTimeout(async () => {
    try {
      if (!VIEWS[key].ready) await (VIEWS[key].loading || (VIEWS[key].loading = loadView(key)));
      if (!VIEWS[key].ready) { VIEWS[key].loading = null; throw new Error('Ansicht ' + key + ' nicht geladen'); }
    }
    catch (e) { console.error(e); switching = false; canvas.classList.remove('fade'); return; }
    state.view = key; select(state.sel); resetCam(true); dirty = true;
    switching = false; requestAnimationFrame(() => canvas.classList.remove('fade'));
  }, 180);
}
document.querySelectorAll('[data-view]').forEach(b => b.addEventListener('click', () => setView(b.dataset.view)));
// Auf dem Handy startet das Bedienfeld eingeklappt: sichtbar bleiben Ansicht und Übungen
function layoutPanel() {
  const chips = panel.querySelector('.chips');
  panel.style.setProperty('--peek', (chips.offsetTop + chips.offsetHeight + 14) + 'px');
  dirty = true;
}
function setPanel(open) {
  panel.classList.toggle('closed', !open); grip.setAttribute('aria-expanded', String(open)); dirty = true;
}
grip.addEventListener('click', () => setPanel(panel.classList.contains('closed')));
layoutPanel(); setPanel(!phone());
function bindSlider(input, out, get, set) {
  const upd = () => { input.value = get(); out.textContent = get(); input.style.setProperty('--p', get() + '%'); };
  input.addEventListener('input', () => { set(+input.value); upd(); applyBody(); if (state.sel) select(state.sel); });
  upd(); return upd;
}
const updaters = [];
updaters.push(bindSlider(document.getElementById('sMuscle'), document.getElementById('vMuscle'), () => state.muscle, v => { state.muscle = v; }));
updaters.push(bindSlider(document.getElementById('sFat'), document.getElementById('vFat'), () => state.fat, v => { state.fat = v; }));
const gwrap = document.getElementById('groups');
for (const g of GROUPS) {
  const l = document.createElement('label'); l.className = 'sl'; l.dataset.g = g;
  l.innerHTML = `<span>${gLabel(g)}</span><input type="range" min="0" max="100"><b></b>`;
  gwrap.appendChild(l);
  updaters.push(bindSlider(l.querySelector('input'), l.querySelector('b'), () => state.groups[g], v => { state.groups[g] = v; }));
}
document.getElementById('reset').addEventListener('click', () => {
  state.muscle = DEF.muscle; state.fat = DEF.fat; for (const g of GROUPS) state.groups[g] = DEF.group;
  updaters.forEach(u => u()); applyBody(); setEx(''); select(null); resetCam(false);
});

/* ---------- Zeichnen ---------- */
const selVec = [0, 0, 0, 0, 0, 0, 0, 0, 0];
function resize() {
  dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = Math.round(innerWidth * dpr); canvas.height = Math.round(innerHeight * dpr);
  layoutPanel(); dirty = true;
}
addEventListener('resize', resize);
const v3 = (arr, i) => [arr[i], arr[i + 1], arr[i + 2]];
function frame(now) {
  const dt = Math.min(0.05, (now - last) / 1000); last = now;
  const v = VIEWS[state.view];
  const ex = EXERCISES[state.ex];
  const gT = ex ? 1 : 0, sT = state.sel ? 1 : 0;
  let anim = Math.abs(gT - glowK) > 0.002 || Math.abs(sT - selK) > 0.002 || glowK > 0.002;
  glowK += (gT - glowK) * Math.min(1, dt * 5);
  selK += (sT - selK) * Math.min(1, dt * 8);
  const k = Math.min(1, dt * 10);
  if (Math.abs(cam.tcx - cam.cx) + Math.abs(cam.tcy - cam.cy) > 0.05 || Math.abs(cam.tz - cam.z) > 1e-4) {
    cam.cx += (cam.tcx - cam.cx) * k; cam.cy += (cam.tcy - cam.cy) * k; cam.z += (cam.tz - cam.z) * k; anim = true;
  }
  if (v.ready && (dirty || anim)) {
    dirty = false;
    const m = screenMap();
    gl.viewport(0, 0, canvas.width, canvas.height);
    v.tex.forEach((t, i) => { gl.activeTexture(gl.TEXTURE0 + [0, 1, 2, 3, 4, 5, 6][i]); gl.bindTexture(gl.TEXTURE_2D, t); });
    gl.activeTexture(gl.TEXTURE7); gl.bindTexture(gl.TEXTURE_2D, v.dispTex);
    gl.uniform2f(U.uRes, canvas.width, canvas.height);
    gl.uniform2f(U.uImg, v.w, v.h);
    gl.uniform1f(U.uFade, 0.063 * v.h);
    gl.uniform1f(U.uScale, m.s * dpr);
    gl.uniform2f(U.uOff, (m.ax - m.cx * m.s) * dpr, (m.ay - m.cy * m.s) * dpr);
    const gn = gains();
    gl.uniform1f(U.uGain, gn.base);
    gl.uniform3f(U.uGainA, ...v3(gn.per, 0)); gl.uniform3f(U.uGainB, ...v3(gn.per, 3)); gl.uniform3f(U.uGainC, ...v3(gn.per, 6));
    // Leuchten: pulsiert leicht. Beim Bankdrücken in der Bank-Ansicht zeigt das Original-Bild von Gemini das Leuchten.
    const pulse = 0.82 + 0.18 * Math.sin(now / 1000 * 2.6);
    const gw = GROUPS.map(g => (ex && ex.w[g] || 0) * glowK * pulse);
    let origK = 0;
    if (v.orig && state.ex === 'bench') { origK = glowK * (0.86 + 0.14 * Math.sin(now / 1000 * 2.6)); for (const g of ['Brust', 'Trizeps', 'Schultern']) gw[GROUPS.indexOf(g)] = 0; }
    gl.uniform3f(U.uGlowA, ...v3(gw, 0)); gl.uniform3f(U.uGlowB, ...v3(gw, 3)); gl.uniform3f(U.uGlowC, ...v3(gw, 6));
    gl.uniform1f(U.uOrigK, origK);
    gl.uniform1f(U.uHalo, 0.75);
    selVec.fill(0); if (state.sel) selVec[GROUPS.indexOf(state.sel)] = 1;
    gl.uniform3f(U.uSelA, ...v3(selVec, 0)); gl.uniform3f(U.uSelB, ...v3(selVec, 3)); gl.uniform3f(U.uSelC, ...v3(selVec, 6));
    gl.uniform1f(U.uSelK, selK);
    gl.uniform3f(U.uBg, ...BG);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  requestAnimationFrame(frame);
}

/* ---------- Start ---------- */
resize(); resetCam(true);
(VIEWS.stand.loading = loadView('stand')).then(() => {
  document.getElementById('load').classList.add('done');
  dirty = true; window.__avatarReady = true;
  // übrige Ansichten im Hintergrund laden
  for (const k of ['q34', 'side', 'back', 'bench']) VIEWS[k].loading = loadView(k).catch(e => { VIEWS[k].loading = null; console.error(e); });
}).catch(e => { loadTxt.textContent = 'Fehler beim Laden: ' + e.message; console.error(e); });
requestAnimationFrame(frame);

/* Testzugang für Prüfskripte */
window.__lab = { state, setView, setEx, select, applyBody, groupAt, toImage, cam, resetCam, VIEWS, WARP,
  toScreen: (x, y) => { const m = screenMap(); return [(x - m.cx) * m.s + m.ax, (y - m.cy) * m.s + m.ay]; } };

/* Offline: eigener Service Worker nur für diesen Ordner (Scope ./), unabhängig von der App */
if ('serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('./sw.js', { scope: './' }).catch(() => {});
