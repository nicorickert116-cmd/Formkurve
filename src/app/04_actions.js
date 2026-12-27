/* ---------- session actions ---------- */
function buildExercise(c, excludeId) {
  const last = lastEntry(c.id, excludeId);
  const sug = suggest(c, last ? last.sets : null);
  return {
    id: c.id, name: c.name, bw: !!c.bw, bar: !!c.bar, sec: isSec(c), lo: c.lo, hi: c.hi, inc: c.inc, rest: c.rest, restManual: isManual(c), group: exGroup(c), startW: c.start, typ: exTyp(c),
    sug: { mode: sug.mode, text: sug.text },
    uni: !!c.uni, amrap: !!c.amrap,
    prev: last ? last.sets.map(s => ({ w: s.w, r: s.r, rl: s.rl, rr: s.rr })) : [],
    sets: Array.from({ length: Math.max(1, c.sets) }, (_, i) => ({ w: sug.w, r: null, rl: null, rr: null, tr: sug.reps[i] != null ? sug.reps[i] : c.lo, done: false, f: !!c.amrap && i === Math.max(1, c.sets) - 1 }))
  };
}
function startSession(tplId, dateKey, mode) {
  const t = tpl(tplId); if (!t) return;
  if (S.active) { S.showWorkout = true; S.sheet = null; toast(S.active.log ? 'Du trägst gerade schon eine Einheit nach' : 'Es läuft schon eine Einheit'); return; }
  unlockAudio();
  if (mode !== 'log' && t.kind !== 'lauf') nativeNotifyPerm();      // App: Mitteilungs-Abfrage gleich zu Beginn, nicht erst mitten im Satz
  const now = Date.now();
  const s = { id: uid('s_'), tpl: t.id, name: t.name, kind: t.kind, color: t.color, date: dateKey || dkey(new Date()), start: now, end: null, note: '', rpe: null };
  if (t.kind === 'kraft') s.ex = t.exercises.map(c => buildExercise(c, s.id));
  if (t.kind === 'boxen') { s.box = { art: t.box.art, rounds: null, round: t.box.round, rest: t.box.rest }; S.bt = { phase: 'idle', running: false, paused: false, round: 0, end: 0, left: 0, done: 0, cfg: { ...BOX_DEF, ...t.box } }; }
  if (t.kind === 'lauf') s.run = { act: t.run.act || 'Laufen', art: t.run.art, km: null, sec: null, hr: null };
  if (mode === 'log') {
    s.log = true; s.durMin = defaultDur(s);
    const today = s.date === dkey(new Date());
    s.start = today ? Math.floor((now - s.durMin * 60000) / 300000) * 300000 : atTime(s.date, '18:00');
  }
  S.active = s; S.showWorkout = true; S.rest = null; S.sheet = null;
  saveActive(true); if (!s.log) wakeOn(); commit();
}
const quiet = a => !!(a && (a.editing || a.log));
function atTime(dateKey, hhmm) { const d = parseDkey(dateKey), [h, m] = String(hhmm || '18:00').split(':').map(Number); d.setHours(h || 0, m || 0, 0, 0); return d.getTime(); }
function timeOf(ts) { const d = new Date(ts); return pad2(d.getHours()) + ':' + pad2(d.getMinutes()); }
function defaultDur(a) {
  if (a.kind === 'kraft') return Math.max(15, Math.round((a.ex || []).reduce((n, e) => n + e.sets.length * (restFor(e, a) + 45), 0) / 60 / 5) * 5);
  if (a.kind === 'boxen') { const t = tpl(a.tpl), b = (t && t.box) || BOX_DEF, r = (a.box && a.box.rounds) || b.rounds; return Math.round((r * b.round + Math.max(0, r - 1) * b.rest) / 60) + 15; }
  if (a.kind === 'lauf') return a.run && a.run.sec ? Math.ceil(a.run.sec / 60) + 5 : 45;
  return 60;
}
function shownDur(a) { return a.durMin != null ? a.durMin : a.log ? defaultDur(a) : Math.max(1, Math.round(((a.end || Date.now()) - a.start) / 60000)); }
function setStartTime(hhmm) { const a = S.active; if (!a || !/^\d{1,2}:\d{2}$/.test(hhmm)) return; a.start = atTime(a.date, hhmm); if (a.durMin == null && !a.log) a.durMin = shownDur(a); touch(); }
function setDate(k) { const a = S.active; if (!a || !k) return; const t = timeOf(a.start); if (a.durMin == null && !a.log) a.durMin = shownDur(a); a.date = k; a.start = atTime(k, t); touch(); }
function fillTargets(ei) {
  const e = S.active.ex[ei];
  for (let si = 0; si < e.sets.length; si++) { const s = e.sets[si]; if (s.done) continue; if (s.w == null && !e.bw) { toast('Trag beim ersten Satz das Gewicht ein'); break; } toggleSet(ei, si); }
}
function setExRest(e, v) {
  const manual = v !== styledRest(stdRest(e));
  e.rest = manual ? v : stdRest(e); e.restManual = manual;
  const t = tpl(S.active && S.active.tpl), c = t && (t.exercises || []).find(x => x.id === e.id);
  if (c) { c.rest = e.rest; c.restManual = manual; saveSettings(); } touch();
}
function resetExRest(e) { e.rest = stdRest(e); e.restManual = false; const t = tpl(S.active && S.active.tpl), c = t && (t.exercises || []).find(x => x.id === e.id); if (c) { c.rest = c.lo === e.lo ? e.rest : stdRest(c); c.restManual = false; saveSettings(); } touch(); }
function syncActive() {
  const a = S.active; if (!a || a.kind !== 'kraft' || a.editing) return;
  const t = tpl(a.tpl); if (!t || !t.exercises) return; let ch = false;
  a.ex.forEach(e => {
    const c = t.exercises.find(x => x.id === e.id); if (!c) return;
    const prog = e.lo !== c.lo || e.hi !== c.hi || e.inc !== c.inc || e.bw !== !!c.bw || e.startW !== c.start;
    if (!prog && e.rest === c.rest && e.name === c.name && e.bar === !!c.bar && e.typ === exTyp(c) && !!e.uni === !!c.uni && !!e.amrap === !!c.amrap) return;
    if (!!e.uni !== !!c.uni) setExUniLocal(e, !!c.uni);
    if (!!e.amrap !== !!c.amrap) setExAmrapLocal(e, !!c.amrap);
    Object.assign(e, { name: c.name, lo: c.lo, hi: c.hi, inc: c.inc, rest: c.rest, restManual: isManual(c), group: exGroup(c), bar: !!c.bar, bw: !!c.bw, startW: c.start, typ: exTyp(c) }); ch = true;
    if (prog) {
      const last = lastEntry(e.id, a.id), sg = suggest({ ...c, sets: e.sets.length }, last ? last.sets : null);
      e.sug = { mode: sg.mode, text: sg.text };
      e.sets.forEach((s, i) => { if (s.done) return; s.tr = sg.reps[i] != null ? sg.reps[i] : c.lo; if (s.w == null && sg.w != null) s.w = sg.w; });
    }
  });
  if (ch) saveActive();
}
function touch() { saveActive(); commit(); }
function addSet(ei) {
  const e = S.active.ex[ei]; const l = e.sets[e.sets.length - 1]; const moveF = !!(l && l.f && !l.done && e.amrap);
  if (moveF) l.f = false;
  e.sets.push({ w: l ? l.w : null, r: null, rl: null, rr: null, tr: l ? (l.r || l.tr) : e.lo, done: false, f: moveF }); touch();
}
function toggleF(ei, si) { const s = S.active.ex[ei].sets[si]; s.f = !s.f; touch(); }
function setExAmrapLocal(e, v) { e.amrap = v; e.sets.forEach((s, i) => { if (!v) s.f = false; else if (i === e.sets.length - 1) s.f = true; }); }
function setExAmrap(e, v) {
  setExAmrapLocal(e, v);
  const t = tpl(S.active && S.active.tpl), c = t && (t.exercises || []).find(x => x.id === e.id);
  if (c) { c.amrap = v; saveSettings(); } touch();
}
function setExUniLocal(e, v) {
  e.uni = v;
  e.sets.forEach(s => { if (v) { if (s.done) { s.rl = s.rl != null ? s.rl : s.r; s.rr = s.rr != null ? s.rr : s.r; } } else if (s.rl != null || s.rr != null) { s.r = s.done ? Math.min(s.rl != null ? s.rl : s.tr, s.rr != null ? s.rr : s.tr) : s.r; s.rl = null; s.rr = null; } });
}
function setExUni(e, v) {
  setExUniLocal(e, v);
  const t = tpl(S.active && S.active.tpl), c = t && (t.exercises || []).find(x => x.id === e.id);
  if (c) { c.uni = v; saveSettings(); } touch();
}
function removeSet(ei) { const e = S.active.ex[ei]; if (e.sets.length > 1) { const p = e.sets.pop(); const l = e.sets[e.sets.length - 1]; if (p.f && e.amrap && !l.done) l.f = true; touch(); } }
function removeExercise(ei) { S.active.ex.splice(ei, 1); touch(); }
/* ---------- Geräte ---------- */
/* Übung im Plan, zu der eine heute getauschte Übung gehört */
const planIdOf = e => e.swapOf || e.id;
/* Sätze an einseitige bzw. beidseitige Ausführung anpassen */
function sidesFor(sets, uni) { sets.forEach(s => { if (!s.done) return; if (uni) { if (s.rl == null) s.rl = s.r; if (s.rr == null) s.rr = s.r; } else if (s.rl != null || s.rr != null) { s.r = Math.min(s.rl != null ? s.rl : s.r, s.rr != null ? s.rr : s.r); s.rl = null; s.rr = null; } }); }
/* heute an einem anderen Gerät: erledigte Sätze bleiben, offene bekommen das letzte Gewicht vom neuen Gerät */
function swapDevice(ei, id) {
  const a = S.active, e = a && a.ex[ei]; if (!e || e.id === id || !libEx(id)) return;
  if (a.ex.some(x => x.id === id)) { toast(libEx(id).name + ' ist schon in dieser Einheit'); return; }
  const cfg = toDevice({ ...e, start: null, sets: e.sets.length }, id), done = e.sets.filter(s => s.done), lastDone = done[done.length - 1];
  if (a.editing) { const n = { ...e, ...cfg, sets: e.sets }; delete n.start; n.sets.forEach(s => { s.pr = false; }); sidesFor(n.sets, n.uni); a.ex[ei] = n; touch(); return; }
  const n = buildExercise(cfg, a.id), t = tpl(a.tpl), from = planIdOf(e);
  n.sets = n.sets.map((s, i) => (e.sets[i].done ? { ...e.sets[i], pr: false } : lastDone ? { ...s, w: lastDone.w } : s));
  sidesFor(n.sets, n.uni);
  if (from !== id && t && (t.exercises || []).some(c => c.id === from)) n.swapOf = from;
  a.ex[ei] = n;
  if (n.swapOf) toast('Heute ' + n.name + '. Im Plan bleibt ' + (devLabel(from) || 'alles gleich') + '.');
  touch();
}
/* letzter Satz mit dem höchsten Gewicht an diesem Gerät, für die Geräte-Auswahl */
function lastBest(id, until, src) {
  for (const s of sortedSessions(src)) {
    if (s.kind !== 'kraft' || (until && s.date > until) || (S.active && s.id === S.active.id)) continue;
    const e = (s.ex || []).find(x => x.id === id); if (!e || !e.sets || !e.sets.length) continue;
    const set = e.sets.reduce((m, x) => (!m || (x.w || 0) > (m.w || 0) ? x : m), null);
    return { date: s.date, set, e };
  }
  return null;
}
/* Einträge einer Einheit auf andere Geräte umschreiben (map: alte ID → neue ID). Gewichte und Wiederholungen bleiben unverändert. */
function moveEntries(ex, map) {
  const out = [];
  for (const e of ex || []) {
    const a = map[e.id] && libEx(e.id), b = a && libEx(map[e.id]);
    if (!b) { const same = out.find(x => x.id === e.id); if (same) same.sets = same.sets.concat(e.sets || []); else out.push(e); continue; }
    const n = { ...e, id: b.id, name: !e.name || e.name === a.name ? b.name : e.name, bar: b.bar, bw: b.bw }, same = out.find(x => x.id === b.id);
    if (same) out[out.indexOf(same)] = { ...same, sets: (same.sets || []).concat(n.sets || []) }; else out.push(n);
  }
  return out;
}
/* Verlauf zieht nur um, wenn das Gewicht an beiden Geräten gleich gemeint ist (nicht: Zusatzgewicht ↔ Gesamtgewicht) */
const canMove = (from, to) => { const a = libEx(from), b = libEx(to); return !!a && !!b && a.bw === b.bw; };
function movedSessions(map, until) {
  const ids = Object.keys(map).filter(id => canMove(id, map[id]));
  return ids.length ? Object.values(S.sessions).filter(s => s && s.kind === 'kraft' && (!until || s.date <= until) && (s.ex || []).some(e => ids.includes(e.id))) : [];
}
/* Geräte einer Einheit ändern; mit until zieht auch der Verlauf bis zu diesem Tag um. Alter Stand bleibt für „Rückgängig“ gespeichert. */
function applyDevices(tplId, map, until) {
  const t = tpl(tplId); if (!t) return 0;
  const undo = { at: Date.now(), tpl: tplId, map: { ...map }, ex: {}, cfg: {} }, hist = {};
  if (until) {
    Object.keys(map).forEach(id => { if (canMove(id, map[id])) hist[id] = map[id]; });
    const list = movedSessions(map, until).map(s => { undo.ex[s.id] = s.ex; return { ...s, ex: moveEntries(s.ex, hist) }; });
    if (list.length) { const ns = { ...S.sessions }; list.forEach(s => { ns[s.id] = s; }); S.sessions = ns; Store.putSessions(list); }
  }
  undo.hist = hist;
  t.exercises = t.exercises.filter(c => !map[c.id] || !t.exercises.some(x => x.id === map[c.id])).map(c => { if (!map[c.id]) return c; undo.cfg[c.id] = clone(c); return toDevice(c, map[c.id]); });
  /* laufendes Training dieser Einheit: gehört es noch zur Korrektur, wechselt das Gerät mit, sonst bleibt heute alles, wie es ist */
  const a = S.active;
  if (a && a.kind === 'kraft' && !a.editing && a.tpl === tplId) {
    undo.act = { id: a.id, ex: clone(a.ex) };
    a.ex = a.ex.map(e => {
      const from = planIdOf(e), to = map[from]; if (!to) return e;
      if (e.id === to) { const n = { ...e }; delete n.swapOf; return n; }
      const follow = e.id === from && !a.ex.some(x => x.id === to) && (until ? a.date <= until : !e.sets.some(s => s.done));
      if (!follow) return { ...e, swapOf: to };
      const n = { ...e, ...toDevice(e, to) }; sidesFor(n.sets, n.uni); return n;
    });
  }
  S.meta.devUndo = undo; saveMeta(); refreshActive(); saveSettings();
  return Object.keys(undo.ex).length;
}
function undoDevices() {
  const u = S.meta.devUndo; if (!u) return;
  const list = [];
  for (const id of Object.keys(u.ex)) { const s = S.sessions[id]; if (s && JSON.stringify(s.ex) === JSON.stringify(moveEntries(u.ex[id], u.hist))) list.push({ ...s, ex: u.ex[id] }); }   // seitdem bearbeitete Einheiten nicht überschreiben
  if (list.length) { const ns = { ...S.sessions }; list.forEach(s => { ns[s.id] = s; }); S.sessions = ns; Store.putSessions(list); }
  const t = tpl(u.tpl); if (t && t.exercises) t.exercises = t.exercises.map(c => { const from = Object.keys(u.cfg).find(k => u.map[k] === c.id); return from && !t.exercises.some(x => x.id === from) ? u.cfg[from] : c; });
  const a = S.active;
  if (a && u.act && a.id === u.act.id) a.ex = a.ex.map(e => { const o = u.act.ex.find(x => x.id === e.id || u.map[x.id] === e.id); if (!o) return e; sidesFor(e.sets, o.uni); return { ...o, sets: e.sets }; });
  delete S.meta.devUndo; saveMeta(); refreshActive(); saveSettings();
}
/* laufendes Training: Vergleichswerte und Vorschläge neu berechnen, eingetragene Sätze bleiben */
function refreshActive() {
  const a = S.active; if (!a || a.kind !== 'kraft' || a.editing) return;
  a.ex.forEach(e => {
    const n = buildExercise({ ...e, start: e.startW, sets: e.sets.length }, a.id), started = e.sets.some(s => s.done);
    e.prev = n.prev; e.sug = n.sug;
    e.sets.forEach((s, i) => { if (s.done) return; s.tr = n.sets[i].tr; if (!started) s.w = n.sets[i].w; });
  });
  saveActive();
}
/* Übung ist schon im Training: Auswahl schließen und hinscrollen */
function showExercise(id) {
  S.sheet = null; commit();
  const calm = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  setTimeout(() => { const el = document.getElementById('ex-' + id); if (el) el.scrollIntoView({ behavior: calm ? 'auto' : 'smooth', block: 'start' }); }, 120);
}
function addExercise(cfg) {
  const a = S.active, t = tpl(a.tpl), inPlan = t && (t.exercises || []).some(c => c.id === cfg.id);
  a.ex.push(buildExercise(cfg, a.id)); S.sheet = null;
  if (!inPlan && !a.editing) toast(cfg.name + ' ist drin. Beim Beenden kannst du sie für nächstes Mal übernehmen.');
  touch();
}
function toggleSet(ei, si) {
  const a = S.active, e = a.ex[ei], s = e.sets[si];
  if (s.done) { s.done = false; s.pr = false; touch(); return; }
  if (s.f && (e.uni ? s.rl == null || s.rr == null : s.r == null)) { toast('Trag ein, wie viele Wiederholungen du bis zum Versagen geschafft hast'); return; }
  if (e.uni) { if (s.rl == null) s.rl = s.tr; if (s.rr == null) s.rr = s.tr; s.r = Math.min(s.rl, s.rr); }
  else if (s.r == null) s.r = s.tr;
  if (s.w == null && e.bw) s.w = 0;
  if (s.w == null) { toast('Trag erst das Gewicht ein'); return; }
  if (!(s.r > 0)) { toast('Trag die Wiederholungen ein'); return; }
  s.done = true; s.at = Date.now();
  if (pref('carryW') !== false) e.sets.forEach((x, i) => { if (i > si && !x.done && x.w == null) x.w = s.w; });
  // Leistungs-Check: fallen die Wiederholungen beim gleichen Gewicht um 3 oder mehr, Hinweis auf längere Pause
  if (!quiet(a) && !s.f && !e.dropTip) { const first = e.sets.find(x => x !== s && x.done && !x.f && loadOf(e, x.w) === loadOf(e, s.w)); if (first && first.r - s.r >= (isSec(e) ? 10 : 3)) e.dropTip = { from: first.r, to: s.r }; }
  const cur = e1rm(loadOf(e, s.w), s.r);
  const prevBest = bestE1(e.id, a.id);
  const inSession = Math.max(0, ...e.sets.filter(x => x !== s && x.done).map(x => e1rm(loadOf(e, x.w), x.r)));
  e.sets.forEach(x => { if (x !== s && x.pr && cur > e1rm(loadOf(e, x.w), x.r)) x.pr = false; });
  if (prevBest > 0 && cur > prevBest + 0.01 && cur > inSession + 0.01) {
    s.pr = true; toast('Neuer Rekord · ' + e.name + ' · ' + fmtSet(e.bw, s, false, isSec(e)), 'pr'); buzz([60, 40, 60]);
  }
  if (!quiet(a)) {
    const nxt = a.ex.slice(ei + 1).concat(a.ex.slice(0, ei)).find(x => x.sets.some(y => !y.done));
    if (!e.sets.some(y => !y.done) && !nxt) { S.rest = null; nativeRestNotify(); toast('Alle Sätze geschafft. Tippe oben auf „Beenden“.'); }
    else if (pref('restAuto') !== false) {
      if (!e.sets.some(y => !y.done) && nxt && pref('restSwitch') !== false) startRest(Math.max(restFor(e, a), restFor(nxt, a), SWITCH_MIN), nxt.name, 'switch', 'Weiter mit ' + nxt.name);
      else { const ni = e.sets.findIndex(y => !y.done); startRest(restFor(e, a), e.name, 'set', e.name + ', Satz ' + (ni + 1)); }
    }
  }
  touch();
}
function startRest(sec, label, kind, say) { unlockAudio(); S.rest = { end: Date.now() + sec * 1000, total: sec, label, kind: kind || 'set', say: say || label, fired: false, cd: 0 }; nativeRestNotify(); }
function shiftRest(d) { if (!S.rest) return; S.rest.end += d * 1000; S.rest.total = Math.max(5, S.rest.total + d); if (S.rest.end > Date.now()) { S.rest.fired = false; S.rest.cd = 0; } nativeRestNotify(); commit(); }
function stopRest() { S.rest = null; nativeRestNotify(); commit(); }
/* Halteübungen: nächster offener Satz und Seite (einarmig: erst links, dann rechts) */
function holdNext(e) {
  const si = e.sets.findIndex(s => !s.done); if (si < 0) return null;
  const s = e.sets[si], sec = Math.max(5, (e.uni ? null : s.r) || s.tr || e.lo), side = e.uni ? (s.rl == null ? 'L' : 'R') : null;
  return { si, sec, side, label: 'Timer starten: ' + (side ? (side === 'L' ? 'links ' : 'rechts ') : '') + sec + ' s halten' };
}
function startHold(ei) {
  const a = S.active, e = a.ex[ei], h = holdNext(e); if (!h) return;
  unlockAudio(); const now = Date.now();
  S.rest = { kind: 'hold', ei, si: h.si, side: h.side, sec: h.sec, start: now + 5000, end: now + 5000 + h.sec * 1000, total: h.sec,
    label: e.name + (h.side ? (h.side === 'L' ? ', links' : ', rechts') : ''), say: e.name, fired: false, cd: 0, pcd: 0, go: false };
  nativeRestNotify(); commit();
}
/* Halten geschafft (oder vorzeitig „Fertig“): Sekunden eintragen, Satz abhaken → danach startet die Pause */
function holdDone(early) {
  const r = S.rest, a = S.active; if (!r || r.kind !== 'hold' || !a) return;
  const e = a.ex[r.ei], s = e && e.sets[r.si]; S.rest = null; nativeRestNotify();
  if (!s || s.done) { commit(); return; }
  const sec = early ? Math.max(1, Math.round((Math.min(Date.now(), r.end) - r.start) / 1000)) : r.sec;
  if (r.side === 'L') { s.rl = sec; toast('Links geschafft. Jetzt rechts.'); touch(); return; }
  if (r.side === 'R') { s.rr = sec; if (s.rl == null) s.rl = sec; } else s.r = sec;
  toggleSet(r.ei, r.si);
}

