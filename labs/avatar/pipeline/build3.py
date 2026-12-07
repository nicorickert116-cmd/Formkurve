"""Stage 3: morph targets on the subdivided mesh, skin, export GLB (uncompressed)."""
import geom, regions, glbw, numpy as np, pickle, time, json, sys
T0 = time.time()
def log(*a): print(f'[{time.time() - T0:6.1f}s]', *a, flush=True)
B1 = pickle.load(open('B1.pkl', 'rb')); B2 = pickle.load(open('B2.pkl', 'rb'))
S, F, FU, vt, P, N, R, J = (B2[k] for k in ('S', 'F', 'FU', 'vt', 'P', 'N', 'R', 'J'))
A = geom.adjacency(len(P), F)
GR = regions.GROUPS
W = np.stack([R[g] for g in GR], 1)
ws = W.sum(1, keepdims=True); W = np.where(ws > 1, W / np.maximum(ws, 1e-9), W)
R = {g: W[:, i] for i, g in enumerate(GR)}
# ---- deltas on subdivided mesh (MH dm units)
D = {k: S @ d for k, d in B1['D'].items()}
detail = pickle.load(open('detail.pkl', 'rb')) if len(sys.argv) > 1 and sys.argv[1] == 'detail' else None
if detail is not None:
    P = P + N * detail['inflate'][:, None]       # compression shorts: fabric thickness + pouch
    N = geom.vertex_normals(P, F)

def dome(w, iters=25):
    d = geom.smooth(w[:, None] ** 2, A, iters=iters, lam=0.7)[:, 0]
    d = d * (w > 0.02)
    return d / max(d.max(), 1e-9)

def split(a, b):  # fraction of a in a+b
    return a / np.maximum(a + b, 1e-6)

bf = split(R['Bizeps'], R['Trizeps']); qf = split(R['Beine'], R['Po & Beinbeuger'])
amp = dict(Brust=0.07, Rücken=0.06, Schultern=0.08, Bizeps=0.1, Trizeps=0.09, Beine=0.1, **{'Po & Beinbeuger': 0.09}, Waden=0.08, Rumpf=0.035)
GM = {}
GM['Brust'] = D['reg_chest'] * 1.0
GM['Rücken'] = D['reg_lats'] * 1.0
GM['Schultern'] = D['reg_delts'] * 1.0
GM['Bizeps'] = D['reg_upperarm'] * bf[:, None]
GM['Trizeps'] = D['reg_upperarm'] * (1 - bf)[:, None]
GM['Beine'] = D['reg_thigh'] * qf[:, None]
GM['Po & Beinbeuger'] = D['reg_thigh'] * (1 - qf)[:, None] + D['reg_glutes'] * 0.8
GM['Waden'] = D['reg_calf'] * 1.0
GM['Rumpf'] = D['reg_abs'] * 1.0
for g in GR:
    GM[g] = GM[g] + N * (amp[g] * dome(R[g]))[:, None]
    if detail is not None and g in detail.get('group_pop', {}):
        GM[g] = GM[g] + N * detail['group_pop'][g][:, None]
log('group morphs')
morphs = [('muscle', D['muscle']), ('untrained', D['untrained']), ('fat', D['fat']), ('lean', D['lean'])]
if detail is not None: morphs.append(('definition', N * detail['disp'][:, None]))
morphs += [(g, GM[g]) for g in GR]
# ---- global transform: dm -> m, feet at 0, height 1.80
y0 = P[:, 1].min(); h = P[:, 1].max() - y0
sc = 1.80 / h
def tp(p): q = p.copy(); q[:, 1] -= y0; return q * sc
Pm = tp(P)
log('height', h * sc, 'scale', sc)
# ---- split vertices by uv
corners = np.stack([F.ravel(), FU.ravel()], 1)
keys, inv = np.unique(corners, axis=0, return_inverse=True)
vid, uid = keys[:, 0], keys[:, 1]
Fo = inv.reshape(F.shape)
tris = np.concatenate([Fo[:, [0, 1, 2]], Fo[:, [0, 2, 3]]]).astype(np.uint16 if len(keys) < 65535 else np.uint32)
log('glTF verts', len(keys))
# normals per morph
Nb = geom.vertex_normals(P, F)
# ---- skin
bones = B1['bones']; parent = B1['rig']
Wsk = S @ B1['W']
top = np.argsort(-Wsk, 1)[:, :4]
tw = np.take_along_axis(Wsk, top, 1); tw = np.clip(tw, 0, None); tw /= tw.sum(1, keepdims=True)
jw = np.round(tw * 255).astype(int)
jw[:, 0] += 255 - jw.sum(1)
g = glbw.GLB()
att = {}
att['POSITION'] = g.acc(Pm[vid].astype(np.float32), 34962, minmax=True)
att['NORMAL'] = g.acc(Nb[vid].astype(np.float32), 34962)
uv = vt[uid].copy(); uv[:, 1] = 1 - uv[:, 1]
att['TEXCOORD_0'] = g.acc(uv.astype(np.float32), 34962)
att['JOINTS_0'] = g.acc(top[vid].astype(np.uint8), 34962)
att['WEIGHTS_0'] = g.acc(jw[vid].astype(np.uint8), 34962, normalized=True)
Wq = np.zeros((len(P), 12)); Wq[:, :len(GR)] = W
if detail is not None and 'shorts' in detail: Wq[:, 9] = detail['shorts']
for k, nm in enumerate(['_GROUPS_A', '_GROUPS_B', '_GROUPS_C']):
    att[nm] = g.acc(np.round(np.clip(Wq[vid, k * 4:k * 4 + 4], 0, 1) * 255).astype(np.uint8), 34962, normalized=True)
targets = []
for name, d in morphs:
    Nm = geom.vertex_normals(P + d, F)
    dp = (d * sc)[vid].astype(np.float32); dn = (Nm - Nb)[vid].astype(np.float32)
    targets.append(dict(POSITION=g.acc(dp, 34962, minmax=True), NORMAL=g.acc(dn, 34962)))
log('morph accessors')
prim = dict(attributes=att, indices=g.acc(tris.ravel(), 34963), targets=targets, mode=4)
g.j['meshes'].append(dict(name='Avatar', primitives=[prim], weights=[0.0] * len(morphs), extras=dict(targetNames=[m[0] for m in morphs])))
# skeleton nodes
jp = {b: tp(B1['jpos'][b][None])[0] for b in bones}
nodes = g.j['nodes']
nodes.append(dict(name='Avatar', mesh=0, skin=0))
bnode = {}
for b in bones:
    bnode[b] = len(nodes)
    par = parent[b]
    t = jp[b] - (jp[par] if par else 0)
    nodes.append(dict(name=b, translation=[float(x) for x in t]))
for b in bones:
    ch = [bnode[c] for c in bones if parent[c] == b]
    if ch: nodes[bnode[b]]['children'] = ch
ibm = np.stack([np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [-jp[b][0], -jp[b][1], -jp[b][2], 1]], np.float32) for b in bones])
g.j['skins'] = [dict(joints=[bnode[b] for b in bones], inverseBindMatrices=g.acc(ibm.reshape(len(bones), 16)), skeleton=bnode['Root'])]
roots = [bnode[b] for b in bones if not parent[b]]
g.j['scenes'][0]['nodes'] = [0] + roots
g.j['extras'] = dict(groups=GR, morphs=[m[0] for m in morphs])
g.write('avatar_raw.glb')
pickle.dump(dict(vid=vid, uid=uid, Fo=Fo, sc=sc, y0=y0), open('B3.pkl', 'wb'))
log('written', len(g.bin) / 1e6, 'MB')
