"""Alle Muskelgruppen: Bereiche je Winkelbild aus Gemini-Karten (Schlüsselwinkel alle 45°) und dem Gemini-Vorbild,
Vorbildkoordinaten am Körper mitgetragen und zur Formzuordnung je Teilmuskel hingezogen (wie bei der Brust)."""
import numpy as np, cv2, sys, os, pickle
from scipy import ndimage as nd
sys.path.insert(0, '.')
import karten as KA, mkgroup as MG, mkgroup2 as M2, mkmap as K
H, W, N = 720, 432, 96
KF = [0, 12, 24, 36, 48, 60, 72, 84]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
def zone(m, part):
    """Nur Flächen im passenden Körperbereich (Beinkarte unterhalb der Hüfte, Oberkörperkarte oberhalb der Oberschenkel)."""
    n, l2, st, cen = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    keep = np.zeros(m.shape, bool)
    for i in range(1, n):
        if (part == 'unten' and cen[i][1] >= 285) or (part == 'oben' and cen[i][1] <= 420): keep |= l2 == i
    return keep
def smooth(m):
    """Ausgefranste Ränder der Gemini-Karten glätten."""
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.0) > 0.5
_G = None
def handfree(t):
    """Haut, die zu keinem Muskel gehört (Hände, Unterarme, Knie, Schienbeine), nach den Muskelmasken fürs Antippen.
    Eine Hand vor Shorts oder Oberschenkel gehört so nie zu Beinen oder Po."""
    global _G
    if _G is None: _G = np.load(MG.WK + 'G.npy', mmap_mode='r')
    anyg = np.asarray(_G[t]).max(0) > 0.5
    sk = np.asarray(MG.SK[t]) > 0.5
    free = cv2.morphologyEx((sk & ~anyg).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    return cv2.dilate(free, np.ones((3, 3), np.uint8)) > 0     # schmale Säume (z. B. am Shortsrand) fallen durch das Öffnen weg
def keymasks():
    """{gruppe: {kf: bool-Maske}} aus allen vorhandenen Karten."""
    out = {}
    for kf in KF:
        for part, classes in (('oben', KA.UP), ('unten', KA.LO)):
            b64 = f'karten/k{kf}_{part}.b64'; png = f'karten/karte_{kf}_{part}.png'
            if os.path.exists(b64):
                M = KA.masks_from_lab(KA.decode_b64(b64), classes)
            elif os.path.exists(png):
                raw = cv2.imread(f'stufe2_k{kf}.jpg')
                M = KA.masks(KA.align(cv2.imread(png), raw), classes, raw[:, 423:855])
            else:
                continue
            for g, m in M.items(): out.setdefault(g, {})[kf] = smooth(zone(m, part))
    return out
def sdf(m):
    m = m > 0.5
    return (cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5)).astype(np.float32)
def carry(m, src, dst):
    F = MG.flows(); cur = m.astype(np.float32); k = src
    d = 1 if (dst - src) % N <= 48 else -1
    while k != dst:
        k2 = (k + d) % N
        f = (F[k, 1] if d == 1 else F[k2, 0]).astype(np.float32)      # k2 -> k
        cur = cv2.remap(cur, xx + f[..., 0], yy + f[..., 1], cv2.INTER_LINEAR, borderValue=0)
        k = k2
    return cur
