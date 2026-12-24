/* Avatar-Labor: echter 3D-Avatar im Gemini-Look (Formkurve, Testseite – nicht Teil der App).
   Ein Netz und ein Skelett für alle Körperstufen: 0 schwach, 1 untrainiert, 2 sportlich, 3 sehr muskulös, 4 mehr Körperfett, 5 sehr definiert.
   Form und Haut der Stufen 1 bis 5 stammen aus den Gemini-Drehvideos, Stufe 0 ist aus Stufe 1 weitergerechnet. Die Regler verschieben die Netzpunkte und mischen die Haut:
   Gesamtmuskulatur 0 → 64 → 82 → 100 = Stufe 0 → 1 → 2 → 3 (50 = Durchschnitt), Körperfett 0 → 35 → 100 = Stufe 5 → neutral → 4, Gruppenregler nur an ihrer Muskelgruppe.
   Übungen: Kniebeuge nach einer echten Bewegungsaufnahme (Schleife Bild für Bild), Bankdrücken und Klimmzug über den Weg der Stange bzw. des Körpers mit eigenem Zeitablauf.
   Alle Daten liegen in koerper.json und uebung.json; gestartet wird erst, wenn alles da ist, damit nie ein halb geladener Körper zu sehen ist. */
import * as THREE from 'three';
const $ = i => document.getElementById(i), RAD = Math.PI / 180, clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const GROUPS = ['Brust', 'Rücken', 'Schultern', 'Bizeps', 'Trizeps', 'Beine', 'Po & Beinbeuger', 'Waden', 'Rumpf', 'Nacken', 'Unterarme'], NG = GROUPS.length, REIHE = [9, 2, 0, 1, 3, 4, 10, 8, 6, 5, 7], gLabel = g => (g === 'Rumpf' ? 'Bauch' : g);
const UEBUNG = { bench: [1, 0, .5, 0, .55, 0, 0, 0, 0, 0, 0], squat: [0, 0, 0, 0, 0, 1, .8, 0, 0, 0, 0], pullup: [0, 1, .3, .6, 0, 0, 0, 0, 0, .35, .5] };
const DEF = { muscle: 50, fat: 50, group: 50 }, SPANNE = 60, K1 = 64, K2 = 82;
const state = { muscle: DEF.muscle, fat: DEF.fat, groups: Object.fromEntries(GROUPS.map(g => [g, DEF.group])), ex: '', sel: null };
const PFAD = (document.body.dataset.pfad || '') + 'v13/', GROESSE = {"koerper.json": 3093908, "uebung.json": 3055836, "studio.jpg": 99003, "muskel.webp": 208260, "haut2.webp": 108978, "licht2.webp": 63370, "haut1.webp": 106136, "licht1.webp": 63244, "haut0.webp": 91374, "licht0.webp": 57982, "haut4.webp": 106888, "licht4.webp": 66478};

/* ---------- Laden mit Fortschritt und Auspacken ---------- */
const geholt = {}, stand = () => { const s = Object.values(GROESSE).reduce((a, b) => a + b, 0), h = Object.values(geholt).reduce((a, b) => a + b, 0), p = Math.min(99, Math.round(h / s * 100)); $('loadTxt').textContent = `Avatar wird geladen … ${p} %`; };
async function holen(name, versuch = 0) {
  try {
    const a = await fetch(PFAD + name); if (!a.ok) throw new Error(name + ' ' + a.status); geholt[name] = 0;
    if (!a.body || !a.body.getReader) { const b = await a.blob(); geholt[name] = GROESSE[name] || 0; stand(); return b; }
    const l = a.body.getReader(), t = []; for (;;) { const { done, value } = await l.read(); if (done) break; t.push(value); geholt[name] += value.length; stand(); } return new Blob(t, { type: a.headers.get('content-type') || '' });
  } catch (e) { if (versuch > 2) throw e; await new Promise(f => setTimeout(f, 700 * (versuch + 1))); return holen(name, versuch + 1); }
}
const ausText = s => { if (Uint8Array.fromBase64) return Uint8Array.fromBase64(s); const b = atob(s), a = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); return a; };
const entpacken = async b => new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer());
function netzplan(tri, n) {                                                 // Reihenfolge der Netzpunkte und je Punkt bis zu drei Vorhersagen aus schon bekannten Nachbarn (wie netzpack.py)
  const m = tri.length / 3, g = new Int32Array(n + 1), z = new Int32Array(3 * m), o = new Int32Array(n).fill(-1), F = new Int32Array(n), W = new Int32Array(9 * n).fill(-1); let k = 0;
  for (let i = 0; i < 3 * m; i++) g[tri[i] + 1]++; for (let i = 0; i < n; i++) g[i + 1] += g[i]; const f = g.slice(0, n); for (let t = 0; t < m; t++) for (let e = 0; e < 3; e++) z[f[tri[3 * t + e]]++] = t;
  for (let s = 0; s < n; s++) { if (o[s] >= 0) continue; o[s] = k; F[k++] = s; for (let h = k - 1; h < k; h++) { const u = F[h]; for (let q = g[u]; q < g[u + 1]; q++) for (let e = 0; e < 3; e++) { const w = tri[3 * z[q] + e]; if (o[w] < 0) { o[w] = k; F[k++] = w; } } } }
  for (let h = 0; h < n; h++) { const v = F[h], ov = h; let c = 0;
    for (let q = g[v]; q < g[v + 1]; q++) { const t = z[q]; let i = 0; while (tri[3 * t + i] !== v) i++; const a = tri[3 * t + (i + 1) % 3], b = tri[3 * t + (i + 2) % 3];
      if (o[a] < ov && o[b] < ov && c < 3) for (let p = g[a]; p < g[a + 1]; p++) { const r = z[p]; if (r === t) continue; const x = tri[3 * r], y = tri[3 * r + 1], w = tri[3 * r + 2]; if (x === b || y === b || w === b) { const d = x !== a && x !== b ? x : y !== a && y !== b ? y : w; if (o[d] < ov) { W[9 * h + 3 * c] = a; W[9 * h + 3 * c + 1] = b; W[9 * h + 3 * c + 2] = d; c++; } break; } } }
    if (!c) for (let q = g[v]; q < g[v + 1]; q++) for (let e = 0; e < 3; e++) { const w = tri[3 * z[q] + e]; if (o[w] < ov && c < 3) { let neu = true; for (let j = 0; j < c; j++) if (W[9 * h + 3 * j] === w) neu = false; if (neu) { W[9 * h + 3 * c] = W[9 * h + 3 * c + 1] = W[9 * h + 3 * c + 2] = w; c++; } } } }
  return { F, W };
}
const PLAN = {}, TYP = { i1: Int8Array, i2: Int16Array, u1: Uint8Array, u2: Uint16Array, f4: Float32Array };
async function auspacken(name, blob) {
  const P = JSON.parse(await (blob || await holen(name)).text()), roh = await entpacken(ausText(P.daten)), A = {}; P.daten = null; let o = 0;
  for (const [was, art, netz, n, m, e, typ, fein] of P.liste) {
    if (art === 'n' || art === 'f') PLAN[netz] ??= netz === 'netz' ? netzplan(A.idx.map(i => A.von[i]), n) : netzplan(A.hi, n);
    const a = new TYP[typ](n * m), q = n * m, D = new Int32Array(n), modal = m > 3 && m % 3 === 0 && /form$|^hc$|^hsc/.test(was), f = fein || 1, { F, W } = PLAN[netz] || {};
    for (let c = 0; c < m; c++) { const b = o + c * n, ziel = modal ? (c / 3 | 0) * 3 * n + c % 3 : c, st = modal ? 3 : m; let vor = 0;
      for (let h = 0; h < n; h++) { let z = roh[b + h]; if (e > 1) z += roh[b + q + h] * 256; if (e > 2) z += roh[b + 2 * q + h] * 65536; z = z & 1 ? -(z + 1) / 2 : z / 2; let v = h;
        if (art === 'd') z = vor += z; else if (art !== 'r') { v = F[h]; if (art === 'n') { const k = 9 * h; if (W[k] >= 0) { let s = D[W[k]] + D[W[k + 1]] - D[W[k + 2]]; if (W[k + 3] >= 0) { s += D[W[k + 3]] + D[W[k + 4]] - D[W[k + 5]]; if (W[k + 6] >= 0) { s += D[W[k + 6]] + D[W[k + 7]] - D[W[k + 8]]; s = Math.floor(s / 3 + .5); } else s = Math.floor(s / 2 + .5); } z += s; } D[v] = z; } }
        a[ziel + st * v] = z * f; } }
    o += e * q; A[was] = a; }
  return { K: P.kopf, A };
}
const [KO, UEROH, ...BILD] = await Promise.all(['koerper.json', 'uebung.json', 'studio.jpg', 'muskel.webp', 'haut2.webp', 'licht2.webp', 'haut1.webp', 'licht1.webp', 'haut0.webp', 'licht0.webp', 'haut4.webp', 'licht4.webp'].map((n, i) => i ? holen(n) : auspacken(n)));

/* ---------- Körper: Punkte der Stufe 2 und Verschiebung zu den Stufen 1, 3, 4, 5 ---------- */
const J = KO.K.J, A = KO.A, { nu, nv, nt, nb, hn, ht, K, KS } = J, TU = KO.K.tuch, UB0 = await auspacken('uebung.json', UEROH); TU.q = TU.q.map(x => x.flat()); TU.o = TU.o.map(x => x.flat());
let UE = null;
const { q16, gm, fl, feld, von, idx } = A, uv = new Uint16Array(nv * 2), ski = new Uint8Array(nv * 4), wgt = new Uint8Array(nv * 4), erst = new Int32Array(nu).fill(-1);
for (let i = nv - 1; i >= 0; i--) erst[von[i]] = i; for (let i = 0, d = 0; i < nv; i++) { const u = von[i], z = erst[u] === i ? A.uv : A.uv2, k = erst[u] === i ? u : d++; uv[2 * i] = z[2 * k]; uv[2 * i + 1] = z[2 * k + 1]; for (let c = 0; c < 4; c++) { ski[4 * i + c] = A.ski[4 * u + c]; wgt[4 * i + c] = A.wgt[4 * u + c]; } }
const x2 = new Float32Array(nu * 3), xu = new Float32Array(nu * 3), nn = new Float32Array(nu * 3), wu = new Float32Array(nu * 3), idu = Uint16Array.from(idx, i => von[i]);
for (let i = 0; i < nu * 3; i++) x2[i] = J.lo[i % 3] + q16[i] / 65535 * (J.hi[i % 3] - J.lo[i % 3]);
const pos = new Float32Array(nv * 3), nor = new Float32Array(nv * 3), stu = new Float32Array(nv * 3), fest = new Uint8Array(nv * 4);
const geo = new THREE.BufferGeometry(), at = (g, n, a, s, norm) => (g.setAttribute(n, new THREE.BufferAttribute(a, s, norm)), g.getAttribute(n));
const bP = at(geo, 'position', pos, 3), bN = at(geo, 'normal', nor, 3), bS = at(geo, 'stu', stu, 3); at(geo, 'uv', uv, 2, true);
for (let i = 0; i < nv; i++) { const u = 4 * von[i]; fest[4 * i] = fl[u + 1]; fest[4 * i + 1] = fl[u + 2]; fest[4 * i + 2] = 170; fest[4 * i + 3] = fl[u + 3]; } const bF = at(geo, 'fest', fest, 4, true);   // unter der Hose, Becken, Verdeckung in der Übung, Aufhellung
at(geo, 'skinIndex', ski, 4); at(geo, 'skinWeight', wgt, 4, true); geo.setIndex(new THREE.BufferAttribute(idx, 1));

/* Randfelder der Muskelgruppen je Netzpunkt (> .5 innen, < .5 außen): im Punktschader nachgeschlagen, dadurch gibt es zwischen zwei Gruppen keine Mischwerte */
const GB = 1024, gt = new Uint8Array(GB * Math.ceil(nv * 3 / GB) * 4); for (let i = 0; i < nv; i++) for (let g = 0; g < NG; g++) gt[12 * i + g] = feld[NG * von[i] + g];
const tG = new THREE.DataTexture(gt, GB, gt.length / GB / 4, THREE.RGBAFormat, THREE.UnsignedByteType); tG.needsUpdate = true;

