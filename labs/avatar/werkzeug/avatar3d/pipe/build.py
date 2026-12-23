"""Formkurve avatar lab: build glTF from MakeHuman/MPFB2 CC0 assets."""
import mhlib, geom, head, fair, glbw, numpy as np, pickle, time, json, sys, os
T0 = time.time()
def log(*a): print(f'[{time.time() - T0:6.1f}s]', *a, flush=True)

BASE = dict(muscle=0.92, weight=0.18, prop=1.0, height=0.5)
REG = {  # regional MakeHuman targets used for the base physique (value) and per-group growth
    'chest': (['torso/torso-muscle-pectoral-incr'], 0.7),
    'lats': (['torso/torso-muscle-dorsi-incr'], 0.65),
    'vshape': (['torso/torso-vshape-incr'], 0.45),
    'delts': (['arms/l-upperarm-shoulder-muscle-incr', 'arms/r-upperarm-shoulder-muscle-incr'], 0.85),
    'upperarm': (['arms/l-upperarm-muscle-incr', 'arms/r-upperarm-muscle-incr'], 0.8),
    'forearm': (['arms/l-lowerarm-muscle-incr', 'arms/r-lowerarm-muscle-incr'], 0.6),
    'thigh': (['legs/l-upperleg-muscle-incr', 'legs/r-upperleg-muscle-incr'], 0.9),
    'calf': (['legs/l-lowerleg-muscle-incr', 'legs/r-lowerleg-muscle-incr'], 0.6),
    'glutes': (['buttocks/buttocks-volume-incr'], 0.35),
    'abs': (['stomach/stomach-tone-incr'], 1.0),
}
NB = 13380

def reg_delta(nv, keys, scale=1.0):
    d = np.zeros((nv, 3))
    for k in keys:
        for t in REG[k][0]: mhlib.apply(d, t, scale)
    return d

def build_shape():
    v, vt, faces, fuv, fg = mhlib.load_obj()
    G = mhlib.vgroups()
    nv = len(v)
    md = lambda **kw: mhlib.macro_delta(nv, **{**BASE, **kw})
    base_macro = md()
    P0 = v + base_macro
    for k, (ts, val) in REG.items():
        for t in ts: mhlib.apply(P0, t, val)
    deltas = {
        'muscle': md(muscle=1.0) - base_macro + sum(reg_delta(nv, [k], 0.5) for k in REG if k not in ('vshape', 'abs')),
        'untrained': md(muscle=0.5) - base_macro - sum(reg_delta(nv, [k], REG[k][1]) for k in REG),
        'fat': md(weight=0.75) - base_macro,
        'lean': md(weight=0.0) - base_macro,
    }
    # raw regional deltas (masked into groups later)
    for k in REG: deltas['reg_' + k] = reg_delta(nv, [k])
    return v, vt, faces, fuv, fg, G, P0, deltas

if __name__ == '__main__':
    v, vt, faces, fuv, fg, G, P0, deltas = build_shape()
    log('shape')
    body_f = [i for i, g in enumerate(fg) if g == 'body']
    F = np.array([faces[i] for i in body_f]); FU = np.array([fuv[i] for i in body_f])
    J = lambda n, P=P0: mhlib.joint_pos(P, {'strategy': 'CUBE', 'cube_name': n}, G)
    # kräftigerer Hals (athletischer Nacken): radial um die Halsachse aufweiten
    jn, jh = J('joint-neck'), J('joint-head')
    nax = (jh - jn) / np.linalg.norm(jh - jn)
    q = P0[:NB] - jn; hh = q @ nax; rad = q - np.outer(hh, nax); rr = np.linalg.norm(rad, axis=1)
    def _ss(x, a, b):
        t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
    wneck = _ss(hh, -0.5, -0.05) * (1 - _ss(rr, 0.78, 0.95))
    P0[:NB] += rad * (0.13 * wneck)[:, None]
    P2, F2, FU2, vt2, hm, info = head.build(P0[:NB], F, FU, vt, jn, jh, None)
    P2 = fair.fair_head(P2, F2, hm, info['tval'])
    old = info['old_index']                  # index into pre-cut vertex array (< NB for body, >= NB for new head verts)
    n_old = info['n_old']
    isnew = old >= n_old
    tval = info['tval']
    log('head', len(P2), 'verts')
    # map deltas onto new vertex set: body verts copy; head verts follow neck ring (rigid mean + local falloff)
    loop_old = old[info['loop']]
    # column of each new head vertex: ring layout = N per ring in order
    Nring = len(info['loop'])
    newidx = np.where(isnew)[0]
    col = (old[newidx] - n_old) % Nring
    col[old[newidx] - n_old == (old[newidx] - n_old).max()] = 0  # top vertex
    def map_delta(d):
        out = np.zeros((len(P2), 3))
        body = ~isnew
        out[body] = d[old[body]]
        ring = d[loop_old]
        mean = ring.mean(0)
        fall = (1 - np.clip(tval[newidx] / 0.5, 0, 1)) ** 2
        out[newidx] = mean + (ring[col] - mean) * fall[:, None]
        return out
    D2 = {k: map_delta(d) for k, d in deltas.items()}
    # skin weights (game_engine rig)
    rig, W = mhlib.rig('game_engine')
    bones = list(rig.keys())
    bi = {b: i for i, b in enumerate(bones)}
    Wfull = np.zeros((len(v), len(bones)), np.float32)
    for b, lst in W.items():
        for i, w in lst: Wfull[i, bi[b]] += w
    W2 = np.zeros((len(P2), len(bones)), np.float32)
    W2[~isnew] = Wfull[old[~isnew]]
    s = np.clip(tval[newidx] / 0.35, 0, 1); s = s * s * (3 - 2 * s)
    W2[newidx] = Wfull[loop_old][col] * (1 - s)[:, None]
    W2[newidx, bi['head']] += s
    # joints (rest pose, MH space)
    jpos = {}
    for b in bones:
        jpos[b] = mhlib.joint_pos(P0, rig[b]['head'], G)
    tails = {b: mhlib.joint_pos(P0, rig[b]['tail'], G) for b in bones}
    pickle.dump(dict(P=P2, F=F2, FU=FU2, vt=vt2, hm=hm, tval=tval, D=D2, W=W2, bones=bones, rig={b: rig[b]['parent'] for b in bones},
                     jpos=jpos, tails=tails, isnew=isnew), open('B1.pkl', 'wb'))
    log('saved B1')
