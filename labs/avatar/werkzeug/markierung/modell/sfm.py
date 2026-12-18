import numpy as np, pickle
from drv import A0, XC, BETA
from vis import cam
tr = pickle.load(open('tracks.pkl', 'rb'))
T = len(tr)
ti, fk, ob = [], [], []
for t, (s, H) in enumerate(tr):
    for j in range(len(H)):
        ti.append(t); fk.append((s + j) % 96); ob.append(H[j])
ti = np.array(ti); fk = np.array(fk); ob = np.array(ob, np.float64)
def projv0(P, th, F, xc, beta=BETA, ppy=360.0, yc=662.73):
    D = F; al = np.arctan((yc - ppy) / F); phi = beta - al; hc = D * np.tan(beta)
    a = np.deg2rad(th); c, s = np.cos(a), np.sin(a)
    X, Y, Z = P[..., 0], P[..., 1], P[..., 2]
    Xr = X * c + Z * s; Zr = -X * s + Z * c
    vx, vy, vz = Xr, Y - hc, Zr - D
    sp, cp = np.sin(phi), np.cos(phi)
    depth = -vy * sp - vz * cp
    return np.stack([xc + F * vx / depth, ppy - F * (vy * cp - vz * sp) / depth], -1)
projv = projv0
def init_P(th, F, xc):
    P = np.zeros((T, 3))
    for t, (s, H) in enumerate(tr):
        u, v = H[0]; a = np.deg2rad(th[s % 96])
        Xp = u - xc; Y = (662.73 - v) * 1.0
        P[t] = [Xp * np.cos(a), Y, Xp * np.sin(a)]   # Z' = 0 zurückgedreht
    return P
def huber(r, c=1.5):
    n = np.linalg.norm(r, axis=1); return np.where(n < c, 1.0, c / np.maximum(n, 1e-9))
def step_P(P, th, F, xc, lam=1e-3):
    r = projv(P[ti], th[fk], F, xc) - ob; w = huber(r)
    J = np.zeros((len(ti), 2, 3))
    for d in range(3):
        dP = P.copy(); dP[:, d] += 0.5
        J[:, :, d] = (projv(dP[ti], th[fk], F, xc) - ob - r) / 0.5
    A = np.zeros((T, 3, 3)); b = np.zeros((T, 3))
    np.add.at(A, ti, w[:, None, None] * np.einsum('nij,nik->njk', J, J))
    np.add.at(b, ti, w[:, None] * np.einsum('nij,ni->nj', J, r))
    A += lam * np.eye(3) * (np.trace(A, axis1=1, axis2=2)[:, None, None] / 3 + 1e-6)
    return P - np.linalg.solve(A, b[..., None])[..., 0]
def step_th(P, th, F, xc):
    r = projv(P[ti], th[fk], F, xc) - ob; w = huber(r)
    J = (projv(P[ti], th[fk] + 0.1, F, xc) - ob - r) / 0.1
    num = np.bincount(fk, w * (J * r).sum(1), 96); den = np.bincount(fk, w * (J * J).sum(1), 96) + 1e-6
    nt = th - num / den; nt[0] = 0.0
    return nt
def cost(P, th, F, xc):
    r = projv(P[ti], th[fk], F, xc) - ob; n = np.linalg.norm(r, axis=1)
    return np.median(n), np.mean(np.minimum(n, 5)), n
def solve(F, xc, th0, iters=25, verbose=False):
    th = th0.copy(); P = init_P(th, F, xc)
    for i in range(iters):
        for _ in range(3): P = step_P(P, th, F, xc)
        th = step_th(P, th, F, xc)
        if verbose and i % 5 == 4: print(i, cost(P, th, F, xc)[:2], flush=True)
    for _ in range(5): P = step_P(P, th, F, xc)
    return P, th
if __name__ == '__main__':
    res = {}
    for F in [1200, 2000, 3500]:
        for xc in [216.0, 219.0, 222.0]:
            P, th = solve(F, xc, A0)
            c = cost(P, th, F, xc); res[(F, xc)] = c[:2]; print(F, xc, np.round(c[:2], 3), flush=True)
