/* ---------- state ---------- */
const S = {
  settings: null, sessions: {}, active: null, meta: {}, loaded: false,
  tab: 'heute', showWorkout: false, sheet: null, toast: null, rest: null,
  bt: { phase: 'idle', running: false, paused: false, round: 0, end: 0, left: 0, done: 0, cfg: { ...BOX_DEF } },
  demo: null, install: null, ver: 0,
  standalone: (window.matchMedia && matchMedia('(display-mode: standalone)').matches) || navigator.standalone === true
};
const isIOS = /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
let _bump = null;
function commit() { S.ver++; if (_bump) _bump(S.ver); }
const pref = k => (S.settings ? S.settings.prefs[k] : true);
const tpl = id => (S.settings ? S.settings.templates.find(t => t.id === id) : null);
const monthOf = s => 'm-' + String(s.date).slice(0, 7);
const lsGet = k => { try { return localStorage.getItem(k); } catch (e) { return null; } };
const lsSet = (k, v) => { try { localStorage.setItem(k, v); return true; } catch (e) { return false; } };

let _sortSrc = null, _sorted = [];
function sortedSessions(src) {
  src = src || S.sessions;
  if (src !== _sortSrc) { _sortSrc = src; _sorted = Object.values(src).filter(Boolean).sort((a, b) => (b.date + b.start > a.date + a.start ? 1 : -1)); }
  return _sorted;
}
function loadOf(e, w) { return e.bw ? (Number(pref('bw')) || 0) + (w || 0) : (w || 0); }
function lastEntry(exId, excludeId) {
  for (const s of sortedSessions()) {
    if (s.id === excludeId || s.kind !== 'kraft') continue;
    const e = (s.ex || []).find(x => x.id === exId);
    if (e && e.sets && e.sets.length) return { session: s, sets: e.sets };
  }
  return null;
}
function bestE1(exId, excludeId) {
  let best = 0;
  for (const s of sortedSessions()) {
    if (s.id === excludeId || s.kind !== 'kraft') continue;
    for (const e of s.ex || []) if (e.id === exId) for (const st of e.sets || []) best = Math.max(best, e1rm(loadOf(e, st.w), st.r));
  }
  return best;
}
function sessVolume(s) { let v = 0; for (const e of s.ex || []) for (const st of e.sets || []) v += loadOf(e, st.w) * setReps(st); return v; }
function sessSets(s) { let n = 0; for (const e of s.ex || []) n += (e.sets || []).length; return n; }
function sessMetric(s) {
  if (s.kind === 'kraft') { const n = (s.ex || []).length; return { main: sessSets(s) + ' Sätze', sub: n + (n === 1 ? ' Übung' : ' Übungen') }; }
  if (s.kind === 'boxen') return { main: ((s.box && s.box.rounds) || 0) + ' × ' + fmtDur((s.box && s.box.round) || 0), sub: (s.box && s.box.art) || 'Runden' };
  if (s.kind === 'lauf') { const r = cardioRate(s.run); return { main: fmt1(s.run && s.run.km) + ' km', sub: r.main + ' ' + r.unit }; }
  return { main: '', sub: '' };
}
/* das Wichtigste einer Einheit in einem Wort: Rekorde, sonst Sätze / km / Runden */
function sessHighlight(s) {
  if (s.kind === 'kraft') { const prs = (s.ex || []).filter(e => (e.sets || []).some(x => x.pr)).length; return prs ? { main: prs + (prs === 1 ? ' Rekord' : ' Rekorde'), good: true } : { main: sessSets(s) + ' Sätze' }; }
  if (s.kind === 'lauf') return { main: fmt1(s.run && s.run.km) + ' km' };
  if (s.kind === 'boxen') return { main: ((s.box && s.box.rounds) || 0) + ' Runden' };
  return { main: '' };
}
const sessMinutes = s => (s.end && s.start ? Math.max(1, Math.round((s.end - s.start) / 60000)) : null);

