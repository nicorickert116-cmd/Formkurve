"""Replace MakeHuman head by a smooth faceless mannequin head (spherical-harmonics fit of the original head)."""
import numpy as np
from collections import defaultdict
from scipy.special import sph_harm_y

def sh_basis(dirs, L):
    th = np.arccos(np.clip(dirs[:, 1], -1, 1))      # polar from +Y
    ph = np.arctan2(dirs[:, 2], dirs[:, 0])
    cols = []
    for l in range(L + 1):
        for m in range(-l, l + 1):
            Y = sph_harm_y(l, abs(m), th, ph)
            cols.append(np.sqrt(2) * (Y.imag if m < 0 else Y.real) if m != 0 else Y.real)
    return np.stack(cols, 1)

def loops_of(edges):
    adj = defaultdict(list)
    for a, b in edges: adj[a].append(b); adj[b].append(a)
    seen = set(); out = []
    for s0 in adj:
        if s0 in seen: continue
        loop = [s0]; seen.add(s0); cur = s0
        while True:
            nx = [x for x in adj[cur] if x not in seen]
            if not nx: break
            cur = nx[0]; seen.add(cur); loop.append(cur)
        out.append(loop)
    return out

def ordered_loop(edges):
    ls = loops_of(edges)
    ls.sort(key=len)
    print('loops', [len(l) for l in ls])
    return ls[-1]

def sd_ellipsoid(p, c, r):
    q = (p - c) / r
    k0 = np.linalg.norm(q, axis=-1); k1 = np.linalg.norm(q / r, axis=-1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)

def sd_capsule(p, a, b, r):
    pa = p - a; ba = b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(pa - h[:, None] * ba, axis=-1) - r

def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)

HEAD = dict(cr_c=np.array([0, 10.35, 0.55]), cr_r=np.array([0.78, 0.96, 1.08]),
            jaw_c=np.array([0, 9.62, 0.88]), jaw_r=np.array([0.63, 0.80, 0.74]), k1=0.5,
            nk_a=np.array([0, 8.2, 0.22]), nk_b=np.array([0, 9.9, 0.5]), nk_r=0.58, k2=0.6)

def head_sdf(p):
    H = HEAD
    d = smin(sd_ellipsoid(p, H['cr_c'], H['cr_r']), sd_ellipsoid(p, H['jaw_c'], H['jaw_r']), H['k1'])
    if 'nk_m' in H:
        q = p - H['nk_m']
        a = q @ H['nk_ax']                       # along neck axis
        x = q @ H['nk_e1'] - H['nk_off'][0]; z = q @ H['nk_e2'] - H['nk_off'][1]
        en = np.sqrt((x / H['nk_rx']) ** 2 + (z / H['nk_rz']) ** 2)
        dn = (en - 1) * min(H['nk_rx'], H['nk_rz'])
        dn = np.maximum(dn, a - H['nk_top'])     # cap the neck tube
        return smin(d, dn, H['k2'])
    return smin(d, sd_capsule(p, H['nk_a'], H['nk_b'], H['nk_r']), H['k2'])

def radial_sdf(c, dirs):
    # march outward until outside, then bisect
    lo = np.zeros(len(dirs)); hi = np.full(len(dirs), 0.05)
    for _ in range(200):
        out = head_sdf(c + dirs * hi[:, None]) > 0
        if out.all(): break
        hi = np.where(out, hi, hi + 0.03); lo = np.where(out, lo, hi - 0.03)
    for _ in range(40):
        m = (lo + hi) / 2
        out = head_sdf(c + dirs * m[:, None]) > 0
        hi = np.where(out, m, hi); lo = np.where(out, lo, m)
    return (lo + hi) / 2

EGG = dict(c_off=np.array([0, 0.43, 0.05]), ry_u=1.12, ry_d=1.2, rx_u=0.84, rx_d=0.68, rz_f=1.04, rz_b=1.12, rz_bd=0.86, tilt=0.12, kmax=0.1)

