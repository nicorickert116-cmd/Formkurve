"""Schlüsselmasken (Gemini-Karten + Vorbildflächen) und Vorbildtexturen je Gruppe, alles in Koordinaten des
jeweiligen Winkelbilds von Stufe 2."""
import numpy as np, cv2, sys, os, pickle
sys.path.insert(0, '..')
os.chdir('..')
import allgroups as A, mkgroup as MG, mkgroup2 as M2, reg
from rungroup import CFG, RAW
from rungroup2 import TEXKEYS, texkey, SPLIT
RAW[0] = 'stufe2_k0.jpg'
GROUPS = ['Brust', 'Rücken', 'Schultern', 'Bizeps', 'Trizeps', 'Beine', 'Po & Beinbeuger', 'Waden', 'Rumpf']
EXTRA = {'Beine': [12, 24, 72, 84], 'Waden': [12, 84], 'Po & Beinbeuger': [24, 60, 72], 'Schultern': [48]}
TEXPFX = {'Schultern': 'schultern'}
kall = A.keymasks()
KEYS, REFS = {}, {}
for g in GROUPS:
    keys = {kf: m.copy() for kf, m in kall.get(g, {}).items()}
    refs = []
    if g == 'Brust':
        B = np.load('brust_uv.npz'); vb = cv2.imread('vb/gemini_brust_vorbild.png')
        u0 = np.zeros((720, 432), bool); uv = np.zeros((720, 432, 2), np.float32); sdm = np.full((720, 432), -99, np.float32)
        for s in 'LR':
            sd = B[f'{s}0_sd'].astype(np.float32); u = B[f'{s}0_uv']
            sel = sd > sdm
            uv[sel] = u[sel]; sdm[sel] = sd[sel]; u0 |= sd > 0
        keys[0] = u0
        # Vorbild in Koordinaten von Bild 0, doppelt aufgelöst
        S = 2
        valid = sdm > -10
        uvb = cv2.resize(uv, (432 * S, 720 * S), interpolation=cv2.INTER_LINEAR)
        vb2 = cv2.resize(valid.astype(np.uint8), (432 * S, 720 * S), interpolation=cv2.INTER_NEAREST) > 0
        tex = cv2.remap(vb, uvb[..., 0], uvb[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        paint = cv2.resize(u0.astype(np.uint8), (432 * S, 720 * S), interpolation=cv2.INTER_NEAREST) > 0
        tex = M2.extend_tex(tex, [paint])
        refs.append((0, tex, S, u0))
    else:
        c = CFG[g]; K0 = c['K']
        tex, d, kcomps = MG.key_region('../vorbild/' + c['img'], RAW[K0], GROUPS.index(g), thr=c['thr'], K=K0, skin=c['skin'])
        u = np.zeros((720, 432), bool)
        for cc in kcomps: u |= cc
        keys[K0] = u
        refs.append((K0, M2.extend_tex(tex, kcomps), 1, u))
        for kf in TEXKEYS.get(g, []):
            tk = texkey(g, kf, kall)
            if tk is not None: keys[kf] = tk
        for K in EXTRA.get(g, []):
            pfx = TEXPFX.get(g, 'beine')
            if not os.path.exists(f'vb/{pfx}_k{K}.png') or K not in keys: continue
            m = keys[K]
            raw = cv2.imread(f'stufe2_k{K}.jpg'); gem = cv2.imread(f'vb/{pfx}_k{K}.png')
            gw, _ = reg.align(gem, raw)
            red = cv2.GaussianBlur(reg.redness(gw) - reg.redness(raw), (0, 0), 1.0)[:, 423:855] > 0.16
            texk = gw[:, 423:855]
            comps = A.comps(m, 200)
            painted = [cc & red for cc in comps if (cc & red).sum() > 100]
            texK = M2.extend_tex(texk, painted if painted else comps)
            pu = np.zeros(m.shape, np.uint8)
            for p in (painted if painted else comps): pu |= p.astype(np.uint8)
            hole = cv2.morphologyEx(pu, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))) & (1 - pu)
            hole = cv2.dilate(hole, np.ones((5, 5), np.uint8))
            if hole.any(): texK = cv2.inpaint(texK, hole, 6, cv2.INPAINT_TELEA)
            refs.append((K, texK, 1, pu > 0))
    KEYS[g] = keys; REFS[g] = refs
    print(g, 'Schlüssel', sorted(keys), 'Vorbilder', [(r[0], r[2]) for r in refs], flush=True)
os.makedirs('modell/out', exist_ok=True)
pickle.dump((KEYS, REFS), open('modell/out/keys.pkl', 'wb'))
