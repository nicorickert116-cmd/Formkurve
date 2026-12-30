#!/usr/bin/env python3
"""Datentest: Bleiben Nicos Daten beim Update erhalten? Vor JEDEM Push auf main laufen lassen.

    python3 werkzeug/datentest.py                    alte Version = origin/main (das, was gerade live ist)
    python3 werkzeug/datentest.py --alt <commit>     andere alte Version, geht auch mehrfach
    python3 werkzeug/datentest.py --browser webkit   Safari-Technik (läuft bei GitHub, siehe CLAUDE.md)
    python3 werkzeug/datentest.py --bilder <ordner>  Bildschirmfotos der neuen Version zum Ansehen

Geprüft wird in einem echten Browser im iPhone-Format:
  1. Update: Daten in der alten Version anlegen, neue Version laden, Speicher vorher/nachher vergleichen
  2. Uralte Daten: Format der ersten Version, dem viele heutige Felder fehlen
  3. Ersatzspeicher: Browser ohne IndexedDB (Daten in localStorage)
Dazu: Übungs-IDs, laufendes Training, Backup hin und zurück, alle Tabs, Start ohne Internet, Fehlermeldungen.
Neue Felder in den Daten sind erlaubt, fehlende oder veränderte alte Werte nicht.
Ende mit 0 = alles gut, 1 = nicht hochladen.

Neues Feld oder neue Datenart in der App? Dann hier in ANLEGEN mit aufnehmen.
"""
import argparse, functools, http.server, io, json, pathlib, re, shutil, subprocess, sys, tarfile, tempfile, threading
from playwright.sync_api import sync_playwright

REPO = pathlib.Path(__file__).resolve().parent.parent
FEHLER = []


def ok(gut, text, details=None):
    print(('  ok      ' if gut else '  FEHLER  ') + text, flush=True)
    if not gut:
        FEHLER.append(text)
        for d in (details or [])[:12]:
            print('            ' + str(d)[:300])
    return gut


# ---------- Vergleich ----------
def verluste(alt, neu, pfad='', egal=()):
    """Alles, was in alt steht und in neu fehlt oder anders ist. Zusätzliche Felder in neu zählen nicht."""
    if pfad.rsplit('.', 1)[-1] in egal:
        return []
    if isinstance(alt, dict):
        if not isinstance(neu, dict):
            return [f'{pfad}: weg']
        out = []
        for k, v in alt.items():
            if k in neu:
                out += verluste(v, neu[k], f'{pfad}.{k}', egal)
            elif v is not None and k not in egal:
                out.append(f'{pfad}.{k}: fehlt, war {json.dumps(v, ensure_ascii=False)}')
        return out
    if isinstance(alt, list):
        if not isinstance(neu, list) or len(alt) != len(neu):
            return [f'{pfad}: Anzahl {len(alt)} → {len(neu) if isinstance(neu, list) else "weg"}']
        return [x for i, v in enumerate(alt) for x in verluste(v, neu[i], f'{pfad}[{i}]', egal)]
    return [] if alt == neu else [f'{pfad}: {json.dumps(alt, ensure_ascii=False)} → {json.dumps(neu, ensure_ascii=False)}']


# ---------- Code, der im Browser läuft ----------
# Liest den Speicher direkt aus, ohne die Funktionen der App
ROH = """async () => {
  const ls = k => JSON.parse(localStorage.getItem('formkurve.' + k));
  if (!window.indexedDB) return { settings: ls('settings'), active: ls('active'), meta: ls('meta'), sessions: ls('sessions') || {} };
  const db = await new Promise((g, b) => { const r = indexedDB.open('formkurve'); r.onsuccess = () => g(r.result); r.onerror = () => b(r.error); });
  const q = (st, f) => new Promise((g, b) => { const r = f(db.transaction(st, 'readonly').objectStore(st)); r.onsuccess = () => g(r.result === undefined ? null : r.result); r.onerror = () => b(r.error); });
  const [settings, active, meta, list] = await Promise.all([q('kv', s => s.get('settings')), q('kv', s => s.get('active')), q('kv', s => s.get('meta')), q('sessions', s => s.getAll())]);
  db.close(); const sessions = {}; list.forEach(x => { sessions[x.id] = x; });
  return { settings, active, meta, sessions };
}"""

