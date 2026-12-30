/* ---------- icons ---------- */
const I = {
  today: html`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3.5" y="5" width="17" height="15.5" rx="3"/><path d="M8 3v4M16 3v4M3.5 10h17"/><circle cx="12" cy="15" r="2" fill="currentColor"/></svg>`,
  hist: html`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4.5" cy="6" r="1.4" fill="currentColor"/><circle cx="4.5" cy="12" r="1.4" fill="currentColor"/><circle cx="4.5" cy="18" r="1.4" fill="currentColor"/></svg>`,
  stats: html`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3.5 19.5h17"/><path d="M5 15l4.5-5 3.5 3 6-7"/><path d="M15 6h4v4"/></svg>`,
  plan: html`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2.2"/><circle cx="9" cy="17" r="2.2"/></svg>`,
  check: html`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>`,
  up: html`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5M6 11l6-6 6 6"/></svg>`,
  eq: html`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M6 9h12M6 15h12"/></svg>`,
  alert: html`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M12 7v6M12 17h.01"/><circle cx="12" cy="12" r="9"/></svg>`,
  down: html`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>`,
  x: html`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg>`,
  plus: html`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>`,
  grip: html`<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><circle cx="9" cy="6" r="1.6"/><circle cx="15" cy="6" r="1.6"/><circle cx="9" cy="12" r="1.6"/><circle cx="15" cy="12" r="1.6"/><circle cx="9" cy="18" r="1.6"/><circle cx="15" cy="18" r="1.6"/></svg>`,
  pin: html`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21s-6.5-5.8-6.5-11a6.5 6.5 0 0113 0c0 5.2-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.3"/></svg>`,
  arrowU: html`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 15l6-6 6 6"/></svg>`,
  mark: html`<svg viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="15" fill="var(--push)"/><circle cx="16" cy="16" r="9.5" fill="none" stroke="var(--surface)" stroke-opacity=".35" stroke-width="2"/><circle cx="16" cy="16" r="3.4" fill="var(--bg)"/><path d="M5 22 L12 15 L17 19 L27 8" fill="none" stroke="var(--surface)" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>`
};

/* ---------- small components ---------- */
function NumInput({ id, value, onChange, placeholder, cls = '', decimals = true, label }) {
  const [draft, setDraft] = useState(null);
  const shown = draft !== null ? draft : value == null ? '' : decimals ? fmtKg(value) : String(value);
  return html`<input id=${id} class=${'inp num ' + cls} inputmode=${decimals ? 'decimal' : 'numeric'} enterkeyhint="done" autocomplete="off"
    aria-label=${label} placeholder=${placeholder == null ? '' : String(placeholder)} value=${shown}
    onFocus=${e => { setDraft(shown); const t = e.target; setTimeout(() => { try { t.select(); } catch (x) {} }, 0); }}
    onInput=${e => { setDraft(e.target.value); onChange(parseNum(e.target.value)); }}
    onBlur=${() => setDraft(null)} />`;
}
function Stepper({ value, onChange, min = 0, max = 999, step = 1, fmt = v => v, label }) {
  return html`<div class="stepper" role="group" aria-label=${label}>
    <button aria-label="weniger" onClick=${() => onChange(Math.max(min, round2(value - step)))}>−</button>
    <span>${fmt(value)}</span>
    <button aria-label="mehr" onClick=${() => onChange(Math.min(max, round2(value + step)))}>+</button></div>`;
}
function Toggle({ on, onChange, label, hint }) {
  return html`<button class="toggle" role="switch" aria-checked=${on ? 'true' : 'false'} onClick=${() => onChange(!on)}>
    <span class="stack" style="gap:2px;text-align:left"><b class="h3" style="font-weight:600">${label}</b>${hint && html`<span class="tiny faint">${hint}</span>`}</span>
    <span class=${'sw' + (on ? ' on' : '')}></span></button>`;
}
function Confirm({ label, yes, onYes, danger = true }) {
  const [ask, setAsk] = useState(false);
  if (!ask) return html`<button class=${'btn sm ' + (danger ? 'danger' : 'ghost')} onClick=${() => setAsk(true)}>${label}</button>`;
  return html`<span class="row wrap" style="gap:8px"><span class="small muted">Sicher?</span>
    <button class="btn sm danger" onClick=${() => { setAsk(false); onYes(); }}>${yes}</button>
    <button class="btn sm ghost" onClick=${() => setAsk(false)}>Abbrechen</button></span>`;
}
function Sheet({ children, onClose, label }) {
  useEffect(() => { const k = e => { if (e.key === 'Escape') onClose(); }; window.addEventListener('keydown', k); return () => window.removeEventListener('keydown', k); }, []);
  return html`<div class="backdrop" onClick=${e => { if (e.target === e.currentTarget) onClose(); }}>
    <div class="sheet" role="dialog" aria-modal="true" aria-label=${label}><div class="grab"></div>${children}</div></div>`;
}
const RPE = ({ value, onChange }) => html`<div class="chips" role="group" aria-label="Anstrengung">
  ${[5, 6, 7, 8, 9, 10].map(n => html`<button class=${'chip' + (value === n ? ' on' : '')} onClick=${() => onChange(value === n ? null : n)}>${n}</button>`)}</div>`;