/* Was wurde heute an der Einheit geändert (Übungen dazu/weg, Satzzahl, Reihenfolge)?
   Wird beim Beenden angeboten, damit es beim nächsten Mal wieder so ist. */
function planDiff(a) {
  const t = tpl(a.tpl); if (!t || a.kind !== 'kraft' || a.editing || !Array.isArray(t.exercises)) return null;
  const plan = t.exercises, ids = plan.map(c => c.id), items = [];
  const cfgOf = e => ({ ...(exFromLib(e.id) || exd(e.id, e.name, 3, e.lo, e.hi, e.inc, e.rest, { bar: e.bar, bw: e.bw, group: e.group, typ: e.typ, uni: e.uni, sec: isSec(e) })),
    name: e.name, sets: e.sets.length, lo: e.lo, hi: e.hi, inc: e.inc, rest: e.rest, restManual: !!e.restManual, bar: !!e.bar, bw: !!e.bw, uni: !!e.uni, ...(e.amrap ? { amrap: true } : {}), start: e.startW != null ? e.startW : null });
  a.ex.forEach(e => { if (!ids.includes(planIdOf(e)) && e.sets.some(s => s.done)) items.push({ k: 'add', id: e.id, on: true, text: e.name, sub: 'neu dazu · ' + e.sets.length + ' Sätze', cfg: cfgOf(e) }); });
  plan.forEach(c => { if (!a.ex.some(e => planIdOf(e) === c.id)) items.push({ k: 'rm', id: c.id, on: false, text: c.name, sub: 'heute weggelassen · aus dem Plan nehmen' }); });
  a.ex.forEach(e => { const c = plan.find(x => x.id === e.id); if (c && e.sets.length !== c.sets) items.push({ k: 'sets', id: e.id, n: e.sets.length, on: true, text: e.name, sub: e.sets.length + ' statt ' + c.sets + ' Sätze' }); });
  const common = a.ex.map(planIdOf).filter(id => ids.includes(id));
  if (common.join() !== ids.filter(id => common.includes(id)).join()) items.push({ k: 'order', on: true, text: 'Reihenfolge', sub: 'so wie heute' });
  return items.length ? { tpl: t.id, name: t.name, order: a.ex.map(planIdOf), items } : null;
}
function applyPlanDiff(p, on) {
  const t = tpl(p.tpl); if (!t) return 0;
  let list = t.exercises.slice(), n = 0;
  const pos = id => p.order.indexOf(id), sel = p.items.filter((x, i) => on[i]);
  sel.forEach(x => {
    if (x.k === 'rm') { list = list.filter(c => c.id !== x.id); n++; }
    if (x.k === 'sets') { const c = list.find(c => c.id === x.id); if (c) { c.sets = x.n; n++; } }
  });
  if (sel.some(x => x.k === 'order')) { const old = list.map(c => c.id), k = id => (pos(id) < 0 ? 1000 + old.indexOf(id) : pos(id)); list.sort((x, y) => k(x.id) - k(y.id)); n++; }
  sel.filter(x => x.k === 'add' && !list.some(c => c.id === x.id)).forEach(x => {
    const before = p.order.slice(0, Math.max(0, pos(x.id))).reverse().find(id => list.some(c => c.id === id));   // hinter die Übung, die heute davor dran war
    list.splice(before ? list.findIndex(c => c.id === before) + 1 : 0, 0, clone(x.cfg)); n++;
  });
  t.exercises = list; saveSettings(); return n;
}
function cleanSession(a) {
  const o = clone(a);
  const dur = a.durMin != null ? a.durMin : a.log ? defaultDur(a) : null;
  o.end = dur ? o.start + dur * 60000 : o.end || Date.now();
  delete o.editing; delete o.origMonth; delete o.log; delete o.durMin;
  if (o.run) { delete o.run.live; delete o.run.trackVer; }
  if (o.kind === 'kraft') {
    o.ex = (o.ex || []).map(e => ({ id: e.id, name: e.name, bw: !!e.bw, bar: !!e.bar, lo: e.lo, hi: e.hi, inc: e.inc, ...(e.uni ? { uni: true } : {}), ...(isSec(e) ? { sec: true } : {}),
      sets: e.sets.filter(s => s.done).map(s => { const x = { w: s.w, r: s.r }; if (e.uni && s.rl != null && s.rr != null) { x.rl = s.rl; x.rr = s.rr; x.r = Math.min(s.rl, s.rr); } if (s.pr) x.pr = 1; if (s.f) x.f = 1; return x; }) })).filter(e => e.sets.length);
  }
  return o;
}
function validateActive(a) {
  if (a.kind === 'kraft' && !a.ex.some(e => e.sets.some(s => s.done))) return 'Noch kein Satz abgehakt.';
  if (a.kind === 'boxen' && !(a.box.rounds > 0)) return 'Trag die Rundenzahl ein.';
  if (a.kind === 'lauf' && !(a.run.km > 0 && a.run.sec > 0)) return 'Trag Distanz und Zeit ein.';
  return null;
}
function finishSession() {
  const a = S.active; if (!a) return;
  if (a.kind === 'lauf' && a.run && a.run.live && a.run.live.on) trackStop();
  const err = validateActive(a); if (err) { toast(err); return; }
  const out = cleanSession(a), plan = planDiff(a);
  const nextUp = out.kind === 'kraft' ? out.ex.map(e => ({ e, s: suggest({ sets: (a.ex.find(x => x.id === e.id)?.sets.length) || e.sets.length, lo: e.lo, hi: e.hi, inc: e.inc, bw: e.bw }, e.sets) })).filter(x => x.s.mode === 'up') : [];
  const prs = out.kind === 'kraft' ? out.ex.filter(e => e.sets.some(s => s.pr)).map(e => e.name) : [];
  S.sessions = { ...S.sessions, [out.id]: out };
  persistSession(out);
  S.active = null; S.rest = null; nativeRestNotify(); S.showWorkout = false;
  if (S.bt.running) { S.bt.running = false; S.bt.phase = 'idle'; }
  saveActive(true); wakeOff();
  S.sheet = { type: 'summary', id: out.id, edited: !!a.editing, plan, nextUp: nextUp.map(x => ({ name: x.e.name, from: x.s.prevW, to: x.s.w, bw: x.e.bw })), prs };
  planReminders(); autoBackup(true);
  commit();
}
function discardActive() { trackUnwatch(); S.active = null; S.rest = null; nativeRestNotify(); S.showWorkout = false; S.sheet = null; if (S.bt.running) { S.bt.running = false; S.bt.phase = 'idle'; } saveActive(true); wakeOff(); commit(); }
function editSession(id) {
  if (S.active) { toast('Erst die laufende Einheit beenden'); return; }
  const s = S.sessions[id]; if (!s) return;
  const a = clone(s); a.editing = true; a.origMonth = monthOf(s); a.durMin = sessMinutes(s) || 60;
  if (a.kind === 'kraft') a.ex = a.ex.map(e => ({ ...e, rest: 90, sug: null, prev: [], sets: e.sets.map(x => ({ w: x.w, r: x.r, rl: x.rl != null ? x.rl : null, rr: x.rr != null ? x.rr : null, tr: x.r, done: true, pr: !!x.pr, f: !!x.f })) }));
  S.active = a; S.showWorkout = true; S.sheet = null; saveActive(true); commit();
}
function deleteSession(id) {
  const s = S.sessions[id]; if (!s) return;
  const ns = { ...S.sessions }; delete ns[id]; S.sessions = ns; removeSession(id); planReminders(); toast('Einheit gelöscht'); commit();
}

