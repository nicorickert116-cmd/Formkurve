/* ---------- history ---------- */
function HistoryView() {
  const [filter, setFilter] = useState('alle');
  const [open, setOpen] = useState(null);
  useEffect(() => { if (S.openId) { const id = S.openId; S.openId = null; setOpen(id); setTimeout(() => { const el = document.getElementById('h-' + id); el && el.scrollIntoView({ block: 'center' }); }, 60); } }, []);
  if (!S.loaded) return html`<div class="card empty"><p class="muted" style="margin:0">Deine Einheiten werden geladen …</p></div>`;
  const all = sortedSessions();
  const list = all.filter(s => filter === 'alle' || s.tpl === filter);
  const groups = [];
  for (const s of list) { const m = dkey(mondayOf(parseDkey(s.date))); let g = groups[groups.length - 1]; if (!g || g.key !== m) groups.push(g = { key: m, items: [] }); g.items.push(s); }
  return html`<div class="stack">
    <div class="row between" style="margin-top:4px"><h1 class="h1" style="font-size:40px">Verlauf</h1>
      <button class="btn sm" onClick=${() => { S.sheet = { type: 'logPick', date: dkey(new Date()) }; commit(); }}>${I.plus} Nachtragen</button></div>
    <div class="chips">
      <button class=${'chip' + (filter === 'alle' ? ' on' : '')} onClick=${() => setFilter('alle')}>Alle <span class="data tiny">${all.length}</span></button>
      ${S.settings.templates.map(t => html`<button class=${'chip c t-' + t.color + (filter === t.id ? ' on' : '')} onClick=${() => setFilter(t.id)}><span class="disc sm"></span>${t.name}</button>`)}
    </div>
    ${!list.length && html`<div class="card empty"><div class="h2">Noch nichts eingetragen</div>
      <p class="small muted" style="margin:0;max-width:34ch">Jede Einheit, die du abschließt, landet hier mit allen Sätzen, Runden und Kilometern.</p>
      <button class="btn primary" onClick=${() => { S.tab = 'heute'; commit(); }}>Zum heutigen Training</button></div>`}
    ${groups.map(g => {
      const d = parseDkey(g.key), e = addDays(d, 6);
      return html`<section class="stack" style="gap:8px" key=${g.key}>
        <div class="eyebrow row between"><span>${pad2(d.getDate())}.${pad2(d.getMonth() + 1)}.–${pad2(e.getDate())}.${pad2(e.getMonth() + 1)}.</span><span>${g.items.length} ${g.items.length === 1 ? 'Training' : 'Trainings'}</span></div>
        <div class="card" style="padding:4px 16px">
          ${g.items.map(s => html`<div id=${'h-' + s.id} key=${s.id}>
            <button class=${'li t-' + s.color} aria-expanded=${open === s.id ? 'true' : 'false'} onClick=${() => setOpen(open === s.id ? null : s.id)}>
              <span class="disc"></span><span class="grow"><b class="h3">${s.name}</b><div class="tiny faint">${dateShort(s.date)}${sessMinutes(s) ? ' · ' + sessMinutes(s) + ' min' : ''}</div></span>
              <span class=${'r hl' + (sessHighlight(s).good ? ' good' : '')}>${sessHighlight(s).main}</span></button>
            ${open === s.id && html`<${SessionDetail} s=${s} />`}
          </div>`)}
        </div></section>`;
    })}
  </div>`;
}
function SessionDetail({ s }) {
  const cmp = s.kind === 'kraft' ? compareSession(s) : [];
  return html`<div class=${'stack t-' + s.color} style="gap:10px;padding:2px 0 16px">
    ${s.kind === 'kraft' && html`<table><tbody>${s.ex.map((e, i) => { const c = cmp.find(x => x.name === e.name); return html`<tr><td style="white-space:normal;padding-left:0">${e.name}${e.sets.some(x => x.pr) ? html` <span class="pr">Rekord</span>` : ''}${c && c.kind === 'up' ? html`<div class="tiny good">▲ ${c.text}</div>` : null}</td>
      <td class="n" style="white-space:normal;padding-right:0">${e.sets.map(x => fmtSet(e.bw, x, true, isSec(e))).join('  ')}</td></tr>`; })}</tbody></table>`}
    ${s.kind === 'boxen' && html`<div class="meta"><span>${s.box.art}</span><span><b>${s.box.rounds} × ${fmtDur(s.box.round)}</b></span><span>Pause <b>${fmtDur(s.box.rest)}</b></span></div>`}
    ${s.kind === 'lauf' && html`<div class="meta"><span>${s.run.act || 'Laufen'} · ${s.run.art}</span><span><b>${fmt1(s.run.km)} km</b></span><span><b>${fmtDur(s.run.sec)}</b></span><span><b>${cardioRate(s.run).main}</b> ${cardioRate(s.run).unit}</span>${s.run.hr ? html`<span><b>${s.run.hr}</b> bpm</span>` : null}</div>`}
    ${s.kind === 'lauf' && s.run.track && html`<${RouteSvg} pts=${s.run.track} h=${150} /><${SplitsTable} splits=${s.run.splits} act=${s.run.act || 'Laufen'} />`}
    ${s.note && html`<p class="small muted" style="margin:0;white-space:pre-wrap">${s.note}</p>`}
    <div class="row wrap" style="gap:8px"><button class="btn sm" onClick=${() => editSession(s.id)}>Bearbeiten</button>
      <${Confirm} label="Löschen" yes="Endgültig löschen" onYes=${() => deleteSession(s.id)} /></div>
  </div>`;
}

