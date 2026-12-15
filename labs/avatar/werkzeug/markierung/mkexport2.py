"""Markierung im Gemini-Look für alle Muskelgruppen: Zuordnungsbogen (je Winkelbild, 1/3 Auflösung) und Texturatlas."""
import numpy as np, cv2, sys, json, os, pickle
sys.path.insert(0, '.')
from PIL import Image
from scipy import ndimage as nd
H, W, N = 720, 432, 96
MW, MH = W // 3, H // 3
OUT = '../../assets'
WK = '../arbeit/'
S2 = np.load(WK + 's2_96.npy', mmap_mode='r')
BD = np.load(WK + 'BD.npy', mmap_mode='r')
GROUPS = ['Brust', 'Rücken', 'Schultern', 'Bizeps', 'Trizeps', 'Beine', 'Po & Beinbeuger', 'Waden', 'Rumpf']
K0 = {'Brust': 0, 'Rumpf': 0, 'Bizeps': 0, 'Schultern': 0, 'Beine': 0,
      'Rücken': 48, 'Trizeps': 48, 'Po & Beinbeuger': 48, 'Waden': 48}
ty, tx = np.mgrid[0:MH, 0:MW].astype(np.float32)
cx, cy = 3 * tx + 1.0, 3 * ty + 1.0
GUT = 3  # Rand zwischen den Atlaskacheln


def sdf(m):
    m = m > 0.5
    return (cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5)).astype(np.float32)


# Je Gruppe und Bild: Felder auf 1/3 Auflösung (u, v im Vorbild, Randabstand mit Abschwächung dünner Reste)
def lowres(fields, thin):
    out = []
    for uv, sdf_ in fields:
        if sdf_.max() < 0.5: continue
        # Abschwächung je Teilfläche: schmale oder winzige Reste blenden aus, große Flächen bleiben unverändert
        n, lab = cv2.connectedComponents((sdf_ > 0).astype(np.uint8))
        mxs = np.asarray(nd.maximum(sdf_, lab, index=np.arange(1, n)), np.float32)
        area = np.bincount(lab.ravel(), minlength=n)[1:]
        off = thin * (1 - np.clip((mxs - 4.0) / 3.0, 0, 1)) + 12.0 * (area < 150)   # Krümel ganz weg
        off = np.concatenate([[0.0], off]).astype(np.float32)
        idx = nd.distance_transform_edt(lab == 0, return_distances=False, return_indices=True)
        sd = sdf_ - off[lab[idx[0], idx[1]]]
        out.append((cv2.remap(uv[..., 0], cx, cy, cv2.INTER_LINEAR), cv2.remap(uv[..., 1], cx, cy, cv2.INTER_LINEAR),
                    cv2.remap(sdf_, cx, cy, cv2.INTER_LINEAR, borderValue=-99), cv2.remap(sd, cx, cy, cv2.INTER_LINEAR, borderValue=-99)))
    return out
# Kacheln: je Gruppe ein Vorbild oder mehrere (Beine), jedes Winkelbild nutzt genau eine Kachel seiner Gruppe
TILES = []          # (gruppe, textur, {bild: [felder]}, bezugswinkel oder None)
B = np.load('brust_uv.npz')
TILES.append(('Brust', cv2.imread('vorbild/gemini_brust_vorbild.png'),
              {k: lowres([(B[f'{s}{k}_uv'], B[f'{s}{k}_sd'].astype(np.float32)) for s in 'LR' if f'{s}{k}_uv' in B.files], 3.0) for k in range(N)}, None))
for g in GROUPS[1:]:
    if os.path.exists(f'res3_{g}.pkl'):
        refs, pick = pickle.load(open(f'res3_{g}.pkl', 'rb'))
        for K, (f, tex) in sorted(refs.items()):
            TILES.append((g, tex, {k: lowres([(f[k][0], f[k][1].astype(np.float32))], 12.0) for k in f}, K))
        del refs
    else:
        O, R, texe, kc = pickle.load(open(f'res2_{g}.pkl', 'rb'))
        TILES.append((g, texe, {k: lowres([(O[k][0], O[k][1].astype(np.float32))], 12.0) for k in range(N)}, K0[g]))
        del O, R