/* ---------- Plan: was an welchem Tag ansteht, mit Uhrzeit ---------- */
function planFor(k) {
  const st = S.settings; if (!st) return [];
  const i = wIdx(parseDkey(k)), cal = st.cal || { skip: {}, add: {} }, skip = cal.skip[k] || [];
  const out = (st.week[i] || []).filter(id => !skip.includes(id)).map(id => ({ t: tpl(id), time: (st.times || {})[i + '|' + id] || null, once: false }));
  for (const x of cal.add[k] || []) out.push({ t: tpl(x.tpl), time: x.time || null, once: true });
  return out.filter(x => x.t).sort((a, b) => ((a.time || '99:99') < (b.time || '99:99') ? -1 : 1));
}
const doneOn = (k, id) => sortedSessions().some(s => s.date === k && s.tpl === id);
const atMs = (k, time) => { const d = parseDkey(k); const [h, m] = String(time || '00:00').split(':').map(Number); d.setHours(h || 0, m || 0, 0, 0); return d.getTime(); };
/* nächstes geplantes, noch offenes Training ab jetzt (14 Tage voraus) */
function nextPlanned() {
  const now = Date.now(), today = new Date();
  for (let d = 0; d < 14; d++) {
    const k = dkey(addDays(today, d));
    for (const x of planFor(k)) { if (doneOn(k, x.t.id)) continue; if (d === 0 && x.time && atMs(k, x.time) < now - 90 * 60000) continue; return { k, ...x }; }
  }
  return null;
}
function setWeekTime(day, id, time) { const st = S.settings; st.times = st.times || {}; if (time) st.times[day + '|' + id] = time; else delete st.times[day + '|' + id]; saveSettings(); }
/* Termin an einem Tag verschieben (toK + Uhrzeit), nur die Uhrzeit ändern (toK = k) oder absagen (toK = null) */
function moveTraining(k, id, toK, time) {
  const st = S.settings, cal = st.cal = st.cal || { skip: {}, add: {} };
  const adds = cal.add[k] || [], ai = adds.findIndex(x => x.tpl === id);
  if (ai >= 0) { adds.splice(ai, 1); if (!adds.length) delete cal.add[k]; }
  else if ((st.week[wIdx(parseDkey(k))] || []).includes(id)) { cal.skip[k] = [...(cal.skip[k] || []).filter(x => x !== id), id]; }
  if (toK) {
    const j = wIdx(parseDkey(toK)), sk = cal.skip[toK] || [];
    if ((st.week[j] || []).includes(id) && sk.includes(id) && ((st.times || {})[j + '|' + id] || null) === (time || null)) { cal.skip[toK] = sk.filter(x => x !== id); if (!cal.skip[toK].length) delete cal.skip[toK]; }
    else cal.add[toK] = [...(cal.add[toK] || []), { tpl: id, time: time || null }];
  }
  saveSettings();
}
function addOnce(k, id, time) { const st = S.settings, cal = st.cal = st.cal || { skip: {}, add: {} }; cal.add[k] = [...(cal.add[k] || []), { tpl: id, time: time || null }]; saveSettings(); }

/* ---------- storage: IndexedDB on the device, localStorage as fallback ---------- */
const Store = {
  db: null, ls: false,
  async open() {
    try {
      if (!window.indexedDB) throw new Error('no idb');
      this.db = await new Promise((res, rej) => {
        const r = indexedDB.open('formkurve', 1);
        r.onupgradeneeded = () => { const d = r.result; if (!d.objectStoreNames.contains('kv')) d.createObjectStore('kv'); if (!d.objectStoreNames.contains('sessions')) d.createObjectStore('sessions', { keyPath: 'id' }); };
        r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); r.onblocked = () => rej(new Error('blocked'));
      });
    } catch (e) { this.ls = true; }
  },
  req(store, mode, fn) {
    return new Promise((res, rej) => {
      const t = this.db.transaction(store, mode), q = fn(t.objectStore(store));
      t.oncomplete = () => res(q ? q.result : undefined); t.onerror = () => rej(t.error); t.onabort = () => rej(t.error);
    });
  },
  lsRead(k) { try { return JSON.parse(localStorage.getItem('formkurve.' + k)); } catch (e) { return null; } },
  lsWrite(k, v) { try { if (v == null) localStorage.removeItem('formkurve.' + k); else localStorage.setItem('formkurve.' + k, JSON.stringify(v)); } catch (e) { onSaveErr(e); } return Promise.resolve(); },
  async loadAll() {
    if (this.ls) return { settings: this.lsRead('settings'), active: this.lsRead('active'), meta: this.lsRead('meta') || {}, sessions: this.lsRead('sessions') || {} };
    const get = k => this.req('kv', 'readonly', s => s.get(k));
    const [settings, active, meta, list] = await Promise.all([get('settings'), get('active'), get('meta'), this.req('sessions', 'readonly', s => s.getAll())]);
    const sessions = {}; (list || []).forEach(x => { if (x && x.id) sessions[x.id] = x; });
    return { settings, active, meta: meta || {}, sessions };
  },
  put(k, v) { if (this.ls) return this.lsWrite(k, v); return this.req('kv', 'readwrite', s => (v == null ? s.delete(k) : s.put(v, k))).catch(onSaveErr); },
  putSessions(list) { if (this.ls) return this.lsWrite('sessions', S.sessions); return this.req('sessions', 'readwrite', s => { list.forEach(x => s.put(x)); }).catch(onSaveErr); },
  delSession(id) { if (this.ls) return this.lsWrite('sessions', S.sessions); return this.req('sessions', 'readwrite', s => s.delete(id)).catch(onSaveErr); },
  clearAll() {
    if (this.ls) { ['settings', 'active', 'meta', 'sessions'].forEach(k => this.lsWrite(k, null)); return Promise.resolve(); }
    return Promise.all([this.req('kv', 'readwrite', s => s.clear()), this.req('sessions', 'readwrite', s => s.clear())]).catch(onSaveErr);
  }
};
function onSaveErr(e) { toast(e && e.name === 'QuotaExceededError' ? 'Speicher voll. Sichere ein Backup und lösche alte Einheiten.' : 'Speichern hat nicht geklappt. Bitte nochmal versuchen.'); }
const DEB = {};
function debounce(name, fn, ms) { if (DEB[name]) clearTimeout(DEB[name].t); DEB[name] = { fn, t: setTimeout(() => { DEB[name] = null; fn(); }, ms) }; }
function flushSaves() { for (const k in DEB) { const d = DEB[k]; if (d) { clearTimeout(d.t); DEB[k] = null; d.fn(); } } }
function saveSettings() { debounce('settings', () => Store.put('settings', S.settings), 400); syncActive(); planReminders(); commit(); }
/* Empfehlung = Tabelle × Pausen-Stil (+30 s, wenn derselbe Muskel in dieser Einheit schon dran war) */
function styledRest(v) { const f = (REST_STYLES[pref('restStyle')] || REST_STYLES.normal)[1]; return Math.max(45, Math.round(v * f / 15) * 15); }
function muscleBefore(a, e) { const g = exGroup(e); if (!a || !a.ex || !g || g === 'Rumpf' || g === 'Ganzkörper') return false; const i = a.ex.indexOf(e); return i > 0 && a.ex.slice(0, i).some(x => exGroup(x) === g); }
function recRest(e, a) { return styledRest(stdRest(e)) + (a && pref('restMuscle') !== false && muscleBefore(a, e) ? MUSCLE_BONUS : 0); }
function restFor(e, a) { return !pref('restByReps') && isManual(e) ? e.rest : recRest(e, a); }
function saveActive(now) { const fn = () => Store.put('active', S.active || null); if (now) { if (DEB.active) { clearTimeout(DEB.active.t); DEB.active = null; } fn(); } else debounce('active', fn, 300); }
function saveMeta() { Store.put('meta', S.meta); }
function persistSession(s) { Store.putSessions([s]); }
function removeSession(id) { Store.delSession(id); }
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') { flushSaves(); autoBackup(); } else { if (S.active || S.bt.running) wakeOn(); commit(); } });
window.addEventListener('pagehide', flushSaves);