def radial_egg(dirs, frame):
    E = EGG
    up, e1, e2 = frame
    dx, dy, dz = dirs @ e1, dirs @ up, dirs @ e2
    s = np.clip((0.15 - dy) / 0.95, 0, 1); s = s * s * (3 - 2 * s)
    rx = E['rx_u'] + (E['rx_d'] - E['rx_u']) * s
    ry = np.where(dy > 0, E['ry_u'], E['ry_d'])
    rz = np.where(dz > 0, E['rz_f'], E['rz_b'] + (E['rz_bd'] - E['rz_b']) * s)   # Hinterkopf voll, Nacken schlanker
    # face slightly flatter in front at eye level, rounder chin
    return 1 / np.sqrt((dx / rx) ** 2 + (dy / ry) ** 2 + (dz / rz) ** 2)

def radial_neck(c, dirs, H):
    # ray from c vs elliptic tube (axis H['nk_ax']), capped at axial level a_top relative to c
    m, ax, e1, e2 = H['nk_m'], H['nk_ax'], H['nk_e1'], H['nk_e2']
    ox, oz = H['nk_off']; rx, rz = H['nk_rx'], H['nk_rz']
    q0 = c - m
    x0, z0 = q0 @ e1 - ox, q0 @ e2 - oz
    dx, dz = dirs @ e1, dirs @ e2
    A = (dx / rx) ** 2 + (dz / rz) ** 2
    B = 2 * (x0 * dx / rx ** 2 + z0 * dz / rz ** 2)
    C = (x0 / rx) ** 2 + (z0 / rz) ** 2 - 1
    disc = np.maximum(B * B - 4 * A * C, 0)
    R = (-B + np.sqrt(disc)) / np.maximum(2 * A, 1e-9)
    # the tube fades out (shrinks) above the jaw so it only shapes the neck
    a_exit = R * (dirs @ ax) + (c - m) @ ax * 0  # axial coord relative to c
    a0, a1 = H['nk_fade']
    w = np.clip((a_exit - a0) / (a1 - a0), 0, 1); w = w * w * (3 - 2 * w)
    return R * w