/* ---------- app shell ---------- */
function App() {
  const [, setV] = useState(0);
  useEffect(() => { _bump = v => setV(v); boot(); return () => { _bump = null; }; }, []);
  if (!S.loaded) return html`<div class="splash" aria-label="Formkurve lädt">${I.mark}</div>`;
  if (!S.settings) return html`<div><${Onboarding} />${S.sheet && html`<${SheetHost} />`}${S.toast && html`<div class="toast" role="status">${S.toast.msg}</div>`}</div>`;
  const a = S.active;
  return html`<div class="app">
    <header class="top">
      <div class="mark">${I.mark}<span>Formkurve</span></div>
      ${!S.standalone && html`<button class="btn sm" onClick=${installApp}>App installieren</button>`}
    </header>
    <main key=${S.tab} class="view">
      ${S.tab === 'heute' && html`<${Today} />`}
      ${S.tab === 'verlauf' && html`<${HistoryView} />`}
      ${S.tab === 'statistik' && html`<${Stats} />`}
      ${S.tab === 'plan' && html`<${Plan} />`}
    </main>
    ${a && !S.showWorkout && html`<div class=${'resume t-' + a.color}><button onClick=${() => { S.showWorkout = true; commit(); }}>
      <span class="disc sm" style="background:radial-gradient(circle,var(--c) 0 22%,var(--on-c) 23%)"></span>
      <span class="grow" style="text-align:left">${a.editing ? 'Bearbeiten: ' + a.name : a.log ? 'Nachtragen: ' + a.name : a.name + ' läuft'}</span>
      <span class="data">${quiet(a) ? '' : fmtDur((Date.now() - a.start) / 1000)}</span>${I.arrowU}</button></div>`}
    <nav class="tabs" aria-label="Bereiche"><div class="tabs-in">
      ${[['heute', 'Heute', I.today], ['verlauf', 'Verlauf', I.hist], ['statistik', 'Statistik', I.stats], ['plan', 'Plan', I.plan]].map(([k, l, ic]) =>
        html`<button class=${'tab' + (S.tab === k ? ' on' : '')} aria-current=${S.tab === k ? 'page' : null} onClick=${() => { S.tab = k; lsSet('formkurve.tab', k); commit(); window.scrollTo(0, 0); }}>${ic}<span>${l}</span></button>`)}
    </div></nav>
    ${a && S.showWorkout && html`<${Workout} />`}
    ${S.rest && a && S.showWorkout && a.kind === 'kraft' && html`<${RestDock} />`}
    ${S.sheet && html`<${SheetHost} />`}
    ${S.toast && html`<div class=${'toast ' + S.toast.kind} role="status" key=${S.toast.id}>${S.toast.kind === 'pr' ? '★ ' : ''}${S.toast.msg}</div>`}
  </div>`;
}
function SheetHost() {
  const sh = S.sheet, close = () => { S.sheet = null; commit(); };
  if (sh.type === 'finish') return html`<${FinishSheet} onClose=${close} />`;
  if (sh.type === 'summary') return html`<${SummarySheet} sh=${sh} onClose=${close} />`;
  if (sh.type === 'plates') return html`<${PlateSheet} sh=${sh} onClose=${close} />`;
  if (sh.type === 'addEx') return html`<${LibrarySheet} title="Übung hinzufügen" have=${S.active ? S.active.ex.map(e => e.id) : []} onHave=${id => showExercise(id)} onPick=${c => addExercise(c)} onClose=${close} />`;
  if (sh.type === 'libTpl') {
    const t = tpl(sh.id), back = open => { S.sheet = { type: 'tpl', id: sh.id, open }; commit(); };
    return html`<${LibrarySheet} title=${'Übung für ' + (t ? t.name : 'Einheit')} have=${t ? t.exercises.map(e => e.id) : []} onHave=${id => back(id)}
      onPick=${c => { if (t) { t.exercises.push(c); saveSettings(); } back(c.id); }} onClose=${() => back(null)} />`;
  }
  if (sh.type === 'tpl') return html`<${TplSheet} id=${sh.id} openId=${sh.open} onClose=${close} />`;
  if (sh.type === 'dev') return html`<${DeviceSheet} id=${sh.id} onClose=${sh.back ? () => { S.sheet = { type: 'tpl', id: sh.id }; commit(); } : close} />`;
  if (sh.type === 'install') return html`<${InstallSheet} onClose=${close} />`;
  if (sh.type === 'logPick') return html`<${LogPickSheet} sh=${sh} onClose=${close} />`;
  if (sh.type === 'video') return html`<${VideoSheet} sh=${sh} onClose=${close} />`;
  if (sh.type === 'order') return html`<${OrderSheet} onClose=${close} />`;
  if (sh.type === 'day') return html`<${DaySheet} sh=${sh} onClose=${close} />`;
  if (sh.type === 'ready') return html`<${ReadySheet} onClose=${close} />`;
  if (sh.type === 'text') return html`<${Sheet} onClose=${close} label=${sh.title}>
    <h2 class="h2">${sh.title}</h2><p class="small muted" style="margin:0">Tippe ins Feld, markiere alles und kopiere den Text.</p>
    <textarea id="text-export" class="inp" style="min-height:260px;font:12px/1.5 var(--font-data)" readonly value=${sh.text}
      onFocus=${e => e.target.select()}></textarea>
    <button class="btn primary block" onClick=${close}>Fertig</button></${Sheet}>`;
  return null;
}

