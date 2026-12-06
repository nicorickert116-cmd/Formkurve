/* ---------- GPS-Tracking für Ausdauer-Einheiten ----------
   Browser: navigator.geolocation, läuft nur bei eingeschaltetem Bildschirm.
   Formkurve-App (iPhone-Hülle): Plugin BackgroundGeolocation, läuft auch gesperrt weiter.
   Punkte: [lat, lng, sekunden]; null trennt Abschnitte (nach einer Pause). */
const TR = { watch: null, nativeId: null };
function hav(a, b) {
  const R = 6371000, k = Math.PI / 180, dLat = (b[0] - a[0]) * k, dLon = (b[1] - a[1]) * k;
  const x = Math.sin(dLat / 2) ** 2 + Math.cos(a[0] * k) * Math.cos(b[0] * k) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(x)));
}
function trackElapsed(L) { if (L.fixed === false) return 0; return Math.max(0, ((L.paused ? L.pauseAt : Date.now()) - L.t0 - L.pausedMs) / 1000); }
function trackDistOf(pts) { let d = 0; for (let i = 1; i < pts.length; i++) if (pts[i] && pts[i - 1]) d += hav(pts[i - 1], pts[i]); return d; }
/* Kilometer-Zwischenzeiten aus Punkten (für GPX-Import) */
function splitsOf(pts) {
  const out = []; let d = 0, t0 = null, moving = 0, prev = null;
  for (const p of pts) {
    if (!p) { prev = null; continue; }
    if (t0 == null) t0 = p[2];
    if (prev) { const seg = hav(prev, p); const before = d; d += seg; moving += p[2] - prev[2]; if (Math.floor(d / 1000) > Math.floor(before / 1000)) out.push(Math.round(moving)); }
    prev = p;
  }
  return out;
}
function trackStart() {
  const a = S.active; if (!a || a.kind !== 'lauf') return;
  const r = a.run;
  if (!r.live || !r.live.on) r.live = { on: true, paused: false, t0: Date.now(), pausedMs: 0, pauseAt: 0, dist: 0, pts: [], splits: [], acc: null, fixed: false };
  unlockAudio(); wakeOn(); trackWatch(); touch();
}
function trackWatch() {
  trackUnwatch();
  const BG = nativePlugin('BackgroundGeolocation');
  if (BG) {
    try {
      Promise.resolve(BG.addWatcher({ backgroundMessage: 'Formkurve zeichnet deine Einheit auf.', backgroundTitle: 'Tracking läuft', requestPermissions: true, stale: false, distanceFilter: 3 }, (loc, err) => {
        if (err) { if (err.code === 'NOT_AUTHORIZED') toast('Standort nicht erlaubt. Erlaube ihn in den iPhone-Einstellungen für Formkurve („Immer“).'); return; }
        if (loc) trackPoint(loc.latitude, loc.longitude, loc.accuracy, loc.time || Date.now());
      })).then(id => { TR.nativeId = id; }).catch(() => toast('GPS konnte nicht starten.'));
    } catch (e) { toast('GPS konnte nicht starten.'); }
    return;
  }
  if (!navigator.geolocation) { toast('Dieses Gerät liefert keinen Standort.'); return; }
  TR.watch = navigator.geolocation.watchPosition(
    p => trackPoint(p.coords.latitude, p.coords.longitude, p.coords.accuracy, p.timestamp || Date.now()),
    err => toast(err.code === 1 ? 'Standort nicht erlaubt. Erlaube ihn für diese Seite in den Einstellungen.' : 'Noch kein GPS-Signal. Geh am besten ins Freie.'),
    { enableHighAccuracy: true, maximumAge: 0, timeout: 30000 });
}
function trackUnwatch() {
  if (TR.watch != null && navigator.geolocation) navigator.geolocation.clearWatch(TR.watch);
  TR.watch = null;
  const BG = nativePlugin('BackgroundGeolocation');
  if (BG && TR.nativeId) { try { BG.removeWatcher({ id: TR.nativeId }).catch(() => {}); } catch (e) {} }
  TR.nativeId = null;
}
function trackPoint(lat, lng, acc, t) {
  const a = S.active, L = a && a.run && a.run.live;
  if (!L || !L.on || L.paused) return;
  L.acc = Math.round(acc || 0);
  if (!(acc <= 35)) { commit(); return; }                       // zu ungenau
  if (L.fixed === false) { L.fixed = true; L.t0 = Date.now(); L.pausedMs = 0; L.pauseAt = 0; }  // Uhr startet mit dem ersten genauen GPS-Punkt
  const p = [Math.round(lat * 1e5) / 1e5, Math.round(lng * 1e5) / 1e5, Math.round(t / 1000)];
  const last = L.pts.length ? L.pts[L.pts.length - 1] : null;
  if (last) {
    const d = hav(last, p), dt = (t - (L.lastMs || t)) / 1000;
    if (d < Math.max(4, acc * 0.4)) { commit(); return; }       // Zittern im Stand
    if (dt > 0.5 && d / dt > 12) { commit(); return; }            // Sprung (über 43 km/h), kein Laufen
    const before = L.dist; L.dist += d;
    const k = Math.floor(L.dist / 1000);
    if (k > Math.floor(before / 1000)) {
      const el = Math.round(trackElapsed(L)), lap = el - (L.splits.length ? L.splits[L.splits.length - 1] : 0);
      L.splits.push(el); sfx('km');
      say('Kilometer ' + k + '. ' + Math.floor(lap / 60) + ' Minuten ' + (lap % 60) + '.');
    }
  }
  L.pts.push(p); L.lastMs = t;
  if (L.pts.length > 4000) L.pts = L.pts.filter((q, i) => q === null || i % 2 === 0 || i === L.pts.length - 1);
  saveActive(); commit();
}
function trackPause() { const L = S.active && S.active.run.live; if (!L || L.paused) return; L.paused = true; L.pauseAt = Date.now(); touch(); }
function trackResume() { const L = S.active && S.active.run.live; if (!L || !L.paused) return; L.pausedMs += Date.now() - L.pauseAt; L.paused = false; if (L.pts.length) L.pts.push(null); L.lastMs = 0; touch(); }
function trackStop() {
  const a = S.active, r = a && a.run, L = r && r.live; if (!L) return;
  if (L.paused) { L.pausedMs += Date.now() - L.pauseAt; L.paused = false; }
  trackUnwatch();
  const sec = Math.round(trackElapsed(L));
  if (L.dist >= 50) { r.km = Math.round(L.dist / 10) / 100; r.sec = sec; r.track = L.pts; r.splits = L.splits; }
  r.live = null; r.trackVer = (r.trackVer || 0) + 1;
  toast(L.dist >= 50 ? 'Aufgezeichnet: ' + fmt1(L.dist / 1000) + ' km in ' + fmtDur(sec) : 'Zu kurz für eine Aufzeichnung');
  saveActive(true); commit();
}
function trackDiscard() { const r = S.active && S.active.run; if (!r) return; trackUnwatch(); r.live = null; r.trackVer = (r.trackVer || 0) + 1; touch(); }
/* aktuelles Tempo: Strecke der letzten 30 Sekunden bis JETZT (wer stehen bleibt, wird langsamer bzw. „–“) */
const NOW_WIN = 30;
function trackNowPace(L, nowSec) {
  if (!L || L.paused) return null;
  const pts = L.pts, last = pts[pts.length - 1]; if (!last) return null;
  const tNow = nowSec != null ? nowSec : Date.now() / 1000;
  const tEnd = tNow - last[2] <= 10 ? last[2] : tNow, from = tEnd - NOW_WIN;  // kurze Lücken zwischen Punkten nicht als Stehen werten
  let d = 0, tStart = null;
  for (let i = pts.length - 1; i > 0; i--) {
    const a = pts[i - 1], b = pts[i]; if (!a || !b) break;
    if (b[2] <= from) break;
    const seg = hav(a, b), span = b[2] - a[2];
    if (a[2] >= from) { d += seg; tStart = a[2]; }
    else { d += span > 0 ? seg * (b[2] - from) / span : 0; tStart = from; break; }
  }
  if (tStart == null) return null;
  const t = tEnd - tStart;
  if (t < 8 || d < 15) return null;
  const p = t / (d / 1000);
  return p > 1800 ? null : p;                                      // unter 2 km/h = steht
}
/* Schnitt erst ab 100 m – vorher ist er bedeutungslos (z. B. Warten aufs GPS) */
function trackAvg(act, km, sec) {
  if (!(km >= 0.1)) return null;
  const a = ACTS[act] || ACTS.Laufen;
  if (sec / km > 3600) return null;                                // langsamer als 1 km/h
  return cardioRate({ act, km, sec });
}
/* GPX-Datei (z. B. aus Strava, Garmin, Apple Watch) einlesen */
function importGpx(file) {
  const fr = new FileReader();
  fr.onload = () => {
    try {
      const doc = new DOMParser().parseFromString(String(fr.result), 'application/xml');
      if (doc.getElementsByTagName('parsererror').length) throw new Error('xml');
      const segs = [...doc.getElementsByTagName('trkseg')];
      const groups = segs.length ? segs.map(s => [...s.getElementsByTagName('trkpt')]) : [[...doc.getElementsByTagName('trkpt'), ...doc.getElementsByTagName('rtept')]];
      const pts = [];
      groups.forEach(g => {
        if (pts.length && g.length) pts.push(null);
        g.forEach(n => {
          const lat = parseFloat(n.getAttribute('lat')), lon = parseFloat(n.getAttribute('lon'));
          const tn = n.getElementsByTagName('time')[0], t = tn ? Date.parse(tn.textContent) : NaN;
          if (isFinite(lat) && isFinite(lon)) pts.push([Math.round(lat * 1e5) / 1e5, Math.round(lon * 1e5) / 1e5, isFinite(t) ? Math.round(t / 1000) : 0]);
        });
      });
      const real = pts.filter(Boolean);
      if (real.length < 2) throw new Error('leer');
      const dist = trackDistOf(pts), hasTime = real[0][2] > 0 && real[real.length - 1][2] > real[0][2];
      const a = S.active, r = a.run;
      const slim = pts.length > 4000 ? pts.filter((q, i) => q === null || i % Math.ceil(pts.length / 4000) === 0) : pts;
      r.km = Math.round(dist / 10) / 100; r.track = slim; r.trackVer = (r.trackVer || 0) + 1;
      if (hasTime) {
        r.sec = real[real.length - 1][2] - real[0][2]; r.splits = splitsOf(pts);
        a.date = dkey(new Date(real[0][2] * 1000)); a.start = real[0][2] * 1000; a.durMin = Math.max(5, Math.ceil(r.sec / 60));
      }
      saveActive(true);
      toast('GPX importiert: ' + fmt1(dist / 1000) + ' km' + (hasTime ? ' in ' + fmtDur(r.sec) : ''));
    } catch (e) { toast('Datei nicht erkannt. Wähle eine GPX-Datei aus deiner Uhr oder Lauf-App.'); }
    commit();
  };
  fr.readAsText(file);
}
function resumeTrackingAfterReload() {
  const a = S.active, L = a && a.kind === 'lauf' && a.run && a.run.live;
  if (L && L.on) { if (L.pts.length) L.pts.push(null); if (!L.paused) setTimeout(trackWatch, 600); toast('GPS-Tracking läuft weiter'); }
}

