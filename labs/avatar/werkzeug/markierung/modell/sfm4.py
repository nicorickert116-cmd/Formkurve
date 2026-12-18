import numpy as np
import sfm
from sfm import *
BETA9 = np.deg2rad(9.0)
def pj(P, th, d, F, xc):
    uv = sfm.projv0(P, th, F, xc, BETA9)
    return uv + d
def stepP(P, th, d, F, xc, lam=1e-3):
    r = pj(P[ti], th[fk], d[fk], F, xc) - ob; w = huber(r)
    J = np.zeros((len(ti), 2, 3))
    for k in range(3):
        dP = P.copy(); dP[:, k] += 0.5
        J[:, :, k] = (pj(dP[ti], th[fk], d[fk], F, xc) - ob - r) / 0.5
    A = np.zeros((T, 3, 3)); b = np.zeros((T, 3))
    np.add.at(A, ti, w[:, None, None] * np.einsum('nij,nik->njk', J, J))
    np.add.at(b, ti, w[:, None] * np.einsum('nij,ni->nj', J, r))
    A += lam * np.eye(3) * (np.trace(A, axis1=1, axis2=2)[:, None, None] / 3 + 1e-6)
    return P - np.linalg.solve(A, b[..., None])[..., 0]
def stepF(P, th, d, F, xc):
    r = pj(P[ti], th[fk], d[fk], F, xc) - ob; w = huber(r)
    J = np.zeros((len(ti), 2, 3))
    J[:, :, 0] = (pj(P[ti], th[fk] + 0.1, d[fk], F, xc) - ob - r) / 0.1
    J[:, 0, 1] = 1.0; J[:, 1, 2] = 1.0
    A = np.zeros((96, 3, 3)); b = np.zeros((96, 3))
    np.add.at(A, fk, w[:, None, None] * np.einsum('nij,nik->njk', J, J))
    np.add.at(b, fk, w[:, None] * np.einsum('nij,ni->nj', J, r))
    A += 1e-3 * np.eye(3) * (np.trace(A, axis1=1, axis2=2)[:, None, None] / 3)
    x = np.linalg.solve(A, b[..., None])[..., 0]
    nt = th - x[:, 0]; nd = d - x[:, 1:]
    nt[0] = 0.0; nd -= nd.mean(0)
    return nt, nd
def costd(P, th, d, F, xc):
    n = np.linalg.norm(pj(P[ti], th[fk], d[fk], F, xc) - ob, axis=1); return np.median(n), np.mean(np.minimum(n, 5)), n
F, xc = 2000.0, 222.0
if __name__ == "__main__":
    th = np.load('sfm_th.npy'); d = np.zeros((96, 2)); P = np.load('sfm_P.npy')
    for i in range(30):
        for _ in range(2): P = stepP(P, th, d, F, xc)
        th, d = stepF(P, th, d, F, xc)
    for _ in range(4): P = stepP(P, th, d, F, xc)
    print(np.round(costd(P, th, d, F, xc)[:2], 3))
    np.save('sfm4_th.npy', th); np.save('sfm4_d.npy', d); np.save('sfm4_P.npy', P)