/* ---------- feedback: sound, vibration, wake lock, toast ---------- */
let AC = null;
let _voiceReady = false;
/* iPhone-App: Töne und Sprache über die App selbst (Plugin FKSound) – Web-Audio wäre im Stummmodus stumm */
const fkSound = () => nativePlugin('FKSound');
function playTones(list) { const P = fkSound(); if (!P) return false; try { Promise.resolve(P.play({ tones: list })).catch(() => {}); return true; } catch (e) { return false; } }
function unlockAudio() {
  if (fkSound()) return;
  try { if (navigator.audioSession && navigator.audioSession.type !== 'transient') navigator.audioSession.type = 'transient'; } catch (e) {} // kurze Töne über laufende Musik legen
  try { const C = window.AudioContext || window.webkitAudioContext; if (C && !AC) AC = new C(); if (AC && AC.state === 'suspended') AC.resume(); } catch (e) {}
  try { if (!_voiceReady && pref('voice') && window.speechSynthesis) { const u = new SpeechSynthesisUtterance(' '); u.volume = 0; speechSynthesis.speak(u); _voiceReady = true; } } catch (e) {}
}
/* Sprachansage (optional): Deutsch, kurz */
function say(text) {
  if (!pref('voice') || pref('sound') === false || !text) return;
  const P = fkSound(); if (P) { try { Promise.resolve(P.speak({ text, lang: 'de-DE', rate: 1.05 })).catch(() => {}); } catch (e) {} return; }
  if (!window.speechSynthesis) return;
  try { speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(text); u.lang = 'de-DE'; u.rate = 1.05;
    const v = (speechSynthesis.getVoices() || []).find(x => /^de(-|_)/i.test(x.lang)); if (v) u.voice = v; speechSynthesis.speak(u); } catch (e) {}
}
/* iPhone-App (Capacitor-Hülle): Benachrichtigungen auf dem Sperrbildschirm. Im Browser passiert hier nichts. */
const Cap = () => (window.Capacitor && typeof window.Capacitor.isNativePlatform === 'function' && window.Capacitor.isNativePlatform() ? window.Capacitor : null);
const nativePlugin = n => { const c = Cap(); return c && c.Plugins ? c.Plugins[n] : null; };
let _notifPerm = null;
/* Mitteilungs-Erlaubnis (App): fragt beim ersten Mal, danach nur noch Status */
async function nativeNotifyPerm() {
  const LN = nativePlugin('LocalNotifications'); if (!LN) return false;
  if (_notifPerm === true) return true;
  try { const p = await LN.requestPermissions(); _notifPerm = !!p && p.display === 'granted'; } catch (e) { _notifPerm = false; }
  return _notifPerm;
}
async function testNotify() {
  unlockAudio(); sfx('end');
  if (!(await nativeNotifyPerm())) { toast('Mitteilungen sind aus. Erlaube sie unter iPhone-Einstellungen → Formkurve → Mitteilungen.'); return; }
  const at = Date.now() + 6000;
  nativeNotify(103, at, 'Pause vorbei', 'So meldet sich Formkurve, auch bei gesperrtem iPhone.');
  setTimeout(() => { if (document.visibilityState === 'visible') { sfx('end'); toast('So klingt das Pausenende'); } }, 6000);
  toast('Sperr jetzt dein iPhone. In 6 Sekunden kommt die Mitteilung.');
}
/* ---------- Ton der Mitteilungen ----------
   Ohne Angabe sind Mitteilungen stumm. Der gewählte Klang wird als WAV in Library/Sounds der App gelegt,
   dort findet iOS ihn für Mitteilungen (auch bei gesperrtem iPhone; im Stummmodus nur Vibration). */
