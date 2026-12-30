/* ---------- workout overlay ---------- */
function Workout() {
  const a = S.active, el = useRef(null);
  useEffect(() => { if (el.current) el.current.scrollTop = 0; }, [a.id]);
  const doneSets = a.kind === 'kraft' ? a.ex.reduce((n, e) => n + e.sets.filter(s => s.done).length, 0) : 0;
  const allSets = a.kind === 'kraft' ? a.ex.reduce((n, e) => n + e.sets.length, 0) : 0;
  return html`<div class=${'wo t-' + a.color} ref=${el} role="dialog" aria-label=${a.name}>
    <div class="wo-in">
      <div class="wo-head">
        <div class="row">
          <button class="iconbtn" aria-label="Minimieren" onClick=${() => { S.showWorkout = false; commit(); }}>${I.down}</button>
          <span class="disc"></span>
          <div class="grow"><div class="h2" style="font-size:28px">${a.name}</div>
            <div class="clock">${a.editing ? 'Bearbeiten · ' + dateShort(a.date) : a.log ? 'Nachtragen · ' + dateShort(a.date) : fmtDur((Date.now() - a.start) / 1000)}${a.kind === 'kraft' ? ' · ' + doneSets + '/' + allSets + ' Sätze' : ''}</div></div>
          <button class="btn c sm" onClick=${() => { S.sheet = { type: 'finish' }; commit(); }}>${quiet(a) ? 'Speichern' : 'Beenden'}</button>
        </div>
        ${a.kind === 'kraft' && html`<div class="segbar" aria-hidden="true">${a.ex.map(e => e.sets.map(s => html`<i class=${s.done ? 'on' : ''}></i>`))}</div>`}
        ${a.log && html`<p class="tiny faint" style="margin:0">Kein Timer beim Nachtragen. Uhrzeit und Dauer stellst du beim Speichern ein.</p>`}
      </div>
      ${a.kind === 'kraft' && html`<${KraftLog} a=${a} />`}
      ${a.kind === 'boxen' && html`<${BoxLog} a=${a} />`}
      ${a.kind === 'lauf' && html`<${RunLog} key=${a.id + '-' + (a.run.trackVer || 0)} a=${a} />`}
      <div class="sec"><label class="field"><span>Notiz</span>
        <textarea id=${'note-' + a.id} class="inp" placeholder="Wie lief's? Technik, Schlaf, Schmerzen …" value=${a.note || ''} onInput=${e => { a.note = e.target.value; saveActive(); }}></textarea></label></div>
    </div>
  </div>`;
}
function KraftLog({ a }) {
  const cur = a.ex.findIndex(e => e.sets.some(s => !s.done));
  const prev = useRef(cur);
  useEffect(() => {
    // nach der letzten Satz einer Übung sanft zur nächsten scrollen
    if (prev.current >= 0 && cur >= 0 && cur !== prev.current && !quiet(a)) {
      const el = document.getElementById('ex-' + a.ex[cur].id);
      const calm = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
      if (el) setTimeout(() => el.scrollIntoView({ behavior: calm ? 'auto' : 'smooth', block: 'start' }), 350);
    }
    prev.current = cur;
  }, [cur]);
  const doneEx = a.ex.filter(e => e.sets.length && e.sets.every(s => s.done)).length;
  return html`<div class="stack">
    <div class="row between"><span class="eyebrow">${doneEx} von ${a.ex.length} Übungen</span>
      ${a.ex.length > 1 && html`<button class="btn sm ghost" onClick=${() => { S.sheet = { type: 'order' }; commit(); }}>${I.grip} Reihenfolge</button>`}</div>
    ${a.ex.map((e, ei) => html`<${ExCard} key=${e.id} a=${a} e=${e} ei=${ei} now=${ei === cur && !quiet(a)} />`)}
    <button class="btn ghost block" onClick=${() => { S.sheet = { type: 'addEx' }; commit(); }}>${I.plus} Übung hinzufügen</button>
  </div>`;
}
function ExCard({ a, e, ei, now }) {
  const [restOpen, setRestOpen] = useState(false);
  const [devOpen, setDevOpen] = useState(false);
  const devs = devicesOf(e.id);
  const [open, setOpen] = useState(false);
  const [more, setMore] = useState(false);
  const allDone = e.sets.length > 0 && e.sets.every(s => s.done);
  if (allDone && !open && !quiet(a)) return html`<button id=${'ex-' + e.id} class="card ex-done" aria-expanded="false" onClick=${() => setOpen(true)}>
    <span class="okdot">${I.check}</span><span class="grow" style="min-width:0;text-align:left"><b class="h3">${e.name}</b><div class="tiny faint data" style="letter-spacing:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${e.sets.map(s => fmtSet(e.bw, s, false, isSec(e))).join(' · ')}</div></span>
    ${e.sets.some(s => s.pr) ? html`<span class="pr">Rekord</span>` : null}<span class="iconbtn" aria-hidden="true">${I.down}</span></button>`;
  const auto = !!pref('restByReps');
  const sugIcon = !e.sug ? null : e.sug.mode === 'up' ? I.up : e.sug.mode === 'low' ? I.alert : I.eq;
  const pw = s => fmtSet(e.bw, s, false, isSec(e));
  const sideIn = (s, si, k, l) => html`<${NumInput} id=${k + '-' + a.id + '-' + ei + '-' + si} label=${'Satz ' + (si + 1) + ' ' + l} decimals=${false} value=${s[k]} placeholder=${s.f ? 'max' : s.tr}
    onChange=${v => { s[k] = v == null ? null : Math.round(v); if (s.done) s.r = Math.min(s.rl != null ? s.rl : s.tr, s.rr != null ? s.rr : s.tr); touch(); }} />`;
  return html`<div id=${'ex-' + e.id} class=${'card ex' + (now ? ' now' : '')}>
    ${now && html`<div class="eyebrow now-tag">Jetzt dran</div>`}
    ${allDone && open && !quiet(a) && html`<button class="link" style="align-self:flex-start" onClick=${() => setOpen(false)}>Einklappen</button>`}
    <div class="ex-title">${VIDEO[e.id] && html`<${ExVid} id=${e.id} name=${e.name} live=${now} />`}<div class="grow"><div class="h3">${e.name}</div>
      <div class="row wrap" style="gap:4px 8px;margin-top:4px"><span class="tiny faint data" style="letter-spacing:0">${e.sets.length} × ${e.lo}–${e.hi} ${RU(e)}</span>
        ${!quiet(a) && html`<button class="restchip" aria-expanded=${restOpen ? 'true' : 'false'} onClick=${() => { setRestOpen(!restOpen); setDevOpen(false); }}>Pause ${fmtDur(restFor(e, a))}</button>`}
        ${devs && html`<button class="restchip dev" aria-expanded=${devOpen ? 'true' : 'false'} aria-label=${'Gerät: ' + devLabel(e.id) + ', ändern'} onClick=${() => { setDevOpen(!devOpen); setRestOpen(false); }}>${devLabel(e.id)}${I.down}</button>`}
        ${e.uni && html`<span class="tag">${uniLabel(e)}</span>`}${e.amrap && html`<span class="tag">letzter Satz max</span>`}</div></div>
      ${e.bar && html`<button class="btn sm ghost" onClick=${() => { const w = (e.sets.find(s => !s.done) || e.sets[0]).w; S.sheet = { type: 'plates', w: w || S.settings.prefs.bar }; commit(); }}>Scheiben</button>`}
    </div>
    ${devOpen && devs && html`<div class="card flat stack" style="gap:10px;padding:12px">
      <span class="small">${a.editing || a.log ? 'An welchem Gerät war das?' : 'Womit machst du die Übung heute?'}</span>
      <div class="chips">${devs.map(v => { const l = lastBest(v.id), on = v.id === e.id; return html`<button class=${'chip c' + (on ? ' on' : '')} aria-pressed=${on ? 'true' : 'false'} onClick=${() => { setDevOpen(false); swapDevice(ei, v.id); }}>${v.label}${l && l.set.w > 0 ? html`<span class="dev-w">${fmtKg(l.set.w)} kg</span>` : null}</button>`; })}</div>
      <p class="tiny faint" style="margin:0">Jedes Gerät hat eigene Gewichte und einen eigenen Verlauf.${a.editing ? '' : ' Die Auswahl gilt nur für heute.'}</p>
      ${!a.editing && tpl(a.tpl) && html`<button class="link" style="align-self:flex-start;text-align:left" onClick=${() => { S.sheet = { type: 'dev', id: a.tpl }; commit(); }}>Alte Gewichte gehören zu einem anderen Gerät?</button>`}
    </div>`}
    ${restOpen && !quiet(a) && html`<div class="card flat stack" style="gap:8px;padding:12px">
      ${auto ? html`<p class="small" style="margin:0">Immer nach Tabelle: ${restExplain(e, a)}. Abschalten unter Plan → Pausen.</p>`
        : html`<div class="row between" style="gap:10px"><span class="small">Pause zwischen den Sätzen</span><div style="width:150px"><${Stepper} label="Pause" value=${restFor(e, a)} min=${15} max=${600} step=${15} fmt=${fmtDur} onChange=${v => setExRest(e, v)} /></div></div>
          ${isManual(e) ? html`<p class="tiny faint" style="margin:0">Selbst eingestellt, gilt auch in deinem Plan. Empfehlung: <b class="data">${fmtDur(recRest(e, a))}</b> (${restExplain(e, a)}).</p>
              <button class="btn sm" style="align-self:flex-start" onClick=${() => resetExRest(e)}>Empfehlung übernehmen</button>`
            : html`<p class="tiny faint" style="margin:0">Empfehlung: ${restExplain(e, a)}. Änderst du sie, gilt das auch in deinem Plan.</p>`}`}
    </div>`}
    ${e.dropTip && !e.dropTip.done && !quiet(a) && html`<div class="sug low">${I.alert}<span>Starker Abfall (${e.dropTip.from} → ${e.dropTip.to} ${RU(e)}). Mehr Pause hilft meistens.</span></div>
      <div class="row wrap" style="gap:8px"><button class="btn sm" onClick=${() => { setExRest(e, restFor(e, a) + 30); e.dropTip.done = true; touch(); }}>+0:30 Pause für diese Übung</button><button class="btn sm ghost" onClick=${() => { e.dropTip.done = true; touch(); }}>Passt so</button></div>`}
    ${e.sug && html`<div class=${'sug ' + e.sug.mode}>${sugIcon}<span>${e.sug.text}${e.uni ? (/[.!?]$/.test(e.sug.text) ? '' : '.') + ' Es zählt die schwächere Seite.' : ''}</span></div>`}
    <div class="sets">
      <div class=${'set head' + (e.uni ? ' uni' : '')} aria-hidden="true"><span></span><span>Vorher</span><span>${e.bw ? '+kg' : 'kg'}</span>${e.uni ? html`<span>Links</span><span>Rechts</span>` : html`<span>${isSec(e) ? 'Sek' : 'Wdh'}</span>`}<span></span></div>
      ${e.sets.map((s, si) => html`<div class=${'set' + (e.uni ? ' uni' : '') + (s.done ? ' done' : '')} key=${si}>
        <button class="n" aria-label=${'Satz ' + (si + 1) + (s.f ? ': bis Muskelversagen, umschalten' : ': normal, auf bis Muskelversagen umschalten')} onClick=${() => toggleF(ei, si)}>${s.pr ? html`<span class="pr">PR</span>` : s.f ? html`<span class="mx">MAX</span>` : si + 1}</button>
        <span class="prev">${pw(e.prev[si])}</span>
        <${NumInput} id=${'w-' + a.id + '-' + ei + '-' + si} label=${'Satz ' + (si + 1) + ' Gewicht'} value=${s.w} placeholder=${e.bw ? '0' : 'kg'}
          onChange=${v => { const was = s.w; s.w = v; if (s.done && v == null) s.done = false;
            if (v != null && pref('carryW') !== false) e.sets.forEach((x, j) => { if (j > si && !x.done && (x.w == null || x.w === was)) x.w = v; }); touch(); }} />
        ${e.uni ? [sideIn(s, si, 'rl', 'Wiederholungen links'), sideIn(s, si, 'rr', 'Wiederholungen rechts')]
          : html`<${NumInput} id=${'r-' + a.id + '-' + ei + '-' + si} label=${'Satz ' + (si + 1) + ' Wiederholungen'} decimals=${false} value=${s.r} placeholder=${s.f ? 'max' : s.tr}
          onChange=${v => { s.r = v == null ? null : Math.round(v); touch(); }} />`}
        <button class="chk" aria-label=${'Satz ' + (si + 1) + (s.done ? ' zurücksetzen' : ' abhaken')} aria-pressed=${s.done ? 'true' : 'false'} onClick=${() => toggleSet(ei, si)}>${I.check}</button>
      </div>`)}
    </div>
    ${isSec(e) && !quiet(a) && holdNext(e) && !(S.rest && S.rest.kind === 'hold') && html`<button class="btn c block hold-btn" onClick=${() => startHold(ei)}>${holdNext(e).label}</button>`}
    <div class="ex-foot">
      <button class="btn sm ghost" onClick=${() => addSet(ei)}>+ Satz</button>
      <button class="btn sm ghost" disabled=${e.sets.length < 2} onClick=${() => removeSet(ei)}>− Satz</button>
      ${a.log && e.sets.some(s => !s.done) && html`<button class="btn sm" onClick=${() => fillTargets(ei)}>Ziel übernehmen</button>`}
      <span class="grow"></span>
      <button class="btn sm ghost" aria-expanded=${more ? 'true' : 'false'} onClick=${() => setMore(!more)}>${more ? 'Weniger' : 'Mehr'}</button>
    </div>
    ${more && html`<div class="card flat stack" style="gap:2px;padding:6px 12px">
      <${Toggle} on=${!!e.uni} label="Einarmig" hint="Wiederholungen für links und rechts getrennt" onChange=${v => setExUni(e, v)} />
      <hr class="hr" /><${Toggle} on=${!!e.amrap} label="Letzter Satz bis zum Maximum" hint="So viele saubere Wiederholungen wie möglich" onChange=${v => setExAmrap(e, v)} />
      <hr class="hr" /><div class="row between" style="padding:8px 0"><span class="small muted">Heute weglassen</span><${Confirm} label="Übung entfernen" yes="Entfernen" onYes=${() => removeExercise(ei)} /></div>
    </div>`}
  </div>`;
}
function RestDock() {
  const r = S.rest; if (r.kind === 'hold') return html`<${HoldDock} r=${r} />`;
  const left = Math.max(0, (r.end - Date.now()) / 1000), over = left <= 0;
  const C = 2 * Math.PI * 19, frac = r.total ? Math.min(1, left / r.total) : 0;
  return html`<div class=${'dock t-' + S.active.color + (over ? ' alarm' : '')} role="timer" aria-live="off">
    <div class="dock-in">
      <svg class="ring" viewBox="0 0 46 46" aria-hidden="true"><circle class="bgc" cx="23" cy="23" r="19"/>
        <circle class="fg" cx="23" cy="23" r="19" stroke-dasharray=${C} stroke-dashoffset=${C * (1 - frac)} transform="rotate(-90 23 23)"/></svg>
      <div class="grow"><div class="dock-time">${over ? 'Los!' : fmtDur(Math.ceil(left))}</div><div class="tiny" style="opacity:.75;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${r.kind === 'switch' ? (over ? 'Weiter mit ' : 'Wechsel zu ') + r.label : over ? 'Nächster Satz' : 'Pause · ' + r.label}</div></div>
      ${!over && html`<button class="btn" aria-label="15 Sekunden weniger" onClick=${() => shiftRest(-15)}>−15</button><button class="btn" aria-label="15 Sekunden mehr" onClick=${() => shiftRest(15)}>+15</button>`}
      <button class="btn c" onClick=${stopRest}>${over ? 'OK' : 'Weiter'}</button>
    </div></div>`;
}