# Genutzter Ausschnitt je Kachel (Punkte innerhalb des Rands + Schein-Saum)
rects = []
for g, tex, low, K in TILES:
    us = [uu[sd0 > -2] for fl in low.values() for uu, vv, sd0, sd in fl]
    vs = [vv[sd0 > -2] for fl in low.values() for uu, vv, sd0, sd in fl]
    th, tw = tex.shape[:2]
    if not us: rects.append((0, 0, 2, 2)); continue
    u = np.concatenate(us); v = np.concatenate(vs)
    x0 = int(max(0, np.floor(np.percentile(u, 0.05)) - 5)); x1 = int(min(tw, np.ceil(np.percentile(u, 99.95)) + 6))
    y0 = int(max(0, np.floor(np.percentile(v, 0.05)) - 5)); y1 = int(min(th, np.ceil(np.percentile(v, 99.95)) + 6))
    rects.append((x0, y0, x1, y1))

# Regalpacken, Atlasbreite 1024
AWMAX = 1024
order = sorted(range(len(TILES)), key=lambda i: -(rects[i][3] - rects[i][1]))
place, x, y, rowh = {}, 0, 0, 0
for i in order:
    x0, y0, x1, y1 = rects[i]; w, h = x1 - x0 + 2 * GUT, y1 - y0 + 2 * GUT
    if x + w > AWMAX: x, y, rowh = 0, y + rowh, 0
    place[i] = (x + GUT, y + GUT); x += w; rowh = max(rowh, h)
AH = y + rowh
AW = max(place[i][0] + rects[i][2] - rects[i][0] + GUT for i in range(len(TILES)))
atlas = np.zeros((AH, AW, 3), np.uint8)
for i, (g, tex, low, K) in enumerate(TILES):
    x0, y0, x1, y1 = rects[i]; px, py = place[i]
    pad = cv2.copyMakeBorder(tex[y0:y1, x0:x1], GUT, GUT, GUT, GUT, cv2.BORDER_REPLICATE)
    atlas[py - GUT:py + y1 - y0 + GUT, px - GUT:px + x1 - x0 + GUT] = pad
Image.fromarray(cv2.cvtColor(atlas, cv2.COLOR_BGR2RGB)).save(os.path.join(OUT, 'mk_atlas.webp'), quality=90, method=6)

# Licht des Avatars: Helligkeit der Haut, weich gemittelt (Shorts und Hintergrund zählen nicht, sonst entstehen am
# Bund und am Rand Streifen). Der Ausgleich je Bildpunkt ist heutiges Licht / Licht an der Vorbildstelle im
# Bezugswinkel, so bleibt das Vorbild dort unverändert und folgt sonst Licht und Schatten.
SK = np.load(WK + 'SK.npy', mmap_mode='r')
_L = {}
def light(k):
    if k not in _L:
        im = np.asarray(S2[k]).astype(np.float32) / 255
        Y = im[..., 2] * 0.299 + im[..., 1] * 0.587 + im[..., 0] * 0.114
        sk = (np.asarray(SK[k]) > 0.5).astype(np.float32)
        g8 = lambda a: cv2.GaussianBlur(a, (0, 0), 8); g24 = lambda a: cv2.GaussianBlur(a, (0, 0), 24)
        _L[k] = (g8(Y * sk) + 0.05 * g24(Y * sk)) / (g8(sk) + 0.05 * g24(sk) + 1e-4)
    return _L[k]
BL = {}
for i, (g, tex, low, K) in enumerate(TILES):
    if K is None:
        m = np.zeros((H, W), bool)
        for uu, vv, sd0, sd in low.get(0, []): m |= cv2.resize((sd0 > 1).astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST) > 0
        BL[i] = float(light(0)[m].mean()) if m.any() else 0.6