/* ---------- today ---------- */
function Today() {
  const today = new Date(), tk = dkey(today);
  const [sel, setSel] = useState(wIdx(today));
  const mon = mondayOf(today), selDate = addDays(mon, sel), selKey = dkey(selDate);
  const list = sortedSessions();
  const weekKeys = Array.from({ length: 7 }, (_, i) => dkey(addDays(mon, i)));
  const doneBy = {}; list.forEach(s => { if (s.date >= weekKeys[0] && s.date <= weekKeys[6]) (doneBy[s.date] = doneBy[s.date] || []).push(s); });
  const planSel = planFor(selKey), plannedAll = planSel.map(x => x.t);
  const doneSel = doneBy[selKey] || [];
  const planned = planSel.filter(x => !doneSel.some(s => s.tpl === x.t.id));
  const plannedWeek = weekKeys.reduce((n, k) => n + planFor(k).length, 0);
  const sideLeft = Cap() ? sideDaysLeft() : null;
  const doneWeek = weekKeys.reduce((n, k) => n + (doneBy[k] || []).length, 0);
  const ready = [];
  S.settings.templates.filter(t => t.kind === 'kraft').forEach(t => t.exercises.forEach(c => {
    const l = lastEntry(c.id); if (!l) return; const sg = suggest(c, l.sets);
    if (sg.mode === 'up') ready.push({ t, c, sg });
  }));
  const isToday = selKey === tk, isPast = selKey < tk;
  const last = list[0];
  return html`<div class="stack" style="gap:0">
    <div class="eyebrow" style="margin:4px 0 10px">${dateLong(today)} · KW ${isoWeek(today)}</div>
    ${S.updateReady && html`<div class="banner" style="margin-bottom:12px"><span>Neue Version von Formkurve ist da.</span><button class="btn sm primary" onClick=${() => { flushSaves(); location.reload(); }}>Neu laden</button></div>`}
    ${sideLeft != null && sideLeft <= 1 && html`<div class="banner warn" style="margin-bottom:12px"><span><b>Formkurve läuft ${sideLeft <= 0 ? 'heute' : 'morgen'} ab.</b> Öffne SideStore und tippe auf „Refresh All“.</span><button class="btn sm primary" onClick=${sideRefreshed}>Erledigt</button></div>`}
    ${!Cap() && backupDue() && html`<div class="banner" style="margin-bottom:12px"><span>Zeit für ein Backup: Deine Daten liegen nur auf diesem Gerät.</span><button class="btn sm primary" onClick=${exportJSON}>Sichern</button></div>`}
    <div class="week" role="tablist" aria-label="Diese Woche">
      ${weekKeys.map((k, i) => {
        const d = addDays(mon, i), done = doneBy[k] || [], plan = planFor(k).map(x => x.t);
        return html`<button role="tab" aria-selected=${i === sel} class=${'day' + (k === tk ? ' today' : '') + (i === sel ? ' sel' : '')} onClick=${() => setSel(i)}>
          <small>${DAY_S[i]}</small><b>${d.getDate()}</b>
          <span class="dots">${done.length ? done.map(s => html`<i class=${'dot t-' + s.color}></i>`) : plan.map(t => html`<i class=${'dot plan t-' + t.color}></i>`)}</span></button>`;
      })}
    </div>

    <section class="sec" aria-label="Plan für den Tag">
      <div class="eyebrow"><span>${isToday ? 'Heute' : DAY_L[sel]}${!isToday ? ' · ' + pad2(selDate.getDate()) + '.' + pad2(selDate.getMonth() + 1) + '.' : ''}</span>
        ${doneSel.length ? html`<span class="done-badge">${I.check} erledigt</span>` : null}</div>
      ${doneSel.map(s => html`<button class=${'card tint t-' + s.color} style="text-align:left" onClick=${() => { S.tab = 'verlauf'; S.openId = s.id; commit(); }}>
        <div class="plan-row"><span class="disc lg"></span><div class="grow">
          <div class="h2">${s.name}</div>
          <div class="meta"><span><b>${sessMetric(s).main}</b></span><span>${sessMetric(s).sub}</span>${sessMinutes(s) ? html`<span><b>${sessMinutes(s)}</b> min</span>` : null}</div>
        </div></div></button>`)}
      ${planned.length ? planned.map(({ t, time }) => html`<div class=${'card plan-hero t-' + t.color}>
          <div class="plan-row"><span class="disc lg"></span><div class="grow">${time && html`<div class="hero-time">${isToday ? 'Heute' : DAY_L[sel]} um <b>${time}</b> Uhr</div>`}<h1 class="h1">${t.name}</h1><div class="small muted" style="margin-top:6px">${t.focus}</div></div></div>
          <div class="meta"><${PlanMeta} t=${t} /></div>
          ${isPast ? html`<button class="btn c block" onClick=${() => startSession(t.id, selKey, 'log')}>${t.name} nachtragen</button>`
            : isToday ? html`<div class="row" style="gap:8px"><button class="btn c grow" onClick=${() => startSession(t.id, tk)}>${t.name} starten</button><button class="btn" onClick=${() => startSession(t.id, tk, 'log')}>Nachtragen</button></div>`
            : html`<button class="btn c block" onClick=${() => startSession(t.id, tk)}>Jetzt starten</button>`}
        </div>`) : !doneSel.length && html`<div class="card"><div class="h2">Ruhetag</div><p class="small muted" style="margin:6px 0 0">Regeneration ist Teil vom Plan. Lust auf mehr? Starte unten eine Einheit.</p></div>`}
      <div class="chips" aria-label="Andere Einheit starten">
        ${S.settings.templates.filter(t => !plannedAll.includes(t)).map(t => html`<button class=${'chip t-' + t.color} onClick=${() => (isPast ? startSession(t.id, selKey, 'log') : startSession(t.id, tk))}><span class="disc sm"></span>${t.name}</button>`)}
        ${!isPast && html`<button class="chip" onClick=${() => { S.sheet = { type: 'ready' }; commit(); }}>${I.plus} Fertige Einheiten</button>`}
        <button class="chip" onClick=${() => { S.sheet = { type: 'logPick', date: isPast || isToday ? selKey : tk }; commit(); }}>${I.plus} Einheit nachtragen</button>
      </div>
    </section>

    <section class="sec" aria-label="Woche">
      <div class="eyebrow"><span>Diese Woche</span><span class="data" style="letter-spacing:0">${doneWeek} / ${plannedWeek}</span></div>
      <div class="card stack" style="gap:12px">
        <div class="segbar" aria-hidden="true">${(() => { const cells = []; weekKeys.forEach((k, i) => { const d = doneBy[k] || [], p = planFor(k); const n = Math.max(d.length, p.length); for (let j = 0; j < n; j++) { const s = d[j]; cells.push(html`<i class=${s ? 'on t-' + s.color : ''}></i>`); } }); return cells; })()}</div>
        <div class="small" style="margin:0">${plannedWeek && doneWeek >= plannedWeek ? html`<b class="good">Wochenziel geschafft.</b> Stark!` : plannedWeek ? html`Noch <b>${plannedWeek - doneWeek}</b> ${plannedWeek - doneWeek === 1 ? 'Training' : 'Trainings'} diese Woche geplant.` : html`<b>${doneWeek}</b> ${doneWeek === 1 ? 'Training' : 'Trainings'} diese Woche.`}</div>
      </div>
    </section>

    ${ready.length ? html`<section class="sec" aria-label="Nächstes Mal mehr Gewicht">
      <div class="eyebrow"><span>Nächstes Mal mehr Gewicht</span></div>
      <div class="card"><div class="list">${ready.map(({ t, c, sg }) => html`<div class=${'li t-' + t.color}>
          <span class="disc sm"></span><span class="grow"><b class="h3" style="font-weight:600">${c.name}</b><div class="tiny faint">${t.name}</div></span>
          <span class="r good">${c.bw ? (sg.prevW > 0 ? '+' + fmtKg(sg.prevW) : 'KG') : fmtKg(sg.prevW)} → ${c.bw ? '+' : ''}${fmtKg(sg.w)} kg</span></div>`)}</div></div>
    </section>` : null}

    ${last && html`<section class="sec" aria-label="Letzte Einheit">
      <div class="eyebrow"><span>Zuletzt</span><button class="link" onClick=${() => { S.tab = 'verlauf'; commit(); }}>Verlauf</button></div>
      <button class=${'card li t-' + last.color} style="padding:14px 16px" onClick=${() => { S.tab = 'verlauf'; S.openId = last.id; commit(); }}>
        <span class="disc"></span><span class="grow"><b class="h3">${last.name}</b><div class="tiny faint">${dateShort(last.date)}${sessMinutes(last) ? ' · ' + sessMinutes(last) + ' min' : ''}</div></span>
        <span class=${'r hl' + (sessHighlight(last).good ? ' good' : '')}>${sessHighlight(last).main}</span></button>
    </section>`}
  </div>`;
}
function PlanMeta({ t }) {
  if (t.kind === 'kraft') { const sets = t.exercises.reduce((n, e) => n + (e.sets || 0), 0); const sec = t.exercises.reduce((n, e) => n + (e.sets || 0) * ((e.rest || 90) + 45), 0); return html`<span><b>${t.exercises.length}</b> Übungen</span><span><b>${sets}</b> Sätze</span><span>ca. <b>${Math.round(sec / 60)}</b> min</span>`; }
  if (t.kind === 'boxen') return html`<span><b>${t.box.rounds} × ${fmtDur(t.box.round)}</b> Runden</span><span><b>${fmtDur(t.box.rest)}</b> Pause</span><span>${t.box.art}</span>`;
  if (t.kind === 'lauf') { const l = sortedSessions().find(s => s.kind === 'lauf' && s.tpl === t.id), r = l && cardioRate(l.run); return html`<span>${t.run.act || 'Laufen'}</span><span>Ziel <b>${fmt1(t.run.km)} km</b></span><span>${t.run.art}</span>${r ? html`<span>zuletzt <b>${r.main}</b> ${r.unit}</span>` : null}`; }
  return null;
}