/* ---------- boxing round timer ---------- */
function btStart() {
  unlockAudio(); const cfg = { ...S.bt.cfg };
  S.bt = { phase: cfg.prep > 0 ? 'prep' : 'round', running: true, paused: false, round: cfg.prep > 0 ? 0 : 1, end: Date.now() + (cfg.prep > 0 ? cfg.prep : cfg.round) * 1000, left: 0, done: 0, cfg, warned: false, cd: 0 };
  if (cfg.prep > 0) sfx('tick'); else bell(1);
  wakeOn(); nativeBoxNotify(); commit();
}
function nativeBoxNotify() {
  const b = S.bt, live = b.running && !b.paused && b.phase !== 'done' && b.phase !== 'idle';
  const title = b.phase === 'round' ? (b.round >= b.cfg.rounds ? 'Letzte Runde vorbei' : 'Runde ' + b.round + ' vorbei') : 'Runde ' + (b.round + 1) + ' startet';
  nativeNotify(102, live ? b.end : null, title, b.phase === 'round' ? 'Pause' : 'Los geht’s');
}
function btPause() { const b = S.bt; if (!b.running) return; if (b.paused) { b.end = Date.now() + b.left; b.paused = false; } else { b.left = Math.max(0, b.end - Date.now()); b.paused = true; } nativeBoxNotify(); commit(); }
function btSkip() { const b = S.bt; if (!b.running) return; if (b.paused) { b.paused = false; } b.end = Date.now(); btTick(Date.now()); commit(); }
function btStop() {
  const b = S.bt; const done = b.phase === 'round' ? b.round - 1 : b.phase === 'prep' ? 0 : b.round;
  b.running = false; b.paused = false; b.phase = 'idle'; b.done = Math.max(b.done || 0, done);
  if (S.active && S.active.kind === 'boxen' && b.done > 0) { S.active.box.rounds = b.done; S.active.box.round = b.cfg.round; S.active.box.rest = b.cfg.rest; touch(); }
  nativeBoxNotify(); wakeOff(); commit();
}
function btTick(now) {
  const b = S.bt; if (!b.running || b.paused) return;
  let sound = null, guard = 0;
  while (now >= b.end && b.phase !== 'done' && guard++ < 999) {
    if (b.phase === 'prep') { b.phase = 'round'; b.round = 1; b.end += b.cfg.round * 1000; b.warned = false; sound = 'start'; }
    else if (b.phase === 'round') {
      b.done = b.round;
      if (b.round >= b.cfg.rounds) { b.phase = 'done'; sound = 'end'; }
      else if (b.cfg.rest > 0) { b.phase = 'rest'; b.end += b.cfg.rest * 1000; b.cd = 0; sound = 'end'; }
      else { b.round++; b.end += b.cfg.round * 1000; b.warned = false; sound = 'start'; }
    } else if (b.phase === 'rest') { b.phase = 'round'; b.round++; b.end += b.cfg.round * 1000; b.warned = false; sound = 'start'; }
  }
  const left = b.end - now;
  if (b.phase === 'round' && !b.warned && b.cfg.warn > 0 && left <= b.cfg.warn * 1000 && left > 0) { b.warned = true; if (!sound) sound = 'warn'; }
  if ((b.phase === 'rest' || b.phase === 'prep') && left <= 3000 && left > 0) { const sec = Math.ceil(left / 1000); if (sec !== b.cd) { b.cd = sec; if (!sound) sound = 'tick'; } }
  if (sound === 'start') { bell(1); buzz(350); say('Runde ' + b.round); }
  else if (sound === 'end') { bell(3); buzz([300, 120, 300, 120, 300]); say(b.phase === 'done' ? 'Geschafft' : 'Pause'); }
  else if (sound === 'warn') { clack(2); buzz(90); }
  else if (sound === 'tick') sfx('tick');
  if (sound === 'start' || sound === 'end') nativeBoxNotify();
  if (b.phase === 'done') {
    b.running = false;
    if (S.active && S.active.kind === 'boxen') { S.active.box.rounds = b.done; S.active.box.round = b.cfg.round; S.active.box.rest = b.cfg.rest; saveActive(); }
    toast('Alle ' + b.done + ' Runden geschafft');
    wakeOff();
  }
}

