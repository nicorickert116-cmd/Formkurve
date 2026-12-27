/* ---------- first start: plan setup ---------- */
function Opt({ on, title, desc, onClick, color }) {
  return html`<button class=${'opt' + (on ? ' on' : '') + (color ? ' t-' + color : '')} aria-pressed=${on ? 'true' : 'false'} onClick=${onClick}>
    ${color ? html`<span class="disc"></span>` : html`<span></span>`}<span><b class="h3">${title}</b><div class="small muted" style="margin-top:2px">${desc}</div></span><span class="tick">${I.check}</span></button>`;
}

function Onboarding() {
  const [step, setStep] = useState(0);
  const [o, setO] = useState({ kraft: true, kampf: false, cardio: false, act: 'Laufen', preset: 'pp', legs: true, bw: 75 });
  const [draft, setDraft] = useState(null);
  const fileRef = useRef(null);
  const [found, setFound] = useState(null);
  useEffect(() => { if (Cap()) findAutoBackup().then(f => { if (f) setFound(f); }); }, []);
  const set = (k, v) => setO({ ...o, [k]: v });
  const steps = o.kraft ? ['typ', 'vorlage', 'woche'] : ['typ', 'woche'];
  const cur = step === 0 ? 'start' : steps[step - 1];
  const toWeek = () => { setDraft(buildPlan({ ...o, preset: o.kraft ? o.preset : null })); setStep(steps.length); };
  const next = () => { if (step === steps.length - 1) toWeek(); else setStep(step + 1); };
  const P = PRESETS[o.preset];
  return html`<div class="ob">
    <div class="row between"><div class="mark">${I.mark}<span>Formkurve</span></div>
      ${S.prevSettings && html`<button class="btn sm ghost" onClick=${() => { S.settings = S.prevSettings; S.prevSettings = null; commit(); }}>Abbrechen</button>`}</div>
    ${step > 0 && html`<div class="segbar" aria-hidden="true">${steps.map((x, i) => html`<i class=${i < step ? 'on t-push' : ''}></i>`)}</div>`}

    ${cur === 'start' && html`<div class="stack" style="gap:18px;margin-top:6vh">
      <h1 class="ob-hero">Dein Training. Deine Kurve.</h1>
      <p class="muted" style="margin:0;font-size:17px;max-width:36ch">Stell deinen Plan einmal ein, dann sagt dir Formkurve bei jeder Übung, was heute dran ist.</p>
      <ul class="steps-ol muted small" style="list-style:none;padding:0">
        <li>Gewicht und Wiederholungen mit Double Progression</li><li>Pausentimer, Rundentimer und Scheibenrechner</li><li>Verlauf, Rekorde und Kraftkurven. Alles offline, nur auf deinem Gerät.</li></ul>
      ${found && html`<div class="card tint t-run stack" style="gap:8px"><b class="h3">Gespeichertes Backup gefunden</b>
        <span class="small muted">Vom ${dateShort(found.date).slice(4)} mit ${found.count} ${found.count === 1 ? 'Training' : 'Trainings'} und deinem Plan.</span>
        <button class="btn c block" onClick=${() => { try { const n = restoreData(found.data); toast(n + ' Trainings wiederhergestellt'); } catch (e) { toast('Backup ließ sich nicht laden'); } commit(); }}>Wiederherstellen</button></div>`}
      <button class=${'btn block ' + (found ? '' : 'primary')} onClick=${() => setStep(1)}>${found ? 'Neu einrichten' : 'Plan einrichten'}</button>
      <button class="btn ghost block" onClick=${() => fileRef.current && fileRef.current.click()}>Backup laden</button>
      <input id="ob-import" ref=${fileRef} type="file" accept=".json,application/json" hidden onChange=${e => { const f = e.target.files && e.target.files[0]; if (f) importJSON(f); e.target.value = ''; }} />
    </div>`}

    ${cur === 'typ' && html`<div class="stack">
      <h1 class="h1" style="font-size:40px">Was trainierst du?</h1><p class="muted" style="margin:0">Mehrfachauswahl möglich.</p>
      <${Opt} on=${o.kraft} color="push" title="Krafttraining" desc="Hanteln, Maschinen, Körpergewicht" onClick=${() => set('kraft', !o.kraft)} />
      <${Opt} on=${o.kampf} color="box" title="Kampfsport" desc="Runden am Sack, an den Pratzen oder im Sparring" onClick=${() => set('kampf', !o.kampf)} />
      <${Opt} on=${o.cardio} color="run" title="Ausdauer" desc="Laufen, Radfahren, Schwimmen, Rudern" onClick=${() => set('cardio', !o.cardio)} />
      ${o.cardio && html`<div class="field"><span>Hauptsportart Ausdauer</span><div class="chips">${Object.keys(ACTS).map(x => html`<button class=${'chip' + (o.act === x ? ' on' : '')} onClick=${() => set('act', x)}>${x}</button>`)}</div></div>`}
    </div>`}

    ${cur === 'vorlage' && html`<div class="stack">
      <h1 class="h1" style="font-size:40px">Wähle eine Vorlage</h1><p class="muted" style="margin:0">Übungen, Sätze und Tage kannst du danach jederzeit ändern.</p>
      ${Object.entries(PRESETS).map(([k, p]) => html`<${Opt} on=${o.preset === k} title=${p.name} desc=${p.desc} onClick=${() => set('preset', k)} />`)}
      ${P && P.legsToggle && html`<div class="card flat" style="padding:4px 16px"><${Toggle} on=${o.legs} label="Beine im Gym trainieren" hint="Aus, wenn du die Beine anders abdeckst, z. B. mit Laufen oder Kampfsport" onChange=${v => set('legs', v)} /></div>`}
    </div>`}

    ${step === steps.length && draft && html`<div class="stack">
      <h1 class="h1" style="font-size:40px">Deine Woche</h1><p class="muted" style="margin:0">Tippe die Einheiten pro Tag an. Tage ohne Einheit sind Ruhetage.</p>
      <div class="card stack" style="gap:2px">${DAY_L.map((dn, i) => html`<div class="row" style="padding:8px 0;border-top:${i ? '1px solid var(--line-2)' : '0'};align-items:flex-start">
        <span style="width:34px;font-weight:700;padding-top:7px">${DAY_S[i]}</span>
        <div class="chips grow">${draft.templates.map(t => { const on = draft.week[i].includes(t.id); return html`<button class=${'chip c t-' + t.color + (on ? ' on' : '')} aria-pressed=${on ? 'true' : 'false'} aria-label=${dn + ': ' + t.name}
          onClick=${() => { draft.week[i] = on ? draft.week[i].filter(x => x !== t.id) : [...draft.week[i], t.id]; setDraft({ ...draft }); }}>${t.name}</button>`; })}</div></div>`)}</div>
      ${o.kraft && html`<label class="field"><span>Körpergewicht in kg (für Klimmzüge, Dips und Co.)</span><${NumInput} id="ob-bw" value=${o.bw} onChange=${v => set('bw', v)} /></label>`}
    </div>`}

    ${step > 0 && html`<div class="row" style="gap:10px;margin-top:auto;padding-top:10px">
      <button class="btn ghost" onClick=${() => setStep(step - 1)}>Zurück</button>
      ${step < steps.length ? html`<button class="btn primary grow" disabled=${!o.kraft && !o.kampf && !o.cardio} onClick=${next}>Weiter</button>`
        : html`<button class="btn primary grow" onClick=${() => { draft.prefs.bw = o.bw || 75; if (S.prevSettings) { draft.prefs = { ...S.prevSettings.prefs, bw: draft.prefs.bw }; } S.prevSettings = null; finishOnboarding(draft); toast('Plan steht. Viel Erfolg!'); }}>Los geht’s</button>`}
    </div>`}
  </div>`;
}

