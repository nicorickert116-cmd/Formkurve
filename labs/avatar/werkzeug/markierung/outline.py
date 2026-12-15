import numpy as np, cv2
def catmull(pts, n=12, closed=True):
    P = np.asarray(pts, np.float32); out = []
    m = len(P)
    for i in range(m if closed else m - 1):
        p0, p1, p2, p3 = P[(i - 1) % m], P[i], P[(i + 1) % m], P[(i + 2) % m]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    return np.array(out, np.float32)
# Brustmuskeln in Bild 0 (Stufe 2), im Uhrzeigersinn ab Brustbein oben
LEFT = [(212.5, 151), (196, 148), (178, 147), (164, 149), (158, 158), (156, 172), (154.5, 186), (156, 198), (161, 205), (170, 210), (182, 213.5), (194, 214), (204, 211.5), (211, 206.5), (213, 196), (213, 172)]
RIGHT = [(2 * 216.5 - x, y) for x, y in LEFT]
def poly_mask(pts, H=720, W=432, S=8):
    c = catmull(pts)
    m = np.zeros((H * S, W * S), np.uint8)
    cv2.fillPoly(m, [np.round(c * S + S / 2 - 0.5).astype(np.int32)], 255, cv2.LINE_AA)
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