/* ---------- ticker ---------- */
let _lastSec = 0;
setInterval(() => {
  const now = Date.now(); let ch = false;
  quietForeground(now);
  liveSync(now);
  if (S.rest && S.rest.kind === 'hold') {
    const r = S.rest;
    if (!r.go) { const pl = r.start - now; if (pl > 0) { const sc = Math.ceil(pl / 1000); if (sc <= 3 && sc !== r.pcd) { r.pcd = sc; sfx('tick'); } } else { r.go = true; sfx('last'); buzz(120); say('Los'); } }
    const left = r.end - now;
    if (r.go && !r.fired && pref('countdown') !== false && left > 0 && left <= 3000) { const sc = Math.ceil(left / 1000); if (sc !== r.cd) { r.cd = sc; sfx('tick'); } }
    if (now >= r.end && !r.fired) { r.fired = true; sfx('end'); buzz([220, 90, 220]); say(r.side === 'L' ? 'Geschafft. Jetzt rechts' : 'Geschafft'); holdDone(false); }
    ch = true;
  } else if (S.rest) {
    const left = S.rest.end - now;
    if (!S.rest.fired && pref('countdown') !== false && left > 0 && left <= 3000) { const sc = Math.ceil(left / 1000); if (sc !== S.rest.cd) { S.rest.cd = sc; sfx(sc === 1 ? 'last' : 'tick'); } }
    if (now >= S.rest.end && !S.rest.fired) { S.rest.fired = true; sfx('end'); buzz([220, 90, 220]); say(S.rest.kind === 'switch' ? S.rest.say : 'Pause vorbei. ' + S.rest.say); }
    if (now >= S.rest.end + 5000) S.rest = null;
    ch = true;
  }
  if (S.bt.running) { btTick(now); ch = true; }
  const sec = Math.floor(now / 1000);
  if (!ch && S.active && sec !== _lastSec) ch = true;
  _lastSec = sec;
  if (ch) commit();
}, 250);

