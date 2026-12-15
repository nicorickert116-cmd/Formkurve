"""Vorbild-Koordinaten je Bild, am Körper verankert: vom Vorne-Bild aus Bild für Bild mit dem Fluss mitgetragen und
sanft zur Formzuordnung des jeweiligen Bilds hingezogen (gegen Abdriften)."""
import numpy as np, cv2, sys
sys.path.insert(0, '.')
import brustrender2 as R
from chain import flow, S2
H, W = 720, 432
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
ALPHA = float(sys.argv[1]) if len(sys.argv) > 1 else 0.85
def shape_uv(side, k):
    f = R.mapping(side, k)
    key = f'{side}{k}'
    if f is None: return None, None
    m = R.REG[key].astype(np.float32)
    mu = cv2.resize(m, (W * 4, H * 4), interpolation=cv2.INTER_LINEAR)
    din = cv2.distanceTransform((mu > 0.5).astype(np.uint8), cv2.DIST_L2, 5); dout = cv2.distanceTransform((mu <= 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    sdf = (np.where(mu > 0.5, din, -dout) / 4).astype(np.float32)
    sd = cv2.resize(sdf, (W, H), interpolation=cv2.INTER_AREA)
    sel = sd > -10
    q = f(np.stack([xx[sel], yy[sel]], 1).astype(np.float64))
    uv = np.zeros((H, W, 2), np.float32); uv[sel] = q
    return uv, sd
OUT = {}
for side in ('L', 'R'):
    for direction in (1, -1):
        prev = None; psd = None
        k = 0
        for i in range(0, 35):
            k = (direction * i) % 96
            if direction == -1 and i == 0: 
                prev, psd = OUT.get((side, 0), (None, None)); continue
            uv, sd = shape_uv(side, k)
            if uv is None:
                prev, psd = None, None; continue
            if prev is not None:
                kp = (k - direction) % 96
                f = flow(S2[k], S2[kp])                     # k -> vorheriges Bild
                mx, my = xx + f[..., 0], yy + f[..., 1]
                car = np.stack([cv2.remap(prev[..., c], mx, my, cv2.INTER_LINEAR) for c in range(2)], -1)
                csd = cv2.remap(psd, mx, my, cv2.INTER_LINEAR, borderValue=-99)
                w = ALPHA * np.clip((csd + 6) / 4, 0, 1) * (sd > -10)
                uv = w[..., None] * car + (1 - w[..., None]) * uv
                # glatt halten: Rauschen im Fluss darf sich nicht aufsummieren (gewichtete Glättung im Bereich)
                msk = (sd > -10).astype(np.float32)
                nrm = cv2.GaussianBlur(msk, (0, 0), 2.5) + 1e-6
                uv = np.stack([cv2.GaussianBlur(uv[..., c] * msk, (0, 0), 2.5) / nrm for c in range(2)], -1) * msk[..., None] + uv * (1 - msk[..., None])
            OUT[(side, k)] = (uv, sd)
            prev, psd = uv, sd
np.savez_compressed('brust_uv.npz', **{f'{s}{k}_uv': v[0].astype(np.float32) for (s, k), v in OUT.items()}, **{f'{s}{k}_sd': v[1].astype(np.float16) for (s, k), v in OUT.items()})
print(len(OUT))