const SND_DIR = 'Sounds', SND_RX = /^fk-.*\.wav$/;
function wavB64(list, sr = 44100, peakTo = 0.9) {
  let end = 0.05; for (const t of list) end = Math.max(end, (t.t || 0) + (t.d || 0.1) + 0.05);
  const n = Math.floor(Math.min(end, 6) * sr), mix = new Float32Array(n);
  for (const t of list) {
    if (t.n) continue;
    const v = Math.max(0.0002, t.v || 0.3), d = Math.max(0.02, t.d || 0.1), s0 = Math.floor((t.t || 0) * sr), len = Math.floor(d * sr), att = 0.008 * sr, w = 2 * Math.PI * t.f / sr;
    for (let k = 0; k < len && s0 + k < n; k++) {
      const env = k < att ? 0.0001 * Math.pow(v / 0.0001, k / att) : v * Math.pow(0.0001 / v, (k - att) / Math.max(1, len - att));
      mix[s0 + k] += env * Math.sin(w * k);
    }
  }
  let pk = 0; for (let i = 0; i < n; i++) pk = Math.max(pk, Math.abs(mix[i]));
  const g = pk > 0 ? peakTo / pk : 1, b = new DataView(new ArrayBuffer(44 + n * 2)), str = (o, s) => { for (let i = 0; i < s.length; i++) b.setUint8(o + i, s.charCodeAt(i)); };
  str(0, 'RIFF'); b.setUint32(4, 36 + n * 2, true); str(8, 'WAVEfmt '); b.setUint32(16, 16, true); b.setUint16(20, 1, true); b.setUint16(22, 1, true);
  b.setUint32(24, sr, true); b.setUint32(28, sr * 2, true); b.setUint16(32, 2, true); b.setUint16(34, 16, true); str(36, 'data'); b.setUint32(40, n * 2, true);
  for (let i = 0; i < n; i++) b.setInt16(44 + i * 2, Math.max(-32767, Math.min(32767, Math.round(mix[i] * g * 32767))), true);
  const u = new Uint8Array(b.buffer); let s = ''; for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
  return btoa(s);
}
const hash36 = s => { let h = 5381; for (let i = 0; i < s.length; i++) h = ((h * 33) ^ s.charCodeAt(i)) >>> 0; return h.toString(36); };
let _sndReady = null, _snd = {};
/* legt die Tondateien für Pausenende (end) und Erinnerungen (remind) an, falls sie fehlen; räumt alte auf */
function prepNotifSounds() {
  const FS = nativePlugin('Filesystem');
  if (!FS || !Cap()) { _sndReady = Promise.resolve(); return _sndReady; }
  _sndReady = (async () => {
    const key = SOUNDS[pref('soundSet')] ? pref('soundSet') : 'marimba', set = SOUNDS[key], want = {};
    for (const [kind, src] of [['end', 'end'], ['remind', 'km']]) { const list = set[src](); want[kind] = { name: 'fk-' + key + '-' + kind + '-' + hash36(JSON.stringify(list)) + '.wav', list }; }
    let have = [];
    try { const r = await FS.readdir({ path: SND_DIR, directory: 'LIBRARY' }); have = ((r && r.files) || []).map(f => (typeof f === 'string' ? f : f.name)); } catch (e) {}
    const next = {};
    for (const [kind, x] of Object.entries(want)) {
      if (!have.includes(x.name)) { try { await FS.writeFile({ path: SND_DIR + '/' + x.name, data: wavB64(x.list), directory: 'LIBRARY', recursive: true }); } catch (e) { continue; } }
      next[kind] = x.name;
    }
    _snd = next;
    const keep = Object.values(next);
    for (const f of have) if (SND_RX.test(f) && !keep.includes(f)) { try { await FS.deleteFile({ path: SND_DIR + '/' + f, directory: 'LIBRARY' }); } catch (e) {} }
  })().catch(() => {});
  return _sndReady;
}
async function notifSound(kind) { if (pref('sound') === false) return null; if (!_sndReady) prepNotifSounds(); await _sndReady; return _snd[kind] || null; }
/* geplante Mitteilungen mit Ton; ist die App offen, spielt sie den Ton selbst – dann die Mitteilung kurz vorher zurückziehen */
const _pend = {};
async function nativeNotify(id, at, title, body) {
  const LN = nativePlugin('LocalNotifications'); if (!LN) return;
  delete _pend[id];
  try {
    await LN.cancel({ notifications: [{ id }] });
    if (!at || at <= Date.now() + 1500) return;
    if (!(await nativeNotifyPerm())) return;
    const n = { id, title, body, schedule: { at: new Date(at), allowWhileIdle: true } }, snd = await notifSound('end');
    if (snd) n.sound = snd;
    await LN.schedule({ notifications: [n] });
    _pend[id] = at;
  } catch (e) {}
}
function quietForeground(now) {
  if (document.visibilityState !== 'visible') return;
  for (const id of Object.keys(_pend)) {
    const left = _pend[id] - now;
    if (left <= 900 && left > -2000) { delete _pend[id]; const LN = nativePlugin('LocalNotifications'); if (LN) { try { Promise.resolve(LN.cancel({ notifications: [{ id: Number(id) }] })).catch(() => {}); } catch (e) {} } }
    else if (left <= -2000) delete _pend[id];
  }
}
/* ---------- iPhone-App: Trainings-Erinnerungen, SideStore-Hinweis, Auto-Backup ---------- */
const REMIND_IDS = Array.from({ length: 40 }, (_, i) => 200 + i), SIDE_IDS = [300, 301], SIDE_DAYS = 7;
function planReminders() { if (Cap()) debounce('remind', () => scheduleReminders(false), 900); }
async function notifyGranted(ask) {
  const LN = nativePlugin('LocalNotifications'); if (!LN) return false;
  if (ask) return nativeNotifyPerm();
  if (_notifPerm === true) return true;
  try { const p = await LN.checkPermissions(); if (p && p.display === 'granted') _notifPerm = true; return _notifPerm === true; } catch (e) { return false; }
}
let _remChain = Promise.resolve();
/* nacheinander ausführen, damit sich zwei Planungen nie überschneiden */
function scheduleReminders(ask) { _remChain = _remChain.then(() => scheduleRemindersNow(ask)).catch(() => {}); return _remChain; }
async function scheduleRemindersNow(ask) {
  const LN = nativePlugin('LocalNotifications'); if (!LN || !S.settings) return;
  try { await LN.cancel({ notifications: [...REMIND_IDS, ...SIDE_IDS].map(id => ({ id })) }); } catch (e) {}
  if (!(await notifyGranted(ask))) return;
  const list = [], now = Date.now(), m = Number(pref('remind')) || 0, today = new Date(), snd = await notifSound('remind');
  if (m > 0) for (let d = 0; d < 14 && list.length < REMIND_IDS.length; d++) {
    const k = dkey(addDays(today, d));
    for (const x of planFor(k)) {
      if (!x.time || doneOn(k, x.t.id)) continue;
      const at = atMs(k, x.time) - m * 60000; if (at <= now + 5000 || list.length >= REMIND_IDS.length) continue;
      list.push({ id: REMIND_IDS[list.length], title: x.t.name + ' um ' + x.time, body: m >= 60 ? 'In einer Stunde geht es los.' : 'In ' + m + ' Minuten geht es los.', schedule: { at: new Date(at), allowWhileIdle: true } });
    }
  }
  const side = S.meta.sideAt;
  if (side) {
    const exp = side + SIDE_DAYS * 86400000, d6 = new Date(exp - 86400000); d6.setHours(19, 0, 0, 0);
    const warn = [[SIDE_IDS[0], d6.getTime(), 'Formkurve morgen erneuern', 'Öffne SideStore und tippe auf „Refresh All“. Sonst startet die App ab morgen nicht mehr.'],
      [SIDE_IDS[1], exp - 3 * 3600000, 'Formkurve läuft heute ab', 'Jetzt in SideStore erneuern, damit die App weiter startet. Deine Daten bleiben erhalten.']];
    for (const [id, at, title, body] of warn) if (at > now + 5000) list.push({ id, title, body, schedule: { at: new Date(at), allowWhileIdle: true } });
  }
  if (snd) list.forEach(n => { n.sound = snd; });
  if (list.length) { try { await LN.schedule({ notifications: list }); } catch (e) {} }
}
const sideDaysLeft = () => (S.meta.sideAt ? Math.ceil((S.meta.sideAt + SIDE_DAYS * 86400000 - Date.now()) / 86400000) : null);
function sideRefreshed() { S.meta.sideAt = Date.now(); saveMeta(); planReminders(); toast('Gespeichert. Die nächste Erinnerung kommt in 6 Tagen.'); commit(); }
/* Backup als Datei-Inhalt */
const backupJSON = () => JSON.stringify({ app: 'formkurve', v: 2, exported: new Date().toISOString(), settings: S.settings, sessions: sortedSessions() });
const AB_DIR = 'Formkurve-Backups', AB_RX = /^formkurve-(\d{4}-\d{2}-\d{2})\.json$/;
/* tägliches Auto-Backup in die Dateien-App (iPhone-App), die letzten 7 Tage bleiben liegen */
async function autoBackup(force) {
  const FS = nativePlugin('Filesystem'); if (!FS || !S.settings || !S.loaded) return;
  if (!Object.keys(S.sessions).length) return;
  if (!force && Date.now() - (S.meta.autoBackupAt || 0) < 20 * 3600000) return;
  try {
    await FS.writeFile({ path: AB_DIR + '/formkurve-' + dkey(new Date()) + '.json', data: backupJSON(), directory: 'DOCUMENTS', encoding: 'utf8', recursive: true });
    S.meta.autoBackupAt = Date.now(); saveMeta(); commit();
    const r = await FS.readdir({ path: AB_DIR, directory: 'DOCUMENTS' });
    const files = ((r && r.files) || []).map(f => (typeof f === 'string' ? f : f.name)).filter(n => AB_RX.test(n)).sort();
    for (const f of files.slice(0, Math.max(0, files.length - 7))) { try { await FS.deleteFile({ path: AB_DIR + '/' + f, directory: 'DOCUMENTS' }); } catch (e) {} }
  } catch (e) {}
}
/* neuestes Auto-Backup finden (z. B. nach Neuinstallation) */
async function findAutoBackup() {
  const FS = nativePlugin('Filesystem'); if (!FS) return null;
  try {
    const r = await FS.readdir({ path: AB_DIR, directory: 'DOCUMENTS' });
    const files = ((r && r.files) || []).map(f => (typeof f === 'string' ? f : f.name)).filter(n => AB_RX.test(n)).sort();
    for (const f of files.reverse()) {
      try { const x = await FS.readFile({ path: AB_DIR + '/' + f, directory: 'DOCUMENTS', encoding: 'utf8' }); const d = JSON.parse(x.data); if (d && d.app === 'formkurve' && Array.isArray(d.sessions)) return { date: f.match(AB_RX)[1], count: d.sessions.length, data: d }; } catch (e) {}
    }
  } catch (e) {}
  return null;
}
function nativeRestNotify() { const r = S.rest; nativeNotify(101, r && !r.fired ? r.end : null, r && r.kind === 'hold' ? 'Geschafft' : r && r.kind === 'switch' ? 'Wechselpause vorbei' : 'Pause vorbei', r ? (r.kind === 'hold' ? r.label + ': Zeit um' : r.kind === 'switch' ? r.say : r.say || r.label) : ''); }

