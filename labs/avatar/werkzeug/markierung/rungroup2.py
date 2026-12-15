import numpy as np, cv2, sys, pickle
sys.path.insert(0, '.')
import allgroups as A, mkgroup as MG, mkgroup2 as M2, grouprender as GR
from rungroup import CFG, RAW
RAW[0] = '../arbeit/markierung/stufe2_k0.jpg'
GI = MG.ST.GROUPS.index
# Winkel, an denen eine Gruppe bewusst leer bleibt (Textur stammt von der anderen Körperseite)
DROP = {'Rumpf': [36, 48, 60], 'Rücken': [0, 12, 72, 84], 'Po & Beinbeuger': [0, 12, 84], 'Beine': [36, 48, 60]}
# Vorbildfläche in Teilmuskeln zerlegen (Körpermitte x, Gesäßfalte y), damit jede Teilform beim Drehen für sich folgt
SPLIT = {'Po & Beinbeuger': (216, 382)}
# Winkel mit eigenem Gemini-Texturbild (alle Beinmuskeln rot): dort gilt für die Beine die gemalte Fläche (deckt die
# Shorts gleichmäßig ab), zugeordnet über die nächstgelegene Farbe der Karte
TEXKEYS = {'Beine': [12, 24, 72, 84]}
def texkey(name, kf, keys_all):
    import os, reg
    p = f'vorbild/beine_k{kf}.png'
    if not os.path.exists(p) or kf not in keys_all.get(name, {}): return None
    raw = cv2.imread(f'stufe2_k{kf}.jpg'); gem = cv2.imread(p)
    red = cv2.GaussianBlur(reg.redness(gem) - reg.redness(raw), (0, 0), 1.0)[:, 423:855] > 0.16
    labs = [g for g in ('Beine', 'Po & Beinbeuger', 'Waden') if kf in keys_all.get(g, {})]
    from scipy import ndimage as nd
    dist = np.stack([nd.distance_transform_edt(~keys_all[g][kf]) for g in labs])
    near = np.argmin(dist, 0)
    own = keys_all[name][kf]
    m = own | (red & (near == labs.index(name)) & (dist[labs.index(name)] < 25))
    return A.smooth(m)
def run(name, sheets=True):
    c = CFG[name]; g = GI(name); K0 = c['K']
    tex, d, kcomps = MG.key_region('vorbild/' + c['img'], RAW[K0], g, thr=c['thr'], K=K0, skin=c['skin'])
    texe = M2.extend_tex(tex, kcomps)
    if name in SPLIT:
        sx, sy = SPLIT[name]; yy_, xx_ = np.mgrid[0:720, 0:432]
        u0 = np.zeros((720, 432), bool)
        for cc in kcomps: u0 |= cc
        parts = [u0 & (xx_ < sx) & (yy_ < sy), u0 & (xx_ >= sx) & (yy_ < sy), u0 & (xx_ < sx) & (yy_ >= sy), u0 & (xx_ >= sx) & (yy_ >= sy)]
        kcomps = [p for p in parts if p.sum() > 200]
    kall = A.keymasks()
    keys = dict(kall.get(name, {}))
    for kf in TEXKEYS.get(name, []):
        tk = texkey(name, kf, kall)
        if tk is not None: keys[kf] = tk
    u = np.zeros((720, 432), bool)
    for cc in kcomps: u |= cc
    keys[K0] = u
    for kf in DROP.get(name, []):
        if kf != K0: keys[kf] = np.zeros((720, 432), bool)
    R = A.regions(keys, c['skin'])
    pickle.dump(dict(A.RSHAPE), open(f'rs_{name}.pkl', 'wb'))
    OUT = A.uv_pass(R, K0, kcomps)
    out = {('L', k): (OUT[k][0], R[k]) for k in OUT}
    pickle.dump((OUT, R, texe, kcomps), open(f'res2_{name}.pkl', 'wb'))
    if sheets:
        ks = [(K0 + d) % 96 for d in (0, 6, 12, 18, 24, 30, 36, 42)]
        ks2 = [(K0 - d) % 96 for d in (6, 12, 18, 24, 30, 36, 42, 47)]
        GR.sheet(out, texe, ks, c['box'], f'rot2_{name}.png', Z=1.1)
        GR.sheet(out, texe, ks2, c['box'], f'rot2_{name}b.png', Z=1.1)
    return OUT
if __name__ == '__main__':
    for n in sys.argv[1:]:
        run(n); print(n, 'ok', flush=True)
