/* Avatar-Labor: echter 3D-Avatar im Gemini-Look (Formkurve, Testseite – nicht Teil der App).
   Ein Netz und ein Skelett für alle Körperstufen: 0 schwach, 1 untrainiert, 2 sportlich, 3 sehr muskulös, 4 mehr Körperfett, 5 sehr definiert.
   Form und Haut der Stufen 1 bis 5 stammen aus den Gemini-Drehvideos, Stufe 0 ist aus Stufe 1 weitergerechnet. Die Regler verschieben die Netzpunkte und mischen die Haut:
   Gesamtmuskulatur 0 → 64 → 82 → 100 = Stufe 0 → 1 → 2 → 3 (50 = Durchschnitt), Körperfett 0 → 35 → 100 = Stufe 5 → neutral → 4, Gruppenregler nur an ihrer Muskelgruppe.
   Übungen: Kniebeuge (avatar.json), Bankdrücken und Klimmzug (uebung.json). */
import * as THREE from 'three';
const $ = i => document.getElementById(i), RAD = Math.PI / 180, clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const GROUPS = ['Brust', 'Rücken', 'Schultern', 'Bizeps', 'Trizeps', 'Beine', 'Po & Beinbeuger', 'Waden', 'Rumpf', 'Nacken', 'Unterarme'], NG = GROUPS.length, REIHE = [9, 2, 0, 1, 3, 4, 10, 8, 6, 5, 7], gLabel = g => (g === 'Rumpf' ? 'Bauch' : g);
const UEBUNG = { bench: [1, 0, .5, 0, .55, 0, 0, 0, 0, 0, 0], squat: [0, 0, 0, 0, 0, 1, .8, 0, 0, 0, 0], pullup: [0, 1, .3, .6, 0, 0, 0, 0, 0, .35, .5] };
const DEF = { muscle: 50, fat: 50, group: 50 }, SPANNE = 60, K1 = 64, K2 = 82;
const state = { muscle: DEF.muscle, fat: DEF.fat, groups: Object.fromEntries(GROUPS.map(g => [g, DEF.group])), ex: '', sel: null };
const PFAD = document.body.dataset.pfad || '';
const J = await (await fetch(PFAD + 'avatar.json')).json(), bytes = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer;

