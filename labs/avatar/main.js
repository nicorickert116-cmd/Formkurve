/* Formkurve · Avatar-Labor
   Testseite, nicht Teil der App. Gezeigt werden Nicos mit Google Gemini erstellte Avatar-Bilder (./assets):
   eine 360°-Drehung aus seinem Gemini-Video (96 Bilder, werkzeug/drehen.py) und das Bankdrückbild.
   Die Muskelgruppen liegen als Masken daneben (werkzeug/masken.py, drehen.py). Ein WebGL2-Shader rechnet daraus
   rotes Leuchten je Übung und für den angetippten Muskel (an den Beinen auch durch die Shorts), Muskel- und Fettregler
   (Bildverformung und Definition) und blendet beim Drehen entlang der Bewegung zwischen zwei Nachbarbildern über. */

/* ---------- Muskelgruppen wie in der App (GROUPS in src/app/02_library.js), Reihenfolge = Maskenkanäle ---------- */
const GROUPS = ['Brust', 'Rücken', 'Schultern', 'Bizeps', 'Trizeps', 'Beine', 'Po & Beinbeuger', 'Waden', 'Rumpf'];
const gLabel = g => (g === 'Rumpf' ? 'Bauch' : g);
const EXERCISES = {
  bench: { name: 'Bankdrücken', w: { Brust: 1, Trizeps: 0.55, Schultern: 0.5 } },
  squat: { name: 'Kniebeugen', w: { Beine: 1, 'Po & Beinbeuger': 0.65, Rumpf: 0.3, 'Rücken': 0.25, Waden: 0.2 } },
  pullup: { name: 'Klimmzüge', w: { 'Rücken': 1, Bizeps: 0.6, Schultern: 0.3, Rumpf: 0.2 } },
};
const DEF = { muscle: 60, fat: 22, group: 50 };
const ASSET_V = '7';
const BG = [5 / 255, 7 / 255, 6 / 255];

/* Ansichten. w/h: Bildgröße, focus: Ausschnitt [x0, y0, x1, y1] in Bildpixeln, n: Bilder, dw/dh: Raster der Verformung.
   turn: 96 Bilder im Abstand von 3,75°, Bild 0 = genau vorne. marks: Bildnummer zu den Knöpfen. wmT: Kacheln der Verformungsmasken
   je Bild (die vierte enthält Kopf, Hals, Hände und Füße, die beim Wachsen der Muskeln nicht überdeckt werden). */
const VIEWS = {
  turn: {
    n: 96, cols: 8, w: 384, h: 720, focus: [44, 22, 340, 712], dw: 80, dh: 150, wmT: 4,
    marks: { stand: 0, q34: 10, side: 24, back: 48 },
    plate: [448, 0, 1280, 720],          // Studiohintergrund: Lage des Ausschnitts darin und Größe (ganze Videobreite)
  },
  bench: {
    n: 1, cols: 1, w: 2000, h: 1116, focus: [350, 300, 1365, 1065], dw: 250, dh: 140, wmT: 3,
    base: 'bench_off.jpg', orig: 'bench.jpg', blur: 'bench_blur.jpg', masks: 'bench',
  },
};

const state = { muscle: DEF.muscle, fat: DEF.fat, groups: Object.fromEntries(GROUPS.map(g => [g, DEF.group])), ex: '', sel: null, view: 'turn' };
const turn = { ang: 0, vel: 0, target: null, drag: false };    // Drehung in Bildern (0 … 96)
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const mod = (a, n) => ((a % n) + n) % n;
let dirty = true, glowK = 0, selK = 0, selShown = null, last = performance.now(), dpr = 1, bodyVer = 1;

/* ---------- WebGL2 ---------- */
const canvas = document.getElementById('c');
const loadTxt = document.getElementById('loadTxt');
const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, premultipliedAlpha: false, powerPreference: 'high-performance' });
if (!gl) throw new Error('Dieser Browser kann WebGL2 nicht anzeigen.');

