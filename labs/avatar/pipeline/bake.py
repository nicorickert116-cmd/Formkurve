"""Bake skin textures (normal / albedo / ORM) + per-vertex detail for the avatar.
Writes detail.pkl (used by build3.py detail) and tex/*.png (lossless, encoded later)."""
import numpy as np, pickle, time, sys, os
from PIL import Image
from scipy import ndimage
import detail, geom
from regions import ss, band, angdist
T0 = time.time()
def log(*a): print(f'[{time.time() - T0:6.1f}s]', *a, flush=True)
RES = int(sys.argv[1]) if len(sys.argv) > 1 else 2048
os.makedirs('tex', exist_ok=True)
B1 = pickle.load(open('B1.pkl', 'rb')); B2 = pickle.load(open('B2.pkl', 'rb'))
S, F, FU, vt, P, N, J = (B2[k] for k in ('S', 'F', 'FU', 'vt', 'P', 'N', 'J'))
C = detail.Ctx(J)
nv = len(P)
head_v = np.clip(S @ B1['hm'].astype(float), 0, 1)
arm_bones = [i for i, b in enumerate(B1['bones']) if any(k in b for k in ('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb'))]
armw_v = np.clip(S @ B1['W'][:, arm_bones].sum(1), 0, 1)
# ---------------- per-vertex ----------------
Hv, parts = detail.height(P, N, C, armw_v)
sm_v = parts['shorts']
infl_v = detail.inflate(P, N, C, sm_v)
A = geom.adjacency(nv, F)
Hg = geom.smooth((parts['muscle'] * (1 - 0.85 * sm_v))[:, None], A, iters=3, lam=0.5)[:, 0]
log('vertex fields', Hg.min(), Hg.max(), infl_v.max())
Pi = P + N * infl_v[:, None]                  # geometry as exported (base)
Ni = geom.vertex_normals(Pi, F)
# ---------------- ambient occlusion (embree) ----------------
import trimesh
tris = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
fy = Pi[:, 1].min() - 0.005
floor_v = np.array([[-30, fy, -30], [30, fy, -30], [30, fy, 30], [-30, fy, 30]])
tm = trimesh.Trimesh(np.vstack([Pi, floor_v]), np.vstack([tris, np.array([[0, 2, 1], [0, 3, 2]]) + nv]), process=False)
rng = np.random.default_rng(3)
NS = 64
k = np.arange(NS) + 0.5
r = np.sqrt(k / NS); th = k * 2.399963
loc = np.stack([r * np.cos(th), r * np.sin(th), np.sqrt(1 - r * r)], 1)          # cosine-weighted hemisphere
up = np.where(np.abs(Ni[:, 1:2]) < 0.9, [[0, 1, 0]], [[1, 0, 0]])
t1 = np.cross(up, Ni); t1 /= np.linalg.norm(t1, axis=1, keepdims=True); t2 = np.cross(Ni, t1)
rot = rng.uniform(0, 2 * np.pi, nv)
c_, s_ = np.cos(rot), np.sin(rot)
t1r = t1 * c_[:, None] + t2 * s_[:, None]; t2r = -t1 * s_[:, None] + t2 * c_[:, None]
occ = np.zeros(nv)
for i in range(NS):
    d = t1r * loc[i, 0] + t2r * loc[i, 1] + Ni * loc[i, 2]
    o = Pi + Ni * 0.004
    hit, iray, itri = tm.ray.intersects_location(o, d, multiple_hits=False)
    dist = np.full(nv, np.inf); dist[iray] = np.linalg.norm(hit - o[iray], axis=1)
    occ += 1 - ss(dist, 0.3, 3.2)
