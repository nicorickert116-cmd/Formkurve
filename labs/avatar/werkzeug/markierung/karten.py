"""Farbige Muskelkarten von Gemini (je Schlüsselwinkel) ausrichten und in Gruppenmasken zerlegen."""
import numpy as np, cv2, sys
from scipy import ndimage as nd
X0, W = 423, 432
UP = {'Brust': 0, 'Schultern': 30, 'Bizeps': 60, 'Rücken': 90, 'Trizeps': 120, 'Rumpf': 150}
LO = {'Beine': 0, 'Po & Beinbeuger': 120, 'Waden': 60}
def align(gem, raw):
    H, Wr = raw.shape[:2]
    g = cv2.resize(gem, (Wr, H), interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(g, cv2.COLOR_BGR2HSV)
    colored = (hsv[..., 1] > 150) & (hsv[..., 2] > 100)
    a = cv2.cvtColor(raw, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255; b = cv2.cvtColor(g, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    m = ((~nd.binary_dilation(colored, iterations=3)) & (a > 0.03)).astype(np.uint8)
    warp = np.eye(2, 3, dtype=np.float32)
    for s in (0.25, 0.5, 1.0):
        aa = cv2.resize(a, None, fx=s, fy=s); bb = cv2.resize(b, None, fx=s, fy=s); mm = cv2.resize(m, None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST)
        w = warp.copy(); w[:, 2] *= s
        _, w = cv2.findTransformECC(aa, bb, w, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), mm, 5)
        warp = w.copy(); warp[:, 2] /= s
    return cv2.warpAffine(g, warp, (Wr, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)[:, X0:X0 + W]
def masks(img, classes, raw_crop):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.int32)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    diff = np.abs(img.astype(np.int32) - raw_crop.astype(np.int32)).sum(-1)
    col = (s > 140) & (v > 90) & (diff > 60)
    out = {}
    for name, hc in classes.items():
        dh = np.minimum(np.abs(h - hc), 180 - np.abs(h - hc))
        m = col & (dh < 14)
        m = nd.binary_opening(m, np.ones((3, 3)))
        m = nd.binary_closing(m, np.ones((3, 3)))
        m = nd.binary_fill_holes(m)
        n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
        keep = np.zeros_like(m)
        for i in range(1, n):
            if st[i, cv2.CC_STAT_AREA] >= 60: keep |= lab == i
        out[name] = keep
    return out
def decode_b64(path):
    import base64, zlib
    s = zlib.decompress(base64.b64decode(open(path).read().strip()), -15).decode()
    lab = np.zeros((720, 432), np.uint8)
    for y, row in enumerate(s.split(';')):
        x = 0
        for run in row.split(','):
            l, n = map(int, run.split(':')); lab[y, x:x + n] = l; x += n
    return lab
HUEIDX = {0: 1, 60: 2, 120: 3, 180: 4, 240: 5, 300: 6}       # Kennzahl im Browser-Etikett
def masks_from_lab(lab, classes):
    out = {}
    for name, hc in classes.items():
        m = lab == HUEIDX[hc * 2]
        m = nd.binary_opening(m, np.ones((3, 3))); m = nd.binary_closing(m, np.ones((3, 3))); m = nd.binary_fill_holes(m)
        n, l2, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
        keep = np.zeros_like(m)
        for i in range(1, n):
            if st[i, cv2.CC_STAT_AREA] >= 60: keep |= l2 == i
        out[name] = keep
    return out