# Legt in der alten Version Daten an, möglichst mit den Funktionen der App selbst
ANLEGEN = """async () => {
  const st = buildPlan({ preset: 'pp', legs: true, kampf: true, cardio: true, act: 'Laufen', bw: 81 });
  const kraft = st.templates.filter(t => t.kind === 'kraft'), box = st.templates.find(t => t.kind === 'boxen'), lauf = st.templates.find(t => t.kind === 'lauf');
  // Dinge, die Nico selbst einstellt
  kraft[0].name = 'Push Maschinen'; kraft[0].focus = 'Mein eigener Text';
  const e0 = kraft[0].exercises[0]; Object.assign(e0, { sets: 5, lo: 6, hi: 9, inc: 1.25, rest: 200, restManual: true, start: 42.5 });
  kraft[0].exercises[1].amrap = true; kraft[0].exercises.reverse();
  kraft[1].exercises.push({ id: 'ex_eigene1', name: 'Eigene Übung Ä/ß „Test“', group: 'Rücken', sets: 3, lo: 8, hi: 12, inc: 2.5, rest: 105, restManual: true, typ: 'iso', uni: true });
  ['klimmzuege', 'kh_rudern', 'plank'].forEach(id => { const x = exFromLib(id); if (x && !kraft[1].exercises.some(y => y.id === id)) kraft[1].exercises.push(x); });
  Object.assign(box.box, { rounds: 7, round: 150, rest: 45 });
  Object.assign(st.prefs, { theme: 'light', bar: 15, restStyle: Object.keys(REST_STYLES).pop(), voice: true, carryW: false, remind: 45, vibrate: false });
  st.week = [[kraft[0].id], [kraft[1].id], [box.id], [kraft[0].id, lauf.id], [], [kraft[1].id], []];
  st.times = { ['0|' + kraft[0].id]: '17:30', ['3|' + lauf.id]: '06:45' };
  const tag = n => dkey(addDays(new Date(), n));
  st.cal = { skip: { [tag(2)]: [kraft[1].id] }, add: { [tag(4)]: [{ tpl: box.id, time: '19:15' }] } };
  finishOnboarding(st);
  // Verlauf: 24 Einheiten über drei Monate, alle Arten, jede dritte nachgetragen
  const plan = [kraft[0], kraft[1], box, lauf];
  for (let i = 0; i < 24; i++) {
    const t = plan[i % 4]; startSession(t.id, tag(-90 + i * 3), i % 3 ? undefined : 'log'); const a = S.active;
    if (a.kind === 'kraft') a.ex.forEach((e, ei) => e.sets.forEach((s, si) => {
      s.w = e.bw ? (ei % 2 ? 5 : 0) : 20 + ei * 5 + Math.floor(i / 4) * 2.5;
      if (e.uni) { s.rl = 9; s.rr = 8 + (si % 2); } else s.r = Math.max(1, (e.hi || 10) - si);
      toggleSet(ei, si);
    }));
    if (a.kind === 'boxen') Object.assign(a.box, { rounds: 6 + i % 3 });
    if (a.kind === 'lauf') Object.assign(a.run, { km: 5.25 + i / 10, sec: 1725 + i, hr: 151 });
    a.note = i % 5 ? '' : 'Notiz ' + i + ' äöü 💪'; a.rpe = i % 2 ? 8 : null; finishSession(); S.sheet = null;
  }
  // Dazu ein Training, das beim Update gerade läuft
  startSession(kraft[1].id); const a = S.active;
  a.ex[0].sets.forEach((s, i) => { s.w = 22.5; s.rl = s.rr = null; s.r = 9; if (a.ex[0].uni) { s.rl = 9; s.rr = 8; } if (i < 2) toggleSet(0, i); });
  a.note = 'läuft gerade'; S.meta.lastBackup = Date.now() - 5 * 86400000; saveMeta(); touch(); flushSaves(); commit();
  await new Promise(r => setTimeout(r, 900));
  return Object.keys(S.sessions).length;
}"""

