/* ---------- statistics ---------- */
/* kleines ⓘ: ein Satz Erklärung zum Aufklappen */
function Info({ text }) { return html`<details class="info"><summary aria-label="Erklärung">i</summary><p>${text}</p></details>`; }
const TREND = { up: ['▲', 'besser', 'up'], eq: ['●', 'gleich', 'eq'], down: ['▼', 'weniger', 'down'], neu: ['○', 'neu', 'eq'] };
/* Wochentag in Worten relativ zu heute */
function whenWord(k, time) {
  const d = Math.round((parseDkey(k) - parseDkey(dkey(new Date()))) / 86400000);
  const day = d === 0 ? 'heute' : d === 1 ? 'morgen' : d < 7 ? 'am ' + DAY_L[wIdx(parseDkey(k))] : 'am ' + dateShort(k).slice(4);
  return day + (time ? ' um ' + time : '');
}
function Stats() {
  const [range, setRange] = useState(() => { const r = Number(lsGet('formkurve.range')); return STAT_RANGES.some(x => x[0] === r) ? r : 13; });
  const [openEx, setOpenEx] = useState(null);
  const src = S.demo || S.sessions, R = STAT_RANGES.find(x => x[0] === range);
  const st = computeStats(src, range), fromKey = dkey(st.from), today = dkey(new Date());
  const setR = r => { setRange(r); lsSet('formkurve.range', String(r)); };
  // Formkurve
  const idx = strengthIndex(src), fc = forecastFrom(idx), lastI = idx[idx.length - 1];
  const first = idx[0], kraftN = sortedSessions(src).filter(x => x.kind === 'kraft').length;
  const fcEnd = fc.ok ? fc.at(FC_WEEKS) : null, pctTxt = x => (Math.abs(x) >= 3 ? fmtInt(Math.abs(x)) : fmt1(Math.abs(x)));
  const gain = v => pctTxt(v / fc.y0 * 100 - 100), gainI = v => fmtInt(Math.abs(v / fc.y0 * 100 - 100));
  const dLong = k => parseDkey(k).getDate() + '. ' + MON_L[parseDkey(k).getMonth()];
  const delta = lastI ? lastI.y - 100 : 0, early = kraftN < 2 || Math.abs(delta) < 0.5;
  // Woche
  const mon = mondayOf(new Date()), wkKeys = Array.from({ length: 7 }, (_, i) => dkey(addDays(mon, i)));
  const doneWk = sortedSessions(src).filter(x => x.date >= wkKeys[0] && x.date <= wkKeys[6]).slice().reverse();
  const plannedWk = wkKeys.reduce((n, k) => n + planFor(k).length, 0), left = Math.max(0, plannedWk - doneWk.length);
  const nx = !S.demo ? nextPlanned() : null, streak = weekStreak(src);
  // Übungen nach Einheit gruppiert, mit Ziel in 8 Wochen
  const prog = exerciseProgress(src), shown = prog.filter(x => x.last.date >= fromKey), seen = new Set(), groups = [];
  S.settings.templates.filter(t => t.kind === 'kraft').forEach(t => {
    const items = t.exercises.map(c => shown.find(x => x.id === c.id)).filter(x => x && !seen.has(x.id));
    items.forEach(x => seen.add(x.id)); if (items.length) groups.push({ name: t.name, color: t.color, items });
  });
  const rest = shown.filter(x => !seen.has(x.id)); if (rest.length) groups.push({ name: 'Weitere', color: 'push', items: rest });
  const runs = st.list.filter(x => x.kind === 'lauf'), fights = st.list.filter(x => x.kind === 'boxen');
  const acts = [...new Set(runs.map(x => x.run.act || 'Laufen'))];
  const keys = COLORS.filter(k => sortedSessions(src).some(x => x.color === k && x.date >= fromKey));
  return html`<div class="stack">
    <h1 class="h1" style="font-size:40px;margin-top:4px">Formkurve</h1>
    ${S.demo && html`<div class="banner"><span><b>Beispieldaten.</b> Nicht deine Werte.</span><button class="btn sm" onClick=${() => { S.demo = null; commit(); }}>Ausblenden</button></div>`}

    <section class="card fk-hero" aria-label="Deine Formkurve">
      ${lastI && !early ? html`<h2 class="fk-title">${delta >= 0 ? '+' : '−'}${pctTxt(delta)} % ${delta >= 0 ? 'stärker' : 'schwächer'}</h2>
          <p class="fk-sub">als bei deinem ersten Krafttraining am ${dLong(first.date)}. Seitdem ${kraftN} ${kraftN === 1 ? 'Krafttraining' : 'Krafttrainings'}.</p>`
        : lastI ? html`<h2 class="fk-title">Deine Kurve startet</h2><p class="fk-sub">Erstes Krafttraining am ${dLong(first.date)}. Ab jetzt zählt jedes Training: Mehr Gewicht oder mehr Wiederholungen heben die Kurve.</p>`
        : html`<h2 class="fk-title">Deine Kurve startet bald</h2><p class="fk-sub">Nach dem ersten Krafttraining siehst du hier, wie sich deine Kraft entwickelt.</p>`}
      <${FormChart} pts=${idx} fc=${fc} from=${fromKey} rug=${sortedSessions(src)} label="Gesamtkraft im Verlauf mit Prognose" key=${'fk' + range + (S.demo ? 'd' : '')} />
      ${keys.length ? html`<div class="legend" style="margin-top:2px">${keys.map(k => html`<span class=${'t-' + k}><i></i>${colorName(k)}</span>`)}</div>` : null}
      <div class="fk-note">
        <span class="fk-dash" aria-hidden="true"></span>
        <p>${fc.ok ? (fc.r > 0 ? html`Wenn du so weitermachst wie bisher, bist du am ${dLong(fc.endK)} ca. <b>${gain(fcEnd.y)} % stärker</b> als heute, wahrscheinlich zwischen ${gainI(fcEnd.lo)} und ${gainI(fcEnd.hi)} %.`
            : html`Zuletzt kein Plus. Mit regelmäßigem Training geht die Kurve wieder nach oben.`)
          : fc.readyAt ? html`Die Prognose startet am ${dLong(fc.readyAt)}. Dann gibt es genug Trainings, um deinen Trend zu berechnen.`
          : html`Die Prognose startet nach ${Math.max(1, fc.need || 1)} weiteren ${fc.need === 1 ? 'Krafttraining' : 'Krafttrainings'}.`}</p>
        <${Info} text="Die Formkurve fasst alle Übungen zusammen: Gewicht und Wiederholungen zählen gemeinsam. Die Prognose setzt deinen Fortschritt der letzten 8 Wochen fort und wird mit der Zeit flacher, weil Fortschritt langsamer wird. Schlaf, Essen und Pausen spielen mit rein, deshalb siehst du einen Bereich." />
      </div>
      <div class="seg" role="group" aria-label="Zeitraum" style="margin-top:12px">${STAT_RANGES.map(([r, l]) => html`<button class=${range === r ? 'on' : ''} aria-pressed=${range === r ? 'true' : 'false'} onClick=${() => setR(r)}>${l}</button>`)}</div>
    </section>

    <section class="card wk-card" aria-label="Diese Woche">
      <${WeekRing} done=${doneWk.map(x => x.color)} planned=${Math.max(plannedWk, doneWk.length)} />
      <div class="stack" style="gap:4px;min-width:0">
        <h2 class="h3">${plannedWk && !left ? 'Woche geschafft' : 'Diese Woche'}</h2>
        <p class="small" style="margin:0">${plannedWk ? (left ? 'Noch ' + left + (left === 1 ? ' Training' : ' Trainings') + ' bis zum Wochenziel.' : 'Alle geplanten Trainings erledigt. Stark!') : doneWk.length + (doneWk.length === 1 ? ' Training' : ' Trainings') + ' diese Woche.'}</p>
        ${nx && html`<p class="small muted" style="margin:0">Nächstes: <b class="ink">${nx.t.name}</b> ${whenWord(nx.k, nx.time)}</p>`}
        ${streak > 1 && html`<p class="tiny faint" style="margin:0">${streak} Wochen am Stück trainiert</p>`}
      </div>
    </section>

    <section class="card"><${MonthCal} onPick=${k => { S.sheet = { type: 'day', date: k }; commit(); }} /></section>

    ${groups.length ? html`<section class="card stack" style="gap:6px">
      <div class="row between"><h2 class="h3">Übungen</h2><${Info} text="Die kleine Kurve zeigt deine letzten Trainings, gestrichelt geht sie weiter bis zum Ziel in 8 Wochen. Das Ziel ist eine Schätzung aus deinem bisherigen Fortschritt." /></div>
      ${groups.map(g => html`<div class="stack" style="gap:0">
        ${groups.length > 1 && html`<div class=${'grp t-' + g.color}><span class="disc sm"></span>${g.name}</div>`}
        ${g.items.map(x => { const open = openEx === x.id, goal = exerciseGoal(x), series = x.pts.filter(p => p.date >= fromKey);
          const sub = goal.set ? html`<span class="good">Ziel in 8 Wochen: ${fmtSet(x.bw, goal.set, false, x.sec)}</span>`
            : goal.fc.ok ? html`zuletzt gleich geblieben` : x.pts.length < 2 ? html`erst einmal trainiert` : goal.fc.readyAt ? html`Ziel ab ${dateShort(goal.fc.readyAt).slice(4)}` : html`Ziel nach ${Math.max(1, goal.fc.need)} weiteren Trainings`;
          return html`<div class=${'prog t-' + g.color} key=${x.id}>
            <button class="prog-row" aria-expanded=${open ? 'true' : 'false'} onClick=${() => setOpenEx(open ? null : x.id)}>
              <span class="grow" style="min-width:0"><b>${x.name}</b><span class="tiny faint prog-sub">${sub}</span></span>
              <${Spark} pts=${x.pts} fc=${goal.fc} />
              <span class="data prog-now">${fmtSet(x.bw, x.last.set, false, x.sec)}</span>
            </button>
            ${open && html`<div class="stack" style="gap:8px;padding:2px 0 12px">
              ${series.length > 1 ? html`<${LineChart} pts=${series} color=${g.color} setLabel=${q => fmtSet(q.bw, q.set, false, q.sec)} label=${'Verlauf ' + x.name} key=${x.id + range} />`
                : html`<p class="tiny faint" style="margin:0">Für eine Kurve braucht es mindestens zwei Trainings ${R[2]}.</p>`}
              <div class="row between small"><span class="muted">Bestleistung</span><span><b class="data">${fmtSet(x.bw, x.best.set, false, x.sec)}</b> <span class="faint">am ${dateShort(x.best.date).slice(4)}</span></span></div>
            </div>`}
          </div>`; })}
      </div>`)}
    </section>` : null}

    ${acts.map(act => { const rs = runs.filter(x => (x.run.act || 'Laufen') === act), km = rs.reduce((n, x) => n + (x.run.km || 0), 0);
      const best = rs.filter(x => x.run.km >= 3).reduce((m, x) => (!m || x.run.sec / x.run.km < m.run.sec / m.run.km ? x : m), null);
      const far = rs.reduce((m, x) => Math.max(m, x.run.km || 0), 0), color = (rs[0] && rs[0].color) || 'run';
      return html`<section class=${'card stack t-' + color} style="gap:10px"><div class="row between"><h2 class="h3">${act}</h2><span class="tiny faint">${R[2]}</span></div>
        <div class="grid2">
          <div><div class="eyebrow">Strecke</div><div class="bigval">${fmt1(km)}<small> km</small></div><div class="tiny faint">${rs.length} ${rs.length === 1 ? 'Einheit' : 'Einheiten'}, längste ${fmt1(far)} km</div></div>
          <div><div class="eyebrow">Am schnellsten</div><div class="bigval">${best ? cardioRate(best.run).main : '–'}<small> ${cardioRate({ act }).unit}</small></div><div class="tiny faint">${best ? 'ab 3 km' : 'noch kein Lauf ab 3 km'}</div></div>
        </div></section>`; })}

    ${fights.length ? html`<section class=${'card stack t-' + ((fights[0] && fights[0].color) || 'box')} style="gap:10px"><div class="row between"><h2 class="h3">Kampfsport</h2><span class="tiny faint">${R[2]}</span></div>
      <div class="grid2">
        <div><div class="eyebrow">Runden</div><div class="bigval">${st.rounds}</div><div class="tiny faint">${fights.length} ${fights.length === 1 ? 'Einheit' : 'Einheiten'}</div></div>
        <div><div class="eyebrow">Rundenzeit</div><div class="bigval">${fmtInt(fights.reduce((n, x) => n + (x.box.rounds || 0) * (x.box.round || 0), 0) / 60)}<small> min</small></div></div>
      </div></section>` : null}

    ${!Object.keys(S.sessions).length && !S.demo && html`<button class="btn ghost block" onClick=${() => { S.demo = makeDemo(); commit(); }}>Beispiel mit 10 Wochen Training ansehen</button>`}
  </div>`;
}
/* Tag im Kalender: erledigt, geplant (Uhrzeit ändern, verschieben, absagen), etwas dazu planen */
function DaySheet({ sh, onClose }) {
  const k = sh.date, today = dkey(new Date()), d = parseDkey(k);
  const [moving, setMoving] = useState(null); const [adding, setAdding] = useState(false);
  const done = sortedSessions().filter(x => x.date === k);
  const open = planFor(k).filter(x => !done.some(s => s.tpl === x.t.id));
  const go = id => { onClose(); S.tab = 'verlauf'; S.openId = id; commit(); };
  return html`<${Sheet} onClose=${onClose} label=${'Tag ' + dateLong(d)}>
    <h2 class="h2">${dateLong(d)}</h2>
    ${done.length ? html`<div class="list">${done.map(s => html`<button class=${'li t-' + s.color} onClick=${() => go(s.id)}>
      <span class="disc"></span><span class="grow"><b class="h3">${s.name}</b><div class="tiny faint">erledigt${sessMinutes(s) ? ', ' + sessMinutes(s) + ' min' : ''}</div></span>
      <span class=${'r hl' + (sessHighlight(s).good ? ' good' : '')}>${sessHighlight(s).main}</span></button>`)}</div>` : null}
    ${open.map(x => html`<div class=${'card flat stack t-' + x.t.color} style="gap:10px" key=${x.t.id}>
      <div class="row" style="gap:12px"><span class="disc"></span><b class="h3 grow">${x.t.name}</b>
        <label class="row" style="gap:6px"><span class="small muted">Uhrzeit</span><input type="time" class="inp time" value=${x.time || ''} aria-label=${'Uhrzeit für ' + x.t.name}
          onChange=${e => moveTraining(k, x.t.id, k, e.target.value || null)} /></label></div>
      ${moving === x.t.id ? html`<div class="row wrap" style="gap:8px"><label class="field grow"><span>Neuer Tag</span><input type="date" class="inp" min=${today} value=${k}
            onChange=${e => { if (e.target.value && e.target.value !== k) { moveTraining(k, x.t.id, e.target.value, x.time); toast(x.t.name + ' verschoben auf ' + dateShort(e.target.value)); onClose(); } }} /></label>
          <button class="btn sm ghost" style="align-self:flex-end" onClick=${() => setMoving(null)}>Abbrechen</button></div>`
        : html`<div class="row wrap" style="gap:8px">
          ${k === today && html`<button class="btn sm c" onClick=${() => { onClose(); startSession(x.t.id, k); }}>Jetzt starten</button>`}
          ${k < today && html`<button class="btn sm c" onClick=${() => { onClose(); startSession(x.t.id, k, 'log'); }}>Nachtragen</button>`}
          ${k >= today && html`<button class="btn sm" onClick=${() => setMoving(x.t.id)}>Verschieben</button>`}
          <${Confirm} label="Absagen" yes="Ja, absagen" onYes=${() => { moveTraining(k, x.t.id, null); toast(x.t.name + ' abgesagt'); }} /></div>`}
    </div>`)}
    ${!done.length && !open.length && html`<p class="muted" style="margin:0">${k < today ? 'An diesem Tag hast du nicht trainiert.' : 'Ruhetag. Nichts geplant.'}</p>`}
    ${adding ? html`<div class="chips">${S.settings.templates.map(t => html`<button class=${'chip c t-' + t.color} onClick=${() => { addOnce(k, t.id, null); setAdding(false); }}><span class="disc sm"></span>${t.name}</button>`)}</div>`
      : k >= today ? html`<button class="btn ghost block" onClick=${() => setAdding(true)}>${I.plus} Training an diesem Tag planen</button>`
      : html`<button class="btn ghost block" onClick=${() => { S.sheet = { type: 'logPick', date: k }; commit(); }}>${I.plus} Training nachtragen</button>`}
    <p class="tiny faint" style="margin:0">Änderungen hier gelten nur für diesen Tag. Den festen Wochenplan änderst du unter Plan.</p>
    <button class="btn primary block" onClick=${onClose}>Fertig</button>
  </${Sheet}>`;
}

