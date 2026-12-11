"""Fünf Gemini-Drehvideos -> Körperstufen für das Avatar-Labor (assets/).

Stufen: 1 untrainiert, 2 normal (Bezug), 3 sehr muskulös, 4 mehr Körperfett, 5 sehr definiert.
Quellen: werkzeug/quelle/stufe1.mp4 … stufe5.mp4 (je eine volle Drehung, Start und Ende vorne; erzeugt mit Gemini aus
den Vorne-Bildern werkzeug/quelle/stufeN.jpg, Prompt siehe README.md).

Ablauf je Stufe:
  1. Bilder lesen, ruhenden Hintergrund und Körpermaske bestimmen, Leuchtring am Boden finden.
  2. Ausschnitt und Farben an Stufe 2 angleichen: Ring (fester Bezug im Studio) gibt Maßstab und Lage,
     Hintergrund und Hautton geben je Farbkanal Verstärkung und Versatz.
  3. Winkel je Bild bestimmen (winkel.py) und für 96 Zielwinkel à 3,75° (0° = genau vorne) das nächstliegende echte
     Videobild nehmen. Fehlt ein Winkelbereich, wird das Spiegelbild des Gegenwinkels genommen.
Danach:
  4. Fluss zwischen Stufe 2 und jeder anderen Stufe je Winkel (ausrichten.py) -> x{s}.webp
  5. Muskelmasken auf Stufe 2 (stufenmasken.py) -> m0 … m3.webp, Drehfluss von Stufe 2 -> turn.webp
  6. Kachelbögen s{s}_{i}.webp, Hintergrund plate.jpg, Beschreibung stufen.json

Aufruf:  python3 stufen.py analyse      (Schritte 1–3, Zwischenstände in werkzeug/arbeit/)
         python3 stufen.py fluss        (Schritt 4)
         python3 stufen.py masken       (Schritt 5, braucht stufenmasken.py)
         python3 stufen.py export       (Schritt 6)
"""
import json
import os
import subprocess
import sys
import tempfile
import glob

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import winkel  # noqa: E402
import ausrichten  # noqa: E402

SRC = os.path.join(HERE, 'quelle')
WORK = os.path.join(HERE, 'arbeit')
OUT = os.path.join(HERE, '..', 'assets')
STAGES = [1, 2, 3, 4, 5]
REF = 2
N = 96                                   # Bilder je Umdrehung
W, H = 432, 720                          # Ausschnitt je Bild (Vielfaches von 12: Masken 1/3, Fluss 1/4, Farbe 1/2)
BAND = (320, 960)                        # waagerechter Bereich, in dem die Figur steht (volle Videobreite 1280)


# ---------- 1. Lesen, Hintergrund, Körper ----------
def read_frames(path):
    tmp = tempfile.mkdtemp()
    subprocess.run(['ffmpeg', '-v', 'error', '-i', path, f'{tmp}/%04d.png'], check=True)
    fs = sorted(glob.glob(f'{tmp}/*.png'))
    fr = np.stack([cv2.imread(f) for f in fs])
    for f in fs:
        os.remove(f)
    return fr


def skin_warm(f):
    f = cv2.GaussianBlur(f.astype(np.float32), (0, 0), 1)
    return ((f[..., 2] - f[..., 0]) > 8) & (f[..., 2] > 30)


def plate_of(frames, masks):
    P = np.zeros(frames.shape[1:], np.float32)
    free = ~masks
    cnt = free.sum(0)
    for c in range(3):
        v = np.where(free, frames[..., c].astype(np.float32), np.nan)
        P[..., c] = np.nan_to_num(np.nanmedian(v, 0))
    ok = (cnt >= 8).astype(np.float32)
    for c in range(3):
        num = cv2.GaussianBlur(P[..., c] * ok, (0, 0), 12)
        den = cv2.GaussianBlur(ok, (0, 0), 12)
        P[..., c] = np.where(ok > 0, P[..., c], num / np.maximum(den, 1e-4))
    return P


def figure(f, P, thr=6):
    fb = cv2.GaussianBlur(f.astype(np.float32), (0, 0), 1.5)
    d = np.abs(fb - P).max(-1)
    # Der Leuchtring pulsiert in manchen Videos: kräftiges Türkis am Boden gehört nie zur Figur
    cyan = (((fb[..., 0] + fb[..., 1]) / 2 - fb[..., 2]) > 25) & (fb.mean(-1) > 60)
    cyan[: int(0.8 * f.shape[0])] = False
    m = nd.binary_opening(((d > thr) & ~nd.binary_dilation(cyan, iterations=2)) | skin_warm(f), np.ones((3, 3)))
    lab, n = nd.label(m)
    if n > 1:
        sz = nd.sum(m, lab, range(1, n + 1))
        m = np.isin(lab, 1 + np.nonzero(sz >= 0.1 * sz.max())[0])
    m = nd.binary_closing(m, np.ones((5, 5)))
    holes = nd.binary_fill_holes(m) & ~m
    lab, n = nd.label(holes)
    if n:
        m = m | np.isin(lab, 1 + np.nonzero(nd.sum(holes, lab, range(1, n + 1)) < 300)[0])
    return m


def body_only(m, floor):
    """Körper ohne Bodenspiegelung und Ring: unterhalb der Fußsohlen abschneiden, Löcher in den Shorts und kleine
    Löcher füllen (die Lücke zwischen den Beinen bleibt frei)."""
    m = m.copy()
    m[floor:] = False
    holes = nd.binary_fill_holes(m) & ~m
    lb, n = nd.label(holes)
    if n:
        idx = np.arange(1, n + 1)
        area = nd.sum(holes, lb, idx)
        cy = np.array([c[0] for c in nd.center_of_mass(holes, lb, idx)])
        keep = idx[(area < 400) | ((cy > 0.38 * m.shape[0]) & (cy < 0.6 * m.shape[0]) & (area < 6000))]
        m |= np.isin(lb, keep)
    lab, n = nd.label(m)
    if n > 1:
        sz = nd.sum(m, lab, range(1, n + 1))
        m = lab == (1 + np.argmax(sz))
    return m


def ring(plate):
    """Leuchtring am Boden als Ellipse ((cx, cy), (kleine, große Achse), Winkel)."""
    m = plate.astype(np.float32)
    lum = m.mean(-1)
    b, g, r = m[..., 0], m[..., 1], m[..., 2]
    th = lum - cv2.GaussianBlur(lum, (0, 0), 4)
    sel = (th > 8) & (((g + b) / 2 - r) > 20)
    sel[: int(0.72 * m.shape[0])] = False
    ys, xs = np.nonzero(sel)
    e = cv2.fitEllipse(np.stack([xs, ys], 1).astype(np.float32))
    for _ in range(3):
        (cx, cy), (a1, a2), ang = e
        t = np.deg2rad(ang)
        X, Y = xs - cx, ys - cy
        u, v = X * np.cos(t) + Y * np.sin(t), -X * np.sin(t) + Y * np.cos(t)
        d = np.abs(np.sqrt((u / (a1 / 2)) ** 2 + (v / (a2 / 2)) ** 2) - 1)
        k = d < 0.06
        e = cv2.fitEllipse(np.stack([xs[k], ys[k]], 1).astype(np.float32))
    return e


