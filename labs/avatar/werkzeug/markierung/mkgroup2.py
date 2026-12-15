"""Muskel mit Gemini-Vorbild über alle Winkel: Bereich je Bild aus der Gruppenmaske (Seiten über den Fluss
zugeordnet), am Schlüsselbild genau der Gemini-Bereich (sanfter Übergang), Vorbildkoordinate mitgetragen und zur
Formzuordnung des Bilds hingezogen."""
import numpy as np, cv2, sys
sys.path.insert(0, '.')
import mkgroup as MG, mkmap as K
from scipy import ndimage as nd
H, W, N = 720, 432, 96
yy, xx = MG.yy, MG.xx
def comps_of(m, amin=40):
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    return [(lab == i) for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= amin]
def sdf(m):
    m = m > 0.5
    return (cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5)).astype(np.float32)
def warp(a, f):
    return cv2.remap(a, xx + f[..., 0], yy + f[..., 1], cv2.INTER_LINEAR, borderValue=0)
def regions(g, Kf, kcomps, grow, rng=48, tau=3.0, skin=True):
    F = MG.flows()
    R = {}
    for si, c in enumerate(kcomps):
        side = 'LR'[si] if len(kcomps) == 2 else 'L'
        for d in (1, -1):
            prev = c.astype(np.float32); R[(side, Kf)] = prev
            for i in range(1, rng + 1):
                k = (Kf + d * i) % N; kp = (Kf + d * (i - 1)) % N
                f = (F[kp, 1] if d == 1 else F[k, 0]).astype(np.float32)
                car = warp(prev, f)
                gk = (sdf(np.asarray(MG.G[k, g]) > 0.5) > -grow) & (np.asarray(MG.SK[k]) > 0.5 if skin else np.asarray(MG.BD[k]) > 0.5)
                cand = comps_of(gk)
                best, ov = None, 0
                for cc in cand:
                    o = (car[cc] > 0.5).sum()
                    if o > ov: best, ov = cc, o
                if best is None or ov < 10:                     # Muskel verschwindet: über drei Bilder einschrumpfen
                    s0 = sdf(prev); mx = max(float(s0.max()), 1.0)
                    for j in range(3):
                        kk = (Kf + d * (i + j)) % N
                        R[(side, kk)] = np.clip(s0 - mx * (j + 1) / 3 + 0.5, 0, 1).astype(np.float32)
                    break
                w = np.exp(-i / tau)
                r = w * car + (1 - w) * best.astype(np.float32)
                R[(side, k)] = r; prev = r
    return R
def uvs(Kf, kcomps, R, rng=48, alpha=0.85):
    F = MG.flows()
    KP = {}
    for si, c in enumerate(kcomps):
        side = 'LR'[si] if len(kcomps) == 2 else 'L'
        poly = K.contour(c.astype(np.float32)); cc, ss = K.stats(c.astype(np.float32))
        KP[side] = (K.rays(poly, cc, ss), cc)
    OUT = {}
    for side in KP:
        for d in (1, -1):
            uv = np.stack([xx, yy], -1).astype(np.float32)
            OUT[(side, Kf)] = (uv, sdf(R[(side, Kf)]))
            prev = uv; psd = OUT[(side, Kf)][1]
            for i in range(1, rng + 1):
                k = (Kf + d * i) % N; kp = (Kf + d * (i - 1)) % N
                if (side, k) not in R or R[(side, k)].max() < 0.5: break
                r = R[(side, k)]; sd = sdf(r)
                # Formzuordnung dieses Bilds
                sel = sd > -10
                f = (F[kp, 1] if d == 1 else F[k, 0]).astype(np.float32)
                car = np.stack([warp(prev[..., j], f) for j in range(2)], -1)
                if (r > 0.5).sum() >= 60:
                    poly = K.contour(r); c0, s0 = K.stats(r * (r > 0.02))
                    P = K.rays(poly, c0, s0)
                    f_tps = K.tps(P, c0, KP[side][0], KP[side][1])
                    shp = np.zeros((H, W, 2), np.float32); shp[sel] = f_tps(np.stack([xx[sel], yy[sel]], 1).astype(np.float64))
                else:
                    shp = car
                csd = cv2.remap(psd, xx + f[..., 0], yy + f[..., 1], cv2.INTER_LINEAR, borderValue=-99)
                w = alpha * np.clip((csd + 6) / 4, 0, 1) * sel
                u = w[..., None] * car + (1 - w[..., None]) * shp
                msk = sel.astype(np.float32); nrm = cv2.GaussianBlur(msk, (0, 0), 2.5) + 1e-6
                u = np.stack([cv2.GaussianBlur(u[..., j] * msk, (0, 0), 2.5) / nrm for j in range(2)], -1) * msk[..., None] + u * (1 - msk[..., None])
                OUT[(side, k)] = (u, sd); prev = u; psd = sd
    return OUT

def extend_tex(tex, comps, pad=2):
    """Außerhalb des Gemini-Bereichs die Randfarbe fortsetzen (damit keine Haut oder Hintergrund hereinläuft)."""
    m = np.zeros(tex.shape[:2], bool)
    for c in comps: m |= c
    m = nd.binary_erosion(m, iterations=pad)
    iy, ix = nd.distance_transform_edt(~m, return_distances=False, return_indices=True)
    return tex[iy, ix]
