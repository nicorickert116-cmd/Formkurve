const { html, render, useState, useEffect, useRef, useMemo } = htmPreact;

/* ---------- helpers ---------- */
const pad2 = n => String(n).padStart(2, '0');
const uid = (p = '') => p + Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
const clone = o => (o == null ? o : JSON.parse(JSON.stringify(o)));
const round2 = x => Math.round(x * 100) / 100;
const DAY_S = ['Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So'];
const DAY_L = ['Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag', 'Samstag', 'Sonntag'];
const MON_L = ['Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember'];
const wIdx = d => (d.getDay() + 6) % 7; // Mo=0 … So=6
function dkey(d) { return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate()); }
function parseDkey(k) { const [y, m, d] = String(k).split('-').map(Number); return new Date(y, (m || 1) - 1, d || 1); }
function addDays(d, n) { const x = new Date(d.getFullYear(), d.getMonth(), d.getDate()); x.setDate(x.getDate() + n); return x; }
function mondayOf(d) { return addDays(d, -wIdx(d)); }
function isoWeek(d) {
  const t = new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()));
  const day = t.getUTCDay() || 7; t.setUTCDate(t.getUTCDate() + 4 - day);
  const y0 = new Date(Date.UTC(t.getUTCFullYear(), 0, 1));
  return Math.ceil(((t - y0) / 86400000 + 1) / 7);
}
const nfKg = new Intl.NumberFormat('de-DE', { maximumFractionDigits: 2 });
const nfInt = new Intl.NumberFormat('de-DE', { maximumFractionDigits: 0 });
const nf1 = new Intl.NumberFormat('de-DE', { maximumFractionDigits: 1, minimumFractionDigits: 0 });
const fmtKg = n => (n == null || isNaN(n) ? '–' : nfKg.format(round2(n)));
const fmtInt = n => nfInt.format(Math.round(n || 0));
const fmt1 = n => nf1.format(Math.round((n || 0) * 10) / 10);
function parseNum(s) {
  if (s == null) return null;
  s = String(s).trim().replace(',', '.');
  if (s === '' || s === '.' || s === '-') return null;
  const n = Number(s); return isFinite(n) ? n : null;
}
function fmtDur(sec) {
  sec = Math.max(0, Math.round(sec || 0));
  const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
  return h ? h + ':' + pad2(m) + ':' + pad2(s) : m + ':' + pad2(s);
}
function fmtMin(sec) { const m = Math.round((sec || 0) / 60); return m >= 60 ? Math.floor(m / 60) + ' h ' + pad2(m % 60) + ' min' : m + ' min'; }
function parseDur(str) {
  if (str == null) return null;
  const p = String(str).trim().replace(/[.,]/g, ':').split(':');
  if (!p.length || p.some(x => x.trim() === '' || isNaN(Number(x)))) return null;
  const n = p.map(Number);
  if (n.length === 1) return Math.round(n[0] * 60);
  if (n.length === 2) return n[0] * 60 + n[1];
  if (n.length === 3) return n[0] * 3600 + n[1] * 60 + n[2];
  return null;
}
function paceSec(km, sec) { return km > 0 && sec > 0 ? sec / km : null; }
function fmtPace(p) { if (!p) return '–'; const s = Math.round(p); return Math.floor(s / 60) + ':' + pad2(s % 60); }
function dateShort(k) { const d = parseDkey(k); return DAY_S[wIdx(d)] + ', ' + pad2(d.getDate()) + '.' + pad2(d.getMonth() + 1) + '.'; }
function dateLong(d) { return DAY_L[wIdx(d)] + ', ' + d.getDate() + '. ' + MON_L[d.getMonth()]; }

/* ---------- training logic ---------- */
const PLATES = [25, 20, 15, 10, 5, 2.5, 1.25];
const PLATE_STYLE = { 25: ['#D93A2B', '#fff', 100], 20: ['#2563D9', '#fff', 100], 15: ['#E8B400', '#17130A', 100], 10: ['#1F9D55', '#fff', 100], 5: ['#F4F5F7', '#17130A', 74], 2.5: ['#D93A2B', '#fff', 60], 1.25: ['#9AA3AE', '#17130A', 52] };
function e1rm(w, r) { if (!(w > 0) || !(r > 0)) return 0; return r === 1 ? w : w * (1 + r / 30); }
function plateCalc(total, bar) {
  const side = round2((total - bar) / 2);
  if (!(total > 0) || side < 0) return { ok: false, side: [], rest: null, under: true };
  const out = []; let rem = side;
  for (const p of PLATES) { while (rem >= p - 1e-9) { out.push(p); rem = round2(rem - p); } }
  return { ok: rem < 1e-9, side: out, rest: rem, perSide: side };
}
/* double progression: last = done sets of the last session [{w,r}] */
function suggest(cfg, last) {
  const N = Math.max(1, cfg.sets || 1), U = RU(cfg), step = isSec(cfg) ? 5 : 1;
  if (!last || !last.length) {
    const w = cfg.start != null ? cfg.start : (cfg.bw ? 0 : null);
    return { mode: 'new', w, reps: Array(N).fill(cfg.lo),
      text: cfg.bw ? `Erstes Mal: Körpergewicht, Ziel ${cfg.lo}–${cfg.hi} ${U}`
        : w != null ? `Start mit ${fmtKg(w)} kg, Ziel ${cfg.lo}–${cfg.hi} ${U}`
        : `Erstes Mal: Gewicht wählen, mit dem du ${cfg.lo}–${cfg.hi} saubere ${U} schaffst` };
  }
  const W = Math.max(...last.map(s => s.w || 0));
  const atW = last.filter(s => (s.w || 0) === W);
  const top = last.filter(s => (s.w || 0) >= W && s.r >= cfg.hi).length;
  const wl = w => (cfg.bw ? (w > 0 ? '+' + fmtKg(w) + ' kg' : 'Körpergewicht') : fmtKg(w) + ' kg');
  if (top >= N) {
    const nw = round2(W + (cfg.inc || 2.5));
    return { mode: 'up', w: nw, prevW: W, reps: Array(N).fill(cfg.lo), text: `Mehr Gewicht: ${wl(W)} → ${wl(nw)}. Ziel ${cfg.lo} ${U}` };
  }
  const best = Math.max(...atW.map(s => s.r || 0));
  if (best < cfg.lo) return { mode: 'low', w: W, reps: Array(N).fill(cfg.lo), text: `${wl(W)} bleiben, Ziel ${cfg.lo} ${U}` };
  const reps = []; for (let i = 0; i < N; i++) { const s = atW[i]; reps.push(s ? Math.min(cfg.hi, (s.r || 0) + step) : cfg.lo); }
  const same = reps.every(r => r === reps[0]);
  return { mode: 'hold', w: W, reps, text: `${wl(W)} · Ziel ${same ? reps[0] : reps.join(' / ')} ${U}${reps.every(r => r >= cfg.hi) ? ' Schaffst du das, gibt es nächstes Mal mehr Gewicht.' : ''}` };
}



