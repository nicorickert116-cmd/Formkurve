import numpy as np, scipy.sparse as sp
from collections import defaultdict

def edges_of(faces):
    E = {}
    elist = []
    fe = []
    for fi, f in enumerate(faces):
        row = []
        n = len(f)
        for k in range(n):
            a, b = f[k], f[(k + 1) % n]
            key = (a, b) if a < b else (b, a)
            if key not in E:
                E[key] = len(elist); elist.append([key[0], key[1], fi, -1])
            else:
                elist[E[key]][3] = fi
            row.append(E[key])
        fe.append(row)
    return E, np.array(elist), fe

def catmull_clark(nv, faces, fuvs, uvs):
    """faces: list of vertex index lists (quads/tris), fuvs: same shape with uv indices.
    Returns S (new_nv x nv sparse), new faces (quads), new face-uv indices, new uvs."""
    nf = len(faces)
    E, el, fe = edges_of(faces)
    ne = len(el)
    # face points
    rows, cols, vals = [], [], []
    for fi, f in enumerate(faces):
        for x in f: rows.append(fi); cols.append(x); vals.append(1.0 / len(f))
    Fm = sp.csr_matrix((vals, (rows, cols)), shape=(nf, nv))
    # edge points
    rows, cols, vals = [], [], []
    for ei, (a, b, f0, f1) in enumerate(el):
        if f1 < 0:
            rows += [ei, ei]; cols += [a, b]; vals += [0.5, 0.5]
        else:
            rows += [ei, ei]; cols += [a, b]; vals += [0.25, 0.25]
            for ff in (f0, f1):
                r = Fm.getrow(ff)
                rows += [ei] * r.nnz; cols += list(r.indices); vals += list(r.data * 0.25)
    Em = sp.csr_matrix((vals, (rows, cols)), shape=(ne, nv))
    # vertex points
    vf = defaultdict(list); ve = defaultdict(list)
    for fi, f in enumerate(faces):
        for x in f: vf[x].append(fi)
    for ei, (a, b, f0, f1) in enumerate(el): ve[a].append(ei); ve[b].append(ei)
    rows, cols, vals = [], [], []
    FmT = Fm.tocsr()
    for x in range(nv):
        n = len(vf[x])
        if n == 0: rows.append(x); cols.append(x); vals.append(1.0); continue
        # Q = avg face points, R = avg edge midpoints
        w = defaultdict(float)
        for fi in vf[x]:
            r = FmT.getrow(fi)
            for c, d in zip(r.indices, r.data): w[c] += d / n / n
        for ei in ve[x]:
            a, b = el[ei][0], el[ei][1]
            w[a] += 2 * 0.5 / len(ve[x]) / n; w[b] += 2 * 0.5 / len(ve[x]) / n
        w[x] += (n - 3) / n
        for c, d in w.items(): rows.append(x); cols.append(c); vals.append(d)
    Vm = sp.csr_matrix((vals, (rows, cols)), shape=(nv, nv))
    S = sp.vstack([Vm, Em, Fm]).tocsr()  # order: verts, edges, faces
    # topology + uv
    nuv = []
    uvkey = {}
    def uvid(u):
        k = (round(float(u[0]), 6), round(float(u[1]), 6))
        if k not in uvkey: uvkey[k] = len(nuv); nuv.append(k)
        return uvkey[k]
    nfaces, nfuv = [], []
    for fi, f in enumerate(faces):
        n = len(f)
        fu = uvs[fuvs[fi]]
        fc = nv + ne + fi
        cuv = uvid(fu.mean(0))
        for k in range(n):
            km = (k - 1) % n
            e_prev = fe[fi][km]; e_next = fe[fi][k]
            nfaces.append([f[k], nv + e_next, fc, nv + e_prev])
            nfuv.append([uvid(fu[k]), uvid((fu[k] + fu[(k + 1) % n]) / 2), cuv, uvid((fu[k] + fu[km]) / 2)])
    return S, np.array(nfaces), np.array(nfuv), np.array(nuv)

def vertex_normals(P, faces):
    """faces: (n,4) quads or (n,3) tris array. Area-weighted."""
    N = np.zeros_like(P)
    if faces.shape[1] == 4:
        tris = np.concatenate([faces[:, [0, 1, 2]], faces[:, [0, 2, 3]]])
    else: tris = faces
    a, b, c = P[tris[:, 0]], P[tris[:, 1]], P[tris[:, 2]]
    fn = np.cross(b - a, c - a)
    for k in range(3): np.add.at(N, tris[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)

def adjacency(nv, faces):
    rows, cols = [], []
    for f in faces:
        n = len(f)
        for k in range(n):
            rows += [f[k], f[(k + 1) % n]]; cols += [f[(k + 1) % n], f[k]]
    A = sp.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(nv, nv))
    A.data[:] = 1
    return A

def smooth(values, A, iters=10, lam=0.5, mask=None):
    deg = np.asarray(A.sum(1)).ravel()
    Dinv = sp.diags(1 / np.maximum(deg, 1))
    L = Dinv @ A
    x = values.copy()
    for _ in range(iters):
        nx = L @ x
        if mask is None: x = x + lam * (nx - x)
        else: x = np.where(mask[:, None] if x.ndim > 1 else mask, x + lam * (nx - x), x)
    return x
