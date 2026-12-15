"""Stetige Zuordnung Muskelbereich -> Vorbild je Bild: Randpunkte gleicher Richtung im auf Schwerpunkt und Streuung
normierten Bereich, über die Bilder geglättet, dann Dünnplatten-Abbildung."""
import numpy as np, cv2
from scipy.interpolate import RBFInterpolator
NA = 64
TH = np.linspace(-np.pi, np.pi, NA, endpoint=False)
def stats(m):
    w = np.clip(m, 0, 1).astype(np.float64)
    ys, xs = np.mgrid[0:m.shape[0], 0:m.shape[1]]
    s = w.sum(); cx = (w * xs).sum() / s; cy = (w * ys).sum() / s
    sx = np.sqrt((w * (xs - cx) ** 2).sum() / s); sy = np.sqrt((w * (ys - cy) ** 2).sum() / s)
    return np.array([cx, cy]), np.array([sx, sy])
def contour(m, S=4):
    mu = cv2.resize(m.astype(np.float32), (m.shape[1] * S, m.shape[0] * S), interpolation=cv2.INTER_LINEAR)
    cs, _ = cv2.findContours((mu > 0.5).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)[:, 0].astype(np.float64)
    return (c + 0.5) / S - 0.5
def rays(poly, c, s):
    """Schnitt der Strahlen (Richtungen TH im normierten Raum) mit dem Umriss; stetig in der Form."""
    q = (poly - c) / s
    a = np.arctan2(q[:, 1], q[:, 0]); r = np.hypot(q[:, 0], q[:, 1])
    o = np.argsort(a); a, r = a[o], r[o]
    a2 = np.r_[a - 2 * np.pi, a, a + 2 * np.pi]; r2 = np.r_[r, r, r]
    # bei mehreren Treffern je Richtung: äußerster (glatt über einen kleinen Winkelbereich)
    out = []
    for t in TH:
        sel = np.abs(np.angle(np.exp(1j * (a2 - t)))) < 0.06
        out.append(r2[sel].max() if sel.any() else np.interp(t, a2, r2))
    R = np.array(out)
    return c + s * np.stack([R * np.cos(TH), R * np.sin(TH)], 1)
def ref_points(poly):
    m = np.zeros((1200, 1000), np.uint8)
    cv2.fillPoly(m, [np.round(poly * 8).astype(np.int32)], 1, shift=3)
    c, s = stats(m.astype(np.float32))
    return rays(poly, c, s), c
def tps(P, Pc, Q, Qc):
    A = np.vstack([P, Pc[None]]); B = np.vstack([Q, Qc[None]])
    return RBFInterpolator(A, B, kernel='thin_plate_spline', smoothing=1.0)
