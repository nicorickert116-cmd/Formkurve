import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl, geom
def fair_head(P, F, hm, tval, t_free=0.42, lam0=30.0):
    """Biharmonic fairing of the head/neck transition. Free: head ring verts with t<t_free (soft pull to egg),
    fixed: body + upper head."""
    nv = len(P)
    A = geom.adjacency(nv, F)
    deg = np.asarray(A.sum(1)).ravel()
    L = sp.eye(nv) - sp.diags(1 / deg) @ A
    L2 = (L @ L).tocsr()
    free = hm & (tval > 0) & (tval < t_free)
    fi = np.where(free)[0]; ci = np.where(~free)[0]
    t = tval[fi] / t_free
    lam = lam0 * np.clip((t - 0.2) / 0.8, 0, 1) ** 2
    M = (L2.T @ L2).tocsr()
    Mff = M[fi][:, fi] + sp.diags(lam)
    Mfc = M[fi][:, ci]
    out = P.copy()
    rhs = -(Mfc @ P[ci]) + lam[:, None] * P[fi]
    sol = spl.spsolve(Mff.tocsc(), rhs)
    out[fi] = sol
    return out
