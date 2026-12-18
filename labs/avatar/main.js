/* Formkurve · Avatar-Labor
   Testseite, nicht Teil der App. Gezeigt wird Nicos Gemini-Avatar in fünf Körperstufen, jede aus einem eigenen
   Gemini-Drehvideo (werkzeug/stufen.py): 1 untrainiert, 2 normal, 3 sehr muskulös, 4 mehr Körperfett, 5 sehr definiert.
   Jede Stufe hat 96 Bilder (3,75°, Bild 0 = genau vorne) mit gleichem Ausschnitt und gleichen Farben.
   Die Regler blenden beim gleichen Winkel zwischen den Stufen, ausgerichtet über den Bewegungsfluss zwischen Stufe 2 und
   der jeweiligen Stufe (Morphing, keine Doppelkanten): Gesamtmuskulatur 0 → 60 → 100 = Stufe 1 → 2 → 3, Körperfett
   0 → 50 → 100 = Stufe 5 → 2 → 4. Die Gruppenregler verschieben die Muskelstufe nur innerhalb ihrer Muskelmaske.
   Umriss und Shortsrand kommen beim Überblenden aus gemischten Abstandsfeldern (jeder Bildpunkt ist Hintergrund, Haut
   oder Stoff, nie halb durchsichtig), und wo die Stufen trotz Ausrichtung verschieden aussehen, wechselt die Farbe
   rasch statt halb (vorab gemessene Verlässlichkeit, assets/k*.webp).
   Die Masken (von Hand auf Stufe 2 gezeichnet, werkzeug/stufenmasken.py) folgen demselben Fluss, deshalb sitzen
   Leuchten und Antippen in jeder Stufe auf dem Muskel. Beim Drehen blendet die Seite entlang der Bewegung zwischen zwei
   Nachbarwinkeln über. */

/* ---------- Muskelgruppen wie in der App (GROUPS in src/app/02_library.js), Reihenfolge = Maskenkanäle ---------- */
const GROUPS = ['Brust', 'Rücken', 'Schultern', 'Bizeps', 'Trizeps', 'Beine', 'Po & Beinbeuger', 'Waden', 'Rumpf'];
const gLabel = g => (g === 'Rumpf' ? 'Bauch' : g);
const EXERCISES = {
  bench: { name: 'Bankdrücken', w: { Brust: 1, Trizeps: 0.55, Schultern: 0.5 } },
  squat: { name: 'Kniebeugen', w: { Beine: 1, 'Po & Beinbeuger': 0.65, Rumpf: 0.3, 'Rücken': 0.25, Waden: 0.2 } },
  pullup: { name: 'Klimmzüge', w: { 'Rücken': 1, Bizeps: 0.6, Schultern: 0.3, Rumpf: 0.2 } },
};
const DEF = { muscle: 60, fat: 50, group: 50 };
const GROUP_SPAN = 1.2;                  // Gruppenregler ±50 verschiebt die Muskelstufe dort um ±60 Punkte
const BG = [5 / 255, 7 / 255, 6 / 255];
const XSTAGE = [1, 3, 4, 5];             // Stufen mit Fluss zu Stufe 2 (Reihenfolge der Ebenen in x.png)

const state = { muscle: DEF.muscle, fat: DEF.fat, groups: Object.fromEntries(GROUPS.map(g => [g, DEF.group])), ex: '', sel: null };
const turn = { ang: 0, vel: 0, target: null, drag: false };    // Drehung in Bildern (0 … n)
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const mod = (a, n) => ((a % n) + n) % n;
let dirty = true, glowK = 0, selK = 0, selShown = null, last = performance.now(), dpr = 1;
let M = null;                             // Beschreibung der Bilder (assets/stufen.json)
const stageOn = { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0 };   // 1 = Bilder dieser Stufe sind auf der Grafikkarte

/* ---------- WebGL2 ---------- */
const canvas = document.getElementById('c');
const loadTxt = document.getElementById('loadTxt');
const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, premultipliedAlpha: false, powerPreference: 'high-performance' });
if (!gl) throw new Error('Dieser Browser kann WebGL2 nicht anzeigen.');

const VS = `#version 300 es
void main(){ vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2)); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`;

/* Umwandlung beim Laden: Ein Kachelbogen (RGB) wird Bild für Bild in Helligkeit (volle Auflösung) und Farbe (halbe
   Auflösung) zerlegt. So brauchen fünf Stufen à 96 Bilder nur 1,5 statt 4 Byte je Bildpunkt auf der Grafikkarte. */
const FS_SPLIT = `#version 300 es
precision highp float;
uniform sampler2D uSrc;
uniform vec2 uSrcSize, uOrg;
uniform float uMode;
out vec4 o;
void main() {
  vec2 p = gl_FragCoord.xy;                         // Bildpunkt im Ziel (y von unten)
  vec2 s = uMode < 0.5 ? p : p * 2.0;                // Farbe: Mitte von 2 x 2 Bildpunkten
  vec2 uv = (uOrg + s) / uSrcSize;                   // Zeile 0 = oberste Bildzeile, wie beim Hochladen
  vec3 c = texture(uSrc, uv).rgb;
  float y = dot(c, vec3(0.299, 0.587, 0.114));
  if (uMode < 0.5) o = vec4(y, 0.0, 0.0, 1.0);
  else o = vec4((c.b - y) / 1.772 + 0.5, (c.r - y) / 1.402 + 0.5, 0.0, 1.0);
}`;

