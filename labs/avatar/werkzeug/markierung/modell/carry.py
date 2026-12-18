"""Markierung am Körper mitführen: Bereich und Vorbildstelle werden vom Vorbildwinkel aus allein mit dem Bewegungsfluss
von Bild zu Bild getragen (kein Ziehen zu einer Formvorlage, kein Morphen zwischen Karten). Nur wo der Fluss nicht
gilt (frei werdende Stellen, Hand davor), wird aus dem 3D-Modell ergänzt, angeglichen an die Umgebung."""
import sys, os, pickle
sys.path.insert(0, '.'); sys.path.insert(0, '..')
import numpy as np, cv2
from scipy import ndimage as nd
import rcload
from cam import project
H, W, N = 720, 432, 96
MW, MH = W // 3, H // 3
ty, tx = np.mgrid[0:MH, 0:MW].astype(np.float32)
cx, cy = 3 * tx + 1.0, 3 * ty + 1.0
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
WK = '../../arbeit/'
SK = np.load(WK + 'SK.npy', mmap_mode='r'); BD = np.load(WK + 'BD.npy', mmap_mode='r')
FL = np.load('../flows96.npy', mmap_mode='r')
FW = [None] * N; BW = [None] * N
def fw(k):
    if FW[k] is None: FW[k] = np.asarray(FL[k, 0]).astype(np.float32)
    return FW[k]
def bw(k):
    if BW[k] is None: BW[k] = np.asarray(FL[k, 1]).astype(np.float32)
    return BW[k]
KEYS, REFS = pickle.load(open('out/keys.pkl', 'rb'))
GROUPS = list(KEYS)
GI = {g: i for i, g in enumerate(GROUPS)}
SKIN = {'Beine': False, 'Po & Beinbeuger': False}
WIN = {('Schultern', 48): 23}
# Winkel, an denen eine Gruppe von sich aus nicht zu sehen ist (wie bisher): dort wird nichts aus dem Modell ergänzt
DROP = {'Rumpf': [36, 48, 60], 'Rücken': [0, 12, 72, 84], 'Po & Beinbeuger': [0, 12, 84], 'Beine': [36, 48, 60]}
def dropw(g, k):
    d = min([min((k - D) % N, (D - k) % N) for D in DROP.get(g, [])] + [99])
    return float(1 - np.clip((d - 6) / 3.0, 0, 1))
import allgroups as A
_CLIP = {}
def clipmask(g, k):
    key = (SKIN.get(g, True), k)
    if key not in _CLIP:
        if key[0]: c = np.asarray(SK[k]) > 0.5
        else: c = (np.asarray(BD[k]) > 0.5) & ~A.handfree(k)
        _CLIP[key] = c.astype(np.float32)
    return _CLIP[key]
_OLD = {}
def old(g):
    """Bisherige Felder (Bereich und Vorbildstelle je Bild) als Ersatz, wo der Fluss nicht gilt."""
    if g in _OLD: return _OLD[g]
    _OLD.clear()
    d = {'R': {}, 'uv': {}}
    if g == 'Brust':
        B = np.load('../brust_regions.npz')
        for k in range(N):
            ms = [B[f'{s_}{k}'].astype(np.float32) for s_ in 'LR' if f'{s_}{k}' in B.files]
            if ms: d['R'][k] = np.maximum.reduce(ms)
    else:
        O, R, texe, kc = pickle.load(open(f'../res2_{g}.pkl', 'rb'))
        d['R'] = {k: R[k].astype(np.float32) for k in R}
        K0 = REFS[g][0][0]
        d['uv'][K0] = {k: O[k][0] + 0.5 for k in O}
        del O
        p3 = f'../res3_{g}.pkl'
        if os.path.exists(p3):
            refs = pickle.load(open(p3, 'rb'))[0]
            for K, (f, t) in refs.items():
                d['uv'].setdefault(K, {})
                for k, v in f.items(): d['uv'][K][k] = v[0] + 0.5
    _OLD[g] = d
    return d
def fallback_region(g, k):
    o = old(g)['R'].get(k)
    if o is not None: return o
    return m3(k)[GI[g]] * (1 - dropw(g, k))
_M3 = {}
def m3(k):
    if k not in _M3:
        _M3[k] = np.load(f'out3/memb_{k}.npy').astype(np.float32)
        if len(_M3) > 8: _M3.pop(next(iter(_M3)))
    return _M3[k]
_X = {}
def Xk(k):
    if k not in _X:
        X, Nn = rcload.rc(k, 'rc3')
        hit = np.isfinite(X[..., 0])
        iy, ix = nd.distance_transform_edt(~hit, return_distances=False, return_indices=True)
        _X[k] = X[iy, ix]
        if len(_X) > 8: _X.pop(next(iter(_X)))
    return _X[k]