/* Halte-Timer (Plank & Co.): 5 s Vorbereitung, dann Countdown; am Ende wird der Satz eingetragen */
function HoldDock({ r }) {
  const now = Date.now(), pre = now < r.start, left = Math.max(0, ((pre ? r.start : r.end) - now) / 1000);
  const C = 2 * Math.PI * 19, frac = pre ? 1 : Math.min(1, left / r.total);
  return html`<div class=${'dock t-' + S.active.color + (pre ? '' : ' hold')} role="timer" aria-live="off">
    <div class="dock-in">
      <svg class="ring" viewBox="0 0 46 46" aria-hidden="true"><circle class="bgc" cx="23" cy="23" r="19"/>
        <circle class="fg" cx="23" cy="23" r="19" stroke-dasharray=${C} stroke-dashoffset=${C * (1 - frac)} transform="rotate(-90 23 23)"/></svg>
      <div class="grow"><div class="dock-time">${pre ? Math.ceil(left) : fmtDur(Math.ceil(left))}</div>
        <div class="tiny" style="opacity:.75;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${pre ? 'In Position gehen · ' : 'Halten · '}${r.label}</div></div>
      <button class="btn" onClick=${stopRest}>Abbrechen</button>
      ${!pre && html`<button class="btn c" onClick=${() => holdDone(true)}>Fertig</button>`}
    </div></div>`;
}