/* ---------- exercise library picker ---------- */
function LibrarySheet({ title, have = [], onHave, onPick, onClose }) {
  const [q, setQ] = useState(''); const [g, setG] = useState(''); const [eq, setEq] = useState('');
  const [cn, setCn] = useState(''); const [cg, setCg] = useState('Brust'); const [ce, setCe] = useState('Kurzhantel'); const [ct, setCt] = useState(null);
  const own = [];
  if (S.settings) S.settings.templates.forEach(t => (t.exercises || []).forEach(e => { if (!libEx(e.id) && !own.some(x => x.id === e.id)) own.push({ ...e, eq: e.bw ? 'Körpergewicht' : '', own: true }); }));
  exerciseIndex(S.sessions).forEach(x => { if (!libEx(x.id) && !own.some(y => y.id === x.id)) own.push({ ...exd(x.id, x.name, 3, 8, 12, 2.5, 90, { bw: x.bw }), eq: '', own: true }); });
  const words = searchWords(q), all = [...own, ...LIB], match = x => (!g || x.group === g) && (!eq || x.eq === eq);
  let list = searchEx(all.filter(match), q), note = null;
  /* kein Treffer: erst ohne die Filter suchen, dann mit Tippfehlern */
  if (!list.length && words.length && (g || eq)) { list = searchEx(all, q); if (list.length) note = 'Ohne Filter gefunden'; }
  if (!list.length && words.length) { list = searchEx(all, q, true); if (list.length) note = 'Ähnliche Übungen'; }
  /* ohne Filter: nach Muskelgruppe gegliedert, damit man z. B. Bauch sofort findet */
  const sections = !g && !words.length ? [['Eigene Übungen', own.filter(match)], ...GROUPS_UI.map(G => [gLabel(G), LIB.filter(x => x.group === G && match(x))])].filter(s => s[1].length) : [[note, list]];
  const pick = x => onPick(x.own ? { ...exd(x.id, x.name, x.sets || 3, x.lo || 8, x.hi || 12, x.inc || 2.5, x.rest || 90, { bar: x.bar, bw: x.bw, group: x.group, typ: exTyp(x), uni: !!x.uni }) } : exFromLib(x.id));
  const typ = ct || (['Langhantel', 'Körpergewicht', 'Kettlebell'].includes(ce) ? 'grund' : 'iso');
  const addCustom = () => {
    const name = cn.trim(); if (!name) return;
    const bar = ce === 'Langhantel', bw = ce === 'Körpergewicht';
    onPick(exd(uid('ex_'), name, 3, 8, 12, bar ? 2.5 : 2, autoRest(8, typ, cg), { bar, bw, group: cg, typ }));
  };
  return html`<${Sheet} onClose=${onClose} label=${title}>
    <div class="row between"><h2 class="h2">${title}</h2><button class="iconbtn" aria-label="Schließen" onClick=${onClose}>${I.x}</button></div>
    <input id="lib-search" class="inp" type="search" placeholder="Übung suchen" value=${q} onInput=${e => setQ(e.target.value)} />
    <div class="hscroll" role="group" aria-label="Muskelgruppe">${['', ...GROUPS_UI].map(x => html`<button class=${'chip' + (g === x ? ' on' : '')} aria-pressed=${g === x ? 'true' : 'false'} onClick=${() => setG(x)}>${gLabel(x) || 'Alle'}</button>`)}</div>
    <div class="hscroll" role="group" aria-label="Gerät">${['', ...EQUIP].map(x => html`<button class=${'chip' + (eq === x ? ' on' : '')} onClick=${() => setEq(x)}>${x || 'Jedes Gerät'}</button>`)}</div>
    <div>${list.length ? sections.map(([h, xs]) => html`${h && html`<h3 class="eyebrow lib-h">${h}</h3>`}${xs.map(x => { const has = have.includes(x.id); return html`<button class=${'lib-row' + (has ? ' has' : '')} key=${x.id} onClick=${() => (has ? onHave(x.id) : pick(x))}>
        <span><b style="font-weight:600">${x.name}</b><div class="tiny faint">${has ? 'Schon in dieser Einheit · ' : ''}${x.own ? 'Eigene Übung' : gLabel(x.group) + ' · ' + x.eq} · ${x.sets || 3}×${x.lo || 8}–${x.hi || 12}${x.sec ? ' s' : ''}</div></span>
        <span class="plus" aria-hidden="true">${has ? I.check : I.plus}</span></button>`; })}`)
      : html`<p class="small muted">Nichts gefunden. Leg die Übung unten selbst an.</p>`}</div>
    <div class="card flat stack" style="gap:10px"><b class="h3">Eigene Übung</b>
      <input id="lib-custom-name" class="inp" placeholder="Name, z. B. Zercher-Kniebeuge" value=${cn} onInput=${e => setCn(e.target.value)} />
      <div class="grid2">
        <label class="field"><span>Muskelgruppe</span><select id="lib-custom-group" class="inp" value=${cg} onChange=${e => setCg(e.target.value)}>${GROUPS_UI.map(x => html`<option value=${x}>${gLabel(x)}</option>`)}</select></label>
        <label class="field"><span>Gerät</span><select id="lib-custom-eq" class="inp" value=${ce} onChange=${e => setCe(e.target.value)}>${EQUIP.map(x => html`<option value=${x}>${x}</option>`)}</select></label>
      </div>
      <div class="field"><span>Art</span><div class="seg" role="group" aria-label="Art der Übung">${[['grund', 'Grundübung'], ['iso', 'Isolation']].map(([k, l]) => html`<button class=${typ === k ? 'on' : ''} aria-pressed=${typ === k ? 'true' : 'false'} onClick=${() => setCt(k)}>${l}</button>`)}</div></div>
      <button class="btn primary" disabled=${!cn.trim()} onClick=${addCustom}>Hinzufügen</button></div>
  </${Sheet}>`;
}

