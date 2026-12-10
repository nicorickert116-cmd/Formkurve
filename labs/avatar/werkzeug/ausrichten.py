"""Dichte Zuordnung zwischen zwei Körperbildern beim gleichen Drehwinkel (Stufe 2 und eine andere Stufe), für stufen.py.
Gemini zeichnet in jeder Stufe denselben Mann, aber mit anderer Form: breitere Schultern, dickere Arme, weicherer Bauch.
Der übliche optische Fluss (DIS) versagt bei solchen großen, glatten Formänderungen und auf den einfarbigen dunklen
Shorts. Deshalb wird hier eine diffeomorphe Demons-Registrierung auf mehreren Merkmalskanälen gerechnet:
  - vorzeichenbehaftete Abstandsfelder des Körperumrisses, der Shorts und der Haut (die Ränder ziehen einander an,
    auch über große Entfernungen und mitten auf den Shorts),
  - die Helligkeit der Haut (Muskelrillen, Nabel, Brustwarzen, Kniescheiben richten das Innere aus).
Grob nach fein über eine Bildpyramide; das Ergebnis ist glatt und umkehrbar. Außerhalb des Körpers wird die Bewegung
vom Rand nach außen fortgesetzt, damit der Hintergrund mitgeht und keine Schlieren entstehen."""
import cv2
import numpy as np
from scipy import ndimage as nd


def sdf(mask, clip=40.0):
    """Vorzeichenbehafteter Abstand zum Rand (innen positiv), begrenzt."""
    m = mask.astype(bool)
    if not m.any():
        return np.full(m.shape, -clip, np.float32)
    inside = nd.distance_transform_edt(m)
    outside = nd.distance_transform_edt(~m)
    return np.clip(inside - outside, -clip, clip).astype(np.float32)


def _grid(h, w):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return xx, yy


def warp(img, u, border=cv2.BORDER_REPLICATE, interp=cv2.INTER_LINEAR):
    """img an x + u(x) abtasten."""
    h, w = u.shape[:2]
    xx, yy = _grid(h, w)
    return cv2.remap(img, xx + u[..., 0], yy + u[..., 1], interp, borderMode=border)


def compose(a, b):
    """Verkettung: erst a, dann b (x -> x + a(x) -> ... ), Ergebnis c(x) = a(x) + b(x + a(x))."""
    return a + warp(b, a)


def invert(u, iters=20):
    """Umkehrung eines glatten Verschiebungsfelds: v(y) = -u(y + v(y))."""
    v = -u.copy()
    for _ in range(iters):
        v = -warp(u, v)
    return v


def _smooth(f, s):
    if s <= 0:
        return f
    return np.stack([cv2.GaussianBlur(f[..., c], (0, 0), s) for c in range(f.shape[-1])], -1)


def demons(fixed, moving, weights, levels=4, iters=(60, 50, 40, 25), fluid=1.0, diff=2.0, init=None, step=1.0):
    """Verschiebung u (auf dem Raster von fixed), sodass moving(x + u(x)) ≈ fixed(x).
    fixed, moving: Liste von Kanälen (H x W float32), weights: Gewicht je Kanal. init: Startwert in voller Auflösung."""
    H, W = fixed[0].shape
    pyr_f, pyr_m = [list(fixed)], [list(moving)]
    for _ in range(levels - 1):
        pyr_f.append([cv2.pyrDown(c) for c in pyr_f[-1]])
        pyr_m.append([cv2.pyrDown(c) for c in pyr_m[-1]])
    u = None
    for lev in range(levels - 1, -1, -1):
        F, Mv = pyr_f[lev], pyr_m[lev]
        h, w = F[0].shape
        sc = w / W
        if u is None:
            u = (cv2.resize(init, (w, h), interpolation=cv2.INTER_AREA) * sc) if init is not None else np.zeros((h, w, 2), np.float32)
        else:
            u = cv2.resize(u, (w, h), interpolation=cv2.INTER_LINEAR) * 2.0
        gf = [(cv2.Sobel(c, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(c, cv2.CV_32F, 0, 1, ksize=3) / 8) for c in F]
        n = iters[min(levels - 1 - lev, len(iters) - 1)] if lev < len(iters) else iters[-1]
        for _ in range(n):
            num = np.zeros((h, w, 2), np.float32)
            den = np.zeros((h, w), np.float32)
            for c, wt in enumerate(weights):
                mw = warp(Mv[c], u)
                gx = cv2.Sobel(mw, cv2.CV_32F, 1, 0, ksize=3) / 8
                gy = cv2.Sobel(mw, cv2.CV_32F, 0, 1, ksize=3) / 8
                sx, sy = 0.5 * (gf[c][0] + gx), 0.5 * (gf[c][1] + gy)
                d = mw - F[c]
                num[..., 0] += wt * d * sx
                num[..., 1] += wt * d * sy
                den += wt * (sx * sx + sy * sy + d * d * 0.25)
            du = -num / (den[..., None] + 1e-3)
            du = np.clip(du * step, -1.5, 1.5)
            du = _smooth(du, fluid)
            u = compose(u, du) if False else u + du
            u = _smooth(u, diff)
    return u


def extend_outside(u, body, s=10.0):
    """Bewegung außerhalb des Körpers aus dem Rand fortsetzen (gewichtetes Weichzeichnen), innen unverändert."""
    m = cv2.GaussianBlur(body.astype(np.float32), (0, 0), 1.5)
    num = _smooth(u * m[..., None], s)
    den = cv2.GaussianBlur(m, (0, 0), s)[..., None]
    far = np.where(den > 1e-3, num / np.maximum(den, 1e-3), 0)
    # sehr weit draußen langsam auf 0 (der Hintergrund steht)
    dist = nd.distance_transform_edt(~body.astype(bool)).astype(np.float32)
    far = far * np.exp(-(dist / 120.0) ** 2)[..., None]
    a = np.clip(m * 1.2, 0, 1)[..., None]
    return a * u + (1 - a) * far