/* ---------- stats ---------- */
function weekStart(n) { return addDays(mondayOf(new Date()), -7 * (n - 1)); }
function inRange(list, from) { const k = dkey(from); return list.filter(s => s.date >= k); }
function weekIndex(s, from) { return Math.floor((parseDkey(s.date) - from) / (7 * 86400000) + 1e-6); }
function computeStats(src, nWeeks) {
  const from = weekStart(nWeeks), list = inRange(sortedSessions(src), from);
  const weeks = Array.from({ length: nWeeks }, (_, i) => { const d = addDays(from, i * 7); return { d, kw: isoWeek(d), byColor: { push: 0, pull: 0, box: 0, run: 0 }, km: 0, rounds: 0, vol: 0 }; });
  let vol = 0, km = 0, rounds = 0, runSec = 0;
  for (const s of list) {
    const w = weeks[weekIndex(s, from)]; if (!w) continue;
    w.byColor[s.color] = (w.byColor[s.color] || 0) + 1;
    if (s.kind === 'lauf') { km += s.run.km || 0; runSec += s.run.sec || 0; w.km += s.run.km || 0; }
    if (s.kind === 'boxen') { rounds += s.box.rounds || 0; w.rounds += s.box.rounds || 0; }
  }
  return { from, list, weeks, count: list.length, vol, km, rounds, runSec, perWeek: list.length / nWeeks };
}
function exerciseSeries(src, exId) {
  const pts = [];
  for (const s of sortedSessions(src).slice().reverse()) {
    if (s.kind !== 'kraft') continue;
    const e = (s.ex || []).find(x => x.id === exId); if (!e || !e.sets.length) continue;
    let best = 0, bs = null;
    for (const st of e.sets) { const v = e1rm(loadOf(e, st.w), st.r); if (v > best) { best = v; bs = st; } }
    pts.push({ date: s.date, y: round2(best), set: bs, bw: e.bw });
  }
  return pts;
}
function exerciseIndex(src) {
  const map = {};
  for (const s of sortedSessions(src)) {
    if (s.kind !== 'kraft') continue;
    for (const e of s.ex || []) {
      const m = map[e.id] || (map[e.id] = { id: e.id, name: e.name, bw: e.bw, n: 0, best: 0, bestSet: null, bestDate: null, last: s.date });
      m.n++;
      for (const st of e.sets) { const v = e1rm(loadOf(e, st.w), st.r); if (v > m.best) { m.best = v; m.bestSet = st; m.bestDate = s.date; } }
    }
  }
  return Object.values(map).sort((a, b) => b.n - a.n);
}

