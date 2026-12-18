import numpy as np, cv2
WK = '../../arbeit/'
F = np.load('../flows96.npy', mmap_mode='r')
BD = np.fromfile('sil.bin', np.uint8).reshape(96, 720, 432)
DT = np.stack([cv2.distanceTransform(BD[k], cv2.DIST_L2, 5) for k in range(96)])
def samp(img, p):
    return cv2.remap(img, p[:, 0].reshape(1, -1).astype(np.float32), p[:, 1].reshape(1, -1).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[0]
tracks = []   # Liste von (startbild, array n x 2)
rng = np.random.default_rng(0)
for s in range(0, 96, 3):
    ys, xs = np.nonzero(DT[s] > 5)
    sel = rng.choice(len(ys), min(len(ys), 350), replace=False)
    P = np.stack([xs[sel], ys[sel]], 1).astype(np.float32) + rng.uniform(-0.5, 0.5, (len(sel), 2)).astype(np.float32)
    alive = np.ones(len(P), bool); hist = [P.copy()]
    k = s
    for step in range(36):
        fw = np.asarray(F[k, 0]).astype(np.float32); bw = np.asarray(F[k, 1]).astype(np.float32)
        k2 = (k + 1) % 96
        d = np.stack([samp(fw[..., 0], P), samp(fw[..., 1], P)], 1)
        Q = P + d
        b = np.stack([samp(bw[..., 0], Q), samp(bw[..., 1], Q)], 1)
        err = np.linalg.norm(Q + b - P, axis=1)
        alive &= (err < 0.6) & (samp(DT[k2], Q) > 3)
        P = Q; k = k2
        hist.append(np.where(alive[:, None], P, np.nan))
        if alive.sum() < 5: break
    H = np.stack(hist, 1)   # n x len x 2
    for i in range(len(H)):
        L = np.isfinite(H[i, :, 0]).sum()
        if L >= 8: tracks.append((s, H[i, :L].copy()))
print(len(tracks), np.mean([len(t[1]) for t in tracks]))
import pickle; pickle.dump(tracks, open('tracks.pkl', 'wb'))
