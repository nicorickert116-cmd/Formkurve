"""MakeHuman/MPFB2 base mesh helpers (CC0 assets)."""
import gzip, json, os, numpy as np
D = os.environ.get('MPFB_DATA', 'mpfb2/src/mpfb/data')   # Datenordner aus github.com/makehumancommunity/mpfb2 (CC0)

def load_obj():
    v, vt, faces, fuv, fgroup = [], [], [], [], []
    g = None
    for line in open(f'{D}/3dobjs/base.obj'):
        if line.startswith('v '): v.append([float(x) for x in line.split()[1:4]])
        elif line.startswith('vt '): vt.append([float(x) for x in line.split()[1:3]])
        elif line.startswith('g '): g = line.split()[1]
        elif line.startswith('f '):
            parts = line.split()[1:]
            faces.append([int(p.split('/')[0]) - 1 for p in parts])
            fuv.append([int(p.split('/')[1]) - 1 for p in parts])
            fgroup.append(g)
    return np.array(v), np.array(vt), faces, fuv, fgroup

_tcache = {}
def target(rel):
    if rel in _tcache: return _tcache[rel]
    p = f'{D}/targets/{rel}'
    if not p.endswith('.gz'): p += '.target.gz'
    idx, d = [], []
    for line in gzip.open(p, 'rt'):
        if not line.strip() or line.startswith('#'): continue
        s = line.split(); idx.append(int(s[0])); d.append([float(x) for x in s[1:4]])
    r = (np.array(idx, int), np.array(d, float).reshape(-1, 3))
    _tcache[rel] = r
    return r

def apply(base, rel, w):
    if abs(w) < 1e-9: return
    i, d = target(rel); base[i] += w * d

def tri(val, names):
    """MakeHuman 3-level weights: val in [0,1], 0.5 = middle."""
    lo, mid, hi = names
    if val < 0.5: return {lo: (0.5 - val) * 2, mid: 1 - (0.5 - val) * 2}
    return {mid: 1 - (val - 0.5) * 2, hi: (val - 0.5) * 2}

def macro_delta(nv, muscle=0.5, weight=0.5, prop=0.5, height=0.5, race=(1/3, 1/3, 1/3)):
    """Male, young. Returns per-vertex delta (nv x 3)."""
    out = np.zeros((nv, 3))
    mw = tri(muscle, ('minmuscle', 'averagemuscle', 'maxmuscle'))
    ww = tri(weight, ('minweight', 'averageweight', 'maxweight'))
    for rn, rw in zip(('african', 'asian', 'caucasian'), race):
        apply(out, f'macrodetails/{rn}-male-young', rw)
    for m, a in mw.items():
        for w, b in ww.items():
            apply(out, f'macrodetails/universal-male-young-{m}-{w}', a * b)
            if prop > 0.5: apply(out, f'macrodetails/proportions/male-young-{m}-{w}-idealproportions', a * b * (prop - 0.5) * 2)
            if height > 0.5: apply(out, f'macrodetails/height/male-young-{m}-{w}-maxheight', a * b * (height - 0.5) * 2)
            elif height < 0.5: apply(out, f'macrodetails/height/male-young-{m}-{w}-minheight', a * b * (0.5 - height) * 2)
    return out

def vgroups():
    return json.load(open(f'{D}/mesh_metadata/basemesh_vertex_groups.json'))

def rig(name='game_engine'):
    return json.load(open(f'{D}/rigs/standard/rig.{name}.json')), json.load(open(f'{D}/rigs/standard/weights.{name}.json'))['weights']

def joint_pos(verts, spec, groups):
    if spec['strategy'] == 'CUBE':
        g = groups[spec['cube_name']]
        idx = expand(g)
        return verts[idx].mean(0)
    if spec['strategy'] == 'MEAN':
        return verts[spec['vertex_indices']].mean(0)
    if spec['strategy'] == 'VERTEX':
        return verts[spec['vertex_index']]
    raise ValueError(spec)

def expand(g):
    """vertex group json: list of [start, end] ranges or indices."""
    out = []
    for r in g:
        if isinstance(r, list): out.extend(range(r[0], r[1] + 1))
        else: out.append(r)
    return np.array(out, int)
