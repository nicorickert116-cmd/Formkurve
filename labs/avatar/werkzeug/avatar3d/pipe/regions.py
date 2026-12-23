"""Anatomical muscle-group regions (soft vertex weights), defined from skeleton joints + surface landmarks.
Units: MakeHuman decimetres, rest pose, +z = front, +x = character's left."""
import numpy as np
GROUPS = ['Brust', 'Rücken', 'Schultern', 'Bizeps', 'Trizeps', 'Beine', 'Po & Beinbeuger', 'Waden', 'Rumpf']

def ss(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def band(x, a0, a1, b0, b1):
    """1 inside [a1, b0], soft edges a0->a1 and b0->b1"""
    return ss(x, a0, a1) * (1 - ss(x, b0, b1))

class Limb:
    def __init__(self, a, b, side, front=np.array([0, 0, 1.0])):
        self.a, self.b = a, b
        self.ax = (b - a) / np.linalg.norm(b - a); self.L = np.linalg.norm(b - a)
        f = front - (front @ self.ax) * self.ax; self.f = f / np.linalg.norm(f)
        o = np.array([side, 0, 0.0]); o = o - (o @ self.ax) * self.ax - (o @ self.f) * self.f; self.o = o / np.linalg.norm(o)
    def coords(self, p):
        q = p - self.a
        t = q @ self.ax / self.L
        r = q - np.outer(q @ self.ax, self.ax)
        phi = np.degrees(np.arctan2(r @ self.f, r @ self.o))   # 0 outer, +90 front, -90 back, 180 inner
        return t, phi, np.linalg.norm(r, axis=1)

def angdist(phi, c):
    return np.abs((phi - c + 180) % 360 - 180)

def compute(P, N, J):
    """P,N: (n,3) positions/normals. J: dict bone -> head position (and '<bone>_tail')."""
    n = len(P)
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    ax = np.abs(x); side = np.where(x >= 0, 1, -1)
    nz = N[:, 2]; nx = N[:, 0] * side; ny = N[:, 1]
    out = {g: np.zeros(n) for g in GROUPS}
    # per-side limb frames
    def limb(bone, tail_bone=None, front=np.array([0, 0, 1.0])):
        res = {}
        for s, sfx in ((1, '_l'), (-1, '_r')):
            a = J[bone + sfx]; b = J[(tail_bone or bone) + sfx + ('' if tail_bone else '_tail')] if tail_bone else J[bone + sfx + '_tail']
            res[s] = Limb(a, b, s, front)
        return res
    UA = limb('upperarm'); FA = limb('lowerarm'); TH = limb('thigh'); CA = limb('calf')
    def lc(L):
        t = np.zeros(n); phi = np.zeros(n); r = np.zeros(n)
        for s in (1, -1):
            m = side == s
            tt, pp, rr = L[s].coords(P[m]); t[m] = tt; phi[m] = pp; r[m] = rr
        return t, phi, r
    ua_t, ua_phi, ua_r = lc(UA)
    th_t, th_phi, th_r = lc(TH)
    ca_t, ca_phi, ca_r = lc(CA)
    fa_t, fa_phi, fa_r = lc(FA)
    sh = J['upperarm_l']; hip = J['thigh_l']; knee = J['calf_l']
    y_nip = J['_nip'][1]
    # --- body-part masks
    # arm: near the upper-arm axis and beyond the armpit
    on_arm = ss(ua_t, -0.05, 0.12) * (1 - ss(ua_t, 1.0, 1.1)) * (1 - ss(ua_r, 0.75, 1.0))
    on_arm = np.maximum(on_arm, ss(ax, sh[0] + 0.05, sh[0] + 0.35) * ss(y, 4.6, 5.2))
    torso = (1 - on_arm) * ss(y, 0.6, 1.0) * (1 - ss(y, 6.6, 7.0))
    leg = (1 - ss(y, hip[1] - 0.2, hip[1] + 0.4)) * (1 - on_arm)
    # --- Brust
    y_low = 3.98 + 0.9 * np.maximum(0, ax - 0.9) ** 1.6
    y_up = 5.9 - 0.06 * ax
    brust = ss(nz, -0.15, 0.3) * band(y, y_low - 0.12, y_low + 0.08, y_up - 0.15, y_up + 0.05) * (1 - ss(ax, 1.75, 2.1)) * ss(ax, 0.0, 0.08)
    # lateral extension of pec onto the anterior axillary fold / upper arm front
    pec_arm = on_arm * band(ua_t, -0.2, -0.05, 0.12, 0.28) * np.exp(-(angdist(ua_phi, 125) / 50) ** 2) * ss(nz, 0.0, 0.4)
    out['Brust'] = np.maximum(brust * (1 - on_arm * 0.9), pec_arm * 0.8)
    # --- Schultern (deltoid)
    half = 155 - 250 * np.clip(ua_t, 0, 0.42)          # angular half width narrows toward insertion
    delt_arm = band(ua_t, -0.7, -0.5, 0.32, 0.46) * ss(half - angdist(ua_phi, 0), 0, 30)
    delt_arm *= (1 - ss(ua_r, 1.05, 1.35))
    shc = np.where(side[:, None] > 0, sh, sh * [-1, 1, 1])
    dcap = np.linalg.norm(P - (shc + np.array([0, 0.2, 0]) + np.outer(side, [0.15, 0, 0])), axis=1)
    delt_cap = 1 - ss(dcap, 0.95, 1.25)
    delt = np.maximum(delt_arm, delt_cap) * ss(ax, sh[0] - 0.75, sh[0] - 0.35) * (1 - ss(ua_t, 0.38, 0.5))
    # medial limit: front delt meets pec (deltopectoral groove), rear delt meets infraspinatus/traps
    delt *= ss(ax - (sh[0] - 0.45 + 0.25 * ss(y, 5.2, 6.0)), -0.1, 0.12)
    delt *= 1 - ss(y, sh[1] + 0.55, sh[1] + 0.75)
    out['Schultern'] = delt
    out['Brust'] *= 1 - 0.9 * delt
    # --- Bizeps / Trizeps
    arm_mid = band(ua_t, 0.2, 0.34, 0.86, 0.97) * (1 - ss(ua_r, 0.8, 1.0))
    out['Bizeps'] = arm_mid * np.exp(-(angdist(ua_phi, 95) / 62) ** 4)
    out['Trizeps'] = band(ua_t, 0.12, 0.26, 0.86, 0.98) * (1 - ss(ua_r, 0.8, 1.0)) * np.exp(-(angdist(ua_phi, -95) / 85) ** 4)
    # --- Rumpf (rectus abdominis, obliques, serratus)
    y_ing = 1.2 + 0.7 * np.clip(ax / 1.05, 0, 1.2)
    abs_front = ss(nz, -0.35, 0.1) * band(y, y_ing - 0.1, y_ing + 0.12, y_low - 0.25, y_low - 0.05) * (1 - ss(ax, 1.35, 1.65))
    serr = band(y, 3.45, 3.65, 4.55, 4.8) * band(ax, 1.05, 1.25, 1.55, 1.75) * ss(nz, -0.45, -0.1) * (1 - brust)
    out['Rumpf'] = np.maximum(abs_front, serr * 0.85) * torso
    # --- Rücken (lats, traps, rhomboids, erectors)
    back = ss(-nz, -0.2, 0.25) * band(y, 2.0, 2.3, 7.3, 7.7) * (1 - ss(ax, 2.1, 2.4))
    lats_side = band(y, 2.5, 2.8, 4.6, 5.0) * ss(ax, 1.1, 1.35) * ss(nx, 0.3, 0.7) * (1 - ss(z, 0.35, 0.75))
    traps_top = band(y, 5.6, 5.8, 7.4, 7.7) * ss(ny, 0.1, 0.4) * (1 - ss(ax, 1.75, 2.0)) * ss(-z, -0.75, -0.4)
    rk = np.maximum(np.maximum(back, lats_side), traps_top)
    rk *= (1 - np.clip(delt * 1.4, 0, 1)) * (1 - on_arm)
    out['Rücken'] = rk
    # --- Beine (quadriceps + adductors)
    thigh_ok = band(th_t, -0.05, 0.12, 0.98, 1.06) * (1 - ss(th_r, 1.0, 1.3))
    front_thigh = np.exp(-(angdist(th_phi, 85) / 115) ** 4)
    out['Beine'] = thigh_ok * front_thigh * ss(y_ing - y, -0.05, 0.12)
    # --- Po & Beinbeuger (glutes + hamstrings)
    glute = ss(-nz, -0.25, 0.2) * band(y, -0.3, 0.1, 1.85, 2.1) * (1 - ss(ax, 1.55, 1.85)) * ss(ax, 0.02, 0.12)
    ham = band(th_t, 0.15, 0.3, 0.88, 0.98) * (1 - ss(th_r, 1.0, 1.3)) * np.exp(-(angdist(th_phi, -90) / 70) ** 4)
    out['Po & Beinbeuger'] = np.maximum(glute, ham)
    # --- Waden (gastrocnemius + soleus)
    out['Waden'] = band(ca_t, -0.02, 0.1, 0.72, 0.86) * np.exp(-(angdist(ca_phi, -90) / 95) ** 4) * (1 - ss(ca_r, 0.9, 1.2))
    return out