def analyse_video(s):
    path = os.path.join(SRC, f'stufe{s}.mp4')
    full = read_frames(path)
    x0, x1 = BAND
    fr = full[:, :, x0:x1].copy()
    del full
    P = plate_of(fr, np.stack([nd.binary_dilation(skin_warm(f), iterations=30) for f in fr]))
    ms = np.stack([figure(f, P) for f in fr])
    P = plate_of(fr, np.stack([nd.binary_dilation(m, iterations=6) for m in ms]))
    ms = np.stack([figure(f, P) for f in fr])
    full_plate = np.zeros((fr.shape[1], 1280, 3), np.float32)
    full_plate[:, x0:x1] = P
    e = ring(np.clip(P, 0, 255).astype(np.uint8))
    (rcx, rcy), (ra, rb), _ = e
    rcx += x0
    floor = min(fr.shape[1] - 2, int(rcy + 0.35 * ra))
    bodies = np.stack([body_only(m, floor) for m in ms])
    grays = np.stack([cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in fr]).astype(np.float32)
    ang, info = winkel.estimate(grays, bodies, rcx - x0)
    d = winkel.direction(grays, bodies, info['front0'] + 2, info['front0'] + 8)
    return dict(frames=fr, masks=ms, bodies=bodies, plate=P, ring=((rcx, rcy), (ra, rb)), ang=ang, info=info, dir=d)


def cmd_analyse():
    os.makedirs(WORK, exist_ok=True)
    only = [int(a) for a in sys.argv[2:]] or STAGES
    for s in only:
        if not os.path.exists(os.path.join(SRC, f'stufe{s}.mp4')):
            print('fehlt: stufe', s)
            continue
        r = analyse_video(s)
        np.savez_compressed(os.path.join(WORK, f'a{s}.npz'), frames=r['frames'], bodies=np.packbits(r['bodies'], axis=-1),
                            masks=np.packbits(r['masks'], axis=-1), plate=r['plate'], ang=r['ang'],
                            ring=np.array(r['ring']).ravel(), dir=r['dir'])
        print(f'Stufe {s}: {len(r["frames"])} Bilder, Ring {np.round(np.array(r["ring"]).ravel(), 1)}, '
              f'Richtung {r["dir"]:+.2f}, Marken {r["info"]}, Winkel 0..{r["ang"][-1]:.0f}')




# ---------- 2./3. Bildfolge je Stufe: 96 Winkel, gleicher Ausschnitt, gleiche Farben ----------
def load_analysis(s):
    d = np.load(os.path.join(WORK, f'a{s}.npz'))
    bw = BAND[1] - BAND[0]
    out = dict(frames=d['frames'], plate=d['plate'], ang=d['ang'], ring=d['ring'], dir=float(d['dir']),
               bodies=np.unpackbits(d['bodies'], axis=-1)[..., :bw].astype(bool),
               masks=np.unpackbits(d['masks'], axis=-1)[..., :bw].astype(bool))
    return out


REF_DIR = 1.0


def geometry(a, ref):
    """Ähnlichkeitsabbildung Video -> Bezugsvideo (Stufe 2) aus dem Leuchtring: Maßstab aus der großen Achse,
    Lage aus der Mitte. Gibt 2x3-Matrix im Bandkoordinatensystem zurück."""
    (cx, cy, _, ra) = a['ring'][:4]
    (rx, ry, _, rra) = ref['ring'][:4]
    sc = rra / ra
    x0 = BAND[0]
    # Punkt p (Band) -> (p + x0 - c) * sc + r - x0
    return np.array([[sc, 0, (x0 - cx) * sc + rx - x0], [0, sc, -cy * sc + ry]], np.float32)


def color_fit(src, dst, w):
    """Je Kanal Verstärkung und Versatz (gewichtete Kleinste Quadrate) von src nach dst."""
    out = []
    for c in range(3):
        x = src[..., c].ravel().astype(np.float64)
        y = dst[..., c].ravel().astype(np.float64)
        ww = w.ravel()
        A = np.stack([x, np.ones_like(x)], 1) * ww[:, None]
        g, o = np.linalg.lstsq(A, y * ww, rcond=None)[0]
        out.append((g, o))
    return out


