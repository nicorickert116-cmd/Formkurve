"""Zuordnungsbogen mk.webp und Atlas aus den mitgeführten Feldern (car/*.pkl). Format wie bisher."""
import numpy as np, cv2, sys, json, os, pickle
sys.path.insert(0, '.')
from PIL import Image
H, W, N = 720, 432, 96
MW, MH = W // 3, H // 3
OUT = sys.argv[1] if len(sys.argv) > 1 else 'exp4'
os.makedirs(OUT, exist_ok=True)
WK = '../../arbeit/'
S2 = np.load(WK + 's2_96.npy', mmap_mode='r')
SK = np.load(WK + 'SK.npy', mmap_mode='r')
KEYS, REFS = pickle.load(open('out/keys.pkl', 'rb'))
GROUPS = list(KEYS)
ty, tx = np.mgrid[0:MH, 0:MW].astype(np.float32)
cx, cy = 3 * tx + 1.0, 3 * ty + 1.0
GUT = 3
QU = int(os.environ.get('QU', '4'))
SM = float(os.environ.get('SM', '0'))
CAR = {g: pickle.load(open(f'car/{g}.pkl', 'rb')) for g in GROUPS}
LOWD = os.environ.get('LOW')
if LOWD:
    for g in GROUPS: CAR[g]['low'] = pickle.load(open(f'{LOWD}/{g}.pkl', 'rb'))
TILES = []      # (gruppe, K, tex, S)
TID = {}
for g in GROUPS:
    for K, tex, S, paint in REFS[g]:
        TID[(g, K)] = len(TILES); TILES.append((g, K, tex, S))
rects = []
for t, (g, K, tex, S) in enumerate(TILES):
    C = CAR[g]; us, vs = [], []
    for k, uv in C['uvs'][K].items():
        lo = C['low'][k]
        if lo is None: continue
        sel = lo[0] > -3
        us.append(uv[..., 0][sel] * S); vs.append(uv[..., 1][sel] * S)
    th, tw = tex.shape[:2]
    if not us or sum(len(a) for a in us) < 10: rects.append((0, 0, 2, 2)); continue
    u = np.concatenate(us); v = np.concatenate(vs)
    x0 = int(max(0, np.floor(np.percentile(u, 0.05)) - 5)); x1 = int(min(tw, np.ceil(np.percentile(u, 99.95)) + 6))
    y0 = int(max(0, np.floor(np.percentile(v, 0.05)) - 5)); y1 = int(min(th, np.ceil(np.percentile(v, 99.95)) + 6))
    rects.append((x0, y0, max(x1, x0 + 2), max(y1, y0 + 2)))
AWMAX = 1280
order = sorted(range(len(TILES)), key=lambda i: -(rects[i][3] - rects[i][1]))
place, x, y, rowh = {}, 0, 0, 0
for i in order:
    x0, y0, x1, y1 = rects[i]; w, h = x1 - x0 + 2 * GUT, y1 - y0 + 2 * GUT
    if x + w > AWMAX: x, y, rowh = 0, y + rowh, 0
    place[i] = (x + GUT, y + GUT); x += w; rowh = max(rowh, h)
AH = y + rowh
AW = max(place[i][0] + rects[i][2] - rects[i][0] + GUT for i in range(len(TILES)))
assert AW < 2048 and AH < 2048, 'Atlas zu groß für 12-Bit-Überblendung'
atlas = np.zeros((AH, AW, 3), np.uint8)
for i, (g, K, tex, S) in enumerate(TILES):
    x0, y0, x1, y1 = rects[i]; px, py = place[i]
    pad = cv2.copyMakeBorder(tex[y0:y1, x0:x1], GUT, GUT, GUT, GUT, cv2.BORDER_REPLICATE)
    atlas[py - GUT:py + y1 - y0 + GUT, px - GUT:px + x1 - x0 + GUT] = pad
Image.fromarray(cv2.cvtColor(atlas, cv2.COLOR_BGR2RGB)).save(os.path.join(OUT, 'mk_atlas.webp'), quality=90, method=6)