/* ---------- Liste zum Umsortieren: Griff halten und ziehen (Finger oder Maus); am Griff gehen auch die Pfeiltasten ---------- */
function ReorderList({ items, keyOf, onMove, render }) {
  const [d, setD] = useState(null);
  const refs = useRef([]);
  const start = (i, ev) => {
    if (ev.button > 0) return;
    ev.preventDefault();
    const rects = items.map((_, k) => (refs.current[k] ? refs.current[k].getBoundingClientRect() : { top: 0, bottom: 0, height: 0 }));
    const gap = rects.length > 1 ? Math.max(0, rects[1].top - rects[0].bottom) : 0;
    try { ev.currentTarget.setPointerCapture(ev.pointerId); } catch (e) {}
    setD({ i, y0: ev.clientY, dy: 0, rects, gap, over: i });
  };
  const move = ev => {
    if (!d) return;
    const dy = ev.clientY - d.y0, r = d.rects[d.i], c = r.top + r.height / 2 + dy;
    let over = 0; d.rects.forEach((q, k) => { if (k !== d.i && c > q.top + q.height / 2) over++; });
    setD({ ...d, dy, over });
  };
  const end = () => { if (d && d.over !== d.i) onMove(d.i, d.over); setD(null); };
  const shift = k => { if (!d || k === d.i) return 0; const h = d.rects[d.i].height + d.gap; if (d.i < k && k <= d.over) return -h; if (d.over <= k && k < d.i) return h; return 0; };
  const key = (k, ev) => {
    if (ev.key === 'ArrowUp' && k > 0) { ev.preventDefault(); onMove(k, k - 1); }
    if (ev.key === 'ArrowDown' && k < items.length - 1) { ev.preventDefault(); onMove(k, k + 1); }
  };
  return html`<div class=${'rl' + (d ? ' dragging' : '')}>${items.map((it, k) => {
    const handle = html`<button class="grip" aria-label="Zum Verschieben ziehen, oder Pfeiltasten auf und ab" onPointerDown=${ev => start(k, ev)} onPointerMove=${move} onPointerUp=${end} onPointerCancel=${() => setD(null)} onKeyDown=${ev => key(k, ev)}>${I.grip}</button>`;
    const drag = d && d.i === k;
    return html`<div key=${keyOf(it)} ref=${el => { refs.current[k] = el; }} class=${'rl-item' + (drag ? ' drag' : '')} style=${d ? 'transform:translateY(' + (drag ? d.dy : shift(k)) + 'px)' : ''}>${render(it, k, handle)}</div>`;
  })}</div>`;
}
function moveIn(arr, from, to) { const [x] = arr.splice(from, 1); arr.splice(to, 0, x); }
/* „Beste Reihenfolge“: zeigt, ob die Reihenfolge besser geht, sortiert auf Knopfdruck, mit Rückgängig.
   list wird direkt umsortiert (gleiche Objekte, nur andere Reihenfolge), danach save(). fixed: Übungen, die bleiben, wo sie sind. */
