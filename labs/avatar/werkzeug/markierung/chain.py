"""Abbildung jedes Winkelbilds auf Bild 0 (Stufe 2) über verkettete Flüsse; Sichtbarkeit per Hin-und-Rück-Prüfung."""
import numpy as np, cv2, sys
WK = '../arbeit/'
S2 = np.load(WK + 's2_96.npy', mmap_mode='r')
H, W = 720, 432
def flow(a, b):
    g0 = cv2.cvtColor(np.asarray(a), cv2.COLOR_BGR2GRAY); g1 = cv2.cvtColor(np.asarray(b), cv2.COLOR_BGR2GRAY)
    d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    d.setFinestScale(0); d.setPatchSize(8); d.setPatchStride(3)
    d.setGradientDescentIterations(40); d.setVariationalRefinementIterations(10)
    d.setVariationalRefinementAlpha(15.0)
    return d.calc(g0, g1, None)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
if __name__ == '__main__':
    NK = int(sys.argv[1]) if len(sys.argv) > 1 else 26
    MX = np.full((96, H, W), np.nan, np.float32); MY = np.full((96, H, W), np.nan, np.float32); VIS = np.zeros((96, H, W), bool)
    MX[0], MY[0], VIS[0] = xx, yy, True
    for step in (1, -1):
        for i in range(1, NK + 1):
            k, kp = (step * i) % 96, (step * (i - 1)) % 96
            f = flow(S2[k], S2[kp])           # k -> kp
            b = flow(S2[kp], S2[k])           # kp -> k
            px, py = xx + f[..., 0], yy + f[..., 1]
            bx = cv2.remap(b[..., 0], px, py, cv2.INTER_LINEAR); by = cv2.remap(b[..., 1], px, py, cv2.INTER_LINEAR)
            ok = np.hypot(f[..., 0] + bx, f[..., 1] + by) < 1.0
            MX[k] = cv2.remap(MX[kp], px, py, cv2.INTER_LINEAR, borderValue=np.nan)
            MY[k] = cv2.remap(MY[kp], px, py, cv2.INTER_LINEAR, borderValue=np.nan)
            vprev = cv2.remap(VIS[kp].astype(np.float32), px, py, cv2.INTER_LINEAR) > 0.5
            VIS[k] = ok & vprev
            print(k, 'vis %.3f' % VIS[k].mean(), flush=True)
    np.save('chain_mx.npy', MX); np.save('chain_my.npy', MY); np.save('chain_vis.npy', VIS)
