import numpy as np, cv2
from drv import *
def load(tag, grid=(-170, 170, -40, 760, -170, 170), vs=4):
    nx, ny, nz = int((grid[1]-grid[0])/vs), int((grid[3]-grid[2])/vs), int((grid[5]-grid[4])/vs)
    g = np.fromfile(f'g_{tag}.bin', np.uint8).reshape(ny, nz, nx)
    return g, nx, ny, nz
def cam(F, beta=BETA, yc=YC, ppy=PPY):
    D = F; al = np.arctan((yc - ppy) / F); phi = beta - al; hc = D * np.tan(beta); return D, phi, hc
def proj(P, th, F, sign=1, beta=BETA, xc=XC):
    D, phi, hc = cam(F, beta)
    a = np.deg2rad(th) * sign; c, s = np.cos(a), np.sin(a)
    X, Y, Z = P[..., 0], P[..., 1], P[..., 2]
    Xr = X * c + Z * s; Zr = -X * s + Z * c
    vx, vy, vz = Xr, Y - hc, Zr - D
    sp, cp = np.sin(phi), np.cos(phi)
    depth = -vy * sp - vz * cp
    return np.stack([xc + F * vx / depth, PPY - F * (vy * cp - vz * sp) / depth, depth], -1)
SIL = np.fromfile('sil.bin', np.uint8).reshape(96, 720, 432)
def overlay(tag, F, sign, ks, angs=None, grid=(-170, 170, -40, 760, -170, 170), vs=4, out='ov.png'):
    angs = A0 if angs is None else angs
    g, nx, ny, nz = load(tag, grid, vs)
    iy, iz, ix = np.nonzero(g)
    P = np.stack([grid[0] + (ix + .5) * vs, grid[2] + (iy + .5) * vs, grid[4] + (iz + .5) * vs], -1)
    tiles = []
    for k in ks:
        uv = proj(P, angs[k], F, sign)
        r = np.zeros((720, 432), np.uint8)
        u = np.clip(uv[:, 0].astype(int), 0, 431); v = np.clip(uv[:, 1].astype(int), 0, 719)
        r[v, u] = 1; r = cv2.dilate(r, np.ones((3, 3), np.uint8))
        im = np.zeros((720, 432, 3), np.uint8)
        im[..., 1] = SIL[k] * 255; im[..., 2] = r * 255
        cv2.putText(im, str(k), (10, 30), 0, 1, (255, 255, 255), 2)
        tiles.append(im)
    cv2.imwrite(out, cv2.resize(np.hstack(tiles), None, fx=0.5, fy=0.5))
if __name__ == '__main__':
    io, msg = run(2000, 1, tag='a'); print(msg)
    print(np.round(io[:, 1], 3))
    overlay('a', 2000, 1, [0, 6, 12, 18, 24, 36, 48, 60, 72, 84])