/* Anteile der Stufen: 0, 1, 2 = Stufe 0, 1, 3 (je Punkt), 3 = Stufe 4, 4 = Stufe 5 (überall gleich); der Rest ist Stufe 2 */
const GW = [0, 0, 0, 0, 0], NS = 5;
function anteil(l, z, o) { l = clamp(l, 0, 100); z[o] = clamp(1 - l / K1, 0, 1); z[o + 1] = l < K1 ? l / K1 : clamp((K2 - l) / (K2 - K1), 0, 1); z[o + 2] = clamp((l - K2) / (100 - K2), 0, 1); }
function anteile(maske, n, ziel) {
  const off = GROUPS.map(g => (state.groups[g] - DEF.group) / DEF.group * SPANNE), an = off.some(o => o);
  for (let i = 0; i < n; i++) { let l = state.muscle; if (an) for (let g = 0; g < NG; g++) l += off[g] * maske[NG * i + g] / 255; anteil(l, ziel, 3 * i); }
}
function gesamt() {
  const l = state.muscle, f = state.fat, u = l < K1 ? l / K1 : 1 + (l - K1) / (K2 - K1); anteil(l, GW, 0);
  GW[3] = f < 35 ? 0 : f < 50 ? .25 * (f - 35) / 15 : .25 + 1.65 * (f - 50) / 50; GW[4] = clamp((35 - f) / 35, 0, 1) * (.25 + .75 * clamp(u / 2, 0, 1));   // ein schwacher Körper wird durch wenig Fett dünn, nicht muskulös
}
const LEER = {};                                                           // Schlüsselhaltungen: Verschiebung und Flächenrichtung je Netzpunkt, erst bei Bedarf gerechnet
function gelenkDaten(g, name) {                                             // wenige Grundformen, daraus jede Schlüsselhaltung und Körperstufe
  const D = UB0.A; g.form = D[name + '.form']; const da = D[name + '.da'], ob = D.oben; g.koef = new Float32Array(g.koef); g.n = g.s.length; g.idx = []; for (let v = 0; v < nu; v++) if (da[v]) g.idx.push(v); g.idx = Uint16Array.from(g.idx); g.ort = g.quat.map((q, j) => kette(q, g.p[j]));
  const t = []; for (let i = 0; i < nt * 3; i += 3) if (da[idu[i]] || da[idu[i + 1]] || da[idu[i + 2]]) t.push(idu[i], idu[i + 1], idu[i + 2]); g.tri = Uint16Array.from(t); g.pkt = Uint16Array.from(new Set(t));
  g.naht = [[], []]; for (let i = 0; i < nv; i++) if (da[von[i]]) g.naht[ob[von[i]] ? 1 : 0].push(i); g.naht = g.naht.map(x => Uint16Array.from(x)); g.beuge = D[name + '.beuge']; { const w = new Uint8Array(nu); for (const u of g.pkt) for (let j = 0; j < g.n; j++) if (g.beuge[u * g.n + j] > 1) w[u] = 1; const tb = []; for (let i = 0; i < g.tri.length; i += 3) if (w[g.tri[i]] || w[g.tri[i + 1]] || w[g.tri[i + 2]]) tb.push(g.tri[i], g.tri[i + 1], g.tri[i + 2]); g.triB = Uint16Array.from(tb); g.pktB = Uint16Array.from(new Set(tb)); } g.taste = g.s.map(() => ({ k: new Int16Array(nv * 3), n: new Int8Array(nv * 3), alt: true, nr: 0 })); return g;
}
function kette(q, p) {                                                      // Gelenkorte aus den Drehungen (Welt) und dem Ort des Beckens
  const o = new Float32Array(nb * 3); for (let i = 0; i < nb; i++) { const e = J.eltern[i]; if (i === J.becken || e < 0) { for (let c = 0; c < 3; c++) o[3 * i + c] = i === J.becken ? p[c] : J.bind[3 * i + c]; continue; }
    qa.set(q[4 * e], q[4 * e + 1], q[4 * e + 2], q[4 * e + 3]).normalize(); tv.set(J.bind[3 * i] - J.bind[3 * e], J.bind[3 * i + 1] - J.bind[3 * e + 1], J.bind[3 * i + 2] - J.bind[3 * e + 2]).applyQuaternion(qa); o[3 * i] = o[3 * e] + tv.x; o[3 * i + 1] = o[3 * e + 1] + tv.y; o[3 * i + 2] = o[3 * e + 2] + tv.z; }
  return o;
}
let tastNr = 0; const gY = new Float32Array(nu * 3), gN = new Float32Array(nu * 3), gM = new Float32Array(nu * 3), gC = new Float32Array(nu * 3), gA = new Float32Array(nu * 3), gB = new Float32Array(nu * 3), GMAX = 60;
function gelenkTaste(g, j) {
  const T = g.taste[j]; if (!T.alt) return; T.alt = false; T.nr = ++tastNr; const m = g.idx.length, R = g.r, k0 = g.koef, L = g.n * R, o = j * R, f3 = GW[3] / 1.5, c = new Float32Array(R), M = new Float32Array(nb * 9);
  for (let i = 0; i < nb; i++) { qa.fromArray(g.quat[j], 4 * i).normalize(); const e = m4.makeRotationFromQuaternion(qa).elements, z = 9 * i; M[z] = e[0]; M[z + 1] = e[4]; M[z + 2] = e[8]; M[z + 3] = e[1]; M[z + 4] = e[5]; M[z + 5] = e[9]; M[z + 6] = e[2]; M[z + 7] = e[6]; M[z + 8] = e[10]; }
  gC.fill(0);
  for (let r = 0; r < R; r++) { const a = k0[o + r], b0 = k0[L + o + r], b1 = k0[2 * L + o + r], b3 = k0[3 * L + o + r], ft = f3 * k0[4 * L + o + r], Q = g.form, z = r * 3 * nu; for (let i = 0; i < m; i++) { const v = 3 * g.idx[i], q = a + wu[v] * b0 + wu[v + 1] * b1 + wu[v + 2] * b3 + ft, p = z + v; gC[v] += q * Q[p]; gC[v + 1] += q * Q[p + 1]; gC[v + 2] += q * Q[p + 2]; } }
  // Fläche in dieser Haltung: Knochenverformung und Verschiebung, daraus die Flächenrichtung
  const P = g.ort; for (const u of g.pkt) { const v = 3 * u, e = 4 * erst[u], h = 9 * ski[e], X = xu[v], Y = xu[v + 1], Z = xu[v + 2], a = nn[v], b = nn[v + 1], d = nn[v + 2]; let x = 0, y = 0, z = 0, na = 0, nb_ = 0, nc = 0;
    for (let q = 0; q < 4; q++) { const w = wgt[e + q] / 255; if (!w) continue; const B = ski[e + q], n = 9 * B, l = 3 * B, X0 = X - J.bind[l], Y0 = Y - J.bind[l + 1], Z0 = Z - J.bind[l + 2]; x += w * (M[n] * X0 + M[n + 1] * Y0 + M[n + 2] * Z0 + P[j][l]); y += w * (M[n + 3] * X0 + M[n + 4] * Y0 + M[n + 5] * Z0 + P[j][l + 1]); z += w * (M[n + 6] * X0 + M[n + 7] * Y0 + M[n + 8] * Z0 + P[j][l + 2]);
      na += w * (M[n] * a + M[n + 1] * b + M[n + 2] * d); nb_ += w * (M[n + 3] * a + M[n + 4] * b + M[n + 5] * d); nc += w * (M[n + 6] * a + M[n + 7] * b + M[n + 8] * d); }
    const cx = gC[v], cy = gC[v + 1], cz = gC[v + 2]; gY[v] = x + M[h] * cx + M[h + 1] * cy + M[h + 2] * cz; gY[v + 1] = y + M[h + 3] * cx + M[h + 4] * cy + M[h + 5] * cz; gY[v + 2] = z + M[h + 6] * cx + M[h + 7] * cy + M[h + 8] * cz; gM[v] = na; gM[v + 1] = nb_; gM[v + 2] = nc; gN[v] = gN[v + 1] = gN[v + 2] = 0; }
  const t = g.tri; for (let f = 0; f < t.length; f += 3) { const i = t[f] * 3, l = t[f + 1] * 3, k = t[f + 2] * 3, ax = gY[l] - gY[i], ay = gY[l + 1] - gY[i + 1], az = gY[l + 2] - gY[i + 2], bx = gY[k] - gY[i], by = gY[k + 1] - gY[i + 1], bz = gY[k + 2] - gY[i + 2], x = ay * bz - az * by, y = az * bx - ax * bz, z = ax * by - ay * bx;
    gN[i] += x; gN[i + 1] += y; gN[i + 2] += z; gN[l] += x; gN[l + 1] += y; gN[l + 2] += z; gN[k] += x; gN[k + 1] += y; gN[k + 2] += z; }
  // am gebeugten Gelenk greifen Kniescheibe, Sehnen und Muskelränder das weiche Licht stärker: Abweichung von der geglätteten Fläche wird betont
  for (const u of g.pktB) { const v = 3 * u, l = 1 / (Math.sqrt(gN[v] * gN[v] + gN[v + 1] * gN[v + 1] + gN[v + 2] * gN[v + 2]) || 1); gA[v] = gN[v] *= l; gA[v + 1] = gN[v + 1] *= l; gA[v + 2] = gN[v + 2] *= l; }
  const tB = g.triB; let S0 = gA, S1 = gB; for (let r = 0; r < 12; r++) { for (const u of g.pktB) { const v = 3 * u; S1[v] = S1[v + 1] = S1[v + 2] = 0; }
    for (let f = 0; f < tB.length; f += 3) { const i = tB[f] * 3, l = tB[f + 1] * 3, k = tB[f + 2] * 3; for (let q = 0; q < 3; q++) { const m_ = S0[i + q] + S0[l + q] + S0[k + q]; S1[i + q] += m_; S1[l + q] += m_; S1[k + q] += m_; } }
    for (const u of g.pktB) { const v = 3 * u, l = 1 / (Math.sqrt(S1[v] * S1[v] + S1[v + 1] * S1[v + 1] + S1[v + 2] * S1[v + 2]) || 1); S1[v] *= l; S1[v + 1] *= l; S1[v + 2] *= l; } [S0, S1] = [S1, S0]; }
  for (const u of g.pktB) { const v = 3 * u, b = (UB0.A.oben[u] ? 1.15 : .7) * Math.min(g.beuge[u * g.n + j] / 45, 1); if (b > 0) for (let q = 0; q < 3; q++) gN[v + q] += b * (gN[v + q] - S0[v + q]); }
  const K = T.k, N = T.n, fk = 32767 / GMAX;
  for (const Z of g.naht) for (let i = 0; i < Z.length; i++) { const p = 4 * Z[i], P3 = 3 * Z[i], v = 3 * von[Z[i]], x = gC[v], y = gC[v + 1], z = gC[v + 2], h = 9 * ski[p], l = 1 / (Math.sqrt(gN[v] * gN[v] + gN[v + 1] * gN[v + 1] + gN[v + 2] * gN[v + 2]) || 1), g0 = Math.min(Math.max(Math.abs(x), Math.abs(y), Math.abs(z)) / .15, 1) * (1 - fest[p + 1] / 255) * 63.5, dx = gN[v] * l - gM[v], dy = gN[v + 1] * l - gM[v + 1], dz = gN[v + 2] * l - gM[v + 2];
    K[P3] = clamp(x * fk, -32767, 32767); K[P3 + 1] = clamp(y * fk, -32767, 32767); K[P3 + 2] = clamp(z * fk, -32767, 32767); N[P3] = clamp((M[h] * dx + M[h + 3] * dy + M[h + 6] * dz) * g0, -127, 127); N[P3 + 1] = clamp((M[h + 1] * dx + M[h + 4] * dy + M[h + 7] * dz) * g0, -127, 127); N[P3 + 2] = clamp((M[h + 2] * dx + M[h + 5] * dy + M[h + 8] * dz) * g0, -127, 127); }
}
/* Zwei Fächer im Punktspeicher: Haltung j liegt in Fach j & 1. Beine und Arme haben eigene Wege (sb, sa), weil die Arme mit Verzögerung nachschwingen */
const FACH = [0, 1].map(i => ({ k: at(geo, 'k' + i, new Int16Array(nv * 4), 4, true), n: at(geo, 'n' + i, new Int8Array(nv * 4), 4, true), nr: [-1, -1] })); let gAkt = null;
function gelenke(g, sb, sa = sb) {
  if (gAkt !== g) { gAkt = g; for (const F of FACH) { F.k.array.fill(0); F.n.array.fill(0); F.nr = [-1, -1]; F.k.needsUpdate = F.n.needsUpdate = true; } if (g) for (const F of FACH) for (const i of g.naht[1]) F.k.array[4 * i + 3] = 32767; } if (!g) { KW.value.set(0, 0, 0, 0); return; }
  [sb, sa].forEach((s, c) => { let i = 0; while (i < g.n - 2 && s > g.s[i + 1]) i++; const u = clamp((s - g.s[i]) / (g.s[i + 1] - g.s[i]), 0, 1), w = [1 - u, u];
    for (const j of [i, i + 1]) { const F = FACH[j & 1]; KW.value.setComponent(2 * c + (j & 1), w[j - i]); gelenkTaste(g, j); const T = g.taste[j]; if (F.nr[c] === T.nr) continue; F.nr[c] = T.nr; const Z = g.naht[c], K = F.k.array, N = F.n.array; for (let q = 0; q < Z.length; q++) { const a = 4 * Z[q], b = 3 * Z[q]; K[a] = T.k[b]; K[a + 1] = T.k[b + 1]; K[a + 2] = T.k[b + 2]; N[a] = T.n[b]; N[a + 1] = T.n[b + 1]; N[a + 2] = T.n[b + 2]; N[a + 3] = g.beuge[von[Z[q]] * g.n + j] * 2; } F.k.needsUpdate = F.n.needsUpdate = true; } });
}
const gelenkVorrat = () => { for (const e of zeig ? [zeig] : ['squat', 'bench', 'pullup']) { const g = UE[e].gelenk, j = g.taste.findIndex(t => t.alt); if (j >= 0) return gelenkTaste(g, j); } };      // Haltungen nach und nach im Voraus, je Bild eine
function korrektur(qp) {                                                    // Zusatz dreht sich oben mit dem Becken, unten mit dem Oberschenkel
  const ql = bones[J.schenkel[0]].quaternion, qr = bones[J.schenkel[1]].quaternion, rel = zeig ? qa.copy(bones[J.becken].quaternion).invert() : null;
  for (let i = 0; i < hn * 3; i += 3) { const u = clamp((hr[i + 1] - 235) / 75, 0, 1), o = u * u * (3 - 2 * u); kv.set(hkor[i], hkor[i + 1], hkor[i + 2]); if (o < 1) { kw_.copy(kv).applyQuaternion(hr[i] > 0 ? ql : qr); if (rel) kw_.applyQuaternion(rel); } if (!zeig) kv.applyQuaternion(qp); if (o < 1) kv.lerp(kw_, 1 - o); hp[i] += kv.x; hp[i + 1] += kv.y; hp[i + 2] += kv.z; }
}
function armlinie() {                                                       // Übung: Arme und Hände auf die Knochenlinie rücken, damit die Hände die Stange umschließen
  const { armt, armf, armkurve, nt: n } = UE; for (let i = 0; i < nu; i++) { const f = armf[i] / 255; if (!f) continue; const t = armt[i] / 255 * (n - 1), a = Math.min(t | 0, n - 2), u = t - a, s0 = x2[3 * i] < 0 ? 3 * n : 0;
    for (let s = 0; s < NS; s++) { const w = (s < 3 ? wu[3 * i + s] : GW[s]) * f; if (!w) continue; const K = armkurve[s], o = s0 + 3 * a; for (let c = 0; c < 3; c++) xu[3 * i + c] -= w * (K[o + c] * (1 - u) + K[o + 3 + c] * u); } }
}
function korglatt() {                                                       // nur am Bund und weich verteilt
  const s = new Float32Array(hn * 3); for (let n = 0; n < 9; n++) { s.fill(0); for (let f = 0; f < ht * 3; f += 3) { const a = hi[f] * 3, b = hi[f + 1] * 3, d = hi[f + 2] * 3; for (let c = 0; c < 3; c++) { const t = hkor[a + c] + hkor[b + c] + hkor[d + c]; s[a + c] += t; s[b + c] += t; s[d + c] += t; } } for (let i = 0; i < hn * 3; i++) hkor[i] = s[i] / (1.5 * grad[i / 3 | 0]); }
}
function koerper() {
  xu.set(x2);
  if (S) { gesamt(); anteile(gm, nu, wu); const [s0, s1, s3, s4, s5, sd] = S.ds.map(a => a / 32767), a4 = GW[3] * s4, a5 = GW[4] * s5, af = Math.min(GW[3], 1) * sd, [d0, d1, d3, d4, d5, dd] = S.dst;
    for (let i = 0; i < nu; i++) { const z = wu[3 * i] * s0, a = wu[3 * i + 1] * s1, b = wu[3 * i + 2] * s3, e = af * (1 - wu[3 * i] - wu[3 * i + 1]); for (let k = 3 * i; k < 3 * i + 3; k++) xu[k] += z * d0[k] + a * d1[k] + b * d3[k] + a4 * d4[k] + e * dd[k] + a5 * d5[k]; } if (zeig) armlinie(); }
  nn.fill(0);
  for (let t = 0; t < nt * 3; t += 3) {
    const i = idu[t] * 3, j = idu[t + 1] * 3, k = idu[t + 2] * 3, ax = xu[j] - xu[i], ay = xu[j + 1] - xu[i + 1], az = xu[j + 2] - xu[i + 2], bx = xu[k] - xu[i], by = xu[k + 1] - xu[i + 1], bz = xu[k + 2] - xu[i + 2], x = ay * bz - az * by, y = az * bx - ax * bz, z = ax * by - ay * bx;
    nn[i] += x; nn[i + 1] += y; nn[i + 2] += z; nn[j] += x; nn[j + 1] += y; nn[j + 2] += z; nn[k] += x; nn[k + 1] += y; nn[k + 2] += z;
  }
  for (let i = 0; i < nu * 3; i += 3) { const l = 1 / (Math.sqrt(nn[i] * nn[i] + nn[i + 1] * nn[i + 1] + nn[i + 2] * nn[i + 2]) || 1), e = fl[i / 3 * 4] / 255 * 1.8; for (let c = 0; c < 3; c++) { nn[i + c] *= l; xu[i + c] -= nn[i + c] * e; } }   // unter der Hose etwas nach innen
  for (let i = 0; i < nv; i++) { const u = von[i] * 3, v = 3 * i; pos[v] = xu[u]; pos[v + 1] = xu[u + 1]; pos[v + 2] = xu[u + 2]; nor[v] = nn[u]; nor[v + 1] = nn[u + 1]; nor[v + 2] = nn[u + 2]; stu[v] = wu[u]; stu[v + 1] = wu[u + 1]; stu[v + 2] = wu[u + 2]; }
  bP.needsUpdate = bN.needsUpdate = bS.needsUpdate = true;
  // Stoff: Unterschied der Stufen zur Stufe 2, je Stoffpunkt gewichtet
  if (S) anteile(hgm, hn, hw);
  korr = !!S && GW[3] > 0; if (korr) { const sd = S.ds[5] / 32767 / 3, dd = S.dst[5], g = Math.min(GW[3], 1); hkor.fill(0); for (let i = 0; i < hn * 3; i++) { const b = hnah[i], w = (g * (1 - wu[3 * b] - wu[3 * b + 1]) - g) * sd * clamp((hr[(i / 3 | 0) * 3 + 1] - 292) / 42, 0, 1), v = (GW[3] - g) * S.ds[3] / 32767 / 3, o = (i / 3 | 0) * 3; for (let c = 0; c < 3; c++) hkor[o + c] += w * dd[3 * b + c] + v * S.dst[3][3 * b + c]; } korglatt(); }   // Bund folgt dem Bauch, wenn der Körper ruhiger geformt ist als Stufe 4
  if (S) S.hst.forEach((S, s) => {
    let da = false; const g = s < 3 ? null : Math.min(GW[s], 1); for (let i = 0; i < hn && !da; i++) da = (s < 3 ? hw[3 * i + s] : g) > 1e-4;
    S.an = da; if (!da) return; const N3 = hn * 3;
    for (let i = 0; i < N3; i++) { const w = s < 3 ? hw[3 * (i / 3 | 0) + s] : g; S.mw[i] = S.m[i] * w; for (let k = 0; k < KS; k++) S.cw[k * N3 + i] = S.c[k * N3 + i] * w; }
  });
  for (let i = 0; i < hn; i++) for (let c = 0; c < 2; c++) { const o = 2 * i + c, b = hao[o], A = S && S.hao; if (zeig) { ha[o] = UE[zeig].hao[i]; continue; } let v = b; if (A) for (let s = 0; s < NS; s++) v += (s < 3 ? hw[3 * i + s] : Math.min(GW[s], 1)) * A[s][o]; ha[o] = clamp(v, 0, 255); }
  for (const e of ['squat', 'bench', 'pullup']) for (const t of UE[e].gelenk.taste) t.alt = true;
  if (UE) { const F = UE.farbe, w = GW.map(x => Math.min(x, 1)), k = 1 / Math.max(1, w.reduce((a, b) => a + b, 0) * .8), l = c => { const b = Math.log(F[0][c]); let v = b; for (let s = 0; s < NS; s++) v += k * w[s] * (Math.log(F[s + 1][c]) - b); return Math.exp(v); }; SAU.value.set(l(0), l(1), l(2)); }
  aA.needsUpdate = true; hautNeu = hoseNeu = true; bild = [-1, -1, -1];
}