/* iPhone-App: Live-Aktivität. Pause, Halte-Timer und laufendes Training auf dem Sperrbildschirm und in der Dynamic Island.
   Der Countdown läuft dort von iOS selbst weiter, auch wenn die App im Hintergrund schläft. */
const fkLive = () => nativePlugin('FKLive');
let _liveSig = '', _liveAt = 0, _liveBusy = false;
function liveTarget(e, s) {
  if (!s) return '';
  const w = s.w != null ? s.w : null, wt = e.bw ? (w > 0 ? '+' + fmtKg(w) + ' kg' : 'Körpergewicht') : w != null ? fmtKg(w) + ' kg' : '';
  const n = s.r != null ? s.r : s.tr, rt = n != null ? (isSec(e) ? n + ' s' : n + ' Wdh.') + (e.uni ? ' je Seite' : '') : '';
  return [wt, rt].filter(Boolean).join(' × ');
}
function liveState(now) {
  const a = S.active;
  if (!a || a.kind !== 'kraft' || a.log || a.editing || !Array.isArray(a.ex) || pref('live') === false) return null;
  const sets = a.ex.reduce((n, e) => n + e.sets.length, 0), done = a.ex.reduce((n, e) => n + e.sets.filter(s => s.done).length, 0);
  let nx = null; for (const e of a.ex) { const i = e.sets.findIndex(s => !s.done); if (i >= 0) { nx = { e, i, s: e.sets[i] }; break; } }
  const t = tpl(a.tpl), color = { push: '#E5564A', pull: '#4C82EE', box: '#B98C14', run: '#169F94' }[(t && t.color) || a.color] || '#E5564A';
  const o = { sid: a.id, name: a.name || 'Training', color, done, total: sets, mode: 'train', title: 'Training läuft', start: a.start, end: a.start,
    label: nx ? 'Als Nächstes: ' + nx.e.name : 'Alle Sätze geschafft', next: nx ? 'Satz ' + (nx.i + 1) + ' von ' + nx.e.sets.length + (liveTarget(nx.e, nx.s) ? ' · ' + liveTarget(nx.e, nx.s) : '') : 'Tippe auf „Beenden“' };
  const r = S.rest;
  if (r && r.kind === 'hold') Object.assign(o, { mode: 'hold', title: now < r.start ? 'Gleich geht’s los' : 'Halten', label: r.label, next: r.sec + ' s halten', start: r.start, end: r.end });
  else if (r) Object.assign(o, { mode: r.kind === 'switch' ? 'switch' : 'rest', title: r.kind === 'switch' ? 'Wechselpause' : 'Pause', start: r.end - r.total * 1000, end: r.end });
  return o;
}
function liveSync(now, force) {
  const P = fkLive(); if (!P || _liveBusy) return;
  const st = liveState(now), sig = st ? JSON.stringify(st) : 'none';
  if (!force && sig === _liveSig) return;            // nur bei Änderungen, sonst würde eine weggewischte Anzeige sofort wiederkommen
  if (sig === 'none' && _liveSig === '' && !force) { _liveSig = 'none'; return; }
  _liveSig = sig; _liveAt = now; _liveBusy = true;
  Promise.resolve(st ? P.update(st) : P.end()).then(res => { S.liveErr = res && res.ok === false ? res.error || 'aus' : null; }).catch(() => {}).finally(() => { _liveBusy = false; });
}
function audio() { if (pref('sound') === false) return null; unlockAudio(); return AC; }
function tone(c, f, t, dur, vol, type = 'sine') {
  const o = c.createOscillator(), g = c.createGain(); o.type = type; o.frequency.value = f;
  g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + 0.008); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(g); g.connect(c.destination); o.start(t); o.stop(t + dur + 0.05);
}
/* ---------- Klänge: drei Klangfarben, im Browser und in der App gleich ----------
   Jeder Klang ist eine Liste von Teiltönen { f: Hz, t: Start s, d: Ausklingen s, v: Lautstärke }. */
