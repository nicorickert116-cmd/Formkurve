"""Dichte Punktverfolgung (Fluss mit Vor-/Rückprüfung), Start in jedem Bild."""
import numpy as np, cv2, pickle
F = np.load('../flows96.npy', mmap_mode='r')
BD = np.fromfile('sil.bin', np.uint8).reshape(96, 720, 432)
DT = np.stack([cv2.distanceTransform(BD[k], cv2.DIST_L2, 5) for k in range(96)])
FW = [np.asarray(F[k, 0]).astype(np.float32) for k in range(96)]
BW = [np.asarray(F[k, 1]).astype(np.float32) for k in range(96)]
def samp2(f, p):
    x = p[:, 0].reshape(1, -1).astype(np.float32); y = p[:, 1].reshape(1, -1).astype(np.float32)
    return np.stack([cv2.remap(f[..., 0], x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[0],
                     cv2.remap(f[..., 1], x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[0]], 1)
def sampd(img, p):
    return cv2.remap(img, p[:, 0].reshape(1, -1).astype(np.float32), p[:, 1].reshape(1, -1).astype(np.float32), cv2.INTER_LINEAR)[0]
rng = np.random.default_rng(1)
starts, lens, pts = [], [], []
for s in range(96):
    ys, xs = np.nonzero(DT[s] > 2)
    sel = rng.choice(len(ys), min(len(ys), 1500), replace=False)
    P = np.stack([xs[sel], ys[sel]], 1).astype(np.float32) + rng.uniform(-0.5, 0.5, (len(sel), 2)).astype(np.float32)
    alive = np.ones(len(P), bool); hist = [P.copy()]; k = s
    for step in range(32):
        k2 = (k + 1) % 96
        Q = P + samp2(FW[k], P)
        err = np.linalg.norm(Q + samp2(BW[k], Q) - P, axis=1)
        alive &= (err < 0.6) & (sampd(DT[k2], Q) > 1.5)
        P = Q; k = k2
        hist.append(np.where(alive[:, None], P, np.nan))
        if alive.sum() < 5: break
    Hh = np.stack(hist, 1)
    L = np.isfinite(Hh[..., 0]).sum(1)
    for i in np.nonzero(L >= 4)[0]:
        starts.append(s); lens.append(L[i]); pts.append(Hh[i, :L[i]])
print('Spuren', len(starts), 'mittlere Länge', np.mean(lens))
pickle.dump((np.array(starts), np.array(lens), pts), open('tracks2.pkl', 'wb'))