sheet = np.zeros((MH * (N // 8), 3 * MW * 8, 3), np.uint8)
for k in range(N):
    # je Gruppe das beste Feld, dann überlappende Gruppen an der Mittellinie trennen (beide Ränder treffen sich dort)
    Sg, Ug, Vg, Tg = [], [], [], []
    for g in GROUPS:
        bs = np.full((MH, MW), -99, np.float32); u_ = np.zeros((MH, MW), np.float32); v_ = np.zeros((MH, MW), np.float32); t_ = np.zeros((MH, MW), np.int32)
        for i, (gt, tex, low, K) in enumerate(TILES):
            if gt != g or k not in low: continue
            x0, y0, x1, y1 = rects[i]; px, py = place[i]
            for uu, vv, sd0, sd in low[k]:
                uu = np.clip(uu, x0 + 0.5, x1 - 0.5) - x0 + px
                vv = np.clip(vv, y0 + 0.5, y1 - 0.5) - y0 + py
                upd = sd > bs
                u_[upd] = uu[upd]; v_[upd] = vv[upd]; bs[upd] = sd[upd]; t_[upd] = i
        Sg.append(bs); Ug.append(u_); Vg.append(v_); Tg.append(t_)
    Sg = np.stack(Sg); Ug = np.stack(Ug); Vg = np.stack(Vg); Tg = np.stack(Tg)
    eff = np.empty_like(Sg)
    for i in range(len(GROUPS)):
        other = np.max(np.delete(Sg, i, 0), 0)
        eff[i] = np.minimum(Sg[i], 0.5 * (Sg[i] - other))
    ib = np.argmax(eff, 0)[None]
    best = np.take_along_axis(eff, ib, 0)[0]; U = np.take_along_axis(Ug, ib, 0)[0]; V = np.take_along_axis(Vg, ib, 0)[0]; TI = np.take_along_axis(Tg, ib, 0)[0]
    gid = (ib[0] + 1).astype(np.uint8)
    gid[best < -12] = 0
    off = gid == 0
    U[off] = 0; V[off] = 0; best[off] = -12.8
    # Vorbildstelle nur, wo sie für die Farbe gebraucht wird (Rand + Nachbarpunkte); der Schein braucht nur den Abstand
    far = best < -6
    U[far] = 0; V[far] = 0
    best = np.minimum(best, 6.0)
    # Lichtausgleich je Punkt
    Lnow = cv2.remap(light(k), cx, cy, cv2.INTER_LINEAR)
    Lref = np.full((MH, MW), 1.0, np.float32)
    for i, (gt, tex, low, K) in enumerate(TILES):
        sel = (TI == i) & ~far & ~off
        if not sel.any(): continue
        if K is None: Lref[sel] = BL[i]; continue
        x0, y0, x1, y1 = rects[i]; px, py = place[i]
        fx = (U - px + x0).astype(np.float32); fy = (V - py + y0).astype(np.float32)
        Lref[sel] = cv2.remap(light(K), fx, fy, cv2.INTER_LINEAR)[sel]
    lr = np.clip((Lnow / np.maximum(Lref, 0.02)) ** 0.6, 0.7, 1.25)
    lr[off | far] = 1.0
    lr8 = np.clip(np.round(lr * 50) * 4, 0, 252).astype(np.uint8)   # Stufen von 0,02
    u16 = np.clip(np.round(U * 4), 0, 65535).astype(np.int64); v16 = np.clip(np.round(V * 4), 0, 65535).astype(np.int64)  # Viertelpixel
    sd8 = np.clip(np.round(128 + 10 * best), 0, 255).astype(np.uint8)
    A = np.stack([(u16 >> 8).astype(np.uint8), (u16 & 255).astype(np.uint8), sd8], -1)
    Bm = np.stack([(v16 >> 8).astype(np.uint8), (v16 & 255).astype(np.uint8), gid], -1)
    r, c = k // 8, k % 8
    Cm = np.stack([lr8, np.zeros_like(lr8), np.zeros_like(lr8)], -1)
    sheet[r * MH:(r + 1) * MH, c * 3 * MW:c * 3 * MW + MW] = A
    sheet[r * MH:(r + 1) * MH, c * 3 * MW + MW:c * 3 * MW + 2 * MW] = Bm
    sheet[r * MH:(r + 1) * MH, c * 3 * MW + 2 * MW:(c + 1) * 3 * MW] = Cm
Image.fromarray(sheet).save(os.path.join(OUT, 'mk.webp'), lossless=True, quality=100, method=6)
man = json.load(open(os.path.join(OUT, 'stufen.json')))
man['mk'] = {'aw': AW, 'ah': AH, 'groups': GROUPS}
json.dump(man, open(os.path.join(OUT, 'stufen.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('Atlas', AW, AH, len(TILES), 'Kacheln', 'Bogen', os.path.getsize(os.path.join(OUT, 'mk.webp')), 'Atlas', os.path.getsize(os.path.join(OUT, 'mk_atlas.webp')))