def stage_frames(s, ref=None):
    fixb = ref is not None
    a = load_analysis(s)
    n = len(a['frames'])
    ang = a['ang']
    have = (ang >= -2) & (ang <= 362)
    xc = (ref or a)['ring'][0] - BAND[0]            # Drehachse im Band (nach dem Angleichen)
    x0 = int(round(xc - W / 2))
    M = geometry(a, ref) if ref is not None else None
    bw = BAND[1] - BAND[0]

    def warp_band(img, interp=cv2.INTER_LINEAR):
        if M is None:
            return img
        return cv2.warpAffine(img, M, (bw, H), flags=interp, borderMode=cv2.BORDER_REPLICATE)
    # Farben: Hintergrund (ohne Körper) und mittlere Hautfarbe im Vorne-Bild an Stufe 2 angleichen
    cfit = None
    if ref is not None:
        P = warp_band(a['plate'])
        RP = ref['plate']
        far = np.ones((H, bw), np.float32)
        far[:, int(xc) - 170: int(xc) + 170] = 0       # Körperbereich auslassen (der Hintergrund dort ist geschätzt)
        f0 = int(np.argmin(np.abs(ang)))
        r0 = int(np.argmin(np.abs(ref['ang'])))
        fs = warp_band(a['frames'][f0].astype(np.float32))
        fb = warp_band(a['bodies'][f0].astype(np.float32), cv2.INTER_NEAREST) > 0.5
        rs = ref['frames'][r0].astype(np.float32)
        rb = ref['bodies'][r0]
        sk_s = fb & skin_warm(fs.astype(np.uint8))
        sk_r = rb & skin_warm(rs.astype(np.uint8))
        # Hintergrund direkt neben der Figur (im gezeigten Ausschnitt): Median über viele Videobilder, nur wo in
        # beiden Videos oft kein Körper steht. Der geschätzte Hintergrund weit draußen passt dort nicht genau genug.
        def bg_median(frames, bodies):
            Fm = np.stack([f.astype(np.float32) for f in frames])
            Bm = np.stack([nd.binary_dilation(b, iterations=12) for b in bodies])
            v = np.where(Bm[..., None], np.nan, Fm)
            return np.nanmedian(v, 0), (~Bm).sum(0)
        si = np.linspace(0, n - 1, 24).astype(int)
        ri = np.linspace(0, len(ref['frames']) - 1, 24).astype(int)
        ms, cs = bg_median([warp_band(a['frames'][i].astype(np.float32)) for i in si],
                           [warp_band(a['bodies'][i].astype(np.float32), cv2.INTER_NEAREST) > 0.5 for i in si])
        mr, cr = bg_median([ref['frames'][i] for i in ri], [ref['bodies'][i] for i in ri])
        ok = (cs >= 6) & (cr >= 6)
        ok[int(0.8 * H):] = False
        ok[:, :x0] = False
        ok[:, x0 + W:] = False
        nb = max(int(ok.sum()), 1)
        # zwei Anker je Kanal: Hintergrund und mittlere Haut (die Helligkeitsverteilung der Haut selbst bleibt, ein
        # muskulöser Körper hat mehr Licht und Schatten)
        src = np.concatenate([ms[ok], np.tile(np.median(fs[sk_s], 0), (4000, 1))])
        dst = np.concatenate([mr[ok], np.tile(np.median(rs[sk_r], 0), (4000, 1))])
        w = np.concatenate([np.full(nb, 4000.0 / nb), np.ones(4000)])
        cfit = color_fit(src, dst, w)
    if ref is not None:
        # Winkel aus dem Vergleich mit Stufe 2: jedes Videobild gegen alle 96 Bezugsbilder (feine Hell-Dunkel-Muster
        # und Umriss), dann der beste monotone Weg durch die Kostenmatrix (vorwärts oder rückwärts gedreht).
        S2 = np.load(os.path.join(WORK, f's{REF}_96.npy'))
        B2 = np.unpackbits(np.load(os.path.join(WORK, f'b{REF}_96.npy')), axis=-1)[..., :W].astype(bool)
        R = np.stack([hp_feat(S2[k], B2[k]) for k in range(N)])
        X = np.stack([hp_feat(warp_band(a['frames'][i].astype(np.float32))[:, x0:x0 + W],
                              warp_band(a['bodies'][i].astype(np.float32), cv2.INTER_NEAREST)[:, x0:x0 + W] > 0.5) for i in range(n)])
        C = 1.0 - X @ R.T                                      # n x 96
        # Die eigene Winkelschätzung des Videos (Marken vorne/Seite/hinten, Drehgeschwindigkeit) hält den Weg in der
        # Nähe: bei sehr anderen Körperformen ist der Bildvergleich allein zu unsicher.
        own = a['ang'][:, None]
        dj = np.abs(own - np.arange(N)[None] * 360.0 / N)
        dj = np.minimum(dj, 360.0 - dj)
        pen = 0.03 * np.minimum((dj / 20.0) ** 2, 4.0)
        # Je Hälfte (vorne -> hinten, hinten -> vorne) entscheiden, ob sie zur gleichen Seite wie Stufe 2 gehört oder
        # zum Spiegelbild. Gehören beide zur selben Seite, dreht das Video hin und zurück: dann zählt nur die
        # vorhandene Seite, die andere wird beim Zusammenstellen gespiegelt.
        w = a['ang']
        iback = int(np.argmin(np.abs(w - 180.0)))
        side = []
        for hs in (np.arange(0, iback + 1), np.arange(iback, n)):
            sel = hs[(np.abs(w[hs] - 90) < 70) | (np.abs(w[hs] - 270) < 70)]
            ks = np.round(w[sel] * N / 360.0).astype(int) % N
            side.append(C[sel, ks].mean() <= C[sel, (-ks) % N].mean())
        if side[0] != side[1]:
            own_ang = w.copy()
            own_ang[: iback + 1] = w[: iback + 1] if side[0] else 360.0 - w[: iback + 1]
            own_ang[iback:] = w[iback:] if side[1] else 360.0 - w[iback:]
            print(f'  ACHTUNG Stufe {s}: Video dreht hin und zurück – Winkel {"0–180" if own_ang[iback // 2] > 180 else "180–360"} '
                  'werden gespiegelt ergänzt (besser: Video neu erzeugen)')
            a['bad'] = ['hin und zurück']
            ang = own_ang
            # nur die längere (langsamer gedrehte) Hälfte nutzen, damit beim Drehen kein Wechsel zwischen den
            # beiden Durchgängen sichtbar wird
            have = np.zeros(n, bool)
            if iback + 1 >= n - iback:
                have[: iback + 1] = True
            else:
                have[iback:] = True
            ref = None                                      # Prüfung unten entfällt
    if ref is not None:
        best = None
        for rev in (False, True):
            Cr = C if not rev else C[:, (-np.arange(N)) % N]
            path, cost = dtw_cycle(Cr + pen)
            if best is None or cost < best[1]:
                best = (path, cost, rev)
        path, cost, rev = best
        ang = np.interp(np.arange(n), [p[0] for p in path], [p[1] * 360.0 / N for p in path])
        if rev:
            ang = 360.0 - ang                               # Video dreht andersherum: Winkel in Richtung von Stufe 2
        print(f'  Ausrichtung an Stufe 2: mittlere Abweichung {cost:.3f}, {"rückwärts" if rev else "vorwärts"} gedreht')
        # Prüfung: Das gewählte Bild je Winkel muss dem Bezug beim gleichen Winkel ähnlicher sein als beim Gegenwinkel
        # (sonst dreht Gemini hin und zurück statt einmal herum).
        bad = []
        for k in list(range(6, 43)) + list(range(54, 91)):
            i = int(np.argmin(np.abs(ang - k * 360.0 / N)))
            if C[i, k] > C[i, N - k] + 0.01:
                bad.append(k)
        a['bad'] = bad
        if len(bad) > 8:
            print(f'  ACHTUNG Stufe {s}: {len(bad)} Winkel passen besser zum Spiegelbild – Video dreht nicht einmal ganz herum')
    frames, bodies, src_idx = [], [], []
    for k in range(N):
        t = k * 360.0 / N
        cand = np.where(have)[0]
        i = int(cand[np.argmin(np.abs(ang[cand] - t))])
        err = abs(ang[i] - t)
        mirrored = False
        if err > 4.0:                               # Winkel fehlt: Spiegelbild des Gegenwinkels
            j = int(cand[np.argmin(np.abs(ang[cand] - (360 - t)))])
            if abs(ang[j] - (360 - t)) < err:
                i, mirrored = j, True
        img = warp_band(a['frames'][i].astype(np.float32))
        bd = warp_band(a['bodies'][i].astype(np.float32), cv2.INTER_NEAREST) > 0.5
        fm = warp_band(a['masks'][i].astype(np.float32), cv2.INTER_NEAREST) > 0.5
        if cfit is not None:
            for c, (g, o) in enumerate(cfit):
                img[..., c] = img[..., c] * g + o
        if mirrored:
            mx = (2 * xc - np.arange(bw)).astype(np.float32)
            img = cv2.remap(img, np.tile(mx[None], (H, 1)), np.tile(np.arange(H, dtype=np.float32)[:, None], (1, bw)), cv2.INTER_LINEAR)
            my = np.tile(np.arange(H, dtype=np.float32)[:, None], (1, bw))
            bd = cv2.remap(bd.astype(np.float32), np.tile(mx[None], (H, 1)), my, cv2.INTER_NEAREST) > 0.5
            fm = cv2.remap(fm.astype(np.float32), np.tile(mx[None], (H, 1)), my, cv2.INTER_NEAREST) > 0.5
        out = np.clip(img[:, x0:x0 + W] + 0.5, 0, 255).astype(np.uint8)
        frames.append(out)
        bc = refine_body(out, with_parts(out, bd[:, x0:x0 + W], fm[:, x0:x0 + W]))
        bodies.append(fix_body(out, bc))
        src_idx.append(-i - 1 if mirrored else i)
    return np.stack(frames), np.stack(bodies), src_idx, cfit, a.get('bad', [])