/* ---------- charts ---------- */
function useWidth() {
  const ref = useRef(null); const [w, setW] = useState(340);
  useEffect(() => {
    const el = ref.current; if (!el) return;
    const upd = () => setW(Math.max(240, Math.round(el.getBoundingClientRect().width)));
    upd(); let ro = null;
    try { ro = new ResizeObserver(upd); ro.observe(el); } catch (e) { window.addEventListener('resize', upd); }
    return () => { if (ro) ro.disconnect(); else window.removeEventListener('resize', upd); };
  }, []);
  return [ref, w];
}
function niceStep(span, n) { const raw = span / n, mag = Math.pow(10, Math.floor(Math.log10(raw))), f = raw / mag; return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * mag; }
function ticksFor(lo, hi, n = 4) { if (!(hi > lo)) hi = lo + 1; const st = niceStep(hi - lo, n), t = []; for (let v = Math.floor(lo / st) * st; v <= hi + st * 0.999; v += st) t.push(round2(v)); return t; }
const topRounded = (x, y, w, h, r) => { r = Math.min(r, w / 2, h); return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`; };
const COLOR_NAMES = { push: 'Rot', pull: 'Blau', box: 'Gold', run: 'Petrol' };
function colorName(c) { const n = S.settings.templates.filter(t => t.color === c).map(t => t.name); return n.length ? n.join(' / ') : COLOR_NAMES[c]; }

function Columns({ cols, keys, fmt = v => fmt1(v), unit = '', h = 170, label }) {
  const [ref, w] = useWidth(); const [hi, setHi] = useState(null);
  const L = 30, R = 6, T = 16, B = 22, pw = w - L - R, ph = h - T - B, n = cols.length;
  const max = Math.max(0, ...cols.map(c => c.total)), ist = fmt === fmtInt ? Math.max(1, Math.ceil((max || 1) / 3)) : 0;
  const ticks = ist ? Array.from({ length: Math.ceil((max || 1) / ist) + 1 }, (_, i) => i * ist) : ticksFor(0, max || 1, 3); const top = ticks[ticks.length - 1];
  const band = pw / n, bw = Math.max(3, Math.min(24, band * 0.64)), y = v => T + ph - (v / top) * ph;
  const every = Math.max(1, Math.ceil(n / Math.max(1, Math.floor(pw / 48))));
  const pick = ev => { const r = ref.current.getBoundingClientRect(); const i = Math.floor((ev.clientX - r.left - L) / band); setHi(i >= 0 && i < n ? i : null); };
  const tipX = hi == null ? 0 : Math.min(Math.max(L + band * hi + band / 2, 70), w - 70);
  return html`<div class="chart" ref=${ref}>
    <svg width=${w} height=${h} viewBox=${`0 0 ${w} ${h}`} role="img" aria-label=${label} tabindex="0"
      onPointerMove=${pick} onPointerDown=${pick} onPointerLeave=${() => setHi(null)} onBlur=${() => setHi(null)}
      onKeyDown=${e => { if (e.key === 'ArrowRight') setHi(Math.min(n - 1, (hi == null ? -1 : hi) + 1)); if (e.key === 'ArrowLeft') setHi(Math.max(0, (hi == null ? n : hi) - 1)); }}>
      ${ticks.map(t => html`<g><line class="grid" x1=${L} x2=${w - R} y1=${y(t)} y2=${y(t)}/><text x=${L - 6} y=${y(t) + 3.5} text-anchor="end">${fmt(t)}</text></g>`)}
      ${cols.map((c, i) => {
        const x = L + band * i + (band - bw) / 2; let acc = 0; const segs = keys.filter(k => c.parts[k] > 0); const out = [];
        segs.forEach((k, j) => {
          const v = c.parts[k], y1 = y(acc + v), y0 = y(acc), gap = j > 0 ? 2 : 0, hh = Math.max(0, y0 - y1 - gap);
          out.push(j === segs.length - 1 ? html`<path d=${topRounded(x, y1, bw, hh, 4)} fill=${'var(--' + k + ')'}/>` : html`<rect x=${x} y=${y1} width=${bw} height=${hh} fill=${'var(--' + k + ')'}/>`);
          acc += v;
        });
        return html`<g opacity=${hi == null || hi === i ? 1 : 0.45}>${out}${i % every === (n - 1) % every ? html`<text x=${x + bw / 2} y=${h - 6} text-anchor="middle">${c.label}</text>` : null}</g>`;
      })}
      <line class="axis" x1=${L} x2=${w - R} y1=${T + ph} y2=${T + ph}/>
    </svg>
    ${hi != null && cols[hi] && html`<div class="tip" style=${`left:${tipX}px`}>
      <div class="tiny" style="opacity:.75">${cols[hi].tip}</div>
      ${keys.filter(k => cols[hi].parts[k] > 0).map(k => html`<div class=${'t-' + k}><span class="k"></span><b>${fmt(cols[hi].parts[k])}${unit}</b> ${keys.length > 1 ? colorName(k) : ''}</div>`)}
      ${keys.length > 1 || !cols[hi].total ? html`<div class="tiny">${cols[hi].total ? 'Summe ' : ''}<b>${fmt(cols[hi].total)}${unit}</b></div>` : null}
    </div>`}
  </div>`;
}
function LineChart({ pts, color, fmt = fmt1, unit = '', h = 190, label, setLabel }) {
  const [ref, w] = useWidth(); const [hi, setHi] = useState(null);
  const L = setLabel ? 10 : 36, R = setLabel ? 78 : 54, T = 14, B = 22, pw = w - L - R, ph = h - T - B;
  const xs = pts.map(p => parseDkey(p.date).getTime()), x0 = Math.min(...xs), x1 = Math.max(...xs);
  const ys = pts.map(p => p.y), mn = Math.min(...ys), mx = Math.max(...ys);
  const ticks = ticksFor(mn - (mx - mn) * 0.15 - 0.5, mx + (mx - mn) * 0.1 + 0.5, 3); const lo = ticks[0], top = ticks[ticks.length - 1];
  const X = t => (x1 === x0 ? L + pw / 2 : L + ((t - x0) / (x1 - x0)) * pw), Y = v => T + ph - ((v - lo) / (top - lo)) * ph;
  const P = pts.map((p, i) => [X(xs[i]), Y(p.y)]);
  const line = P.map((q, i) => (i ? 'L' : 'M') + q[0].toFixed(1) + ',' + q[1].toFixed(1)).join('');
  const area = P.length > 1 ? line + `L${P[P.length - 1][0]},${T + ph}L${P[0][0]},${T + ph}Z` : '';
  const pick = ev => { const r = ref.current.getBoundingClientRect(), px = ev.clientX - r.left; let b = 0, bd = 1e9; P.forEach((q, i) => { const d = Math.abs(q[0] - px); if (d < bd) { bd = d; b = i; } }); setHi(b); };
  const last = P[P.length - 1], lp = pts[pts.length - 1];
  const fd = k => { const d = parseDkey(k); return pad2(d.getDate()) + '.' + pad2(d.getMonth() + 1) + '.'; };
  return html`<div class=${'chart t-' + color} ref=${ref}>
    <svg width=${w} height=${h} viewBox=${`0 0 ${w} ${h}`} role="img" aria-label=${label} tabindex="0"
      onPointerMove=${pick} onPointerDown=${pick} onPointerLeave=${() => setHi(null)} onBlur=${() => setHi(null)}
      onKeyDown=${e => { if (e.key === 'ArrowRight') setHi(Math.min(P.length - 1, (hi == null ? -1 : hi) + 1)); if (e.key === 'ArrowLeft') setHi(Math.max(0, (hi == null ? P.length : hi) - 1)); }}>
      ${ticks.map(t => html`<g><line class="grid" x1=${L} x2=${w - R + 8} y1=${Y(t)} y2=${Y(t)}/>${setLabel ? null : html`<text x=${L - 6} y=${Y(t) + 3.5} text-anchor="end">${fmtInt(t)}</text>`}</g>`)}
      ${area && html`<path d=${area} fill="var(--c)" fill-opacity="0.1"/>`}
      <path d=${line} fill="none" stroke="var(--c)" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>
      ${P.length <= 24 && P.slice(0, -1).map(q => html`<circle cx=${q[0]} cy=${q[1]} r="3" fill="var(--c)" stroke="var(--surface)" stroke-width="2"/>`)}
      <circle cx=${last[0]} cy=${last[1]} r="5" fill="var(--c)" stroke="var(--surface)" stroke-width="2"/>
      <text class="lbl" x=${last[0] + 9} y=${last[1] + 4}>${setLabel ? setLabel(lp) : fmt(lp.y) + unit}</text>
      <text x=${L} y=${h - 6} text-anchor="start">${fd(pts[0].date)}</text>
      ${pts.length > 1 && html`<text x=${w - R} y=${h - 6} text-anchor="end">${fd(lp.date)}</text>`}
      ${hi != null && html`<line x1=${P[hi][0]} x2=${P[hi][0]} y1=${T} y2=${T + ph} stroke="var(--ink-3)" stroke-width="1"/><circle cx=${P[hi][0]} cy=${P[hi][1]} r="5" fill="var(--c)" stroke="var(--surface)" stroke-width="2"/>`}
    </svg>
    ${hi != null && html`<div class="tip" style=${`left:${Math.min(Math.max(P[hi][0], 70), w - 70)}px`}>
      <div class="tiny" style="opacity:.75">${dateShort(pts[hi].date)}</div>
      ${setLabel ? html`<div><span class="k"></span><b>${setLabel(pts[hi])}</b> bester Satz</div>` : html`<div><span class="k"></span><b>${fmt(pts[hi].y)}${unit}</b></div>`}
    </div>`}
  </div>`;
}
function Legend({ keys }) { return html`<div class="legend">${keys.map(k => html`<span class=${'t-' + k}><i></i>${colorName(k)}</span>`)}</div>`; }

/* ---------- Formkurve: Gesamtkraft bisher (durchgezogen), Prognose (gestrichelt mit Bereich), Trainingsspur darunter ---------- */
const PAST_SHARE = 0.64; // Zeitachse in zwei Teilen: Vergangenheit bis „heute“, danach die 8 Wochen Prognose
function FormChart({ pts, fc, from, rug, h = 206, label }) {
  const [ref, w] = useWidth(); const [hi, setHi] = useState(null);
  const now = new Date(), today = dkey(now), DAY = 86400000;
  let vis = pts.filter(p => p.date >= from);
  const before = pts.filter(p => p.date < from);
  if (before.length) vis = [{ date: from, y: before[before.length - 1].y, edge: true }, ...vis];
  const first = vis.length ? vis[0].date : today;
  const x0K = dkey(new Date(Math.min(parseDkey(dkey(addDays(now, -14))).getTime(), Math.max(parseDkey(from).getTime(), addDays(parseDkey(first), -3).getTime()))));
  const endK = fc && fc.ok ? fc.endK : dkey(addDays(now, FC_WEEKS * 7));
  const t0 = parseDkey(x0K).getTime(), tT = parseDkey(today).getTime(), t1 = Math.max(parseDkey(endK).getTime(), tT + 7 * DAY);
  const L = 2, R = 2, T = 24, B = 46, pw = w - L - R, ph = h - T - B, xMid = L + pw * PAST_SHARE;
  const X = k => { const t = typeof k === 'number' ? k : parseDkey(k).getTime(); return t <= tT ? L + ((t - t0) / Math.max(DAY, tT - t0)) * pw * PAST_SHARE : xMid + ((t - tT) / Math.max(DAY, t1 - tT)) * pw * (1 - PAST_SHARE); };
  const fcs = fc && fc.ok ? Array.from({ length: 17 }, (_, i) => { const wk = i / 2, v = fc.at(wk); return { t: parseDkey(fc.lastK).getTime() + wk * 7 * DAY, ...v }; }) : [];
  const ys = [...vis.map(p => p.y), ...fcs.flatMap(p => [p.lo, p.hi]), 100];
  let mn = Math.min(...ys), mx = Math.max(...ys); const pad = Math.max(1.6, (mx - mn) * 0.14); mn -= pad; mx += pad;
  const Y = v => T + ph - ((v - mn) / (mx - mn)) * ph;
  const P = vis.map(p => [X(p.date), Y(p.y)]), last = P[P.length - 1], lp = vis[vis.length - 1];
  const line = P.map((q, i) => (i ? 'L' : 'M') + q[0].toFixed(1) + ',' + q[1].toFixed(1)).join('');
  let len = 0; for (let i = 1; i < P.length; i++) len += Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]);
  const area = P.length > 2 ? line + `L${last[0].toFixed(1)},${T + ph}L${P[0][0].toFixed(1)},${T + ph}Z` : '';
  const cone = fcs.length ? 'M' + fcs.map(p => X(p.t).toFixed(1) + ',' + Y(p.hi).toFixed(1)).join('L') + 'L' + fcs.slice().reverse().map(p => X(p.t).toFixed(1) + ',' + Y(p.lo).toFixed(1)).join('L') + 'Z' : '';
  const mid = fcs.length ? 'M' + fcs.map(p => X(p.t).toFixed(1) + ',' + Y(p.y).toFixed(1)).join('L') : '';
  const fe = fcs[fcs.length - 1];
  const pct = v => (v >= 100 ? '+' : '−') + fmt1(Math.abs(v - 100)) + ' %';
  const fd = k => { const d = parseDkey(k); return d.getDate() + '.' + (d.getMonth() + 1) + '.'; };
  const rugY = T + ph + 8, byDay = {}, tw = Math.max(2, Math.min(6, (pw * PAST_SHARE) / Math.max(1, (tT - t0) / DAY) - 1));
  (rug || []).forEach(s => { if (s.date >= x0K && s.date <= today) (byDay[s.date] = byDay[s.date] || []).push(s); });
  const real = vis.filter(p => !p.edge);
  const pick = ev => { const r = ref.current.getBoundingClientRect(), px = ev.clientX - r.left; let b = null, bd = 28; real.forEach((p, i) => { const d = Math.abs(X(p.date) - px); if (d < bd) { bd = d; b = i; } }); setHi(b); };
  const hp = hi != null ? real[hi] : null;
  return html`<div class="chart fk-chart" ref=${ref} onPointerLeave=${() => setHi(null)}>
    <svg width=${w} height=${h} viewBox=${`0 0 ${w} ${h}`} role="img" aria-label=${label} tabindex="0"
      onPointerMove=${pick} onPointerDown=${pick} onBlur=${() => setHi(null)}
      onKeyDown=${e => { if (e.key === 'ArrowRight') setHi(Math.min(real.length - 1, (hi == null ? -1 : hi) + 1)); if (e.key === 'ArrowLeft') setHi(Math.max(0, (hi == null ? real.length : hi) - 1)); }}>
      <rect class="fk-future" x=${xMid} y=${T - 22} width=${w - R - xMid} height=${ph + 22} rx="10"/>
      <line class="fk-base" x1=${L} x2=${w - R} y1=${Y(100)} y2=${Y(100)}/>
      <text class="fk-axis" x=${L + 2} y=${Y(100) + 14}>Start</text>
      <line class="fk-today" x1=${xMid} x2=${xMid} y1=${T - 22} y2=${T + ph}/>
      ${cone && html`<path class="fk-cone" d=${cone}/>`}
      ${mid && html`<path class="fk-mid" d=${mid}/>`}
      ${area && html`<path class="fk-area" d=${area}/>`}
      ${P.length > 1 && html`<path class="fk-line" d=${line} style=${'--len:' + Math.ceil(len + 2)}/>`}
      ${!fcs.length && last && html`<line class="fk-mid" x1=${last[0]} x2=${w - R - 6} y1=${last[1]} y2=${last[1]}/>`}
      ${fe && html`<circle cx=${X(fcs[fcs.length - 1].t)} cy=${Y(fe.y)} r="4" class="fk-goal"/>`}
      ${last && html`<circle cx=${last[0]} cy=${last[1]} r="5.5" class="fk-dot"/>`}
      ${Object.entries(byDay).map(([k, ss]) => ss.slice(0, 2).map((s, i) => html`<rect x=${X(k) - tw / 2} y=${rugY + i * 7} width=${tw} height="5" rx="1.5" style=${'fill:var(--' + s.color + ')'}/>`))}
      <text class="fk-axis" x=${L} y=${h - 6}>${fd(x0K)}</text>
      <text class="fk-axis strong" x=${xMid} y=${h - 6} text-anchor="middle">heute</text>
      <text class="fk-axis" x=${w - R} y=${h - 6} text-anchor="end">${fd(endK)}</text>
      ${hp && html`<line x1=${X(hp.date)} x2=${X(hp.date)} y1=${T - 22} y2=${T + ph} class="fk-hair"/><circle cx=${X(hp.date)} cy=${Y(hp.y)} r="5" class="fk-dot"/>`}
    </svg>
    ${hp && html`<div class="tip" style=${`left:${Math.min(Math.max(X(hp.date), 80), w - 80)}px;top:${Math.max(0, Y(hp.y) - 70)}px`}>
      <div class="tiny" style="opacity:.75">${dateShort(hp.date)}</div><div><b>${pct(hp.y)}</b> seit Start</div>
      ${(byDay[hp.date] || []).map(s => html`<div class="tiny">${s.name}</div>`)}</div>`}
  </div>`;
}
/* Mini-Kurve pro Übung: letzte Trainings, gestrichelt weiter bis zum Ziel in 8 Wochen */
function Spark({ pts, fc, w = 76, h = 30 }) {
  const ps = pts.slice(-8); if (!ps.length) return html`<span></span>`;
  const fy = fc && fc.ok && fc.r > 0 ? fc.at(FC_WEEKS).y : null;
  const vals = ps.map(p => p.y).concat(fy != null ? [fy] : []);
  const mn = Math.min(...vals), mx = Math.max(...vals), span = mx - mn || 1, n = ps.length, pastW = fy != null ? w * 0.7 : w - 6;
  const X = i => 3 + (n === 1 ? pastW / 2 : (i / (n - 1)) * (pastW - 3)), Y = v => h - 4 - ((v - mn) / span) * (h - 8);
  const line = ps.map((p, i) => (i ? 'L' : 'M') + X(i).toFixed(1) + ',' + Y(p.y).toFixed(1)).join('');
  const lx = X(n - 1), ly = Y(ps[n - 1].y);
  return html`<svg class="spark" width=${w} height=${h} viewBox=${`0 0 ${w} ${h}`} aria-hidden="true">
    ${n > 1 && html`<path d=${line} class="sp-line"/>`}
    ${fy != null && html`<path d=${`M${lx.toFixed(1)},${ly.toFixed(1)}L${w - 3},${Y(fy).toFixed(1)}`} class="sp-fc"/><circle cx=${w - 3} cy=${Y(fy)} r="2.2" class="sp-goal"/>`}
    <circle cx=${lx} cy=${ly} r="2.8" class="sp-dot"/></svg>`;
}
/* Wochenring: ein Segment pro geplantem Training, erledigte in ihrer Farbe */
function WeekRing({ done, planned, size = 84 }) {
  const N = Math.max(planned, done.length, 1), r = size / 2 - 7, c = 2 * Math.PI * r, gap = N > 1 ? 6 : 0, seg = c / N - gap;
  return html`<svg class="ring" width=${size} height=${size} viewBox=${`0 0 ${size} ${size}`} role="img" aria-label=${done.length + ' von ' + planned + ' Trainings geschafft'}>
    <g transform=${`rotate(-90 ${size / 2} ${size / 2})`}>${Array.from({ length: N }, (_, i) => html`<circle cx=${size / 2} cy=${size / 2} r=${r} fill="none" stroke-width="9" stroke-linecap="round"
      style=${'stroke:' + (i < done.length ? 'var(--' + done[i] + ')' : 'var(--line)')} stroke-dasharray=${`${Math.max(0.01, seg - 9 + (N > 1 ? 0 : 9))} ${c}`} stroke-dashoffset=${-(i * c) / N - (N > 1 ? 4.5 : 0)}/>`)}</g>
    <text x="50%" y="50%" dy="0.36em" text-anchor="middle" class="ring-n">${done.length}<tspan class="ring-of">/${planned}</tspan></text></svg>`;
}
/* Monatskalender: erledigt = gefüllter Kreis in der Farbe der Einheit, geplant = gestrichelter Kreis mit Uhrzeit */
function MonthCal({ onPick }) {
  const [off, setOff] = useState(0);
  const now = new Date(), today = dkey(now), m0 = new Date(now.getFullYear(), now.getMonth() + off, 1);
  const lead = wIdx(m0), days = new Date(m0.getFullYear(), m0.getMonth() + 1, 0).getDate();
  const byDay = {}; sortedSessions().forEach(s => { if (s.date.slice(0, 7) === dkey(m0).slice(0, 7)) (byDay[s.date] = byDay[s.date] || []).push(s); });
  const cells = [];
  for (let i = 0; i < lead; i++) cells.push(html`<span></span>`);
  for (let d = 1; d <= days; d++) {
    const k = dkey(new Date(m0.getFullYear(), m0.getMonth(), d)), ss = byDay[k] || [];
    const open = k >= today ? planFor(k).filter(x => !ss.some(s => s.tpl === x.t.id)) : [];
    const fill = ss.length === 1 ? `var(--${ss[0].color})` : ss.length > 1 ? `conic-gradient(var(--${ss[0].color}) 0 50%, var(--${ss[1].color}) 0 100%)` : null;
    const ring = !ss.length && open.length ? `var(--${open[0].t.color})` : null;
    const lab = [ss.map(s => s.name + ' erledigt').join(', '), open.map(x => x.t.name + (x.time ? ' um ' + x.time : '') + ' geplant').join(', ')].filter(Boolean).join('; ');
    cells.push(html`<button class=${'cal-d' + (k === today ? ' today' : '') + (k < today ? ' past' : '')} onClick=${() => onPick(k)} aria-label=${dateLong(parseDkey(k)) + (lab ? ': ' + lab : '')}>
      <span class=${'cal-n' + (fill ? ' done t-' + ss[0].color : '') + (ring ? ' plan' : '')} style=${fill ? 'background:' + fill : ring ? '--rc:' + ring : ''}>${d}</span>
      <span class="cal-t">${ss.length > 1 ? '' : !ss.length && open[0] && open[0].time ? open[0].time : ''}</span></button>`);
  }
  return html`<div class="cal">
    <div class="row between" style="margin-bottom:8px"><h2 class="h3">${MON_L[m0.getMonth()]} ${m0.getFullYear()}</h2>
      <div class="row" style="gap:2px"><button class="iconbtn" aria-label="Vorheriger Monat" onClick=${() => setOff(off - 1)}><span style="display:inline-grid;transform:rotate(90deg)">${I.down}</span></button>
        ${off !== 0 && html`<button class="btn sm ghost" onClick=${() => setOff(0)}>Heute</button>`}
        <button class="iconbtn" aria-label="Nächster Monat" onClick=${() => setOff(off + 1)}><span style="display:inline-grid;transform:rotate(-90deg)">${I.down}</span></button></div></div>
    <div class="cal-g cal-h" aria-hidden="true">${DAY_S.map(x => html`<span>${x}</span>`)}</div>
    <div class="cal-g">${cells}</div>
  </div>`;
}