/* ---------- install help ---------- */
function InstallSheet({ onClose }) {
  const android = /android/i.test(navigator.userAgent);
  const blocks = [
    ['iPhone und iPad', ['Seite in Safari öffnen', 'Unten auf das Teilen-Symbol tippen (Quadrat mit Pfeil nach oben)', '„Zum Home-Bildschirm“ wählen und „Hinzufügen“ tippen']],
    ['Android', ['Seite in Chrome öffnen', 'Oben rechts auf ⋮ tippen', '„App installieren“ oder „Zum Startbildschirm hinzufügen“ wählen']],
    ['Computer', ['In Chrome oder Edge auf das Installieren-Symbol rechts in der Adressleiste klicken']]
  ];
  const order = isIOS ? [0, 1, 2] : android ? [1, 0, 2] : [2, 0, 1];
  return html`<${Sheet} onClose=${onClose} label="App installieren">
    <h2 class="h2">Auf den Homebildschirm</h2>
    <p class="small muted" style="margin:0">Danach startet Formkurve wie eine App, ohne Browserleiste und auch offline.</p>
    ${order.map(i => html`<div class="card flat stack" style="gap:8px"><b class="h3">${blocks[i][0]}</b>
      <ol class="steps-ol small">${blocks[i][1].map(x => html`<li>${x}</li>`)}</ol></div>`)}
    <button class="btn primary block" onClick=${onClose}>Verstanden</button>
  </${Sheet}>`;
}

