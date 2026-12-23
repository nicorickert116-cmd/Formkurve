"""seite5/main.js aus seite4/main.js: kleine Dateien mit eigener Entpackung, erst starten wenn alles da ist, Bewegung aus der Aufnahme, getrennte Gelenkformen für Beine und Arme, Atem, Ausschnitt nach Blickwinkel"""
import os,re
s=open('/tmp/seite4_v11/main.js').read(); VER=os.environ.get('VER','v12'); V='seite5/'+VER+'/'
def R(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:90]); s=s.replace(a,b)
def zeile(anf,neu,ende=None):
    """ersetzt von der Zeile, die mit anf beginnt, bis vor die Zeile, die mit ende beginnt (oder nur diese eine)"""
    global s
    a=s.index('\n'+anf)+1; b=s.index('\n',a)+1 if ende is None else s.index('\n'+ende,a)+1; s=s[:a]+neu+('' if neu.endswith('\n') or not neu else '\n')+s[b:]
R("   Übungen: Kniebeuge (avatar.json), Bankdrücken und Klimmzug (uebung.json). */","   Übungen: Kniebeuge nach einer echten Bewegungsaufnahme (Schleife Bild für Bild), Bankdrücken und Klimmzug über den Weg der Stange bzw. des Körpers mit eigenem Zeitablauf.\n   Alle Daten liegen in koerper.json und uebung.json; gestartet wird erst, wenn alles da ist, damit nie ein halb geladener Körper zu sehen ist. */")
zeile("const PFAD = ",r"""const PFAD = (document.body.dataset.pfad || '') + '@VER@/', GROESSE = @GROESSE@;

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
async function auspacken(name) {
  const P = JSON.parse(await (await holen(name)).text()), roh = await entpacken(ausText(P.daten)), A = {}; P.daten = null; let o = 0;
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
const [KO, UB_, ...BILD] = await Promise.all(['koerper.json', 'uebung.json', 'studio.jpg', 'muskel.webp', 'haut2.webp', 'licht2.webp', 'haut1.webp', 'licht1.webp', 'haut0.webp', 'licht0.webp', 'haut4.webp', 'licht4.webp'].map((n, i) => i === 1 ? holen(n).then(b => () => Promise.resolve(b)) : i ? holen(n) : auspacken(n)));
""")
# --- Übungsdaten brauchen die Netzreihenfolge des Körpers: nach ihm auspacken
R("async function auspacken(name) {\n  const P = JSON.parse(await (await holen(name)).text())","async function auspacken(name, blob) {\n  const P = JSON.parse(await (blob || await holen(name)).text())")
R("i === 1 ? holen(n).then(b => () => Promise.resolve(b)) : i ? holen(n) : auspacken(n)","i ? holen(n) : auspacken(n)")
R("const [KO, UB_, ...BILD]","const [KO, UEROH, ...BILD]"); 
zeile("const reader = ","")
zeile("const J = await (await fetch","")
zeile("const { nu, nv, nt, nb, hn, ht, K, K16, KS, KS16 } = J;","const J = KO.K.J, A = KO.A, { nu, nv, nt, nb, hn, ht, K, KS } = J, TU = KO.K.tuch, UB0 = await auspacken('uebung.json', UEROH); TU.q = TU.q.map(x => x.flat()); TU.o = TU.o.map(x => x.flat());")
zeile("let S = null, UE = null;","let UE = null;")
zeile("const q16 = rd(","const { q16, gm, fl, feld, von, idx } = A, uv = new Uint16Array(nv * 2), ski = new Uint8Array(nv * 4), wgt = new Uint8Array(nv * 4), erst = new Int32Array(nu).fill(-1);\nfor (let i = nv - 1; i >= 0; i--) erst[von[i]] = i; for (let i = 0, d = 0; i < nv; i++) { const u = von[i], z = erst[u] === i ? A.uv : A.uv2, k = erst[u] === i ? u : d++; uv[2 * i] = z[2 * k]; uv[2 * i + 1] = z[2 * k + 1]; for (let c = 0; c < 4; c++) { ski[4 * i + c] = A.ski[4 * u + c]; wgt[4 * i + c] = A.wgt[4 * u + c]; } }")
R("const erst = new Int32Array(nu).fill(-1); for (let i = nv - 1; i >= 0; i--) erst[von[i]] = i;\n","")
# --- Gelenkformen
zeile("function gelenkDaten(g) {",r"""function gelenkDaten(g, name) {                                             // wenige Grundformen, daraus jede Schlüsselhaltung und Körperstufe
  const D = UB0.A; g.form = D[name + '.form']; const da = D[name + '.da'], ob = D.oben; g.koef = new Float32Array(g.koef); g.n = g.s.length; g.idx = []; for (let v = 0; v < nu; v++) if (da[v]) g.idx.push(v); g.idx = Uint16Array.from(g.idx); g.ort = g.quat.map((q, j) => kette(q, g.p[j]));
  const t = []; for (let i = 0; i < nt * 3; i += 3) if (da[idu[i]] || da[idu[i + 1]] || da[idu[i + 2]]) t.push(idu[i], idu[i + 1], idu[i + 2]); g.tri = Uint16Array.from(t); g.pkt = Uint16Array.from(new Set(t));
  g.naht = [[], []]; for (let i = 0; i < nv; i++) if (da[von[i]]) g.naht[ob[von[i]] ? 1 : 0].push(i); g.naht = g.naht.map(x => Uint16Array.from(x)); g.taste = g.s.map(() => ({ k: new Int16Array(nv * 3), n: new Int8Array(nv * 3), alt: true, nr: 0 })); return g;
}
function kette(q, p) {                                                      // Gelenkorte aus den Drehungen (Welt) und dem Ort des Beckens
  const o = new Float32Array(nb * 3); for (let i = 0; i < nb; i++) { const e = J.eltern[i]; if (i === J.becken || e < 0) { for (let c = 0; c < 3; c++) o[3 * i + c] = i === J.becken ? p[c] : J.bind[3 * i + c]; continue; }
    qa.set(q[4 * e], q[4 * e + 1], q[4 * e + 2], q[4 * e + 3]).normalize(); tv.set(J.bind[3 * i] - J.bind[3 * e], J.bind[3 * i + 1] - J.bind[3 * e + 1], J.bind[3 * i + 2] - J.bind[3 * e + 2]).applyQuaternion(qa); o[3 * i] = o[3 * e] + tv.x; o[3 * i + 1] = o[3 * e + 1] + tv.y; o[3 * i + 2] = o[3 * e + 2] + tv.z; }
  return o;
}
""","const gY = ")
R("const T = g.taste[j]; if (!T.alt) return; T.alt = false; const m = g.idx.length, R = g.r, a16 = g.n16, k0 = g.koef,","const T = g.taste[j]; if (!T.alt) return; T.alt = false; T.nr = ++tastNr; const m = g.idx.length, R = g.r, k0 = g.koef,")
a=s.index("  for (let i = 0; i < m; i++) { const v = 3 * g.idx[i], w0 = wu[v]"); b=s.index("  // Fläche in dieser Haltung",a)
s=s[:a]+"""  for (let r = 0; r < R; r++) { const a = k0[o + r], b0 = k0[L + o + r], b1 = k0[2 * L + o + r], b3 = k0[3 * L + o + r], ft = f3 * k0[4 * L + o + r], Q = g.form, z = r * 3 * nu; for (let i = 0; i < m; i++) { const v = 3 * g.idx[i], q = a + wu[v] * b0 + wu[v + 1] * b1 + wu[v + 2] * b3 + ft, p = z + v; gC[v] += q * Q[p]; gC[v + 1] += q * Q[p + 1]; gC[v + 2] += q * Q[p + 2]; } }
"""+s[b:]
a=s.index("  const K = T.k.array, N = T.n.array, Z = g.naht, fk = 32767 / GMAX;"); b=s.index("let gAkt = null",a); alt=s[a:b]
alt=alt.replace("const K = T.k.array, N = T.n.array, Z = g.naht,","const K = T.k, N = T.n,").replace("for (let i = 0; i < Z.length; i += 2) { const p = 4 * Z[i], v = 3 * g.idx[Z[i + 1]],","for (const Z of g.naht) for (let i = 0; i < Z.length; i++) { const p = 4 * Z[i], P3 = 3 * Z[i], v = 3 * von[Z[i]],").replace("K[p] =","K[P3] =").replace("K[p + 1] =","K[P3 + 1] =").replace("K[p + 2] =","K[P3 + 2] =").replace("N[p] =","N[P3] =").replace("N[p + 1] =","N[P3 + 1] =").replace("N[p + 2] =","N[P3 + 2] =").replace("  T.k.needsUpdate = T.n.needsUpdate = true;\n",""); s=s[:a]+alt+s[b:]
R("const gY = new Float32Array(nu * 3)","let tastNr = 0; const gY = new Float32Array(nu * 3)")
zeile("let gAkt = null, gTeil = -1;",r"""/* Zwei Fächer im Punktspeicher: Haltung j liegt in Fach j & 1. Beine und Arme haben eigene Wege (sb, sa), weil die Arme mit Verzögerung nachschwingen */
const FACH = [0, 1].map(i => ({ k: at(geo, 'k' + i, new Int16Array(nv * 4), 4, true), n: at(geo, 'n' + i, new Int8Array(nv * 4), 4, true), nr: [-1, -1] })); let gAkt = null;
function gelenke(g, sb, sa = sb) {
  if (gAkt !== g) { gAkt = g; for (const F of FACH) { F.k.array.fill(0); F.n.array.fill(0); F.nr = [-1, -1]; F.k.needsUpdate = F.n.needsUpdate = true; } if (g) for (const F of FACH) for (const i of g.naht[1]) F.k.array[4 * i + 3] = 32767; } if (!g) { KW.value.set(0, 0, 0, 0); return; }
  [sb, sa].forEach((s, c) => { let i = 0; while (i < g.n - 2 && s > g.s[i + 1]) i++; const u = clamp((s - g.s[i]) / (g.s[i + 1] - g.s[i]), 0, 1), w = [1 - u, u];
    for (const j of [i, i + 1]) { const F = FACH[j & 1]; KW.value.setComponent(2 * c + (j & 1), w[j - i]); gelenkTaste(g, j); const T = g.taste[j]; if (F.nr[c] === T.nr) continue; F.nr[c] = T.nr; const Z = g.naht[c], K = F.k.array, N = F.n.array; for (let q = 0; q < Z.length; q++) { const a = 4 * Z[q], b = 3 * Z[q]; K[a] = T.k[b]; K[a + 1] = T.k[b + 1]; K[a + 2] = T.k[b + 2]; N[a] = T.n[b]; N[a + 1] = T.n[b + 1]; N[a + 2] = T.n[b + 2]; } F.k.needsUpdate = F.n.needsUpdate = true; } });
}
const gelenkVorrat = () => { for (const e of zeig ? [zeig] : ['squat', 'bench', 'pullup']) { const g = UE[e].gelenk, j = g.taste.findIndex(t => t.alt); if (j >= 0) return gelenkTaste(g, j); } };      // Haltungen nach und nach im Voraus, je Bild eine
""","function korrektur(")
# --- Körper: Stufen sind immer da
R("  if (UE) for (const e of ['squat', 'bench', 'pullup']) for (const t of UE[e].gelenk.taste) t.alt = true;","  for (const e of ['squat', 'bench', 'pullup']) for (const t of UE[e].gelenk.taste) t.alt = true;")
R("S.cw[k * N3 + i] = (k < KS16 ? S.c16[k * N3 + i] / 32767 : S.c8[(k - KS16) * N3 + i] / 127) * w;","S.cw[k * N3 + i] = S.c[k * N3 + i] * w;")
R("(A[s][o] - b)","A[s][o]")
# --- Bewegung
zeile("const quat = new Int16Array(","const kinder = J.arme.map(a => { const r = [a]; for (let i = 0; i < nb; i++) if (i !== a && r.includes(J.eltern[i])) r.push(i); return r; });","\n/* ---------- Hose")
zeile("rd = reader(bytes(J.hose));","")
zeile("const hr = rd(","const { hr, hz, hgm, hnah, hi, hm, hc, hao } = A;")
R("let hoseNeu = true; const grad","const hoP = new Float32Array(hn), hoL = new Float32Array(hn); for (let i = 0; i < hn; i++) { let u = clamp((hr[3 * i + 1] - 235) / 75, 0, 1); hoP[i] = u * u * (3 - 2 * u); u = clamp((hr[3 * i] + 10) / 20, 0, 1); hoL[i] = u * u * (3 - 2 * u); }     // Anteil Becken, Anteil linker Oberschenkel\nlet hoseNeu = true; const grad")
zeile("function hose(a, b, t) {",r"""function hose(s) {                                                         // Stoff zur Tiefe s, danach an die wirkliche Haltung von Becken und Oberschenkeln angelegt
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
const KK = [0, 4, 8, 12, 1, 5, 9, 13, 2, 6, 10, 14];""","function stoffflaeche() {")
# --- Texturen
zeile("const tl = new THREE.TextureLoader()","const lade = async b => { const u = URL.createObjectURL(b), i = new Image(); i.src = u; await i.decode(); const t = new THREE.Texture(i); t.colorSpace = THREE.NoColorSpace; t.needsUpdate = true; t.onUpdate = () => URL.revokeObjectURL(u); return t; };")
zeile("const [bg, mus, haut2, licht2] = ","const [bg, mus, haut2, licht2, ...b104] = await Promise.all(BILD.map(lade));")
zeile("const half = new Uint16Array(bytes(J.mc)), R = J.mcR;","const R = J.mcR, half = new Uint16Array(2 * R * R * 4); for (let i = 0; i < 2 * R * R; i++) { for (let c = 0; c < 3; c++) half[4 * i + c] = A.mc[3 * i + c]; half[4 * i + 3] = 15360; }")
R("const stufen = [null, null, null, null, null], NR","const stufen = [[b104[2], b104[3]], [b104[0], b104[1]], null, [b104[4], b104[5]], null], NR")
zeile("async function ladeStufen() {",r"""const S = { ds: new Array(6).fill(32767), armr: KO.K.stufen.armr, gains: KO.K.stufen.gains, koef: KO.K.stufen.koef, dst: [0, 1, 2, 3, 4, 5].map(i => A['form' + i]), kfs: Float32Array.from(A.mcs, h2f),
  hst: [0, 1, 2, 3, 4].map(i => ({ m: A['hst' + i], c: A['hsc' + i], mw: new Float32Array(hn * 3), cw: new Float32Array(hn * 3 * KS), an: false })), hao: [0, 1, 2, 3, 4].map(i => A['hao' + i]) };
async function ladeRest() { for (const i of [2, 4]) { stufen[i] = await Promise.all(['haut', 'licht'].map(async n => lade(await holen(n + NR[i] + '.webp')))); hautNeu = true; neu = true; } }      // die beiden Randstufen (sehr muskulös, sehr definiert) kommen nach dem ersten Bild
""","const LICHT = `")
# --- Shader
R("attribute vec3 k0,k1,n0,n1; uniform sampler2D tG; uniform vec2 kw;","attribute vec4 k0,k1,n0,n1; uniform sampler2D tG; uniform vec4 kw; uniform float atem;")
R("#include <beginnormal_vertex>\n","float ax=abs(position.x), atO=smoothstep(392.,430.,position.y)*smoothstep(528.,478.,position.y)*smoothstep(88.,64.,ax)*mix(.35,1.,smoothstep(-25.,30.,position.z)), atU=smoothstep(350.,378.,position.y)*smoothstep(430.,392.,position.y)*smoothstep(-5.,30.,position.z)*smoothstep(80.,45.,ax); vec3 ruhe=position+normal*atem*(atO*2.3+atU*1.8);      // Atem hebt Brustkorb und Bauch um wenige Millimeter\n#include <beginnormal_vertex>\n")
R("#include <begin_vertex>\n#include <skinning_vertex>\n","vec3 transformed=ruhe;\n#include <skinning_vertex>\n")
R("vec3 p=position+2.*cross(r.xyz,cross(r.xyz,position)+r.w*position)","vec3 p=ruhe+2.*cross(r.xyz,cross(r.xyz,ruhe)+r.w*ruhe)")
R("if(kw.x+kw.y>0.){ mat3 L=mat3(bindMatrixInverse)*mat3(boneMatX); transformed+=L*(k0*kw.x+k1*kw.y)*60.; objectNormal+=L*(n0*kw.x+n1*kw.y)*2.; }","{ vec2 q=k0.w>.5?kw.zw:kw.xy; if(q.x+q.y>0.){ mat3 L=mat3(bindMatrixInverse)*mat3(boneMatX); transformed+=L*(k0.xyz*q.x+k1.xyz*q.y)*60.; objectNormal+=L*(n0.xyz*q.x+n1.xyz*q.y)*2.; } }")
R("KW = { value: new THREE.Vector2() }","KW = { value: new THREE.Vector4() }, ATEM = { value: 0 }"); R("kw: KW,","kw: KW, atem: ATEM,")
# --- Übungen
zeile("const ABLAUF = {","const BLICKU = { bench: 59, pullup: 207 };")
zeile("const weich = t =>","""const kub = t => [((2 - t) * t - 1) * t / 2, ((3 * t - 5) * t * t + 2) / 2, ((4 - 3 * t) * t + 1) * t / 2, (t - 1) * t * t / 2], dauer = e => UE[e].n / 30;      // glatte Kurve durch die Bilder der Spur
function spur(E, t, z) { const m = E.kan, x = ((t * 30) % E.n + E.n) % E.n, a = Math.floor(x), w = kub(x - a); for (let c = 0; c < m; c++) { let v = 0; for (let k = 0; k < 4; k++) v += w[k] * E.w[((a + k - 1 + E.n) % E.n) * m + c]; z[c] = v; } return { a, w }; }
const welt = new Float32Array(nb * 4), wert = new Float32Array(8), bp = new THREE.Vector3();
function stelle(p) { const o = kette(welt, p); for (let i = 0; i < nb; i++) { bones[i].quaternion.fromArray(welt, 4 * i).normalize(); bones[i].position.fromArray(o, 3 * i); } }""")
zeile("function weg(e, t) {","")
zeile("function stellungUeb(s) {",r"""function stellungUeb(s, atem = 0, pendel = 0, beine = 0) {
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
const vz = [0, 0, 0], AX = new THREE.Vector3(1, 0, 0), BEINE = J.schenkel.flatMap(a => { const r = [a]; for (let i = 0; i < nb; i++) if (r.includes(J.eltern[i])) r.push(i); return r; }), KOPFH = []; let beineAlt = 0;
""","function hoseUeb(E) {")
R("function hoseUeb(E) { ","function hoseUeb(E, beine = 0) { "); R("hp[i] = v / 200; }\n  if (korr) korrektur();\n  stoffflaeche(); hoseNeu = false;","hp[i] = v / 200; }\n  if (beine) { HM[0].identity(); for (const k of [0, 1]) { const b = 3 * J.schenkel[k], c = 3 * J.becken, y = J.bind[b + 1] - J.bind[c + 1] + UE.becken[1], z = J.bind[b + 2] - J.bind[c + 2] + UE.becken[2]; HM[k + 1].makeRotationX(beine * RAD).setPosition(0, y - y * Math.cos(beine * RAD) + z * Math.sin(beine * RAD), z - y * Math.sin(beine * RAD) - z * Math.cos(beine * RAD)); } anlegenAn(HM[0], HM[1], HM[2]); }\n  if (korr) korrektur();\n  stoffflaeche(); hoseNeu = false; beineAlt = beine;")
R("zeig = e; zeit = 0; vel = 0; zielW = null;","zeig = e; zeit = 0; mix = 0; vel = 0; zielW = null;"); R("winkel = e ? BLICKU[e] * RAD : vorher; FOCUS = AUSSCHNITT[e];","winkel = e ? BLICKU[e] * RAD : vorher; FOCUS = rahmenZiel();"); R("KW.value.set(0, 0);","gelenke(null, 0);")
a=s.index("async function ladeUebungen() {"); b=s.index("/* ---------- Bildausschnitt",a)
s=s[:a]+r"""function ordneUebungen() {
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
const PB = 3 * J.becken, KN = [[4, 0]].length && J.bind; let mix = 0;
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
let hoseM = false; const AZ = new THREE.Vector3(0, 0, 1), LEBEN = @LEBEN@, zw = new Map(), zweig = a => { if (!zw.has(a)) { const r = [a]; for (let i = 0; i < nb; i++) if (r.includes(J.eltern[i])) r.push(i); zw.set(a, r); } return zw.get(a); };
function stellung(t) {                                                      // t in Sekunden im Ablauf der gerade gewählten Übung
  if (!zeig) return stellungKnie(t, mix, ruheAtem()); const E = UE[zeig]; spur(E, t, wert); if (ruhig) return stellungUeb(.45); stellungUeb(wert[0], wert[1], E.kan > 2 ? wert[2] : 0, E.kan > 2 ? wert[3] : 0);
}
let ruheW = 0, atemT = 0, atemA = 0, still = 0; const ruheAtem = () => ruheW;   // ruhiges Atmen im Stand

"""+s[b:]
import json as _j
R("const PB = 3 * J.becken, KN = [[4, 0]].length && J.bind; let mix = 0;","const PB = 3 * J.becken; let mix = 0;")
# --- Ausschnitt nach Blickwinkel
R("const AUSSCHNITT = { '': [23, 11, 421, 702], bench: [-82, 188, 466, 712], pullup: [16, -152, 412, 668] }; let FOCUS = AUSSCHNITT[''];","""const FSTAND = [23, 11, 421, 702]; let FOCUS = FSTAND.slice();
function rahmenZiel() {                                                    // Ausschnitt je Blickwinkel: Arme nach vorn, Hantel und Beine bleiben beim Drehen im Bild
  const e = zeig || (mix > 0 && state.ex === 'squat' ? 'squat' : ''); if (!e) return FSTAND.slice(); const T = UE[e].rahmen, x = ((winkel / 2 / Math.PI) % 1 + 1) % 1 * T.length, a = Math.floor(x) % T.length, b = (a + 1) % T.length, u = x - Math.floor(x), f = T[a].map((v, i) => v * (1 - u) + T[b][i] * u);
  f[0] -= 16; f[1] = Math.min(f[1] - 16, zeig ? 1e9 : FSTAND[1]); f[2] += 16; f[3] = Math.max(f[3] + (zeig === 'pullup' ? 6 : 38), zeig === 'pullup' ? 668 : zeig ? 0 : FSTAND[3]); const br = zeig ? 380 : 398, d = br - (f[2] - f[0]); if (d > 0) { f[0] -= d / 2; f[2] += d / 2; } return f;
}""")
R("resetCam(true); stellung(0); markView(); neu = true;","stellung(0); resetCam(true); markView(); neu = true;")
R("  if (UE) { const c = Math.cos(winkel)","  { const c = Math.cos(winkel)")
# --- Ablauf
zeile("const DAUER = nf / J.fps;","let t0 = 0, langsam = 0, wechsel = 0; el.style.transition = 'opacity .17s linear';")
zeile("addEventListener('resize', size); koerper();","ordneUebungen(); addEventListener('resize', size); koerper(); formNeu = false; stellung(0); size(); resetCam(true); draw(); markView(); $('load').classList.add('done'); document.body.dataset.fertig = 1;")
zeile("const geladen = ladeStufen()","const geladen = ladeRest().then(() => { document.body.dataset.stufen = 1; }).catch(e => console.error(e));")
R("zeige(t, a, ex = '') { halt = true; state.ex = ''; zeit = 0; if (ex !== zeig) umschalten(ex); if (formNeu) { koerper(); formNeu = false; } if (ex) stellungUeb(t); else stellung(t); winkel = a * RAD; draw(); }","bild() { if (formNeu) { koerper(); formNeu = false; } }, zeige(t, a, ex = '', rahmen = false) { halt = true; state.ex = ''; zeit = 0; if (ex !== zeig) umschalten(ex); if (formNeu) { koerper(); formNeu = false; } winkel = a * RAD; if (ex) stellungUeb(t); else { mix = t > 0 ? 1 : 0; stellungKnie(t, mix); } if (rahmen) { state.ex = 'squat'; FOCUS = rahmenZiel(); state.ex = ''; } else FOCUS = zeig ? rahmenZiel() : FSTAND.slice(); resetCam(true); draw(); }, lauf(t, a, ex) { halt = true; state.ex = ex; if ((ex === 'squat' ? '' : ex) !== zeig) umschalten(ex === 'squat' ? '' : ex); if (formNeu) { koerper(); formNeu = false; } winkel = a * RAD; mix = ex === 'squat' ? 1 : 0; stellung(t); FOCUS = rahmenZiel(); resetCam(true); draw(); }, wert: () => [...wert], bones, dauer")
a=s.index("  const soll = UE && ABLAUF[state.ex]"); b=s.index("  if (zielW !== null) {",a)
s=s[:a]+"""  const soll = state.ex === 'bench' || state.ex === 'pullup' ? state.ex : '';   // Bank und Klimmzug: kurz ausblenden, Haltung wechseln, einblenden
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
"""+s[b:]
R("  if (UE && !wechsel && (zeig || state.ex === 'squat')) gelenkVorrat();","  if (!wechsel) gelenkVorrat();"); R("let halt = false;","let halt = false, mixG = 0, mixAlt = 0, takt = 0, atmet = false;")
R("leuchten(dt); if (neu) { neu = false; draw(); }","leuchten(dt); if (neu || atmet) { neu = atmet = false; draw(); }")
# Kniebeuge von vorn: in die Schrägansicht drehen, dort ist die Bewegung zu sehen
R("function setEx(x) { state.ex = x; neu = true;","function setEx(x) { if (x === 'squat' && state.ex !== 'squat' && !zeig && Math.abs(Math.sin(winkel)) < .2 && Math.cos(winkel) > 0) { vel = 0; zielW = Math.round(winkel / 2 / Math.PI) * 2 * Math.PI + 35 * RAD; } state.ex = x; neu = true;")
# Knochen, die beim Atmen im Stand mitgehen
import subprocess,sys
sys.argv=['x']; from squat import B
s=s.replace('@LEBEN@',str([B['spine_03'],B['neck_01'],B['clavicle_l'],B['clavicle_r']])); s=s.replace("KOPFH = []","KOPFH = "+str([i for n,i in B.items() if n in('head','neck_01')]))
G_={n:os.path.getsize(V+n) for n in ('koerper.json','uebung.json','studio.jpg','muskel.webp','haut2.webp','licht2.webp','haut1.webp','licht1.webp','haut0.webp','licht0.webp','haut4.webp','licht4.webp')}
s=s.replace('@VER@',VER).replace('@GROESSE@',_j.dumps(G_)); open('seite5/main.js','w').write(s)
h=open('/tmp/seite4_v11/index.html').read().replace('Version 11','Version '+VER[1:]).replace('./style.css"',f'./style.css?{VER}"').replace("import('./main.js')",f"import('./main.js?{VER}')"); open('seite5/index.html','w').write(h)