_L = {}
def light(k):
    if k not in _L:
        im = np.asarray(S2[k]).astype(np.float32) / 255
        Y = im[..., 2] * 0.299 + im[..., 1] * 0.587 + im[..., 0] * 0.114
        sk = (np.asarray(SK[k]) > 0.5).astype(np.float32)
        g8 = lambda a: cv2.GaussianBlur(a, (0, 0), 8); g24 = lambda a: cv2.GaussianBlur(a, (0, 0), 24)
        _L[k] = (g8(Y * sk) + 0.05 * g24(Y * sk)) / (g8(sk) + 0.05 * g24(sk) + 1e-4)
    return _L[k]
def stretch_conf(uv):
    """Verlässlichkeit des Vorbilds: kleinster Singulärwert der Abbildung Bild -> Vorbild (Vorbildpixel je Bildpixel)."""
    gx = np.gradient(uv, axis=1) / 3.0; gy = np.gradient(uv, axis=0) / 3.0
    A_, B_, C_, D_ = gx[..., 0], gy[..., 0], gx[..., 1], gy[..., 1]
    Tq = A_ ** 2 + B_ ** 2 + C_ ** 2 + D_ ** 2; Dq = A_ * D_ - B_ * C_
    smin = np.sqrt(np.maximum((Tq - np.sqrt(np.maximum(Tq ** 2 - 4 * Dq ** 2, 0))) / 2, 0))
    ct = np.clip((smin - 0.3) / 0.3, 0, 1); ct = ct * ct * (3 - 2 * ct)
    return cv2.GaussianBlur(ct.astype(np.float32), (0, 0), 1.0)
def atl(t, uv):
    g, K, tex, S = TILES[t]; x0, y0, x1, y1 = rects[t]; px, py = place[t]
    return np.clip(uv[..., 0] * S, x0 + 0.5, x1 - 0.5) - x0 + px, np.clip(uv[..., 1] * S, y0 + 0.5, y1 - 0.5) - y0 + py