/* ---------- boxing ---------- */
const BOX_ARTS = ['Sandsack', 'Pratzen', 'Sparring', 'Schattenboxen', 'Technik', 'Kondition', 'Seilspringen'];
function BoxLog({ a }) {
  const b = S.bt, cfg = b.cfg, now = Date.now();
  const left = b.running ? (b.paused ? b.left : Math.max(0, b.end - now)) : (b.phase === 'done' ? 0 : cfg.round * 1000);
  const phaseDur = b.phase === 'prep' ? cfg.prep : b.phase === 'rest' ? cfg.rest : cfg.round;
  const frac = b.running ? Math.min(1, left / (phaseDur * 1000)) : 1;
  const label = !b.running && b.phase !== 'done' ? 'Bereit' : b.phase === 'prep' ? 'Gleich geht’s los' : b.phase === 'rest' ? 'Pause · gleich Runde ' + (b.round + 1) : b.phase === 'done' ? 'Fertig' : 'Runde ' + b.round + ' / ' + cfg.rounds;
  const warn = b.running && b.phase === 'round' && left <= cfg.warn * 1000;
  const C = 2 * Math.PI * 120;
  const setCfg = (k, v) => { if (b.running) return; b.cfg = { ...b.cfg, [k]: v }; commit(); };
  return html`<div class="stack">
    ${!quiet(a) && html`<div class="card" style="padding:0">
      <div class=${'bt' + (warn ? ' warn' : '') + (b.phase === 'rest' ? ' rest' : '')} role="timer">
        <div class="bt-phase">${label}</div>
        <div style="position:relative;width:min(100%,280px);aspect-ratio:1;display:grid;place-items:center;max-width:100%">
          <svg viewBox="0 0 260 260" style="position:absolute;inset:0;width:100%;height:100%" aria-hidden="true">
            <circle cx="130" cy="130" r="120" fill="none" stroke="var(--line-2)" stroke-width="10"/>
            <circle cx="130" cy="130" r="120" fill="none" stroke=${b.phase === 'rest' || b.phase === 'prep' ? 'var(--ink-3)' : 'var(--c)'} stroke-width="10" stroke-linecap="round"
              stroke-dasharray=${C} stroke-dashoffset=${C * (1 - frac)} transform="rotate(-90 130 130)" style="transition:stroke-dashoffset .25s linear"/></svg>
          <div class="bt-time">${fmtDur(Math.ceil(left / 1000))}</div>
        </div>
        <div class="pips" aria-label=${(b.done || 0) + ' von ' + cfg.rounds + ' Runden'}>${Array.from({ length: cfg.rounds }, (_, i) => html`<i class=${'pip' + (i < (b.done || 0) ? ' on' : (b.running && b.phase === 'round' && i === b.round - 1 ? ' now' : ''))}></i>`)}</div>
      </div>
      <div class="row" style="padding:0 16px 16px;gap:8px">
        ${!b.running ? html`<button class="btn c grow" onClick=${btStart}>${b.phase === 'done' ? 'Neu starten' : 'Timer starten'}</button>`
          : html`<button class="btn c grow" onClick=${btPause}>${b.paused ? 'Weiter' : 'Pause'}</button>
                 <button class="btn" onClick=${btSkip}>Überspringen</button><button class="btn" onClick=${btStop}>Stopp</button>`}
      </div>
    </div>`}
    ${!b.running && !quiet(a) && html`<div class="card stack" style="gap:12px">
      <div class="eyebrow">Timer</div>
      <div class="grid2">
        <label class="field"><span>Runden</span><${Stepper} label="Runden" value=${cfg.rounds} min=${1} max=${30} onChange=${v => setCfg('rounds', v)} /></label>
        <label class="field"><span>Rundenlänge</span><${Stepper} label="Rundenlänge" value=${cfg.round} min=${30} max=${600} step=${30} fmt=${fmtDur} onChange=${v => setCfg('round', v)} /></label>
        <label class="field"><span>Pause</span><${Stepper} label="Pause" value=${cfg.rest} min=${0} max=${300} step=${15} fmt=${fmtDur} onChange=${v => setCfg('rest', v)} /></label>
        <label class="field"><span>Warnsignal</span><${Stepper} label="Warnsignal vor Rundenende" value=${cfg.warn} min=${0} max=${30} step=${5} fmt=${v => (v ? v + ' s' : 'aus')} onChange=${v => setCfg('warn', v)} /></label>
      </div>
      <p class="tiny faint" style="margin:0">Gong zum Start, dreifacher Gong zum Rundenende, Klacken ${cfg.warn || 10} s vorher. Der Bildschirm bleibt an, solange der Timer läuft.</p>
    </div>`}
    <div class="card stack" style="gap:12px">
      <div class="eyebrow">Eintrag</div>
      <div class="chips">${BOX_ARTS.map(x => html`<button class=${'chip c' + (a.box.art === x ? ' on' : '')} onClick=${() => { a.box.art = x; touch(); }}>${x}</button>`)}</div>
      <div class="grid2">
        <label class="field"><span>Runden</span><${NumInput} id=${'box-r-' + a.id} decimals=${false} value=${a.box.rounds} placeholder=${cfg.rounds} onChange=${v => { a.box.rounds = v == null ? null : Math.round(v); touch(); }} /></label>
        <label class="field"><span>Rundenlänge (m:ss)</span><${DurInput} id=${'box-l-' + a.id} value=${a.box.round} onChange=${v => { if (v) { a.box.round = v; touch(); } }} /></label>
      </div>
      <label class="field"><span>Anstrengung (RPE)</span><${RPE} value=${a.box.rpe} onChange=${v => { a.box.rpe = v; touch(); }} /></label>
    </div>
  </div>`;
}