const VS = `#version 300 es
void main(){ vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2)); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`;
const FS = `#version 300 es
precision highp float;
precision highp sampler2DArray;
uniform sampler2DArray uBase, uBlur, uOrig, uM0, uM1, uM2, uM3, uDisp, uFlow;
uniform sampler2D uPlate;
uniform vec4 uPlateR;
uniform vec2 uRes, uOff, uImg;
uniform float uScale, uGain, uOrigK, uHalo, uFade, uLa, uLb, uT;
uniform vec3 uGlowA, uGlowB, uGlowC, uGainA, uGainB, uGainC, uBg;
out vec4 o;
vec2 qa, qb;
// Zwei Nachbarbilder der Drehung: Bild A an qa, Bild B an qb, gemischt nach uT (beim Stillstand nur A)
vec4 S(sampler2DArray t) { return mix(texture(t, vec3(qa, uLa)), texture(t, vec3(qb, uLb)), uT); }
vec4 SL(sampler2DArray t, float l) { return mix(textureLod(t, vec3(qa, uLa), l), textureLod(t, vec3(qb, uLb), l), uT); }
vec3 soft(sampler2DArray t) { return 0.5 * (SL(t, 3.5).rgb + SL(t, 5.0).rgb); }
// Grundbild an einer versetzten Stelle (für die mittlere Bildschärfe)
vec3 B2(vec2 o) { return mix(texture(uBase, vec3(qa + o, uLa)).rgb, texture(uBase, vec3(qb + o, uLb)).rgb, uT); }
// Leuchtfarbe nach dem Vorbild des Gemini-Bankdrückbilds: Rot hochziehen (weich begrenzt), Grün/Blau leicht senken
vec3 glowCol(vec3 c) {
  float r = 1.0 - pow(1.0 - clamp(c.r * 1.12 + 0.03, 0.0, 1.0), 1.5);
  return vec3(r, c.g * 0.74, c.b * 0.72);
}
void main() {
  vec2 px = vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y);
  vec2 ip = (px - uOff) / uScale;
  vec2 uv = ip / uImg;
  vec2 q = uv - mix(texture(uDisp, vec3(uv, uLa)).xy, texture(uDisp, vec3(uv, uLb)).xy, uT);
  qa = q; qb = q;
  if (uT > 0.0) {
    // Bewegung zum Nachbarbild (Viertelauflösung, links A->B, rechts B->A, 128 = 0, eine Stufe = 0,5 Bildpixel)
    vec2 fu = vec2(clamp(q.x, 0.01, 0.99) * 0.5, q.y);
    vec2 fab = (texture(uFlow, vec3(fu, uLa)).xy * 255.0 - 128.0) * 0.5 / uImg;
    vec2 fba = (texture(uFlow, vec3(fu + vec2(0.5, 0.0), uLa)).xy * 255.0 - 128.0) * 0.5 / uImg;
    qa = q + uT * fba; qb = q + (1.0 - uT) * fab;
  }
  vec3 base = S(uBase).rgb, bl = S(uBlur).rgb;
  vec3 a = S(uM0).rgb, b = S(uM1).rgb, c = S(uM2).rgb;
  vec2 sk = S(uM3).rg;
  float skin = sk.r;
  // Muskeldefinition in zwei Bändern: die Muskelrillen und -wölbungen (zwischen der unscharfen, nur aus Haut gemittelten
  // Fassung und einer leicht weichgezeichneten) folgen dem Regler stark, die feine Hautzeichnung nur wenig
  vec2 dd = 1.25 / uImg;
  vec3 mid = 0.25 * (B2(dd) + B2(-dd) + B2(vec2(dd.x, -dd.y)) + B2(vec2(-dd.x, dd.y)));
  // Nur auf den Muskelgruppen (Kopf, Hände, Füße bleiben wie im Video) und nicht am weichen Rand der Hautmaske, sonst
  // entstünde neben dem Körper ein heller Saum. Verstärkt wird vor allem die Helligkeit, damit die Hautfarbe bleibt.
  float mw = smoothstep(0.5, 0.95, skin) * clamp(dot(a + b + c, vec3(1.0)), 0.0, 1.0);
  float D = mix(1.0, clamp(uGain + dot(a, uGainA) + dot(b, uGainB) + dot(c, uGainC), 0.05, 2.4), mw);
  vec3 band = mid - bl, fine = base - mid;
  band = mix(vec3(dot(band, vec3(0.3, 0.55, 0.15))), band, 0.4);
  vec3 col = max(base + (D - 1.0) * band + (clamp(0.75 + 0.25 * D, 0.7, 1.2) - 1.0) * fine, 0.0);
  col += (texture(uOrig, vec3(qa, uLa)).rgb - base) * uOrigK;           // Original-Leuchten aus dem Gemini-Bild (nur Bank)
  float gw = clamp(dot(a, uGlowA) + dot(b, uGlowB) + dot(c, uGlowC), 0.0, 1.0) * skin;
  col = mix(col, glowCol(col), gw);
  // Durch die Shorts: Oberschenkel und Po scheinen weich rot durch den dunklen Stoff, Falten fangen etwas mehr Licht
  float cloth = clamp(sk.g - skin, 0.0, 1.0);
  float gs = clamp(dot(SL(uM0, 1.5).rgb, uGlowA) + dot(SL(uM1, 1.5).rgb, uGlowB) + dot(SL(uM2, 1.5).rgb, uGlowC), 0.0, 1.0) * cloth;
  col += vec3(0.78, 0.08, 0.05) * gs * (0.26 + 2.2 * dot(base, vec3(0.3, 0.55, 0.15)));
  vec3 ha = soft(uM0), hb = soft(uM1), hc = soft(uM2);
  float halo = clamp(dot(ha, uGlowA) + dot(hb, uGlowB) + dot(hc, uGlowC), 0.0, 1.0);
  col += vec3(0.62, 0.07, 0.04) * halo * uHalo * (1.0 - 0.85 * skin) * (1.0 - 0.75 * cloth);   // Schein vor allem neben dem Körper
  // Außerhalb des Bildausschnitts der ruhende Studiohintergrund (bei der Drehung), zum Rand hin in die Seitenfarbe
  vec2 e = min(ip, uImg - ip), pp = ip + uPlateR.xy, pe = min(pp, uPlateR.zw - pp);
  vec3 outc = texture(uPlate, pp / uPlateR.zw).rgb;
  col = mix(outc, col, clamp(min(e.x, e.y) + 0.5, 0.0, 1.0));
  o = vec4(mix(uBg, col, smoothstep(0.0, uFade, min(pe.x, pe.y))), 1.0);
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
const UNITS = ['uBase', 'uBlur', 'uOrig', 'uM0', 'uM1', 'uM2', 'uM3', 'uDisp', 'uFlow', 'uPlate'];
UNITS.forEach((n, i) => gl.uniform1i(U[n], i));
gl.bindVertexArray(gl.createVertexArray());

function loadImg(name) {
  return new Promise((res, rej) => {
    const im = new Image(); im.decoding = 'async';
    im.onload = () => res(im); im.onerror = () => rej(new Error('Bild fehlt: ' + name));
    im.src = './assets/' + name + '?v=' + ASSET_V;
  });
}
/* Bildstapel (TEXTURE_2D_ARRAY): Kachel i liegt in Ebene i. Kacheln werden über eine kleine Leinwand ausgeschnitten. */
const cut = document.createElement('canvas'), cutX = cut.getContext('2d', { willReadFrequently: false });
function stack(tiles, w, h, { mip = true, raw = false } = {}) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D_ARRAY, t);
  const levels = mip ? Math.floor(Math.log2(Math.max(w, h))) + 1 : 1;
  gl.texStorage3D(gl.TEXTURE_2D_ARRAY, levels, gl.RGBA8, w, h, tiles.length);
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, raw ? gl.NONE : gl.BROWSER_DEFAULT_WEBGL);
  tiles.forEach(([img, sx, sy], i) => {
    let src = img;
    if (sx || sy || img.width !== w || img.height !== h) {
      if (cut.width !== w || cut.height !== h) { cut.width = w; cut.height = h; }
      cutX.clearRect(0, 0, w, h); cutX.drawImage(img, sx, sy, w, h, 0, 0, w, h); src = cut;
    }
    gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, i, w, h, 1, gl.RGBA, gl.UNSIGNED_BYTE, src);
  });
  if (mip) gl.generateMipmap(gl.TEXTURE_2D_ARRAY);
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  return t;
}
const grid = (img, n, cols) => {         // Kacheln eines Rasterbilds (cols Spalten)
  const rows = Math.ceil(n / cols), w = img.width / cols, h = img.height / rows;
  return { w, h, tiles: Array.from({ length: n }, (_, i) => [img, (i % cols) * w, Math.floor(i / cols) * h]) };
};
function pixelsOf(img, scale = 1) {      // Masken für das Antippen und die Verformung auf der CPU
  const c = document.createElement('canvas'); c.width = Math.round(img.width * scale); c.height = Math.round(img.height * scale);
  const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(img, 0, 0, c.width, c.height);
  return { w: c.width, h: c.height, d: x.getImageData(0, 0, c.width, c.height).data };
}
function tex2D(img) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.BROWSER_DEFAULT_WEBGL);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, img);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  return t;
}
let zeroFlow = null;                     // ruhende Ansichten: Bewegung 0 (Wert 128)
function noFlow() {
  if (zeroFlow) return zeroFlow;
  const c = document.createElement('canvas'); c.width = c.height = 2;
  const x = c.getContext('2d'); x.fillStyle = 'rgb(128,128,128)'; x.fillRect(0, 0, 2, 2);
  return (zeroFlow = stack([[c, 0, 0]], 2, 2, { mip: false, raw: true }));
}
async function loadView(key) {
  const v = VIEWS[key];
  if (key === 'turn') {
    const names = [...Array.from({ length: v.n / v.cols }, (_, i) => `turn_base_${i}.webp`), 'turn_blur.jpg',
      ...[0, 1, 2, 3].map(i => `turn_m${i}.png`), 'turn_flow.png', 'turn_wm.png', 'turn_plate.jpg'];
    const imgs = await Promise.all(names.map(loadImg));
    const nb = v.n / v.cols, [blurI, m0, m1, m2, m3, flowI, wmI, plateI] = imgs.slice(nb);
    v.plateTex = tex2D(plateI);
    const baseTiles = imgs.slice(0, nb).flatMap(im => Array.from({ length: v.cols }, (_, i) => [im, i * v.w, 0]));
    const base = stack(baseTiles, v.w, v.h, { mip: false });   // wird nur vergrößert gezeigt: ohne Mipmaps (spart Speicher)
    const bg = grid(blurI, v.n, v.cols), blur = stack(bg.tiles, bg.w, bg.h, { mip: false });
    const ms = [m0, m1, m2, m3].map(im => { const g = grid(im, v.n, v.cols); return stack(g.tiles, g.w, g.h, { raw: true }); });
    const fg = grid(flowI, v.n, v.cols), flow = stack(fg.tiles, fg.w, fg.h, { mip: false, raw: true });
    v.tex = [base, blur, base, ...ms]; v.flow = flow;
    v.cpu = [m0, m1, m2].map(im => pixelsOf(im));
    v.wm = pixelsOf(wmI);
  } else {
    const names = [v.base, v.blur, v.orig || v.base, ...[0, 1, 2, 3].map(i => `${v.masks}_m${i}.png`), `${v.masks}_wm.png`];
    const imgs = await Promise.all(names.map(loadImg));
    v.tex = imgs.slice(0, 7).map((im, i) => stack([[im, 0, 0]], im.width, im.height, { raw: i >= 3 }));
    v.flow = noFlow();
    const one = document.createElement('canvas'); one.width = one.height = 1;
    v.plateTex = tex2D(one);                         // kein eigener Hintergrund: außen nur die Seitenfarbe
    v.plate = [0, 0, v.w, v.h];
    v.cpu = imgs.slice(3, 6).map(im => pixelsOf(im));
    v.wm = pixelsOf(imgs[7]);
  }
  v.disp = Array.from({ length: v.n }, () => new Float32Array(v.dw * v.dh * 2));
  v.thick = new Array(v.n).fill(null);
  v.dispVer = new Array(v.n).fill(0);
  v.fields = new Array(v.n).fill(null);
  v.dispTex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D_ARRAY, v.dispTex);
  gl.texStorage3D(gl.TEXTURE_2D_ARRAY, 1, gl.RG16F, v.dw, v.dh, v.n);
  for (let i = 0; i < v.n; i++) gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, i, v.dw, v.dh, 1, gl.RG, gl.FLOAT, v.disp[i]);
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  v.ready = true;
  return v;
}

/* ---------- Körper: Verformung und Definition aus den Reglern ----------
   Jede Muskelgruppe wird aus ihrer eigenen Maske aufgebläht oder geschrumpft: Das Bild wird entlang des Gefälles der
   weichgezeichneten Maske verschoben, der Umriss wandert nach außen bzw. innen. Körperfett bläht vor allem den Bauch.
   Bei der Drehung wird das für jedes Bild einzeln berechnet, sobald es gebraucht wird. */
const FAT_W = { Rumpf: 1, 'Po & Beinbeuger': 0.7, 'Rücken': 0.5, Brust: 0.35, Beine: 0.35, Bizeps: 0.25, Trizeps: 0.3, Schultern: 0.1, Waden: 0.1 };
function blurGrid(a, s, DW, DH) {          // Gauß-Weichzeichner auf dem Verformungsraster (s in Rasterzellen)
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
function gradField(B, DW, DH) {            // Gefälle, auf 1 normiert (zeigt ins Innere der Gruppe)
  const f = new Float32Array(DW * DH * 2); let mx = 1e-6;
  for (let j = 0; j < DH; j++) for (let i = 0; i < DW; i++) {
    const gx = (B[j * DW + Math.min(i + 1, DW - 1)] - B[j * DW + Math.max(i - 1, 0)]) / 2;
    const gy = (B[Math.min(j + 1, DH - 1) * DW + i] - B[Math.max(j - 1, 0) * DW + i]) / 2;
    f[(j * DW + i) * 2] = gx; f[(j * DW + i) * 2 + 1] = gy; mx = Math.max(mx, Math.hypot(gx, gy));
  }
  for (let n = 0; n < f.length; n++) f[n] /= mx;
  return f;
}
function wmTile(v, k, t, c) {               // Kachel t, Kanal c der Verformungsmasken von Bild k (werkzeug/masken.py, drehen.py)
  const { dw: DW, dh: DH } = v, { w, d: px } = v.wm, a = new Float32Array(DW * DH);
  const ox = ((k % v.cols) * v.wmT + t) * DW, oy = Math.floor(k / v.cols) * DH;
  for (let j = 0; j < DH; j++) for (let i = 0; i < DW; i++) a[j * DW + i] = px[((oy + j) * w + ox + i) * 4 + c] / 255;
  return a;
}
const groupMasks = (v, k) => GROUPS.map((_, g) => wmTile(v, k, Math.floor(g / 3), g % 3));
// Dicke je Gruppe = Fläche / Umfang (beim Kreis der halbe Radius, beim Streifen die halbe Breite), in Rasterzellen
function thickOf(v, k, G) {
  if (v.thick[k]) return v.thick[k];
  const { dw: DW, dh: DH } = v; G = G || groupMasks(v, k);
  return (v.thick[k] = G.map(a => {
    let area = 0, per = 0;
    for (let j = 1; j < DH - 1; j++) for (let i = 1; i < DW - 1; i++) {
      const n = j * DW + i; area += a[n];
      per += Math.hypot((a[n + 1] - a[n - 1]) / 2, (a[n + DW] - a[n - DW]) / 2);
    }
    return area > 2 ? area / Math.max(per, 1) : 0;
  }));
}
function prepFields(v, k) {
  const { dw: DW, dh: DH } = v, cs = v.w / DW;          // cs: Bildpixel je Rasterzelle
  const G = groupMasks(v, k), own = thickOf(v, k, G);
  // Bei der Drehung die Dicke über die Nachbarbilder mitteln, damit die Muskeln beim Drehen nicht pumpen
  const thick = own.map((t0, g) => {
    if (!t0 || v.n < 5) return t0;
    let s = 0, n = 0;
    for (let d = -2; d <= 2; d++) { const t = thickOf(v, mod(k + d, v.n))[g]; if (t) { s += t; n++; } }
    return Math.min(t0 * 1.5, s / n);
  });
  const fields = G.map((a, g) => thick[g] ? { f: gradField(blurGrid(a, clamp(thick[g], 0.8, 6), DW, DH), DW, DH), t: thick[g] * cs } : null);
  const F = new Float32Array(DW * DH);
  GROUPS.forEach((g, gi) => { const wt = FAT_W[g] || 0; if (wt) for (let n = 0; n < F.length; n++) F[n] += wt * G[gi][n]; });
  const tr = thick[8] || 4;
  // Geschützte Haut (Kopf, Hals, Hände, Füße): dort keine Verschiebung, Muskeln wachsen nicht darüber
  let keep = null;
  if (v.wmT > 3) { const P = blurGrid(wmTile(v, k, 3, 0), 1.2, DW, DH); keep = P.map(p => 1 - clamp(p * 1.6, 0, 1)); }
  return (v.fields[k] = { groups: fields, keep, fat: { f: gradField(blurGrid(F, clamp(1.6 * tr, 2, 10), DW, DH), DW, DH), t: tr * cs } });
}
const muscleSize = () => state.muscle >= DEF.muscle ? (state.muscle - DEF.muscle) / (100 - DEF.muscle) : (state.muscle - DEF.muscle) / DEF.muscle;
function groupSize(gi) { return clamp(0.6 * muscleSize() + 0.6 * (state.groups[GROUPS[gi]] - DEF.group) / 50, -1, 1); }
function fatAmount() { return state.fat >= DEF.fat ? (state.fat - DEF.fat) / (100 - DEF.fat) : (state.fat - DEF.fat) / DEF.fat * 0.6; }
const WARP = { muscle: 0.85, fat: 1.1 };   // Stärke: Verschiebung am Rand in Vielfachen der Dicke
const GROW = [1, 0.8, 1, 1, 1, 1, 0.9, 1, 0.35];   // je Gruppe; der Bauch wird mit mehr Muskeln kaum breiter
function updateWarp(v, k) {                // Verformung für Bild k, nur wenn sich die Regler seit dem letzten Mal geändert haben
  if (!v.ready || v.dispVer[k] === bodyVer) return;
  const fl = v.fields[k] || prepFields(v, k), d = v.disp[k]; d.fill(0);
  const add = (f, amp) => {
    if (!f || Math.abs(amp) < 0.05) return;
    const a = f.f; for (let n = 0; n < a.length; n += 2) { d[n] -= amp * a[n] / v.w; d[n + 1] -= amp * a[n + 1] / v.h; }
  };
  fl.groups.forEach((f, gi) => f && add(f, groupSize(gi) * WARP.muscle * GROW[gi] * f.t));
  add(fl.fat, fatAmount() * WARP.fat * fl.fat.t);
  if (fl.keep) for (let n = 0; n < fl.keep.length; n++) { d[2 * n] *= fl.keep[n]; d[2 * n + 1] *= fl.keep[n]; }
  gl.bindTexture(gl.TEXTURE_2D_ARRAY, v.dispTex);
  gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, k, v.dw, v.dh, 1, gl.RG, gl.FLOAT, d);
  v.dispVer[k] = bodyVer;
}
// Stärke der Muskelzeichnung (1 = wie im Video): Muskelmasse 0 fast glatt, 100 fast doppelt so tief; Körperfett
// verwischt sie, wenig Fett schärft sie. Jede Gruppe lässt sich darüber hinaus um ±0,6 verstellen.
function defLevel() {
  const m = state.muscle, dm = m <= DEF.muscle ? 0.15 + 0.85 * m / DEF.muscle : 1 + 0.9 * (m - DEF.muscle) / (100 - DEF.muscle);
  return dm * clamp(1 - 1.6 * (state.fat - DEF.fat) / 100, 0.25, 1.3);
}
function gains() {
  const per = GROUPS.map(g => (state.groups[g] - DEF.group) / 50 * 0.6);
  per[8] -= Math.max(0, fatAmount()) * 0.8;        // Bauch verliert mit Körperfett zuerst die Zeichnung
  return { base: defLevel(), per };
}
function applyBody() { bodyVer++; dirty = true; }
// Verformungsfelder der Drehbilder nach dem Laden nach und nach vorbereiten, damit das erste Drehen nicht ruckelt
function warmFields(v) {
  let k = 0;
  const step = () => {
    if (!v.ready) return;
    const t0 = performance.now();
    while (k < v.n && performance.now() - t0 < 8) { if (!v.fields[k]) prepFields(v, k); k++; }
    if (k < v.n) setTimeout(step, 16);
  };
  setTimeout(step, 200);
}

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

/* ---------- Drehen ----------
   Waagerecht ziehen dreht den Avatar (nicht gezoomt). Nach dem Loslassen läuft die Drehung aus und rastet auf dem
   nächsten ganzen Bild ein; nur dort sind Masken und Antippen ganz genau. */
const PX_PER_FRAME = 4.5;                  // CSS-Pixel Fingerweg je Bild (3,75°)
function turnTo(k) {                       // auf kürzestem Weg zu Bild k drehen
  const n = VIEWS.turn.n; turn.vel = 0;
  turn.target = turn.ang + ((((k - turn.ang) % n) + 1.5 * n) % n - n / 2);
  dirty = true;
}
function stepTurn(dt) {
  const n = VIEWS.turn.n;
  if (turn.drag) return false;
  if (turn.target !== null) {
    const d = turn.target - turn.ang;
    if (Math.abs(d) < 0.002) { turn.ang = mod(Math.round(turn.target), n); turn.target = null; markView(); return true; }
    turn.ang += d * Math.min(1, dt * 9); return true;
  }
  if (Math.abs(turn.vel) > 0.01) {
    turn.ang += turn.vel * dt; turn.vel *= Math.exp(-dt * 3.2);
    if (Math.abs(turn.vel) < 3) { turn.vel = 0; turn.target = Math.round(turn.ang); }
    return true;
  }
  if (turn.ang !== Math.round(turn.ang)) { turn.target = Math.round(turn.ang); return true; }
  return false;
}
function frameOf() {                        // aktuelles Bild für Masken und Antippen
  return state.view === 'turn' ? mod(Math.round(turn.ang), VIEWS.turn.n) : 0;
}

/* ---------- Antippen, Ziehen, Zoomen ---------- */
const pts = new Map();
let gesture = null, lastTap = 0;
canvas.addEventListener('pointerdown', e => {
  canvas.setPointerCapture(e.pointerId);
  pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (pts.size === 1) gesture = { x: e.clientX, y: e.clientY, t: performance.now(), moved: false, mode: null, hist: [] };
  else if (gesture) { gesture.moved = true; if (gesture.mode === 'turn') endTurnDrag(0); gesture.mode = 'pinch'; }
});
function endTurnDrag(vel) {
  turn.drag = false; turn.vel = clamp(vel, -40, 40); turn.target = Math.abs(turn.vel) < 3 ? Math.round(turn.ang) : null; dirty = true;
}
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
  const g = gesture; if (!g) return;
  if (!g.moved && Math.hypot(e.clientX - g.x, e.clientY - g.y) > 8) {
    g.moved = true;
    g.mode = state.view === 'turn' && VIEWS.turn.ready && cam.tz < 1.05 ? 'turn' : 'pan';
    if (g.mode === 'turn') { turn.drag = true; turn.target = null; turn.vel = 0; }
  }
  if (g.mode === 'turn') {
    turn.ang -= dx / PX_PER_FRAME;          // nach links ziehen: Vorderseite wandert nach links
    const now = performance.now(); g.hist.push([now, turn.ang]);
    while (g.hist.length > 2 && now - g.hist[0][0] > 90) g.hist.shift();
    dirty = true;
  } else if (g.mode === 'pan') panBy(dx, dy);
});
function up(e) {
  if (!pts.delete(e.pointerId)) return;
  if (pts.size || !gesture) return;
  const g = gesture; gesture = null;
  if (g.mode === 'turn') {
    const h = g.hist, now = performance.now();
    const vel = h.length > 1 && now - h[h.length - 1][0] < 80 ? (h[h.length - 1][1] - h[0][1]) / Math.max(0.016, (h[h.length - 1][0] - h[0][0]) / 1000) : 0;
    endTurnDrag(vel); return;
  }
  if (e.type === 'pointercancel') return;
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
  const k = frameOf();
  let [ix, iy] = toImage(x, y);
  const IW = v.w, IH = v.h;
  if (ix < 0 || iy < 0 || ix >= IW || iy >= IH) return null;
  const i = clamp(Math.floor(ix / IW * v.dw), 0, v.dw - 1), j = clamp(Math.floor(iy / IH * v.dh), 0, v.dh - 1);
  updateWarp(v, k);
  ix -= v.disp[k][(j * v.dw + i) * 2] * IW; iy -= v.disp[k][(j * v.dw + i) * 2 + 1] * IH;
  const { w, h } = v.cpu[0], rows = Math.ceil(v.n / v.cols), tw = w / v.cols, th = h / rows;
  const mx = clamp(Math.floor(ix / IW * tw), 0, tw - 1) + (k % v.cols) * tw;
  const my = clamp(Math.floor(iy / IH * th), 0, th - 1) + Math.floor(k / v.cols) * th, o = (my * w + mx) * 4;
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
// Knöpfe: Vorne/Schräg/Seite/Hinten drehen den Avatar dorthin, Bank wechselt zum Bankdrückbild
function markView() {
  const marks = VIEWS.turn.marks, k = frameOf();
  document.querySelectorAll('[data-view]').forEach(x => x.classList.toggle('on',
    state.view === 'bench' ? x.dataset.view === 'bench' : marks[x.dataset.view] === k));
}
let switching = false;
function showView(key, then) {
  if (key === state.view) { then && then(); markView(); return; }
  if (switching) return;
  switching = true;
  canvas.classList.add('fade');
  setTimeout(async () => {
    try {
      if (!VIEWS[key].ready) await (VIEWS[key].loading || (VIEWS[key].loading = loadView(key)));
      if (!VIEWS[key].ready) { VIEWS[key].loading = null; throw new Error('Ansicht ' + key + ' nicht geladen'); }
    }
    catch (e) { console.error(e); switching = false; canvas.classList.remove('fade'); return; }
    state.view = key; then && then(); select(state.sel); resetCam(true); markView(); dirty = true;
    switching = false; requestAnimationFrame(() => canvas.classList.remove('fade'));
  }, 180);
}
function setView(key) {
  if (key === 'bench' || key === 'turn') return showView(key);
  const k = VIEWS.turn.marks[key]; if (k === undefined) return;
  if (state.view === 'turn') { turnTo(k); document.querySelectorAll('[data-view]').forEach(x => x.classList.toggle('on', x.dataset.view === key)); }
  else showView('turn', () => { turn.ang = k; turn.target = null; turn.vel = 0; });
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
  if (state.sel) selShown = state.sel;
  let anim = Math.abs(gT - glowK) > 0.002 || Math.abs(sT - selK) > 0.002 || glowK > 0.002 || selK > 0.002;
  glowK += (gT - glowK) * Math.min(1, dt * 5);
  selK += (sT - selK) * Math.min(1, dt * 8);
  const k = Math.min(1, dt * 10);
  if (Math.abs(cam.tcx - cam.cx) + Math.abs(cam.tcy - cam.cy) > 0.05 || Math.abs(cam.tz - cam.z) > 1e-4) {
    cam.cx += (cam.tcx - cam.cx) * k; cam.cy += (cam.tcy - cam.cy) * k; cam.z += (cam.tz - cam.z) * k; anim = true;
  }
  if (state.view === 'turn' && stepTurn(dt)) anim = true;
  if (v.ready && (dirty || anim)) {
    dirty = false;
    // Drehbilder: A = abgerundetes Bild, B = nächstes, t = Anteil dazwischen
    let la = 0, lb = 0, t = 0;
    if (state.view === 'turn') {
      const a = Math.floor(turn.ang); t = turn.ang - a; la = mod(a, v.n);
      if (t > 0.999) { la = mod(a + 1, v.n); t = 0; } else if (t < 1e-3) t = 0;
      lb = t ? mod(la + 1, v.n) : la;
    }
    updateWarp(v, la); if (lb !== la) updateWarp(v, lb);
    const m = screenMap();
    gl.viewport(0, 0, canvas.width, canvas.height);
    [...v.tex, v.dispTex, v.flow].forEach((tx, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D_ARRAY, tx); });
    gl.activeTexture(gl.TEXTURE9); gl.bindTexture(gl.TEXTURE_2D, v.plateTex);
    gl.uniform4f(U.uPlateR, ...v.plate);
    gl.uniform1f(U.uLa, la); gl.uniform1f(U.uLb, lb); gl.uniform1f(U.uT, t);
    gl.uniform2f(U.uRes, canvas.width, canvas.height);
    gl.uniform2f(U.uImg, v.w, v.h);
    gl.uniform1f(U.uFade, 0.063 * v.h);
    gl.uniform1f(U.uScale, m.s * dpr);
    gl.uniform2f(U.uOff, (m.ax - m.cx * m.s) * dpr, (m.ay - m.cy * m.s) * dpr);
    const gn = gains();
    gl.uniform1f(U.uGain, gn.base);
    gl.uniform3f(U.uGainA, ...v3(gn.per, 0)); gl.uniform3f(U.uGainB, ...v3(gn.per, 3)); gl.uniform3f(U.uGainC, ...v3(gn.per, 6));
    // Leuchten je Übung und für den angetippten Muskel (gleiches Rot), pulsiert leicht. Beim Bankdrücken in der
    // Bank-Ansicht zeigt das Original-Bild von Gemini das Leuchten der Übung.
    const pulse = 0.82 + 0.18 * Math.sin(now / 1000 * 2.6);
    const gw = GROUPS.map(g => (ex && ex.w[g] || 0) * glowK);
    let origK = 0;
    if (v.orig && state.ex === 'bench') { origK = glowK * (0.86 + 0.14 * Math.sin(now / 1000 * 2.6)); for (const g of ['Brust', 'Trizeps', 'Schultern']) gw[GROUPS.indexOf(g)] = 0; }
    if (selShown) { const i = GROUPS.indexOf(selShown); gw[i] = Math.max(gw[i], selK); }
    for (let i = 0; i < gw.length; i++) gw[i] *= pulse;
    gl.uniform3f(U.uGlowA, ...v3(gw, 0)); gl.uniform3f(U.uGlowB, ...v3(gw, 3)); gl.uniform3f(U.uGlowC, ...v3(gw, 6));
    gl.uniform1f(U.uOrigK, origK);
    gl.uniform1f(U.uHalo, 0.75);
    gl.uniform3f(U.uBg, ...BG);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  requestAnimationFrame(frame);
}

/* ---------- Start ---------- */
resize(); resetCam(true); markView();
(VIEWS.turn.loading = loadView('turn')).then(() => {
  document.getElementById('load').classList.add('done');
  dirty = true; window.__avatarReady = true;
  warmFields(VIEWS.turn);
  VIEWS.bench.loading = loadView('bench').catch(e => { VIEWS.bench.loading = null; console.error(e); });   // im Hintergrund
}).catch(e => { loadTxt.textContent = 'Fehler beim Laden: ' + e.message; console.error(e); });
requestAnimationFrame(frame);

/* Testzugang für Prüfskripte */
window.__lab = { state, turn, turnTo, setView, setEx, select, applyBody, groupAt, toImage, cam, resetCam, VIEWS, WARP, frameOf,
  setAngle: a => { turn.ang = a; turn.vel = 0; turn.target = null; turn.drag = false; dirty = true; markView(); },
  toScreen: (x, y) => { const m = screenMap(); return [(x - m.cx) * m.s + m.ax, (y - m.cy) * m.s + m.ay]; } };

/* Offline: eigener Service Worker nur für diesen Ordner (Scope ./), unabhängig von der App */
if ('serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('./sw.js', { scope: './' }).catch(() => {});