/* ---------- Strecke als Linie (ohne Karte) ---------- */
function liveHint(acc) {
  if (acc == null) return 'Warte auf GPS-Signal … Die Zeit startet mit dem ersten genauen Punkt.';
  if (acc > 35) return 'GPS noch zu ungenau (±' + acc + ' m). Geh am besten ins Freie. Die Zeit startet, sobald es genau genug ist.';
  return 'GPS bereit, lauf los. Die Strecke erscheint nach ein paar Metern.';
}
function RouteSvg({ pts, h = 170, live, acc }) {
  const real = (pts || []).filter(Boolean);
  if (real.length < 2) return html`<div class="route-empty tiny faint">${live ? liveHint(acc) : 'Keine Strecke'}</div>`;
  const W = 320, pad = 10;
  const lat0 = real.reduce((s, p) => s + p[0], 0) / real.length, kx = Math.cos(lat0 * Math.PI / 180);
  const xs = real.map(p => p[1] * kx), ys = real.map(p => -p[0]);
  const minX = Math.min(...xs), maxX = Math.max(...xs), minY = Math.min(...ys), maxY = Math.max(...ys);
  const sc = Math.min((W - 2 * pad) / Math.max(maxX - minX, 1e-6), (h - 2 * pad) / Math.max(maxY - minY, 1e-6));
  const ox = (W - (maxX - minX) * sc) / 2, oy = (h - (maxY - minY) * sc) / 2;
  const P = p => [(p[1] * kx - minX) * sc + ox, (-p[0] - minY) * sc + oy];
  let d = '', pen = false;
  for (const p of pts) { if (!p) { pen = false; continue; } const [x, y] = P(p); d += (pen ? 'L' : 'M') + x.toFixed(1) + ',' + y.toFixed(1); pen = true; }
  const s = P(real[0]), e = P(real[real.length - 1]);
  return html`<svg class="route" viewBox=${'0 0 ' + W + ' ' + h} role="img" aria-label="Aufgezeichnete Strecke">
    <path d=${d} fill="none" stroke="var(--c)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx=${s[0]} cy=${s[1]} r="5" fill="var(--surface)" stroke="var(--c)" stroke-width="2.5"/>
    <circle cx=${e[0]} cy=${e[1]} r="5.5" fill="var(--c)" stroke="var(--surface)" stroke-width="2"/>
  </svg>`;
}
function SplitsTable({ splits, act }) {
  if (!splits || !splits.length) return null;
  const laps = splits.map((t, i) => t - (i ? splits[i - 1] : 0)), best = Math.min(...laps);
  return html`<div class="tablewrap" style="margin:0"><table><thead><tr><th>km</th><th class="n">Zeit</th><th class="n">${actSpeed(act) ? 'km/h' : 'Tempo'}</th></tr></thead><tbody>
    ${laps.map((l, i) => html`<tr><td style="padding-left:0">${i + 1}${l === best && laps.length > 1 ? html` <span class="pr">TOP</span>` : ''}</td><td class="n">${fmtDur(splits[i])}</td><td class="n" style="padding-right:0">${cardioRate({ act, km: 1, sec: l }).main}</td></tr>`)}</tbody></table></div>`;
}

