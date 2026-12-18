import numpy as np
F, XC, BETA, YC, PPY = 2000.0, 222.0, np.deg2rad(9.0), 662.73, 360.0
_S = np.load('sfm6.npz'); TH = _S['th']; DXY = _S['d']
D = F; AL = np.arctan((YC - PPY) / F); PHI = BETA - AL; HC = D * np.tan(BETA)
def cam_center(k):
    a = np.deg2rad(TH[k]); c, s = np.cos(a), np.sin(a)
    return np.array([-D * s, HC, D * c])
def project(P, k):
    a = np.deg2rad(TH[k]); c, s = np.cos(a), np.sin(a)
    X, Y, Z = P[..., 0], P[..., 1], P[..., 2]
    Xr = X * c + Z * s; Zr = -X * s + Z * c
    vx, vy, vz = Xr, Y - HC, Zr - D
    sp, cp = np.sin(PHI), np.cos(PHI)
    depth = -vy * sp - vz * cp
    return np.stack([XC + F * vx / depth + DXY[k, 0], PPY - F * (vy * cp - vz * sp) / depth + DXY[k, 1]], -1)