RSHAPE = {}
_PAIR = {}
def pair_orphans(keys, a, b):
    """Teilflächen von Schlüssel a bzw. b, die in der Mitte zwischen beiden kein Gegenstück haben (als Masken auf a bzw. b)."""
    mid = (a + ((b - a) % N) // 2) % N
    mbm = carry(keys[b], b, mid) > 0.5; mam = carry(keys[a], a, mid) > 0.5
    out = []
    for src, other in ((a, mbm), (b, mam)):
        n, lab = cv2.connectedComponents(keys[src].astype(np.uint8))
        orph = np.zeros((H, W), bool)
        for i in range(1, n):
            c = lab == i
            if not ((carry(c, src, mid) > 0.5) & other).any(): orph |= c
        out.append(orph.astype(np.float32) if orph.any() else None)
    return out
def orphans(m, other):
    """Teilflächen von m ohne jede Überlappung mit other."""
    n, lab = cv2.connectedComponents((m > 0.5).astype(np.uint8))
    if n <= 1: return np.zeros(m.shape, bool)
    hit = np.unique(lab[(other > 0.5) & (lab > 0)])
    return (lab > 0) & ~np.isin(lab, hit)
def fade(m, f):
    s0 = sdf(m); return np.clip(s0 - f * (s0.max() + 0.5) + 0.5, 0, 1)
def regions(keys, skin):
    """Weiche Gruppenmaske je Bild aus den Schlüsselmasken der beiden Nachbarwinkel."""
    R = {}; RSHAPE.clear(); _PAIR.clear()
    kfs = sorted(keys)
    for t in range(N):
        if t in keys: R[t] = keys[t].astype(np.float32); RSHAPE[t] = R[t]; continue
        a = max([k for k in kfs if k < t], default=None); b = min([k for k in kfs if k > t], default=None)
        if a is None: a = kfs[-1]
        if b is None: b = kfs[0]
        da = (t - a) % N; db = (b - t) % N; w = da / (da + db)
        ma = carry(keys[a], a, t); mb = carry(keys[b], b, t)
        ea, eb = ma.max() > 0.5, mb.max() > 0.5
        if ea and eb:     # Formübergang über die Randabstände, damit versetzte Flächen keine Lücke reißen
            # Teilflächen ohne Gegenstück einmal je Schlüsselpaar bestimmen (in der Mitte), damit die Einordnung
            # nicht von Bild zu Bild umspringt
            if (a, b) not in _PAIR: _PAIR[(a, b)] = pair_orphans(keys, a, b)
            ca, cb = _PAIR[(a, b)]
            oa = (carry(ca, a, t) > 0.5) if ca is not None else np.zeros((H, W), bool)
            ob = (carry(cb, b, t) > 0.5) if cb is not None else np.zeros((H, W), bool)
            ma2 = np.where(oa, 0, ma); mb2 = np.where(ob, 0, mb)
            if ma2.max() > 0.5 and mb2.max() > 0.5:
                # Randabstände ohne enge Kappung mischen: Teile ohne Gegenstück schrumpfen gleichmäßig von außen
                r = np.clip((1 - w) * np.clip(sdf(ma2), -40, 40) + w * np.clip(sdf(mb2), -40, 40) + 0.5, 0, 1)
            else:
                m, f = (ma2, w) if ma2.max() > 0.5 else (mb2, 1 - w)
                r = fade(m, f) if m.max() > 0.5 else np.zeros((H, W), np.float32)
            # Teilflächen, die nur ein Nachbarwinkel kennt (z. B. die hintere Schulter): langsam ausblenden statt
            # sofort mit der Gegenseite zu verrechnen
            if oa.any(): r = np.maximum(r, fade(oa.astype(np.float32), w ** 1.5))
            if ob.any(): r = np.maximum(r, fade(ob.astype(np.float32), (1 - w) ** 1.5))
        elif ea or eb:    # Nachbarwinkel ohne diese Gruppe: gleichmäßig schrumpfen, kleine Reste blendet die Deckkraft aus
            m, f = (ma, w) if ea else (mb, 1 - w)
            r = fade(m, f)
        else: r = np.zeros((H, W), np.float32)
        if skin:
            clip = np.asarray(MG.SK[t]) > 0.5
        else:
            bd = np.asarray(MG.BD[t]) > 0.5
            # Form ohne die Hand davor (für die Zuordnung zum Vorbild), gezeichnet wird ohne Hand
            RSHAPE[t] = (r * cv2.GaussianBlur(bd.astype(np.float32), (0, 0), 0.8)).astype(np.float32)
            clip = bd & ~handfree(t)
        R[t] = (r * cv2.GaussianBlur(clip.astype(np.float32), (0, 0), 0.8)).astype(np.float32)
    return R
def comps(m, amin=40):
    n, lab, st, _ = cv2.connectedComponentsWithStats((m > 0.5).astype(np.uint8))
    return [(lab == i) for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= amin]
def uv_pass(R, K0, kcomps, alpha=0.85, span=48):
    """Vorbildkoordinaten je Bild und Teilmuskel; Kennung der Teilmuskeln über den Fluss weitergereicht."""
    F = MG.flows()
    ref = {}
    for i, c in enumerate(kcomps):
        poly = K.contour(c.astype(np.float32)); cc, ss = K.stats(c.astype(np.float32))
        ref[i + 1] = (K.rays(poly, cc, ss), cc)
    OUT = {}
    lab0 = np.zeros((H, W), np.int32)
    for i, c in enumerate(kcomps): lab0[c] = i + 1
    uv0 = np.stack([xx, yy], -1)
    OUT[K0] = (uv0, sdf(R[K0] > 0.5), lab0)
    for d in (1, -1):
        prev_uv, prev_lab, prev_r = uv0, lab0, (R[K0] > 0.5).astype(np.float32)
        for i in range(1, span + 1):
            k = (K0 + d * i) % N; kp = (K0 + d * (i - 1)) % N
            if d == -1 and i == 48: break
            f = (F[kp, 1] if d == 1 else F[k, 0]).astype(np.float32)
            mx, my = xx + f[..., 0], yy + f[..., 1]
            car = np.stack([cv2.remap(prev_uv[..., j], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for j in range(2)], -1)
            clab = cv2.remap(prev_lab.astype(np.float32), mx, my, cv2.INTER_NEAREST, borderValue=0).astype(np.int32)
            cr = cv2.remap(prev_r, mx, my, cv2.INTER_LINEAR, borderValue=0)
            r = R[k]; sd = sdf(r)
            lab = np.zeros((H, W), np.int32)
            # Kennung je Bildpunkt: nächster mitgetragener Teilmuskel
            if (clab > 0).any():
                idx = nd.distance_transform_edt(clab == 0, return_distances=False, return_indices=True)
                near = clab[idx[0], idx[1]]
                lab = np.where(sd > -10, near, 0)
            shp = car.copy()
            rs = RSHAPE.get(k, r) if RSHAPE else r
            for L, (Pq, Pc) in ref.items():
                cm = (lab == L) & (rs > 0.5)
                if cm.sum() < 60: continue
                cmf = cm.astype(np.float32)
                poly = K.contour(cmf); c0, s0 = K.stats(cmf)
                ftp = K.tps(K.rays(poly, c0, s0), c0, Pq, Pc)
                sel = (lab == L) & (sd > -10)
                shp[sel] = ftp(np.stack([xx[sel], yy[sel]], 1).astype(np.float64))
            w = alpha * np.clip(cr * 1.5, 0, 1)
            if k in RSHAPE:   # nahe einer Hand davor reißt der Fluss die Stelle mit: dort der Form folgen
                hand = (RSHAPE[k] > 0.5) & (r <= 0.5)
                if hand.any():
                    w = w * np.clip(nd.distance_transform_edt(~hand) / 12.0, 0, 1)
            u = w[..., None] * car + (1 - w[..., None]) * shp
            msk = (sd > -10).astype(np.float32); nrm = cv2.GaussianBlur(msk, (0, 0), 2.5) + 1e-6
            u = np.stack([cv2.GaussianBlur(u[..., j] * msk, (0, 0), 2.5) / nrm for j in range(2)], -1) * msk[..., None] + u * (1 - msk[..., None])
            OUT[k] = (u.astype(np.float32), sd, lab)
            prev_uv, prev_lab, prev_r = u, lab, (r > 0.5).astype(np.float32)
    return OUT