ao_v = 1 - occ / NS
ao_v = geom.smooth(ao_v[:, None], A, iters=2, lam=0.5)[:, 0]
log('ao', ao_v.min(), ao_v.mean())
# ---------------- rasterize UV triangles ----------------
FT = np.concatenate([FU[:, [0, 1, 2]], FU[:, [0, 2, 3]]])
uvg = vt.copy(); uvg[:, 1] = 1 - uvg[:, 1]          # glTF uv (flipY=false: row = v * RES)
UVp = uvg[FT] * RES - 0.5                              # pixel-center coordinates
tid = np.full((RES, RES), -1, np.int32); bar = np.zeros((RES, RES, 2), np.float32)
mn = np.floor(UVp.min(1)).astype(int); mx = np.ceil(UVp.max(1)).astype(int)
wh = mx - mn + 1
order = np.argsort(wh[:, 0] * wh[:, 1])
cover = 0
for chunk in np.array_split(order, 40):
    W_, H_ = wh[chunk, 0].max(), wh[chunk, 1].max()
    ox, oy = np.meshgrid(np.arange(W_), np.arange(H_))
    px = mn[chunk, 0, None, None] + ox[None]; py = mn[chunk, 1, None, None] + oy[None]
    a, b, c = (UVp[chunk, i][:, :, None, None] for i in range(3))
    v0x, v0y = b[:, 0] - a[:, 0], b[:, 1] - a[:, 1]; v1x, v1y = c[:, 0] - a[:, 0], c[:, 1] - a[:, 1]
    den = v0x * v1y - v1x * v0y
    den = np.where(np.abs(den) < 1e-12, 1e-12, den)
    qx, qy = px - a[:, 0], py - a[:, 1]
    l1 = (qx * v1y - v1x * qy) / den; l2 = (v0x * qy - qx * v0y) / den
    inside = (l1 >= -1e-4) & (l2 >= -1e-4) & (l1 + l2 <= 1 + 1e-4) & (px >= 0) & (py >= 0) & (px < RES) & (py < RES)
    inside &= (ox[None] < wh[chunk, 0, None, None]) & (oy[None] < wh[chunk, 1, None, None])
    ii = np.nonzero(inside)
    tid[py[ii], px[ii]] = chunk[ii[0]]
    bar[py[ii], px[ii], 0] = l1[ii]; bar[py[ii], px[ii], 1] = l2[ii]
    cover += len(ii[0])
mask = tid >= 0
log('raster', mask.sum(), 'texels, writes', cover)
# ---------------- per-triangle frames ----------------
VT = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
E1 = P[VT[:, 1]] - P[VT[:, 0]]; E2 = P[VT[:, 2]] - P[VT[:, 0]]
U0 = uvg[FT[:, 0]]; du1 = uvg[FT[:, 1]] - U0; du2 = uvg[FT[:, 2]] - U0
M = np.stack([np.stack([du1[:, 0], du2[:, 0]], 1), np.stack([du1[:, 1], du2[:, 1]], 1)], 1)   # [[du1,du2],[dv1,dv2]]
detM = M[:, 0, 0] * M[:, 1, 1] - M[:, 0, 1] * M[:, 1, 0]
ok = np.abs(detM) > 1e-14
Minv = np.zeros_like(M)
Minv[ok] = np.linalg.inv(M[ok])
Jp = np.einsum('tki,tij->tkj', np.stack([E1, E2], 2), Minv)     # (t,3,2) dp/du, dp/dv
G = np.linalg.pinv(Jp)                                           # (t,2,3) rows: grad u, grad v
def tri_grad(s):
    ds = np.stack([s[VT[:, 1]] - s[VT[:, 0]], s[VT[:, 2]] - s[VT[:, 0]]], 1)
    return np.einsum('ti,tij->tj', ds, Minv)                    # (t,2) ds/du, ds/dv
HgG = tri_grad(Hg + infl_v)
# ---------------- evaluate per texel ----------------
ys, xs = np.nonzero(mask)
T = tid[ys, xs]; l1 = bar[ys, xs, 0]; l2 = bar[ys, xs, 1]; l0 = 1 - l1 - l2
def interp(arr):
    return (arr[VT[T, 0]] * l0[:, None] + arr[VT[T, 1]] * l1[:, None] + arr[VT[T, 2]] * l2[:, None]) if arr.ndim == 2 else \
        arr[VT[T, 0]] * l0 + arr[VT[T, 1]] * l1 + arr[VT[T, 2]] * l2