/* ---------- einfache Statistik: Fortschritt, Serien, Vergleich mit dem letzten Mal ---------- */
const STAT_RANGES = [[4, '4 Wochen', 'in 4 Wochen'], [13, '3 Monate', 'in 3 Monaten'], [52, '1 Jahr', 'im letzten Jahr']];
/* bester Satz einer Übung, bewertet als „Kraftwert“ (Gewicht und Wiederholungen zusammen) */
function bestSetOf(e) { let set = null, v = 0; for (const st of (e && e.sets) || []) { const x = e1rm(loadOf(e, st.w), st.r); if (x > v) { v = x; set = st; } } return { set, v }; }
/* Wochen am Stück mit mindestens einer Einheit; die laufende Woche zählt mit, sobald trainiert wurde */
function weekStreak(src) {
  const weeks = new Set(Object.values(src || {}).filter(Boolean).map(s => dkey(mondayOf(parseDkey(s.date)))));
  let d = mondayOf(new Date()), n = 0;
  if (!weeks.has(dkey(d))) d = addDays(d, -7);
  while (weeks.has(dkey(d))) { n++; d = addDays(d, -7); }
  return n;
}
/* pro Übung: Verlauf, aktueller Stand, Vergleich mit vor 4 Wochen, neue Rekorde */
function exerciseProgress(src) {
  const map = {};
  for (const s of sortedSessions(src).slice().reverse()) {
    if (s.kind !== 'kraft') continue;
    for (const e of s.ex || []) {
      const b = bestSetOf(e); if (!b.set) continue;
      const m = map[e.id] || (map[e.id] = { id: e.id, name: e.name, bw: !!e.bw, sec: isSec(e), pts: [], prs: [] });
      m.lo = e.lo || m.lo; m.hi = e.hi || m.hi; m.inc = e.inc || m.inc;
      const prevBest = m.pts.reduce((x, p) => Math.max(x, p.y), 0);
      const p = { date: s.date, y: round2(b.v), set: b.set, bw: !!e.bw, sec: isSec(e) };
      if (m.pts.length && p.y > prevBest + 0.01) m.prs.push(p.date);
      m.pts.push(p); m.name = e.name;
    }
  }
  const cut = dkey(addDays(new Date(), -28));
  return Object.values(map).map(x => {
    const last = x.pts[x.pts.length - 1];
    let base = null; for (const p of x.pts) if (p.date <= cut) base = p;
    if (!base && x.pts.length > 1) base = x.pts[0];
    const trend = !base || base === last ? 'neu' : last.y > base.y * 1.02 ? 'up' : last.y < base.y * 0.98 ? 'down' : 'eq';
    const best = x.pts.reduce((m, p) => (p.y > m.y ? p : m), x.pts[0]);
    return { ...x, last, base, trend, best };
  });
}
/* Gewicht in Worten, auch für Körpergewichtsübungen */
const wlab = (bw, w) => (bw ? (w > 0 ? '+' + fmtKg(w) + ' kg' : 'Körpergewicht') : fmtKg(w || 0) + ' kg');
/* Eintrag derselben Übung aus der Einheit davor (zeitlich vor s) */
function prevEntryBefore(exId, s, src) {
  const key = s.date + s.start;
  for (const o of sortedSessions(src)) {
    if (o.id === s.id || o.kind !== 'kraft' || o.date + o.start >= key) continue;
    const e = (o.ex || []).find(x => x.id === exId);
    if (e && e.sets && e.sets.length) return e;
  }
  return null;
}
/* Vergleich einer Übung mit dem letzten Mal: up / eq / down / neu, mit kurzem Text */
function compareEx(e, p) {
  if (!p) return { kind: 'neu', text: 'zum ersten Mal' };
  const wa = Math.max(0, ...e.sets.map(x => x.w || 0)), wb = Math.max(0, ...p.sets.map(x => x.w || 0));
  if (wa > wb) return { kind: 'up', text: wlab(e.bw, wb) + ' → ' + wlab(e.bw, wa) };
  if (wa === wb) {
    const reps = x => x.sets.filter(t => (t.w || 0) === wa).reduce((n, t) => n + (t.r || 0), 0), ra = reps(e), rb = reps(p);
    if (ra > rb) return { kind: 'up', text: '+' + (ra - rb) + ' ' + RU(e) + ' bei ' + wlab(e.bw, wa) };
    if (ra < rb) return { kind: 'down', text: (ra - rb) + ' ' + RU(e) + ' bei ' + wlab(e.bw, wa) };
    return { kind: 'eq', text: 'gleich wie letztes Mal' };
  }
  const a = bestSetOf(e).v, b = bestSetOf(p).v;
  return a > b * 1.01 ? { kind: 'up', text: 'mehr Wiederholungen mit weniger Gewicht' } : { kind: a < b * 0.99 ? 'down' : 'eq', text: wlab(e.bw, wb) + ' → ' + wlab(e.bw, wa) };
}
function compareSession(s, src) {
  if (s.kind === 'kraft') return (s.ex || []).filter(e => e.sets && e.sets.length).map(e => ({ name: e.name, pr: e.sets.some(x => x.pr), ...compareEx(e, prevEntryBefore(e.id, s, src)) }));
  const key = s.date + s.start, act = s.run && (s.run.act || 'Laufen');
  const prev = sortedSessions(src).find(o => o.id !== s.id && o.kind === s.kind && o.date + o.start < key && (s.kind !== 'lauf' || (o.run && (o.run.act || 'Laufen') === act)));
  if (!prev) return [];
  if (s.kind === 'lauf') {
    const out = [], v = x => (x.km > 0 && x.sec > 0 ? x.km / (x.sec / 3600) : 0), r = x => cardioRate(x);
    if (v(s.run) > v(prev.run) * 1.01) out.push({ name: 'Schneller', kind: 'up', text: r(prev.run).main + ' → ' + r(s.run).main + ' ' + r(s.run).unit });
    if ((s.run.km || 0) > (prev.run.km || 0) + 0.05) out.push({ name: 'Weiter', kind: 'up', text: fmt1(prev.run.km) + ' → ' + fmt1(s.run.km) + ' km' });
    return out;
  }
  if (s.kind === 'boxen' && (s.box.rounds || 0) > (prev.box.rounds || 0)) return [{ name: 'Mehr Runden', kind: 'up', text: prev.box.rounds + ' → ' + s.box.rounds }];
  return [];
}

