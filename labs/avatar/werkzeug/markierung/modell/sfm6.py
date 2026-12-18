"""Gemeinsame Verfeinerung: Winkel und Versatz je Bild + 3D-Punkte (dichte Spuren)."""
import sys; sys.path.insert(0, '.')
import numpy as np, pickle
import cam
st, ln, pts = pickle.load(open('tracks2.pkl', 'rb'))
T = len(st)
ti = np.repeat(np.arange(T), ln)
fk = np.concatenate([(st[t] + np.arange(ln[t])) % 96 for t in range(T)])
ob = np.concatenate(pts).astype(np.float64)
P = np.load('sfm5.npz')['P']
th = cam.TH.copy(); d = cam.DXY.copy()
def pj(P, th_o, d_o):
    a = np.deg2rad(th_o); c, s = np.cos(a), np.sin(a)
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2]
    Xr = X * c + Z * s; Zr = -X * s + Z * c
    vx, vy, vz = Xr, Y - cam.HC, Zr - cam.D
    sp, cp = np.sin(cam.PHI), np.cos(cam.PHI)
    depth = -vy * sp - vz * cp
    return np.stack([cam.XC + cam.F * vx / depth + d_o[:, 0], cam.PPY - cam.F * (vy * cp - vz * sp) / depth + d_o[:, 1]], -1)
def hub(r, c=1.5):
    n = np.linalg.norm(r, axis=1); return np.where(n < c, 1.0, c / np.maximum(n, 1e-9)), n
for it in range(8):
    # Punkte
    for _ in range(2):
        r = pj(P[ti], th[fk], d[fk]) - ob; w, n = hub(r)
        J = np.zeros((len(ti), 2, 3))
        for q in range(3):
            dP = P.copy(); dP[:, q] += 0.5
            J[:, :, q] = (pj(dP[ti], th[fk], d[fk]) - ob - r) / 0.5
        A = np.zeros((T, 3, 3)); b = np.zeros((T, 3))
        np.add.at(A, ti, w[:, None, None] * np.einsum('nij,nik->njk', J, J))
        np.add.at(b, ti, w[:, None] * np.einsum('nij,ni->nj', J, r))
        A += 1e-2 * np.eye(3) * (np.trace(A, axis1=1, axis2=2)[:, None, None] / 3 + 1e-6)
        P = P - np.linalg.solve(A, b[..., None])[..., 0]
    # Kameras je Bild
    r = pj(P[ti], th[fk], d[fk]) - ob; w, n = hub(r)
    J = np.zeros((len(ti), 2, 3))
    J[:, :, 0] = (pj(P[ti], th[fk] + 0.1, d[fk]) - ob - r) / 0.1
    J[:, 0, 1] = 1.0; J[:, 1, 2] = 1.0
    A = np.zeros((96, 3, 3)); b = np.zeros((96, 3))
    np.add.at(A, fk, w[:, None, None] * np.einsum('nij,nik->njk', J, J))
    np.add.at(b, fk, w[:, None] * np.einsum('nij,ni->nj', J, r))
    A += 1e-3 * np.eye(3) * (np.trace(A, axis1=1, axis2=2)[:, None, None] / 3)
    x = np.linalg.solve(A, b[..., None])[..., 0]
    th = th - x[:, 0]; d = d - x[:, 1:]; th -= th[0]; d -= d.mean(0)
    print(it, 'Rest Median', round(np.median(n), 3), 'Winkeländerung max', round(np.abs(x[:, 0]).max(), 2), flush=True)
r = pj(P[ti], th[fk], d[fk]) - ob; n = np.linalg.norm(r, axis=1)
res = np.bincount(ti, n, T) / ln
np.savez('sfm6.npz', P=P, res=res, th=th, d=d)
print('Rest Median', np.median(n), 'je Spur 90%', np.percentile(res, 90))
print('Winkel gegen vorher', np.round(th - cam.TH, 1))