def build(P, F, FU, vt, jneck, jhead, center, cut_frac=0.3, L=6, rings=24, uv_c=(0.815, 0.48), uv_r=0.165):
    """P: positions (nv,3) of body verts, F: (nf,4) quads, FU: uv idx, vt: uvs.
    Returns new P, faces (list), fuv (list), vt, head_vertex_mask, info"""
    axis = (jhead - jneck); axis /= np.linalg.norm(axis)
    p0 = jneck + cut_frac * (jhead - jneck)
    h = (P - p0) @ axis
    above = h > 0
    rem = above[F].any(1)
    # keep only the largest connected removed region (the head); restore small islands
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    ri = np.where(rem)[0]
    vmap = defaultdict(list)
    for k, fi in enumerate(ri):
        for x in F[fi]: vmap[x].append(k)
    rows, cols = [], []
    for lst in vmap.values():
        for a in lst[1:]: rows.append(lst[0]); cols.append(a)
    M = sp.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(ri), len(ri)))
    nc, lab = connected_components(M, directed=False)
    big = np.bincount(lab).argmax()
    rem[:] = False; rem[ri[lab == big]] = True
    keep = ~rem
    ki = np.where(keep)[0]
    vmap = defaultdict(list)
    for k, fi in enumerate(ki):
        for x in F[fi]: vmap[x].append(k)
    rows, cols = [], []
    for lst in vmap.values():
        for a in lst[1:]: rows.append(lst[0]); cols.append(a)
    M = sp.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(ki), len(ki)))
    nc, lab = connected_components(M, directed=False)
    big = np.bincount(lab).argmax()
    print('kept islands', nc, np.bincount(lab))
    keep[:] = False; keep[ki[lab == big]] = True
    rem = ~keep
    above = np.zeros(len(P), bool); above[np.unique(F[rem])] = True
    # head region verts (for fit): all verts above plane
    hv = np.where(above)[0]
    Fk = F[keep]; FUk = FU[keep]
    # boundary of kept faces
    cnt = defaultdict(int)
    for q in Fk:
        for a, b in zip(q, np.roll(q, -1)): cnt[(min(a, b), max(a, b))] += 1
    bnd = [e for e, c in cnt.items() if c == 1]
    loop = ordered_loop(bnd)
    assert len(loop) == len(bnd), (len(loop), len(bnd))
    # orientation: loop should go counter-clockwise seen from above (so faces point outward) - fix later via normal check
    c = jhead + EGG['c_off']
    coef = None
    # fit an elliptic neck tube to the cut ring so the new head flows into the real neck
    bl0 = P[loop]; m = bl0.mean(0)
    e1 = np.array([1.0, 0, 0]); e1 -= (e1 @ axis) * axis; e1 /= np.linalg.norm(e1); e2 = np.cross(e1, axis)
    if e2[2] < 0: e2 = -e2
    xs, zs = (bl0 - m) @ e1, (bl0 - m) @ e2
    HEAD.update(nk_m=m, nk_ax=axis, nk_e1=e1, nk_e2=e2, nk_off=((xs.max() + xs.min()) / 2, (zs.max() + zs.min()) / 2),
                nk_rx=(xs.max() - xs.min()) / 2, nk_rz=(zs.max() - zs.min()) / 2, nk_top=1.0)
    print('neck ellipse', HEAD['nk_rx'], HEAD['nk_rz'], HEAD['nk_off'])
    tilt_up = np.array([0, 1.0, 0]) * (1 - EGG['tilt']) + axis * EGG['tilt']; tilt_up /= np.linalg.norm(tilt_up)
    fe1 = np.array([1.0, 0, 0]); fe2 = np.cross(fe1, tilt_up); fe2 /= np.linalg.norm(fe2)
    if fe2[2] < 0: fe2 = -fe2
    HEAD['nk_fade'] = (-0.62, -1.1)
    k = EGG['kmax']
    def rf(dirs):
        r1 = radial_egg(dirs, (tilt_up, fe1, fe2)); r2 = radial_neck(c, dirs, HEAD)
        mx = np.maximum(r1, r2)
        return mx + k * np.log(np.exp((r1 - mx) / k) + np.exp((r2 - mx) / k))
    # new vertices
    N = len(loop)
    bl = P[loop]
    db = bl - c; rb = np.linalg.norm(db, axis=1); ub = db / rb[:, None]
    up = axis.copy()
    newP = [P]
    idx_rings = [np.array(loop)]
    nv = len(P)
    ts = np.linspace(0, 1, rings + 1)[1:-1]
    ts = np.concatenate([[0.0], ts[:-1]]) if False else ts
    # angular distance to top for each boundary dir
    ang = np.arccos(np.clip(ub @ up, -1, 1))
    ang_raw = ang.copy()
    # smooth the starting angles along the loop so rings don't cross the zig-zag cut
    for _ in range(6):
        ang = (np.roll(ang, 1) + 2 * ang + np.roll(ang, -1)) / 4
    ang = np.minimum(ang, ang_raw) - 0.01
    rb_s = rb.copy()
    for _ in range(6):
        rb_s = (np.roll(rb_s, 1) + 2 * rb_s + np.roll(rb_s, -1)) / 4
    ring_dirs = []
    R1 = np.array([1.0, 0, 0]); R1 -= (R1 @ up) * up; R1 /= np.linalg.norm(R1); R2 = np.cross(up, R1)
    pb = ub - (ub @ up)[:, None] * up
    azb = np.unwrap(np.arctan2(pb @ R2, pb @ R1))
    sgn = np.sign(azb[-1] - azb[0]) or 1.0
    # best uniform offset
    az0 = np.angle(np.mean(np.exp(1j * (azb - sgn * 2 * np.pi * np.arange(N) / N))))
    for t in ts:
        a = ang * (1 - t)                                   # remaining angle to top
        # slerp from ub toward up
        perp_b = ub - (ub @ up)[:, None] * up; perp_b /= np.linalg.norm(perp_b, axis=1, keepdims=True)
        ub_az = np.arctan2(perp_b @ R2, perp_b @ R1)
        uni = az0 + sgn * 2 * np.pi * np.arange(N) / N
        dlt = np.angle(np.exp(1j * (uni - ub_az)))
        wa = np.clip(t / 0.25, 0, 1)
        azk = ub_az + wa * dlt
        perp = np.cos(azk)[:, None] * R1 + np.sin(azk)[:, None] * R2
        dirs = np.cos(a)[:, None] * up + np.sin(a)[:, None] * perp
        rr = rf(dirs)
        bw = np.clip(t / 0.04, 0, 1); bw = bw * bw * (3 - 2 * bw)
        rr = (1 - bw) * rb_s + bw * rr
        pts = c + dirs * rr[:, None]
        newP.append(pts); idx_rings.append(np.arange(nv, nv + N)); nv += N
        ring_dirs.append(dirs)
    top = c + up * rf(up[None])[0]
    newP.append(top[None]); top_i = nv; nv += 1
    tval = np.concatenate([np.zeros(len(P))] + [np.full(N, t) for t in ts] + [[1.0]])
    P2 = np.concatenate(newP)
    # faces
    faces = [list(q) for q in Fk]
    fuv = [list(q) for q in FUk]
    vt2 = list(map(tuple, vt))
    # head uvs: azimuthal equidistant around top
    def uv_for(dirs_angle_frac, az):
        rr = uv_r * dirs_angle_frac
        return np.stack([uv_c[0] + rr * np.cos(az), uv_c[1] + rr * np.sin(az)], 1)
    perp0 = ub - (ub @ up)[:, None] * up
    ref1 = np.array([1.0, 0, 0]); ref1 -= (ref1 @ up) * up; ref1 /= np.linalg.norm(ref1); ref2 = np.cross(up, ref1)
    az = np.arctan2(perp0 @ ref2, perp0 @ ref1)
    amax = ang.max()
    uvr = []
    allt = np.concatenate([[0], ts])
    for k, t in enumerate(allt):
        frac = ang * (1 - t) / amax
        uvs = uv_for(frac, az)
        base = len(vt2)
        vt2 += list(map(tuple, uvs)); uvr.append(np.arange(base, base + N))
    top_uv = len(vt2); vt2.append(uv_c)
    for k in range(len(idx_rings) - 1):
        A, Bn = idx_rings[k], idx_rings[k + 1]; UA, UB = uvr[k], uvr[k + 1]
        for i in range(N):
            j = (i + 1) % N
            faces.append([A[i], A[j], Bn[j], Bn[i]]); fuv.append([UA[i], UA[j], UB[j], UB[i]])
    A = idx_rings[-1]; UA = uvr[-1]
    for i in range(N):
        j = (i + 1) % N
        faces.append([A[i], A[j], top_i]); fuv.append([UA[i], UA[j], top_uv])
    # orientation check: new faces normal should point away from center
    nf0 = len(Fk)
    q = faces[nf0 + N * 3]
    pa, pb, pc = P2[q[0]], P2[q[1]], P2[q[2]]
    if np.cross(pb - pa, pc - pa) @ (pa - c) < 0:
        for k in range(nf0, len(faces)):
            faces[k] = faces[k][::-1]; fuv[k] = fuv[k][::-1]
    # body face orientation check (sanity)
    head_mask = np.zeros(len(P2), bool); head_mask[len(P):] = True; head_mask[loop] = True
    # drop unused verts (removed head verts)
    used = np.zeros(len(P2), bool)
    for f in faces: used[f] = True
    remap = -np.ones(len(P2), int); remap[used] = np.arange(used.sum())
    faces = [list(remap[f]) for f in faces]
    info = dict(tval=tval[used], loop=remap[loop], old_index=np.where(used)[0], n_old=len(P), top=remap[top_i], coef=coef, center=c, axis=axis, L=L)
    return P2[used], faces, fuv, np.array(vt2), head_mask[used], info