# So sahen Daten in der ersten Version aus: keine Pausen-Kennung, kaum Einstellungen, keine Uhrzeiten und Termine
URALT = """async () => {
  const s = { v: 1, onboarded: true, prefs: { sound: false, bw: 78 }, week: [['t_a'], [], ['t_b'], [], ['t_a'], [], ['t_c']], templates: [
    { id: 't_a', name: 'Push', kind: 'kraft', color: 'push', focus: 'Brust', exercises: [
      { id: 'bankdruecken', name: 'Bankdrücken', group: 'Brust', sets: 4, lo: 6, hi: 8, inc: 2.5, rest: 333, bar: true, start: 60 },
      { id: 'ex_alt', name: 'Alte eigene Übung', group: 'Schultern', sets: 3, lo: 10, hi: 15, inc: 1, rest: 77 }] },
    { id: 't_b', name: 'Boxen', kind: 'boxen', color: 'box', box: { rounds: 8 } }, { id: 't_c', name: 'Laufen', kind: 'lauf', color: 'run' }] };
  const l = [
    { id: 's_1', tpl: 't_a', name: 'Push', kind: 'kraft', color: 'push', date: '2026-10-05', start: 1791216000000, end: 1791219600000, ex: [
      { id: 'bankdruecken', name: 'Bankdrücken', lo: 6, hi: 8, inc: 2.5, sets: [{ w: 60, r: 8 }, { w: 60, r: 7, pr: 1 }] }, { id: 'ex_alt', name: 'Alte eigene Übung', lo: 10, hi: 15, inc: 1, sets: [{ w: 8, r: 15 }] }] },
    { id: 's_2', tpl: 't_b', name: 'Boxen', kind: 'boxen', color: 'box', date: '2026-10-07', start: 1791388800000, end: 1791392400000, box: { rounds: 8, round: 180, rest: 60 } },
    { id: 's_3', tpl: 't_c', name: 'Laufen', kind: 'lauf', color: 'run', date: '2026-10-11', start: 1791734400000, end: 1791736200000, note: 'alt', run: { km: 5, sec: 1700 } },
    { id: 's_4', tpl: 't_weg', name: 'Gelöschte Einheit', kind: 'kraft', color: 'pull', date: '2026-10-12', start: 1791820800000, end: 1791824400000, ex: [{ id: 'gibt_es_nicht', name: 'Unbekannt', lo: 5, hi: 5, inc: 5, sets: [{ w: 100, r: 5 }] }] }];
  await Store.clearAll(); await Store.put('settings', s); S.sessions = Object.fromEntries(l.map(x => [x.id, x])); await Store.putSessions(l);
}"""

VERSION = "() => (document.documentElement.outerHTML.match(/Formkurve (\\d+\\.\\d+\\.\\d+)/) || [])[1]"
GELADEN = "() => typeof S !== 'undefined' && S.loaded"


# ---------- Umgebung ----------
def hole_alt(ref, ziel):
    dateien = [f for f in subprocess.run(['git', '-C', REPO, 'ls-tree', '--name-only', ref], capture_output=True, text=True, check=True).stdout.split()
               if f in ('index.html', 'sw.js', 'manifest.webmanifest', 'video') or f.endswith('.png')]
    tar = subprocess.run(['git', '-C', REPO, 'archive', ref, *dateien], capture_output=True, check=True).stdout
    tarfile.open(fileobj=io.BytesIO(tar)).extractall(ziel, filter='data')


def hole_neu(ziel):
    for f in REPO.iterdir():
        if f.name in ('index.html', 'sw.js', 'manifest.webmanifest') or f.suffix == '.png':
            shutil.copy(f, ziel)
    if (REPO / 'video').is_dir():
        shutil.copytree(REPO / 'video', ziel / 'video')


class Server:
    """Liefert erst die alte, dann die neue Version unter derselben Adresse aus, wie GitHub Pages beim Update."""

    def __init__(self):
        self.ordner = None
        aussen = self

        class H(http.server.SimpleHTTPRequestHandler):
            def translate_path(self, path):
                self.directory = str(aussen.ordner)
                return super().translate_path(path)

            def log_message(self, *a):
                pass

        self.s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H))
        self.url = f'http://localhost:{self.s.server_port}/'
        threading.Thread(target=self.s.serve_forever, daemon=True).start()