/* ---------- Körper: Punkte der Stufe 2 und Verschiebung zu den Stufen 1, 3, 4, 5 ---------- */
const reader = b => { let o = 0; return (T, n) => { const a = new T(b, o, n); o += a.byteLength + 3 & ~3; return a; }; };
const { nu, nv, nt, nb, hn, ht, K, K16, KS, KS16 } = J; let rd = reader(bytes(J.body));
let S = null, UE = null;                                                  // Daten der Stufen 0, 1, 3, 4, 5 (stufen.json) und der Übungen (uebung.json), kommen nach dem ersten Bild
const q16 = rd(Uint16Array, nu * 3), gm = rd(Uint8Array, nu * NG), fl = rd(Uint8Array, nu * 4), feld = rd(Uint8Array, nu * NG), von = rd(Uint16Array, nv), uv = rd(Uint16Array, nv * 2), ski = rd(Uint8Array, nv * 4), wgt = rd(Uint8Array, nv * 4), idx = rd(Uint16Array, nt * 3);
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
function gelenkDaten(g) {                                                   // aus uebung.json: wenige Grundformen, daraus jede Haltung und Körperstufe
  g.idx = new Uint16Array(bytes(g.idx)); g.f16 = new Int16Array(bytes(g.f16)); g.f8 = new Int8Array(bytes(g.f8)); g.koef = new Float32Array(bytes(g.koef)); g.n = g.s.length; const drin = new Uint8Array(nu); for (const v of g.idx) drin[v] = 1;
  const t = []; for (let i = 0; i < nt * 3; i += 3) if (drin[idu[i]] || drin[idu[i + 1]] || drin[idu[i + 2]]) t.push(idu[i], idu[i + 1], idu[i + 2]); g.tri = Uint16Array.from(t); g.naht = []; const zu = new Int32Array(nu).fill(-1); g.idx.forEach((v, i) => { zu[v] = i; }); for (let i = 0; i < nv; i++) if (zu[von[i]] >= 0) g.naht.push(i, zu[von[i]]);
  g.pkt = Uint16Array.from(new Set(t)); g.taste = g.s.map(() => ({ k: new THREE.BufferAttribute(new Int16Array(nv * 4), 4, true), n: new THREE.BufferAttribute(new Int8Array(nv * 4), 4, true), alt: true })); return g;
}
const erst = new Int32Array(nu).fill(-1); for (let i = nv - 1; i >= 0; i--) erst[von[i]] = i;
const gY = new Float32Array(nu * 3), gN = new Float32Array(nu * 3), gM = new Float32Array(nu * 3), gC = new Float32Array(nu * 3), GMAX = 60;
function gelenkTaste(g, j) {
  const T = g.taste[j]; if (!T.alt) return; T.alt = false; const m = g.idx.length, R = g.r, a16 = g.n16, k0 = g.koef, L = g.n * R, o = j * R, f3 = GW[3] / 1.5, c = new Float32Array(R), M = new Float32Array(nb * 9);
  for (let i = 0; i < nb; i++) { qa.fromArray(g.quat[j], 4 * i).normalize(); const e = m4.makeRotationFromQuaternion(qa).elements, z = 9 * i; M[z] = e[0]; M[z + 1] = e[4]; M[z + 2] = e[8]; M[z + 3] = e[1]; M[z + 4] = e[5]; M[z + 5] = e[9]; M[z + 6] = e[2]; M[z + 7] = e[6]; M[z + 8] = e[10]; }
  gC.fill(0);
  for (let i = 0; i < m; i++) { const v = 3 * g.idx[i], w0 = wu[v], w1 = wu[v + 1], w3 = wu[v + 2]; let x = 0, y = 0, z = 0;
    for (let r = 0; r < R; r++) { const q = k0[o + r] + (S ? w0 * k0[L + o + r] + w1 * k0[2 * L + o + r] + w3 * k0[3 * L + o + r] + f3 * k0[4 * L + o + r] : 0); if (r < a16) { const p = 3 * (r * m + i); x += q * g.f16[p]; y += q * g.f16[p + 1]; z += q * g.f16[p + 2]; } else { const p = 3 * ((r - a16) * m + i); x += q * g.f8[p]; y += q * g.f8[p + 1]; z += q * g.f8[p + 2]; } }
    gC[v] = x; gC[v + 1] = y; gC[v + 2] = z; }
  // Fläche in dieser Haltung: Knochenverformung und Verschiebung, daraus die Flächenrichtung
  const P = g.ort; for (const u of g.pkt) { const v = 3 * u, e = 4 * erst[u], h = 9 * ski[e], X = xu[v], Y = xu[v + 1], Z = xu[v + 2], a = nn[v], b = nn[v + 1], d = nn[v + 2]; let x = 0, y = 0, z = 0, na = 0, nb_ = 0, nc = 0;
    for (let q = 0; q < 4; q++) { const w = wgt[e + q] / 255; if (!w) continue; const B = ski[e + q], n = 9 * B, l = 3 * B, X0 = X - J.bind[l], Y0 = Y - J.bind[l + 1], Z0 = Z - J.bind[l + 2]; x += w * (M[n] * X0 + M[n + 1] * Y0 + M[n + 2] * Z0 + P[j][l]); y += w * (M[n + 3] * X0 + M[n + 4] * Y0 + M[n + 5] * Z0 + P[j][l + 1]); z += w * (M[n + 6] * X0 + M[n + 7] * Y0 + M[n + 8] * Z0 + P[j][l + 2]);
      na += w * (M[n] * a + M[n + 1] * b + M[n + 2] * d); nb_ += w * (M[n + 3] * a + M[n + 4] * b + M[n + 5] * d); nc += w * (M[n + 6] * a + M[n + 7] * b + M[n + 8] * d); }
    const cx = gC[v], cy = gC[v + 1], cz = gC[v + 2]; gY[v] = x + M[h] * cx + M[h + 1] * cy + M[h + 2] * cz; gY[v + 1] = y + M[h + 3] * cx + M[h + 4] * cy + M[h + 5] * cz; gY[v + 2] = z + M[h + 6] * cx + M[h + 7] * cy + M[h + 8] * cz; gM[v] = na; gM[v + 1] = nb_; gM[v + 2] = nc; gN[v] = gN[v + 1] = gN[v + 2] = 0; }
  const t = g.tri; for (let f = 0; f < t.length; f += 3) { const i = t[f] * 3, l = t[f + 1] * 3, k = t[f + 2] * 3, ax = gY[l] - gY[i], ay = gY[l + 1] - gY[i + 1], az = gY[l + 2] - gY[i + 2], bx = gY[k] - gY[i], by = gY[k + 1] - gY[i + 1], bz = gY[k + 2] - gY[i + 2], x = ay * bz - az * by, y = az * bx - ax * bz, z = ax * by - ay * bx;
    gN[i] += x; gN[i + 1] += y; gN[i + 2] += z; gN[l] += x; gN[l + 1] += y; gN[l + 2] += z; gN[k] += x; gN[k + 1] += y; gN[k + 2] += z; }
  const K = T.k.array, N = T.n.array, Z = g.naht, fk = 32767 / GMAX;
  for (let i = 0; i < Z.length; i += 2) { const p = 4 * Z[i], v = 3 * g.idx[Z[i + 1]], x = gC[v], y = gC[v + 1], z = gC[v + 2], h = 9 * ski[p], l = 1 / (Math.sqrt(gN[v] * gN[v] + gN[v + 1] * gN[v + 1] + gN[v + 2] * gN[v + 2]) || 1), g0 = Math.min(Math.max(Math.abs(x), Math.abs(y), Math.abs(z)) / .15, 1) * (1 - fest[p + 1] / 255) * 63.5, dx = gN[v] * l - gM[v], dy = gN[v + 1] * l - gM[v + 1], dz = gN[v + 2] * l - gM[v + 2];
    K[p] = clamp(x * fk, -32767, 32767); K[p + 1] = clamp(y * fk, -32767, 32767); K[p + 2] = clamp(z * fk, -32767, 32767); N[p] = clamp((M[h] * dx + M[h + 3] * dy + M[h + 6] * dz) * g0, -127, 127); N[p + 1] = clamp((M[h + 1] * dx + M[h + 4] * dy + M[h + 7] * dz) * g0, -127, 127); N[p + 2] = clamp((M[h + 2] * dx + M[h + 5] * dy + M[h + 8] * dz) * g0, -127, 127); }
  T.k.needsUpdate = T.n.needsUpdate = true;
}
let gAkt = null, gTeil = -1;                                                // gerade angelegte Übung und Abschnitt
function gelenke(g, s) {                                                    // zwei Nachbarhaltungen anlegen und dazwischen gleiten
  if (!g || s <= 0 && g.s[0] === 0 && !zeig) { KW.value.set(0, 0); return; } let i = 0; while (i < g.n - 2 && s > g.s[i + 1]) i++; gelenkTaste(g, i); gelenkTaste(g, i + 1);
  if (gAkt !== g || gTeil !== i) { gAkt = g; gTeil = i; geo.setAttribute('k0', g.taste[i].k); geo.setAttribute('k1', g.taste[i + 1].k); geo.setAttribute('n0', g.taste[i].n); geo.setAttribute('n1', g.taste[i + 1].n); }
  const u = clamp((s - g.s[i]) / (g.s[i + 1] - g.s[i]), 0, 1); KW.value.set(1 - u, u);
}
const gelenkVorrat = () => { const g = zeig ? UE[zeig].gelenk : UE && UE.squat.gelenk; if (g) { const j = g.taste.findIndex(t => t.alt); if (j >= 0) gelenkTaste(g, j); } };      // die übrigen Haltungen nach und nach, je Bild eine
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
    for (let i = 0; i < N3; i++) { const w = s < 3 ? hw[3 * (i / 3 | 0) + s] : g; S.mw[i] = S.m[i] * w; for (let k = 0; k < KS; k++) S.cw[k * N3 + i] = (k < KS16 ? S.c16[k * N3 + i] / 32767 : S.c8[(k - KS16) * N3 + i] / 127) * w; }
  });
  for (let i = 0; i < hn; i++) for (let c = 0; c < 2; c++) { const o = 2 * i + c, b = hao[o], A = S && S.hao; if (zeig) { ha[o] = UE[zeig].hao[i]; continue; } let v = b; if (A) for (let s = 0; s < NS; s++) v += (s < 3 ? hw[3 * i + s] : Math.min(GW[s], 1)) * (A[s][o] - b); ha[o] = clamp(v, 0, 255); }
  if (UE) for (const e of ['squat', 'bench', 'pullup']) for (const t of UE[e].gelenk.taste) t.alt = true;
  if (UE) { const F = UE.farbe, w = GW.map(x => Math.min(x, 1)), k = 1 / Math.max(1, w.reduce((a, b) => a + b, 0) * .8), l = c => { const b = Math.log(F[0][c]); let v = b; for (let s = 0; s < NS; s++) v += k * w[s] * (Math.log(F[s + 1][c]) - b); return Math.exp(v); }; SAU.value.set(l(0), l(1), l(2)); }
  aA.needsUpdate = true; hautNeu = hoseNeu = true; bild = [-1, -1, -1];
}