const mar = (f, t = 0, v = 0.5, d = 0.7) => [{ f, t, d, v }, { f: f * 3.98, t, d: d * 0.22, v: v * 0.2 }, { f: f * 9.1, t, d: d * 0.07, v: v * 0.05 }];
const bl = (f, t = 0, v = 0.5, d = 1.4) => [[1, 1], [2.02, 0.42], [2.76, 0.3], [5.4, 0.12]].map(([m, a]) => ({ f: f * m, t, d: d / Math.sqrt(m), v: v * a }));
const sine = (fs, d, gap, v = 0.35) => fs.map((f, i) => ({ f, t: i * gap, d, v }));
const SOUNDS = {
  marimba: { label: 'Marimba', tick: () => mar(784, 0, 0.32, 0.3), last: () => mar(1047, 0, 0.38, 0.34),
    end: () => [...mar(784, 0, 0.42), ...mar(988, 0.11, 0.42), ...mar(1175, 0.22, 0.42), ...mar(1568, 0.34, 0.5, 1.1)],
    km: () => [...mar(988, 0, 0.45), ...mar(1319, 0.14, 0.5, 0.9)] },
  glocke: { label: 'Glocke', tick: () => bl(1319, 0, 0.18, 0.45), last: () => bl(1568, 0, 0.22, 0.55),
    end: () => [...bl(880, 0, 0.45, 1.8), ...bl(659, 0.36, 0.45, 2.2)], km: () => [...bl(988, 0, 0.4, 1.2), ...bl(1319, 0.2, 0.4, 1.4)] },
  klassisch: { label: 'Klassisch', tick: () => sine([660], 0.07, 0), last: () => sine([880], 0.09, 0),
    end: () => sine([880, 1175, 1568], 0.14, 0.16), km: () => sine([880, 1175], 0.12, 0.15) }
};
function sfx(name) {
  if (pref('sound') === false) return;
  const set = SOUNDS[pref('soundSet')] || SOUNDS.marimba, list = (set[name] || set.end)();
  if (playTones(list)) return;
  const c = audio(); if (!c) return; const t0 = c.currentTime + 0.02;
  list.forEach(x => tone(c, x.f, t0 + x.t, x.d, x.v));
}
function beep(freqs = [880, 1175], dur = 0.13, gap = 0.17) { if (pref('sound') === false) return; if (playTones(freqs.map((f, i) => ({ f, t: i * gap, d: dur, v: 0.35 })))) return; const c = audio(); if (!c) return; const t0 = c.currentTime + 0.02; freqs.forEach((f, i) => tone(c, f, t0 + i * gap, dur, 0.35)); }
const BELL = [[1, .5], [2.02, .22], [2.76, .18], [5.4, .08], [8.93, .04]];
function bell(n = 1) {
  if (pref('sound') === false) return;
  if (playTones(Array.from({ length: n }, (_, k) => BELL.map(([m, a]) => ({ f: 760 * m, t: k * 0.42, d: 1.5 / Math.sqrt(m), v: a }))).flat())) return;
  const c = audio(); if (!c) return; const t0 = c.currentTime + 0.02;
  for (let k = 0; k < n; k++) { const t = t0 + k * 0.42; [[1, .5], [2.02, .22], [2.76, .18], [5.4, .08], [8.93, .04]].forEach(([m, a]) => tone(c, 760 * m, t, 1.5 / Math.sqrt(m), a)); }
}
function clack(n = 2) {
  if (pref('sound') === false) return;
  if (playTones(Array.from({ length: n }, (_, k) => ({ n: true, f: 1900, t: k * 0.16, d: 0.05, v: 0.9 })))) return;
  const c = audio(); if (!c) return; const t0 = c.currentTime + 0.02;
  for (let k = 0; k < n; k++) {
    const t = t0 + k * 0.16, len = Math.floor(c.sampleRate * 0.05), buf = c.createBuffer(1, len, c.sampleRate), d = buf.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 6);
    const src = c.createBufferSource(), bp = c.createBiquadFilter(), g = c.createGain();
    bp.type = 'bandpass'; bp.frequency.value = 1900; bp.Q.value = 3; g.gain.value = 0.9;
    src.buffer = buf; src.connect(bp); bp.connect(g); g.connect(c.destination); src.start(t);
  }
}
function buzz(p) { if (pref('vibrate') === false) return; try { if (navigator.vibrate) navigator.vibrate(p); } catch (e) {} }
let WL = null;
async function wakeOn() { try { if ('wakeLock' in navigator && !WL) { WL = await navigator.wakeLock.request('screen'); if (WL.addEventListener) WL.addEventListener('release', () => { WL = null; }); } } catch (e) { WL = null; } }
function wakeOff() { if (S.active || S.bt.running) return; try { if (WL) WL.release(); } catch (e) {} WL = null; }
function toast(msg, kind = '') { S.toast = { msg, kind, id: Math.random() }; commit(); clearTimeout(toast._t); toast._t = setTimeout(() => { S.toast = null; commit(); }, kind === 'pr' ? 3600 : 2800); }