/* ---------- Formkurve: Gesamtkraft und Prognose ---------- */
/* Gesamtkraft als Kettenindex (erstes Krafttraining = 100). Jede Einheit verschiebt den Index um die mittlere
   Veränderung ihrer Übungen gegenüber dem letzten Mal, gewichtet über alle aktiven Übungen. Neue Übungen
   erzeugen so keine Sprünge, und Push/Pull-Tage zählen nicht doppelt. */
function strengthIndex(src) {
  const sess = sortedSessions(src).slice().reverse().filter(s => s.kind === 'kraft');
  const last = {}, seen = {}, pts = []; let idx = 100;
  for (const s of sess) {
    const t = parseDkey(s.date).getTime(), vals = [];
    for (const e of s.ex || []) { const b = bestSetOf(e); if (b.set && b.v > 0) vals.push([e.id, b.v]); }
    if (!vals.length) continue;
    vals.forEach(([id]) => { seen[id] = t; });
    const active = Object.keys(seen).filter(id => t - seen[id] <= 42 * 86400000).length;
    let sum = 0;
    for (const [id, v] of vals) if (last[id]) sum += Math.log(Math.min(1.3, Math.max(0.7, v / last[id])));
    idx *= Math.exp(sum / Math.max(1, active));
    vals.forEach(([id, v]) => { last[id] = v; });
    const p = pts[pts.length - 1];
    if (p && p.date === s.date) { p.y = idx; p.n++; } else pts.push({ date: s.date, y: idx, n: 1 });
  }
  return pts;
}
const FC_WEEKS = 8, FC_TAU = 14;
/* Trend der letzten 8 Wochen → Prognose, die mit der Zeit abflacht (Fortschritt wird langsamer), mit Bereich */
function forecastFrom(pts, minPts = 4, minSpan = 14, cap = 0.025) {
  if (!pts || !pts.length) return { ok: false, need: minPts, readyAt: null };
  const lastK = pts[pts.length - 1].date, win = pts.filter(p => p.date >= dkey(addDays(parseDkey(lastK), -56)));
  const day = k => (parseDkey(k) - parseDkey(win[0].date)) / 86400000, span = day(lastK);
  if (win.length < minPts || span < minSpan) {
    const ready = addDays(parseDkey(win[0].date), Math.max(minSpan, 21));
    return { ok: false, need: Math.max(0, minPts - win.length), readyAt: dkey(ready) > dkey(new Date()) ? dkey(ready) : null };
  }
  const n = win.length, xs = win.map(p => day(p.date)), ys = win.map(p => p.y);
  const mx = xs.reduce((a, b) => a + b, 0) / n, my = ys.reduce((a, b) => a + b, 0) / n;
  let sxy = 0, sxx = 0; for (let i = 0; i < n; i++) { sxy += (xs[i] - mx) * (ys[i] - my); sxx += (xs[i] - mx) ** 2; }
  const b = sxx ? sxy / sxx : 0, a = my - b * mx;
  const sd = n > 2 ? Math.sqrt(ys.reduce((s, y, i) => s + (y - (a + b * xs[i])) ** 2, 0) / (n - 2)) : 0;
  const y0 = ys[n - 1], r = Math.min(cap, Math.max(0, (7 * b) / y0));
  const grow = (w, rr) => y0 * (1 + rr * FC_TAU * (1 - Math.exp(-w / FC_TAU)));
  const at = w => { const s = sd * 0.6 * Math.sqrt(w / FC_WEEKS); return { y: grow(w, r), lo: Math.max(y0 * 0.97, grow(w, r * 0.5) - s), hi: grow(w, Math.min(cap + 0.01, r * 1.5 + 0.003)) + s }; };
  return { ok: true, r, y0, lastK, endK: dkey(addDays(parseDkey(lastK), FC_WEEKS * 7)), at };
}
/* Ziel pro Übung in 8 Wochen als Satz (Gewicht × Wiederholungen) */
function exerciseGoal(x) {
  const fc = forecastFrom(x.pts, 3, 14, 0.03); if (!fc.ok || !(fc.r > 0)) return { fc, set: null };
  const P = fc.at(FC_WEEKS).y, cur = x.last.set, bwKg = x.bw ? Number(pref('bw')) || 0 : 0;
  const lo = x.lo || 8, hi = Math.max(x.hi || 12, lo), inc = x.inc || 2.5, w0 = cur.w || 0;
  const w = Math.floor((P / (1 + lo / 30) - bwKg) / inc + 1e-9) * inc;
  if (w > w0) return { fc, set: { w: round2(w), r: lo } };
  const reps = Math.min(hi, Math.floor(30 * (P / Math.max(1, w0 + bwKg) - 1)));
  return { fc, set: reps > (cur.r || 0) ? { w: w0, r: reps } : null };
}

