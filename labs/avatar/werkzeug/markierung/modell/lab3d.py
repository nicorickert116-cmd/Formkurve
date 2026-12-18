"""Muskelgruppen einmal auf das 3D-Modell übertragen (Gemini-Karten aller Schlüsselwinkel, gewichtet nach
Frontalität) und für jedes Winkelbild aus dem Modell ablesen."""
import numpy as np, cv2, pickle, sys, os
from scipy.spatial import cKDTree
sys.path.insert(0, '.')
from cam import cam_center
import rcload
RCD = os.environ.get('RCD', 'rc4')
rc = lambda k: rcload.rc(k, RCD)
from normals import smooth_normals
KEYS, REFS = pickle.load(open('out/keys.pkl', 'rb'))
GROUPS = list(KEYS)
KF = [0, 12, 24, 36, 48, 60, 72, 84]
from scipy import ndimage as nd
EL = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r))
def prep(m):
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, EL(7))
    m = nd.binary_fill_holes(m).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, EL(5))
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5)
pos, wt, mem, kfi = [], [], [], []
for kf in KF:
    X, N = rc(kf)
    m = np.isfinite(X[..., 0])
    C = cam_center(kf)
    v = C[None] - X[m]; v /= np.linalg.norm(v, axis=1, keepdims=True)
    nn = smooth_normals(X[m]) if RCD == 'rc4' else N[m]
    w = np.clip((nn * v).sum(1), 0, 1) ** 4
    M = np.stack([prep(KEYS[g][kf])[m] if kf in KEYS[g] else np.zeros(m.sum(), np.float32) for g in GROUPS], 1)
    pos.append(X[m]); wt.append(w); mem.append(M); kfi.append(np.full(m.sum(), kf))
pos = np.concatenate(pos); wt = np.concatenate(wt).astype(np.float32); mem = np.concatenate(mem).astype(np.float32); kfi = np.concatenate(kfi)
# Vorbildwinkel einer Gruppe zählen doppelt (dort ist die Form genau die des Vorbilds)
boost = np.ones((len(pos), len(GROUPS)), np.float32)
for gi, g in enumerate(GROUPS):
    for r in REFS[g]: boost[kfi == r[0], gi] = float(os.environ.get("BOOST", "8"))
tree = cKDTree(pos)
print('Stichproben', len(pos), flush=True)
SIG = 4.0
def query(Q):
    d, i = tree.query(Q, k=40, distance_upper_bound=11.0, workers=2)
    ok = np.isfinite(d)
    i = np.where(ok, i, 0)
    ws = np.where(ok, wt[i] * np.exp(-d ** 2 / (2 * SIG ** 2)), 0)[..., None] * boost[i]      # n x 24 x G
    num = (ws * mem[i]).sum(1); den = ws.sum(1)
    out = np.where(den > 1e-4, num / np.maximum(den, 1e-9), 0)
    return out, den.max(1) if den.ndim > 1 else den
if __name__ == '__main__':
    ks = range(96) if len(sys.argv) < 2 else [int(a) for a in sys.argv[1:]]
    for k in ks:
        X, N = rc(k); m = np.isfinite(X[..., 0])
        mm, den = query(X[m])
        out = np.zeros((len(GROUPS), 720, 432), np.float16)
        out[:, m] = mm.T
        np.save(f"{os.environ.get('MOUT', 'out')}/memb_{k}.npy", out)
        if k % 12 == 0: print(k, 'ohne Stichprobe', int((den < 1e-4).sum()), flush=True)