/* ---------- Bewegung (Knochen je Bild) ---------- */
const kinder = J.arme.map(a => { const r = [a]; for (let i = 0; i < nb; i++) if (i !== a && r.includes(J.eltern[i])) r.push(i); return r; });

/* ---------- Hose ---------- */
const { hr, hz, hgm, hnah, hi, hm, hc, hao } = A;
const hp = new Float32Array(hn * 3), hnm = new Float32Array(hn * 3), hf = new Float32Array(hn), ha = new Uint8Array(hn * 2), hw = new Float32Array(hn * 3), hkor = new Float32Array(hn * 3); let korr = false; const kv = new THREE.Vector3(), kw_ = new THREE.Vector3(), hg = new THREE.BufferGeometry();
const aP = at(hg, 'position', hp, 3), aN = at(hg, 'normal', hnm, 3), aF = at(hg, 'falte', hf, 1), aA = at(hg, 'offen2', ha, 2, true); at(hg, 'ruhe', hr, 3); at(hg, 'zone', hz, 4); hg.setIndex(new THREE.BufferAttribute(hi, 1));
for (const a of [aP, aN, aF, bP, bN, bS]) a.setUsage(THREE.DynamicDrawUsage);
const hoP = new Float32Array(hn), hoL = new Float32Array(hn); for (let i = 0; i < hn; i++) { let u = clamp((hr[3 * i + 1] - 235) / 75, 0, 1); hoP[i] = u * u * (3 - 2 * u); u = clamp((hr[3 * i] + 10) / 20, 0, 1); hoL[i] = u * u * (3 - 2 * u); }     // Anteil Becken, Anteil linker Oberschenkel
let hoseNeu = true; const grad = new Float32Array(hn); for (const i of hi) grad[i] += 2;
function hose(s) {                                                         // Stoff zur Tiefe s, danach an die wirkliche Haltung von Becken und Oberschenkeln angelegt
  let a = 0; while (a < TU.s.length - 2 && s > TU.s[a + 1]) a++; const b = a + 1, t = clamp((s - TU.s[a]) / (TU.s[b] - TU.s[a]), 0, 1), N3 = hn * 3; hp.set(hm);
  for (let k = 0; k < K; k++) { const c = TU.koef[a][k] * (1 - t) + TU.koef[b][k] * t, o = k * N3; if (Math.abs(c) < 1e-7) continue; for (let i = 0; i < N3; i++) hp[i] += hc[o + i] * c; }
  S.hst.forEach((h, e) => { if (!h.an) return; for (let i = 0; i < N3; i++) hp[i] += h.mw[i]; for (let k = 0; k < KS; k++) { const c = S.koef[e][a][k] * (1 - t) + S.koef[e][b][k] * t, o = k * N3; if (Math.abs(c) > 1e-7) for (let i = 0; i < N3; i++) hp[i] += h.cw[o + i] * c; } });
  [J.becken, ...J.schenkel].forEach((B, k) => { qa.fromArray(TU.q[a], 4 * k).normalize(); qb.fromArray(TU.q[b], 4 * k).normalize(); qa.slerp(qb, t).invert().premultiply(bones[B].quaternion); tv.set(-(TU.o[a][3 * k] * (1 - t) + TU.o[b][3 * k] * t), -(TU.o[a][3 * k + 1] * (1 - t) + TU.o[b][3 * k + 1] * t), -(TU.o[a][3 * k + 2] * (1 - t) + TU.o[b][3 * k + 2] * t)).applyQuaternion(qa).add(bones[B].position); HM[k].makeRotationFromQuaternion(qa).setPosition(tv); });
  anlegenAn(HM[0], HM[1], HM[2]); if (korr) korrektur(bones[J.becken].quaternion); stoffflaeche();
}
const HM = [0, 1, 2].map(() => new THREE.Matrix4());
function anlegenAn(P, L, Q) {                                               // Stoffpunkte: oben mit dem Becken, unten mit den Oberschenkeln
  const p = P.elements, l = L.elements, r = Q.elements, m = new Float64Array(12); for (let i = 0; i < hn; i++) { const a = hoP[i], b = (1 - a) * hoL[i], c = 1 - a - b, v = 3 * i, x = hp[v], y = hp[v + 1], z = hp[v + 2]; for (let k = 0; k < 12; k++) m[k] = a * p[KK[k]] + b * l[KK[k]] + c * r[KK[k]]; hp[v] = m[0] * x + m[1] * y + m[2] * z + m[3]; hp[v + 1] = m[4] * x + m[5] * y + m[6] * z + m[7]; hp[v + 2] = m[8] * x + m[9] * y + m[10] * z + m[11]; }
}
const KK = [0, 4, 8, 12, 1, 5, 9, 13, 2, 6, 10, 14];
function stoffflaeche() {                                                    // Normalen und Falten des Stoffs
  hnm.fill(0); hf.fill(0);
  for (let f = 0; f < ht * 3; f += 3) {
    const i = hi[f] * 3, j = hi[f + 1] * 3, k = hi[f + 2] * 3, ax = hp[j] - hp[i], ay = hp[j + 1] - hp[i + 1], az = hp[j + 2] - hp[i + 2], bx = hp[k] - hp[i], by = hp[k + 1] - hp[i + 1], bz = hp[k + 2] - hp[i + 2];
    const x = ay * bz - az * by, y = az * bx - ax * bz, z = ax * by - ay * bx;
    for (const v of [i, j, k]) { hnm[v] += x; hnm[v + 1] += y; hnm[v + 2] += z; }
  }
  for (let i = 0; i < hn * 3; i += 3) { const l = 1 / (Math.hypot(hnm[i], hnm[i + 1], hnm[i + 2]) || 1); hnm[i] *= l; hnm[i + 1] *= l; hnm[i + 2] *= l; }
  // Faltentiefe: liegen die Nachbarn vor der Fläche, ist es eine Mulde
  for (let f = 0; f < ht * 3; f += 3) for (let e = 0; e < 3; e++) {
    const i = hi[f + e], j = hi[f + (e + 1) % 3], x = hp[3 * j] - hp[3 * i], y = hp[3 * j + 1] - hp[3 * i + 1], z = hp[3 * j + 2] - hp[3 * i + 2], l = 1 / (Math.hypot(x, y, z) || 1);
    hf[i] += (x * hnm[3 * i] + y * hnm[3 * i + 1] + z * hnm[3 * i + 2]) * l; hf[j] -= (x * hnm[3 * j] + y * hnm[3 * j + 1] + z * hnm[3 * j + 2]) * l;
  }
  for (let i = 0; i < hn; i++) hf[i] /= grad[i];
  aP.needsUpdate = aN.needsUpdate = aF.needsUpdate = true;
}

/* ---------- Licht und Farben ---------- */
const r = new THREE.WebGLRenderer({ canvas: $('c'), antialias: true, powerPreference: 'high-performance' }); r.outputColorSpace = THREE.LinearSRGBColorSpace; r.toneMapping = THREE.NoToneMapping; r.autoClear = false;
const lade = async b => { const u = URL.createObjectURL(b), i = new Image(); i.src = u; await i.decode(); const t = new THREE.Texture(i); t.colorSpace = THREE.NoColorSpace; t.needsUpdate = true; t.onUpdate = () => URL.revokeObjectURL(u); return t; };
const [bg, mus, haut2, licht2, ...b104] = await Promise.all(BILD.map(lade));
mus.anisotropy = 8;
const R = J.mcR, half = new Uint16Array(2 * R * R * 4); for (let i = 0; i < 2 * R * R; i++) { for (let c = 0; c < 3; c++) half[4 * i + c] = A.mc[3 * i + c]; half[4 * i + 3] = 15360; }
const kugel = [0, 1].map(i => { const t = new THREE.DataTexture(half.slice(i * R * R * 4, (i + 1) * R * R * 4), R, R, THREE.RGBAFormat, THREE.HalfFloatType); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t; });