/* ---------- Live-Ansicht im Ausdauer-Eintrag ---------- */
function TrackCard({ a }) {
  const r = a.run, L = r.live, act = r.act || 'Laufen', gpxRef = useRef(null);
  const app = !!Cap();
  if (L && L.on) {
    const el = trackElapsed(L), km = L.dist / 1000, avg = trackAvg(act, km, el), nowP = trackNowPace(L);
    const nowR = nowP ? cardioRate({ act, km: 1, sec: nowP }) : null, unitOf = cardioRate({ act }).unit;
    return html`<div class="card stack track-live" style="gap:12px">
      <div class="row between"><span class="eyebrow">${L.paused ? 'Pausiert' : 'Tracking läuft'}</span>
        <span class=${'gps ' + (L.acc == null ? '' : L.acc <= 15 ? 'ok' : L.acc <= 35 ? 'mid' : 'bad')}><i></i>${L.acc == null ? 'Suche GPS' : 'GPS ±' + L.acc + ' m'}</span></div>
      <div class="track-big"><div><b class="data">${km.toFixed(2).replace('.', ',')}</b><span>km</span></div><div><b class="data">${fmtDur(el)}</b><span>Zeit</span></div></div>
      <div class="grid2">
        <div><div class="eyebrow">Schnitt</div><div class="data" style="font-size:18px;margin-top:3px">${avg ? avg.main : '–'} <span class="tiny faint">${unitOf}</span></div>${!avg && html`<div class="tiny faint">ab 100 m</div>`}</div>
        <div><div class="eyebrow">Aktuell</div><div class="data" style="font-size:18px;margin-top:3px">${nowR ? nowR.main : '–'} <span class="tiny faint">${unitOf}</span></div>${!nowR && !L.paused && L.pts.length > 1 && html`<div class="tiny faint">steht</div>`}</div>
      </div>
      <${RouteSvg} pts=${L.pts} live=${true} acc=${L.acc} />
      <${SplitsTable} splits=${L.splits} act=${act} />
      ${!app && html`<p class="tiny warnline" style="margin:0">Lass den Bildschirm an. Im Browser stoppt das GPS, sobald du das Handy sperrst. In der Formkurve-App läuft es auch gesperrt weiter.</p>`}
      <div class="row" style="gap:8px">
        ${L.paused ? html`<button class="btn c grow" onClick=${trackResume}>Weiter</button>` : html`<button class="btn grow" onClick=${trackPause}>Pause</button>`}
        <button class="btn primary grow" onClick=${trackStop}>Stopp & übernehmen</button>
      </div>
      <${Confirm} label="Aufzeichnung verwerfen" yes="Verwerfen" onYes=${trackDiscard} />
    </div>`;
  }
  return html`<div class="card stack" style="gap:10px">
    <div class="row between"><b class="h3">GPS-Tracking</b>${r.track && html`<span class="tiny faint">${fmt1(r.km)} km aufgezeichnet</span>`}</div>
    ${r.track ? html`<${RouteSvg} pts=${r.track} /><${SplitsTable} splits=${r.splits} act=${act} />` : html`<p class="small muted" style="margin:0">Zeichnet Distanz, Zeit, Tempo, Kilometer-Zwischenzeiten und deine Strecke auf.${app ? '' : ' Im Browser muss der Bildschirm dafür anbleiben.'}</p>`}
    ${!quiet(a) && html`<button class="btn c block" onClick=${trackStart}>${I.pin} ${r.track ? 'Neu aufzeichnen' : 'Tracking starten'}</button>`}
    <button class="btn block" onClick=${() => gpxRef.current && gpxRef.current.click()}>GPX-Datei importieren</button>
    <input id=${'gpx-' + a.id} ref=${gpxRef} type="file" accept=".gpx,application/gpx+xml,application/xml,text/xml" hidden onChange=${e => { const f = e.target.files && e.target.files[0]; if (f) importGpx(f); e.target.value = ''; }} />
  </div>`;
}


