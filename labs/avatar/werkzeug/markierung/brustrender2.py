import numpy as np, cv2, sys
sys.path.insert(0, '.')
import transfer as T, mkmap as K, mkseq as Q
WK = '../arbeit/'
S2 = np.load(WK + 's2_96.npy', mmap_mode='r')
REG = np.load('brust_regions.npz')
ref = cv2.imread('vorbild/gemini_brust_vorbild.png').astype(np.float32) / 255
H, W = 720, 432
FR = list(range(62, 96)) + list(range(0, 35))
REFP = {s: K.ref_points(np.array(p, np.float64)) for s, p in (('L', T.REFL), ('R', T.REFR))}
SEQ = {s: Q.sequence(REG, s, FR) for s in ('L', 'R')}
MAPS = {}
def mapping(side, k):
    if (side, k) not in MAPS:
        P, C = SEQ[side]
        if k not in P: MAPS[(side, k)] = None
        else:
            q, qc = REFP[side]
            MAPS[(side, k)] = K.tps(P[k], C[k], q, qc)
    return MAPS[(side, k)]
def uv_at(k, sx, sy):
    """Je Bildpunkt: Vorbild-Koordinate und Randabstand des nächsten Brustbereichs."""
    best = np.full(sx.shape, -99, np.float32); U = np.zeros(sx.shape, np.float32); V = np.zeros(sx.shape, np.float32)
    for side in ('L', 'R'):
        key = f'{side}{k}'
        f = mapping(side, k)
        if f is None: continue
        m = REG[key].astype(np.float32)
        mu = cv2.resize(m, (W * 4, H * 4), interpolation=cv2.INTER_LINEAR)
        din = cv2.distanceTransform((mu > 0.5).astype(np.uint8), cv2.DIST_L2, 5); dout = cv2.distanceTransform((mu <= 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        sdf = (np.where(mu > 0.5, din, -dout) / 4).astype(np.float32)
        thick = float(np.clip((din.max() / 4 - 2.5) / 4.0, 0, 1))
        sd = cv2.remap(sdf, (sx + 0.5) * 4 - 0.5, (sy + 0.5) * 4 - 0.5, cv2.INTER_LINEAR, borderValue=-99) - 3.0 * (1 - thick)
        sel = sd > -8
        q = f(np.stack([sx[sel], sy[sel]], 1).astype(np.float64))
        upd = sd > best
        uu = np.zeros_like(U); vv = np.zeros_like(V); uu[sel] = q[:, 0]; vv[sel] = q[:, 1]
        U[upd] = uu[upd]; V[upd] = vv[upd]; best[upd] = sd[upd]
    return U, V, best
def render(k, y0=80, y1=360, x0=40, x1=400, Z=2):
    img = np.asarray(S2[k]).astype(np.float32) / 255
    oh, ow = int((y1 - y0) * Z), int((x1 - x0) * Z)
    gy, gx = np.mgrid[0:oh, 0:ow].astype(np.float32)
    sx = x0 + (gx + 0.5) / Z - 0.5; sy = y0 + (gy + 0.5) / Z - 0.5
    im = cv2.remap(img, sx, sy, cv2.INTER_CUBIC)
    U, V, sd = uv_at(k, sx, sy)
    tex = cv2.remap(ref, U, V, cv2.INTER_CUBIC)
    lo = cv2.GaussianBlur(im.mean(-1), (0, 0), 6 * Z)
    reg = sd > 1.5
    if reg.sum() > 20: tex = tex * np.clip((lo / 0.608) ** 0.6, 0.6, 1.35)[..., None]
    a = np.clip((sd + 0.9) / 1.8, 0, 1); a = a * a * (3 - 2 * a)
    out = im * (1 - a[..., None]) + tex * a[..., None]
    g = np.clip(1 + sd / 11.0, 0, 1) ** 2 * (sd < 0.5) * (1 - a)
    out = out * (1 - 0.45 * g[..., None]) + g[..., None] * out.mean(-1, keepdims=True) * np.array([0.3, 0.42, 1.6]) * 0.55
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)