def hp_feat(img, body):
    g = cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    g = cv2.GaussianBlur(g, (0, 0), 2)
    hp = (g - cv2.GaussianBlur(g, (0, 0), 10)) * 0.04
    sil = cv2.GaussianBlur(body.astype(np.float32), (0, 0), 4) - 0.5
    f = np.concatenate([cv2.resize(hp, (W // 6, H // 6), interpolation=cv2.INTER_AREA).ravel(),
                        cv2.resize(sil, (W // 6, H // 6), interpolation=cv2.INTER_AREA).ravel() * 1.0])
    return f / (np.linalg.norm(f) + 1e-6)


def dtw_cycle(C):
    """Monotoner Weg von Bild 0 (Winkel 0) bis zum letzten Bild (Winkel 96 = 0): jeder Schritt geht im Video um 1
    weiter und im Winkel um 0, 1 oder 2 (Gemini dreht mal schneller, mal langsamer). Liefert [(Videobild, Winkel)]."""
    n, m = C.shape
    M = m + 1
    Cc = np.concatenate([C, C[:, :1]], 1)                  # Winkel 96 = Winkel 0
    D = np.full((n, M), np.inf)
    P = np.zeros((n, M), np.int8)
    D[0, :3] = Cc[0, :3] + np.arange(3) * 0.05             # Start nahe vorne
    for i in range(1, n):
        for step in (0, 1, 2):
            prev = np.full(M, np.inf)
            prev[step:] = D[i - 1, :M - step]
            better = prev + Cc[i] < D[i]
            D[i][better] = (prev + Cc[i])[better]
            P[i][better] = step
    j = M - 1 - int(np.argmin(D[-1, ::-1][:3]))             # Ende nahe vorne
    cost = D[-1, j] / n
    path = []
    for i in range(n - 1, -1, -1):
        path.append((i, j))
        j -= P[i, j]
    return path[::-1], float(cost)


def cmd_frames():
    ref = load_analysis(REF)
    only = [int(x) for x in sys.argv[2:]] or STAGES
    for s in only:
        if not os.path.exists(os.path.join(WORK, f'a{s}.npz')):
            print('fehlt Analyse', s)
            continue
        fr, bd, idx, cfit, bad = stage_frames(s, None if s == REF else ref)
        np.save(os.path.join(WORK, f's{s}_96.npy'), fr)
        np.save(os.path.join(WORK, f'b{s}_96.npy'), np.packbits(bd, axis=-1))
        print(f'Stufe {s}: Videobilder {idx}')
        if cfit:
            print('  Farbe', [(round(g, 3), round(o, 1)) for g, o in cfit])



# ---------- 5. Muskelmasken auf Stufe 2 und Drehfluss ----------
GROUPS = ['Brust', 'Rücken', 'Schultern', 'Bizeps', 'Trizeps', 'Beine', 'Po & Beinbeuger', 'Waden', 'Rumpf']
CH = GROUPS + ['shorts', 'frei']
SH, FREI = 9, 10
PO, BEINE = GROUPS.index('Po & Beinbeuger'), GROUPS.index('Beine')


def raster(polys):
    from PIL import ImageDraw
    img = Image.new('L', (W * 4, H * 4), 0)
    d = ImageDraw.Draw(img)
    for p in polys:
        d.polygon([(x * 4 + 2, y * 4 + 2) for x, y in p], fill=255)
    return np.asarray(img.resize((W, H), Image.BOX), np.float32) / 255


def dis(a, b, s=2, patch=8):
    g0 = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
    g1 = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
    d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_ULTRAFAST)
    d.setFinestScale(s - 1 if s > 0 else 0)
    d.setPatchSize(patch)
    d.setPatchStride(max(1, patch // 2))
    d.setGradientDescentIterations(25)
    d.setVariationalRefinementIterations(5)
    d.setUseSpatialPropagation(True)
    return d.calc(g0, g1, None)


def remap_stack(C, p):
    xx, yy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    mx, my = xx + p[..., 0], yy + p[..., 1]
    return np.stack([cv2.remap(c, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT) for c in C])


def mirror_x(img, xc):
    mx = np.tile((2 * np.float32(xc) - np.arange(img.shape[1], dtype=np.float32))[None], (img.shape[0], 1))
    my = np.tile(np.arange(img.shape[0], dtype=np.float32)[:, None], (1, img.shape[1]))
    return cv2.remap(img, mx, my, cv2.INTER_LINEAR)


def cloth_cand(img, plate):
    """Mögliche Shorts: dunkel, nicht hautwarm und nicht wie der Hintergrund. Der Hintergrund ist dunkles Petrol (Grün
    und Blau über Rot, Helligkeit wie im ruhenden Hintergrund), die Shorts sind neutral schwarz bis grau."""
    f = cv2.GaussianBlur(img.astype(np.float32), (0, 0), 1.5)
    lum = f.mean(-1)
    teal = (f[..., 1] + f[..., 0]) / 2 - f[..., 2]
    bg = (teal > 6.5) & (np.abs(lum - plate.mean(-1)) < 7)
    return (lum < 62) & ~skin_warm(img) & ~bg


def key_channels():
    import importlib
    import stufenmasken
    importlib.reload(stufenmasken)
    K = {}
    allk = {**stufenmasken.KEY, **{k2: stufenmasken.mirrored(k2) for k2 in stufenmasken.MIRROR}}
    for k, groups in allk.items():
        M = np.zeros((len(CH), H, W), np.float32)
        for name, polys in groups.items():
            M[CH.index(name)] = raster(polys)
        K[k] = M
    return K


def cmd_masks():
    S = np.load(os.path.join(WORK, f's{REF}_96.npy'))
    BD = np.unpackbits(np.load(os.path.join(WORK, f'b{REF}_96.npy')), axis=-1)[..., :W].astype(bool)
    ref = load_analysis(REF)
    xc = ref['ring'][0] - BAND[0] - int(round(ref['ring'][0] - BAND[0] - W / 2))
    plate = ref['plate'][:, int(round(ref['ring'][0] - BAND[0] - W / 2)):][:, :W]
    K = key_channels()
    KI = sorted(K)
    print('Schlüsselbilder:', KI)
    np.save(os.path.join(WORK, 'keys.npy'), np.stack([K[k] for k in KI]).astype(np.float16))
    np.save(os.path.join(WORK, 'keys_idx.npy'), np.array(KI))
    # Fluss zwischen Nachbarbildern (ringsum)
    FWD = [dis(S[k], S[(k + 1) % N]) for k in range(N)]       # k -> k+1
    BWD = [dis(S[(k + 1) % N], S[k]) for k in range(N)]       # k+1 -> k

    def carry(t, k):
        p = np.zeros((H, W, 2), np.float32)
        steps = (k - t) % N
        if steps <= N // 2:                                  # k liegt "vor" t: vorwärts verketten
            for j in range(steps):
                p = p + remap_stack(FWD[(t + j) % N].transpose(2, 0, 1), p).transpose(1, 2, 0)
        else:
            for j in range(N - steps):
                p = p + remap_stack(BWD[(t - j - 1) % N].transpose(2, 0, 1), p).transpose(1, 2, 0)
        return remap_stack(K[k], p)

    yy = np.mgrid[0:H, 0:W][0]
    G_all, SK_all, BD_all = [], [], []
    for t in range(N):
        if t in K:
            C = K[t]
        else:
            a = max([k for k in KI if k < t] or [KI[-1] - N])
            b = min([k for k in KI if k > t] or [KI[0] + N])
            w = (t - a) / (b - a)
            C = (1 - w) * carry(t, a % N) + w * carry(t, b % N)
        G, sk, bd = finish(S[t], C, BD[t], plate, yy, t)
        G_all.append(G); SK_all.append(sk); BD_all.append(bd)
    np.save(os.path.join(WORK, 'G.npy'), np.stack(G_all).astype(np.float16))
    np.save(os.path.join(WORK, 'SK.npy'), np.stack(SK_all).astype(np.float16))
    np.save(os.path.join(WORK, 'BD.npy'), np.stack(BD_all).astype(np.float16))
    print('Masken fertig')


WADEN, BRUST, RUMPF = GROUPS.index('Waden'), GROUPS.index('Brust'), GROUPS.index('Rumpf')


def anatomy(img, lab, skin, t):
    """Formen nach der Anatomie nachschärfen.
    Waden: nur der Wadenmuskel (hintere Hälfte des Unterschenkels, obere zwei Drittel, unten zur Achillessehne hin
    schmaler). Der Unterschenkel wird dafür zeilenweise als Zylinder gesehen: Aus der Lage im Querschnitt und dem
    Drehwinkel folgt, ob eine Stelle vorne (Schienbein) oder hinten liegt. So passt es in jedem Winkel ohne Zeichnen.
    Brust: Unterkante auf die Schattenlinie unter dem Brustmuskel; was darunter lag, gehört zum Rumpf."""
    lab = lab.copy()
    theta = np.deg2rad(t * 360.0 / N)
    calf = (lab == WADEN) & skin
    if calf.any():
        rows = np.nonzero(calf.any(1))[0]
        top, bot = rows.min(), rows.max()
        keep = np.zeros_like(calf)
        for y in rows:
            xs = np.nonzero(calf[y])[0]
            runs = np.split(xs, np.nonzero(np.diff(xs) > 2)[0] + 1)
            f = (y - top) / max(bot - top, 1)
            if f > 0.68 or f < 0.03:
                continue
            # oben zwei runde Köpfe, unten zur Achillessehne hin schmaler (nur noch die Mitte hinten)
            lim = 32 + 118 * np.clip((f - 0.36) / 0.32, 0, 1) ** 1.5 + 70 * np.clip(1 - f / 0.14, 0, 1) ** 2
            lim = np.deg2rad(min(lim, 179))
            for r in runs:
                if len(r) < 3:
                    continue
                u = (r - (r[0] + r[-1]) / 2) / max((r[-1] - r[0]) / 2, 1)
                d = np.angle(np.exp(1j * (np.arcsin(np.clip(u, -1, 1)) - theta)))
                keep[y, r[np.abs(d) > lim]] = True
        keep = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 2.5) > 0.5     # runde Formen
        lab[calf & ~keep] = 9
    chest = (lab == BRUST) & skin
    if chest.any() and ((lab == RUMPF) & skin).any():
        lum = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.5)
        gy = np.diff(lum, axis=0, append=lum[-1:])
        cols = np.nonzero(chest.any(0))[0]
        cut = np.full(W, -1.0)
        for x in cols:
            ys = np.nonzero(chest[:, x])[0]
            b = ys.max()
            if not ((lab[b + 1:b + 4, x] == RUMPF).any()):
                continue                                        # unten grenzt kein Rumpf an (Seite, Arm)
            lo, hi = max(ys.min() + 15, b - 24), b + 1
            if hi - lo < 4:
                continue
            seg = gy[lo:hi, x]
            if seg.min() < -2.5:
                cut[x] = lo + int(np.argmin(seg)) + 1
        ok = cut >= 0
        if ok.sum() >= 6:
            xs = np.nonzero(ok)[0]
            line = np.interp(np.arange(W), xs, cut[ok])
            line = nd.median_filter(line, size=11)
            line = nd.gaussian_filter1d(line, 4.0)
            yy = np.mgrid[0:H, 0:W][0]
            span = np.zeros(W, bool)
            span[xs.min():xs.max() + 1] = True
            below = chest & (yy >= line[None, :]) & span[None, :]
            lab[below] = RUMPF
    return lab


def finish(img, C, body0, plate, yy, t=0):
    # Shorts aus der Farbe, nahe der übertragenen Form (Hände davor sind hautwarm und fallen heraus)
    near = ((C[SH] > 0.5) | (nd.binary_dilation(C[SH] > 0.5, iterations=10) & nd.binary_dilation(body0, iterations=2))) & (yy > 270) & (yy < 470)
    # Stoff: dunkel (cloth_cand) oder hell-neutral im Körper (Etikett, Bund, Glanz)
    f = cv2.GaussianBlur(img.astype(np.float32), (0, 0), 1.0)
    neutral = (np.abs(f[..., 2] - f[..., 0]) < 12) & ((f[..., 1] + f[..., 0]) / 2 - f[..., 2] < 4) & (f.mean(-1) > 30) & (f.mean(-1) < 200)
    cc = nd.binary_opening((cloth_cand(img, plate) | (neutral & nd.binary_dilation(body0, iterations=1) & ~skin_warm(img))) & near, np.ones((3, 3)))
    body = nd.binary_closing(body0 | cc, np.ones((5, 5)))
    shorts = nd.binary_closing(body & cc, np.ones((5, 5))) & body & ~skin_warm(img)
    # Löcher in den Shorts: Glanz, Etikett und Bund gehören zum Stoff; nur deutlich hautwarme Flächen (Hände)
    # bleiben Haut
    holes = nd.binary_fill_holes(shorts) & ~shorts
    lb, n = nd.label(holes)
    if n:
        f = img.astype(np.float32)
        idx = np.arange(1, n + 1)
        area = nd.sum(holes, lb, idx)
        warm = nd.mean(f[..., 2] - f[..., 0], lb, idx)
        shorts = shorts | np.isin(lb, idx[(area < 200) | (warm < 12)])
    lb, n = nd.label(shorts)
    if n > 1:
        shorts = np.isin(lb, 1 + np.nonzero(nd.sum(shorts, lb, range(1, n + 1)) >= 600)[0])
    skin = body & ~shorts
    # Haut: 9 Gruppen + sonstige Haut (Kopf, Hals, Unterarme, Hände, Knie, Füße = Klasse 9). Neu sichtbare Stellen
    # am Rand erben die nächste bekannte Klasse.
    L = np.concatenate([C[:9], (1 - np.clip(C[:9].sum(0), 0, 1))[None] * 0.6])
    L = np.stack([cv2.GaussianBlur(l, (0, 0), 1.2) for l in L])
    lab = np.argmax(L, 0)
    lab[C[FREI] > 0.5] = 9
    cols = shorts.any(0)
    top = np.where(cols, shorts.argmax(0), H)
    bot = np.where(cols, H - 1 - shorts[::-1].argmax(0), -1)
    inside = (yy > top[None, :]) & (yy < bot[None, :] - 4)
    lab[skin & inside & ((lab == BEINE) | (lab == PO))] = 9   # Hände vor den Shorts sind nie Bein oder Po
    rows = np.nonzero(shorts.sum(1) > 6)[0]
    if len(rows):                                             # Haut auf Höhe der Shorts: Hände und Unterarme
        band = (yy > rows.min() + 8) & (yy < rows.max() - 6)
        lab[skin & band] = 9
    cb, cp = cv2.GaussianBlur(C[BEINE], (0, 0), 1.5), cv2.GaussianBlur(C[PO], (0, 0), 1.5)
    under = np.where(cb >= cp, BEINE, PO)                         # jede Stelle der Shorts gehört zu Bein oder Po
    lab = anatomy(img, lab, skin, t)
    G = np.zeros((9, H, W), np.float32)
    for g in range(9):
        m = (lab == g) & skin
        if g in (BEINE, PO):
            m = m | (shorts & (under == g))
        m = nd.binary_opening(m, np.ones((3, 3)))
        if g == RUMPF and m.any():                                   # Bauch ist ein Stück, nichts am Arm
            core = nd.binary_opening(m, np.ones((5, 5)))
            lb, n = nd.label(core)
            if n:
                big = lb == 1 + int(np.argmax(nd.sum(core, lb, range(1, n + 1))))
                m = m & nd.binary_dilation(big, iterations=3)
        lb, n = nd.label(m)
        if n > 1:
            sz = nd.sum(m, lb, range(1, n + 1))
            m = np.isin(lb, 1 + np.nonzero(sz >= 0.0005 * W * H)[0])
        G[g] = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2)
    sk = cv2.GaussianBlur(skin.astype(np.float32), (0, 0), 1.2)
    bd = cv2.GaussianBlur(body.astype(np.float32), (0, 0), 1.2)
    return G, sk, bd



# ---------- 4. Fluss zwischen Stufe 2 und den anderen Stufen ----------
XS = 0.5                                  # Pixel je Stufe im Flussbild (±64 px)
FW, FH = W // 4, H // 4


def features(img, body, plate):
    """Merkmalskanäle für die Ausrichtung: Abstandsfelder von Körper, Shorts und Haut, dazu Helligkeit im Körper."""
    yy = np.mgrid[0:H, 0:W][0]
    sh = body & cloth_cand(img, plate) & (yy > 270) & (yy < 470)
    sh = nd.binary_opening(sh, np.ones((3, 3)))
    sk = body & ~sh
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    g = (g - cv2.GaussianBlur(g, (0, 0), 15)) * body
    return [ausrichten.sdf(body), ausrichten.sdf(sh, 25), ausrichten.sdf(sk, 25), g * 0.6]


def cmd_flow():
    ref = load_analysis(REF)
    x0 = int(round(ref['ring'][0] - BAND[0] - W / 2))
    plate = ref['plate'][:, x0:x0 + W]
    S2 = np.load(os.path.join(WORK, f's{REF}_96.npy'))
    B2 = np.unpackbits(np.load(os.path.join(WORK, f'b{REF}_96.npy')), axis=-1)[..., :W].astype(bool)
    only = [int(x) for x in sys.argv[2:]] or [s for s in STAGES if s != REF]
    half = lambda c: cv2.resize(c, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    for s in only:
        Ss = np.load(os.path.join(WORK, f's{s}_96.npy'))
        Bs = np.unpackbits(np.load(os.path.join(WORK, f'b{s}_96.npy')), axis=-1)[..., :W].astype(bool)
        D, E = [], []
        prev = None
        mx = 0
        for k in range(N):
            fa = [half(c) for c in features(S2[k], B2[k], plate)]
            fb = [half(c) for c in features(Ss[k], Bs[k], plate)]
            u = ausrichten.demons(fa, fb, [1.0, 0.7, 0.5, 0.25], levels=4, iters=(80, 60, 40, 25),
                                  init=None if prev is None else cv2.resize(prev, (W // 2, H // 2)) / 2)
            u = cv2.resize(u, (W, H)) * 2
            prev = u
            d = ausrichten.extend_outside(u, B2[k])
            e = ausrichten.extend_outside(ausrichten.invert(u), Bs[k])
            mx = max(mx, np.abs(d).max(), np.abs(e).max())
            D.append(cv2.resize(d, (FW, FH), interpolation=cv2.INTER_AREA))
            E.append(cv2.resize(e, (FW, FH), interpolation=cv2.INTER_AREA))
        np.save(os.path.join(WORK, f'x{s}.npy'), np.stack([np.stack(D), np.stack(E)]).astype(np.float32))
        print(f'Stufe {s}: Fluss fertig, größte Verschiebung {mx:.1f} px')


# ---------- 6. Ausgabe ----------
def sheet(tiles, cols=8):
    h, w = tiles[0].shape[:2]
    rows = (len(tiles) + cols - 1) // cols
    out = np.zeros((rows * h, cols * w) + tiles[0].shape[2:], tiles[0].dtype)
    for i, t in enumerate(tiles):
        out[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w] = t
    return out


def q8(f, scale):
    return np.clip(np.round(f / scale + 128), 0, 255).astype(np.uint8)


def cmd_export():
    os.makedirs(OUT, exist_ok=True)
    ref = load_analysis(REF)
    xb = int(round(ref['ring'][0] - BAND[0] - W / 2))
    xfull = BAND[0] + xb
    S2 = np.load(os.path.join(WORK, f's{REF}_96.npy'))
    # Stufenbilder
    union = np.zeros((H, W), bool)
    for s in STAGES:
        Ss = np.load(os.path.join(WORK, f's{s}_96.npy'))
        Bs = np.unpackbits(np.load(os.path.join(WORK, f'b{s}_96.npy')), axis=-1)[..., :W].astype(bool)
        union |= Bs.any(0)
        for i in range(N // 8):
            t = [cv2.cvtColor(Ss[i * 8 + j], cv2.COLOR_BGR2RGB) for j in range(8)]
            Image.fromarray(sheet(t)).save(os.path.join(OUT, f's{s}_{i}.webp'), quality=84, method=6)
    # Masken (1/3 Auflösung)
    G = np.load(os.path.join(WORK, 'G.npy')).astype(np.float32)
    SK = np.load(os.path.join(WORK, 'SK.npy')).astype(np.float32)
    BD = np.load(os.path.join(WORK, 'BD.npy')).astype(np.float32)
    mw, mh = W // 3, H // 3
    small = lambda c: cv2.resize(c, (mw, mh), interpolation=cv2.INTER_AREA)
    for j in range(3):
        tiles = [np.clip(np.stack([small(G[k, j * 3 + c]) for c in range(3)], -1) * 255 + 0.5, 0, 255).astype(np.uint8) for k in range(N)]
        save_data(sheet(tiles), f'm{j}')
    tiles = [np.clip(np.stack([small(SK[k]), small(BD[k]), np.zeros((mh, mw), np.float32)], -1) * 255 + 0.5, 0, 255).astype(np.uint8) for k in range(N)]
    save_data(sheet(tiles), 'm3')
    # Drehfluss von Stufe 2 (Viertelauflösung, links k -> k+1, rechts k+1 -> k)
    tiles = []
    BD2 = np.load(os.path.join(WORK, 'BD.npy')).astype(np.float32) > 0.5
    for k in range(N):
        a, b = dis(S2[k], S2[(k + 1) % N]), dis(S2[(k + 1) % N], S2[k])
        a = ausrichten.extend_outside(np.stack([cv2.GaussianBlur(a[..., c], (0, 0), 1.5) for c in range(2)], -1), BD2[k])
        b = ausrichten.extend_outside(np.stack([cv2.GaussianBlur(b[..., c], (0, 0), 1.5) for c in range(2)], -1), BD2[(k + 1) % N])
        a = cv2.resize(a, (FW, FH), interpolation=cv2.INTER_AREA)
        b = cv2.resize(b, (FW, FH), interpolation=cv2.INTER_AREA)
        t = np.concatenate([q8(a, 0.5), q8(b, 0.5)], 1)
        tiles.append(np.concatenate([t, np.full(t.shape[:2] + (1,), 128, np.uint8)], -1))
    save_data(sheet(tiles), 'turn')
    # Fluss zwischen den Stufen (Maßstab so, dass die größte Verschiebung hineinpasst)
    global XS
    big = max(float(np.abs(np.load(os.path.join(WORK, f'x{s}.npy'))).max()) for s in STAGES if s != REF)
    XS = max(0.5, np.ceil(big / 120 * 4) / 4)
    for s in STAGES:
        if s == REF:
            continue
        X = np.load(os.path.join(WORK, f'x{s}.npy'))
        tiles = []
        for k in range(N):
            t = np.concatenate([q8(X[0, k], XS), q8(X[1, k], XS)], 1)
            tiles.append(np.concatenate([t, np.full(t.shape[:2] + (1,), 128, np.uint8)], -1))
        save_data(sheet(tiles), f'x{s}')
    export_sdf(ref, xb, mw, mh)
    # Hintergrund in voller Breite
    full = read_frames(os.path.join(SRC, f'stufe{REF}.mp4'))[::6]
    plate = np.median(full, 0).astype(np.float32)
    plate[:, BAND[0]:BAND[1]] = ref['plate']
    Image.fromarray(cv2.cvtColor(np.clip(plate + 0.5, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)).save(os.path.join(OUT, 'plate.jpg'), quality=88)
    ys, xs = np.nonzero(union)
    m = 14
    focus = [int(max(0, xs.min() - m)), int(max(0, ys.min() - m)), int(min(W, xs.max() + m)), int(min(H, ys.max() + m))]
    meta = dict(v=time_tag(), n=N, cols=8, w=W, h=H, stages=len(STAGES), focus=focus, plate=[xfull, 0, 1280, H],
                marks=dict(stand=0, q34=10, side=24, back=48), xs=XS, xw=FW, xh=FH, fs=0.5, fw=FW, fh=FH, mw=mw, mh=mh, sk=SDF_K)
    json.dump(meta, open(os.path.join(OUT, 'stufen.json'), 'w'))
    print('Ausgabe fertig', meta)


def export_sdf(ref, xb, mw, mh):
    """Abstandsfelder je Stufe (1/3 Auflösung, links Körper, rechts Shorts, als Graubild). Beim Überblenden wird daraus
    der gemeinsame Umriss gerechnet, damit an Körperrand und Bund keine durchscheinenden Doppelkanten entstehen. Die
    Felder sind glatt, deshalb reicht verlustbehaftetes WebP (Fehler am Rand meist unter 1 px)."""
    plate2 = ref['plate'][:, xb:xb + W]
    for s in STAGES:
        Ss = np.load(os.path.join(WORK, f's{s}_96.npy'))
        Bs = np.unpackbits(np.load(os.path.join(WORK, f'b{s}_96.npy')), axis=-1)[..., :W].astype(bool)
        tiles = [np.concatenate([sdf_small(Bs[k], mw, mh), sdf_small(shorts_of(Ss[k], Bs[k], plate2), mw, mh)], 1)
                 for k in range(N)]
        g = sheet(tiles)
        Image.fromarray(np.repeat(g[..., None], 3, -1)).save(os.path.join(OUT, f'a{s}.webp'), quality=92, method=6)
        if s == REF:
            continue
        # Verlässlichkeit der Ausrichtung (auf dem Raster von Stufe 2): Wo Stufe s nach dem Fluss trotzdem anders
        # aussieht (Hand an anderer Stelle, Arm vor oder hinter dem Körper), wechselt die Anzeige rasch statt halb
        # zu überblenden.
        X = np.load(os.path.join(WORK, f'x{s}.npy'))
        S2 = np.load(os.path.join(WORK, f's{REF}_96.npy'), mmap_mode='r')
        B2 = np.unpackbits(np.load(os.path.join(WORK, f'b{REF}_96.npy')), axis=-1)[..., :W].astype(bool)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        tiles = []
        for k in range(N):
            d = cv2.resize(X[0, k], (W, H), interpolation=cv2.INTER_LINEAR)
            ws = cv2.remap(Ss[k].astype(np.float32), xx + d[..., 0], yy + d[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            wb = cv2.remap(Bs[k].astype(np.float32), xx + d[..., 0], yy + d[..., 1], cv2.INTER_LINEAR) > 0.5
            g2 = cv2.GaussianBlur(cv2.cvtColor(np.asarray(S2[k]), cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.5)
            gs = cv2.GaussianBlur(cv2.cvtColor(np.clip(ws, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.5)
            r = np.abs(g2 - gs) * (B2[k] | wb)
            r = cv2.GaussianBlur(nd.maximum_filter(r, 7), (0, 0), 3)
            tiles.append(np.clip(cv2.resize(r, (mw, mh), interpolation=cv2.INTER_AREA) / 50 * 255, 0, 255).astype(np.uint8))
        g = sheet(tiles)
        Image.fromarray(np.repeat(g[..., None], 3, -1)).save(os.path.join(OUT, f'k{s}.webp'), quality=85, method=6)


def cmd_sdf():
    ref = load_analysis(REF)
    xb = int(round(ref['ring'][0] - BAND[0] - W / 2))
    export_sdf(ref, xb, W // 3, H // 3)
    p = os.path.join(OUT, 'stufen.json')
    meta = json.load(open(p))
    meta.update(v=time_tag(), sk=SDF_K)
    json.dump(meta, open(p, 'w'))
    print('Abstandsfelder fertig')


SDF_K = 6.0                               # Stufen je Bildpunkt im Abstandsfeld (128 = Rand, ±21 px)


def with_parts(img, body, fig):
    """Abgesetzte Körperteile wieder dazunehmen: Die Körpermaske behält nur das größte Stück, eine Hand oder ein Arm
    hinter dem Körper steht aber oft frei daneben. Übernommen werden Stücke der Figurmaske über den Fußsohlen, die
    überwiegend aus Haut bestehen."""
    if not body.any():
        return body
    floor = np.nonzero(body.any(1))[0].max() - 4
    f = fig & ~nd.binary_dilation(body, iterations=1)
    f[floor:] = False
    lab, n = nd.label(f)
    if not n:
        return body
    idx = np.arange(1, n + 1)
    sz = nd.sum(f, lab, idx)
    warm = nd.sum(skin_warm(img) & f, lab, idx)
    keep = idx[(sz >= 150) & (warm >= 0.4 * sz)]
    return body | np.isin(lab, keep)


def refine_body(img, body):
    """Körpermaske an den Farben nachschärfen (GrabCut): Die Erkennung über den geschätzten Hintergrund nimmt im
    Dunkeln neben der Figur gern Hintergrund mit (Beulen neben Shorts und Händen). Sicher Körper ist das Innere und
    warme Haut, sicher Hintergrund alles weiter als 20 px entfernt; dazwischen entscheiden die Farbmodelle. Abgesetzte
    Teile (eine Hand hinter dem Körper) bleiben erhalten."""
    if not body.any():
        return body
    ys, xs = np.nonzero(body)
    y0, y1 = max(0, ys.min() - 30), min(body.shape[0], ys.max() + 3)
    x0, x1 = max(0, xs.min() - 30), min(body.shape[1], xs.max() + 31)
    im = np.ascontiguousarray(img[y0:y1, x0:x1])
    b = body[y0:y1, x0:x1].copy()
    # fast schwarzer, neutraler Stoff auf Hüfthöhe innerhalb der Körperbreite gehört dazu, auch wenn ihn die
    # Hintergrund-Erkennung übersehen hat (er ist dunkler als der Hintergrund, aber nicht petrolfarben)
    f = cv2.GaussianBlur(im.astype(np.float32), (0, 0), 1.5)
    black = (((f[..., 1] + f[..., 0]) / 2 - f[..., 2]) < 3) & (f.mean(-1) < 70) & ~skin_warm(im)
    yy = np.mgrid[y0:y1, x0:x1][0]
    # Schritt: oberste Zeile, ab der in der Körpermitte bis unten Hintergrund ist (Lücke zwischen den Beinen);
    # darunter wird nichts ergänzt
    rows = [r for r in range(b.shape[0]) if 280 < r + y0 < 480 and b[r].any()]
    crotch = b.shape[0]
    if rows:
        cx = int(np.median(np.nonzero(b[rows])[1]))
        for r in range(max(rows), min(rows) - 1, -1):
            if b[r, max(0, cx - 3):cx + 4].any():
                break
            crotch = r
    span = np.zeros_like(b)
    for r in range(min(b.shape[0], crotch - 3)):
        if 280 < r + y0 < 480:
            xs = np.nonzero(b[r])[0]
            if len(xs):
                span[r, xs.min():xs.max() + 1] = True
    b |= nd.binary_opening(black & span, np.ones((5, 5)))
    m = np.full(b.shape, cv2.GC_PR_BGD, np.uint8)
    m[b] = cv2.GC_PR_FGD
    m[nd.binary_erosion(b, iterations=25)] = cv2.GC_FGD
    m[~nd.binary_dilation(b, iterations=20)] = cv2.GC_BGD
    m[skin_warm(im) & nd.binary_erosion(b, iterations=2)] = cv2.GC_FGD
    m[black & nd.binary_erosion(b, iterations=3) & (yy > 280) & (yy < min(480, y0 + crotch - 3))] = cv2.GC_FGD   # sicher Shorts
    m[-3:] = np.where(m[-3:] == cv2.GC_FGD, cv2.GC_FGD, cv2.GC_BGD)
    cv2.grabCut(im, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    r = nd.binary_opening((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD), np.ones((3, 3)))
    lab, n = nd.label(r)
    if n > 1:
        r = np.isin(lab, 1 + np.nonzero(nd.sum(r, lab, range(1, n + 1)) >= 150)[0])
    holes = nd.binary_fill_holes(r) & ~r
    lb, n = nd.label(holes)
    if n:
        r |= np.isin(lb, 1 + np.nonzero(nd.sum(holes, lb, range(1, n + 1)) < 400)[0])
    out = np.zeros_like(body)
    out[y0:y1, x0:x1] = r
    return out


def neutral_dark(img, lum_max):
    """Dunkles, farbneutrales Schwarz bis Grau (Shorts): weder hautwarm noch petrolfarben wie der Hintergrund."""
    f = cv2.GaussianBlur(img.astype(np.float32), (0, 0), 1.5)
    teal = (f[..., 1] + f[..., 0]) / 2 - f[..., 2]
    return (teal < 5.5) & (f.mean(-1) < lum_max) & ~skin_warm(img)


def crotch_fix(img, body, cx):
    """Schritt von vorne und hinten: Über dem Saum der Shorts ist alles Dunkle in der Mitte Stoff (auch die Falte
    zwischen den Pobacken), darunter ist alles Dunkle zwischen den Beinen Hintergrund. Der Saum wird links und rechts
    der Mitte an den Beinen gemessen und dazwischen gerade verbunden. Nur wenn die Beine unten getrennt stehen."""
    h, w = body.shape
    if body[478, max(0, cx - 2):cx + 3].any():
        return body                                       # Seitenansicht: Beine decken sich
    sh = shorts_of(img, body)
    def hem(x0, x1):
        ys = [np.nonzero(sh[:, x])[0].max() for x in range(max(0, x0), min(w, x1)) if sh[:, x].any()]
        return float(np.median(ys)) if len(ys) >= 5 else None
    hl, hr = hem(cx - 70, cx - 25), hem(cx + 25, cx + 70)
    if hl is None or hr is None:
        return body
    top = np.nonzero(sh.any(1))[0].min()
    f = cv2.GaussianBlur(img.astype(np.float32), (0, 0), 1.5)
    dark = (f.mean(-1) < 70) & ~skin_warm(img)
    yy, xx = np.mgrid[0:h, 0:w]
    hy = hl + (hr - hl) * np.clip((xx - (cx - 47)) / 94.0, 0, 1)
    mid = np.abs(xx - cx) <= 30
    span = np.zeros_like(body)
    for r in range(top, min(h, int(max(hl, hr)) + 1)):
        xs = np.nonzero(body[r])[0]
        if len(xs):
            span[r, xs.min():xs.max() + 1] = True
    b = body | (mid & dark & span & (yy > top) & (yy < hy - 1))
    b &= ~(mid & dark & (yy > hy + 3))
    return nd.binary_opening(b, np.ones((3, 3))) | (b & skin_warm(img))


def fix_body(img, body):
    """Löcher in den Shorts schließen: Sehr dunkle Stellen im Stoff weichen kaum vom Hintergrund ab und fehlen sonst in
    der Körpermaske. Ergänzt wird nur dunkles Neutral, das senkrecht zwischen erkannten Shorts-Teilen liegt und an den
    Körper grenzt (Lücken zwischen Arm und Rumpf oder zwischen den Beinen bleiben frei)."""
    h, w = body.shape
    # Lücke zwischen den Beinen unter dem Schritt: dunkles Petrol ist Hintergrund, auch wenn sie umschlossen ist
    f = cv2.GaussianBlur(img.astype(np.float32), (0, 0), 1.5)
    yy = np.mgrid[0:h, 0:w][0]
    gap = (((f[..., 1] + f[..., 0]) / 2 - f[..., 2]) >= 3.5) & (f.mean(-1) < 45) & ~skin_warm(img) & (yy > 380) & (yy < 480)
    band = body[380:480]
    if band.any():
        cx = int(np.median(np.nonzero(band)[1]))
        gap[:, :max(0, cx - 25)] = False                 # nur in der Körpermitte (Ränder der Shorts im Randlicht bleiben)
        gap[:, cx + 26:] = False
        body = body & ~nd.binary_opening(gap & body, np.ones((3, 3)))
        body = crotch_fix(img, body, cx)
    sh = shorts_of(img, body)
    span = np.zeros_like(body)
    for x in range(w):                                  # senkrecht zwischen Shorts oben und unten (Bund bis Saum)
        ys = np.nonzero(sh[:, x])[0]
        if len(ys) > 1:
            gaps = np.nonzero(np.diff(ys) > 1)[0]
            for g in gaps:
                if ys[g + 1] - ys[g] < 140:
                    span[ys[g]:ys[g + 1] + 1, x] = True
    cand = nd.binary_opening(neutral_dark(img, 90) & span, np.ones((3, 3)))
    lab, n = nd.label(cand | body)
    keep = np.unique(lab[body])
    b = body | (np.isin(lab, keep[keep > 0]) & cand)
    holes = nd.binary_fill_holes(b) & ~b
    lb, n = nd.label(holes)
    if n:
        idx = np.arange(1, n + 1)
        area = nd.sum(holes, lb, idx)
        insh = nd.sum(holes & span, lb, idx)
        f = cv2.GaussianBlur(img.astype(np.float32), (0, 0), 1.5)
        black = (((f[..., 1] + f[..., 0]) / 2 - f[..., 2]) < 4) & (f.mean(-1) < 70) & ~skin_warm(img)
        dark = nd.sum(holes & black, lb, idx)                      # fast schwarzer Stoff, kein Petrol-Hintergrund
        b |= np.isin(lb, idx[(area < 1500) | (insh > 0.6 * area) | (dark > 0.7 * area)])
    return b


def shorts_of(img, body, plate=None):
    """Shorts als Fläche: dunkles Neutral im Körper auf Hüfthöhe, kleine Lücken (Glanz in den Falten) geschlossen,
    Hände davor bleiben Haut."""
    yy = np.mgrid[0:H, 0:W][0]
    f = cv2.GaussianBlur(img.astype(np.float32), (0, 0), 1.5)
    neutral = (np.abs(f[..., 2] - f[..., 0]) < 14) & (((f[..., 1] + f[..., 0]) / 2 - f[..., 2]) < 9) & (f.mean(-1) < 200)
    sh = body & neutral & ~skin_warm(img) & (yy > 250) & (yy < 480)      # auch glänzende Stellen im Stoff
    sh = nd.binary_opening(sh, np.ones((3, 3)))
    warm_big = nd.binary_opening(skin_warm(img), np.ones((5, 5)))              # Haut (Hände), aber keine Nähte
    sh = nd.binary_closing(sh, np.ones((9, 9))) & body & ~warm_big            # Nähte und Glanzlinien im Stoff
    sh = nd.binary_opening(sh, np.ones((7, 7)))                                # schmale dunkle Hautkanten im Randlicht
    lab, n = nd.label(sh)
    if n > 1:                                   # Stücke neben einer Hand vor den Shorts bleiben, Krümel nicht
        idx = np.arange(1, n + 1)
        sz = nd.sum(sh, lab, idx)
        cy = np.array([c[0] for c in nd.center_of_mass(sh, lab, idx)])
        sh = np.isin(lab, idx[(sz >= max(300, 0.03 * sz.max())) & (cy > 330)])
    holes = nd.binary_fill_holes(sh) & ~sh & ~warm_big
    lb, n = nd.label(holes)
    if n:
        sh |= np.isin(lb, 1 + np.nonzero(nd.sum(holes, lb, range(1, n + 1)) < 400)[0])
    return sh & body


def sdf_small(m, w, h):
    """Vorzeichenbehafteter Abstand zum Rand (innen positiv) in Bildpunkten der vollen Auflösung, verkleinert,
    begrenzt auf ±20 px."""
    if not m.any():
        d = np.full(m.shape, -40.0, np.float32)
    else:
        d = (np.where(m, nd.distance_transform_edt(m) - 0.5, 0) - np.where(m, 0, nd.distance_transform_edt(~m) - 0.5)).astype(np.float32)
    d = cv2.resize(d, (w, h), interpolation=cv2.INTER_AREA)
    return np.clip(np.round(128 + np.clip(d, -20, 20) * SDF_K), 0, 255).astype(np.uint8)


def save_data(arr, name):
    """Datenbild (Masken, Fluss) verlustfrei als WebP; deckend, damit beim Dekodieren nichts umgerechnet wird."""
    if arr.shape[-1] == 3:
        arr = np.concatenate([arr, np.full(arr.shape[:2] + (1,), 255, np.uint8)], -1)
    Image.fromarray(arr[..., :3]).save(os.path.join(OUT, name + '.webp'), lossless=True, quality=100, method=6)


def time_tag():
    import time
    return time.strftime('%y%m%d%H%M')


if __name__ == '__main__':
    {'analyse': cmd_analyse, 'bilder': cmd_frames, 'masken': cmd_masks, 'fluss': cmd_flow, 'export': cmd_export, 'abstand': cmd_sdf}[sys.argv[1]]()