/* Glanz und Kontrast des Lichts gehören zur Körperstufe: Lichtkugel und Höhenverlauf mitmischen */
const h2f = THREE.DataUtils.fromHalfFloat, f2h = THREE.DataUtils.toHalfFloat, kf = Float32Array.from(half.subarray(0, R * R * 4), h2f), GAIN = J.gain[0].slice();
function lichtmischung() {
  if (!S) return; const kfs = S.kfs;
  const d = kugel[0].image.data, n = R * R, g = GW.map(x => Math.min(x, 1)), t = Math.max(1, g.reduce((a, b) => a + b, 0)), w = g.map(x => x / t);
  for (let i = 0; i < n; i++) for (let c = 0; c < 3; c++) { const b = kf[4 * i + c]; let v = b; for (let s = 0; s < NS; s++) if (w[s]) v += w[s] * (kfs[(s * n + i) * 3 + c] - b); d[4 * i + c] = f2h(v); }
  kugel[0].needsUpdate = true; for (let i = 0; i < 16; i++) { let v = J.gain[0][i]; for (let s = 0; s < NS; s++) v += w[s] * (S.gains[s][i] - J.gain[0][i]); GAIN[i] = v; }
}

/* Haut und Verdeckung für die aktuelle Reglerstellung: einmal je Änderung in eine Textur gemischt */
const stufen = [[b104[2], b104[3]], [b104[0], b104[1]], null, [b104[4], b104[5]], null], NR = ['0', '1', '3', '4', '5']; let hautNeu = true;
const ziel = n => { const t = new THREE.WebGLRenderTarget(n, n, { depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, anisotropy: 8 }); return t; }, zA = ziel(2048), zO = ziel(1024);
const UM = { t2: { value: null }, t0: { value: null }, t1: { value: null }, t3: { value: null }, tf: { value: null }, wf: { value: 0 }, gw: { value: new THREE.Vector3() }, off: { value: new THREE.Vector2() }, flach: { value: 0 }, ao: { value: 0 } };
const mm = new THREE.ShaderMaterial({ uniforms: UM, depthTest: false, depthWrite: false, side: THREE.DoubleSide, vertexShader: `attribute vec3 stu; uniform vec2 off; uniform vec3 gw; uniform float flach; varying vec2 u; varying vec3 s; void main(){ u=uv; s=flach>.5?gw:stu; gl_Position=vec4(uv*2.-1.+off,0.,1.); }`,
  fragmentShader: `varying vec2 u; varying vec3 s; uniform sampler2D t2,t0,t1,t3,tf; uniform float wf,ao; void main(){ vec3 a=texture2D(t2,u).rgb,z=texture2D(t0,u).rgb,b=texture2D(t1,u).rgb,c=texture2D(t3,u).rgb,d=texture2D(tf,u).rgb,m=vec3(1./255.);
  if(ao>.5){ gl_FragColor=vec4(clamp(a+s.x*(z-a)+s.y*(b-a)+s.z*(c-a)+wf*(d-a),0.,1.),1.); return; }
  vec3 l=log(max(a,m)); float k=1./max(1.,(s.x+s.y+s.z+wf)*.8); gl_FragColor=vec4(exp(l+k*(s.x*(log(max(z,m))-l)+s.y*(log(max(b,m))-l)+s.z*(log(max(c,m))-l)+wf*(log(max(d,m))-l))),1.); }` });
const sU = new THREE.Scene(), quU = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), mm), meU = new THREE.Mesh(geo, mm), kU = new THREE.Camera(); quU.frustumCulled = meU.frustumCulled = false; { const p = quU.geometry.getAttribute('position'); at(quU.geometry, 'stu', new Float32Array(p.count * 3), 3); } sU.add(quU, meU);
function haut() {
  lichtmischung();
  const nimm = (k, i) => (stufen[i] ? stufen[i][k] : k ? licht2 : haut2), f = GW[3] > 0 ? 3 : 4; UM.wf.value = Math.min(GW[f], 1); UM.gw.value.set(GW[0], GW[1], GW[2]);
  for (const [z, k] of [[zA, 0], [zO, 1]]) {
    UM.ao.value = k; UM.t2.value = k ? licht2 : haut2; UM.t0.value = nimm(k, 0); UM.t1.value = nimm(k, 1); UM.t3.value = nimm(k, 2); UM.tf.value = nimm(k, f); r.setRenderTarget(z);
    const schritte = [[1, 0, 0], ...(GROUPS.some(g => state.groups[g] !== DEF.group) ? [[0, 2, 2], [0, -2, 2], [0, 2, -2], [0, -2, -2]] : []), [0, 0, 0]];                    // über die Inselränder hinaus, damit keine Naht entsteht
    schritte.forEach(([q, x, y], i) => { quU.visible = !!q; meU.visible = !q; UM.flach.value = q; UM.off.value.set(x * 2 / z.width, y * 2 / z.width); z.texture.generateMipmaps = i === schritte.length - 1; r.render(sU, kU); });
  }
  r.setRenderTarget(null); hautNeu = false;
}
const S = { ds: new Array(6).fill(32767), armr: KO.K.stufen.armr, gains: KO.K.stufen.gains, koef: KO.K.stufen.koef, dst: [0, 1, 2, 3, 4, 5].map(i => A['form' + i]), kfs: Float32Array.from(A.mcs, h2f),
  hst: [0, 1, 2, 3, 4].map(i => ({ m: A['hst' + i], c: A['hsc' + i], mw: new Float32Array(hn * 3), cw: new Float32Array(hn * 3 * KS), an: false })), hao: [0, 1, 2, 3, 4].map(i => A['hao' + i]) };
async function ladeRest() { for (const i of [2, 4]) { stufen[i] = await Promise.all(['haut', 'licht'].map(async n => lade(await holen(n + NR[i] + '.webp')))); hautNeu = true; neu = true; } }      // die beiden Randstufen (sehr muskulös, sehr definiert) kommen nach dem ersten Bild
const LICHT = `
uniform sampler2D tK; uniform float g[16],tief,ueb; float eng=0.;
float gain(float y){ float h=clamp(y/650.*15.,0.,14.999); int i=int(h); return mix(g[i],g[i+1],h-float(i)); }
vec3 studio(vec3 n,vec3 v,float offen){                                    // Lichtkugel aus dem Gemini-Video, feststehend zur Kamera
  vec3 ax=cross(v,vec3(0.,0.,1.)); n=n*v.z+cross(ax,n)+ax*dot(ax,n)/(1.+v.z);
  float r=acos(clamp(n.z,0.,1.))*.63662; r=min(r,mix(mix(.6,.34,eng),mix(1.,.86,max(tief,ueb)),offen));
  return texture2D(tK,vec2(.5)+.5*min(r,.985)*vec2(n.x,-n.y)/max(length(n.xy),1e-5)).rgb; }`;
const KANTE = `
uniform float rk[6]; float kante(vec4 a,vec4 b){ return a.x*rk[0]+a.y*rk[1]+a.z*rk[2]+a.w*rk[3]+b.x*rk[4]+b.y*rk[5]; }
`, UEBL = `
vec3 studioU(vec3 n,vec3 v,float sicht){ vec3 ax=cross(v,vec3(0.,0.,1.)), q=n*v.z+cross(ax,n)+ax*dot(ax,n)/(1.+v.z); float r=acos(clamp(q.z,0.,1.))*.63662;      // Kantenlicht läuft weich aus und braucht freie Sicht nach rechts hinten
  return mix(studio(n,v,0.),studio(n,v,1.),smoothstep(.80,1.03,r)*smoothstep(.45,.95,sicht)*.8); }`;
const vHaut = KANTE + `#include <common>
#include <skinning_pars_vertex>
varying vec3 vN,vP; varying vec2 vU; varying float vY,vR,vD; varying vec3 vO; varying vec3 vKa; varying vec4 vG0,vG1,vG2; attribute vec4 fest,ka0,ka1; attribute vec4 kb0,kb1; attribute vec4 k0,k1,n0,n1; uniform sampler2D tG; uniform vec4 kw; uniform float atem; uniform float tief,mir; uniform vec4 qr[${nb}],qd[${nb}];
void main(){ vU=uv; vR=position.y; float unter=fest.x,voll=fest.y; vD=unter; vO=vec3(fest.z*1.5,fest.w,0.); { vec4 a=mix(ka0,kb0,tief), b=mix(ka1,kb1,tief); vKa=vec3(kante(a,b),b.zw); }
int gi=gl_VertexID*3; vG0=texelFetch(tG,ivec2(gi%${GB},gi/${GB}),0); gi++; vG1=texelFetch(tG,ivec2(gi%${GB},gi/${GB}),0); gi++; vG2=texelFetch(tG,ivec2(gi%${GB},gi/${GB}),0);
float ax=abs(position.x), atO=smoothstep(392.,430.,position.y)*smoothstep(528.,478.,position.y)*smoothstep(88.,64.,ax)*mix(.35,1.,smoothstep(-25.,30.,position.z)), atU=smoothstep(350.,378.,position.y)*smoothstep(430.,392.,position.y)*smoothstep(-5.,30.,position.z)*smoothstep(80.,45.,ax); vec3 ruhe=position+normal*atem*(atO*2.3+atU*1.8);      // Atem hebt Brustkorb und Bauch um wenige Millimeter
#include <beginnormal_vertex>
#include <skinbase_vertex>
#include <skinnormal_vertex>
vec3 transformed=ruhe;
#include <skinning_vertex>
if(voll>0.){ ivec4 k=ivec4(skinIndex); vec4 r=qr[k.x]*skinWeight.x+qr[k.y]*skinWeight.y+qr[k.z]*skinWeight.z+qr[k.w]*skinWeight.w, d=qd[k.x]*skinWeight.x+qd[k.y]*skinWeight.y+qd[k.z]*skinWeight.z+qd[k.w]*skinWeight.w;   // Becken: Volumen bleibt erhalten
  float l=1./length(r); r*=l; d*=l; vec3 p=ruhe+2.*cross(r.xyz,cross(r.xyz,ruhe)+r.w*ruhe)+2.*(r.w*d.xyz-d.w*r.xyz+cross(r.xyz,d.xyz));
  transformed=mix(transformed,p,voll); objectNormal=mix(objectNormal,normal+2.*cross(r.xyz,cross(r.xyz,normal)+r.w*normal),voll); }
{ vec2 q=k0.w>.5?kw.zw:kw.xy; vO.z=n0.w*q.x+n1.w*q.y; if(q.x+q.y>0.){ mat3 L=mat3(bindMatrixInverse)*mat3(boneMatX); transformed+=L*(k0.xyz*q.x+k1.xyz*q.y)*60.; objectNormal+=L*(n0.xyz*q.x+n1.xyz*q.y)*2.; } }        // Gelenke: Form von Knie, Ellbogen, Schulter in dieser Haltung
vec4 w=modelMatrix*vec4(transformed,1.); vec3 nw=mat3(modelMatrix)*objectNormal; vY=w.y; if(mir>.5){w.y=-w.y;nw.y=-nw.y;}
vN=mat3(viewMatrix)*nw; vec4 mv=viewMatrix*w; vP=mv.xyz; gl_Position=projectionMatrix*mv;
vec4 t=projectionMatrix*(mv-vec4(0.,0.,16.*unter,0.)); gl_Position.z=t.z/t.w*gl_Position.w; }`;                                  // Haut unter der Hose liegt in der Tiefe immer hinter dem Stoff
const fHaut = a => LICHT + `
uniform sampler2D tA,tO,tM; uniform float an[11],puls,wahl; varying vec3 vN,vP; varying vec2 vU; varying float vY,vR,vD; varying vec3 vO; varying vec3 vKa; varying vec4 vG0,vG1,vG2; uniform vec3 sauber; uniform float liegt,da,mir;
${UEBL}
int gruppe(out float e){ float v[11]=float[11](vG0.x,vG0.y,vG0.z,vG0.w,vG1.x,vG1.y,vG1.z,vG1.w,vG2.x,vG2.y,vG2.z); int k=0; e=v[0]; for(int i=1;i<11;i++) if(v[i]>e){ e=v[i]; k=i; } e-=.5; return k; }   // stärkste Gruppe an dieser Stelle, e: Abstand zu ihrem Rand
void main(){ vec3 n=normalize(vN); vec3 o=texture2D(tO,vU).rgb; float tu=max(tief,ueb), ao=mix(mix(o.r,o.g,tief),o.b*vO.x,ueb), e; int k=gruppe(e);   // Verdeckung: r stehend, g unten, b ohne Hose
  if(wahl>.5){ gl_FragColor=vec4(e>0.?float(k)*20./255.:1.,0.,0.,1.); return; }                       // Antippen: Gruppe unter dem Finger
  float u2=da*.82, rein=vKa.y*da, sicht=mix(1.,vKa.x,da); eng=(1.-da)*smoothstep(.02,.25,tief)*smoothstep(445.,470.,vR)*smoothstep(548.,532.,vR);
  vec3 c=mix(studio(n,normalize(-vP),smoothstep(mix(.38,.6,tu),mix(.8,1.02,tu),min(ao,mix(o.b,1.,tu)))*(1.-.92*eng)*smoothstep(.25,.75,sicht)),studioU(n,normalize(-vP),vKa.x*smoothstep(.50,.85,vKa.z)*mix(1.,.12,liegt*smoothstep(425.,462.,vR))),u2)*gain(mix(vY,vR,.55+.45*max(ueb,smoothstep(0.,.6,tief)))), li=c; { vec3 t=texture2D(tA,vU).rgb; t=mix(t,texture2D(tA,vU,5.).rgb,min(vO.z*1.1,1.)); c*=t*2.; } c*=mix(vec3(1.),mix(vec3(.40,.27,.23),vec3(1.),smoothstep(.14,.50,o.b)),(1.-smoothstep(.05,.4,tu))*(1.-rein));   // Achsel warm dunkel wie im Gemini-Bild, bei erhobenen Armen nicht
  
  float sch=pow(clamp((ao+.04)/(o.b+.04),.02,1.12),.85); sch=max(sch,.5*(1.-smoothstep(0.,.06,vD))); sch=mix(sch,pow(clamp(vKa.z*1.12+.06,0.,1.),.8),max(rein,da*smoothstep(0.,.4,tief))); sch=mix(sch,max(sch,.8),smoothstep(.3,.8,vD)*max(an[5],an[6])); c*=sch; c=mix(c,vec3(dot(li,vec3(.3,.59,.11)))*vec3(.17,.165,.165)*sch,smoothstep(.75,.98,vD));       // unter der Hose nie Haut, nur Stoffton
  float fw=fwidth(e), s=an[k]; if(s>.003){                                                                             // Muskel im Gemini-Look: Zeichnung aus der Textur, Licht vom Studio
    float w=max(fw,.012), in1=smoothstep(.0,.05+w,e), schein=smoothstep(-.2,.0,e)*(1.-in1), hl=dot(li,vec3(.3,.59,.11));
    vec3 m=(vec3(hl)*.92+max(li-vec3(li.r),0.)*.55)*texture2D(tM,vU).rgb/.42; m*=mix(sch,1.,.55+.45*step(.02,vD)); m=m*(1.+.10*puls)+vec3(.075,.008,.004)*(1.+puls);
    c=mix(c,c*vec3(1.25,.80,.76)+vec3(.05,.004,0.),schein*s*.6); c=mix(c,m*.5,schein*s*smoothstep(.6,.95,vD)); c=mix(c,m,in1*min(1.,s*1.5)*mix(.55,1.,s)); }
  if(!gl_FrontFacing&&mir<.5&&vD<.5) c=texture2D(tA,vU).rgb*vec3(.20,.13,.11)*mix(vec3(1.),vec3(1.6,.4,.35),max(an[k],0.)*.8); gl_FragColor=vec4(c,${a}); }`;
