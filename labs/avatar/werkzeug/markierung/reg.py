"""Gemini-Bild auf das Originalbild ausrichten (affin, ECC) und markierten Bereich aus der Rötung gegenüber dem
Original bestimmen."""
import numpy as np, cv2, sys
def align(gem, orig):
    H, W = orig.shape[:2]
    g = cv2.resize(gem, (W, H), interpolation=cv2.INTER_AREA)
    a = cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    b = cv2.cvtColor(g, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    # Rot nicht zum Ausrichten verwenden
    red = redness(g) - redness(orig)
    m = ((red < 0.08) & (a > 0.03)).astype(np.uint8)
    warp = np.eye(2, 3, dtype=np.float32)
    for s in (0.25, 0.5, 1.0):
        aa = cv2.resize(a, None, fx=s, fy=s); bb = cv2.resize(b, None, fx=s, fy=s); mm = cv2.resize(m, None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST)
        w = warp.copy(); w[:, 2] *= s
        _, w = cv2.findTransformECC(aa, bb, w, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), mm, 5)
        warp = w.copy(); warp[:, 2] /= s
    gw = cv2.warpAffine(g, warp, (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)
    return gw, warp
def redness(img):
    f = img.astype(np.float32) / 255
    return f[..., 2] - 0.5 * (f[..., 1] + f[..., 0])