def step_map(k, d):
    """Abbildung von Bild k auf das Vorgängerbild (d=+1: k-1, d=-1: k+1) und Gültigkeit (Vor-/Rückprüfung).
    Beide Flussrichtungen zählen gleich: direkter Fluss und Umkehrung des Gegenflusses werden gemittelt."""
    if d == 1:
        kp = (k - 1) % N; f = bw(kp); g = fw(kp)
    else:
        kp = (k + 1) % N; f = fw(k); g = bw(k)
    mx, my = xx + f[..., 0], yy + f[..., 1]
    back = np.stack([cv2.remap(g[..., c], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for c in range(2)], -1)
    err = np.hypot(mx + back[..., 0] - xx, my + back[..., 1] - yy)
    valid = np.clip((1.6 - err) / 0.8, 0, 1).astype(np.float32)
    # Umkehrung von g: q + g(q) = p, Fixpunkt ab dem direkten Schätzwert
    qx, qy = mx.copy(), my.copy()
    for _ in range(3):
        gx = cv2.remap(g[..., 0], qx, qy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        gy = cv2.remap(g[..., 1], qx, qy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        qx, qy = xx - gx, yy - gy
    fx_, fy_ = 0.5 * (mx + qx), 0.5 * (my + qy)
    # Auf den Shorts (kaum Zeichnung, Fluss unsicher) zählt die Bewegung des 3D-Modells
    if not USE_MODEL_ON_CLOTH: return kp, fx_.astype(np.float32), fy_.astype(np.float32), valid
    ws = cv2.GaussianBlur((np.asarray(SK[k]) > 0.5).astype(np.float32), (0, 0), 2.0)
    mod = model_map(k, kp)
    mxx = ws * fx_ + (1 - ws) * mod[..., 0]; myy = ws * fy_ + (1 - ws) * mod[..., 1]
    valid = ws * valid + (1 - ws)
    return kp, mxx.astype(np.float32), myy.astype(np.float32), valid.astype(np.float32)
USE_MODEL_ON_CLOTH = False
KEEP_OLD = {'Bizeps'}
_XM = {}
def model_map(k, kp):
    if k not in _XM:
        X, Nn = rcload.rc(k, 'rc4'); hit = np.isfinite(X[..., 0])
        iy, ix = nd.distance_transform_edt(~hit, return_distances=False, return_indices=True)
        _XM[k] = X[iy, ix]
        if len(_XM) > 6: _XM.pop(next(iter(_XM)))
    q = project(_XM[k].reshape(-1, 3).astype(np.float64), kp).reshape(H, W, 2) - 0.5
    return q.astype(np.float32)
def rm(a, mx, my, bv=0):
    return cv2.remap(a, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=bv)
def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
EL = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r))
def prep(m):
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.0)


def carry_region(g, K0, span=54):
    """Bereich der Gruppe je Bild (weich, volle Auflösung) in beide Richtungen vom Vorbildwinkel aus."""
    gi = GI[g]
    start = prep(KEYS[g][K0])
    res = {}
    for d in (1, -1):
        m = start.copy(); conf = np.ones((H, W), np.float32)
        res[(d, 0)] = m
        for i in range(1, span + 1):
            k = (K0 + d * i) % N
            kp, mx, my, valid = step_map(k, d)
            src_ok = rm(clipmask(g, kp), mx, my) if True else 1
            c = valid * np.clip(src_ok * 1.5, 0, 1)
            c = cv2.GaussianBlur(c, (0, 0), 1.0)
            m = fillc(rm(m, mx, my), c, fallback_region(g, k), k=k)
            conf = c
            res[(d, i)] = m
    out = {}
    for k in range(N):
        i = (k - K0) % N; j = N - i
        if i == 0: out[k] = res[(1, 0)]; continue
        wf = 1 - sstep(42, 54, i)
        a = res.get((1, i)); b = res.get((-1, j))
        if a is None: out[k] = b
        elif b is None: out[k] = a
        else: out[k] = wf * a + (1 - wf) * b
    return out


def carry_one(g, K, steps, d, start):
    """Bereich vom Schlüsselwinkel K aus steps Bilder in Richtung d mittragen; frei werdende Stellen aus dem Modell."""
    gi = GI[g]; m = start.copy(); out = {K: m}
    for i in range(1, steps + 1):
        k = (K + d * i) % N
        kp, mx, my, valid = step_map(k, d)
        src_ok = rm(clipmask(g, kp), mx, my)
        c = cv2.GaussianBlur(valid * np.clip(src_ok * 1.5, 0, 1), (0, 0), 1.0)
        m = fillc(rm(m, mx, my), c, fallback_region(g, k), k=k)
        out[k] = m
    return out