const vHose = KANTE + `
varying float vK; attribute vec4 ka0,ka1,kb0,kb1; varying vec3 vN,vP,vR; varying float vY,vF; varying float vA,vZ; uniform float an[11]; attribute vec4 zone; attribute vec3 ruhe; attribute vec2 offen2; attribute float falte; uniform float mir,tief;
void main(){ vZ=smoothstep(.25,.7,dot(zone,vec4(an[5],an[6],an[8],an[1])))*(1.-smoothstep(-40.,-24.,ruhe.z)*smoothstep(4.,-4.,abs(ruhe.x)-clamp((ruhe.y-266.)*.85,-6.,17.)));   // vorn in der Mitte bleibt der Stoff immer deckend
 vK=kante(mix(ka0,kb0,tief),mix(ka1,kb1,tief)); vR=ruhe; vF=falte; vA=mix(offen2.x,offen2.y,tief); vec4 w=modelMatrix*vec4(position,1.); vec3 nw=mat3(modelMatrix)*normal; vY=w.y; if(mir>.5){w.y=-w.y;nw.y=-nw.y;} vN=mat3(viewMatrix)*nw; vec4 mv=viewMatrix*w; vP=mv.xyz; gl_Position=projectionMatrix*mv; }`;
const fHose = a => LICHT + UEBL + `
varying float vK;
varying vec3 vN,vP,vR; varying float vY,vF,vA,vZ;
float zuf(vec3 p){ p=fract(p*.3183099+vec3(.71,.113,.419)); p*=17.; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
float korn(vec3 x){ vec3 i=floor(x),f=fract(x); f=f*f*(3.-2.*f); return mix(mix(mix(zuf(i),zuf(i+vec3(1,0,0)),f.x),mix(zuf(i+vec3(0,1,0)),zuf(i+vec3(1,1,0)),f.x),f.y),mix(mix(zuf(i+vec3(0,0,1)),zuf(i+vec3(1,0,1)),f.x),mix(zuf(i+vec3(0,1,1)),zuf(i+vec3(1,1,1)),f.x),f.y),f.z); }
float naht(float d,float b){ float w=max(fwidth(d),.18); return 1.-smoothstep(b-w,b+w,abs(d)); }
void main(){ vec3 n=normalize(vN); bool innen=dot(n,vP)>0.; float oben=smoothstep(258.,272.,vR.y); n=normalize(mix(innen?-n:n,normalize(vec3(0.,.25,1.)),(1.-smoothstep(-.12,.3,dot(n,normalize(-vP))))*oben*.8));   // umgeschlagene Falte vorn weich weiterführen
  float ax=abs(vR.x), y=vR.y, wy=355.-.066*vR.z, hy=241.+.08*(clamp(ax,8.,85.)-45.), bund=smoothstep(-.3,.3,y-wy+12.5), frei=(1.-bund)*step(hy+4.,y);
  float xv=y>338.?mix(54.,48.,(y-338.)/18.):y>318.?mix(59.,54.,(y-318.)/20.):y>290.?mix(65.,59.,(y-290.)/28.):mix(67.,65.,(y-257.)/33.);
  float xh=y>325.?mix(52.5,46.5,(y-325.)/25.):y>303.?mix(58.5,52.5,(y-303.)/22.):y>282.?mix(62.,58.5,(y-282.)/21.):mix(64.,62.,(y-257.)/25.);
  float xb=y>302.?mix(18.,25.,(y-302.)/40.):mix(8.,18.,(y-284.)/18.);                                          // Nähte wie auf dem Gemini-Bild
  float s=0.; s=max(s,naht(ax-xv,.42)*step(4.,vR.z)); s=max(s,naht(ax-xh,.42)*step(vR.z,-10.)); s*=frei;
  s=max(s,naht(y-wy+12.5,.45)); s=max(s,naht(y-hy-4.,.42)*.9); s=max(s,naht(y-hy,.5)*.6); s=max(s,naht(y-wy,.5)*.6);
  vec3 c=ueb>.5?studioU(n,normalize(-vP),vK*smoothstep(.45,.8,vA)*(1.-.8*smoothstep(.01,.12,vF))*smoothstep(26.,64.,abs(vR.x)+max(vR.y-318.,0.)*2.))*gain(vR.y)*vec3(.93,.925,.92):studio(n,normalize(-vP),smoothstep(.3,.75,vA)*(1.-.6*smoothstep(.02,.2,vF))*mix(1.,smoothstep(26.,64.,abs(vR.x)+max(vR.y-318.,0.)*2.),ueb))*gain(mix(vY,vR.y,.55+.45*max(ueb,smoothstep(0.,.6,tief))))*vec3(.93,.925,.92);
  c*=1.-.55*s; c*=max(.5,(1.-.5*smoothstep(.02,.3,vF))*mix(.5,1.06,smoothstep(.1,.85,vA)));
  float hell=mix(.35,1.,smoothstep(.25,.8,vA)); vec3 h1=normalize(vec3(-.42,.62,.66)+normalize(-vP)); c+=vec3(.046,.047,.047)*pow(max(dot(n,h1),0.),4.)*hell*(1.-.5*bund); c*=1.+.22*smoothstep(.02,.2,-vF);   // matter Stoff, Faltenrücken heller

  float nah=smoothstep(1.6,.5,fwidth(vR.y)); c*=1.+nah*.07*(korn(vR*vec3(1.5,.8,1.5))-.5);
  if(innen) c*=mix(.42,.95,oben); gl_FragColor=vec4(c,${a}*(1.-.74*vZ*(1.-.75*s)*(1.-.7*bund))); }`;                       // über dem aktiven Muskel wird der Stoff durchscheinend
const vGer = `attribute vec4 nm; attribute float schatten; uniform float mir; varying vec3 vN,vP,vR; varying float vY,vA,vW;
void main(){ vW=nm.w; vA=schatten; vR=position; vec4 w=modelMatrix*vec4(position,1.); vec3 nw=mat3(modelMatrix)*(nm.xyz/127.); vY=w.y; if(mir>.5){w.y=-w.y;nw.y=-nw.y;} vN=mat3(viewMatrix)*nw; vec4 mv=viewMatrix*w; vP=mv.xyz; gl_Position=projectionMatrix*mv; }`;
const fGer = a => LICHT + `
varying vec3 vN,vP,vR; varying float vY,vA,vW;
vec3 raum(vec3 r,float s){ vec3 k=normalize(vec3(-.42,.62,.66)), t=normalize(vec3(.86,.18,-.12));                             // Studio als Spiegelung: Hauptlicht links oben, petrolfarbene Kante rechts
  return vec3(.016,.026,.027)+vec3(.055,.066,.068)*smoothstep(-.3,1.,r.y)+vec3(1.,.97,.93)*pow(max(dot(r,k),0.),s)*1.05+vec3(.30,.86,.82)*pow(max(dot(r,t),0.),s*.6)*.5; }
void main(){ vec3 n=normalize(vN), v=normalize(-vP), li=studio(n,v,1.), r=reflect(-v,n); int w=int(floor(vW+.5)); float f=pow(1.-max(dot(n,v),0.),4.), h=dot(li,vec3(.3,.59,.11)); vec3 c;
  if(w==0) c=raum(r,9.)*vec3(.95,.98,1.)*1.25+li*vec3(.30,.31,.32);                                                                              // Stahl
  else if(w==1) c=vec3(.058,.062,.064)*(.40+h*1.6)+raum(r,5.)*(.085+.40*f);                                                      // Gummi
  else if(w==2) c=vec3(.062,.067,.070)*(.40+h*1.6)+raum(r,3.5)*(.10+.30*f);                                                      // Polster
  else if(w==3) c=vec3(.085,.093,.096)*(.35+h*1.4)+raum(r,9.)*(.22+.40*f);                                                       // Rahmen
  else c=vec3(.05,.42,.40)*(.30+h);
  c*=mix(.12,1.,vA)*(1.-smoothstep(790.,980.,vY)); gl_FragColor=vec4(c,${a}); }`;
const QR = { value: Array.from({ length: nb }, () => new THREE.Vector4()) }, QD = { value: Array.from({ length: nb }, () => new THREE.Vector4()) };
const TIEF = { value: 0 }, AN = { value: new Array(NG).fill(0) }, UEB = { value: 0 }, UEDA = { value: 0 }, KW = { value: new THREE.Vector4() }, ATEM = { value: 0 }, PULS = { value: 0 }, RK = { value: new Array(6).fill(0) }, SAU = { value: new THREE.Vector3(.5, .5, .5) }, LIEGT = { value: 0 };
const mk = (v, f, k, m) => new THREE.ShaderMaterial({ uniforms: { tA: { value: zA.texture }, tO: { value: zO.texture }, tK: { value: kugel[k] }, g: { value: k ? J.gain[k] : GAIN }, mir: { value: m }, tief: TIEF, qr: QR, qd: QD, tM: { value: mus }, tG: { value: tG }, ueb: UEB, da: UEDA, kw: KW, atem: ATEM, rk: RK, sauber: SAU, liegt: LIEGT, an: AN, puls: PULS, wahl: { value: 0 } }, vertexShader: v, fragmentShader: f(m ? 'clamp(1.-vY/95.,0.,1.)' : '1.') });
const mats = [mk(vHaut, fHaut, 0, 0), mk(vHose, fHose, 1, 0), mk(vHaut, fHaut, 0, 1), mk(vHose, fHose, 1, 1), mk(vGer, fGer, 0, 0), mk(vGer, fGer, 0, 1)]; mats[5].side = THREE.DoubleSide;
mats[0].side = mats[1].side = mats[3].side = THREE.DoubleSide; mats[2].side = THREE.BackSide; mats[1].transparent = true; mats[2].transparent = mats[3].transparent = false;

/* ---------- Szene ---------- */
const bones = Array.from({ length: nb }, () => new THREE.Bone()), inv = bones.map((_, i) => new THREE.Matrix4().makeTranslation(-J.bind[3 * i], -J.bind[3 * i + 1], -J.bind[3 * i + 2])), skel = new THREE.Skeleton(bones, inv);
const szene = new THREE.Scene(), dreh = new THREE.Group(), spiegel = new THREE.Scene(), drehS = new THREE.Group(); szene.add(dreh); spiegel.add(drehS); dreh.add(...bones);
const koerperN = m => { const x = new THREE.SkinnedMesh(geo, m); x.frustumCulled = false; x.bind(skel, new THREE.Matrix4()); return x; }, stoff = m => { const x = new THREE.Mesh(hg, m); x.frustumCulled = false; return x; };
const vor = mk(vHose, fHose, 1, 0); vor.colorWrite = false; vor.side = THREE.DoubleSide; const s0 = stoff(vor), s1 = stoff(mats[1]); s0.renderOrder = 1; s1.renderOrder = 2;   // erst Tiefe, dann Farbe: nur die vorderste Stofflage ist durchscheinend
dreh.add(koerperN(mats[0]), s0, s1); drehS.add(koerperN(mats[2]), stoff(mats[3]));
const stoffN = [s0, s1, drehS.children[1]];
const F = J.F, phi = J.beta - Math.atan((J.yc - J.ppy) / F), cam3 = new THREE.PerspectiveCamera(20, 1, 200, 5000); cam3.position.set(0, F * Math.tan(J.beta), F); cam3.rotation.x = -phi; cam3.updateMatrixWorld(); cam3.updateProjectionMatrix();
const rt = new THREE.WebGLRenderTarget(4, 4, { samples: 4 });
const UB = { t: { value: bg }, s: { value: rt.texture }, ab: { value: new THREE.Vector4() }, px: { value: new THREE.Vector2(1, 1) } };
const boden = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: UB, depthTest: false, depthWrite: false, vertexShader: 'varying vec2 q; void main(){ q=uv; gl_Position=vec4(position.xy,1.,1.); }', fragmentShader: `
varying vec2 q; uniform sampler2D t,s; uniform vec4 ab; uniform vec2 px;
float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
void main(){ vec2 u=vec2((ab.x+q.x*ab.z+417.)/1280.,1.-(ab.y+(1.-q.y)*ab.w)/900.); u=clamp(u,vec2(.002),vec2(.998)); vec3 c=texture2D(t,u).rgb;
  vec4 a=vec4(0.); float w=0.; for(int i=-4;i<=4;i++) for(int j=-4;j<=4;j++){ vec2 d=vec2(float(i),float(j)*2.)*px; float k=exp(-float(i*i+j*j)/8.); vec4 e=texture2D(s,q+d); a+=vec4(e.rgb*e.a,e.a)*k; w+=k; } a/=w;
  float k0=texture2D(s,q).a*.4+(texture2D(s,q+px).a+texture2D(s,q-px).a+texture2D(s,q+px*vec2(-1.,1.)).a+texture2D(s,q+px*vec2(1.,-1.)).a)*.15;
  c=c*(1.-.62*a.a)*(1.-.6*smoothstep(.84,1.,k0))+a.rgb*.20; c+=(h(gl_FragCoord.xy)-.5)/255.*1.5; gl_FragColor=vec4(c,1.); }` }));
