"""3D-Punkt je Spur bei festen Kameras (Gauß-Newton, robust)."""
import sys; sys.path.insert(0, '.')
import numpy as np, pickle
from cam import project, TH
st, ln, pts = pickle.load(open('tracks2.pkl', 'rb'))
T = len(st)
ti = np.repeat(np.arange(T), ln)
fk = np.concatenate([(st[t] + np.arange(ln[t])) % 96 for t in range(T)])
ob = np.concatenate(pts).astype(np.float64)
def projk(P, ks):
    out = np.zeros((len(P), 2))
    for k in np.unique(ks):
        s = ks == k; out[s] = project(P[s], k)
    return out
# Start: Punkt auf der Drehachse-Ebene des Startbilds
P = np.zeros((T, 3))
for t in range(T):
    u, v = pts[t][0]; a = np.deg2rad(TH[st[t]])
    Xp = u - 222.0; Y = 662.73 - v
    P[t] = [Xp * np.cos(a), Y, Xp * np.sin(a)]
for it in range(10):
    r = projk(P[ti], fk) - ob
    n = np.linalg.norm(r, axis=1); w = np.where(n < 1.5, 1.0, 1.5 / np.maximum(n, 1e-9))
    J = np.zeros((len(ti), 2, 3))
    for d in range(3):
        dP = P.copy(); dP[:, d] += 0.5
        J[:, :, d] = (projk(dP[ti], fk) - ob - r) / 0.5
    A = np.zeros((T, 3, 3)); b = np.zeros((T, 3))
    np.add.at(A, ti, w[:, None, None] * np.einsum('nij,nik->njk', J, J))
    np.add.at(b, ti, w[:, None] * np.einsum('nij,ni->nj', J, r))
    A += 1e-2 * np.eye(3) * (np.trace(A, axis1=1, axis2=2)[:, None, None] / 3 + 1e-6)
    P = P - np.linalg.solve(A, b[..., None])[..., 0]
    print(it, round(np.median(n), 3), flush=True)
r = projk(P[ti], fk) - ob; n = np.linalg.norm(r, axis=1)
res = np.bincount(ti, n, T) / ln
# Tiefenunsicherheit: kleinster Eigenwert von J^T J (Richtung schlecht bestimmt)
ev = np.linalg.eigvalsh(A)[:, 0]
np.savez('sfm5.npz', P=P, res=res, ev=ev)
print('Rest je Spur: Median', np.median(res), '90%', np.percentile(res, 90), 'Eigenwert Median', np.median(ev))
