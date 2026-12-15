"""Eine Muskelgruppe komplett: Gemini-Bereich am Schlüsselbild, Bereiche je Bild, Vorbildkoordinaten, Vorschau."""
import numpy as np, cv2, sys, pickle, json
sys.path.insert(0, '.')
import mkgroup as MG, mkgroup2 as M2, grouprender as GR, spanmap as SM
GI = MG.ST.GROUPS.index
RAW = {0: '../arbeit/markierung/stufe2_k0.jpg', 48: '../arbeit/markierung/stufe2_hinten.jpg'}
CFG = {
    'Bizeps':    dict(img='vb_bizeps.jpg',    K=0,  thr=0.22, mode='span',  grow=5, skin=True,  box=(150, 330, 40, 400)),
    'Rumpf':     dict(img='vb_rumpf.jpg',     K=0,  thr=0.16, mode='carry', skin=True,  box=(170, 330, 100, 330)),
    'Beine':     dict(img='vb_beine.jpg',     K=0,  thr=0.16, mode='span',  grow=5, skin=False, box=(290, 520, 100, 340)),
    'Schultern': dict(img='vb_schultern.jpg', K=0,  thr=0.16, mode='span',  grow=5, skin=True,  box=(110, 260, 60, 380)),
    'Rücken':    dict(img='vb_ruecken.jpg',   K=48, thr=0.16, mode='carry', skin=True,  box=(110, 330, 90, 340)),
    'Trizeps':   dict(img='vb_trizeps.png',   K=48, thr=0.20, mode='span',  grow=5, skin=True,  box=(150, 330, 40, 400)),
    'Po & Beinbeuger': dict(img='vb_po.png',  K=48, thr=0.16, mode='span',  grow=5, skin=False, box=(260, 520, 100, 340)),
    'Waden':     dict(img='vb_waden.png',     K=48, thr=0.16, mode='span',  grow=5, skin=True,  box=(450, 680, 100, 340)),
}
def run(name, rng=44, sheets=True):
    c = CFG[name]; g = GI(name); K = c['K']
    tex, d, comps = MG.key_region('vorbild/' + c['img'], RAW[K], g, thr=c['thr'], K=K, skin=c['skin'])
    texe = M2.extend_tex(tex, comps)
    order = [(K + i) % 96 for i in range(-rng, rng + 1)]
    out = {}
    if c['mode'] == 'carry':
        o = MG.carry_group(g, K, comps, rng=rng, occl=(), skin_only=c['skin'])
        out = o
    else:
        R = M2.regions(g, K, comps, grow=c['grow'], rng=rng, skin=c['skin'])
        for si, cc in enumerate(comps):
            side = 'LR'[si] if len(comps) == 2 else 'L'
            S = {k: SM.spans(R[(side, k)]) for k in order if (side, k) in R}
            S = SM.smooth_seq(S, order)
            sp0 = SM.spans(cc.astype(np.float32))
            for k in order:
                if S.get(k) is None: continue
                out[(side, k)] = (SM.uv_from(S[k], sp0, 720, 432), R[(side, k)])
    if c.get('mirror', False):
        import mirrorfix
        out = mirrorfix.mirror_out(out)
    pickle.dump((out, texe, comps), open(f'res_{name}.pkl', 'wb'))
    if sheets:
        ks = [(K + d) % 96 for d in (0, 4, 8, 12, 16, 20, 24, 28)]
        ks2 = [(K - d) % 96 for d in (4, 8, 12, 16, 20, 24, 28, 32)]
        GR.sheet(out, texe, ks, c['box'], f'rot_{name}.png', Z=1.2)
        GR.sheet(out, texe, ks2, c['box'], f'rot_{name}2.png', Z=1.2)
    return out
if __name__ == '__main__':
    for n in sys.argv[1:]:
        o = run(n)
        print(n, len(o), flush=True)