const sB = new THREE.Scene(); sB.add(boden); const c2 = new THREE.Camera();

const ruhig = matchMedia('(prefers-reduced-motion: reduce)').matches; let winkel = 0, zeit = 0, neu = true, bild = [-1, -1, -1];
const tv = new THREE.Vector3(), tw = new THREE.Vector3(), qa = new THREE.Quaternion(), qb = new THREE.Quaternion(), qc = new THREE.Quaternion(), m4 = new THREE.Matrix4();
function beckenknochen() {                                                  // Doppelquaternionen für Becken und Oberschenkel
  const b0 = bones[J.becken].quaternion;
  for (let i = 0; i < nb; i++) { const q = bones[i].quaternion, s = q.dot(b0) < 0 ? -1 : 1, t = tv.set(-J.bind[3 * i], -J.bind[3 * i + 1], -J.bind[3 * i + 2]).applyQuaternion(q).add(bones[i].position), x = q.x * s, y = q.y * s, z = q.z * s, w = q.w * s;
    QR.value[i].set(x, y, z, w); QD.value[i].set(.5 * (t.x * w + t.y * z - t.z * y), .5 * (t.y * w + t.z * x - t.x * z), .5 * (t.z * w + t.x * y - t.y * x), -.5 * (t.x * x + t.y * y + t.z * z)); }
}
/* ---------- Bankdrücken und Klimmzug: Haltungen über den Weg s (0 = Arme gestreckt, 1 = Stange an der Brust bzw. Kinn über der Stange) ---------- */
let zeig = '', vorher = 0;                                                  // welche Übungshaltung gerade zu sehen ist ('' = im Stehen), Blickwinkel davor
const BLICKU = { bench: 59, pullup: 207 };
const kub = t => [((2 - t) * t - 1) * t / 2, ((3 * t - 5) * t * t + 2) / 2, ((4 - 3 * t) * t + 1) * t / 2, (t - 1) * t * t / 2], dauer = e => UE[e].n / 30;      // glatte Kurve durch die Bilder der Spur
function spur(E, t, z) { const m = E.kan, x = ((t * 30) % E.n + E.n) % E.n, a = Math.floor(x), w = kub(x - a); for (let c = 0; c < m; c++) { let v = 0; for (let k = 0; k < 4; k++) v += w[k] * E.w[((a + k - 1 + E.n) % E.n) * m + c]; z[c] = v; } return { a, w }; }
const welt = new Float32Array(nb * 4), wert = new Float32Array(8), bp = new THREE.Vector3();
function stelle(p) { const o = kette(welt, p); for (let i = 0; i < nb; i++) { bones[i].quaternion.fromArray(welt, 4 * i).normalize(); bones[i].position.fromArray(o, 3 * i); } }
function mischung(liste, i) { let v = 0; for (let s = 0; s < NS; s++) v += (s < 3 ? (i === undefined ? GW[s] : wu[3 * i + s]) : GW[s]) * liste[s]; return v; }
function stellungUeb(s, atem = 0, pendel = 0, beine = 0) {
  const E = UE[zeig], n = UE.ns, x = clamp(s, 0, 1) * (n - 1), a = Math.min(Math.floor(x), n - 2), u = x - a, V = E.vc, c = V.length > 1 ? clamp(mischung(UE.brust, UE.brustpunkt), V[0], V[V.length - 1]) : 0; let v = 0; while (v < V.length - 2 && c > V[v + 1]) v++;
  const w = V.length > 1 ? (c - V[v]) / (V[v + 1] - V[v]) : 0, zwei = w > 0 ? 2 : 1, kw = kub(u), reihe = [0, 1, 2, 3].map(k => clamp(a + k - 1, 0, n - 1)); bp.set(0, 0, 0); welt.fill(0);
  for (let k = 0; k < zwei; k++) { const g = zwei > 1 ? (k ? w : 1 - w) : 1; for (let r = 0; r < 4; r++) { const z = (v + k) * n + reihe[r], f = g * kw[r]; for (let i = 0; i < nb * 4; i++) welt[i] += f * E.q[4 * nb * z + i]; bp.x += f * E.p[3 * z]; bp.y += f * E.p[3 * z + 1]; bp.z += f * E.p[3 * z + 2]; } }
  const B = d => { const f = v => { let q = 0; for (let r = 0; r < 4; r++) q += kw[r] * E.bar[3 * (v * n + reihe[r]) + d]; return q; }; return f(v) * (1 - w) + (w > 0 ? f(v + 1) * w : 0); };
  if (pendel || beine) { const dr = (i, g) => { qb.setFromAxisAngle(AX, g * RAD); qa.fromArray(welt, 4 * i).normalize().premultiply(qb).toArray(welt, 4 * i); }; for (let i = 0; i < nb; i++) dr(i, pendel + (BEINE.includes(i) ? beine : 0)); bp.y -= B(1); bp.z -= B(2); bp.applyQuaternion(qb.setFromAxisAngle(AX, pendel * RAD)); bp.y += B(1); bp.z += B(2); }
  if (atem) for (let i = 0; i < nb; i++) if (KOPFH.includes(i)) { qb.setFromAxisAngle(AX, atem * .5 * RAD); qa.fromArray(welt, 4 * i).normalize().premultiply(qb).toArray(welt, 4 * i); }
  stelle(bp.toArray(vz)); beckenknochen(); ATEM.value = atem; gelenke(E.gelenk, s);
  for (const g of E.geraete) for (const m of g.netz) if (g.art === 'bank') m.scale.y = 1 + clamp(mischung(UE.ruecken), -7, 7) / 157; else m.position.set(B(0), B(1), B(2));
  if (hoseNeu || Math.abs(beine - beineAlt) > .02) hoseUeb(E, beine); const q = bones[J.becken].quaternion, o = tv.set(...UE.becken).applyQuaternion(q).negate().add(bones[J.becken].position); for (const m of stoffN) { m.quaternion.copy(q); m.position.copy(o); }
}
const vz = [0, 0, 0], AX = new THREE.Vector3(1, 0, 0), BEINE = J.schenkel.flatMap(a => { const r = [a]; for (let i = 0; i < nb; i++) if (r.includes(J.eltern[i])) r.push(i); return r; }), KOPFH = [21, 22]; let beineAlt = 0;
function hoseUeb(E, beine = 0) {                                                       // Stoff liegt in der Übung fest am Becken, je Körperstufe eine eigene Form
  const h = E.hose; for (let i = 0; i < hn * 3; i++) { const b = h[0][i]; let v = b; if (S) for (let s = 0; s < NS; s++) { const w = s < 3 ? hw[3 * (i / 3 | 0) + s] : Math.min(GW[s], 1); if (w) v += w * (h[s + 1][i] - b); } hp[i] = v / 200; }
  if (beine) { HM[0].identity(); for (const k of [0, 1]) { const b = 3 * J.schenkel[k], c = 3 * J.becken, y = J.bind[b + 1] - J.bind[c + 1] + UE.becken[1], z = J.bind[b + 2] - J.bind[c + 2] + UE.becken[2]; HM[k + 1].makeRotationX(beine * RAD).setPosition(0, y - y * Math.cos(beine * RAD) + z * Math.sin(beine * RAD), z - y * Math.sin(beine * RAD) - z * Math.cos(beine * RAD)); } anlegenAn(HM[0], HM[1], HM[2]); }
  if (korr) korrektur();
  stoffflaeche(); hoseNeu = false; beineAlt = beine;
}
function anlegen(e) { const a = e ? UE[e] : UE.stand, b = e ? a : UE.squat; for (const j of [0, 1]) { geo.setAttribute('ka' + j, a.att['ka' + j]); geo.setAttribute('kb' + j, b.att['ka' + j]); hg.setAttribute('ka' + j, a.hatt['ka' + j]); hg.setAttribute('kb' + j, b.hatt['ka' + j]); } }   // Verdeckung und freie Sicht zum Kantenlicht: Stand und Hocke bzw. Übung
function umschalten(e) {                                                    // zwischen Stehen und Übungshaltung wechseln (während das Bild kurz ausgeblendet ist)
  if (e === zeig) return; if (!zeig) vorher = winkel; zeig = e; zeit = 0; mix = 0; vel = 0; zielW = null; UEB.value = e ? 1 : 0; LIEGT.value = e === 'bench' ? 1 : 0; TIEF.value = 0; gelenke(null, 0); winkel = e ? BLICKU[e] * RAD : vorher; FOCUS = rahmenZiel();
  for (const n of ['bench', 'pullup']) for (const g of UE[n].geraete) for (const m of g.netz) m.visible = n === e;
  anlegen(e); if (e) { const E = UE[e]; for (let i = 0; i < nv; i++) fest[4 * i + 2] = E.ao[von[i]]; bF.needsUpdate = true; } else for (const m of stoffN) { m.quaternion.identity(); m.position.set(0, 0, 0); }
  koerper(); formNeu = false; stellung(0); resetCam(true); markView(); neu = true;
}
function ordneUebungen() {
  const D = UB0.K, Q = UB0.A, zw2 = x => Math.min(2 * x, 255); D.armt = Q.armt; D.armf = Q.armf;
  for (const n of ['bench', 'pullup', 'stand', 'squat']) {
    const E = D[n] || (D[n] = {}), ka = Q[n + '.ka'], hk = Q[n + '.hk']; E.att = {}; E.hatt = {};
    for (let j = 0; j < 2; j++) { const a = new Uint8Array(nv * 4), b = new Uint8Array(hn * 4); for (let i = 0; i < nv; i++) { const u = von[i], z = 7 * u; if (j) { a[4 * i] = zw2(ka[z + 4]); a[4 * i + 1] = zw2(ka[z + 5]); a[4 * i + 2] = Q.rein[u]; a[4 * i + 3] = zw2(ka[z + 6]); } else for (let c = 0; c < 4; c++) a[4 * i + c] = zw2(ka[z + c]); } for (let i = 0; i < hn; i++) for (let c = 0; c < (j ? 2 : 4); c++) b[4 * i + c] = zw2(hk[6 * i + 4 * j + c]); E.att['ka' + j] = new THREE.BufferAttribute(a, 4, true); E.hatt['ka' + j] = new THREE.BufferAttribute(b, 4, true); }
    if (E.gelenk) gelenkDaten(E.gelenk, n); if (n === 'stand') continue; E.q = Q[n + '.q']; E.p = Q[n + '.p']; E.w = Q[n + '.w']; E.kan = E.w.length / E.n; if (n === 'squat') continue;
    E.ao = Q[n + '.ao']; E.hao = Q[n + '.hao']; E.hose = [0, 1, 2, 3, 4, 5].map(i => { const h = Q[n + '.hose' + i]; if (i) for (let k = 0; k < h.length; k++) h[k] += Q[n + '.hose0'][k]; return h; });
    E.geraete.forEach((g, i) => { const G = new THREE.BufferGeometry(), p = `${n}.g${i}`; at(G, 'position', Float32Array.from(Q[p + 'p'], x => x / 25), 3); at(G, 'nm', Q[p + 'n'], 4); at(G, 'schatten', Float32Array.from(Q[p + 'a'], x => x / 255), 1); G.setIndex(new THREE.BufferAttribute(Q[p + 'i'], 1));
      g.netz = [[dreh, mats[4]], [drehS, mats[5]]].map(([z, m]) => { const x = new THREE.Mesh(G, m); x.frustumCulled = false; x.visible = false; z.add(x); return x; }); });
  }
  UE = D; UEDA.value = 1; anlegen('');
}
/* Kniebeuge: Aufnahme eines Menschen, Bild für Bild. m = 0 Stand, 1 Übung; dazwischen gleitet der Körper hinein, die Füße bleiben stehen */
const PB = 3 * J.becken; let mix = 0;
const FUSS = J.schenkel.map(a => { const k = J.eltern.indexOf(a); return J.eltern.indexOf(k); });
function stellungKnie(t, m, ruheAtem = 0) {
  const E = UE.squat, T = E.trag, N = T.length; welt.fill(0); for (let i = 0; i < nb; i++) welt[4 * i + 3] = 1; let tuch = 0, sb = 0, sa = 0; ATEM.value = ruheAtem; vz[0] = J.bind[PB]; vz[1] = J.bind[PB + 1]; vz[2] = J.bind[PB + 2];
  if (m > 0) { const { a, w } = spur(E, t, wert), r = [0, 1, 2, 3].map(k => (a + k - 1 + E.n) % E.n); tuch = Math.max(wert[0], 0) * m; sb = clamp(wert[1], 0, 1) * m; sa = clamp(wert[2], 0, 1) * m; ATEM.value = wert[3] * m + ruheAtem * (1 - m);
    for (let i = 0, k = 0; i < nb; i++) { if (T[k] === i) { let x = 0, y = 0, z = 0, q = 0; const o1 = (r[1] * N + k) * 4; for (let j = 0; j < 4; j++) { const o = (r[j] * N + k) * 4, v = E.q[o] * E.q[o1] + E.q[o + 1] * E.q[o1 + 1] + E.q[o + 2] * E.q[o1 + 2] + E.q[o + 3] * E.q[o1 + 3] < 0 ? -w[j] : w[j]; x += v * E.q[o]; y += v * E.q[o + 1]; z += v * E.q[o + 2]; q += v * E.q[o + 3]; } qa.set(x, y, z, q).normalize(); if (m < 1) qa.copy(qb.identity().slerp(qa, m)); qa.toArray(welt, 4 * i); k++; } else if (!E.fest.includes(i)) for (let c = 0; c < 4; c++) welt[4 * i + c] = welt[4 * J.eltern[i] + c]; }
    for (let c = 0; c < 3; c++) { let v = 0; for (let j = 0; j < 4; j++) v += w[j] * E.p[3 * r[j] + c]; vz[c] += (v - vz[c]) * m; } }
  else if (ruheAtem) { const g = (i, ax, w) => { for (let k = 0; k < nb; k++) if (k === i || zweig(i).includes(k)) { qb.setFromAxisAngle(ax, w * RAD); qa.fromArray(welt, 4 * k).premultiply(qb).toArray(welt, 4 * k); } }; g(LEBEN[0], AX, -.55 * ruheAtem); g(LEBEN[1], AX, .5 * ruheAtem); g(LEBEN[2], AZ, .55 * ruheAtem); g(LEBEN[3], AZ, -.55 * ruheAtem); }
  let o = kette(welt, vz); if (m > 0) { for (let c = 0; c < 3; c++) vz[c] -= FUSS.reduce((x, f) => x + (o[3 * f + c] - J.bind[3 * f + c]) / 2, 0); } stelle(vz);
  const ab = 1 - sa; if (ab > .001) J.arme.forEach((k, e) => {                // Arme stehen je Körperstufe etwas anders ab, nach vorn gestreckt nicht mehr
    tv.set(0, 0, 0); for (let s = 0; s < NS; s++) for (let c = 0; c < 3; c++) tv.setComponent(c, tv.getComponent(c) + GW[s] * S.armr[s][3 * e + c]);
    const w = tv.length() * ab; if (w < 1e-5) return; const p = bones[J.eltern[k]].quaternion; qc.setFromAxisAngle(tv.normalize(), w).premultiply(p).multiply(qa.copy(p).invert()); const o = tw.copy(bones[k].position);
    for (const i of kinder[e]) { bones[i].quaternion.premultiply(qc); bones[i].position.sub(o).applyQuaternion(qc).add(o); } });
  beckenknochen(); TIEF.value = tuch; if (m > 0) gelenke(E.gelenk, sb, sa); else gelenke(null, 0); if (hoseNeu || m > 0 || hoseM) { hose(tuch); hoseNeu = false; hoseM = m > 0; for (const x of stoffN) x.position.set(0, 0, 0); }
}
let hoseM = false; const AZ = new THREE.Vector3(0, 0, 1), LEBEN = [12, 21, 13, 14], zw = new Map(), zweig = a => { if (!zw.has(a)) { const r = [a]; for (let i = 0; i < nb; i++) if (r.includes(J.eltern[i])) r.push(i); zw.set(a, r); } return zw.get(a); };
function stellung(t) {                                                      // t in Sekunden im Ablauf der gerade gewählten Übung
  if (!zeig) return stellungKnie(t, mix, ruheAtem()); const E = UE[zeig]; spur(E, t, wert); if (ruhig) return stellungUeb(.45); stellungUeb(wert[0], wert[1], E.kan > 2 ? wert[2] : 0, E.kan > 2 ? wert[3] : 0);
}
let ruheW = 0, atemT = 0, atemA = 0, still = 0; const ruheAtem = () => ruheW;   // ruhiges Atmen im Stand

