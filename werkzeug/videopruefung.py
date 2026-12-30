#!/usr/bin/env python3
"""Prüfbogen für Übungsbilder und -videos. Vor dem Zeigen laufen lassen und die Bögen WIRKLICH ansehen.

    python3 werkzeug/videopruefung.py video/kh_rudern-1.mp4 --aus /tmp/pruefung
    python3 werkzeug/videopruefung.py Start.png Ende.png --aus /tmp/pruefung

Je Datei entstehen:
  <name>-ganz.png     das Bild bzw. 8 gleichmäßig verteilte Bilder des Videos
  <name>-oben.png     obere Hälfte in groß: Kopf (glatt? kein Ohr, kein Gesicht?), Hände oben, Gerät
  <name>-unten.png    untere Hälfte in groß: Hände unten, Hanteln, Hose, Füße
Bei Videos dazu Messwerte: Maße, Dauer, Ton, Naht der Schleife, Ruckler.
Die Prüfliste steht in der Projektdatei claude/plan-uebungsvideos.md.
"""
import argparse, json, pathlib, subprocess, sys
import numpy as np
from PIL import Image

BILD = {'.png', '.jpg', '.jpeg', '.webp'}


def lies_video(f):
    d = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', f], capture_output=True, text=True, check=True).stdout)
    v = next(s for s in d['streams'] if s['codec_type'] == 'video')
    b, h = v['width'], v['height']
    roh = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    z, n = map(int, v['r_frame_rate'].split('/'))
    return np.frombuffer(roh, np.uint8).reshape(-1, h, b, 3), z / n, any(s['codec_type'] == 'audio' for s in d['streams'])


def bogen(bilder, spalten, breite, ziel):
    ims = [Image.fromarray(x) for x in bilder]
    hoehe = round(breite * ims[0].height / ims[0].width)
    zeilen = -(-len(ims) // spalten)
    o = Image.new('RGB', (spalten * (breite + 6) - 6, zeilen * (hoehe + 6) - 6), 'white')
    for i, im in enumerate(ims):
        o.paste(im.resize((breite, hoehe), Image.LANCZOS), (i % spalten * (breite + 6), i // spalten * (hoehe + 6)))
    o.save(ziel)


def messen(f, v, fps, ton):
    klein = v[:, ::4, ::4].astype(np.int16)
    schritt = np.abs(np.diff(klein, axis=0)).mean(axis=(1, 2, 3))
    naht = np.abs(klein[-1] - klein[0]).mean()
    grenze = max(schritt.max() * 1.3, 0.8)
    # Ruckler: ein Schritt, der viel größer ist als seine Nachbarn
    r = [i + 1 for i in range(2, len(schritt) - 2) if schritt[i] > 0.6 and schritt[i] > 2.2 * np.median(np.r_[schritt[i - 2:i], schritt[i + 1:i + 3]])]
    kb = pathlib.Path(f).stat().st_size / 1024
    print(f'  {v.shape[2]} × {v.shape[1]}, {fps:g} Bilder/s, {len(v) / fps:.2f} s, {kb:.0f} KB')
    for gut, text in ((not ton, 'ohne Ton' if not ton else 'hat Ton'),
                      (naht <= grenze, f'Naht der Schleife {naht:.2f} (Grenze {grenze:.2f})'),
                      (not r, 'keine Ruckler' if not r else f'mögliche Ruckler bei Bild {r[:10]}')):
        print(('  ok        ' if gut else '  ANSEHEN   ') + text)


def main():
    a = argparse.ArgumentParser(description='Prüfbogen für Übungsbilder und -videos')
    a.add_argument('dateien', nargs='+')
    a.add_argument('--aus', type=pathlib.Path, required=True, help='Ordner für die Bögen')
    o = a.parse_args()
    o.aus.mkdir(parents=True, exist_ok=True)
    for f in o.dateien:
        name = pathlib.Path(f).stem
        print(name)
        if pathlib.Path(f).suffix.lower() in BILD:
            b = [np.array(Image.open(f).convert('RGB'))]
            print(f'  {b[0].shape[1]} × {b[0].shape[0]}')
        else:
            v, fps, ton = lies_video(f)
            messen(f, v, fps, ton)
            b = [v[i] for i in np.linspace(0, len(v) - 1, 9).astype(int)[:8]]
        h = b[0].shape[0]
        n = min(4, len(b))
        bogen(b, n, 420 if n > 1 else 900, o.aus / f'{name}-ganz.png')
        bogen([x[:h * 52 // 100] for x in b], n, 480 if n > 1 else 1400, o.aus / f'{name}-oben.png')
        bogen([x[h * 45 // 100:] for x in b], n, 480 if n > 1 else 1400, o.aus / f'{name}-unten.png')
    print(f'Bögen liegen in {o.aus}. Jetzt alle ansehen und die Prüfliste abarbeiten.')


if __name__ == '__main__':
    sys.exit(main())
