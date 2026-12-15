import numpy as np, cv2, sys
sys.path.insert(0, '.')
WK = '../arbeit/'
S2 = np.load(WK + 's2_96.npy', mmap_mode='r')
H, W = 720, 432
def fields_from(out, k):
    best = np.full((H, W), -99, np.float32); U = np.zeros((H, W), np.float32); V = np.zeros((H, W), np.float32)
    for (side, kk), (uv, r) in out.items():
        if kk != k: continue
        if r.max() < 0.5: continue
        mu = cv2.resize(r, (W * 4, H * 4), interpolation=cv2.INTER_LINEAR)
        din = cv2.distanceTransform((mu > 0.5).astype(np.uint8), cv2.DIST_L2, 5); dout = cv2.distanceTransform((mu <= 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        sd = cv2.resize((np.where(mu > 0.5, din, -dout) / 4).astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)
        thick = float(np.clip((sd.max() - 4.0) / 3.0, 0, 1)); sd = sd - 12.0 * (1 - thick)
        upd = sd > best
        U[upd] = uv[..., 0][upd]; V[upd] = uv[..., 1][upd]; best[upd] = sd[upd]
    return U, V, best
def render(out, tex, k, box, Z=2, lum0=0.6):
    y0, y1, x0, x1 = box
    img = np.asarray(S2[k]).astype(np.float32) / 255
    U0, V0, sd0 = fields_from(out, k)
    oh, ow = int((y1 - y0) * Z), int((x1 - x0) * Z)
    gy, gx = np.mgrid[0:oh, 0:ow].astype(np.float32)
    sx = x0 + (gx + 0.5) / Z - 0.5; sy = y0 + (gy + 0.5) / Z - 0.5
    im = cv2.remap(img, sx, sy, cv2.INTER_CUBIC)
    U = cv2.remap(U0, sx, sy, cv2.INTER_LINEAR); V = cv2.remap(V0, sx, sy, cv2.INTER_LINEAR); sd = cv2.remap(sd0, sx, sy, cv2.INTER_LINEAR, borderValue=-99)
    t = cv2.remap(tex.astype(np.float32) / 255, U, V, cv2.INTER_CUBIC)
    lo = cv2.GaussianBlur(im.mean(-1), (0, 0), 6 * Z)
    t = t * np.clip((lo / lum0) ** 0.6, 0.6, 1.35)[..., None]
    a = np.clip((sd + 0.9) / 1.8, 0, 1); a = a * a * (3 - 2 * a)
    o = im * (1 - a[..., None]) + t * a[..., None]
    g = np.clip(1 + sd / 11.0, 0, 1) ** 2 * (sd < 0.5) * (1 - a)
    o = o * (1 - 0.45 * g[..., None]) + g[..., None] * o.mean(-1, keepdims=True) * np.array([0.3, 0.42, 1.6]) * 0.55
    return (np.clip(o, 0, 1) * 255).astype(np.uint8)
def sheet(out, tex, ks, box, name, Z=2, lum0=0.6):
    t = [render(out, tex, k, box, Z, lum0) for k in ks]
    for x, k in zip(t, ks): cv2.putText(x, str(k), (4, 16), 0, 0.5, (255, 255, 255), 1)
    rows = [np.hstack(t[i:i + 4]) for i in range(0, len(t), 4)]
    cv2.imwrite(name, np.vstack(rows))