/* ---------- Bildausschnitt, Zoom, Verschieben (Einheit: Bildpunkte des Gemini-Bilds, 432 x 720) ---------- */
const panel = $('panel'), grip = $('grip'), head = document.querySelector('.top'), phone = () => innerWidth < 900;
const safeProbe = document.createElement('div'); safeProbe.style.cssText = 'position:fixed;left:0;bottom:0;width:1px;height:env(safe-area-inset-bottom,0px);pointer-events:none;visibility:hidden'; document.body.appendChild(safeProbe);
function area() {
  const top = head.getBoundingClientRect().bottom + 10; let right = innerWidth, bottom = innerHeight - 10;
  if (phone()) bottom = innerHeight - (parseFloat(panel.style.getPropertyValue('--peek')) || 34) - safeProbe.offsetHeight - 8; else if (!panel.classList.contains('closed')) right = innerWidth - 416;
  return { x0: 10, y0: top, x1: right - 10, y1: Math.max(top + 100, bottom) };
}
const FSTAND = [23, 11, 421, 702]; let FOCUS = FSTAND.slice();
function rahmenZiel() {                                                    // Ausschnitt je Blickwinkel: Arme nach vorn, Hantel und Beine bleiben beim Drehen im Bild
  const e = zeig || (mix > 0 && state.ex === 'squat' ? 'squat' : ''); if (!e) return FSTAND.slice(); const T = UE[e].rahmen, x = ((winkel / 2 / Math.PI) % 1 + 1) % 1 * T.length, a = Math.floor(x) % T.length, b = (a + 1) % T.length, u = x - Math.floor(x), f = T[a].map((v, i) => v * (1 - u) + T[b][i] * u);
  f[0] -= 16; f[1] = Math.min(f[1] - 16, zeig ? 1e9 : FSTAND[1]); f[2] += 16; f[3] = Math.max(f[3] + (zeig === 'pullup' ? 6 : 38), zeig === 'pullup' ? 668 : zeig ? 0 : FSTAND[3]); const br = zeig ? 380 : 398, d = br - (f[2] - f[0]); if (d > 0) { f[0] -= d / 2; f[2] += d / 2; } return f;
} const kam = { cx: 0, cy: 0, z: 1, tcx: 0, tcy: 0, tz: 1 };
const fitScale = A => Math.min((A.x1 - A.x0) / (FOCUS[2] - FOCUS[0]), (A.y1 - A.y0) / (FOCUS[3] - FOCUS[1]));
function clampCam(c, A) {
  const s = fitScale(A) * c.z, hw = (A.x1 - A.x0) / 2 / s, hh = (A.y1 - A.y0) / 2 / s;
  c.cx = FOCUS[2] - FOCUS[0] > 2 * hw ? clamp(c.cx, FOCUS[0] + hw, FOCUS[2] - hw) : (FOCUS[0] + FOCUS[2]) / 2; c.cy = FOCUS[3] - FOCUS[1] > 2 * hh ? clamp(c.cy, FOCUS[1] + hh, FOCUS[3] - hh) : (FOCUS[1] + FOCUS[3]) / 2;
}
function resetCam(sofort) { kam.tcx = (FOCUS[0] + FOCUS[2]) / 2; kam.tcy = (FOCUS[1] + FOCUS[3]) / 2; kam.tz = 1; if (sofort) { kam.cx = kam.tcx; kam.cy = kam.tcy; kam.z = 1; } neu = true; }
let schub = 0, beine = false; const BEIN = ['Beine', 'Po & Beinbeuger', 'Waden'];           // Handy: Beinregler schieben die Figur hoch, damit man die Beine über dem Bedienfeld sieht
const schubZiel = () => {                                                  // auf der Bank: ganze Figur über das offene Bedienfeld
  if (!phone() || panel.classList.contains('closed')) return 0; const y = innerHeight - panel.offsetHeight - 12, A = area(); if (zeig === 'bench') return Math.min(0, y - (A.y0 + A.y1) / 2 - (FOCUS[3] - FOCUS[1]) / 2 * fitScale(A)); return beine && !zeig ? y - A.y1 : 0; };
const karte = (c = kam) => { const A = area(); return { s: fitScale(A) * c.z, ax: (A.x0 + A.x1) / 2, ay: (A.y0 + A.y1) / 2 + schub, cx: c.cx, cy: c.cy, A }; };
function zoomAt(x, y, f) {
  const m = karte({ cx: kam.tcx, cy: kam.tcy, z: kam.tz }), ix = (x - m.ax) / m.s + m.cx, iy = (y - m.ay) / m.s + m.cy, t = { cx: 0, cy: 0, z: clamp(kam.tz * f, 1, 5) }, s = m.s / kam.tz * t.z;
  t.cx = ix - (x - m.ax) / s; t.cy = iy - (y - m.ay) / s; clampCam(t, m.A); kam.tcx = kam.cx = t.cx; kam.tcy = kam.cy = t.cy; kam.tz = kam.z = t.z; neu = true;
}
function panBy(dx, dy) { const m = karte({ cx: kam.tcx, cy: kam.tcy, z: kam.tz }), t = { cx: kam.tcx - dx / m.s, cy: kam.tcy - dy / m.s, z: kam.tz }; clampCam(t, m.A); kam.tcx = kam.cx = t.cx; kam.tcy = kam.cy = t.cy; neu = true; }
function kamera(m, punkt) {                                                 // Kamera des Gemini-Videos, auf den Bildschirm gelegt
  const w = innerWidth, h = innerHeight, px = (J.xc - m.cx) * m.s + m.ax, py = (J.ppy - m.cy) * m.s + m.ay, f = F * m.s, P = cam3.projectionMatrix.elements;
  let a = 2 * f / w, b = 1 - 2 * px / w, c = 2 * f / h, d = 2 * py / h - 1; if (punkt) { const x = 2 * punkt[0] / w - 1, y = 1 - 2 * punkt[1] / h; a *= w; b = (b + x) * w; c *= h; d = (d + y) * h; }
  P[0] = a; P[8] = b; P[5] = c; P[9] = d; cam3.projectionMatrixInverse.copy(cam3.projectionMatrix).invert();
}
let dichte = Math.min(devicePixelRatio || 1, 3);
function size() {
  layoutPanel(); r.setPixelRatio(dichte); r.setSize(innerWidth, innerHeight, false); const s = r.getDrawingBufferSize(new THREE.Vector2()); rt.setSize(s.x / 2 | 0, s.y / 2 | 0); clampCam(kam, area()); clampCam({ cx: 0, cy: 0, z: 1 }, area()); neu = true;
}
function draw() {
  if (hautNeu) haut();
  const m = karte(), w = innerWidth, h = innerHeight; kamera(m); UB.ab.value.set(m.cx - m.ax / m.s, m.cy - m.ay / m.s, w / m.s, h / m.s); UB.px.value.set(2.2 * m.s / w, 2.2 * m.s / h);
  { const c = Math.cos(winkel), s = Math.sin(winkel), a = ((Math.atan2(.93 * s - .36 * c, .93 * c + .36 * s) / Math.PI * 3) % 6 + 6) % 6, i = Math.floor(a) % 6; RK.value.fill(0); RK.value[i] = 1 - (a - Math.floor(a)); RK.value[(i + 1) % 6] = a - Math.floor(a); }   // Richtung des Kantenlichts am Körper
  dreh.rotation.y = drehS.rotation.y = winkel; szene.updateMatrixWorld(true); spiegel.updateMatrixWorld(true); skel.update();
  r.setRenderTarget(rt); r.setClearColor(0, 0); r.clear(); r.render(spiegel, cam3); r.setRenderTarget(null); r.setClearColor(0x070b0a, 1); r.clear(); r.render(sB, c2); r.render(szene, cam3);
}

/* ---------- Muskeln: leuchten bei der Übung oder nach dem Antippen ---------- */
const pt = new THREE.WebGLRenderTarget(1, 1), px1 = new Uint8Array(4);
function groupAt(x, y) {
  const u = mats[0].uniforms; if (hautNeu) haut(); kamera(karte(), [x, y]); u.wahl.value = 1; const da = szene.children[0].children.filter(m => m.material === mats[4] && m.visible); da.forEach(m => { m.visible = false; }); s0.visible = s1.visible = false; dreh.rotation.y = winkel; szene.updateMatrixWorld(true); skel.update();
  r.setRenderTarget(pt); r.setClearColor(0xffffff, 1); r.clear(); r.render(szene, cam3); r.readRenderTargetPixels(pt, 0, 0, 1, 1, px1); r.setRenderTarget(null);
  u.wahl.value = 0; s0.visible = s1.visible = true; da.forEach(m => { m.visible = true; }); neu = true; const k = Math.round(px1[0] / 20); return GROUPS[k] || null;
}
function leuchten(dt) {
  let an = false; const e = UEBUNG[state.ex], g = GROUPS.indexOf(state.sel);
  for (let i = 0; i < NG; i++) { const z = Math.max(e ? e[i] : 0, i === g ? 1 : 0), a = AN.value[i], n = a + (z - a) * Math.min(1, dt * 6); AN.value[i] = Math.abs(z - n) < .004 ? z : n; if (AN.value[i] !== a) neu = true; an = an || AN.value[i] > 0; }
  if (an) { PULS.value = .5 + .5 * Math.sin(performance.now() / 520); neu = true; }
}
function select(g) {
  state.sel = g; neu = true; document.querySelectorAll('.sl[data-g]').forEach(el => el.classList.toggle('sel', el.dataset.g === g));
  $('tip').hidden = !g; if (g) { $('tipName').textContent = gLabel(g); $('tipVal').textContent = state.groups[g] + ' %'; }
}