/* ---------- example data (only shown, never saved) ---------- */
function makeDemo() {
  const st = demoPlan(), out = {}, today = new Date(), start = addDays(mondayOf(today), -7 * 9);
  const base = { bankdruecken: 60, kniebeuge: 80, schraeg_kh: 22, ohp: 40, seitheben: 8, pushdown: 25, kreuzheben: 100, klimmzuege: 0, lh_rudern: 55, face_pulls: 20, sz_curls: 25, hammercurls: 14 };
  let seed = 7; const rnd = () => (seed = (seed * 9301 + 49297) % 233280) / 233280;
  const state = {};
  for (let d = start; d <= today; d = addDays(d, 1)) {
    for (const tid of st.week[wIdx(d)]) {
      if (rnd() < 0.12) continue;
      const t = st.templates.find(x => x.id === tid); const t0 = new Date(d.getFullYear(), d.getMonth(), d.getDate(), 17, 30).getTime();
      const s = { id: 'demo_' + dkey(d) + tid, tpl: t.id, name: t.name, kind: t.kind, color: t.color, date: dkey(d), start: t0, end: t0 + (50 + Math.round(rnd() * 25)) * 60000, note: '', demo: true };
      if (t.kind === 'kraft') s.ex = t.exercises.map(c => {
        const p = state[c.id] || (state[c.id] = { w: base[c.id] || 20, r: c.lo });
        const sets = Array.from({ length: c.sets }, (_, i) => ({ w: p.w, r: Math.max(c.lo - 1, Math.min(c.hi, p.r - (i > 1 ? 1 : 0) + (rnd() < 0.3 ? 1 : 0))) }));
        if (sets.every(x => x.r >= c.hi)) { p.w = round2(p.w + c.inc); p.r = c.lo; } else p.r = Math.min(c.hi, p.r + 1);
        return { id: c.id, name: c.name, bw: c.bw, bar: c.bar, lo: c.lo, hi: c.hi, inc: c.inc, sets };
      });
      if (t.kind === 'boxen') s.box = { art: ['Sandsack', 'Pratzen', 'Sparring'][Math.floor(rnd() * 3)], rounds: 6 + Math.floor(rnd() * 5), round: 180, rest: 60, rpe: 7 };
      if (t.kind === 'lauf') { const km = round2(4 + rnd() * 5); s.run = { act: 'Laufen', art: km > 7 ? 'Longrun' : 'Locker', km, sec: Math.round(km * (330 - rnd() * 40)), hr: null }; }
      out[s.id] = s;
    }
  }
  return out;
}

/* ---------- export / import ---------- */
function textExport() {
  const lines = ['FORMKURVE · Trainingsprotokoll', ''];
  for (const s of sortedSessions()) {
    const min = sessMinutes(s);
    lines.push(dateShort(s.date) + parseDkey(s.date).getFullYear() + ' · ' + s.name + (min ? ' · ' + min + ' min' : ''));
    if (s.kind === 'kraft') for (const e of s.ex) lines.push('  ' + e.name + (e.uni ? ' (links/rechts)' : '') + ': ' + e.sets.map(x => fmtSet(e.bw, x, true, isSec(e))).join(', '));
    if (s.kind === 'boxen') lines.push('  ' + s.box.art + ': ' + s.box.rounds + ' × ' + fmtDur(s.box.round) + (s.box.rpe ? ' · RPE ' + s.box.rpe : ''));
    if (s.kind === 'lauf') { const r = cardioRate(s.run); lines.push('  ' + (s.run.act || 'Laufen') + ', ' + s.run.art + ': ' + fmt1(s.run.km) + ' km in ' + fmtDur(s.run.sec) + ' · ' + r.main + ' ' + r.unit); }
    if (s.note) lines.push('  Notiz: ' + s.note);
    lines.push('');
  }
  return lines.join('\n');
}
async function shareText(text, title) {
  try { if (navigator.share) { await navigator.share({ title, text }); return; } } catch (e) { if (e && e.name === 'AbortError') return; }
  try { await navigator.clipboard.writeText(text); toast('In die Zwischenablage kopiert'); }
  catch (e) { S.sheet = { type: 'text', title, text }; commit(); }
}
async function exportJSON() {
  const data = backupJSON();
  const name = 'formkurve-backup-' + dkey(new Date()) + '.json';
  const done = msg => { S.meta.lastBackup = Date.now(); saveMeta(); toast(msg); };
  const FS = nativePlugin('Filesystem'), SH = nativePlugin('Share');
  if (FS && SH) { // iPhone-App: Datei schreiben und über das Teilen-Menü sichern
    try { const w = await FS.writeFile({ path: name, data, directory: 'CACHE', encoding: 'utf8' }); await SH.share({ title: 'Formkurve-Backup', url: w.uri }); done('Backup bereit. Speicher es z. B. in „Dateien“.'); return; }
    catch (e) { if (e && /cancel/i.test(String(e.message || e))) return; }
  }
  try {
    const file = new File([data], name, { type: 'application/json' });
    if (navigator.canShare && navigator.canShare({ files: [file] })) { await navigator.share({ files: [file], title: 'Formkurve-Backup' }); done('Backup bereit. Speicher es z. B. in „Dateien“.'); return; }
  } catch (e) { if (e && e.name === 'AbortError') return; }
  try {
    const url = URL.createObjectURL(new Blob([data], { type: 'application/json' }));
    const a = document.createElement('a'); a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 5000); done('Backup heruntergeladen');
  } catch (e) { S.sheet = { type: 'text', title: 'Backup (JSON)', text: data }; commit(); }
}
/* Backup-Inhalt übernehmen: Einheiten werden ergänzt (gleiche ID = überschrieben), Plan und Einstellungen aus dem Backup */
function restoreData(d) {
  if (!d || d.app !== 'formkurve' || !Array.isArray(d.sessions)) throw new Error('format');
  const ns = { ...S.sessions }, list = [];
  for (const s of d.sessions) if (s && s.id && s.date && s.kind) { ns[s.id] = s; list.push(s); }
  S.sessions = ns; Store.putSessions(list);
  if (d.settings) { const st = normalizeSettings(d.settings); if (st) { S.settings = st; applyTheme(); Store.put('settings', S.settings); } }
  planReminders();
  return list.length;
}
function importJSON(file) {
  const fr = new FileReader();
  fr.onload = () => {
    try { const n = restoreData(JSON.parse(fr.result)); toast(n + ' Einheiten importiert'); }
    catch (e) { toast('Datei nicht erkannt. Wähle ein Formkurve-Backup (.json).'); }
    commit();
  };
  fr.readAsText(file);
}
async function resetAll() {
  await Store.clearAll();
  S.sessions = {}; S.settings = null; S.active = null; S.meta = {}; S.sheet = null; S.tab = 'heute'; S.demo = null;
  applyTheme(); commit();
}
function finishOnboarding(settings) {
  S.settings = settings; S.tab = 'heute'; Store.put('settings', S.settings); applyTheme(); askPersist();
  if (Cap() && !S.meta.sideAt) { S.meta.sideAt = Date.now(); saveMeta(); } planReminders(); commit();
}