sheet = np.zeros((MH * (N // 8), 4 * MW * 8, 3), np.uint8)
for k in range(N):
    Sg, Ag = [], []
    for g in GROUPS:
        lo = CAR[g]['low'][k]
        if lo is None: Sg.append(np.full((MH, MW), -99, np.float32)); Ag.append(np.zeros((MH, MW), np.float32))
        else: Sg.append(lo[0]); Ag.append(lo[1])
    Sg = np.stack(Sg); Ag = np.stack(Ag)
    eff = np.empty_like(Sg)
    for i in range(len(GROUPS)):
        other = np.max(np.delete(Sg, i, 0), 0)
        eff[i] = np.minimum(Sg[i], 0.5 * (Sg[i] - other))
    ib = np.argmax(eff, 0)
    best = np.take_along_axis(eff, ib[None], 0)[0]; AL = np.take_along_axis(Ag, ib[None], 0)[0]
    gid = (ib + 1).astype(np.uint8); gid[best < -12] = 0
    off = gid == 0; far = best < -6
    U = np.zeros((MH, MW), np.float32); V = np.zeros((MH, MW), np.float32)
    U2 = np.zeros((MH, MW), np.float32); V2 = np.zeros((MH, MW), np.float32); W2 = np.zeros((MH, MW), np.float32)
    Lref = np.ones((MH, MW), np.float32); CT = np.ones((MH, MW), np.float32)
    for gi, g in enumerate(GROUPS):
        sel = (gid == gi + 1) & ~far
        if not sel.any(): continue
        C = CAR[g]; K = C['pick'][k]
        uv = C['uvs'][K][k]; t = TID[(g, K)]
        if SM > 0: uv = cv2.GaussianBlur(uv, (0, 0), SM)
        a, b = atl(t, uv); U[sel] = a[sel]; V[sel] = b[sel]
        CT[sel] = stretch_conf(uv)[sel]
        q = uv - 0.5
        Lref[sel] = cv2.remap(light(K), q[..., 0], q[..., 1], cv2.INTER_LINEAR)[sel]
        if k in C['sec']:
            K2, w2 = C['sec'][k]
            uv2 = C['uvs'][K2][k]
            if SM > 0: uv2 = cv2.GaussianBlur(uv2, (0, 0), SM)
            a, b = atl(TID[(g, K2)], uv2)
            U2[sel] = a[sel]; V2[sel] = b[sel]; W2[sel] = w2
            # Licht der beiden Vorbilder im selben Verhältnis mischen wie die Texturen (kein Helligkeitssprung beim Wechsel)
            q2 = uv2 - 0.5
            L2 = cv2.remap(light(K2), q2[..., 0], q2[..., 1], cv2.INTER_LINEAR)
            Lref[sel] = ((1 - w2) * Lref[sel] + w2 * L2[sel])
            CT[sel] = ((1 - w2) * CT[sel] + w2 * stretch_conf(uv2)[sel])
    best[off] = -12.8
    U[off | far] = 0; V[off | far] = 0
    best = np.minimum(best, 6.0)
    Lnow = cv2.remap(light(k), cx - 0.5, cy - 0.5, cv2.INTER_LINEAR)
    lr = np.clip((Lnow / np.maximum(Lref, 0.02)) ** 0.6, 0.7, 1.25)
    lr[off | far] = 1.0
    lr8 = np.clip(np.round(lr * 50) * 4, 0, 252).astype(np.uint8)
    u16 = np.clip(np.round(U * QU) * (4 // QU), 0, 65535).astype(np.int64); v16 = np.clip(np.round(V * QU) * (4 // QU), 0, 65535).astype(np.int64)
    sd8 = np.clip(np.round(128 + 10 * best), 0, 255).astype(np.uint8)
    assert u16.max() < 8192
    c4 = np.clip(np.round((1 - CT) * 7), 0, 7).astype(np.int64); c4[off | far] = 0
    Am = np.stack([((c4 << 5) | (u16 >> 8)).astype(np.uint8), (u16 & 255).astype(np.uint8), sd8], -1)
    Bm = np.stack([(v16 >> 8).astype(np.uint8), (v16 & 255).astype(np.uint8), gid], -1)
    al8 = np.where(gid > 0, np.clip(np.round(AL * 255), 0, 255), 0).astype(np.uint8)
    w8 = np.clip(np.round(W2 * 255), 0, 255).astype(np.uint8)
    Cm = np.stack([lr8, al8, w8], -1)
    u2q = np.clip(np.round(U2 * 2), 0, 4095).astype(np.int64); v2q = np.clip(np.round(V2 * 2), 0, 4095).astype(np.int64)
    Dm = np.stack([(u2q >> 4).astype(np.uint8), (v2q >> 4).astype(np.uint8), (((u2q & 15) << 4) | (v2q & 15)).astype(np.uint8)], -1)
    r, c = k // 8, k % 8
    x = c * 4 * MW
    sheet[r * MH:(r + 1) * MH, x:x + MW] = Am
    sheet[r * MH:(r + 1) * MH, x + MW:x + 2 * MW] = Bm
    sheet[r * MH:(r + 1) * MH, x + 2 * MW:x + 3 * MW] = Cm
    sheet[r * MH:(r + 1) * MH, x + 3 * MW:x + 4 * MW] = Dm
Image.fromarray(sheet).save(os.path.join(OUT, 'mk.webp'), lossless=True, quality=100, method=6)
json.dump({'aw': AW, 'ah': AH, 'groups': GROUPS}, open(os.path.join(OUT, 'mk.json'), 'w'), ensure_ascii=False)
print('Atlas', AW, AH, len(TILES), 'Kacheln', 'Bogen', os.path.getsize(os.path.join(OUT, 'mk.webp')), 'Atlas', os.path.getsize(os.path.join(OUT, 'mk_atlas.webp')))