/* ---------- Drehen, Antippen, Zoomen ---------- */
const JE_PX = .0125, pts = new Map(), el = r.domElement; let geste = null, tippZeit = 0, vel = 0, ziehen = false, zielW = null;
const BLICK = { stand: 0, q34: 37.5, side: 90, back: 180 };
function markView() { const w = ((winkel / RAD) % 360 + 360) % 360; document.querySelectorAll('[data-view]').forEach(b => b.classList.toggle('on', Math.abs(w - BLICK[b.dataset.view]) < 1 || Math.abs(w - 360 - BLICK[b.dataset.view]) < 1)); }
document.querySelectorAll('[data-view]').forEach(b => b.addEventListener('click', () => { const z = BLICK[b.dataset.view] * RAD; vel = 0; zielW = winkel + Math.atan2(Math.sin(z - winkel), Math.cos(z - winkel)); document.querySelectorAll('[data-view]').forEach(x => x.classList.toggle('on', x === b)); }));
el.addEventListener('pointerdown', e => {
  el.setPointerCapture(e.pointerId); pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (pts.size === 1) geste = { x: e.clientX, y: e.clientY, t: performance.now(), weg: false, art: null, h: [] }; else if (geste) { geste.weg = true; ziehen = false; geste.art = 'zwei'; }
  vel = 0; zielW = null;
});
el.addEventListener('pointermove', e => {
  const p = pts.get(e.pointerId); if (!p) return;
  if (pts.size === 2) {
    const [a, b] = [...pts.values()], d0 = Math.hypot(a.x - b.x, a.y - b.y), mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2; p.x = e.clientX; p.y = e.clientY;
    const d1 = Math.hypot(a.x - b.x, a.y - b.y), nx = (a.x + b.x) / 2, ny = (a.y + b.y) / 2; panBy(nx - mx, ny - my); if (d0 > 0) zoomAt(nx, ny, d1 / d0); return;
  }
  const dx = e.clientX - p.x, dy = e.clientY - p.y, g = geste; p.x = e.clientX; p.y = e.clientY; if (!g) return;
  if (!g.weg && Math.hypot(e.clientX - g.x, e.clientY - g.y) > 8) { g.weg = true; g.art = kam.tz < 1.05 || Math.abs(e.clientX - g.x) > 1.5 * Math.abs(e.clientY - g.y) && kam.tz < 1.6 ? 'drehen' : 'schieben'; }
  if (g.art === 'drehen') { ziehen = true; winkel += dx * JE_PX; const n = performance.now(); g.h.push([n, winkel]); while (g.h.length > 2 && n - g.h[0][0] > 90) g.h.shift(); markView(); neu = true; } else if (g.art === 'schieben') panBy(dx, dy);
});
function los(e) {
  if (!pts.delete(e.pointerId) || pts.size || !geste) return; const g = geste, n = performance.now(); geste = null; ziehen = false;
  if (g.art === 'drehen') { const h = g.h; vel = h.length > 1 && n - h[h.length - 1][0] < 80 ? clamp((h[h.length - 1][1] - h[0][1]) / Math.max(.016, (h[h.length - 1][0] - h[0][0]) / 1000), -9, 9) : 0; return; }
  if (e.type === 'pointercancel' || g.weg || n - g.t > 500) return;
  if (n - tippZeit < 320) { resetCam(false); tippZeit = 0; return; } tippZeit = n; const k = groupAt(e.clientX, e.clientY); select(k === state.sel ? null : k);
}
el.addEventListener('pointerup', los); el.addEventListener('pointercancel', los);
el.addEventListener('wheel', e => { e.preventDefault(); zoomAt(e.clientX, e.clientY, Math.exp(-e.deltaY * .0015)); }, { passive: false });
addEventListener('keydown', e => { const d = { ArrowLeft: -.12, ArrowRight: .12 }[e.key]; if (d && e.target.tagName !== 'INPUT') { zielW = null; vel = 0; winkel += d; markView(); neu = true; } });

/* ---------- Regler und Knöpfe ---------- */
function setEx(x) { if (x === 'squat' && state.ex !== 'squat' && !zeig && Math.abs(Math.sin(winkel)) < .2 && Math.cos(winkel) > 0) { vel = 0; zielW = Math.round(winkel / 2 / Math.PI) * 2 * Math.PI + 35 * RAD; } state.ex = x; neu = true; document.querySelectorAll('[data-ex]').forEach(b => b.classList.toggle('on', b.dataset.ex === x)); }
document.querySelectorAll('[data-ex]').forEach(b => b.addEventListener('click', () => setEx(b.dataset.ex)));
function layoutPanel() { const c = panel.querySelector('.chips'); panel.style.setProperty('--peek', c.offsetTop + c.offsetHeight + 14 + 'px'); }
function setPanel(auf) { panel.classList.toggle('closed', !auf); grip.setAttribute('aria-expanded', String(auf)); resetCam(false); }
grip.addEventListener('click', () => setPanel(panel.classList.contains('closed'))); layoutPanel(); setPanel(!phone());
let formNeu = true; const updaters = [];
function bindSlider(input, out, get, set, gruppe) {
  const upd = () => { input.value = get(); out.textContent = get(); input.style.setProperty('--p', get() + '%'); };
  input.addEventListener('input', () => { set(+input.value); upd(); formNeu = true; beine = BEIN.includes(gruppe); if (state.sel) select(state.sel); }); upd(); updaters.push(upd);
}
bindSlider($('sMuscle'), $('vMuscle'), () => state.muscle, v => { state.muscle = v; }); bindSlider($('sFat'), $('vFat'), () => state.fat, v => { state.fat = v; });
for (const g of REIHE.map(i => GROUPS[i])) { const l = document.createElement('label'); l.className = 'sl'; l.dataset.g = g; l.innerHTML = `<span>${gLabel(g)}</span><input type="range" min="0" max="100"><b></b>`; $('groups').appendChild(l); bindSlider(l.querySelector('input'), l.querySelector('b'), () => state.groups[g], v => { state.groups[g] = v; }, g); }
function resetAll() { state.muscle = DEF.muscle; state.fat = DEF.fat; for (const g of GROUPS) state.groups[g] = DEF.group; updaters.forEach(u => u()); formNeu = true; }
$('reset').addEventListener('click', () => { resetAll(); setEx(''); select(null); beine = false; resetCam(false); });

/* ---------- Ablauf ---------- */
let t0 = 0, langsam = 0, wechsel = 0; el.style.transition = 'opacity .17s linear';
ordneUebungen(); addEventListener('resize', size); koerper(); formNeu = false; stellung(0); size(); resetCam(true); draw(); markView(); $('load').classList.add('done'); document.body.dataset.fertig = 1;
const geladen = ladeRest().then(() => { document.body.dataset.stufen = 1; }).catch(e => console.error(e));
window.avatar = { lupe(v, h) { kamera(karte()); dreh.updateMatrixWorld(true); cam3.updateMatrixWorld(true); const q = v.clone().applyMatrix4(dreh.matrixWorld).project(cam3), m = karte(), x = (q.x + 1) / 2 * innerWidth, y = (1 - q.y) / 2 * innerHeight; kam.cx = kam.tcx = (x - m.ax) / m.s + m.cx; kam.cy = kam.tcy = (y - m.ay) / m.s + m.cy; kam.z = kam.tz = innerHeight / 2 / h / fitScale(area()); draw(); return el.toDataURL('image/png'); }, state, koerper, karte: () => karte(), stellung, groupAt, select, setEx, resetCam, kam, zoomAt, geladen, an(w) { AN.value = w; }, puls(p) { PULS.value = p; }, el,
  set(o) { if (o.reset) resetAll(); if (o.muscle !== undefined) state.muscle = o.muscle; if (o.fat !== undefined) state.fat = o.fat; if (o.groups) Object.assign(state.groups, o.groups); updaters.forEach(u => u()); formNeu = true; },
  bild() { if (formNeu) { koerper(); formNeu = false; } }, zeige(t, a, ex = '', rahmen = false) { halt = true; state.ex = ''; zeit = 0; if (ex !== zeig) umschalten(ex); if (formNeu) { koerper(); formNeu = false; } winkel = a * RAD; if (ex) stellungUeb(t); else { mix = t > 0 ? 1 : 0; stellungKnie(t, mix); } if (rahmen) { state.ex = 'squat'; FOCUS = rahmenZiel(); state.ex = ''; } else FOCUS = zeig ? rahmenZiel() : FSTAND.slice(); resetCam(true); draw(); }, lauf(t, a, ex) { halt = true; state.ex = ex; if ((ex === 'squat' ? '' : ex) !== zeig) umschalten(ex === 'squat' ? '' : ex); if (formNeu) { koerper(); formNeu = false; } winkel = a * RAD; mix = ex === 'squat' ? 1 : 0; stellung(t); FOCUS = rahmenZiel(); resetCam(true); draw(); }, wert: () => [...wert], bones, dauer, get zeig() { return zeig; }, szene, weiter() { halt = false; }, nah(x, y, z, h) { const v = tv.set(x, y, z).applyMatrix4(cam3.matrixWorldInverse), c = [J.xc + F * v.x / -v.z, J.ppy - F * v.y / -v.z]; kam.cx = kam.tcx = c[0]; kam.cy = kam.tcy = c[1]; kam.z = kam.tz = innerWidth / 2 / h / fitScale(area()); draw(); resetCam(true); }, get winkel() { return winkel / RAD; }, zeit: () => zeit, dichte: () => dichte };
let halt = false, mixG = 0, mixAlt = 0, takt = 0, atmet = false;
requestAnimationFrame(function loop(t) {
  requestAnimationFrame(loop); const roh = (t - t0) / 1000 || 0, dt = Math.min(.05, roh); t0 = t; if (halt) return;
  if (formNeu) { formNeu = false; koerper(); stellung(zeit); neu = true; }
  const soll = state.ex === 'bench' || state.ex === 'pullup' ? state.ex : '';   // Bank und Klimmzug: kurz ausblenden, Haltung wechseln, einblenden
  if (soll !== zeig && !wechsel) { wechsel = t; el.style.opacity = 0; }
  if (wechsel && t - wechsel > 190) { umschalten(soll); wechsel = 0; el.style.opacity = 1; }
  if (zeig && !ruhig && !wechsel) { zeit = (zeit + dt) % dauer(zeig); stellung(zeit); neu = true; }
  const uebt = state.ex === 'squat' && !zeig;
  if (!zeig && !wechsel && (uebt || mix > 0)) {                              // aus dem Stand hinein; nach „Aus“ erst aufrichten, dann zurück in den Stand
    if (ruhig) { zeit = 1.05; mix = uebt ? 1 : 0; stellung(zeit); neu = mix !== mixAlt || neu; mixAlt = mix; }
    else { if (uebt) { if (mix === 0) zeit = 0; mix = Math.min(1, mix + dt / .7); zeit = (zeit + dt) % dauer('squat'); } else if (wert[0] < .035) { mix = Math.max(0, mix - dt / .7); zeit = (zeit + dt * .25) % dauer('squat'); } else zeit = (zeit + dt) % dauer('squat');
      mixG = mix * mix * (3 - 2 * mix); const m = mix; mix = mixG; stellung(zeit); mix = m; neu = true; }
    langsam = roh < .2 ? langsam * .97 + roh * .03 : langsam; if (langsam > .034 && dichte > 2) { dichte = Math.max(2, dichte - .5); langsam = .012; size(); } }      // ist das Gerät zu langsam, etwas gröber zeichnen
  if (!zeig && !wechsel && mix === 0 && !ruhig) {                            // Stand: ruhig atmen, nach einer Weile ohne Berührung wieder still (spart Akku)
    still = uebt || pts.size || neu ? 0 : still + dt; const zA = still < 40 ? 1 : 0; atemA += (zA - atemA) * Math.min(1, dt * .8); if (atemA > .004) { atemT += dt; takt += dt; if (takt > .028) { takt = 0; const p = atemT * 1.42 % (2 * Math.PI); ruheW = atemA * (p < 2.5 ? -Math.cos(p / 2.5 * Math.PI) : Math.cos((p - 2.5) / (2 * Math.PI - 2.5) * Math.PI)) * .75; stellungKnie(0, 0, ruheW); atmet = true; } } else ruheW = 0; } else { still = 0; atemA = Math.min(1, atemA); }
  { const z = rahmenZiel(); let d = 0; for (let i = 0; i < 4; i++) { const v = (z[i] - FOCUS[i]) * Math.min(1, dt * 5); if (Math.abs(z[i] - FOCUS[i]) > .05) { FOCUS[i] += v; d = 1; } } if (d) { if (kam.tz < 1.02) { kam.cx = kam.tcx = (FOCUS[0] + FOCUS[2]) / 2; kam.cy = kam.tcy = (FOCUS[1] + FOCUS[3]) / 2; } neu = true; } }
  if (zielW !== null) { winkel += (zielW - winkel) * Math.min(1, dt * 7); if (Math.abs(zielW - winkel) < .0005) { winkel = zielW; zielW = null; markView(); } neu = true; }
  if (!ziehen && Math.abs(vel) > .02) { winkel += vel * dt; vel *= Math.exp(-dt * 3.2); markView(); neu = true; }
  if (Math.abs(kam.tcx - kam.cx) + Math.abs(kam.tcy - kam.cy) > .05 || Math.abs(kam.tz - kam.z) > 1e-4) { const k = Math.min(1, dt * 10); kam.cx += (kam.tcx - kam.cx) * k; kam.cy += (kam.tcy - kam.cy) * k; kam.z += (kam.tz - kam.z) * k; neu = true; }
  { const z = schubZiel(); if (Math.abs(z - schub) > .3) { schub += (z - schub) * Math.min(1, dt * 8); neu = true; } else schub = z; }
  if (!wechsel) gelenkVorrat();
  leuchten(dt); if (neu || atmet) { neu = atmet = false; draw(); }
});

/* Offline: eigener Service Worker nur für diesen Ordner (Scope ./), unabhängig von der App */
if ('serviceWorker' in navigator && location.protocol === 'https:' && window.__labOk) navigator.serviceWorker.register('./sw.js', { scope: './' }).catch(() => {});
