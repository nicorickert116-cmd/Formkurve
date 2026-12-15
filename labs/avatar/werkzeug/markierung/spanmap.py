"""Zuordnung für Gliedmaßen: zeilenweise Spanne des Muskels auf die Spanne im Schlüsselbild abbilden (oben/unten
normiert), über die Bilder geglättet. Stabil, ohne Verwirbelung."""
import numpy as np, cv2
NR = 64
def spans(m):
    b = m > 0.5
    rows = np.nonzero(b.any(1))[0]
    if len(rows) < 4: return None
    top, bot = rows.min(), rows.max()
    ys = np.linspace(top, bot, NR)
    xl = np.full(NR, np.nan); xr = np.full(NR, np.nan)
    for i, y in enumerate(ys):
        r = b[int(round(y))]
        xs = np.nonzero(r)[0]
        if len(xs): xl[i], xr[i] = xs.min(), xs.max() + 1
    ok = ~np.isnan(xl)
    xl = np.interp(np.arange(NR), np.nonzero(ok)[0], xl[ok]); xr = np.interp(np.arange(NR), np.nonzero(ok)[0], xr[ok])
    k = cv2.getGaussianKernel(9, 2).ravel()
    xl = np.convolve(np.pad(xl, 4, mode='edge'), k, 'valid'); xr = np.convolve(np.pad(xr, 4, mode='edge'), k, 'valid')
    return np.r_[top, bot, xl, xr]
def smooth_seq(S, order):
    ks = [k for k in order if S.get(k) is not None]
    for it in range(3):
        S2 = {}
        for i, k in enumerate(ks):
            acc, w = 2 * S[k], 2.0
            for j in (i - 1, i + 1):
                if 0 <= j < len(ks) and abs(order.index(ks[j]) - order.index(k)) == 1: acc = acc + S[ks[j]]; w += 1
            S2[k] = acc / w
        S = {**S, **S2}
    return S
def uv_from(sp, sp0, H, W):
    top, bot, xl, xr = sp[0], sp[1], sp[2:2 + NR], sp[2 + NR:]
    t0, b0, xl0, xr0 = sp0[0], sp0[1], sp0[2:2 + NR], sp0[2 + NR:]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    f = np.clip((yy - top) / max(bot - top, 1), -0.2, 1.2) * (NR - 1)
    L = np.interp(f, np.arange(NR), xl); R = np.interp(f, np.arange(NR), xr)
    L0 = np.interp(f, np.arange(NR), xl0); R0 = np.interp(f, np.arange(NR), xr0)
    u = (xx - L) / np.maximum(R - L, 1)
    x0 = L0 + u * (R0 - L0)
    y0 = t0 + f / (NR - 1) * (b0 - t0)
    return np.stack([x0, y0], -1).astype(np.float32)
