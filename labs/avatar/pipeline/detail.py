"""Procedural anatomical surface detail (height field in dm) for the Formkurve avatar.
Defined from skeleton joints and surface landmarks of the MakeHuman base mesh (rest pose, MH decimetres)."""
import numpy as np
from regions import ss, band, Limb, angdist

# ---------------- noise ----------------
_rng = np.random.default_rng(7)
_perm = _rng.permutation(256)
_perm = np.concatenate([_perm, _perm])
_grad = _rng.normal(size=(256, 3)); _grad /= np.linalg.norm(_grad, axis=1, keepdims=True)

def gnoise(p):
    """3D gradient noise, p (n,3) -> (n,) roughly in [-1,1]"""
    pi = np.floor(p).astype(np.int64); pf = p - pi
    u = pf * pf * pf * (pf * (pf * 6 - 15) + 10)
    out = np.zeros(len(p))
    def h(ix, iy, iz):
        return _perm[(_perm[(_perm[ix & 255] + iy) & 255] + iz) & 255]
    res = 0
    for dx in (0, 1):
        wx = u[:, 0] if dx else 1 - u[:, 0]
        for dy in (0, 1):
            wy = u[:, 1] if dy else 1 - u[:, 1]
            for dz in (0, 1):
                wz = u[:, 2] if dz else 1 - u[:, 2]
                g = _grad[h(pi[:, 0] + dx, pi[:, 1] + dy, pi[:, 2] + dz)]
                d = pf - np.array([dx, dy, dz])
                res = res + wx * wy * wz * np.sum(g * d, 1)
    return res * 1.6

def fbm(p, oct=4, lac=2.0, gain=0.5):
    a, f, s = 1.0, 1.0, 0
    for _ in range(oct):
        s = s + a * gnoise(p * f); a *= gain; f *= lac
    return s

# ---------------- helpers ----------------
def pill(s, a, b, w):
    """plateau 1 between a and b with soft edges of width w (rounded)"""
    return ss(s, a, a + w) * (1 - ss(s, b - w, b))

def blob(dx, dy, rx, ry, p=2.0):
    return np.exp(-(np.abs(dx / rx) ** p + np.abs(dy / ry) ** p))

def seg_dist(P, a, b):
    ab = b - a; t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - (a + np.outer(t, ab)), axis=1), t

def line2(ax, y, x0, y0, x1, y1):
    """signed-ish distance of (ax,y) to 2D segment, plus t"""
    p = np.stack([ax, y], 1); a = np.array([x0, y0]); b = np.array([x1, y1])
    ab = b - a; t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - (a + np.outer(t, ab)), axis=1), t

def groove(d, w):
    return np.exp(-(d / w) ** 2)

class Ctx:
    def __init__(self, J):
        self.J = J
        def limb(bone):
            return {s: Limb(J[bone + sfx], J[bone + sfx + '_tail'], s) for s, sfx in ((1, '_l'), (-1, '_r'))}
        self.UA, self.FA, self.TH, self.CA = limb('upperarm'), limb('lowerarm'), limb('thigh'), limb('calf')

def limbc(L, P, side):
    n = len(P); t = np.zeros(n); phi = np.zeros(n); r = np.zeros(n)
    for s in (1, -1):
        m = side == s
        if m.any():
            tt, pp, rr = L[s].coords(P[m]); t[m] = tt; phi[m] = pp; r[m] = rr
    return t, phi, r

def shorts_mask(P, N, C, armw=None):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    side = np.where(x >= 0, 1, -1)
    th_t, th_phi, th_r = limbc(C.TH, P, side)
    y_wb = 1.98 - 0.4 * np.clip(z, -1.2, 1.2)               # waistband: low in front, higher at the back
    top = 1 - ss(y, y_wb - 0.015, y_wb + 0.015)
    hem_t = 0.47 + 0.02 * np.cos(np.radians(th_phi - 90))    # hem slightly lower at the front
    on_leg = ss(C.J['thigh_l'][1] + 0.6 - y, 0, 0.3)
    hem = np.where(on_leg > 0.5, 1 - ss(th_t, hem_t - 0.008, hem_t + 0.008), 1.0)
    above_leg = y > C.J['thigh_l'][1] - 0.5
    m = top * np.where(above_leg & (th_t < 0.2), 1.0, hem)
    # only torso/legs, not arms/hands
    ua_t, ua_phi, ua_r = limbc(C.UA, P, side)
    m *= 1 - (ss(ua_t, 0.0, 0.1) * (1 - ss(ua_r, 0.8, 1.0)))
    if armw is not None:
        m *= 1 - ss(armw, 0.2, 0.5)
    return np.clip(m, 0, 1), y_wb, th_t, hem_t

