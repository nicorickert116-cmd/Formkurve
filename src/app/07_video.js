/* ---------- Übungsvideos ----------
   Kurze Schleifen ohne Ton mit dem Avatar. Dateien: video/<id>-<v>.mp4 (540 × 810, eine Wiederholung, etwa 230 bis 300 KB) und video/<id>-<v>.webp (Standbild).
   v = Fassung: bei einem neuen Video erhöhen, die Dateinamen sind dauerhaft gespeichert. z = Vergrößerung im kleinen Bild, x/y = Mittelpunkt davon in Prozent.
   Neues Video: Dateien ablegen, hier eintragen, das Standbild zusätzlich in ASSETS in sw.js aufnehmen (build.py prüft das). */
const VIDEO = {
  klimmzuege: { v: 1, z: 1.5, x: 50, y: 7 },
  kh_curls: { v: 1, z: 1.5, x: 50, y: 5 },
  hammercurls: { v: 1, z: 1.5, x: 50, y: 5 },
  kh_rudern: { v: 2, z: 1.35, x: 58, y: 42 },
  latziehen: { v: 1, z: 1.4, x: 50, y: 42 },
  pushdown: { v: 1, z: 1.7, x: 49, y: 14 },
  seitheben_maschine: { v: 1, z: 1.25, x: 55, y: 57 },
  butterfly: { v: 1, z: 1.3, x: 32, y: 38 },
  schulter_maschine: { v: 1, z: 1.4, x: 56, y: 9 },
  brustpresse: { v: 1, z: 1.38, x: 47, y: 40 },
  schraeg_presse: { v: 1, z: 1.42, x: 51, y: 50 },
  seitheben: { v: 1, z: 1.13, x: 48, y: 49 },
  bank_kh: { v: 1, z: 1.14, x: 53, y: 69 },
  bankdruecken: { v: 1, z: 1.12, x: 70, y: 69 },
  kh_schulter: { v: 1, z: 1.3, x: 58, y: 8 },
  liegestuetz: { v: 1, z: 1.13, x: 50, y: 52 },
  kniebeuge: { v: 1, z: 1.13, x: 50, y: 40 }
};
const VID_CACHE = 'fk-video';                                                  // eigener Speicher, bleibt bei App-Updates erhalten
const vidFile = (id, art) => 'video/' + id + '-' + VIDEO[id].v + '.' + art;
const vidHref = id => new URL(vidFile(id, 'mp4'), document.baseURI).href;
const vidStore = async () => { try { return 'caches' in window ? await caches.open(VID_CACHE) : null; } catch (e) { return null; } };
const calmMotion = () => !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
/* Video holen: erst aus dem Speicher, sonst aus dem Netz. Als blob-Adresse, weil Safari Videos aus dem Offline-Speicher sonst nicht abspielt. */
const vidUrls = {};
function vidLoad(id) {
  if (!vidUrls[id]) vidUrls[id] = (async () => {
    const url = vidHref(id), c = await vidStore();
    let res = null; try { res = c && await c.match(url); } catch (e) {}
    if (!res) { res = await fetch(url); if (!res.ok) throw new Error('Video ' + res.status); if (c) { try { await c.put(url, res.clone()); } catch (e) {} } }
    return URL.createObjectURL(new Blob([await res.arrayBuffer()], { type: 'video/mp4' }));
  })().catch(e => { delete vidUrls[id]; throw e; });
  return vidUrls[id];
}
/* Alle Videos kurz nach dem Start für offline speichern (die aus dem eigenen Plan zuerst), alte Fassungen entfernen */
async function vidPrefetch() {
  if (navigator.onLine === false || (navigator.connection && navigator.connection.saveData)) return;
  const c = await vidStore(); if (!c) return;
  const mine = new Set(); ((S.settings && S.settings.templates) || []).forEach(t => (t.exercises || []).forEach(e => mine.add(e.id)));
  const ids = Object.keys(VIDEO).sort((a, b) => mine.has(b) - mine.has(a)), want = new Set(ids.map(vidHref));
  try {
    for (const r of await c.keys()) if (!want.has(r.url)) await c.delete(r);
    for (const id of ids) if (!await c.match(vidHref(id))) { const res = await fetch(vidHref(id)); if (res.ok) await c.put(vidHref(id), res); }
  } catch (e) {}
}
function VidPlayer({ id, big, onFail }) {
  const el = useRef(null), play = useRef(null), [on, setOn] = useState(false);
  useEffect(() => {
    const m = el.current; let off = false, seen = true, io = null;
    m.muted = m.defaultMuted = true; m.setAttribute('muted', ''); m.setAttribute('playsinline', '');
    try { m.disablePictureInPicture = true; m.disableRemotePlayback = true; } catch (e) {}
    play.current = () => {
      if (off || !m.src) return;
      if (seen && !document.hidden && (big || !S.sheet)) { const p = m.play(); if (p && p.catch) p.catch(() => {}); } else m.pause();
    };
    const go = () => play.current();
    vidLoad(id).then(u => { if (!off) { m.src = u; go(); } }).catch(() => { if (!off && onFail) onFail(); });
    if ('IntersectionObserver' in window) { io = new IntersectionObserver(l => { seen = l[l.length - 1].isIntersecting; go(); }); io.observe(m); }   // außerhalb des Bildschirms anhalten (Akku)
    document.addEventListener('visibilitychange', go);
    return () => { off = true; if (io) io.disconnect(); document.removeEventListener('visibilitychange', go); m.pause(); m.removeAttribute('src'); m.load(); };
  }, [id]);
  useEffect(() => { if (play.current) play.current(); }, [!!S.sheet]);
  return html`<video ref=${el} class=${on ? 'on' : ''} loop muted preload="auto" aria-hidden="true" tabindex="-1" onClick=${() => play.current && play.current()} onPlaying=${() => setOn(true)}></video>`;
}
/* kleines Bild neben dem Übungsnamen: nur die Übung, die dran ist, bewegt sich */
function ExVid({ id, name, live }) {
  const v = VIDEO[id], run = live && !calmMotion();
  return html`<button class="ex-vid" style=${`--z:${v.z};--x:${v.x}%;--y:${v.y}%`} aria-label=${'Video groß ansehen: ' + name} onClick=${() => { S.sheet = { type: 'video', id, name }; commit(); }}>
    <img src=${vidFile(id, 'webp')} alt="" decoding="async" />
    ${run ? html`<${VidPlayer} key=${id} id=${id} />` : html`<span class="ex-vid-play" aria-hidden="true"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M8 5.5v13l11-6.5z"/></svg></span>`}</button>`;
}
function VideoSheet({ sh, onClose }) {
  const [fail, setFail] = useState(false);
  return html`<${Sheet} onClose=${onClose} label=${'Video: ' + sh.name}>
    <h2 class="h2">${sh.name}</h2>
    <div class="vid-big"><img src=${vidFile(sh.id, 'webp')} alt=${sh.name + ', Ausführung'} /><${VidPlayer} id=${sh.id} big onFail=${() => setFail(true)} /></div>
    <p class="small muted" style="margin:0">${fail ? 'Das Video braucht beim ersten Mal kurz Internet. Danach läuft es auch offline.' : 'Rot zeigt die Muskeln, die arbeiten. Beim Anspannen werden sie dicker.'}</p>
    <button class="btn primary block" onClick=${onClose}>Fertig</button></${Sheet}>`;
}
