"""Markierung einer Muskelgruppe aus einem Gemini-Bild desselben Avatars (vorne oder hinten): Bereich aus der Rötung,
Textur = das ausgerichtete Gemini-Bild; über die Drehung mit dem Fluss mitgetragen, begrenzt durch die Gruppenmaske."""
import numpy as np, cv2, sys
from scipy import ndimage as nd
sys.path.insert(0, '.'); sys.path.insert(0, '..')
import reg, stufen as ST
WK = '../arbeit/'
H, W, N, X0 = 720, 432, 96, 423
G = np.load(WK + 'G.npy', mmap_mode='r')
BD = np.load(WK + 'BD.npy', mmap_mode='r')
SK = np.load(WK + 'SK.npy', mmap_mode='r')
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
_F = None
def flows():
    global _F
    if _F is None: _F = np.load('../arbeit/markierung/flows96.npy', mmap_mode='r')
    return _F
def key_region(gem_path, raw_path, g, thr=0.16, K=0, skin=True):
    raw = cv2.imread(raw_path); gem = cv2.imread(gem_path)
    gw, _ = reg.align(gem, raw)
    d = reg.redness(gw) - reg.redness(raw)
    tex = gw[:, X0:X0 + W]; d = d[:, X0:X0 + W]
    m = cv2.GaussianBlur(d, (0, 0), 1.0) > thr
    body = (np.asarray(SK[K]) > 0.5) if skin else (np.asarray(BD[K]) > 0.5)
    m &= nd.binary_erosion(body, iterations=1)
    m = nd.binary_opening(m, np.ones((3, 3)))
    m = nd.binary_fill_holes(m)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    keep = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 150]
    comps = sorted([(lab == i) for i in keep], key=lambda c: np.nonzero(c)[1].mean())
    return tex, d, comps
def soft(m):
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.7)
def clipmask(k, occl, skin_only):
    c = (np.asarray(SK[k]) > 0.5) if skin_only else (np.asarray(BD[k]) > 0.5)
    for o in occl:
        c &= ~(np.asarray(G[k, o]) > 0.5)
    return cv2.GaussianBlur(c.astype(np.float32), (0, 0), 0.8)
def carry_group(g, K, comps, rng=48, occl=(), skin_only=True, gclip=0):
    """Für jede Seite: Bereich und Vorbildkoordinate je Bild (vorwärts und rückwärts ab Schlüsselbild K)."""
    F = flows()
    out = {}
    for si, c in enumerate(comps):
        side = 'LR'[si] if len(comps) == 2 else 'L'
        for d in (1, -1):
            uv = np.stack([xx, yy], -1); r = soft(c) * clipmask(K, occl, skin_only)
            out[(side, K)] = (uv.copy(), r.copy())
            for i in range(1, rng + 1):
                k = (K + d * i) % N; kp = (K + d * (i - 1)) % N
                f = F[kp, 1] if d == 1 else F[k, 0]          # Rückwärtsabbildung: k -> kp
                f = f.astype(np.float32)
                mx, my = xx + f[..., 0], yy + f[..., 1]
                uv = np.stack([cv2.remap(uv[..., j], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for j in range(2)], -1)
                r = cv2.remap(r, mx, my, cv2.INTER_LINEAR, borderValue=0)
                r = r * clipmask(k, occl, skin_only)
                if gclip:
                    gm = cv2.dilate((np.asarray(G[k, g]) > 0.5).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * gclip + 1,) * 2)).astype(np.float32)
                    r = r * cv2.GaussianBlur(gm, (0, 0), 1.5)
                msk = (r > 0.02).astype(np.float32)
                nrm = cv2.GaussianBlur(msk, (0, 0), 2.0) + 1e-6
                uv = np.stack([cv2.GaussianBlur(uv[..., j] * msk, (0, 0), 2.0) / nrm for j in range(2)], -1) * msk[..., None] + uv * (1 - msk[..., None])
                out[(side, k)] = (uv.copy(), r.copy())
                if r.max() < 0.5: break
    return out