def height(P, N, C, armw=None, fp=None):
    """Returns height field (dm) and dict of components."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    ax = np.abs(x); side = np.where(x >= 0, 1, -1)
    nz = N[:, 2]; nx = N[:, 0] * side; ny = N[:, 1]
    J = C.J
    out = {}
    front = ss(nz, -0.25, 0.3); back = ss(-nz, -0.25, 0.3)
    ua_t, ua_phi, ua_r = limbc(C.UA, P, side)
    fa_t, fa_phi, fa_r = limbc(C.FA, P, side)
    th_t, th_phi, th_r = limbc(C.TH, P, side)
    ca_t, ca_phi, ca_r = limbc(C.CA, P, side)
    on_arm = ss(ua_t, -0.05, 0.1) * (1 - ss(ua_r, 0.8, 1.05))
    torso = (1 - on_arm) * ss(y, 0.8, 1.2) * (1 - ss(y, 6.4, 6.8))
    # rib/shoulder level references
    y_low = 4.12 + 0.75 * np.maximum(0, ax - 0.95) ** 1.5           # lower pec border
    # ---------- ABS (rectus abdominis) ----------
    x_lat = np.interp(y, [1.0, 1.6, 2.4, 3.2, 3.7, 4.1], [0.32, 0.58, 0.8, 0.86, 0.82, 0.62])
    jit = 0.035 * side
    rows = [(1.3, 2.42 + jit * 0.3), (2.42 + jit * 0.3, 2.98 + jit), (2.98 + jit, 3.5 + jit * 0.5), (3.5 + jit * 0.5, 4.08)]
    amp = [0.018, 0.05, 0.055, 0.045]
    abs_h = np.zeros(len(P))
    cx = (0.06 + x_lat) / 2; hx = (x_lat - 0.06) / 2 * 1.08
    for (a, b), A in zip(rows, amp):
        lift = 0.05 * (ax / 0.8)                                       # intersections rise laterally
        cy = (a + b) / 2; hy = (b - a) / 2 * 1.06
        d = ((np.abs(ax - cx) / hx) ** 3 + (np.abs(y - lift - cy) / hy) ** 3) ** (1 / 3)
        prof = 1 - ss(d, 0.3 if A > 0.03 else 0.0, 1.0)
        abs_h += A * prof * (1 - 0.25 * ((ax - cx) / hx))             # slightly fuller toward the midline
    abs_h *= front * torso * (1 - ss(y, 4.05, 4.25))
    # navel: small cup
    navel = -0.04 * blob(x, y - 2.33, 0.09, 0.11)
    # ---------- obliques + serratus + V-line ----------
    obl = 0.035 * pill(ax, x_lat + 0.06, 1.45, 0.25) * band(y, 1.7, 2.1, 3.3, 3.7) * ss(nz, -0.6, -0.1) * torso
    sx = ax - 1.05; sy = y - 3.55
    fingers = 0.5 + 0.5 * np.cos(2 * np.pi * (sy + 0.55 * sx) / 0.32)
    serr = 0.028 * fingers ** 1.5 * band(ax, 1.0, 1.15, 1.45, 1.62) * band(y, 3.45, 3.62, 4.4, 4.62) * ss(nz, -0.75, -0.25) * torso
    serr *= 1 - ss(y, y_low - 0.15, y_low + 0.02)
    dv, tv = line2(ax, y, 1.18, 2.08, 0.42, 1.12)
    vline = -0.028 * groove(dv, 0.1) * front * torso
    obl_bulge_above_v = 0.015 * np.exp(-((dv - 0.12) / 0.08) ** 2) * ss(y - (1.2 + 0.85 * (ax - 0.42) / 0.76), -0.05, 0.08) * front * torso
    # ---------- PECS ----------
    y_up = 5.95 - 0.08 * ax
    pecm = ss(y, y_low - 0.06, y_low + 0.32) * ss(ax, 0.05, 0.25) * (1 - ss(ax, 1.62, 1.95)) * (1 - ss(y, y_up - 0.35, y_up + 0.05) * 0.6)
    pecm *= ss(nz, -0.35, 0.15) * torso
    ins = np.array([1.95, 5.05])
    th = np.arctan2(y - ins[1], ins[0] - ax)
    fib = np.sin(th * 70) * 0.5 + 0.5
    pec = 0.06 * pecm
    # separation clavicular / sternal head
    dch, _ = line2(ax, y, 0.25, 5.5, 1.8, 5.12)
    pec -= 0.006 * groove(dch, 0.1) * pecm
    # delto-pectoral groove
    ddp, tdp = line2(ax, y, 1.45, 5.95, 1.92, 4.95)
    dpg = -0.022 * groove(ddp, 0.13) * ss(nz, -0.3, 0.2)
    # ---------- clavicle, sternum, neck ----------
    dcl, tcl = line2(ax, y, 0.12, 6.12, 1.85, 5.98)
    clav = (0.018 * groove(dcl, 0.1) - 0.016 * groove(dcl - 0.2, 0.12) * ss(y, 5.92, 6.08)) * front * (1 - on_arm)
    sternal_notch = -0.03 * blob(x, y - 6.22, 0.12, 0.08) * front
    a1 = np.array([0.16, 6.15, 0.75]); b1 = np.array([0.55, 7.1, 0.05])
    Pm = P * np.stack([side, np.ones_like(x), np.ones_like(x)], 1)
    dscm, tscm = seg_dist(Pm, a1, b1)
    scm = 0.025 * groove(dscm, 0.13) * ss(y, 6.0, 6.3)
    adam = 0.018 * blob(x, y - 6.8, 0.08, 0.1) * front * ss(nz, 0.5, 0.9)
    # ---------- BACK ----------
    spine_d = np.abs(x)
    spine = -0.028 * groove(spine_d, 0.1) * band(y, 2.2, 2.6, 5.6, 6.6) * back
    erect = 0.05 * blob(ax - 0.3, y - 3.2, 0.2, 0.9) * back
    infra = 0.04 * blob(ax - 1.15, y - 5.0, 0.38, 0.4) * back
    teres = 0.025 * blob(ax - 1.55, y - 4.75, 0.2, 0.18) * back
    dsp, _ = line2(ax, y, 0.55, 5.52, 1.75, 5.85)
    scap_spine = 0.01 * groove(dsp, 0.09) * back
    dlt, _ = line2(ax, y, 0.72, 5.25, 0.08, 3.25)
    low_trap = -0.014 * groove(dlt, 0.13) * back
    mid_trap = 0.02 * blob(ax - 0.35, y - 5.4, 0.3, 0.45) * back
    dlat, tlat = line2(ax, y, 1.78, 4.85, 1.22, 3.05)
    lat_edge = (-0.02 * groove(dlat, 0.12) + 0.025 * np.exp(-((dlat - 0.18) / 0.12) ** 2) * ss(1.78 - 0.3 * (4.85 - y) - ax, -0.05, 0.1)) * ss(-nz, -0.5, 0.0)
    back_h = (spine + erect + infra + teres + scap_spine + low_trap + mid_trap) * torso + lat_edge * torso
    # ---------- DELTOID ----------
    t_e = 0.42 - 0.27 * (np.clip(angdist(ua_phi, 0), 0, 150) / 150) ** 1.3
    delt_m = (1 - ss(ua_t, t_e - 0.2, t_e + 0.04)) * ss(ua_t, -0.6, -0.3) * (1 - ss(angdist(ua_phi, 0), 140, 165)) * (1 - ss(ua_r, 1.05, 1.35))
    delt_m *= ss(ax, J['upperarm_l'][0] - 0.75, J['upperarm_l'][0] - 0.4)
    heads = -0.009 * (groove(angdist(ua_phi, 45), 15) + groove(angdist(ua_phi, -50), 15)) * band(ua_t, -0.1, 0.05, 0.25, 0.38)
    delt = 0.038 * delt_m + heads * delt_m
    # ---------- ARMS ----------
    arm = (1 - ss(ua_r, 0.8, 1.0))
    bic = 0.055 * blob(ua_t - 0.62, (angdist(ua_phi, 95)) / 100, 0.24, 0.5, 2.2) * arm
    brach = 0.02 * blob(ua_t - 0.72, angdist(ua_phi, 30) / 100, 0.15, 0.18) * arm
    tri_lat = 0.042 * blob(ua_t - 0.42, angdist(ua_phi, -45) / 100, 0.2, 0.32) * arm
    tri_long = 0.042 * blob(ua_t - 0.48, angdist(ua_phi, -125) / 100, 0.26, 0.35) * arm
    tri_tendon = -0.012 * blob(ua_t - 0.78, angdist(ua_phi, -90) / 100, 0.1, 0.35) * arm
    arm_grooves = -0.014 * (groove(angdist(ua_phi, 25), 18) + groove(angdist(ua_phi, 158), 20)) * band(ua_t, 0.38, 0.5, 0.82, 0.92) * arm
    arm_h = (bic + brach + tri_lat + tri_long + tri_tendon + arm_grooves) * ss(ua_t, 0.15, 0.3) * (1 - ss(ua_t, 0.95, 1.05))
    # forearm (rest pose: palms forward-ish); brachioradialis + flexor mass, veins
    fa = (1 - ss(fa_r, 0.7, 0.9)) * band(fa_t, -0.05, 0.05, 0.9, 1.0)
    brr = 0.035 * blob(fa_t - 0.22, angdist(fa_phi, 20) / 100, 0.22, 0.45) * fa
    flex = 0.03 * blob(fa_t - 0.28, angdist(fa_phi, 150) / 100, 0.25, 0.5) * fa
    fa_h = brr + flex
    vein_p = (fa_t * C.FA[1].L, np.radians(fa_phi) * 0.45)
    vcurve = 0.12 * np.sin(fa_t * 5.0 + 0.7) + np.radians(95) * 0.45
    vein1 = 0.011 * groove(vein_p[1] - vcurve, 0.035) * band(fa_t, 0.05, 0.15, 0.8, 0.95) * fa
    vcurve2 = 0.1 * np.sin(fa_t * 4.0 + 2.0) + np.radians(150) * 0.45
    vein2 = 0.009 * groove(vein_p[1] - vcurve2, 0.03) * band(fa_t, 0.1, 0.2, 0.7, 0.85) * fa
    ceph = 0.009 * groove((np.radians(angdist(ua_phi, 38)) * 0.6), 0.03) * band(ua_t, 0.45, 0.55, 0.92, 1.0) * arm
    veins = vein1 + vein2 + ceph
    # ---------- LEGS ----------
    leg = (1 - ss(th_r, 1.0, 1.3)) * ss(th_t, 0.0, 0.08)
    q = lambda tc, pc, rt, rp, A, p=2.0: A * blob(th_t - tc, angdist(th_phi, pc) / 100, rt, rp, p)
    vmo = q(0.83, 140, 0.13, 0.32, 0.055)
    vl = q(0.55, 18, 0.32, 0.5, 0.045)
    rf = q(0.5, 88, 0.36, 0.3, 0.04)
    add = q(0.35, 175, 0.3, 0.35, 0.02)
    qg = -0.017 * (groove(angdist(th_phi, 55), 15) * band(th_t, 0.25, 0.35, 0.78, 0.88) + groove(angdist(th_phi, 120), 16) * band(th_t, 0.5, 0.62, 0.86, 0.94))
    # sartorius: diagonal from lateral-front (top) to medial (bottom)
    sart_phi = 60 + 110 * np.clip(th_t, 0, 1)
    sart = -0.008 * groove(angdist(th_phi, sart_phi), 15) * band(th_t, 0.1, 0.2, 0.8, 0.9)
    itb = -0.008 * groove(angdist(th_phi, -5), 18) * band(th_t, 0.3, 0.4, 0.85, 0.95)
    bfem = q(0.55, -55, 0.3, 0.35, 0.03); semi = q(0.55, -130, 0.32, 0.35, 0.032)
    hg = -0.014 * groove(angdist(th_phi, -92), 16) * band(th_t, 0.45, 0.55, 0.85, 0.92)
    pat = 0.04 * blob(th_t - 1.03, angdist(th_phi, 92) / 100, 0.07, 0.3)
    pat_side = -0.02 * (blob(th_t - 1.04, angdist(th_phi, 140) / 100, 0.06, 0.15) + blob(th_t - 1.04, angdist(th_phi, 45) / 100, 0.06, 0.15))
    popl = -0.02 * blob(th_t - 1.0, angdist(th_phi, -90) / 100, 0.08, 0.35)
    thigh_h = (vmo + vl + rf + add + qg + sart + itb + bfem + semi + hg + pat + pat_side + popl) * leg * (1 - ss(th_t, 1.1, 1.2))
    cl = (1 - ss(ca_r, 0.85, 1.1)) * band(ca_t, -0.1, 0.0, 0.95, 1.02)
    c = lambda tc, pc, rt, rp, A, p=2.0: A * blob(ca_t - tc, angdist(ca_phi, pc) / 100, rt, rp, p)
    gas_m = c(0.27, -128, 0.2, 0.45, 0.065, 2.4)
    gas_l = c(0.24, -55, 0.17, 0.4, 0.05, 2.4)
    gas_low = -0.03 * ss(ca_t, 0.38, 0.5) * (1 - ss(ca_t, 0.62, 0.8)) * groove(angdist(ca_phi, -90), 60)
    gsep = -0.012 * groove(angdist(ca_phi, -88), 14) * band(ca_t, 0.05, 0.12, 0.35, 0.45)
    sol = c(0.52, -165, 0.18, 0.25, 0.022) + c(0.5, -15, 0.18, 0.25, 0.02)
    achil = 0.015 * groove(angdist(ca_phi, -90), 10) * band(ca_t, 0.62, 0.72, 0.9, 0.97)
    tib = c(0.35, 45, 0.3, 0.3, 0.03)
    tcrest = 0.01 * groove(angdist(ca_phi, 100), 13) * band(ca_t, 0.1, 0.2, 0.75, 0.85)
    calf_h = (gas_m + gas_l + gas_low + gsep + sol + achil + tib + tcrest) * cl
    # ---------- combine ----------
    muscle = (abs_h + navel + obl + obl_bulge_above_v + serr + vline + pec + dpg + clav + sternal_notch + scm + adam
              + back_h + delt + arm_h + fa_h + thigh_h + calf_h)
    sm, y_wb, th_tt, hem_t = shorts_mask(P, N, C, armw)
    # skin micro detail (pores, fine noise)
    # band-limit noise by the texel footprint fp (dm per texel): drop octaves shorter than ~4 texels
    bl = (lambda f: 1.0) if fp is None else (lambda f: 1 - ss(fp * f, 0.12, 0.25))
    pores = 0.0007 * gnoise(P * 22) * bl(22) + 0.00035 * gnoise(P * 41) * bl(41)
    fine = 0.0012 * fbm(P * 6, 3) * bl(24)
    # shorts: smooth fabric, waistband step, seams, hem
    wb = ss(y, y_wb - 0.36, y_wb - 0.33) * sm
    seam_phi = 40 + 8 * np.clip(th_t, 0, 1)
    seam = 0.006 * groove(angdist(th_phi, seam_phi), 1.6) * ss(th_t, 0.0, 0.04) * (1 - ss(y, y_wb - 0.38, y_wb - 0.35))
    hem_stitch = 0.004 * groove(th_t - (hem_t - 0.035), 0.006)
    fabric = 0.0004 * gnoise(P * 30) * bl(30) + 0.012 * wb + seam + hem_stitch
    detail = muscle * (1 - 0.85 * sm) + (pores + fine) * (1 - sm) + fabric * sm + veins * (1 - sm)
    out = dict(muscle=muscle, abs=abs_h, shorts=sm, veins=veins, micro=pores + fine)
    return detail, out


def inflate(P, N, C, sm=None, armw=None):
    """Geometric offset (dm) for the compression shorts: fabric thickness + soft pouch."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    if sm is None:
        sm = shorts_mask(P, N, C, armw)[0]
    pouch = 0.085 * blob(x, y - 0.62, 0.36, 0.38, 2.2) * ss(N[:, 2], 0.15, 0.6) * ss(z, -0.1, 0.2)
    return sm * 0.02 + pouch * sm