/* ---------- log a past session ---------- */
function LogPickSheet({ sh, onClose }) {
  const ts = S.settings.templates;
  const [id, setId] = useState(() => { const w = S.settings.week[wIdx(parseDkey(sh.date || dkey(new Date())))] || []; return w[0] || (ts[0] && ts[0].id); });
  const [date, setDate] = useState(sh.date || dkey(new Date()));
  const done = sortedSessions().filter(s => s.date === date && s.tpl === id).length;
  return html`<${Sheet} onClose=${onClose} label="Einheit nachtragen">
    <h2 class="h2">Einheit nachtragen</h2>
    <p class="small muted" style="margin:0">Für Training, das schon vorbei ist. Ohne Timer; Uhrzeit und Dauer stellst du beim Speichern ein.</p>
    <div class="field"><span>Einheit</span><div class="chips">${ts.map(t => html`<button class=${'chip c t-' + t.color + (id === t.id ? ' on' : '')} aria-pressed=${id === t.id ? 'true' : 'false'} onClick=${() => setId(t.id)}><span class="disc sm"></span>${t.name}</button>`)}</div></div>
    <label class="field"><span>Datum</span><input id="log-date" type="date" class="inp" value=${date} max=${dkey(new Date())} onChange=${e => e.target.value && setDate(e.target.value)} /></label>
    ${done ? html`<p class="tiny faint" style="margin:0">An diesem Tag gibt es schon ${done === 1 ? 'eine' : done} ${tpl(id) ? tpl(id).name : ''}-Einheit. Eine zweite wird zusätzlich gespeichert.</p>` : null}
    <button class="btn primary block" disabled=${!id} onClick=${() => startSession(id, date, 'log')}>Weiter</button>
  </${Sheet}>`;
}


