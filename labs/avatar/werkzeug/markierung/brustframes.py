"""Brustmuskel-Bereiche (L/R) für alle Winkelbilder: Schlüsselbilder über Fluss zu den Nachbarn getragen und gemischt."""
import numpy as np, cv2, sys
sys.path.insert(0, '.')
import brustkeys as B
from outline import catmull
from chain import flow, S2, H, W
KS = sorted(B.ALL)
def raster(pts, S=4):
    c = catmull(pts, 16)
    m = np.zeros((H * S, W * S), np.uint8)
    cv2.fillPoly(m, [np.round((c + 0.5) * S * 4 - 0.5).astype(np.int32)], 255, cv2.LINE_AA, shift=2)
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
FL = {}
def fl(a, b):
    if (a, b) not in FL: FL[(a, b)] = flow(S2[a], S2[b])
    return FL[(a, b)]
def carry(m, src, dst):
    """Maske von Bild src nach Bild dst tragen (Schritt für Schritt, Rückwärtsabbildung)."""
    steps = (dst - src) % 96
    d = 1 if steps <= 48 else -1
    n = steps if d == 1 else 96 - steps
    cur = m; k = src
    for i in range(n):
        k2 = (k + d) % 96
        f = fl(k2, k)                                     # k2 -> k: wo lag der Punkt im vorigen Bild
        cur = cv2.remap(cur, xx + f[..., 0], yy + f[..., 1], cv2.INTER_LINEAR, borderValue=0)
        k = k2
    return cur
OUT = {}
span = [k for k in range(96) if (k <= 34 or k >= 62)]
keyl = sorted(B.ALL, key=lambda k: (k - 62) % 96)          # Reihenfolge 62 … 95, 0 … 34
order = sorted(span, key=lambda k: (k - 62) % 96)
pos = {k: (k - 62) % 96 for k in range(96)}
for t in order:
    res = {}
    for side in ('L', 'R'):
        if t in B.ALL:
            res[side] = raster(B.ALL[t][side]) if side in B.ALL[t] else np.zeros((H, W), np.float32)
            continue
        a = max([k for k in keyl if pos[k] < pos[t]], key=lambda k: pos[k])
        b = min([k for k in keyl if pos[k] > pos[t]], key=lambda k: pos[k])
        w = (pos[t] - pos[a]) / (pos[b] - pos[a])
        ma = carry(raster(B.ALL[a][side]), a, t) if side in B.ALL[a] else np.zeros((H, W), np.float32)
        mb = carry(raster(B.ALL[b][side]), b, t) if side in B.ALL[b] else np.zeros((H, W), np.float32)
        ea, eb = ma.max() > 0.5, mb.max() > 0.5
        if ea and eb:
            res[side] = (1 - w) * ma + w * mb
        else:                                              # Muskel taucht auf oder verschwindet: gleichmäßig schrumpfen
            m, f = (ma, w) if ea else (mb, 1 - w)
            if m.max() <= 0.5:
                res[side] = np.zeros((H, W), np.float32); continue
            din = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
            dout = cv2.distanceTransform((m <= 0.5).astype(np.uint8), cv2.DIST_L2, 5)
            sd = np.where(m > 0.5, din, -dout) - f * (din.max() + 0.5)
            res[side] = np.clip(sd + 0.5, 0, 1).astype(np.float32)
    OUT[t] = res
    print(t, {s: int((v > 0.5).sum()) for s, v in res.items()}, flush=True)
np.savez_compressed('brust_regions.npz', **{f'{s}{t}': v.astype(np.float16) for t, r in OUT.items() for s, v in r.items()})