def sdfc(m, c=20.0):
    b = m > 0.5
    return np.clip(cv2.distanceTransform(b.astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform((~b).astype(np.uint8), cv2.DIST_L2, 5), -c, c)


def trans_w(i, L, width=6.0):
    """Anteil des zweiten Vorbilds im Abschnitt der Länge L an Stelle i: Übergang über höchstens 6 Bilder um die Mitte."""
    wd = min(0.4 * L, width); mid = L / 2.0
    return float(sstep(mid - wd / 2, mid + wd / 2, i))


def clean_m3(m):
    b = (m > 0.5).astype(np.uint8)
    b = cv2.morphologyEx(b, cv2.MORPH_OPEN, EL(5))
    n, lab, st, _ = cv2.connectedComponentsWithStats(b)
    keep = np.zeros(n, bool); keep[1:] = st[1:, cv2.CC_STAT_AREA] >= 150
    return cv2.GaussianBlur(keep[lab].astype(np.float32), (0, 0), 1.0)


def key_start(g, K):
    if K in {r[0] for r in REFS[g]}: return prep(KEYS[g][K])
    if K in DROP.get(g, []): return np.zeros((H, W), np.float32)
    return clean_m3(m3(K)[GI[g]])


def carry_region_multi(g):
    """Bereich je Bild: alle 12 Bilder ein Schlüssel (Vorbildwinkel: die gemalte Fläche, sonst das einheitliche
    3D-Modell), dazwischen von beiden Seiten allein mit dem Fluss mitgetragen und kurz um die Mitte überblendet."""
    Ks = sorted({r[0] for r in REFS[g]})
    if len(Ks) == 1: return carry_region(g, Ks[0])
    out = {}
    for ai, a in enumerate(Ks):
        b = Ks[(ai + 1) % len(Ks)]
        L = (b - a) % N
        Fa = carry_one(g, a, L, 1, key_start(g, a)); Fb = carry_one(g, b, L, -1, key_start(g, b))
        for i in range(L):
            k = (a + i) % N
            w = trans_w(i, L)
            s = (1 - w) * sdfc(Fa[k]) + w * sdfc(Fb[k])
            out[k] = np.clip(s + 0.5, 0, 1).astype(np.float32)
    return out

def carry_uv(g, K, ks_needed, smooth=0.0):
    """Vorbildstelle (Koordinaten im Vorbildwinkel K) je Bild, nur für die gebrauchten Bilder (1/3 Auflösung)."""
    need = set(ks_needed)
    span_f = max([(k - K) % N for k in need if (k - K) % N <= 48] + [0])
    span_b = max([(K - k) % N for k in need if (K - k) % N < 48] + [0])
    out = {}
    uv0 = np.stack([xx + 0.5, yy + 0.5], -1)
    if K in need: out[K] = np.stack([cv2.remap(uv0[..., c], cx, cy, cv2.INTER_LINEAR) for c in range(2)], -1)
    for d, span in ((1, span_f), (-1, span_b)):
        uv = uv0.copy(); conf = np.ones((H, W), np.float32)
        for i in range(1, span + 1):
            k = (K + d * i) % N
            kp, mx, my, valid = step_map(k, d)
            bd_ok = rm(clipmask(g, kp), mx, my)
            c = valid * np.clip(bd_ok * 1.5, 0, 1)
            c = cv2.GaussianBlur(c, (0, 0), 1.0)
            car = np.stack([rm(uv[..., q], mx, my) for q in range(2)], -1)
            if (c < 0.999).any():
                # Ergänzung aus dem Modell, an die getragenen Werte der Umgebung angeglichen
                ou = old(g)['uv'].get(K, {}).get(k)
                mod = ou if ou is not None else project(Xk(k).reshape(-1, 3).astype(np.float64), K).reshape(H, W, 2).astype(np.float32)
                wgt = cv2.GaussianBlur(c, (0, 0), 8.0) + 1e-6
                off = np.stack([cv2.GaussianBlur((car[..., q] - mod[..., q]) * c, (0, 0), 8.0) / wgt for q in range(2)], -1)
                has = (wgt > 0.05)[..., None]
                fill = mod + np.where(has, off, 0)
                car = c[..., None] * car + (1 - c[..., None]) * fill
            if smooth > 0:
                bdk = (np.asarray(BD[k]) > 0.5).astype(np.float32)
                nrm = cv2.GaussianBlur(bdk, (0, 0), smooth) + 1e-6
                sm = np.stack([cv2.GaussianBlur(car[..., q] * bdk, (0, 0), smooth) / nrm for q in range(2)], -1)
                car = np.where(bdk[..., None] > 0, sm, car)
            uv = car; conf = c
            if k in need: out[k] = np.stack([cv2.remap(uv[..., q], cx, cy, cv2.INTER_LINEAR) for q in range(2)], -1)
    return out


def fillc(car, c, fallback, sig=5.0, k=None):
    """Ungültige Stellen füllen: Löcher mitten im Körper (Fluss unsicher, z. B. Shorts) aus gültigen Nachbarn,
    am Rand frei werdende Stellen (neu sichtbar) aus dem Modell, damit der Bereich dort nicht wuchert."""
    den = cv2.GaussianBlur(c, (0, 0), sig); num = cv2.GaussianBlur(c * car, (0, 0), sig)
    inp = np.where(den > 0.02, num / np.maximum(den, 1e-6), fallback)
    a = np.clip(den * 5, 0, 1)
    if k is not None:
        bad = (c < 0.5).astype(np.uint8)
        n, lab = cv2.connectedComponents(bad)
        if n > 1:
            edge = cv2.dilate((np.asarray(BD[k]) <= 0.5).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
            touch = np.zeros(n, bool); touch[np.unique(lab[edge & (bad > 0)])] = True; touch[0] = False
            fr = cv2.GaussianBlur(touch[lab].astype(np.float32), (0, 0), 2.0)
            a = a * (1 - fr)
    inp = a * inp + (1 - a) * fallback
    return c * car + (1 - c) * inp


def sdf(m):
    m = m > 0.5
    return (cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5)).astype(np.float32)


def lowres_region(g, m, k):
    m = m * cv2.GaussianBlur(clipmask(g, k), (0, 0), 0.8)
    sd_ = sdf(m)
    if sd_.max() < 0.5: return None
    n, lab = cv2.connectedComponents((sd_ > 0).astype(np.uint8))
    mxs = np.asarray(nd.maximum(sd_, lab, index=np.arange(1, n)), np.float32)
    area = np.bincount(lab.ravel(), minlength=n)[1:].astype(np.float32)
    vis = np.concatenate([[0.0], sstep(0.5, 6.0, mxs) * sstep(20.0, 500.0, area)]).astype(np.float32)
    idx = nd.distance_transform_edt(lab == 0, return_distances=False, return_indices=True)
    al = vis[lab[idx[0], idx[1]]]
    return cv2.remap(sd_, cx, cy, cv2.INTER_LINEAR, borderValue=-99), cv2.remap(al, cx, cy, cv2.INTER_LINEAR)


def picks(g):
    """Je Bild Haupt- und Nebenvorbild mit Anteil: zwischen zwei Vorbildwinkeln wird über wenige Bilder um die Mitte
    übergeblendet, beide Texturen sind am Körper mitgetragen."""
    Ks = sorted({r[0] for r in REFS[g]})
    pick, sec = {}, {}
    if len(Ks) == 1:
        for k in range(N): pick[k] = Ks[0]
        return pick, sec
    for ai, a in enumerate(Ks):
        b = Ks[(ai + 1) % len(Ks)]; L = (b - a) % N
        for i in range(L):
            k = (a + i) % N; w = trans_w(i, L)
            if w < 0.5:
                pick[k] = a
                if w > 0.004: sec[k] = (b, w)
            else:
                pick[k] = b
                if 1 - w > 0.004: sec[k] = (a, 1 - w)
    return pick, sec


if __name__ == '__main__':
    os.makedirs('car', exist_ok=True)
    for g in (sys.argv[1:] or GROUPS):
        K0 = REFS[g][0][0]
        if g in KEEP_OLD:
            # Arme: dünn und nah am Rumpf, dort trägt der Fluss nicht sauber -> bisherige Felder
            o = old(g)
            low = {k: lowres_region(g, o['R'][k], k) for k in range(N)}
            uvs = {K0: {k: np.stack([cv2.remap(o['uv'][K0][k][..., q], cx, cy, cv2.INTER_LINEAR) for q in range(2)], -1) for k in range(N) if k in o['uv'][K0]}}
            pickle.dump(dict(low=low, pick={k: K0 for k in range(N)}, sec={}, uvs=uvs), open(f'car/{g}.pkl', 'wb'))
            print(g, 'fertig (bisherige Felder)', flush=True); continue
        R = carry_region_multi(g)
        low = {k: lowres_region(g, R[k], k) for k in range(N)}
        del R
        pick, sec = picks(g)
        uvs = {}
        for ri, (K, tex, S, paint) in enumerate(REFS[g]):
            need = [k for k in range(N) if pick[k] == K or (k in sec and sec[k][0] == K)]
            uvs[K] = carry_uv(g, K, need)
        pickle.dump(dict(low=low, pick=pick, sec=sec, uvs=uvs), open(f'car/{g}.pkl', 'wb'))
        print(g, 'fertig', flush=True)
