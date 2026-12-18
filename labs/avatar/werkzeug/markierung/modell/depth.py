"""Tiefenkarte je Winkelbild aus den 3D-Punkten der Spuren (vorderste Schicht, weich gemittelt)."""
import sys; sys.path.insert(0, '.')
import numpy as np, cv2, pickle
from cam import cam_center
st, ln, pts = pickle.load(open('tracks2.pkl', 'rb'))
S = np.load('sfm6.npz'); P = S['P']; res = S['res']
SIL = np.fromfile('sil.bin', np.uint8).reshape(96, 720, 432)
T = len(st)
good = res < 2.5
ti = np.repeat(np.arange(T), ln); fk = np.concatenate([(st[t] + np.arange(ln[t])) % 96 for t in range(T)]); ob = np.concatenate(pts)
keep = good[ti]
ti, fk, ob = ti[keep], fk[keep], ob[keep]
DM = np.zeros((96, 720, 432), np.float32)
for k in range(96):
    s = fk == k; o = ob[s]; Pk = P[ti[s]]
    dep = np.linalg.norm(Pk - cam_center(k)[None], axis=1).astype(np.float32)
    ui = np.clip(np.round(o[:, 0] - 0.5).astype(int), 0, 431); vi = np.clip(np.round(o[:, 1] - 0.5).astype(int), 0, 719)
    sp = np.full((720, 432), 1e9, np.float32)
    np.minimum.at(sp, (vi, ui), dep)
    dmin = cv2.erode(sp, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
    front = dep < dmin[vi, ui] + 10
    num = np.zeros((720, 432), np.float32); den = np.zeros((720, 432), np.float32)
    np.add.at(num, (vi[front], ui[front]), dep[front]); np.add.at(den, (vi[front], ui[front]), 1)
    num = cv2.GaussianBlur(num, (0, 0), 3.0); den = cv2.GaussianBlur(den, (0, 0), 3.0)
    D = np.where(den > 0.02, num / np.maximum(den, 1e-6), 0)
    D[SIL[k] == 0] = 0
    DM[k] = D
    if k % 24 == 0: print(k, 'Beobachtungen', s.sum(), 'Abdeckung', round(((D > 0) & (SIL[k] > 0)).sum() / (SIL[k] > 0).sum(), 3), flush=True)
DM.tofile('depth.bin')
