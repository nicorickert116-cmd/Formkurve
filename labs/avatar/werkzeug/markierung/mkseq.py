"""Randpunkte aller Bilder bestimmen und zeitlich glätten (je Muskel und Seite)."""
import numpy as np, cv2, sys
sys.path.insert(0, '.')
import mkmap as K
def sequence(R, side, frames):
    P, C, have = {}, {}, {}
    for k in frames:
        key = f'{side}{k}'
        if key not in R.files: continue
        m = R[key].astype(np.float32)
        if (m > 0.5).sum() < 25: continue
        c, s = K.stats(m * (m > 0.02))
        poly = K.contour(m)
        P[k] = K.rays(poly, c, s); C[k] = c
    # zeitlich glätten: Nachbarbilder (vorhandene) mit Gewichten 1-2-1, zweimal
    ks = sorted(P, key=lambda k: frames.index(k))
    for it in range(2):
        P2, C2 = {}, {}
        for i, k in enumerate(ks):
            acc, cc, ws = 2 * P[k], 2 * C[k], 2.0
            for j in (i - 1, i + 1):
                if 0 <= j < len(ks) and abs(frames.index(ks[j]) - frames.index(k)) == 1:
                    acc = acc + P[ks[j]]; cc = cc + C[ks[j]]; ws += 1
            P2[k] = acc / ws; C2[k] = cc / ws
        P, C = P2, C2
    return P, C