/* ---------- theme, install, boot ---------- */
function applyTheme() {
  const t = (S.settings && S.settings.prefs.theme) || 'system', r = document.documentElement;
  if (t === 'system') r.removeAttribute('data-theme'); else r.setAttribute('data-theme', t);
  const dark = t === 'dark' || (t === 'system' && window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches);
  document.querySelectorAll('meta[name="theme-color"]').forEach(m => m.setAttribute('content', dark ? '#0D0F12' : '#ECEEF1'));
}
window.addEventListener('beforeinstallprompt', e => { e.preventDefault(); S.install = e; commit(); });
window.addEventListener('appinstalled', () => { S.install = null; toast('Formkurve ist installiert'); });
async function installApp() {
  if (S.install) { try { S.install.prompt(); await S.install.userChoice; } catch (e) {} S.install = null; commit(); return; }
  S.sheet = { type: 'install' }; commit();
}
function askPersist() { try { if (navigator.storage && navigator.storage.persist) navigator.storage.persist().then(ok => { S.meta.persisted = !!ok; saveMeta(); commit(); }); } catch (e) {} }
async function boot() {
  await Store.open();
  let d;
  try { d = await Store.loadAll(); } catch (e) { d = { settings: null, active: null, meta: {}, sessions: {} }; }
  S.settings = d.settings && d.settings.onboarded ? normalizeSettings(d.settings) : null;
  if (S.settings && (d.settings.restV || 0) < 3) Store.put('settings', S.settings); // Umstellung einmalig speichern
  S.sessions = d.sessions || {}; S.meta = d.meta || {}; S.active = d.active || null;
  if (S.active) { S.showWorkout = true; if (S.active.kind === 'boxen') { const t = tpl(S.active.tpl); S.bt.cfg = { ...BOX_DEF, ...((t && t.box) || {}) }; } }
  const tab = lsGet('formkurve.tab'); if (['heute', 'verlauf', 'statistik', 'plan'].includes(tab)) S.tab = tab;
  if (Cap()) S.standalone = true; // in der iPhone-App gibt es nichts zu installieren
  S.loaded = true; applyTheme(); commit();
  if (S.active) { toast('Dein Training läuft weiter'); resumeTrackingAfterReload(); }
  if (S.settings) setTimeout(vidPrefetch, 4000); // Übungsvideos für offline speichern
  if (Cap() && S.settings) { if (!S.meta.sideAt) { S.meta.sideAt = Date.now(); saveMeta(); } prepNotifSounds(); planReminders(); setTimeout(() => autoBackup(), 5000); }
  if ('serviceWorker' in navigator && location.protocol.startsWith('http')) {
    try {
      const had = !!navigator.serviceWorker.controller;
      navigator.serviceWorker.addEventListener('controllerchange', () => { if (had) { S.updateReady = true; commit(); } });
      navigator.serviceWorker.register('./sw.js');
    } catch (e) {}
  }
}
if (window.matchMedia) { try { matchMedia('(prefers-color-scheme: dark)').addEventListener('change', applyTheme); } catch (e) {} }
const backupDue = () => Object.keys(S.sessions).length >= 5 && Date.now() - (S.meta.lastBackup || 0) > 14 * 86400000;