n_t = len(T)
nrm = np.zeros((n_t, 3), np.float32); alb = np.zeros((n_t, 3), np.float32); orm = np.zeros((n_t, 3), np.float32)
EPS = 0.0015
nip = {}
for s in (1, -1):
    cand = np.where((np.abs(P[:, 0] - 0.97 * s) < 0.05) & (np.abs(P[:, 1] - 4.5) < 0.05))[0]
    nip[s] = P[cand[np.argmax(P[cand, 2])]]
log('nipples', nip[1], nip[-1])
for ch in np.array_split(np.arange(n_t), max(1, n_t // 300000)):
    tt = T[ch]
    p = interp(P)[ch] if False else (P[VT[tt, 0]] * l0[ch, None] + P[VT[tt, 1]] * l1[ch, None] + P[VT[tt, 2]] * l2[ch, None])
    n = N[VT[tt, 0]] * l0[ch, None] + N[VT[tt, 1]] * l1[ch, None] + N[VT[tt, 2]] * l2[ch, None]
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    pu = Jp[tt, :, 0]; pv = Jp[tt, :, 1]
    lu = np.linalg.norm(pu, axis=1) + 1e-12; lv = np.linalg.norm(pv, axis=1) + 1e-12
    aw = armw_v[VT[tt, 0]] * l0[ch] + armw_v[VT[tt, 1]] * l1[ch] + armw_v[VT[tt, 2]] * l2[ch]
    fp = np.maximum(lu, lv) / RES
    H0, pt = detail.height(p, n, C, aw, fp)
    Hu_, _ = detail.height(p + pu / lu[:, None] * EPS, n, C, aw, fp)
    Hv_, _ = detail.height(p + pv / lv[:, None] * EPS, n, C, aw, fp)
    sm = pt['shorts']
    inf0 = detail.inflate(p, n, C, sm)
    infu = detail.inflate(p + pu / lu[:, None] * EPS, n, C, None, aw); infv = detail.inflate(p + pv / lv[:, None] * EPS, n, C, None, aw)
    Hu = ((Hu_ + infu) - (H0 + inf0)) / EPS * lu; Hvv = ((Hv_ + infv) - (H0 + inf0)) / EPS * lv
    ru = Hu - HgG[tt, 0]; rv = Hvv - HgG[tt, 1]
    gu = G[tt, 0]; gv = G[tt, 1]
    sc = np.maximum(np.linalg.norm(gu, axis=1), np.linalg.norm(gv, axis=1))
    tx, ty_ = -sc * ru, -sc * rv
    tl = np.sqrt(tx * tx + ty_ * ty_); lim = np.minimum(1, 1.2 / np.maximum(tl, 1e-9))   # max ~50° tilt
    mN = np.stack([tx * lim, ty_ * lim, np.ones_like(ru)], 1)
    mN /= np.linalg.norm(mN, axis=1, keepdims=True)
    nrm[ch] = mN
    # ---------- albedo (linear) ----------
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    side = np.where(x >= 0, 1, -1)
    hd = head_v[VT[tt, 0]] * l0[ch] + head_v[VT[tt, 1]] * l1[ch] + head_v[VT[tt, 2]] * l2[ch]
    base = np.array([0.47, 0.215, 0.125])                       # warm tan skin (linear)
    mott = detail.fbm(p * 1.3 + 11, 3); mott2 = detail.fbm(p * 4.0 + 3, 2)
    col = base[None] * (1 + 0.07 * mott[:, None] + 0.035 * mott2[:, None] * (1 - 0.6 * hd[:, None]))
    redness = np.zeros(len(p))
    fa_t, fa_phi, fa_r = detail.limbc(C.FA, p, side)
    th_t, th_phi, th_r = detail.limbc(C.TH, p, side)
    ca_t, ca_phi, ca_r = detail.limbc(C.CA, p, side)
    ua_t, ua_phi, ua_r = detail.limbc(C.UA, p, side)
    redness += 0.5 * ss(fa_t, 0.92, 1.08) * (1 - ss(fa_r, 1.2, 1.6))                               # hands
    redness += 0.35 * detail.blob(fa_t - 0.0, angdist(fa_phi, -90) / 100, 0.08, 0.5) * (1 - ss(fa_r, 0.8, 1.2))   # elbow
    redness += 0.4 * detail.blob(th_t - 1.02, angdist(th_phi, 90) / 100, 0.1, 0.6)                 # knee
    redness += 0.4 * ss(ca_t, 0.95, 1.05) * (1 - ss(ca_r, 1.6, 2.2))                              # feet
    redness += 0.15 * band(y, 5.6, 6.0, 6.6, 7.0) * (1 - hd)                                       # neck/upper chest flush
    redness = np.clip(redness, 0, 1) * (0.8 + 0.2 * mott)
    col = col * (1 - redness[:, None] * 0.18) + redness[:, None] * 0.18 * np.array([0.62, 0.2, 0.14])
    # tan: shoulders/upper back slightly darker
    tan = 0.08 * ss(y, 5.2, 6.0) * (1 - hd) * (1 - ss(nz := n[:, 1], 0.2, 0.8) * 0)
    col *= (1 - tan[:, None] * np.array([0.6, 0.9, 1.0]))
    # areola + nipple
    for s_ in (1, -1):
        d = np.linalg.norm(p - nip[s_], axis=1)
        ar = 1 - ss(d, 0.1, 0.15)
        col = col * (1 - 0.55 * ar[:, None]) + 0.55 * ar[:, None] * np.array([0.25, 0.1, 0.075])
        col *= (1 - 0.25 * (1 - ss(d, 0.02, 0.05)))[:, None]
    # navel shading
    col *= (1 - 0.35 * detail.blob(x, y - 2.33, 0.06, 0.08) * (z > 0))[:, None]
    # veins: faint cool tint
    col = col * (1 - pt['veins'][:, None] * 12 * np.array([0.25, 0.1, -0.05]))
    # shorts
    ywb = detail.shorts_mask(p, n, C)[1]; wb = ss(y, ywb - 0.36, ywb - 0.33)
    fabric = np.array([0.0075, 0.0079, 0.0088]) * (1 + 0.12 * detail.gnoise(p * 30)[:, None])
    fabric = fabric * (1 - 0.35 * wb[:, None])
    col = col * (1 - sm[:, None]) + fabric * sm[:, None]
    alb[ch] = col
    # ---------- ORM ----------
    ao = interp(ao_v)[ch] if False else (ao_v[VT[tt, 0]] * l0[ch] + ao_v[VT[tt, 1]] * l1[ch] + ao_v[VT[tt, 2]] * l2[ch])
    Hgi = (Hg[VT[tt, 0]] * l0[ch] + Hg[VT[tt, 1]] * l1[ch] + Hg[VT[tt, 2]] * l2[ch])
    cav = np.clip(1 + 5.0 * (H0 - Hgi) * (1 - sm), 0.72, 1.04)
    ao = np.clip(ao * cav, 0, 1)
    rough = 0.5 + 0.05 * mott2 - 0.05 * band(y, 2.0, 3.0, 6.0, 6.6) * (1 - hd) + 0.04 * redness
    rough = rough * (1 - sm) + (0.66 - 0.14 * wb + 0.04 * detail.gnoise(p * 30)) * sm
    orm[ch] = np.stack([ao, rough, sm], 1)
    log('chunk', ch[0])
# ---------------- write images ----------------
def to_img(vals, fill):
    img = np.zeros((RES, RES, 3), np.float32); img[ys, xs] = vals
    # dilate: nearest covered texel within 24 px, else fill
    dist, (iy, ix) = ndimage.distance_transform_edt(~mask, return_indices=True)
    out = img[iy, ix]
    out[dist > 24] = fill
    return out
def srgb(c):
    c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
nm = to_img(nrm * 0.5 + 0.5, [0.5, 0.5, 1.0])
Image.fromarray(np.round(nm * 255).astype(np.uint8)).save('tex/normal.png')
al = to_img(alb, alb.mean(0))
Image.fromarray(np.round(srgb(al) * 255).astype(np.uint8)).save('tex/albedo.png')
om = to_img(orm, [1.0, 0.5, 0.0])
Image.fromarray(np.round(np.clip(om, 0, 1) * 255).astype(np.uint8)).save('tex/orm.png')
pickle.dump(dict(disp=Hg, shorts=sm_v, inflate=infl_v, ao=ao_v), open('detail.pkl', 'wb'))
log('done')