function BestOrder({ list, save, fixed, color }) {
  const [undo, setUndo] = useState(null);
  if (!list || list.length < 2) return null;
  const adv = orderAdvice(list, fixed);
  const put = arr => { list.splice(0, list.length, ...arr); save(); };
  if (undo && adv.ok) return html`<div class=${'bo t-' + (color || 'push')} role="status">
    <span class="okdot">${I.check}</span>
    <span class="grow"><b class="small">Beste Reihenfolge eingestellt</b><span class="tiny muted bo-why">${ORDER_WHY}</span></span>
    <button class="btn sm ghost" onClick=${() => { put(undo); setUndo(null); }}>Rückgängig</button></div>`;
  if (adv.ok) return html`<p class="tiny faint bo-ok"><span class="good" aria-hidden="true">✓</span> Beste Reihenfolge</p>`;
  return html`<div class=${'bo t-' + (color || 'push')}>
    <span class="grow"><b class="small">Bessere Reihenfolge möglich</b><span class="tiny muted bo-why">${adv.why}</span></span>
    <button class="btn sm c" onClick=${() => { setUndo(list.slice()); put(adv.best); }}>Beste Reihenfolge</button></div>`;
}
function OrderSheet({ onClose }) {
  const a = S.active, t = tpl(a && a.tpl);
  const [, force] = useState(0);
  if (!a || a.kind !== 'kraft') return null;
  const planIds = t && t.exercises ? t.exercises.map(x => x.id) : [];
  const sess = a.ex.map(planIdOf).filter(id => planIds.includes(id));
  const differs = sess.join() !== planIds.filter(id => sess.includes(id)).join();
  const savePlan = () => {
    const pos = id => { const i = a.ex.findIndex(e => planIdOf(e) === id); return i < 0 ? 1000 + planIds.indexOf(id) : i; };
    t.exercises.sort((x, y) => pos(x.id) - pos(y.id)); saveSettings(); onClose(); toast('Neue Reihenfolge im Plan gespeichert');
  };
  return html`<${Sheet} onClose=${onClose} label="Reihenfolge">
    <h2 class="h2">Reihenfolge</h2>
    <p class="small muted" style="margin:0">Halte den Griff <span class="inl">${I.grip}</span> und zieh die Übung an ihren neuen Platz.</p>
    <${BestOrder} list=${a.ex} color=${a.color} fixed=${e => e.sets.some(s => s.done)} save=${() => { touch(); force(n => n + 1); }} />
    <${ReorderList} items=${a.ex} keyOf=${e => e.id} onMove=${(f, to) => { moveIn(a.ex, f, to); touch(); force(n => n + 1); }}
      render=${(e, k, h) => { const dn = e.sets.filter(s => s.done).length; return html`<div class="order-row">${h}<span class="grow"><b>${e.name}</b><div class="tiny faint">${dn ? dn + ' von ' + e.sets.length + ' Sätzen erledigt' : e.sets.length + ' Sätze'}</div></span>${dn === e.sets.length ? html`<span class="okdot">${I.check}</span>` : null}</div>`; }} />
    ${differs && t ? html`<div class="stack" style="gap:8px"><button class="btn primary block" onClick=${savePlan}>Auch im Plan speichern</button><button class="btn block" onClick=${onClose}>Nur für heute</button></div>`
      : html`<button class="btn primary block" onClick=${onClose}>Fertig</button>`}
  </${Sheet}>`;
}