/* ---------- Bewegung (Knochen je Bild) ---------- */
const quat = new Int16Array(bytes(J.quat)), ort = new Float32Array(bytes(J.ort)), koef = new Float32Array(bytes(J.koef)), nf = J.bilder;
const kinder = J.arme.map(a => { const r = [a]; for (let i = 0; i < nb; i++) if (i !== a && r.includes(J.eltern[i])) r.push(i); return r; });

/* ---------- Hose ---------- */
rd = reader(bytes(J.hose));
const hr = rd(Float32Array, hn * 3), hz = rd(Float32Array, hn * 4), hgm = rd(Uint8Array, hn * NG), hnah = rd(Uint16Array, hn * 3), hi = rd(Uint16Array, ht * 3), hm = rd(Float32Array, hn * 3), hc = rd(Int16Array, hn * 3 * K16), hd = rd(Int8Array, hn * 3 * (K - K16)), hao = rd(Uint8Array, hn * 2);
const hp = new Float32Array(hn * 3), hnm = new Float32Array(hn * 3), hf = new Float32Array(hn), ha = new Uint8Array(hn * 2), hw = new Float32Array(hn * 3), hkor = new Float32Array(hn * 3); let korr = false; const kv = new THREE.Vector3(), kw_ = new THREE.Vector3(), hg = new THREE.BufferGeometry();
const aP = at(hg, 'position', hp, 3), aN = at(hg, 'normal', hnm, 3), aF = at(hg, 'falte', hf, 1), aA = at(hg, 'offen2', ha, 2, true); at(hg, 'ruhe', hr, 3); at(hg, 'zone', hz, 4); hg.setIndex(new THREE.BufferAttribute(hi, 1));
for (const a of [aP, aN, aF, bP, bN, bS]) a.setUsage(THREE.DynamicDrawUsage);
let hoseNeu = true; const grad = new Float32Array(hn); for (const i of hi) grad[i] += 2;
function hose(a, b, t) {
  hp.set(hm);
  for (let k = 0; k < K; k++) { const grob = k < K16, c = (koef[a * K + k] * (1 - t) + koef[b * K + k] * t) / (grob ? 32767 : 127), o = (grob ? k : k - K16) * hn * 3; if (Math.abs(c) < 1e-6) continue; if (grob) for (let i = 0; i < hn * 3; i++) hp[i] += hc[o + i] * c; else for (let i = 0; i < hn * 3; i++) hp[i] += hd[o + i] * c; }
  if (S) S.hst.forEach((h, s) => { if (!h.an) return; const N3 = hn * 3; for (let i = 0; i < N3; i++) hp[i] += h.mw[i]; for (let k = 0; k < KS; k++) { const c = S.koef[s][a * KS + k] * (1 - t) + S.koef[s][b * KS + k] * t, o = k * N3; if (Math.abs(c) > 1e-5) for (let i = 0; i < N3; i++) hp[i] += h.cw[o + i] * c; } });
  if (korr) korrektur(bones[J.becken].quaternion);
  stoffflaeche();
}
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
const tl = new THREE.TextureLoader(), lade = async u => { const t = await tl.loadAsync(PFAD + u); t.colorSpace = THREE.NoColorSpace; return t; };
const [bg, mus, haut2, licht2] = await Promise.all(['studio.jpg', 'muskel.webp', 'haut2.webp', 'licht2.webp'].map(lade));
mus.anisotropy = 8;
const half = new Uint16Array(bytes(J.mc)), R = J.mcR;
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
const stufen = [null, null, null, null, null], NR = ['0', '1', '3', '4', '5']; let hautNeu = true;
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
async function ladeStufen() {
  const D = await (await fetch(PFAD + 'stufen.json')).json(), f = reader(bytes(D.form)), h = reader(bytes(D.hose)), alle = [0, 1, 2, 3, 4];
  S = { ds: D.ds, armr: D.armr, gains: D.gains, koef: D.koef.map(k => new Float32Array(bytes(k))), dst: [...alle, 5].map(() => f(Int16Array, nu * 3)), kfs: Float32Array.from(new Uint16Array(bytes(D.mcs)), h2f),
    hst: alle.map(() => ({ m: h(Float32Array, hn * 3), c16: h(Int16Array, hn * 3 * KS16), c8: h(Int8Array, hn * 3 * (KS - KS16)), mw: new Float32Array(hn * 3), cw: new Float32Array(hn * 3 * KS), an: false })), hao: alle.map(() => h(Uint8Array, hn * 2)) }; formNeu = true;
  for (const i of [1, 0, 3, 2, 4]) { stufen[i] = await Promise.all([lade(`haut${NR[i]}.webp`), lade(`licht${NR[i]}.webp`)]); hautNeu = true; neu = true; } }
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
varying vec3 vN,vP; varying vec2 vU; varying float vY,vR,vD; varying vec2 vO; varying vec3 vKa; varying vec4 vG0,vG1,vG2; attribute vec4 fest,ka0,ka1; attribute vec4 kb0,kb1; attribute vec3 k0,k1,n0,n1; uniform sampler2D tG; uniform vec2 kw; uniform float tief,mir; uniform vec4 qr[${nb}],qd[${nb}];
void main(){ vU=uv; vR=position.y; float unter=fest.x,voll=fest.y; vD=unter; vO=vec2(fest.z*1.5,fest.w); { vec4 a=mix(ka0,kb0,tief), b=mix(ka1,kb1,tief); vKa=vec3(kante(a,b),b.zw); }
int gi=gl_VertexID*3; vG0=texelFetch(tG,ivec2(gi%${GB},gi/${GB}),0); gi++; vG1=texelFetch(tG,ivec2(gi%${GB},gi/${GB}),0); gi++; vG2=texelFetch(tG,ivec2(gi%${GB},gi/${GB}),0);
#include <beginnormal_vertex>
#include <skinbase_vertex>
#include <skinnormal_vertex>
#include <begin_vertex>
#include <skinning_vertex>
if(voll>0.){ ivec4 k=ivec4(skinIndex); vec4 r=qr[k.x]*skinWeight.x+qr[k.y]*skinWeight.y+qr[k.z]*skinWeight.z+qr[k.w]*skinWeight.w, d=qd[k.x]*skinWeight.x+qd[k.y]*skinWeight.y+qd[k.z]*skinWeight.z+qd[k.w]*skinWeight.w;   // Becken: Volumen bleibt erhalten
  float l=1./length(r); r*=l; d*=l; vec3 p=position+2.*cross(r.xyz,cross(r.xyz,position)+r.w*position)+2.*(r.w*d.xyz-d.w*r.xyz+cross(r.xyz,d.xyz));
  transformed=mix(transformed,p,voll); objectNormal=mix(objectNormal,normal+2.*cross(r.xyz,cross(r.xyz,normal)+r.w*normal),voll); }
if(kw.x+kw.y>0.){ mat3 L=mat3(bindMatrixInverse)*mat3(boneMatX); transformed+=L*(k0*kw.x+k1*kw.y)*60.; objectNormal+=L*(n0*kw.x+n1*kw.y)*2.; }        // Gelenke: Form von Knie, Ellbogen, Schulter in dieser Haltung
vec4 w=modelMatrix*vec4(transformed,1.); vec3 nw=mat3(modelMatrix)*objectNormal; vY=w.y; if(mir>.5){w.y=-w.y;nw.y=-nw.y;}
vN=mat3(viewMatrix)*nw; vec4 mv=viewMatrix*w; vP=mv.xyz; gl_Position=projectionMatrix*mv;
vec4 t=projectionMatrix*(mv-vec4(0.,0.,16.*unter,0.)); gl_Position.z=t.z/t.w*gl_Position.w; }`;                                  // Haut unter der Hose liegt in der Tiefe immer hinter dem Stoff
const fHaut = a => LICHT + `
uniform sampler2D tA,tO,tM; uniform float an[11],puls,wahl; varying vec3 vN,vP; varying vec2 vU; varying float vY,vR,vD; varying vec2 vO; varying vec3 vKa; varying vec4 vG0,vG1,vG2; uniform vec3 sauber; uniform float liegt,da,mir;
${UEBL}
int gruppe(out float e){ float v[11]=float[11](vG0.x,vG0.y,vG0.z,vG0.w,vG1.x,vG1.y,vG1.z,vG1.w,vG2.x,vG2.y,vG2.z); int k=0; e=v[0]; for(int i=1;i<11;i++) if(v[i]>e){ e=v[i]; k=i; } e-=.5; return k; }   // stärkste Gruppe an dieser Stelle, e: Abstand zu ihrem Rand
void main(){ vec3 n=normalize(vN); vec3 o=texture2D(tO,vU).rgb; float tu=max(tief,ueb), ao=mix(mix(o.r,o.g,tief),o.b*vO.x,ueb), e; int k=gruppe(e);   // Verdeckung: r stehend, g unten, b ohne Hose
  if(wahl>.5){ gl_FragColor=vec4(e>0.?float(k)*20./255.:1.,0.,0.,1.); return; }                       // Antippen: Gruppe unter dem Finger
  float u2=da*.82, rein=vKa.y*da, sicht=mix(1.,vKa.x,da); eng=(1.-da)*smoothstep(.02,.25,tief)*smoothstep(445.,470.,vR)*smoothstep(548.,532.,vR);
  vec3 c=mix(studio(n,normalize(-vP),smoothstep(mix(.38,.6,tu),mix(.8,1.02,tu),min(ao,mix(o.b,1.,tu)))*(1.-.92*eng)*smoothstep(.25,.75,sicht)),studioU(n,normalize(-vP),vKa.x*smoothstep(.50,.85,vKa.z)*mix(1.,.12,liegt*smoothstep(425.,462.,vR))),u2)*gain(mix(vY,vR,.55+.45*max(ueb,smoothstep(0.,.6,tief)))), li=c; { vec3 t=texture2D(tA,vU).rgb; float h=0.; c*=mix(t,dot(t,vec3(.299,.587,.114))*vec3(1.03,.995,.965),h)*2.; } c*=mix(vec3(1.),mix(vec3(.40,.27,.23),vec3(1.),smoothstep(.14,.50,o.b)),(1.-smoothstep(.05,.4,tu))*(1.-rein));   // Achsel warm dunkel wie im Gemini-Bild, bei erhobenen Armen nicht
  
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
const TIEF = { value: 0 }, AN = { value: new Array(NG).fill(0) }, UEB = { value: 0 }, UEDA = { value: 0 }, KW = { value: new THREE.Vector2() }, PULS = { value: 0 }, RK = { value: new Array(6).fill(0) }, SAU = { value: new THREE.Vector3(.5, .5, .5) }, LIEGT = { value: 0 };
const mk = (v, f, k, m) => new THREE.ShaderMaterial({ uniforms: { tA: { value: zA.texture }, tO: { value: zO.texture }, tK: { value: kugel[k] }, g: { value: k ? J.gain[k] : GAIN }, mir: { value: m }, tief: TIEF, qr: QR, qd: QD, tM: { value: mus }, tG: { value: tG }, ueb: UEB, da: UEDA, kw: KW, rk: RK, sauber: SAU, liegt: LIEGT, an: AN, puls: PULS, wahl: { value: 0 } }, vertexShader: v, fragmentShader: f(m ? 'clamp(1.-vY/95.,0.,1.)' : '1.') });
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
const ABLAUF = { bench: [.35, 1.55, .12, 1.15], pullup: [.35, 1.25, .22, 1.65] }, BLICKU = { bench: 59, pullup: 207 };
const weich = t => t * t * t * (t * (6 * t - 15) + 10), dauer = e => ABLAUF[e].reduce((a, b) => a + b, 0);
function weg(e, t) { const [a, b, c, d] = ABLAUF[e]; t %= a + b + c + d; return t < a ? 0 : t < a + b ? weich((t - a) / b) : t < a + b + c ? 1 : 1 - weich((t - a - b - c) / d); }
function mischung(liste, i) { let v = 0; for (let s = 0; s < NS; s++) v += (s < 3 ? (i === undefined ? GW[s] : wu[3 * i + s]) : GW[s]) * liste[s]; return v; }
function stellungUeb(s) {
  const E = UE[zeig], n = UE.ns, x = clamp(s, 0, 1) * (n - 1), a = Math.min(Math.floor(x), n - 2), u = x - a, V = E.vc, c = V.length > 1 ? clamp(S ? mischung(UE.brust, UE.brustpunkt) : 0, V[0], V[V.length - 1]) : 0; let v = 0; while (v < V.length - 2 && c > V[v + 1]) v++;
  const w = V.length > 1 ? (c - V[v]) / (V[v + 1] - V[v]) : 0, zwei = w > 0 ? 2 : 1;
  for (let i = 0; i < nb; i++) {
    for (let k = 0; k < zwei; k++) { const o = (((v + k) * n + a) * nb + i), p = o + nb, q = k ? qb : qa; q.set(E.quat[4 * o], E.quat[4 * o + 1], E.quat[4 * o + 2], E.quat[4 * o + 3]).normalize(); qc.set(E.quat[4 * p], E.quat[4 * p + 1], E.quat[4 * p + 2], E.quat[4 * p + 3]).normalize(); q.slerp(qc, u);
      const z = k ? tw : tv; for (let d = 0; d < 3; d++) z.setComponent(d, E.ort[3 * o + d] * (1 - u) + E.ort[3 * p + d] * u); }
    bones[i].quaternion.copy(zwei > 1 ? qa.slerp(qb, w) : qa); bones[i].position.copy(zwei > 1 ? tv.lerp(tw, w) : tv); }
  beckenknochen(); gelenke(E.gelenk, s);
  const B = d => { const f = v => E.bar[3 * (v * n + a) + d] * (1 - u) + E.bar[3 * (v * n + a + 1) + d] * u; return f(v) * (1 - w) + (w > 0 ? f(v + 1) * w : 0); };
  for (const g of E.geraete) for (const m of g.netz) if (g.art === 'bank') m.scale.y = 1 + (S ? clamp(mischung(UE.ruecken), -7, 7) : 0) / 157; else m.position.set(B(0), B(1), B(2));
  if (hoseNeu) hoseUeb(E); const q = bones[J.becken].quaternion, o = tv.set(...UE.becken).applyQuaternion(q).negate().add(bones[J.becken].position); for (const m of stoffN) { m.quaternion.copy(q); m.position.copy(o); }
}
function hoseUeb(E) {                                                       // Stoff liegt in der Übung fest am Becken, je Körperstufe eine eigene Form
  const h = E.hose; for (let i = 0; i < hn * 3; i++) { const b = h[0][i]; let v = b; if (S) for (let s = 0; s < NS; s++) { const w = s < 3 ? hw[3 * (i / 3 | 0) + s] : Math.min(GW[s], 1); if (w) v += w * (h[s + 1][i] - b); } hp[i] = v / 200; }
  if (korr) korrektur();
  stoffflaeche(); hoseNeu = false;
}
function anlegen(e) { const a = e ? UE[e] : UE.stand, b = e ? a : UE.squat; for (const j of [0, 1]) { geo.setAttribute('ka' + j, a.att['ka' + j]); geo.setAttribute('kb' + j, b.att['ka' + j]); hg.setAttribute('ka' + j, a.hatt['ka' + j]); hg.setAttribute('kb' + j, b.hatt['ka' + j]); } }   // Verdeckung und freie Sicht zum Kantenlicht: Stand und Hocke bzw. Übung
function umschalten(e) {                                                    // zwischen Stehen und Übungshaltung wechseln (während das Bild kurz ausgeblendet ist)
  if (e === zeig) return; if (!zeig) vorher = winkel; zeig = e; zeit = 0; vel = 0; zielW = null; UEB.value = e ? 1 : 0; LIEGT.value = e === 'bench' ? 1 : 0; TIEF.value = 0; KW.value.set(0, 0); winkel = e ? BLICKU[e] * RAD : vorher; FOCUS = AUSSCHNITT[e];
  for (const n of ['bench', 'pullup']) for (const g of UE[n].geraete) for (const m of g.netz) m.visible = n === e;
  anlegen(e); if (e) { const E = UE[e]; for (let i = 0; i < nv; i++) fest[4 * i + 2] = E.ao[von[i]]; bF.needsUpdate = true; } else for (const m of stoffN) { m.quaternion.identity(); m.position.set(0, 0, 0); }
  koerper(); formNeu = false; resetCam(true); stellung(0); markView(); neu = true;
}
async function ladeUebungen() {
  const D = await (await fetch(PFAD + 'uebung.json')).json();
  for (const n of ['bench', 'pullup', 'stand', 'squat']) {
    const E = D[n]; E.att = {}; E.hatt = {}; const ka = new Uint8Array(bytes(E.kante)), hk = new Uint8Array(bytes(E.hkante)); for (let j = 0; j < 2; j++) { const a = new Uint8Array(nv * 4), b = new Uint8Array(hn * 4); for (let i = 0; i < nv * 4; i++) a[i] = ka[8 * von[i >> 2] + 4 * j + (i & 3)]; for (let i = 0; i < hn * 4; i++) b[i] = hk[8 * (i >> 2) + 4 * j + (i & 3)]; E.att['ka' + j] = new THREE.BufferAttribute(a, 4, true); E.hatt['ka' + j] = new THREE.BufferAttribute(b, 4, true); }
    if (E.gelenk) gelenkDaten(E.gelenk); if (!E.quat) continue; E.quat = new Int16Array(bytes(E.quat)); E.ort = new Float32Array(bytes(E.ort)); E.ao = new Uint8Array(bytes(E.ao)); E.hao = new Uint8Array(bytes(E.hao)); E.hose = E.hose.map(h => new Int16Array(bytes(h)));
    for (const g of E.geraete) { const G = new THREE.BufferGeometry(); at(G, 'position', Float32Array.from(new Int16Array(bytes(g.pos)), x => x / 25), 3); at(G, 'nm', new Int8Array(bytes(g.nm)), 4); at(G, 'schatten', Float32Array.from(new Uint8Array(bytes(g.ao)), x => x / 255), 1); G.setIndex(new THREE.BufferAttribute(new Uint16Array(bytes(g.idx)), 1));
      g.netz = [[dreh, mats[4]], [drehS, mats[5]]].map(([z, m]) => { const x = new THREE.Mesh(G, m); x.frustumCulled = false; x.visible = false; z.add(x); return x; }); }
  }
  D.armt = new Uint8Array(bytes(D.armt)); D.armf = new Uint8Array(bytes(D.armf)); UE = D; UEDA.value = 1; anlegen(''); formNeu = true;
}
function stellung(t) {                                                      // t in Sekunden
  if (zeig) return stellungUeb(ruhig ? .45 : weg(zeig, t));
  const x = (t * J.fps % nf + nf) % nf, a = Math.floor(x) % nf, b = (a + 1) % nf, u = x - Math.floor(x); if (bild[0] === a && bild[1] === b && bild[2] === u) return; bild = [a, b, u];
  for (let i = 0; i < nb; i++) { const o = (a * nb + i) * 4, p = (b * nb + i) * 4, m = (a * nb + i) * 3, n = (b * nb + i) * 3;
    qa.set(quat[o], quat[o + 1], quat[o + 2], quat[o + 3]).normalize(); qb.set(quat[p], quat[p + 1], quat[p + 2], quat[p + 3]).normalize(); bones[i].quaternion.copy(qa.slerp(qb, u));
    bones[i].position.set(ort[m] * (1 - u) + ort[n] * u, ort[m + 1] * (1 - u) + ort[n + 1] * u, ort[m + 2] * (1 - u) + ort[n + 2] * u); }
  J.arme.forEach((k, e) => {                                                // Arme stehen je Körperstufe etwas anders ab
    tv.set(0, 0, 0); if (S) for (let s = 0; s < NS; s++) for (let c = 0; c < 3; c++) tv.setComponent(c, tv.getComponent(c) + GW[s] * S.armr[s][3 * e + c]);
    const w = tv.length(); if (w < 1e-5) return; const p = bones[J.eltern[k]].quaternion; qc.setFromAxisAngle(tv.divideScalar(w), w).premultiply(p).multiply(qa.copy(p).invert()); const o = tw.copy(bones[k].position);
    for (const i of kinder[e]) { bones[i].quaternion.premultiply(qc); bones[i].position.sub(o).applyQuaternion(qc).add(o); } });
  beckenknochen();
  TIEF.value = J.tiefe[a] * (1 - u) + J.tiefe[b] * u; if (UE) gelenke(UE.squat.gelenk, TIEF.value); hose(a, b, u); const hb = J.hub[a] * (1 - u) + J.hub[b] * u; for (const m of stoffN) m.position.set(0, hb, 0);
}

/* ---------- Bildausschnitt, Zoom, Verschieben (Einheit: Bildpunkte des Gemini-Bilds, 432 x 720) ---------- */
const panel = $('panel'), grip = $('grip'), head = document.querySelector('.top'), phone = () => innerWidth < 900;
const safeProbe = document.createElement('div'); safeProbe.style.cssText = 'position:fixed;left:0;bottom:0;width:1px;height:env(safe-area-inset-bottom,0px);pointer-events:none;visibility:hidden'; document.body.appendChild(safeProbe);
function area() {
  const top = head.getBoundingClientRect().bottom + 10; let right = innerWidth, bottom = innerHeight - 10;
  if (phone()) bottom = innerHeight - (parseFloat(panel.style.getPropertyValue('--peek')) || 34) - safeProbe.offsetHeight - 8; else if (!panel.classList.contains('closed')) right = innerWidth - 416;
  return { x0: 10, y0: top, x1: right - 10, y1: Math.max(top + 100, bottom) };
}
const AUSSCHNITT = { '': [23, 11, 421, 702], bench: [-82, 188, 466, 712], pullup: [16, -152, 412, 668] }; let FOCUS = AUSSCHNITT['']; const kam = { cx: 0, cy: 0, z: 1, tcx: 0, tcy: 0, tz: 1 };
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
  if (UE) { const c = Math.cos(winkel), s = Math.sin(winkel), a = ((Math.atan2(.93 * s - .36 * c, .93 * c + .36 * s) / Math.PI * 3) % 6 + 6) % 6, i = Math.floor(a) % 6; RK.value.fill(0); RK.value[i] = 1 - (a - Math.floor(a)); RK.value[(i + 1) % 6] = a - Math.floor(a); }   // Richtung des Kantenlichts am Körper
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
function setEx(x) { state.ex = x; neu = true; document.querySelectorAll('[data-ex]').forEach(b => b.classList.toggle('on', b.dataset.ex === x)); }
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
const DAUER = nf / J.fps; let t0 = 0, langsam = 0, wechsel = 0; el.style.transition = 'opacity .17s linear';
addEventListener('resize', size); koerper(); stellung(0); size(); resetCam(true); draw(); markView(); $('load').classList.add('done'); document.body.dataset.fertig = 1;
const geladen = ladeStufen().then(ladeUebungen).then(() => { document.body.dataset.stufen = 1; }).catch(e => console.error(e));
window.avatar = { state, koerper, karte: () => karte(), stellung, groupAt, select, setEx, resetCam, kam, zoomAt, geladen, an(w) { AN.value = w; }, puls(p) { PULS.value = p; }, el,
  set(o) { if (o.reset) resetAll(); if (o.muscle !== undefined) state.muscle = o.muscle; if (o.fat !== undefined) state.fat = o.fat; if (o.groups) Object.assign(state.groups, o.groups); updaters.forEach(u => u()); formNeu = true; },
  zeige(t, a, ex = '') { halt = true; state.ex = ''; zeit = 0; if (ex !== zeig) umschalten(ex); if (formNeu) { koerper(); formNeu = false; } if (ex) stellungUeb(t); else stellung(t); winkel = a * RAD; draw(); }, get zeig() { return zeig; }, szene, weiter() { halt = false; }, nah(x, y, z, h) { const v = tv.set(x, y, z).applyMatrix4(cam3.matrixWorldInverse), c = [J.xc + F * v.x / -v.z, J.ppy - F * v.y / -v.z]; kam.cx = kam.tcx = c[0]; kam.cy = kam.tcy = c[1]; kam.z = kam.tz = innerWidth / 2 / h / fitScale(area()); draw(); resetCam(true); }, get winkel() { return winkel / RAD; }, zeit: () => zeit, dichte: () => dichte };
let halt = false;
requestAnimationFrame(function loop(t) {
  requestAnimationFrame(loop); const roh = (t - t0) / 1000 || 0, dt = Math.min(.05, roh); t0 = t; if (halt) return;
  if (formNeu) { formNeu = false; koerper(); stellung(zeit); neu = true; }
  const soll = UE && ABLAUF[state.ex] ? state.ex : '';                        // Bank und Klimmzug: kurz ausblenden, Haltung wechseln, einblenden
  if (soll !== zeig && !wechsel) { wechsel = t; el.style.opacity = 0; }
  if (wechsel && t - wechsel > 190) { umschalten(soll); wechsel = 0; el.style.opacity = 1; }
  if (zeig && !ruhig && !wechsel) { zeit = (zeit + dt) % dauer(zeig); stellung(zeit); neu = true; }
  const uebt = state.ex === 'squat' && !ruhig && !zeig;
  if (!zeig && !wechsel && (uebt || zeit > 0)) { zeit += dt; if (zeit >= DAUER) zeit = uebt ? zeit - DAUER : 0; stellung(zeit); neu = true; langsam = roh < .2 ? langsam * .97 + roh * .03 : langsam; if (langsam > .034 && dichte > 2) { dichte = Math.max(2, dichte - .5); langsam = .012; size(); } }   // nach „Aus“ die Wiederholung zu Ende führen; ist das Gerät zu langsam, etwas gröber zeichnen
  if (zielW !== null) { winkel += (zielW - winkel) * Math.min(1, dt * 7); if (Math.abs(zielW - winkel) < .0005) { winkel = zielW; zielW = null; markView(); } neu = true; }
  if (!ziehen && Math.abs(vel) > .02) { winkel += vel * dt; vel *= Math.exp(-dt * 3.2); markView(); neu = true; }
  if (Math.abs(kam.tcx - kam.cx) + Math.abs(kam.tcy - kam.cy) > .05 || Math.abs(kam.tz - kam.z) > 1e-4) { const k = Math.min(1, dt * 10); kam.cx += (kam.tcx - kam.cx) * k; kam.cy += (kam.tcy - kam.cy) * k; kam.z += (kam.tz - kam.z) * k; neu = true; }
  { const z = schubZiel(); if (Math.abs(z - schub) > .3) { schub += (z - schub) * Math.min(1, dt * 8); neu = true; } else schub = z; }
  if (UE && !wechsel && (zeig || state.ex === 'squat')) gelenkVorrat();
  leuchten(dt); if (neu) { neu = false; draw(); }
});

/* Offline: eigener Service Worker nur für diesen Ordner (Scope ./), unabhängig von der App */
if ('serviceWorker' in navigator && location.protocol === 'https:' && window.__labOk) navigator.serviceWorker.register('./sw.js', { scope: './' }).catch(() => {});