const FS = `#version 300 es
precision highp float;
precision highp sampler2DArray;
uniform sampler2DArray uY, uC, uX, uM0, uM1, uM2, uM3, uF, uA, uK, uMK;
uniform sampler2D uPlate, uAtlas;
uniform vec4 uPlateR, uOn;
uniform vec2 uRes, uOff, uImg, uFat, uPick, uAImg, uAtlasSize;
uniform float uScale, uFade, uLa, uLb, uT, uN, uXS, uFS, uMus, uHalo, uPickMode, uSK, uPulse;
uniform vec3 uGoA, uGoB, uGoC, uGlowA, uGlowB, uGlowC, uBg, uMkA, uMkB, uMkC;
out vec4 o;

vec3 rgbAt(float layer, vec2 p) {
  float y = texture(uY, vec3(p, layer)).r;
  vec2 c = texture(uC, vec3(p, layer)).rg - 0.5;
  return vec3(y + 1.402 * c.y, y - 0.344136 * c.x - 0.714136 * c.y, y + 1.772 * c.x);
}
// Fluss zwischen Stufe 2 und Stufe s (Ebenenblock b), Viertelauflösung: links Stufe 2 -> s (auf dem Raster von
// Stufe 2), rechts s -> Stufe 2 (auf dem Raster von s). Ergebnis xy bzw. zw in Bildanteilen.
vec4 X(float b, float k, vec2 p) {
  vec3 l = vec3(clamp(p.x, 0.006, 0.994) * 0.5, p.y, b * uN + k);
  vec2 d = texture(uX, l).xy, e = texture(uX, l + vec3(0.5, 0.0, 0.0)).xy;
  return (vec4(d, e) * 255.0 - 128.0) * uXS / uImg.xyxy;
}
// Muskelstufe an einer Stelle: global, dazu die Gruppenregler innerhalb ihrer Maske (0,6 = Stufe 2). Die Masken
// werden dafür weich gelesen (Mipmap), damit die Stufe am Muskelrand sanft übergeht und nichts verzerrt wird.
float level(float k, vec2 q) {
  const float lod = 2.6;
  return uMus + dot(textureLod(uM0, vec3(q, k), lod).rgb, uGoA) + dot(textureLod(uM1, vec3(q, k), lod).rgb, uGoB) + dot(textureLod(uM2, vec3(q, k), lod).rgb, uGoC);
}
// Abstandsfelder je Stufe (1/3 Auflösung): Körper- und Shortsrand in Bildpunkten, innen positiv
vec2 sdAt(float L, vec2 p) { return (texture(uA, vec3(p, L)).rg * 255.0 - 128.0) / uSK; }
vec2 sdDir(float L, vec2 p, bool sh) {
  vec2 h = 1.0 / uAImg;
  vec2 ax = sdAt(L, p + vec2(h.x, 0.0)) - sdAt(L, p - vec2(h.x, 0.0));
  vec2 ay = sdAt(L, p + vec2(0.0, h.y)) - sdAt(L, p - vec2(0.0, h.y));
  vec2 g = sh ? vec2(ax.y, ay.y) : vec2(ax.x, ay.x);
  float l = length(g);
  return l > 1e-3 ? g / l : vec2(0.0);
}
// Stelle in einer Stufe, an der die gewünschte Art liegt (1 Haut, 2 Shorts): je ein Schritt über den Körperrand
// und den Shortsrand. nat = 1, wenn die Stufe dort von sich aus passt; ok = 0, wenn sie auch danach nicht passt.
vec2 fit(float L, vec2 p, vec2 s, float want, out float ok, out float nat) {
  const float m = 0.6;
  nat = step(0.0, s.x) * (want > 1.5 ? step(0.0, s.y) : step(s.y, 0.0));
  if (s.x < m) { p += sdDir(L, p, false) * (m - s.x) / uImg; s = sdAt(L, p); }
  if (want > 1.5) { if (s.y < m) { p += sdDir(L, p, true) * (m - s.y) / uImg; s = sdAt(L, p); } }
  else if (s.y > -m) { p -= sdDir(L, p, true) * (s.y + m) / uImg; s = sdAt(L, p); }
  ok = step(0.0, s.x) * (want > 1.5 ? step(0.0, s.y) : step(s.y, 0.0));
  return p;
}
vec3 plateAt(vec2 q) { return texture(uPlate, (q * uImg + uPlateR.xy) / uPlateR.zw).rgb; }
// Körperfarbe für die gewünschte Art (1 Haut, 2 Shorts) aus Stufe 2 und je einer Muskel- und Fettstufe
vec3 bodyCol(float want, float L2, vec2 p2, vec2 s2, float Lm, vec2 pm, vec2 sm, float Lf, vec2 pf, vec2 sf, float wm, float wf) {
  float o2, n2, om = 0.0, nm = 0.0, of = 0.0, nf = 0.0;
  vec3 b2 = rgbAt(L2, fit(L2, p2, s2, want, o2, n2)), bmc = b2, bfc = b2;
  if (wm > 0.0) bmc = rgbAt(Lm, fit(Lm, pm, sm, want, om, nm));
  if (wf > 0.0) bfc = rgbAt(Lf, fit(Lf, pf, sf, want, of, nf));
  // Stufen, die dort von sich aus passen, bestimmen die Farbe; nur verschobene Stellen zählen wenig, Stufen, die
  // gar nicht passen, werden von den anderen vertreten (so erscheint eine Hand nur einmal und deckend)
  float sn = n2 + nm + nf, so = o2 + om + of;
  vec3 av = sn > 0.0 ? (n2 * b2 + nm * bmc + nf * bfc) / sn : (so > 0.0 ? (o2 * b2 + om * bmc + of * bfc) / so : b2);
  b2 = mix(av, b2, mix(0.15 * o2, 1.0, n2)); bmc = mix(av, bmc, mix(0.15 * om, 1.0, nm)); bfc = mix(av, bfc, mix(0.15 * of, 1.0, nf));
  // Wo die Stufen trotz Ausrichtung stark verschieden aussehen (z. B. Finger an anderer Stelle), nicht halb
  // überblenden, sondern rasch zur näheren Stufe wechseln: keine doppelten Finger, Kanten oder Nähte
  const vec3 LU = vec3(0.3, 0.59, 0.11);
  float km = smoothstep(0.12, 0.3, abs(dot(bmc - b2, LU))), kf = smoothstep(0.12, 0.3, abs(dot(bfc - b2, LU)));
  if (wm > 0.0) km = max(km, smoothstep(0.25, 0.6, texture(uK, vec3(p2, Lm)).r));   // vorab gemessen
  if (wf > 0.0) kf = max(kf, smoothstep(0.25, 0.6, texture(uK, vec3(p2, Lf)).r));
  float wme = mix(wm, smoothstep(0.55, 0.7, wm), km), wfe = mix(wf, smoothstep(0.55, 0.7, wf), kf);
  return b2 + wme * (bmc - b2) + wfe * (bfc - b2);
}
// Körper bei Winkelbild k an der Stelle q: Stufe 2 und je eine Muskel- und Fettstufe, gegenseitig ausgerichtet.
// Liefert die Farbe und in p2 die entsprechende Stelle in Stufe 2 (dort liegen die Masken).
// Umriss und Shortsrand kommen aus den gemischten Abstandsfeldern: Jeder Bildpunkt ist entweder Körper (Haut oder
// Shorts) oder Hintergrund, und gemischt werden nur Farben derselben Art. So scheint nirgends ein Körperteil der
// einen Stufe halb durchsichtig über dem Hintergrund oder dem Stoff der anderen (keine Doppelkanten).
vec3 body(float k, vec2 q, out vec2 p2) {
  float L = level(k, q);
  float wm = 0.0, bm = 0.0, lm = 0.0;
  if (L < 0.6) { wm = clamp((0.6 - L) / 0.6, 0.0, 1.0) * uOn.x; bm = 0.0; lm = 0.0; }
  else { wm = clamp((L - 0.6) / 0.4, 0.0, 1.0) * uOn.y; bm = 1.0; lm = 2.0; }
  float wf = 0.0, bf = 0.0, lf = 0.0;
  if (uFat.x > 0.0) { wf = uFat.x * uOn.w; bf = 3.0; lf = 4.0; }
  else { wf = uFat.y * uOn.z; bf = 2.0; lf = 3.0; }
  vec4 xm = wm > 0.0 ? X(bm, k, q) : vec4(0.0), xf = wf > 0.0 ? X(bf, k, q) : vec4(0.0);
  p2 = q + wm * xm.zw + wf * xf.zw;
  float L2 = uN + k, Lm = lm * uN + k, Lf = lf * uN + k;
  vec3 c2 = rgbAt(L2, p2);
  if (wm <= 0.0 && wf <= 0.0) return c2;
  vec2 pm = q + (1.0 - wm) * xm.xy + wf * xf.zw, pf = q + (1.0 - wf) * xf.xy + wm * xm.zw;
  vec3 cm = wm > 0.0 ? rgbAt(Lm, pm) : c2, cf = wf > 0.0 ? rgbAt(Lf, pf) : c2;
  vec3 mixed = c2 + wm * (cm - c2) + wf * (cf - c2);
  vec2 s2 = sdAt(L2, p2), sm = wm > 0.0 ? sdAt(Lm, pm) : s2, sf = wf > 0.0 ? sdAt(Lf, pf) : s2;
  vec2 sI = s2 + wm * (sm - s2) + wf * (sf - s2);
  float a = clamp(sI.x * uScale * 2.0 + 0.5, 0.0, 1.0);   // scharf: keine halb durchsichtigen Flächen, wo zwei Umrisse sich aufheben
  vec3 cb = mixed, cg = mixed;
  if (a > 0.0) {                                  // Shortsrand weich, damit er nicht ausfranst
    float as = clamp(sI.y * uScale * 1.5 + 0.5, 0.0, 1.0);
    if (as >= 1.0) cb = bodyCol(2.0, L2, p2, s2, Lm, pm, sm, Lf, pf, sf, wm, wf);
    else if (as <= 0.0) cb = bodyCol(1.0, L2, p2, s2, Lm, pm, sm, Lf, pf, sf, wm, wf);
    else cb = mix(bodyCol(1.0, L2, p2, s2, Lm, pm, sm, Lf, pf, sf, wm, wf), bodyCol(2.0, L2, p2, s2, Lm, pm, sm, Lf, pf, sf, wm, wf), as);
  }
  if (a < 1.0) {                                  // Hintergrund nur aus Stufen, die dort Hintergrund zeigen
    float g2 = max(1.0 - wm - wf, 0.05) * clamp(0.5 - s2.x, 0.0, 1.0);
    float gm = wm * clamp(0.5 - sm.x, 0.0, 1.0), gf = wf * clamp(0.5 - sf.x, 0.0, 1.0);
    float gs = g2 + gm + gf;
    cg = gs > 1e-3 ? (g2 * c2 + gm * cm + gf * cf) / gs : plateAt(q);
  }
  return mix(mixed, mix(cg, cb, a), clamp(max(wm, wf) * 5.0, 0.0, 1.0));   // ganz nahe an einer Stufe: Original
}
// Markierung nach dem Vorbild eines Gemini-Bilds (Muskel in kräftigem Rot, Form und Rillen bleiben sichtbar):
// Helligkeit des Muskels samt verstärkter Feinzeichnung auf einen Verlauf von dunklem Blutrot zu hellem Orangerot
// abbilden. l = Helligkeit, d = Feinzeichnung (Abweichung vom Mittel der Umgebung).
vec3 glowCol(float l, float d) {
  float v = clamp(l + 1.6 * d, 0.0, 1.0);                     // Helligkeit samt betonter Rillen
  vec3 c = vec3(1.0, 0.17, 0.12) * clamp(0.12 + 1.08 * v, 0.0, 1.0);
  return mix(c, vec3(1.0, 0.56, 0.46), smoothstep(0.72, 1.0, v));   // Glanzlichter werden hell orangerot
}
float TW;                                   // Gewicht des Nachbarwinkels (geschärft, siehe main)
vec4 MK(sampler2DArray t, vec2 pa, vec2 pb, float lod) {
  return mix(textureLod(t, vec3(pa, uLa), lod), textureLod(t, vec3(pb, uLb), lod), TW);
}
float lumAt(float layer, vec2 p) { return texture(uY, vec3(p, layer)).r; }
// Markierung nach dem Gemini-Vorbild: Je Winkelbild sagt ein Zuordnungsbogen (1/3 Auflösung, auf Stufe 2), welche
// Stelle des Vorbilds (Atlas) auf diesem Bildpunkt liegt, wie weit es bis zum Muskelrand ist und zu welchem Muskel er
// gehört. Der Randabstand wird aus allen vier Nachbarpunkten gemischt (Punkte eines nicht markierten Muskels zählen
// gespiegelt als außen), so bleibt die Kante auch an der Grenze zweier Muskeln glatt. Die Farbe kommt nur aus
// Nachbarpunkten des markierten Muskels, damit am Übergang nichts verschmiert.
// Liefert xyz = Farbe aus dem Vorbild, w = Abstand zum Rand (innen positiv); g = Gewicht des Muskels (0 = keiner).
float mkLr = 1.0;    // Lichtausgleich: heutiges Licht der Haut / Licht an der Vorbildstelle im Bezugswinkel
float mkA = 1.0;     // Deckkraft: kleine Reste beim Drehen blenden weich aus
float mkT = 1.0;     // Verlässlichkeit der Vorbildstelle: wo das Vorbild stark gedehnt wäre, zählt das eigene Licht des Muskels
vec4 mkAt(float L, vec2 p, out float g) {
  vec2 tp = p * uAImg - 0.5, f = fract(tp);
  ivec2 i0 = ivec2(floor(tp)), mx = ivec2(uAImg) - 1;
  ivec2 ii[4] = ivec2[4](i0, i0 + ivec2(1, 0), i0 + ivec2(0, 1), i0 + ivec2(1, 1));
  float ww[4] = float[4]((1.0 - f.x) * (1.0 - f.y), f.x * (1.0 - f.y), (1.0 - f.x) * f.y, f.x * f.y);
  float wg[9] = float[9](uMkA.x, uMkA.y, uMkA.z, uMkB.x, uMkB.y, uMkB.z, uMkC.x, uMkC.y, uMkC.z);
  vec4 ta[4], tb[4]; float gid[4], sdv[4];
  float sd = 0.0, top = -99.0, gb = 0.0;
  for (int i = 0; i < 4; i++) {
    ivec2 c = clamp(ii[i], ivec2(0), mx);
    ta[i] = texelFetch(uMK, ivec3(c, int(L)), 0); tb[i] = texelFetch(uMK, ivec3(c.x + mx.x + 1, c.y, int(L)), 0);
    gid[i] = floor(tb[i].b * 255.0 + 0.5); sdv[i] = (ta[i].b * 255.0 - 128.0) / 10.0;
    float w = gid[i] > 0.5 ? wg[int(gid[i]) - 1] : 0.0;
    sd += ww[i] * (w > 0.0 || gid[i] < 0.5 ? sdv[i] : -abs(sdv[i]));
    if (w > 0.0 && sdv[i] > top) { top = sdv[i]; gb = gid[i]; }
  }
  g = 0.0;
  if (gb < 0.5) return vec4(0.0, 0.0, 0.0, -99.0);
  g = wg[int(gb) - 1];
  vec2 acc = vec2(0.0), acc2 = vec2(0.0); float ws = 0.0, lr = 0.0, aa = 0.0, wa = 0.0, xw = 0.0, ws2 = 0.0, tt = 0.0;
  for (int i = 0; i < 4; i++) {
    if (abs(gid[i] - gb) > 0.5) continue;
    ivec2 c = clamp(ii[i], ivec2(0), mx);
    vec4 tc = texelFetch(uMK, ivec3(c.x + 2 * (mx.x + 1), c.y, int(L)), 0);
    aa += ww[i] * tc.g; wa += ww[i];
    if (sdv[i] < -5.95) continue;
    float uh = floor(ta[i].r * 255.0 + 0.5), c4 = floor(uh / 32.0);   // obere 3 Bit: Dehnung (0 = Vorbild verlässlich)
    acc += ww[i] * vec2(((uh - 32.0 * c4) * 256.0 + ta[i].g * 255.0) / 4.0, (tb[i].r * 255.0 * 256.0 + tb[i].g * 255.0) / 4.0);
    tt += ww[i] * c4 / 7.0;
    lr += ww[i] * tc.r * 255.0 / 200.0;
    // Überblendung zum Nachbar-Vorbild beim Wechsel (12-Bit-Stelle in halben Pixeln)
    vec3 td = texelFetch(uMK, ivec3(c.x + 3 * (mx.x + 1), c.y, int(L)), 0).rgb * 255.0;
    float lo = floor(td.b + 0.5);
    if (tc.b > 0.0) {
      acc2 += ww[i] * vec2(floor(td.r + 0.5) * 16.0 + floor(lo / 16.0), floor(td.g + 0.5) * 16.0 + mod(lo, 16.0)) * 0.5;
      ws2 += ww[i];
    }
    xw += ww[i] * tc.b;
    ws += ww[i];
  }
  mkA = wa > 0.0 ? aa / wa : 0.0;
  if (ws < 1e-4) return vec4(0.0, 0.0, 0.0, min(sd, -1.0));
  acc /= ws; mkLr = lr / ws; xw /= ws; mkT = 1.0 - tt / ws;
  vec3 tx = texture(uAtlas, acc / uAtlasSize).rgb;
  if (xw > 0.004 && ws2 > 1e-4) tx = mix(tx, texture(uAtlas, acc2 / ws2 / uAtlasSize).rgb, xw);
  return vec4(tx, sd);
}
void main() {
  vec2 fc = uPickMode > 0.5 ? uPick : gl_FragCoord.xy;
  vec2 px = vec2(fc.x, uRes.y - fc.y);
  vec2 ip = (px - uOff) / uScale;
  vec2 q = ip / uImg;
  vec2 qa = q, qb = q;
  if (uT > 0.0) {
    // Bewegung zum Nachbarwinkel (Stufe 2, Viertelauflösung, links A->B, rechts B->A)
    vec2 fu = vec2(clamp(q.x, 0.01, 0.99) * 0.5, q.y);
    vec2 fab = (texture(uF, vec3(fu, uLa)).xy * 255.0 - 128.0) * uFS / uImg;
    vec2 fba = (texture(uF, vec3(fu + vec2(0.5, 0.0), uLa)).xy * 255.0 - 128.0) * uFS / uImg;
    qa = q + uT * fba; qb = q + (1.0 - uT) * fab;
  }
  // Zwischen zwei Winkeln: beide Bilder per Fluss zueinander geschoben, die Farbe wechselt aber rasch in der Mitte
  // statt halb überzublenden (sonst scheinen verdeckte Teile wie der hintere Rücken doppelt durch)
  TW = smoothstep(0.4, 0.6, uT);
  vec2 pa, pb = vec2(0.0);
  vec3 col = TW < 1.0 ? body(uLa, qa, pa) : vec3(0.0);
  if (TW > 0.0) { vec3 cB = body(uLb, qb, pb); col = TW < 1.0 ? mix(col, cB, TW) : cB; if (TW >= 1.0) pa = pb; }
  else pb = pa;
  vec3 a = MK(uM0, pa, pb, 0.0).rgb, b = MK(uM1, pa, pb, 0.0).rgb, c = MK(uM2, pa, pb, 0.0).rgb;
  if (uPickMode > 0.5) {               // Antippen: stärkste Gruppe an dieser Stelle
    float v[9] = float[9](a.r, a.g, a.b, b.r, b.g, b.b, c.r, c.g, c.b);
    float best = 0.0, bi = 0.0;
    for (int i = 0; i < 9; i++) if (v[i] > best) { best = v[i]; bi = float(i + 1); }
    o = vec4(bi / 255.0, best, 0.0, 1.0); return;
  }
  col = clamp(col, 0.0, 1.0);
  vec2 sk = MK(uM3, pa, pb, 0.0).rg;
  float skin = sk.r, cloth = clamp(sk.g - skin, 0.0, 1.0);
  float gm = clamp(dot(a, uGlowA) + dot(b, uGlowB) + dot(c, uGlowC), 0.0, 1.0);
  if (dot(uGlowA, vec3(1.0)) + dot(uGlowB, vec3(1.0)) + dot(uGlowC, vec3(1.0)) > 0.0) {
    // klare Kante an der Muskelgrenze; die Stärke (Übung, Ein- und Ausblenden) wirkt nur auf die Farbe
    float gp = clamp(dot(a, step(0.001, uGlowA)) + dot(b, step(0.001, uGlowB)) + dot(c, step(0.001, uGlowC)), 0.0, 1.0);
    float g = smoothstep(0.3, 0.7, gp) * clamp(gm / max(gp, 1e-3), 0.0, 1.0);
    // Muskel: Helligkeit und Feinzeichnung aus dem Bild (Mittel aus vier Nachbarpunkten im Abstand von 3 px)
    float l = dot(col, vec3(0.299, 0.587, 0.114));
    vec2 h = 3.0 / uImg, pl = TW < 0.5 ? pa : pb;
    float Ll = TW < 0.5 ? uN + uLa : uN + uLb;
    float mean = 0.25 * (lumAt(Ll, pl + vec2(h.x, 0.0)) + lumAt(Ll, pl - vec2(h.x, 0.0)) + lumAt(Ll, pl + vec2(0.0, h.y)) + lumAt(Ll, pl - vec2(0.0, h.y)));
    float onSkin = g * skin;
    col = mix(col, glowCol(l, l - mean), 0.92 * onSkin);
    // Unter den Shorts: der Stoff färbt sich dunkelrot, Falten und Glanz glimmen etwas heller
    float gc = g * cloth;
    col = mix(col, col * vec3(1.7, 0.42, 0.38) + vec3(0.13, 0.008, 0.006) + vec3(0.3, 0.04, 0.03) * min(max(l - 0.12, 0.0), 0.2), 0.85 * gc);
    // schmaler Schein über die Muskelgrenze hinaus (weich gelesene Maske minus scharfe)
    vec3 ha = MK(uM0, pa, pb, 1.8).rgb, hb = MK(uM1, pa, pb, 1.8).rgb, hc = MK(uM2, pa, pb, 1.8).rgb;
    float soft = clamp(dot(ha, uGlowA) + dot(hb, uGlowB) + dot(hc, uGlowC), 0.0, 1.0);
    float ring = clamp(soft * 1.6 - gm, 0.0, 1.0) * (1.0 - 0.6 * cloth) * (1.0 - g);
    col += vec3(0.55, 0.06, 0.04) * ring * uHalo;
  }
  if (dot(uMkA + uMkB + uMkC, vec3(1.0)) > 0.0) {
    float Lm = TW < 0.5 ? uLa : uLb, gw;
    vec2 pm = TW < 0.5 ? pa : pb;
    vec4 mk = mkAt(Lm, pm, gw);
    if (gw > 0.0) {
      // Licht des Avatars an dieser Stelle übernehmen (vorberechnet je Winkelbild)
      float lr = mkLr;
      float k = clamp(gw * 1.2, 0.0, 1.0) * mkA;
      float am = smoothstep(-0.9, 0.9, mk.w) * k;
      vec3 tex = clamp(mk.rgb * lr, 0.0, 1.0);
      if (mkT < 0.999) {
        // Wo das Vorbild für diesen Winkel keine Zeichnung hat (stark gedehnt), färbt sich der Muskel mit seinem
        // eigenen Licht und Relief rot, im gleichen Rot wie das Vorbild
        float l = dot(col, vec3(0.299, 0.587, 0.114));
        vec2 h = 3.0 / uImg; float Ll = uN + Lm;
        float mean = 0.25 * (lumAt(Ll, pm + vec2(h.x, 0.0)) + lumAt(Ll, pm - vec2(h.x, 0.0)) + lumAt(Ll, pm + vec2(0.0, h.y)) + lumAt(Ll, pm - vec2(0.0, h.y)));
        tex = mix(glowCol(l, l - mean), tex, mkT);
      }
      col = mix(col, tex, am);
      // weicher roter Schein knapp über den Rand hinaus
      float og = mk.w < 0.5 ? pow(clamp(1.0 + mk.w / 11.0, 0.0, 1.0), 2.0) * (1.0 - am) * k * uPulse : 0.0;
      float lc = dot(col, vec3(1.0 / 3.0));
      col = col * (1.0 - 0.45 * og) + og * lc * vec3(1.6, 0.42, 0.3) * 0.55;
    }
  }
  // Außerhalb des Bildausschnitts der ruhende Studiohintergrund, zum Rand hin in die Seitenfarbe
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
function program(fs) {
  const p = gl.createProgram();
  gl.attachShader(p, compile(gl.VERTEX_SHADER, VS)); gl.attachShader(p, compile(gl.FRAGMENT_SHADER, fs));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  const U = {};
  for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) {
    const name = gl.getActiveUniform(p, i).name.replace(/\[0\]$/, ''); U[name] = gl.getUniformLocation(p, name);
  }
  return { p, U };
}
const main = program(FS), split = program(FS_SPLIT);
const U = main.U;
const UNITS = ['uY', 'uC', 'uX', 'uM0', 'uM1', 'uM2', 'uM3', 'uF', 'uPlate', 'uA', 'uK', 'uMK', 'uAtlas'];
gl.useProgram(main.p);
UNITS.forEach((n, i) => gl.uniform1i(U[n], i));
gl.bindVertexArray(gl.createVertexArray());
gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);

/* Bilder als ImageBitmap dekodieren (auf der CPU, ohne Rücklesen von der Grafikkarte). Masken und Fluss sind Daten:
   keine Farbraumumrechnung und keine Prämultiplikation. */
async function loadImg(name, data) {
  const r = await fetch('./assets/' + name + '?v=' + M.v);
  if (!r.ok) throw new Error('Bild fehlt: ' + name);
  const blob = await r.blob();
  return createImageBitmap(blob, data ? { premultiplyAlpha: 'none', colorSpaceConversion: 'none' } : { premultiplyAlpha: 'none' });
}
function texParams(target, filter) {
  gl.texParameteri(target, gl.TEXTURE_MIN_FILTER, filter);
  gl.texParameteri(target, gl.TEXTURE_MAG_FILTER, filter === gl.NEAREST ? gl.NEAREST : gl.LINEAR);
  gl.texParameteri(target, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(target, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
}
function arrayTex(fmt, w, h, layers, mip) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D_ARRAY, t);
  gl.texStorage3D(gl.TEXTURE_2D_ARRAY, mip ? Math.floor(Math.log2(Math.max(w, h))) + 1 : 1, fmt, w, h, layers);
  texParams(gl.TEXTURE_2D_ARRAY, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
  return t;
}
/* Kachelbogen (cols Spalten) in die Ebenen first … first+n-1 eines Bildstapels kopieren: der ganze Bogen kommt als
   eine Textur auf die Grafikkarte, die Kacheln werden dort Bildpunkt für Bildpunkt in die Ebenen kopiert (texelFetch,
   ohne Umweg über eine Leinwand und ohne Rücklesen). Masken und Fluss sind Daten: keine Farbraumumrechnung. */
const FS_COPY = `#version 300 es
precision highp float;
uniform sampler2D uSrc;
uniform vec2 uOrg;
uniform float uHalf;
out vec4 o;
void main() {
  ivec2 p = ivec2(uOrg + floor(gl_FragCoord.xy));
  if (uHalf > 0.5) o = vec4(texelFetch(uSrc, p, 0).r, texelFetch(uSrc, p + ivec2(int(uHalf), 0), 0).r, 0.0, 1.0);
  else o = texelFetch(uSrc, p, 0);
}`;
let copy = null;
function sheetInto(t, img, first, n, cols, w, h, tw = w, half = 0) {
  if (!copy) copy = program(FS_COPY);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D_ARRAY, null); gl.bindTexture(gl.TEXTURE_2D, srcTex);
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, img);
  texParams(gl.TEXTURE_2D, gl.NEAREST);
  gl.useProgram(copy.p); gl.uniform1i(copy.U.uSrc, 0); gl.uniform1f(copy.U.uHalf, half);
  gl.bindFramebuffer(gl.FRAMEBUFFER, fbo); gl.viewport(0, 0, w, h);
  for (let i = 0; i < n; i++) {
    gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, t, 0, first + i);
    gl.uniform2f(copy.U.uOrg, (i % cols) * tw, Math.floor(i / cols) * h);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  gl.useProgram(main.p);
}
function tex2D(img) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.BROWSER_DEFAULT_WEBGL);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, img);
  texParams(gl.TEXTURE_2D, gl.LINEAR);
  return t;
}

/* ---------- Bilder laden ---------- */
const T = {};                             // Texturen
let fbo = null, srcTex = null;
function initTextures() {
  const { n, w, h, stages } = M;
  T.Y = arrayTex(gl.R8, w, h, stages * n, false);
  T.C = arrayTex(gl.RG8, w / 2, h / 2, stages * n, false);
  T.X = arrayTex(gl.RGBA8, M.xw * 2, M.xh, XSTAGE.length * n, false);
  T.A = arrayTex(gl.RG8, M.mw, M.mh, stages * n, false);
  T.K = arrayTex(gl.R8, M.mw, M.mh, stages * n, false);
  fbo = gl.createFramebuffer(); srcTex = gl.createTexture();
}
/* Kachelbogen einer Stufe: Bilder first … in Helligkeit und Farbe zerlegen */
function splitSheet(img, first) {
  const { w, h, cols } = M, cnt = Math.min(cols, M.n - first % M.n);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D_ARRAY, null); gl.bindTexture(gl.TEXTURE_2D, srcTex);
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.BROWSER_DEFAULT_WEBGL);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, img);
  texParams(gl.TEXTURE_2D, gl.LINEAR);
  gl.useProgram(split.p);
  gl.uniform1i(split.U.uSrc, 0); gl.uniform2f(split.U.uSrcSize, img.width, img.height);
  gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
  for (let i = 0; i < cnt; i++) {
    gl.uniform2f(split.U.uOrg, (i % cols) * w, Math.floor(i / cols) * h);
    for (const [t, mode, tw, th] of [[T.Y, 0, w, h], [T.C, 1, w / 2, h / 2]]) {
      gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, t, 0, first + i);
      gl.viewport(0, 0, tw, th); gl.uniform1f(split.U.uMode, mode);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
  }
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  gl.useProgram(main.p);
}
async function loadStage(s) {
  const sheets = Math.ceil(M.n / M.cols);
  const jobs = [];
  for (let i = 0; i < sheets; i++) jobs.push(loadImg(`s${s}_${i}.webp`, false).then(im => { splitSheet(im, (s - 1) * M.n + i * M.cols); im.close(); }));
  const xi = XSTAGE.indexOf(s);
  if (xi >= 0) jobs.push(loadImg(`x${s}.webp`, true).then(im => { sheetInto(T.X, im, xi * M.n, M.n, M.cols, M.xw * 2, M.xh); im.close(); }));
  jobs.push(loadImg(`a${s}.webp`, true).then(im => { sheetInto(T.A, im, (s - 1) * M.n, M.n, M.cols, M.mw, M.mh, 2 * M.mw, M.mw); im.close(); }));
  if (xi >= 0) jobs.push(loadImg(`k${s}.webp`, true).then(im => { sheetInto(T.K, im, (s - 1) * M.n, M.n, M.cols, M.mw, M.mh); im.close(); }));
  await Promise.all(jobs);
  stageOn[s] = 1; dirty = true;
  updateHint();
}
async function loadBase() {
  M = await (await fetch('./assets/stufen.json?v=' + Date.now().toString(36).slice(0, 5), { cache: 'no-cache' })).json();
  const max = gl.getParameter(gl.MAX_ARRAY_TEXTURE_LAYERS);
  if (max < M.stages * M.n) throw new Error('Grafikkarte zu klein (' + max + ' Ebenen)');
  initTextures();
  const [m0, m1, m2, m3, fl] = await Promise.all(['m0.webp', 'm1.webp', 'm2.webp', 'm3.webp', 'turn.webp'].map(n => loadImg(n, true)));
  const plate = await loadImg('plate.jpg', false);
  T.M = [m0, m1, m2, m3].map(im => {
    const t = arrayTex(gl.RGBA8, M.mw, M.mh, M.n, true);
    sheetInto(t, im, 0, M.n, M.cols, M.mw, M.mh); gl.bindTexture(gl.TEXTURE_2D_ARRAY, t); gl.generateMipmap(gl.TEXTURE_2D_ARRAY); return t;
  });
  T.F = arrayTex(gl.RGBA8, M.fw * 2, M.fh, M.n, false); sheetInto(T.F, fl, 0, M.n, M.cols, M.fw * 2, M.fh);
  T.plate = tex2D(plate);
  // Markierung nach Gemini-Vorbild (Zuordnungsbogen je Winkelbild und Atlas der Vorbilder)
  T.MK = arrayTex(gl.RGBA8, M.mw * 4, M.mh, M.n, false);
  if (M.mk) {
    const [mk, at] = await Promise.all([loadImg('mk.webp', true), loadImg('mk_atlas.webp', false)]);
    sheetInto(T.MK, mk, 0, M.n, M.cols, M.mw * 4, M.mh); mk.close();
    T.atlas = tex2D(at); at.close();
  } else T.atlas = tex2D(new ImageData(1, 1));
  await loadStage(2);
}

/* ---------- Körper aus den Reglern ---------- */
// Muskelstufe 0 … 1 (0,6 = Stufe 2), je Gruppe verschoben; Fett: Anteil Stufe 5 (wenig) bzw. Stufe 4 (viel)
const musLevel = () => state.muscle / 100;
const groupOff = () => GROUPS.map(g => (state.groups[g] - DEF.group) / 100 * GROUP_SPAN);
function fatW() { const f = (state.fat - DEF.fat) / DEF.fat; return f < 0 ? [-f, 0] : [0, f]; }
/* Benötigte Stufen erst dann laden, wenn ein Regler sie braucht (Stufe 2 ist immer da) */
const pending = {};
function need(s) {
  if (stageOn[s] || pending[s]) return;
  pending[s] = loadStage(s).catch(e => { console.error(e); delete pending[s]; });
  updateHint();
}
function needed() {
  const L = musLevel(), off = groupOff(), lo = Math.min(...off), hi = Math.max(...off);
  if (L + lo < 0.6 - 1e-6) need(1);
  if (L + hi > 0.6 + 1e-6) need(3);
  const [f5, f4] = fatW();
  if (f5 > 0) need(5);
  if (f4 > 0) need(4);
}
const hint = document.getElementById('hint');
function updateHint() { if (hint) hint.hidden = !Object.keys(pending).some(s => !stageOn[s]); }
function applyBody() { needed(); dirty = true; }
// Im Hintergrund nach und nach alle Stufen laden, damit die Regler später sofort reagieren
function preloadAll() {
  let i = 0; const order = [3, 1, 4, 5];
  const next = () => { if (i >= order.length) return; const s = order[i++]; need(s); (pending[s] || Promise.resolve()).then(() => setTimeout(next, 150)); };
  setTimeout(next, 400);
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
const FOCUS = () => (M ? M.focus : [0, 0, 384, 720]);
function fitScale(A, F) { return Math.min((A.x1 - A.x0) / (F[2] - F[0]), (A.y1 - A.y0) / (F[3] - F[1])); }
function clampCam(c, A) {
  const F = FOCUS(), s = fitScale(A, F) * c.z;
  const hw = (A.x1 - A.x0) / 2 / s, hh = (A.y1 - A.y0) / 2 / s;
  const mx = (F[0] + F[2]) / 2, my = (F[1] + F[3]) / 2;
  c.cx = F[2] - F[0] > 2 * hw ? clamp(c.cx, F[0] + hw, F[2] - hw) : mx;
  c.cy = F[3] - F[1] > 2 * hh ? clamp(c.cy, F[1] + hh, F[3] - hh) : my;
}
function resetCam(instant) {
  const F = FOCUS();
  cam.tcx = (F[0] + F[2]) / 2; cam.tcy = (F[1] + F[3]) / 2; cam.tz = 1;
  if (instant) { cam.cx = cam.tcx; cam.cy = cam.tcy; cam.z = 1; }
  dirty = true;
}
function screenMap(c = cam) {     // Bildpixel -> CSS-Pixel
  const A = area(), F = FOCUS(), s = fitScale(A, F) * c.z;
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
   nächsten ganzen Bild ein; dort zeigt jede Stufe ein unverändertes Videobild. */
const PX_PER_FRAME = 4.5;                  // CSS-Pixel Fingerweg je Bild (3,75°)
const NF = () => (M ? M.n : 96);
function turnTo(k) {                       // auf kürzestem Weg zu Bild k drehen
  const n = NF(); turn.vel = 0;
  turn.target = turn.ang + ((((k - turn.ang) % n) + 1.5 * n) % n - n / 2);
  dirty = true;
}
function stepTurn(dt) {
  const n = NF();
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
const frameOf = () => mod(Math.round(turn.ang), NF());

/* ---------- Antippen, Ziehen, Zoomen ---------- */
const pts = new Map();
let gesture = null, lastTap = 0, ready = false;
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
    g.mode = ready && cam.tz < 1.05 ? 'turn' : 'pan';
    if (g.mode === 'turn') { turn.drag = true; turn.target = null; turn.vel = 0; }
  }
  if (g.mode === 'turn') {
    turn.ang -= dx / PX_PER_FRAME;          // nach links ziehen: Vorderseite wandert nach links
    const now = performance.now(); g.hist.push([now, turn.ang]); turn.lastMove = now;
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

/* Antippen: Dieselbe Rechnung wie beim Zeichnen, nur für einen Bildpunkt (Masken nach der Ausrichtung zwischen den
   Stufen). So trifft das Antippen bei jeder Reglerstellung genau das, was leuchten würde. */
let pickFb = null, pickTex = null;
function groupAt(x, y) {
  if (!ready) return null;
  if (!pickFb) {
    pickTex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, pickTex);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, 1, 1);
    pickFb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, pickFb);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, pickTex, 0);
  }
  const k = frameOf();
  draw({ la: k, lb: k, t: 0, pick: [x * dpr, canvas.height - y * dpr] });
  const px = new Uint8Array(4);
  gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  dirty = true;
  return px[0] > 0 && px[1] > 0.45 * 255 ? GROUPS[px[0] - 1] : null;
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
// Knöpfe: Vorne/Schräg/Seite/Hinten drehen den Avatar dorthin
function markView() {
  if (!M) return;
  const k = frameOf();
  document.querySelectorAll('[data-view]').forEach(x => x.classList.toggle('on', M.marks[x.dataset.view] === k));
}
function setView(key) {
  if (!M) return;
  const k = M.marks[key]; if (k === undefined) return;
  turnTo(k); document.querySelectorAll('[data-view]').forEach(x => x.classList.toggle('on', x.dataset.view === key));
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
function resetAll() {
  state.muscle = DEF.muscle; state.fat = DEF.fat; for (const g of GROUPS) state.groups[g] = DEF.group;
  updaters.forEach(u => u()); applyBody();
}
document.getElementById('reset').addEventListener('click', () => { resetAll(); setEx(''); select(null); resetCam(false); });

/* ---------- Zeichnen ---------- */
function resize() {
  dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = Math.round(innerWidth * dpr); canvas.height = Math.round(innerHeight * dpr);
  layoutPanel(); dirty = true;
}
addEventListener('resize', resize);
const v3 = (arr, i) => [arr[i], arr[i + 1], arr[i + 2]];
function draw({ la, lb, t, now = performance.now(), pick = null }) {
  const m = screenMap();
  if (pick) { gl.bindFramebuffer(gl.FRAMEBUFFER, pickFb); gl.viewport(0, 0, 1, 1); }
  else gl.viewport(0, 0, canvas.width, canvas.height);
  gl.useProgram(main.p);
  [T.Y, T.C, T.X, ...T.M, T.F].forEach((tx, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D_ARRAY, tx); });
  gl.activeTexture(gl.TEXTURE8); gl.bindTexture(gl.TEXTURE_2D, T.plate);
  gl.activeTexture(gl.TEXTURE9); gl.bindTexture(gl.TEXTURE_2D_ARRAY, T.A);
  gl.activeTexture(gl.TEXTURE10); gl.bindTexture(gl.TEXTURE_2D_ARRAY, T.K);
  gl.activeTexture(gl.TEXTURE11); gl.bindTexture(gl.TEXTURE_2D_ARRAY, T.MK);
  gl.activeTexture(gl.TEXTURE12); gl.bindTexture(gl.TEXTURE_2D, T.atlas);
  gl.uniform1f(U.uPickMode, pick ? 1 : 0); gl.uniform2f(U.uPick, ...(pick || [0, 0]));
  gl.uniform4f(U.uPlateR, ...M.plate);
  gl.uniform1f(U.uLa, la); gl.uniform1f(U.uLb, lb); gl.uniform1f(U.uT, t);
  gl.uniform1f(U.uN, M.n); gl.uniform1f(U.uXS, M.xs); gl.uniform1f(U.uFS, M.fs);
  gl.uniform2f(U.uRes, canvas.width, canvas.height);
  gl.uniform2f(U.uImg, M.w, M.h);
  gl.uniform2f(U.uAImg, M.mw, M.mh); gl.uniform1f(U.uSK, M.sk || 6);
  gl.uniform1f(U.uFade, 0.063 * M.h);
  gl.uniform1f(U.uScale, m.s * dpr);
  gl.uniform2f(U.uOff, (m.ax - m.cx * m.s) * dpr, (m.ay - m.cy * m.s) * dpr);
  gl.uniform4f(U.uOn, stageOn[1], stageOn[3], stageOn[4], stageOn[5]);
  gl.uniform1f(U.uMus, musLevel());
  const go = groupOff();
  gl.uniform3f(U.uGoA, ...v3(go, 0)); gl.uniform3f(U.uGoB, ...v3(go, 3)); gl.uniform3f(U.uGoC, ...v3(go, 6));
  gl.uniform2f(U.uFat, ...fatW());
  // Leuchten je Übung und für den angetippten Muskel (gleiches Rot), pulsiert leicht
  const ex = EXERCISES[state.ex];
  const pulse = 0.82 + 0.18 * Math.sin(now / 1000 * 2.6);
  const gw = GROUPS.map(g => (ex && ex.w[g] || 0) * glowK);
  if (selShown) { const i = GROUPS.indexOf(selShown); gw[i] = Math.max(gw[i], selK); }
  // Muskeln mit Gemini-Vorbild zeichnet der neue Weg (Textur ruhig, nur der Schein pulsiert), die übrigen wie bisher
  const mkG = (M.mk && M.mk.groups) || [];
  const mw = GROUPS.map((g, i) => mkG.includes(g) ? gw[i] : 0);
  for (let i = 0; i < gw.length; i++) gw[i] *= pulse;
  gl.uniform1f(U.uPulse, pulse);
  for (let i = 0; i < gw.length; i++) if (mw[i] > 0) gw[i] = 0;
  gl.uniform3f(U.uGlowA, ...v3(gw, 0)); gl.uniform3f(U.uGlowB, ...v3(gw, 3)); gl.uniform3f(U.uGlowC, ...v3(gw, 6));
  gl.uniform3f(U.uMkA, ...v3(mw, 0)); gl.uniform3f(U.uMkB, ...v3(mw, 3)); gl.uniform3f(U.uMkC, ...v3(mw, 6));
  gl.uniform2f(U.uAtlasSize, M.mk ? M.mk.aw : 1, M.mk ? M.mk.ah : 1);
  gl.uniform1f(U.uHalo, 0.75);
  gl.uniform3f(U.uBg, ...BG);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
}
function frame(now) {
  const dt = Math.min(0.05, (now - last) / 1000); last = now;
  const gT = state.ex ? 1 : 0, sT = state.sel ? 1 : 0;
  if (state.sel) selShown = state.sel;
  let anim = Math.abs(gT - glowK) > 0.002 || Math.abs(sT - selK) > 0.002 || glowK > 0.002 || selK > 0.002;
  glowK += (gT - glowK) * Math.min(1, dt * 5);
  selK += (sT - selK) * Math.min(1, dt * 8);
  const k = Math.min(1, dt * 10);
  if (Math.abs(cam.tcx - cam.cx) + Math.abs(cam.tcy - cam.cy) > 0.05 || Math.abs(cam.tz - cam.z) > 1e-4) {
    cam.cx += (cam.tcx - cam.cx) * k; cam.cy += (cam.tcy - cam.cy) * k; cam.z += (cam.tz - cam.z) * k; anim = true;
  }
  if (ready && stepTurn(dt)) anim = true;
  const idle = turn.drag && now - (turn.lastMove || 0) > 120;
  if (idle !== !!turn.idle) { turn.idle = idle; dirty = true; }
  if (ready && (dirty || anim)) {
    dirty = false;
    // Drehbilder: A = abgerundetes Bild, B = nächstes, t = Anteil dazwischen. Hält der Finger still, zeigt die
    // Seite das nächste ganze Bild (ein unverändertes Videobild statt einer Zwischenstellung).
    const n = M.n, ang = turn.idle ? Math.round(turn.ang) : turn.ang, a = Math.floor(ang);
    let t = ang - a, la = mod(a, n);
    if (t > 0.999) { la = mod(a + 1, n); t = 0; } else if (t < 1e-3) t = 0;
    draw({ la, lb: t ? mod(la + 1, n) : la, t, now });
  }
  requestAnimationFrame(frame);
}

/* ---------- Start ---------- */
resize();
loadBase().then(() => {
  ready = true; resetCam(true); markView();
  document.getElementById('load').classList.add('done');
  dirty = true; window.__avatarReady = true;
  applyBody(); preloadAll();
}).catch(e => { loadTxt.textContent = 'Fehler beim Laden: ' + e.message; console.error(e); });
requestAnimationFrame(frame);

/* Testzugang für Prüfskripte */
window.__lab = {
  state, turn, turnTo, setView, setEx, select, applyBody, groupAt, toImage, cam, resetCam, frameOf, stageOn,
  get meta() { return M; },
  set(o) {                                   // Regler setzen: { muscle, fat, groups: { Brust: 80, … } }
    if (o.reset) { for (const g of GROUPS) state.groups[g] = DEF.group; state.muscle = DEF.muscle; state.fat = DEF.fat; }
    if (o.muscle !== undefined) state.muscle = o.muscle;
    if (o.fat !== undefined) state.fat = o.fat;
    if (o.groups) Object.assign(state.groups, o.groups);
    updaters.forEach(u => u()); applyBody();
  },
  loaded: () => Promise.all(Object.values(pending)).then(() => ({ ...stageOn })),
  setAngle: a => { turn.ang = a; turn.vel = 0; turn.target = null; turn.drag = false; dirty = true; markView(); },
  toScreen: (x, y) => { const m = screenMap(); return [(x - m.cx) * m.s + m.ax, (y - m.cy) * m.s + m.ay]; },
};

/* Offline: eigener Service Worker nur für diesen Ordner (Scope ./), unabhängig von der App */
if ('serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('./sw.js', { scope: './' }).catch(() => {});