/* ---------- cardio ---------- */
const RUN_ARTS = ['Locker', 'Tempo', 'Intervalle', 'Lang', 'Wettkampf'];
function RunLog({ a }) {
  const r = a.run, act = r.act || 'Laufen', A = ACTS[act] || ACTS.Laufen, rate = cardioRate(r);
  const pace = x => (x && x.km > 0 && x.sec > 0 ? x.sec / x.km : null);
  const same = sortedSessions().filter(s => s.kind === 'lauf' && s.id !== a.id && ((s.run && s.run.act) || 'Laufen') === act);
  const bestPace = same.filter(s => s.run.km >= 3).reduce((m, s) => Math.min(m, pace(s.run) || 1e9), 1e9);
  const longest = same.reduce((m, s) => Math.max(m, s.run.km || 0), 0);
  const cur = pace(r);
  const [dur, setDur] = useState(r.sec ? fmtDur(r.sec) : '');
  const best = bestPace < 1e9 ? cardioRate({ act, km: 1, sec: bestPace }) : null;
  return html`<div class="stack">
    <${TrackCard} a=${a} />
    <div class="card stack" style="gap:14px">
      <div class="field"><span>Sportart</span><div class="chips">${Object.keys(ACTS).map(x => html`<button class=${'chip c' + (act === x ? ' on' : '')} onClick=${() => { r.act = x; touch(); }}>${x}</button>`)}</div></div>
      <div class="field"><span>Art</span><div class="chips">${RUN_ARTS.map(x => html`<button class=${'chip c' + (r.art === x ? ' on' : '')} onClick=${() => { r.art = x; touch(); }}>${x}</button>`)}</div></div>
      <div class="grid2">
        <label class="field"><span>Distanz (km)</span><${NumInput} id=${'run-km-' + a.id} value=${r.km} placeholder="5,0" onChange=${v => { r.km = v; touch(); }} /></label>
        <label class="field"><span>Zeit (mm:ss)</span><input id=${'run-t-' + a.id} class="inp num" inputmode="decimal" autocomplete="off" placeholder="28:30" value=${dur}
          onInput=${e => { setDur(e.target.value); r.sec = parseDur(e.target.value); touch(); }} /></label>
      </div>
      <div class="row between" style="align-items:flex-end">
        <div><div class="eyebrow">${actSpeed(act) ? 'Tempo' : 'Pace'}</div><div class="bigread">${rate.main}<span class="small faint" style="font-family:var(--font-body);letter-spacing:0"> ${rate.unit}</span></div></div>
        ${!A.speed && html`<div style="text-align:right"><div class="eyebrow">${actSpeed(act) ? 'Pace' : 'Tempo'}</div><div class="data" style="font-size:18px">${actSpeed(act) ? html`${cardioRate(r, true).main} ${A.unit}` : html`${cur ? fmt1(3600 / cur) : '–'} km/h`}</div></div>`}
      </div>
      ${cur && best && r.km >= 3 && cur < bestPace ? html`<div class="sug up">${I.up}<span>Dein schnellster Wert ab 3 km. Bisher: ${best.main} ${best.unit}.</span></div>` : null}
      <label class="field"><span>Puls im Schnitt (optional)</span><${NumInput} id=${'run-hr-' + a.id} decimals=${false} value=${r.hr} placeholder="bpm" onChange=${v => { r.hr = v; touch(); }} /></label>
      <label class="field"><span>Anstrengung (RPE)</span><${RPE} value=${r.rpe} onChange=${v => { r.rpe = v; touch(); }} /></label>
    </div>
    ${same.length ? html`<div class="grid2">
      <div class="tile"><span class="eyebrow">Bestwert ab 3 km</span><b class="data" style="font-size:20px">${best ? best.main : '–'}</b><span class="tiny faint">${best ? best.unit : ''}</span></div>
      <div class="tile"><span class="eyebrow">Längste Einheit</span><b class="data" style="font-size:20px">${fmt1(longest)}</b><span class="tiny faint">km</span></div></div>` : null}
  </div>`;
}