class Lauf:
    """Ein frischer Browser mit eigenem Speicher."""

    def __init__(self, browser, server, ohne_idb=False):
        self.server, self.meldungen = server, []
        self.c = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, is_mobile=True, locale='de-DE')
        if ohne_idb:
            self.c.add_init_script("Object.defineProperty(window, 'indexedDB', { value: undefined })")
        self.neue_seite()

    def neue_seite(self):
        self.p = self.c.new_page()
        self.p.on('pageerror', lambda e: self.meldungen.append('Absturz: ' + str(e)))
        self.p.on('console', lambda m: self.meldungen.append('Konsole: ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)

    def oeffnen(self):
        self.p.goto(self.server.url)
        self.p.wait_for_function(GELADEN, timeout=15000)
        self.p.wait_for_timeout(400)

    def aktualisieren(self, version):
        """Neu laden, bis die neue Version da ist (der Service Worker zeigt beim ersten Mal noch die alte)."""
        for _ in range(8):
            self.p.reload()
            self.p.wait_for_function(GELADEN, timeout=15000)
            self.p.wait_for_timeout(900)
            if self.p.evaluate(VERSION) == version:
                return True
        return False


# ---------- Prüfungen ----------
def bedienen(l, bilder, name):
    """Tabs öffnen, laufendes Training beenden, Backup sichern, alles löschen, Backup einspielen."""
    p = l.p
    if p.evaluate('() => !!S.active'):
        n = p.evaluate('() => Object.keys(S.sessions).length')
        if bilder:
            p.screenshot(path=bilder / f'{name}-training.png')
        soll = p.evaluate("() => ({ id: S.active.id, note: S.active.note, saetze: S.active.ex.flatMap(e => e.sets.filter(s => s.done).map(s => [e.id, s.w, s.r])) })")
        p.evaluate('() => finishSession()')
        p.wait_for_timeout(500)
        s = p.evaluate(ROH)['sessions'].get(soll['id']) or {}
        ist = {'id': s.get('id'), 'note': s.get('note'), 'saetze': [[e['id'], x['w'], x['r']] for e in s.get('ex', []) for x in e['sets']]}
        ok(p.evaluate('() => !S.active && Object.keys(S.sessions).length') == n + 1 and ist == soll, 'laufendes Training lässt sich beenden, Sätze und Notiz landen im Verlauf', [f'soll {soll}', f'ist {ist}'])
        p.evaluate('() => { S.sheet = null; commit(); }')
    leer = []
    for t in ('heute', 'verlauf', 'statistik', 'plan'):
        p.evaluate('t => { S.tab = t; S.sheet = null; commit(); }', t)
        p.wait_for_timeout(500)
        if len(p.evaluate("() => (document.querySelector('main') || document.body).innerText.trim()")) < 40:
            leer.append(t)
        if bilder:
            p.screenshot(path=bilder / f'{name}-{t}.png')
    ok(not leer, 'alle vier Tabs zeigen Inhalt', leer)
    p.evaluate('() => flushSaves()')
    p.wait_for_timeout(300)
    vorher = p.evaluate(ROH)
    sicherung = p.evaluate('() => backupJSON()')
    p.evaluate('() => resetAll()')
    p.wait_for_timeout(300)
    p.evaluate('b => { restoreData(JSON.parse(b)); commit(); }', sicherung)
    p.wait_for_timeout(600)
    nachher = p.evaluate(ROH)
    v = verluste({k: vorher[k] for k in ('settings', 'sessions')}, nachher)
    ok(not v, 'Backup: sichern, alles löschen, einspielen, alles wieder da', v)


def update(browser, server, alt, neu, v_neu, bilder, ohne_idb=False):
    server.ordner = alt
    l = Lauf(browser, server, ohne_idb)
    l.oeffnen()
    n = l.p.evaluate(ANLEGEN)
    vorher = l.p.evaluate(ROH)
    ids_alt = l.p.evaluate('() => LIB.map(x => x.id)')
    da = n == 24 and len(vorher['sessions']) == 24 and vorher['active'] and vorher['settings'] and len(vorher['settings']['templates']) >= 4
    if not ok(da, f'Testdaten in {l.p.evaluate(VERSION)} angelegt: Plan, {len(vorher["sessions"])} Einheiten, laufendes Training'):
        return
    l.p.wait_for_timeout(1200)  # Service Worker der alten Version fertig einrichten lassen
    l.meldungen.clear()         # Meldungen der alten Version zählen nicht
    server.ordner = neu
    if not ok(l.aktualisieren(v_neu), f'Update auf {v_neu} kommt an'):
        return
    l.p.evaluate('() => flushSaves()')
    l.p.wait_for_timeout(500)
    nachher = l.p.evaluate(ROH)
    for k, text in (('settings', 'Plan und Einstellungen'), ('sessions', 'Verlauf'), ('active', 'laufendes Training'), ('meta', 'Metadaten')):
        v = verluste(vorher[k], nachher[k], k)
        ok(not v, f'{text} unverändert im Speicher', v)
    zeigt = l.p.evaluate('() => ({ settings: S.settings, sessions: S.sessions, active: S.active })')
    v = verluste({k: vorher[k] for k in ('settings', 'sessions', 'active')}, zeigt)
    ok(not v, 'die App zeigt genau diese Daten auch an', v)
    weg = sorted(set(ids_alt) - set(l.p.evaluate('() => LIB.map(x => x.id)')))
    ok(not weg, f'alle {len(ids_alt)} Übungs-IDs gibt es noch', weg)
    bedienen(l, bilder, 'ersatzspeicher' if ohne_idb else 'update')
    if not ohne_idb and l.p.evaluate("() => 'serviceWorker' in navigator && !!navigator.serviceWorker.controller"):
        soll = l.p.evaluate('() => Object.keys(S.sessions).length')
        fehler_bisher = len(l.meldungen)
        l.p.close()
        l.c.set_offline(True)
        l.neue_seite()
        try:
            l.oeffnen()
            ist = l.p.evaluate('() => Object.keys(S.sessions).length')
        except Exception as e:
            ist = str(e).splitlines()[0]
        ok(ist == soll, 'startet ohne Internet, Verlauf ist da', [ist])
        del l.meldungen[fehler_bisher:]  # ohne Internet sind Lademeldungen normal
    ok(not l.meldungen, 'keine Fehlermeldungen', l.meldungen)
    l.c.close()


def uralt(browser, server, neu):
    server.ordner = neu
    l = Lauf(browser, server)
    l.oeffnen()
    l.p.evaluate(URALT)
    vorher = l.p.evaluate(ROH)
    l.p.reload()
    l.p.wait_for_function(GELADEN, timeout=15000)
    l.p.wait_for_timeout(800)
    nachher = l.p.evaluate(ROH)
    zeigt = l.p.evaluate('() => ({ settings: S.settings, sessions: S.sessions })')
    if ok(bool(zeigt['settings']), 'alter Plan wird erkannt (keine neue Ersteinrichtung)'):
        for wo, d in (('im Speicher', nachher), ('in der Anzeige', zeigt)):
            v = verluste(vorher['settings'], d['settings'], 'settings', egal=('v', 'restV')) + verluste(vorher['sessions'], d['sessions'], 'sessions')
            ok(not v, f'alter Plan und Verlauf {wo} vollständig', v)
        bedienen(l, None, 'uralt')
    ok(not l.meldungen, 'keine Fehlermeldungen', l.meldungen)
    l.c.close()


def main():
    a = argparse.ArgumentParser(description='Bleiben die Daten beim Update erhalten?')
    a.add_argument('--alt', action='append', help='alte Version (Commit oder Branch), Standard: origin/main')
    a.add_argument('--browser', default='chromium', choices=['chromium', 'webkit'])
    a.add_argument('--bilder', type=pathlib.Path, help='Ordner für Bildschirmfotos')
    o = a.parse_args()
    if o.bilder:
        o.bilder.mkdir(parents=True, exist_ok=True)

    vor_bau = (REPO / 'index.html').read_bytes()
    bau = subprocess.run([sys.executable, REPO / 'build.py'], capture_output=True, text=True)
    print('Bau und Skript')
    if not ok(bau.returncode == 0, 'build.py läuft durch', [bau.stdout + bau.stderr]):
        return
    html = (REPO / 'index.html').read_text(encoding='utf-8')
    ok(vor_bau == html.encode('utf-8'), 'index.html war frisch gebaut (sonst jetzt neu gebaut, mit committen)')
    v_neu = re.search(r'Formkurve (\d+\.\d+\.\d+)', html).group(1)
    server = Server()
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        neu = tmp / 'neu'
        neu.mkdir()
        hole_neu(neu)
        browser = getattr(pw, o.browser).launch()
        print(f'Browser: {o.browser} {browser.version}')
        for i, ref in enumerate(o.alt or ['origin/main']):
            alt = tmp / f'alt{i}'
            alt.mkdir()
            hole_alt(ref, alt)
            alt_html = (alt / 'index.html').read_text(encoding='utf-8')
            v_alt = re.search(r'Formkurve (\d+\.\d+\.\d+)', alt_html).group(1)
            gleich = alt_html == html
            print(f'\nUpdate {v_alt} ({ref}) → {v_neu}' + (' (App unverändert)' if gleich else ''))
            ok(gleich or v_alt != v_neu, 'App unverändert, keine neue Version nötig' if gleich else f'Versionsnummer erhöht ({v_alt} → {v_neu})')
            if gleich or v_alt != v_neu:
                update(browser, server, alt, neu, v_neu, o.bilder if i == 0 else None)
                print('\nErsatzspeicher ohne IndexedDB')
                update(browser, server, alt, neu, v_neu, None, ohne_idb=True)
        print('\nUralte Daten')
        uralt(browser, server, neu)
        browser.close()


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        ok(False, 'Test abgebrochen', [type(e).__name__ + ': ' + str(e)])
    print('\n' + (f'NICHT HOCHLADEN: {len(FEHLER)} Fehler\n  - ' + '\n  - '.join(FEHLER) if FEHLER else 'ALLES GUT: Daten bleiben erhalten'))
    sys.exit(1 if FEHLER else 0)
