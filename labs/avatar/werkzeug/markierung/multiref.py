"""Weitere Vorbilder je Gruppe auf anderen Winkeln (Gemini malt alle Beinmuskeln rot): jedes Winkelbild nimmt die
Textur vom nächstgelegenen Vorbild, so wird nirgends weit über die Seite hinweg getragen."""
import numpy as np, cv2, sys, os, pickle
sys.path.insert(0, '.')
import allgroups as A, mkgroup2 as M2, reg
from rungroup import CFG
N = 96
EXTRA = {'Beine': [12, 24, 72, 84], 'Waden': [12, 84], 'Po & Beinbeuger': [24, 60, 72], 'Schultern': [(48, 23)]}
# Texturbild je Gruppe: Beine/Po/Waden aus den Beinbildern, Schultern aus einem eigenen Bild von hinten
TEXPFX = {'Schultern': 'schultern'}
SPAN = 9   # zwei Bilder mehr als genutzt, für die Überblendung
def kw(e): return e if isinstance(e, tuple) else (e, 7)
def run(name):
    O, R, texe, kc = pickle.load(open(f'res2_{name}.pkl', 'rb'))
    K0 = CFG[name]['K']
    A.RSHAPE.clear()
    if os.path.exists(f'rs_{name}.pkl'): A.RSHAPE.update(pickle.load(open(f'rs_{name}.pkl', 'rb')))
    refs = {K0: ({k: O[k][:2] for k in O}, texe)}
    del O
    WIN = {}
    for e in EXTRA[name]:
        K, win = kw(e); WIN[K] = win
        m = R[K] > 0.5
        pfx = TEXPFX.get(name, 'beine')
        if m.sum() < 200 or not os.path.exists(f'vorbild/{pfx}_k{K}.png'): continue
        raw = cv2.imread(f'stufe2_k{K}.jpg'); gem = cv2.imread(f'vorbild/{pfx}_k{K}.png')
        gw, _ = reg.align(gem, raw)
        red = cv2.GaussianBlur(reg.redness(gw) - reg.redness(raw), (0, 0), 1.0)[:, 423:855] > 0.16
        tex = gw[:, 423:855]
        comps = A.comps(m, 200)
        painted = [c & red for c in comps if (c & red).sum() > 100]
        texK = M2.extend_tex(tex, painted if painted else comps)
        # Stellen, die hier von der Hand verdeckt sind, aber auf Nachbarbildern sichtbar werden: weich auffüllen
        # statt Randfarben in Streifen nach außen zu ziehen
        pu = np.zeros(m.shape, np.uint8)
        for p in (painted if painted else comps): pu |= p.astype(np.uint8)
        hole = cv2.morphologyEx(pu, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))) & (1 - pu)
        hole = cv2.dilate(hole, np.ones((5, 5), np.uint8))
        if hole.any(): texK = cv2.inpaint(texK, hole, 6, cv2.INPAINT_TELEA)
        OUT = A.uv_pass(R, K, comps, span=max(SPAN, win + 2))
        refs[K] = ({k: OUT[k][:2] for k in OUT}, texK)
        print(name, K, 'Fläche', int(m.sum()), 'gemalt', sum(int(p.sum()) for p in painted), flush=True)
    # je Winkelbild: zusätzliches Vorbild nur in seiner Nähe (höchstens 7 Bilder), sonst das Hauptvorbild
    def dist(a, b): return min((a - b) % N, (b - a) % N)
    pick = {}
    for k in range(N):
        cand = [K for K in refs if K != K0 and k in refs[K][0] and dist(k, K) <= WIN.get(K, 7)]
        if cand:
            pick[k] = min(cand, key=lambda K: dist(k, K))
        elif k in refs[K0][0]:
            pick[k] = K0
    # Übergänge: je Wechsel zwischen zwei Vorbildern zwei Bilder auf jeder Seite überblenden (beide Felder behalten)
    sec = {}
    for k in range(N):
        a, b = pick.get((k - 1) % N), pick.get(k)
        if a is None or b is None or a == b: continue
        for kk, other, w in [((k - 2) % N, b, 0.2), ((k - 1) % N, b, 0.4), (k, a, 0.4), ((k + 1) % N, a, 0.2)]:
            if kk in refs[other][0] and pick.get(kk) != other and kk not in sec:
                sec[kk] = (other, w)
    keep = {K: {k for k in range(N) if pick.get(k) == K or (k in sec and sec[k][0] == K)} for K in refs}
    refs = {K: ({k: v for k, v in f.items() if k in keep[K]}, t) for K, (f, t) in refs.items()}
    pickle.dump((refs, pick, sec), open(f'res3_{name}.pkl', 'wb'))
    return refs, pick
if __name__ == '__main__':
    for n in sys.argv[1:]:
        run(n); print(n, 'ok', flush=True)