/* ---------- plan & settings ---------- */
const KIND_L = { kraft: 'Kraft', boxen: 'Kampfsport', lauf: 'Ausdauer' };
/* „heute, 19:40“ / „gestern“ / „am 12.11.“ */
function whenAgo(ms) { const k = dkey(new Date(ms)), d = Math.round((parseDkey(dkey(new Date())) - parseDkey(k)) / 86400000), t = new Date(ms); return d === 0 ? 'heute um ' + pad2(t.getHours()) + ':' + pad2(t.getMinutes()) : d === 1 ? 'gestern' : 'am ' + dateShort(k).slice(4); }
function Plan() {
  const st = S.settings, p = st.prefs, fileRef = useRef(null);
  const [day, setDay] = useState(null);
  const setPref = (k, v) => { p[k] = v; saveSettings(); };
  const addTpl = kind => {
    const used = st.templates.map(t => t.color), color = COLORS.find(c => !used.includes(c)) || (kind === 'boxen' ? 'box' : kind === 'lauf' ? 'run' : 'push');
    const t = { id: uid('t_'), name: kind === 'kraft' ? 'Neue Einheit' : kind === 'boxen' ? 'Kampfsport' : 'Ausdauer', kind, color, focus: '' };
    if (kind === 'kraft') t.exercises = []; if (kind === 'boxen') t.box = { ...BOX_DEF }; if (kind === 'lauf') t.run = { ...RUN_DEF };
    st.templates.push(t); saveSettings(); S.sheet = { type: 'tpl', id: t.id }; commit();
  };
  const lb = S.meta.lastBackup;
  const canVibrate = typeof navigator.vibrate === 'function' && !/iPhone|iPad|iPod/.test(navigator.userAgent);
  return html`<div class="stack">
    <h1 class="h1" style="font-size:40px;margin-top:4px">Plan</h1>
    <section class="card stack" style="gap:0"><div class="row between" style="margin-bottom:6px"><h2 class="h3">Wochenplan</h2><span class="tiny faint">Tag antippen zum Ändern</span></div>
      ${DAY_L.map((dn, i) => { const on = st.week[i].map(tpl).filter(Boolean), open = day === i, tm = id => (st.times || {})[i + '|' + id];
        return html`<div style=${'border-top:' + (i ? '1px solid var(--line-2)' : '0')}>
          <button class="dayrow" aria-expanded=${open ? 'true' : 'false'} aria-label=${dn + ': ' + (on.length ? on.map(t => t.name + (tm(t.id) ? ' um ' + tm(t.id) : '')).join(', ') : 'Ruhetag') + ', ändern'} onClick=${() => setDay(open ? null : i)}>
            <span class="d">${DAY_S[i]}</span>
            <span class="grow chips" style="gap:6px">${on.length ? on.map(t => html`<span class=${'chip c sm on t-' + t.color}>${t.name}${tm(t.id) ? html`<span class="chip-time">${tm(t.id)}</span>` : null}</span>`) : html`<span class="small faint">Ruhetag</span>`}</span>
            <span class="iconbtn" aria-hidden="true" style=${'transform:rotate(' + (open ? 180 : 0) + 'deg)'}>${I.down}</span></button>
          ${open && html`<div class="stack" style="gap:2px;padding:0 0 12px 42px">
            <div class="chips">${st.templates.map(t => { const sel = st.week[i].includes(t.id); return html`<button class=${'chip c t-' + t.color + (sel ? ' on' : '')} aria-pressed=${sel ? 'true' : 'false'}
              onClick=${() => { st.week[i] = sel ? st.week[i].filter(x => x !== t.id) : [...st.week[i], t.id]; if (sel) delete st.times[i + '|' + t.id]; saveSettings(); }}>${t.name}</button>`; })}</div>
            ${on.map(t => html`<label class=${'time-row t-' + t.color}><span class="row" style="gap:8px"><span class="disc sm"></span><span class="small">${t.name} um</span></span>
              <input type="time" class="inp time" value=${tm(t.id) || ''} aria-label=${'Uhrzeit für ' + t.name + ' am ' + dn} onChange=${e => setWeekTime(i, t.id, e.target.value || null)} /></label>`)}
            ${on.length > 0 && html`<p class="tiny faint" style="margin:4px 0 0">Ohne Uhrzeit gibt es keine Erinnerung.</p>`}
          </div>`}
        </div>`; })}
    </section>
    <section class="card stack" style="gap:2px"><h2 class="h3" style="margin-bottom:6px">Einheiten</h2>
      <div class="list">${st.templates.map(t => html`<button class=${'li t-' + t.color} onClick=${() => { S.sheet = { type: 'tpl', id: t.id }; commit(); }}>
        <span class="disc"></span><span class="grow"><b class="h3">${t.name}</b><div class="tiny faint">${t.kind === 'kraft' ? t.exercises.length + ' Übungen' : t.kind === 'boxen' ? t.box.rounds + ' Runden à ' + fmtDur(t.box.round) : (t.run.act || 'Laufen') + ', Ziel ' + fmt1(t.run.km) + ' km'}</div></span>
        <span class="r faint">Bearbeiten</span></button>`)}</div>
      <div class="row wrap" style="gap:8px;margin-top:8px"><button class="btn sm c" onClick=${() => { S.sheet = { type: 'ready' }; commit(); }}>Fertige Einheiten</button><button class="btn sm" onClick=${() => addTpl('kraft')}>+ Kraft</button><button class="btn sm" onClick=${() => addTpl('boxen')}>+ Kampfsport</button><button class="btn sm" onClick=${() => addTpl('lauf')}>+ Ausdauer</button></div>
    </section>
    <section class="card stack" style="gap:6px"><h2 class="h3">Einstellungen</h2>
      <div class="field" style="padding:6px 0"><span>Design</span><div class="seg">${[['system', 'System'], ['light', 'Hell'], ['dark', 'Dunkel']].map(([k, l]) => html`<button class=${p.theme === k ? 'on' : ''} onClick=${() => { setPref('theme', k); applyTheme(); }}>${l}</button>`)}</div></div>
      <${Toggle} on=${p.sound} label="Töne" hint=${Cap() ? 'Am Pausenende, auch im Stummmodus' : 'Am Pausenende. Im Stummmodus bleibt die Webseite oft still.'} onChange=${v => { setPref('sound', v); if (Cap()) scheduleReminders(false); if (v) { unlockAudio(); sfx('end'); } }} />
      ${p.sound && html`<div class="field" style="padding:2px 0 8px"><span>Klang</span><div class="seg" role="group" aria-label="Klang">${Object.entries(SOUNDS).map(([k, x]) => { const on = (SOUNDS[p.soundSet] ? p.soundSet : 'marimba') === k; return html`<button class=${on ? 'on' : ''} aria-pressed=${on ? 'true' : 'false'} onClick=${() => { setPref('soundSet', k); unlockAudio(); sfx('end'); if (Cap()) prepNotifSounds().then(() => scheduleReminders(false)); }}>${x.label}</button>`; })}</div>
        <span class="tiny faint" style="font-weight:400">Antippen zum Anhören.</span></div>`}
      ${Cap() && html`<div class="row between" style="gap:10px;padding:2px 0"><span class="small muted">Mitteilung bei gesperrtem iPhone</span><button class="btn sm" onClick=${testNotify}>Testen</button></div>`}
      ${Cap() && html`<hr class="hr" /><div class="field" style="padding:6px 0"><span>Erinnerung vor dem Training</span><div class="seg" role="group" aria-label="Erinnerung vor dem Training">${[[0, 'Aus'], [15, '15 Min.'], [30, '30 Min.'], [60, '1 Std.']].map(([v, l]) => html`<button class=${(Number(p.remind) || 0) === v ? 'on' : ''} aria-pressed=${(Number(p.remind) || 0) === v ? 'true' : 'false'} onClick=${() => { setPref('remind', v); if (v) scheduleReminders(true); }}>${l}</button>`)}</div>
        <span class="tiny faint" style="font-weight:400">Für alle Trainings mit Uhrzeit im Wochenplan.</span></div>`}
      <hr class="hr" /><${Toggle} on=${p.countdown !== false} label="Countdown" hint="Piept in den letzten 3 Sekunden der Pause" onChange=${v => { setPref('countdown', v); if (v) { unlockAudio(); sfx('tick'); } }} />
      <hr class="hr" /><${Toggle} on=${!!p.voice} label="Sprachansage" hint="Sagt die nächste Übung an" onChange=${v => { setPref('voice', v); if (v) { _voiceReady = false; unlockAudio(); setTimeout(() => say('Pause vorbei. Butterfly, Satz 3'), 150); } }} />
      ${canVibrate && html`<hr class="hr" /><${Toggle} on=${p.vibrate} label="Vibration" hint="Am Pausenende" onChange=${v => setPref('vibrate', v)} />`}
      <hr class="hr" />
      <div class="grid2" style="padding-top:8px">
        <label class="field"><span>Körpergewicht (kg)</span><${NumInput} id="pref-bw" value=${p.bw} onChange=${v => setPref('bw', v || 0)} /></label>
        <label class="field"><span>Langhantelstange (kg)</span><${NumInput} id="pref-bar" value=${p.bar} onChange=${v => setPref('bar', v || 20)} /></label>
      </div>
      <p class="tiny faint" style="margin:4px 0 0">Das Körpergewicht zählt bei Klimmzügen, Dips & Co. mit.</p>
    </section>
    <section class="card stack" style="gap:6px"><h2 class="h3">Pausen</h2>
      <div class="field" style="padding:4px 0 6px"><span>Pausenlänge</span><div class="seg" role="group" aria-label="Pausen-Stil">${Object.entries(REST_STYLES).map(([k, [l]]) => html`<button class=${(p.restStyle || 'normal') === k ? 'on' : ''} aria-pressed=${(p.restStyle || 'normal') === k ? 'true' : 'false'} onClick=${() => setPref('restStyle', k)}>${l}</button>`)}</div></div>
      <hr class="hr" /><${Toggle} on=${p.restAuto !== false} label="Pausentimer automatisch starten" hint="Nach jedem abgehakten Satz" onChange=${v => setPref('restAuto', v)} />
      <details class="more"><summary>Mehr zu Pausen</summary><div class="stack" style="gap:6px;padding-top:8px">
        <p class="small muted" style="margin:0">So lang ist die Pause zwischen zwei Sätzen, je nach Wiederholungen:</p>
        <div class="tablewrap" style="margin:0"><table><thead><tr><th>Wdh.</th><th class="n">Grundübung</th><th class="n">Isolation</th></tr></thead><tbody>
          ${REST_TABLE.map(([l, , g, i]) => html`<tr><td style="padding-left:0">${l}</td><td class="n">${fmtDur(styledRest(g))}</td><td class="n" style="padding-right:0">${fmtDur(styledRest(i))}</td></tr>`)}</tbody></table></div>
        <p class="tiny faint" style="margin:0">Grundübungen (Bankdrücken, Kniebeuge, Rudern) brauchen mehr Pause als Isolationsübungen (Curls, Butterfly). Bauch: 1:00. Selbst eingestellte Pausen bleiben.</p>
        <${Toggle} on=${p.restMuscle !== false} label="Mehr Pause für denselben Muskel" hint="+0:30, z. B. Butterfly nach Bankdrücken" onChange=${v => setPref('restMuscle', v)} />
        <hr class="hr" /><${Toggle} on=${p.restSwitch !== false} label="Pause beim Übungswechsel" hint=${'Mindestens ' + fmtDur(SWITCH_MIN) + ' zum Umbauen'} onChange=${v => setPref('restSwitch', v)} />
        <hr class="hr" /><${Toggle} on=${!!p.restByReps} label="Immer nach Tabelle" hint="Auch eigene Pausen folgen der Tabelle" onChange=${v => setPref('restByReps', v)} />
      </div></details>
    </section>
    <section class="card stack" style="gap:6px"><h2 class="h3">Erweitert</h2>
      <${Toggle} on=${p.paceMode === 'pace'} label="Lauftempo in min/km" hint="Statt km/h" onChange=${v => setPref('paceMode', v ? 'pace' : 'kmh')} />
      <hr class="hr" /><${Toggle} on=${p.carryW !== false} label="Gewicht für nächste Sätze übernehmen" hint="Änderst du ein Gewicht, gilt es auch für die folgenden Sätze" onChange=${v => setPref('carryW', v)} />
    </section>
    ${Cap() && html`<section class="card stack" style="gap:10px"><h2 class="h3">iPhone-App</h2>
      <div class="row between" style="gap:12px;align-items:flex-start"><div class="stack" style="gap:2px;min-width:0"><b class="small">SideStore</b>
        <span class="small muted">${sideDaysLeft() > 0 ? 'Läuft in ' + sideDaysLeft() + (sideDaysLeft() === 1 ? ' Tag' : ' Tagen') + ' ab.' : 'Läuft heute ab.'} Einen Tag vorher kommt eine Erinnerung.</span></div>
        <button class="btn sm" onClick=${sideRefreshed}>Heute erneuert</button></div>
      <hr class="hr" />
      <${Toggle} on=${p.live !== false} label="Timer auf dem Sperrbildschirm" hint=${S.liveErr ? 'Gerade aus. Einschalten: iPhone-Einstellungen → Formkurve → Live-Aktivitäten.' : 'Pause, Halte-Timer und nächster Satz auf dem Sperrbildschirm und in der Dynamic Island'} onChange=${v => setPref('live', v)} />
      <hr class="hr" />
      <div class="row between" style="gap:12px;align-items:flex-start"><div class="stack" style="gap:2px;min-width:0"><b class="small">Automatisches Backup</b>
        <span class="small muted">Täglich, die letzten 7 Tage bleiben gespeichert.${S.meta.autoBackupAt ? ' Zuletzt ' + whenAgo(S.meta.autoBackupAt) + '.' : ''}</span></div>
        <button class="btn sm" onClick=${async () => { await autoBackup(true); toast(S.meta.autoBackupAt && Date.now() - S.meta.autoBackupAt < 60000 ? 'Backup gespeichert' : 'Backup hat nicht geklappt'); }}>Jetzt sichern</button></div>
    </section>`}
    <section class="card stack" style="gap:10px"><h2 class="h3">Daten</h2>
      <p class="small muted" style="margin:0">Alles bleibt auf diesem Gerät. ${lb ? 'Letztes Backup: ' + dateShort(dkey(new Date(lb))) + '.' : 'Noch kein Backup.'}</p>
      <div class="grid2">
        <button class="btn sm primary" onClick=${exportJSON}>Backup sichern</button>
        <button class="btn sm" onClick=${() => fileRef.current && fileRef.current.click()}>Backup laden</button>
      </div>
      <input id="import-file" ref=${fileRef} type="file" accept=".json,application/json" hidden onChange=${e => { const f = e.target.files && e.target.files[0]; if (f) importJSON(f); e.target.value = ''; }} />
      <details class="more"><summary>Mehr</summary><div class="stack" style="gap:10px;padding-top:8px">
        <div class="grid2">
          <button class="btn sm" onClick=${() => shareText(textExport(), 'Formkurve-Protokoll')}>Als Text teilen</button>
          ${!S.standalone ? html`<button class="btn sm" onClick=${installApp}>App installieren</button>` : html`<span></span>`}
        </div>
        <div class="row wrap between" style="gap:8px">
          <${Confirm} label="Plan neu einrichten" yes="Neu einrichten" danger=${false} onYes=${() => { S.prevSettings = S.settings; S.settings = null; S.tab = 'heute'; commit(); }} />
          <${Confirm} label="Alles löschen" yes="Ja, alles löschen" onYes=${resetAll} />
        </div>
        <p class="tiny faint" style="margin:0">„Plan neu einrichten“ behält deine Trainings im Verlauf.</p>
      </div></details>
    </section>
    <p class="tiny faint" style="text-align:center;margin:6px 0 0">Formkurve 1.14.0</p>
  </div>`;
}
/* ---------- fertige Einheiten ---------- */
const readyOf = R => S.settings.templates.find(t => t.ready === R.key) || S.settings.templates.find(t => t.kind === 'kraft' && t.name === R.name);
function addReady(R) {
  const st = S.settings, n = c => st.templates.filter(t => t.color === c).length;
  const color = COLORS.slice().sort((a, b) => n(a) - n(b) || COLORS.indexOf(a) - COLORS.indexOf(b))[0];
  const t = { id: uid('t_'), name: R.name, kind: 'kraft', color, focus: R.focus, exercises: R.ex.map(exFromLib).filter(Boolean), ready: R.key };
  st.templates.push(t); saveSettings(); return t;
}
function ReadySheet({ onClose }) {
  const [open, setOpen] = useState(null);
  const st = S.settings, today = wIdx(new Date());
  const row = R => {
    const exs = R.ex.map(exFromLib).filter(Boolean), t = readyOf(R), isOpen = open === R.key;
    return html`<div class=${'ready' + (isOpen ? ' open' : '') + (t ? ' t-' + t.color : '')} key=${R.key}>
      <button class="ready-row" aria-expanded=${isOpen ? 'true' : 'false'} onClick=${() => setOpen(isOpen ? null : R.key)}>
        <span class="grow" style="min-width:0"><b class="h3">${R.name}</b><span class="tiny faint" style="display:block;margin-top:2px">${exs.length} Übungen · ca. ${estMin(exs)} Min.${t ? ' · im Plan' : ''}</span></span>
        <span class="iconbtn" aria-hidden="true" style=${'transform:rotate(' + (isOpen ? 180 : 0) + 'deg)'}>${I.down}</span></button>
      ${isOpen && html`<div class="stack" style="gap:10px;padding:0 0 14px">
        <p class="small muted" style="margin:0">${R.focus}</p>
        <ol class="ready-ex">${exs.map(e => html`<li><span>${e.name}</span><span class="tiny faint data">${e.sets} × ${e.lo}–${e.hi} ${RU(e)}</span></li>`)}</ol>
        <button class="btn c block" onClick=${() => { const x = t || addReady(R); onClose(); startSession(x.id); }}>Heute trainieren</button>
        ${t ? html`<div class="field"><span>Feste Tage im Wochenplan</span><div class="chips">${DAY_S.map((d, i) => { const on = st.week[i].includes(t.id); return html`<button class=${'chip c sm t-' + t.color + (on ? ' on' : '')} aria-pressed=${on ? 'true' : 'false'} aria-label=${DAY_L[i]}
              onClick=${() => { st.week[i] = on ? st.week[i].filter(x => x !== t.id) : [...st.week[i], t.id]; if (on) delete st.times[i + '|' + t.id]; saveSettings(); }}>${d}</button>`; })}</div></div>
            <button class="btn sm ghost" style="align-self:flex-start" onClick=${() => { S.sheet = { type: 'tpl', id: t.id }; commit(); }}>Übungen anpassen</button>`
          : html`<button class="btn block" onClick=${() => { addReady(R); toast(R.name + ' ist jetzt bei deinen Einheiten'); }}>Zum Plan hinzufügen</button>`}
      </div>`}
    </div>`;
  };
  return html`<${Sheet} onClose=${onClose} label="Fertige Einheiten">
    <h2 class="h2">Fertige Einheiten</h2>
    <p class="small muted" style="margin:0">Antippen für die Übungen. „Heute trainieren“ startet sofort, mit „Zum Plan hinzufügen“ legst du feste Tage fest. Übungen, Sätze und Pausen kannst du danach anpassen.</p>
    <h3 class="eyebrow" style="margin:6px 0 0">Eine Muskelgruppe</h3>
    <div class="ready-list">${READY.filter(R => R.cat === 1).map(row)}</div>
    <h3 class="eyebrow" style="margin:6px 0 0">Mehrere Muskelgruppen</h3>
    <div class="ready-list">${READY.filter(R => R.cat === 2).map(row)}</div>
    <button class="btn primary block" onClick=${onClose}>Fertig</button>
  </${Sheet}>`;
}
/* Geräte je Übung einer Einheit: falsch zugeordneten Verlauf umbuchen oder ab jetzt das Gerät wechseln */
function DeviceSheet({ id, onClose }) {
  const t = tpl(id), today = dkey(new Date());
  const [sel, setSel] = useState({}), [mode, setMode] = useState('alt'), [until, setUntil] = useState(today), [done, setDone] = useState(null);
  if (!t || t.kind !== 'kraft') return null;
  const rows = t.exercises.filter(e => devicesOf(e.id)), other = t.exercises.filter(e => !devicesOf(e.id));
  const map = {}; rows.forEach(e => { if (sel[e.id] && sel[e.id] !== e.id) map[e.id] = sel[e.id]; });
  const n = Object.keys(map).length, old = mode === 'alt', hits = old ? movedSessions(map, until).length : 0, u = S.meta.devUndo;
  const FREE = ['Langhantel', 'Kurzhantel', 'SZ-Stange'];
  const toM = rows.filter(e => { const x = libEx(e.id); return FREE.includes(x.eq) && devicesOf(e.id).some(v => v.label === 'Maschine'); });
  const allM = toM.length > 0 && toM.every(e => devLabel(sel[e.id]) === 'Maschine');
  const undoBtn = u && u.tpl === id && html`<button class="btn sm ghost" onClick=${() => { undoDevices(); setDone(null); setSel({}); toast('Rückgängig gemacht'); }}>Rückgängig</button>`;
  if (done) return html`<${Sheet} onClose=${onClose} label="Geräte">
    <h2 class="h2">Geräte in ${t.name}</h2>
    <div class=${'bo t-' + t.color} role="status"><span class="okdot">${I.check}</span><span class="grow"><b class="small">${done.n === 1 ? '1 Übung umgestellt' : done.n + ' Übungen umgestellt'}</b><span class="tiny muted bo-why">${done.hits ? (done.hits === 1 ? '1 Training' : done.hits + ' Trainings') + ' mit umgebucht.' : 'Der Verlauf ist unverändert.'}</span></span>${undoBtn}</div>
    <div class="list">${rows.map(e => { const l = lastBest(e.id); return html`<div class="li" style="cursor:default" key=${e.id}><span class="grow"><b>${e.name}</b><div class="tiny faint">${devLabel(e.id)}</div></span><span class="r data">${l ? fmtSet(l.e.bw, l.set, false, isSec(l.e)) : '–'}</span></div>`; })}</div>
    <button class="btn primary block" onClick=${onClose}>Fertig</button>
  </${Sheet}>`;
  return html`<${Sheet} onClose=${onClose} label="Geräte">
    <h2 class="h2">Geräte in ${t.name}</h2>
    <div class="seg" role="group" aria-label="Was möchtest du ändern?">${[['alt', 'Verlauf korrigieren'], ['neu', 'Ab jetzt wechseln']].map(([k, l]) => html`<button class=${mode === k ? 'on' : ''} aria-pressed=${mode === k ? 'true' : 'false'} onClick=${() => setMode(k)}>${l}</button>`)}</div>
    <p class="small muted" style="margin:0">${old ? 'Stell ein, an welchem Gerät du trainiert hast. Deine bisherigen Gewichte ziehen mit um.' : 'Der Plan wechselt das Gerät. Dein bisheriger Verlauf bleibt beim alten Gerät.'}</p>
    ${toM.length > 1 && html`<button class="btn sm" style="align-self:flex-start" disabled=${allM} onClick=${() => { const s = { ...sel }; toM.forEach(e => { s[e.id] = devicesOf(e.id).find(v => v.label === 'Maschine').id; }); setSel(s); }}>Alle auf Maschine</button>`}
    <div class="stack" style="gap:0">${rows.map(e => { const l = lastBest(e.id, old ? until : null); return html`<div class="dev-row" key=${e.id}>
      <div class="row between" style="gap:10px;align-items:baseline"><b>${e.name}</b><span class="tiny faint data" style="white-space:nowrap">${l ? fmtSet(l.e.bw, l.set, false, isSec(l.e)) + ' · ' + dateShort(l.date).slice(4) : 'noch kein Training'}</span></div>
      <div class="chips">${devicesOf(e.id).map(v => { const on = (sel[e.id] || e.id) === v.id; return html`<button class=${'chip c t-' + t.color + (on ? ' on' : '')} aria-pressed=${on ? 'true' : 'false'} onClick=${() => setSel({ ...sel, [e.id]: v.id })}>${v.label}</button>`; })}</div>
      ${old && map[e.id] && !canMove(e.id, map[e.id]) && html`<p class="tiny faint" style="margin:0">Hier wechselt nur der Plan, weil das Körpergewicht anders zählt.</p>`}
    </div>`; })}</div>
    ${other.length ? html`<p class="tiny faint" style="margin:0">Ohne Auswahl: ${other.map(e => e.name).join(', ')}</p>` : null}
    ${old && html`<div class="card flat stack" style="gap:8px"><label class="field"><span>Trainings umbuchen bis einschließlich</span><input id="dev-until" type="date" class="inp" value=${until} max=${today} onChange=${e => e.target.value && setUntil(e.target.value)} /></label>
      <p class="tiny faint" style="margin:0">Hast du zuletzt an einem anderen Gerät trainiert, z. B. im Urlaub? Dann nimm den letzten Tag davor.</p></div>`}
    ${undoBtn && !n ? html`<div class="row between"><span class="small muted">Letzte Umstellung ${whenAgo(u.at)}</span>${undoBtn}</div>` : null}
    <button class="btn primary block" disabled=${!n} onClick=${() => { if (S.active && S.active.editing) { toast('Erst die Bearbeitung beenden'); return; } const h = applyDevices(id, map, old ? until : null); setSel({}); setDone({ n, hits: h }); }}>${!n ? 'Gerät antippen zum Ändern' : old ? (n === 1 ? '1 Übung' : n + ' Übungen') + ' umstellen, ' + (hits === 1 ? '1 Training' : hits + ' Trainings') + ' umbuchen' : (n === 1 ? '1 Übung' : n + ' Übungen') + ' umstellen'}</button>
  </${Sheet}>`;
}
function TplSheet({ id, openId, onClose }) {
  const st = S.settings, t = tpl(id); const [openEx, setOpenEx] = useState(openId || null);
  if (!t) return null;
  const ch = () => saveSettings();
  return html`<${Sheet} onClose=${onClose} label=${'Einheit ' + t.name}>
    <div class=${'row t-' + t.color}><span class="disc lg"></span><input id=${'tpl-name-' + t.id} class="inp grow" style="font:800 26px var(--font-display);text-transform:uppercase" value=${t.name} aria-label="Name" onInput=${e => { t.name = e.target.value; ch(); }} /></div>
    <div class="field"><span>Farbe</span><div class="chips">${COLORS.map(c => html`<button class=${'chip c t-' + c + (t.color === c ? ' on' : '')} onClick=${() => { t.color = c; ch(); }}><span class="disc sm"></span>${COLOR_NAMES[c]}</button>`)}</div></div>
    <label class="field"><span>Fokus</span><input id=${'tpl-focus-' + t.id} class="inp" value=${t.focus || ''} placeholder="z. B. Brust · Schultern · Trizeps" onInput=${e => { t.focus = e.target.value; ch(); }} /></label>
    ${t.kind === 'kraft' && html`<div class="stack" style="gap:0">
      <div class="eyebrow" style="margin-bottom:4px">Übungen</div>
      ${!t.exercises.length && html`<p class="small muted" style="margin:6px 0">Noch keine Übungen. Füge welche aus der Bibliothek hinzu.</p>`}
      ${t.exercises.some(e => devicesOf(e.id)) && html`<button class="dev-open" onClick=${() => { S.sheet = { type: 'dev', id: t.id, back: true }; commit(); }}><span class="grow"><b class="small">Geräte</b><span class="tiny faint" style="display:block;margin-top:2px">Maschine, Kurzhantel oder Kabel je Übung</span></span><span class="btn sm" aria-hidden="true">Ändern</span></button>`}
      <${BestOrder} list=${t.exercises} color=${t.color} save=${ch} key=${'bo' + t.id} />
      ${t.exercises.length > 1 && html`<p class="tiny faint" style="margin:0 0 4px">Reihenfolge ändern: Griff <span class="inl">${I.grip}</span> halten und ziehen.</p>`}
      <${ReorderList} items=${t.exercises} keyOf=${e => e.id} onMove=${(f, to) => { moveIn(t.exercises, f, to); ch(); }} render=${(e, i, grip) => html`<div class="edit-ex">
        <div class="row">${grip}<button class="grow" style="text-align:left" aria-expanded=${openEx === e.id ? 'true' : 'false'} onClick=${() => setOpenEx(openEx === e.id ? null : e.id)}>
          <b>${e.name || 'Ohne Namen'}</b><div class="tiny faint data" style="letter-spacing:0">${e.sets} × ${e.lo}–${e.hi} · +${fmtKg(e.inc)} kg · Pause ${fmtDur(restFor(e))} · ${exTyp(e) === 'grund' ? 'Grund' : 'Iso'}${e.uni ? ' · ' + uniLabel(e) : ''}${e.amrap ? ' · max' : ''}${e.bar ? ' · Stange' : ''}${e.bw ? ' · KG' : ''}</div></button>
          <span class="iconbtn" aria-hidden="true" style="transform:rotate(${openEx === e.id ? 180 : 0}deg)">${I.down}</span></div>
        ${openEx === e.id && html`<div class="stack" style="gap:10px">
          <label class="field"><span>Name</span><input id=${'ex-name-' + e.id} class="inp" value=${e.name} onInput=${ev => { e.name = ev.target.value; ch(); }} /></label>
          <div class="field"><span>Art</span><div class="seg" role="group" aria-label="Art der Übung">${[['grund', 'Grundübung'], ['iso', 'Isolation']].map(([k, l]) => html`<button class=${exTyp(e) === k ? 'on' : ''} aria-pressed=${exTyp(e) === k ? 'true' : 'false'} onClick=${() => { e.typ = k; if (!e.restManual) e.rest = stdRest(e); ch(); }}>${l}</button>`)}</div></div>
          <div class="grid3">
            <label class="field"><span>Sätze</span><${Stepper} label="Sätze" value=${e.sets} min=${1} max=${10} onChange=${v => { e.sets = v; ch(); }} /></label>
            <label class="field"><span>${isSec(e) ? 'Sekunden von' : 'Wdh. von'}</span><${Stepper} label="Wiederholungen von" value=${e.lo} min=${1} max=${e.hi} onChange=${v => { e.lo = v; if (!e.restManual) e.rest = stdRest(e); ch(); }} /></label>
            <label class="field"><span>bis</span><${Stepper} label="Wiederholungen bis" value=${e.hi} min=${e.lo} max=${50} onChange=${v => { e.hi = v; ch(); }} /></label>
            <label class="field"><span>Stufe (kg)</span><${Stepper} label="Steigerung" value=${e.inc} min=${0.5} max=${10} step=${0.5} fmt=${fmtKg} onChange=${v => { e.inc = v; ch(); }} /></label>
            ${pref('restByReps') ? html`<div class="field"><span>Pause</span><div class="inp num" style="display:grid;place-items:center;font-size:14px">auto ${fmtDur(restFor(e))}</div></div>`
              : html`<label class="field"><span>Pause${isManual(e) ? ' (eigene)' : ''}</span><${Stepper} label="Pause" value=${restFor(e)} min=${15} max=${600} step=${15} fmt=${fmtDur} onChange=${v => { const m = v !== styledRest(stdRest(e)); e.rest = m ? v : stdRest(e); e.restManual = m; ch(); }} /></label>`}
            <label class="field"><span>Startgewicht</span><${NumInput} id=${'ex-start-' + e.id} value=${e.start} placeholder="kg" onChange=${v => { e.start = v; ch(); }} /></label>
          </div>
          <${Toggle} on=${e.bar} label="Langhantel" hint="Zeigt den Scheibenrechner" onChange=${v => { e.bar = v; ch(); }} />
          <${Toggle} on=${e.bw} label="Körpergewicht" hint="Eingetragenes Gewicht zählt als Zusatzgewicht" onChange=${v => { e.bw = v; ch(); }} />
          ${!pref('restByReps') && isManual(e) && html`<button class="btn sm" style="align-self:flex-start" onClick=${() => { e.rest = stdRest(e); e.restManual = false; ch(); }}>Pause auf Empfehlung (${fmtDur(styledRest(stdRest(e)))})</button>`}
          <${Toggle} on=${!!e.amrap} label="Letzter Satz bis zum Muskelversagen" hint="AMRAP: so viele saubere Wiederholungen wie möglich. Du trägst ein, wie viele es waren." onChange=${v => { e.amrap = v; ch(); }} />
          <${Toggle} on=${!!e.uni} label="Einarmig / einseitig" hint="Pro Satz ein Gewicht, Wiederholungen für links und rechts getrennt. Für die Steigerung zählt der schwächere Arm." onChange=${v => { e.uni = v; ch(); }} />
          <${Confirm} label="Übung entfernen" yes="Entfernen" onYes=${() => { t.exercises.splice(i, 1); ch(); }} />
        </div>`}
      </div>`} />
      <button class="btn sm" style="margin-top:10px;align-self:flex-start" onClick=${() => { S.sheet = { type: 'libTpl', id: t.id }; commit(); }}>+ Übung aus der Bibliothek</button>
    </div>`}
    ${t.kind === 'boxen' && html`<div class="grid2">
      <label class="field"><span>Runden</span><${Stepper} label="Runden" value=${t.box.rounds} min=${1} max=${30} onChange=${v => { t.box.rounds = v; ch(); }} /></label>
      <label class="field"><span>Rundenlänge</span><${Stepper} label="Rundenlänge" value=${t.box.round} min=${30} max=${600} step=${30} fmt=${fmtDur} onChange=${v => { t.box.round = v; ch(); }} /></label>
      <label class="field"><span>Pause</span><${Stepper} label="Pause" value=${t.box.rest} min=${0} max=${300} step=${15} fmt=${fmtDur} onChange=${v => { t.box.rest = v; ch(); }} /></label>
      <label class="field"><span>Warnsignal</span><${Stepper} label="Warnsignal" value=${t.box.warn} min=${0} max=${30} step=${5} fmt=${v => (v ? v + ' s' : 'aus')} onChange=${v => { t.box.warn = v; ch(); }} /></label></div>`}
    ${t.kind === 'lauf' && html`<div class="grid2">
      <label class="field"><span>Sportart</span><select id=${'run-act-' + t.id} class="inp" value=${t.run.act || 'Laufen'} onChange=${e => { t.run.act = e.target.value; ch(); }}>${Object.keys(ACTS).map(a => html`<option value=${a}>${a}</option>`)}</select></label>
      <label class="field"><span>Art</span><select id=${'run-art-' + t.id} class="inp" value=${t.run.art} onChange=${e => { t.run.art = e.target.value; ch(); }}>${RUN_ARTS.map(a => html`<option value=${a}>${a}</option>`)}</select></label>
      <label class="field"><span>Ziel (km)</span><${NumInput} id=${'run-goal-' + t.id} value=${t.run.km} onChange=${v => { t.run.km = v || 0; ch(); }} /></label></div>`}
    <div class="row between wrap" style="gap:8px">
      ${st.templates.length > 1 ? html`<${Confirm} label="Einheit löschen" yes="Löschen" onYes=${() => { st.templates = st.templates.filter(x => x.id !== t.id); st.week = st.week.map(a => a.filter(x => x !== t.id)); saveSettings(); onClose(); }} />` : html`<span></span>`}
      <button class="btn primary" onClick=${onClose}>Fertig</button></div>
  </${Sheet}>`;
}

render(html`<${App} />`, document.getElementById('app'));