/* ---------- sheets ---------- */
function FinishSheet({ onClose }) {
  const a = S.active, err = validateActive(a);
  const sets = a.kind === 'kraft' ? a.ex.reduce((n, e) => n + e.sets.filter(s => s.done).length, 0) : 0;
  const prs = a.kind === 'kraft' ? a.ex.reduce((n, e) => n + e.sets.filter(s => s.done && s.pr).length, 0) : 0;
  const mins = shownDur(a);
  return html`<${Sheet} onClose=${onClose} label="Einheit abschließen">
    <h2 class="h2">${a.editing ? 'Änderungen speichern' : a.log ? 'Einheit nachtragen' : 'Einheit abschließen'}</h2>
    ${a.kind === 'kraft' && html`<div class="grid2">
      <div class="tile"><span class="eyebrow">Sätze</span><b>${sets}</b></div>
      <div class="tile"><span class="eyebrow">Rekorde</span><b class=${prs ? 'good' : ''}>${prs}</b></div></div>`}
    <label class="field"><span>Datum</span><input id="finish-date" type="date" class="inp" value=${a.date} max=${dkey(new Date())} onChange=${e => setDate(e.target.value)} /></label>
    <div class="grid2">
      <label class="field"><span>Beginn</span><input id="finish-time" type="time" class="inp" value=${timeOf(a.start)} onChange=${e => setStartTime(e.target.value)} /></label>
      <label class="field"><span>Dauer (Min.)</span><${Stepper} label="Dauer in Minuten" value=${mins} min=${5} max=${300} step=${5} onChange=${v => { a.durMin = v; touch(); }} /></label>
    </div>
    ${!quiet(a) && a.durMin == null && html`<p class="tiny faint" style="margin:-6px 0 0">Die Dauer läuft mit, bis du speicherst. Passt sie nicht, stell sie hier ein.</p>`}
    ${a.kind === 'kraft' && html`<label class="field"><span>Wie anstrengend war's? (1 = locker, 10 = am Limit)</span><${RPE} value=${a.rpe} onChange=${v => { a.rpe = v; touch(); }} /></label>`}
    ${err && html`<div class="sug low">${I.alert}<span>${err}</span></div>`}
    <button class="btn primary block" disabled=${!!err} onClick=${finishSession}>Speichern</button>
    <div class="row between wrap">
      <button class="btn ghost" onClick=${onClose}>Weiter ${a.editing ? 'bearbeiten' : a.log ? 'eintragen' : 'trainieren'}</button>
      ${a.editing ? html`<button class="btn ghost" onClick=${discardActive}>Änderungen verwerfen</button>` : html`<${Confirm} label="Verwerfen" yes="Einheit verwerfen" onYes=${discardActive} />`}
    </div>
  </${Sheet}>`;
}
function SummarySheet({ sh, onClose }) {
  const s = S.sessions[sh.id]; if (!s) return null;
  const min = sessMinutes(s), cmp = compareSession(s);
  const up = cmp.filter(x => x.kind === 'up'), first = cmp.filter(x => x.kind === 'neu'), same = cmp.filter(x => x.kind === 'eq' || x.kind === 'down');
  const prs = s.kind === 'kraft' ? (s.ex || []).filter(e => (e.sets || []).some(x => x.pr)).length : 0;
  const hasPrev = s.kind === 'kraft' ? cmp.some(x => x.kind !== 'neu') : sortedSessions().some(o => o.id !== s.id && o.kind === s.kind && o.date + o.start < s.date + s.start);
  const tiles = s.kind === 'kraft' ? [['Dauer', min ? min + ' min' : '–'], ['Sätze', String(sessSets(s))], ['Rekorde', String(prs), prs > 0]]
    : s.kind === 'lauf' ? [['Dauer', fmtDur(s.run.sec)], ['Strecke', fmt1(s.run.km) + ' km'], [actSpeed(s.run.act || 'Laufen') ? 'Tempo' : 'Pace', cardioRate(s.run).main + ' ' + cardioRate(s.run).unit]]
    : [['Dauer', min ? min + ' min' : '–'], ['Runden', String(s.box.rounds || 0)], ['Art', s.box.art || '–']];
  return html`<${Sheet} onClose=${onClose} label="Gespeichert">
    <div class=${'row t-' + s.color}><span class="disc lg"></span><div class="grow"><div class="eyebrow">${sh.edited ? 'Aktualisiert' : 'Gespeichert'} · ${dateShort(s.date)}</div><div class="h1" style="font-size:40px">${s.name}</div></div></div>
    <div class="grid3">${tiles.map(([l, v, g]) => html`<div class="tile"><span class="eyebrow">${l}</span><b class=${g ? 'good' : ''} style="font-size:21px">${v}</b></div>`)}</div>
    ${sh.plan && html`<${PlanDiffCard} sh=${sh} />`}
    <div class="card flat stack" style="gap:8px"><div class="eyebrow">Im Vergleich zum letzten Mal</div>
      ${up.length ? up.map(x => html`<div class="row between small" style="gap:10px;align-items:baseline"><span style="min-width:0">${x.name}${x.pr ? html` <span class="pr">Rekord</span>` : null}</span><span class="good" style="text-align:right;white-space:nowrap">▲ ${x.text}</span></div>`)
        : html`<p class="small" style="margin:0">${hasPrev ? 'Diesmal kein Plus, das ist normal. Dranbleiben zahlt sich aus.' : 'Deine erste Einheit dieser Art. Ab dem nächsten Mal siehst du hier, was besser geworden ist.'}</p>`}
      ${up.length && same.length ? html`<div class="tiny faint">Gleich oder etwas weniger: ${same.map(x => x.name).join(', ')}</div>` : null}
      ${hasPrev && first.length ? html`<div class="tiny faint">Zum ersten Mal: ${first.map(x => x.name).join(', ')}</div>` : null}
    </div>
    ${sh.nextUp && sh.nextUp.length ? html`<div class="card flat stack" style="gap:6px"><div class="eyebrow">Nächstes Mal mehr Gewicht</div>
      ${sh.nextUp.map(x => html`<div class="row between small"><span>${x.name}</span><span class="data good">${x.bw ? (x.from > 0 ? '+' + fmtKg(x.from) : 'KG') : fmtKg(x.from)} → ${x.bw ? '+' : ''}${fmtKg(x.to)} kg</span></div>`)}</div>` : null}
    <button class="btn primary block" onClick=${onClose}>Fertig</button>
  </${Sheet}>`;
}
/* Änderungen von heute für nächstes Mal in die Einheit übernehmen */
function PlanDiffCard({ sh }) {
  const p = sh.plan, [on, setOn] = useState(() => p.items.map(x => x.on));
  if (sh.planDone) return html`<div class="card flat row" style="gap:10px"><span class="okdot">${I.check}</span><span class="small">${sh.planDone === 'saved' ? 'Gespeichert. ' + p.name + ' startet nächstes Mal so wie heute.' : 'Nur für heute. ' + p.name + ' bleibt wie geplant.'}</span></div>`;
  const any = on.some(Boolean);
  return html`<div class=${'card stack plan-diff t-' + ((tpl(p.tpl) || {}).color || 'push')} style="gap:10px">
    <div><div class="h3">Für nächstes Mal übernehmen?</div><p class="small muted" style="margin:4px 0 0">Du hast ${p.name} heute verändert. Was soll beim nächsten Mal wieder so sein?</p></div>
    <div class="stack" style="gap:0">${p.items.map((x, i) => html`<button class="pd-row" role="checkbox" aria-checked=${on[i] ? 'true' : 'false'} onClick=${() => setOn(on.map((v, j) => (j === i ? !v : v)))}>
        <span class=${'pd-box' + (on[i] ? ' on' : '')} aria-hidden="true">${on[i] ? I.check : null}</span>
        <span class="grow" style="text-align:left;min-width:0"><b style="font-weight:600">${x.text}</b><span class="tiny faint" style="display:block">${x.sub}</span></span></button>`)}</div>
    <div class="row" style="gap:8px"><button class="btn c grow" disabled=${!any} onClick=${() => { applyPlanDiff(p, on); sh.planDone = 'saved'; commit(); }}>Übernehmen</button>
      <button class="btn grow" onClick=${() => { sh.planDone = 'today'; commit(); }}>Nur heute</button></div>
  </div>`;
}
function PlateSheet({ sh, onClose }) {
  const bar = Number(S.settings.prefs.bar) || 20;
  const [w, setW] = useState(sh.w || bar);
  const r = plateCalc(w || 0, bar);
  const side = r.side || [];
  return html`<${Sheet} onClose=${onClose} label="Scheibenrechner">
    <h2 class="h2">Scheibenrechner</h2>
    <div class="grid2">
      <label class="field"><span>Gesamtgewicht (kg)</span><${NumInput} id="plate-w" value=${w} onChange=${v => setW(v || 0)} /></label>
      <label class="field"><span>Stange (kg)</span><${Stepper} label="Stange" value=${bar} min=${5} max=${25} step=${2.5} fmt=${fmtKg} onChange=${v => { S.settings.prefs.bar = v; saveSettings(); }} /></label>
    </div>
    <div class="plates" aria-label="Scheiben pro Seite">
      <span class="bar"></span><span class="collar"></span>
      ${side.map(p => { const [bg, fg, h] = PLATE_STYLE[p]; return html`<span class="plate" style=${`background:${bg};color:${fg};height:${h}%;width:${p >= 10 ? 18 + p / 2.5 : 14}px;box-shadow:inset 0 0 0 1px rgba(0,0,0,.18)`}>${fmtKg(p)}</span>`; })}
      <span class="collar"></span>
    </div>
    <p class="small" style="margin:0;text-align:center">${r.under ? 'Weniger als die Stange.' : side.length ? html`Pro Seite: <b class="data">${side.map(fmtKg).join(' + ')}</b>` : 'Nur die Stange.'}
      ${!r.ok && !r.under ? html`<br/><span class="faint">Nicht exakt steckbar, es fehlen ${fmtKg(r.rest * 2)} kg.</span>` : null}</p>
    <button class="btn primary block" onClick=${onClose}>Schließen</button>
  </${Sheet}>`;
}
function DurInput({ id, value, onChange, placeholder = '3:00' }) {
  const [draft, setDraft] = useState(null);
  const shown = draft !== null ? draft : value ? fmtDur(value) : '';
  return html`<input id=${id} class="inp num" inputmode="decimal" autocomplete="off" placeholder=${placeholder} value=${shown}
    onFocus=${() => setDraft(shown)} onInput=${e => { setDraft(e.target.value); onChange(parseDur(e.target.value)); }} onBlur=${() => setDraft(null)} />`;
}

/* Woraus sich die empfohlene Pause zusammensetzt, in Worten */
function restExplain(e, a) {
  if (exGroup(e) === 'Rumpf') return 'Bauchübung: ' + fmtDur(60);
  const parts = [(exTyp(e) === 'grund' ? 'Grundübung' : 'Isolation') + ' mit ' + e.lo + '–' + e.hi + ' ' + RU(e) + ': ' + fmtDur(stdRest(e))];
  const st = pref('restStyle') || 'normal';
  if (st !== 'normal') parts.push('Pausen-Stil ' + REST_STYLES[st][0].toLowerCase() + ': ' + fmtDur(styledRest(stdRest(e))));
  if (a && pref('restMuscle') !== false && muscleBefore(a, e)) parts.push('+0:30, weil ' + gLabel(exGroup(e)) + ' heute schon dran war');
  return parts.join(', ');
}


