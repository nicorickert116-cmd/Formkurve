#!/usr/bin/env python3
"""Baut index.html aus src/ zusammen (keine Abhängigkeiten, nur Python 3).
Aufbau: head.html, <style> fonts.css + styles.css </style>, </head>, body.html,
<script> vendor-htm-preact.js </script>, <script> src/app/*.js (in Dateinamen-Reihenfolge) </script>."""
import pathlib, re, sys
R = pathlib.Path(__file__).parent
S = R / 'src'
def rd(p):
    t = (p if isinstance(p, pathlib.Path) else S / p).read_text(encoding='utf-8').replace('\r\n', '\n')
    return t[:-1] if t.endswith('\n') else t
apps = sorted((S / 'app').glob('*.js'))
out = '\n'.join([
    rd('head.html'), '<style>', rd('fonts.css'), rd('styles.css'), '</style>', '</head>', rd('body.html'),
    '<script>', rd('vendor-htm-preact.js'), '</script>', '<script>',
    '\n'.join(rd(p) for p in apps),
    '</script>', '</body>', '</html>', ''])
(R / 'index.html').write_text(out, encoding='utf-8')
# Übungsvideos: jede Datei muss da sein, das Standbild auch in der Offline-Liste von sw.js
sws = (R / 'sw.js').read_text(encoding='utf-8')
for vid, v in re.findall(r"^  (\w+): \{ v: (\d+), z:", rd('app/07_video.js'), re.M):
    for f in (f'{vid}-{v}.mp4', f'{vid}-{v}.webp'):
        if not (R / 'video' / f).exists():
            sys.exit(f'FEHLER: video/{f} fehlt')
    if f"'./video/{vid}-{v}.webp'" not in sws:
        sys.exit(f'FEHLER: video/{vid}-{v}.webp fehlt in ASSETS (sw.js)')
# Version aus sw.js und Fußzeile vergleichen (müssen gleich sein, sonst kommt das Update nicht an)
sw = re.search(r"formkurve-v([\d.]+)", (R / 'sw.js').read_text(encoding='utf-8'))
foot = re.search(r"Formkurve (\d+\.\d+\.\d+)", out)
print('index.html gebaut:', len(out), 'Zeichen · sw.js', sw and sw.group(1), '· Fußzeile', foot and foot.group(1))
if sw and foot and sw.group(1) != foot.group(1):
    sys.exit('FEHLER: Version in sw.js und Fußzeile (10_stats_plan.js) unterschiedlich')
