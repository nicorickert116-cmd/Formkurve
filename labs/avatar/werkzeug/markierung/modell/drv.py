import numpy as np, subprocess, sys, os
d = np.load('../../arbeit/a2.npz')
ang = d['ang']; have = (ang >= -2) & (ang <= 362); cand = np.where(have)[0]
A0 = np.array([ang[cand[np.argmin(abs(ang[cand] - k * 3.75))]] for k in range(96)])
SILF = 'sil.bin'
XC, YC, PPY = 215.92, 662.73, 360.0
BETA = np.arcsin(77.884 / 409.107)
def run(F, sign=1, angs=None, dxy=None, vs=4, tol=2, beta=BETA, grid=(-170, 170, -40, 760, -170, 170), tag='t', xc=XC):
    angs = A0 if angs is None else angs
    with open(f'p_{tag}.txt', 'w') as f:
        f.write(f'{F} {beta} {xc} {YC} {xc} {PPY} {sign}\n')
        f.write(' '.join(str(g) for g in grid) + f' {vs}\n{tol} {len(angs)}\n')
        dxy_ = np.zeros((len(angs), 2)) if dxy is None else dxy
        f.write(' '.join(f'{a:.4f} {d[0]:.3f} {d[1]:.3f}' for a, d in zip(angs, dxy_)) + '\n')
    r = subprocess.run(['./carve', SILF, f'p_{tag}.txt', f'g_{tag}.bin', f'iou_{tag}.txt'], capture_output=True, text=True)
    io = np.loadtxt(f'iou_{tag}.txt')
    return io, r.stderr.strip()
if __name__ == '__main__':
    for F in [700, 1000, 1400, 2000, 4000, 1e5]:
        for s in (1, -1):
            io, msg = run(F, s)
            print(F, s, round(io[:, 1].mean(), 4), round(io[:, 1].min(), 4), msg, flush=True)
