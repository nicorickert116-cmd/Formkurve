"""Gemini-Brusttextur auf die Brustmuskeln des Avatars (Bild 0) übertragen."""
import numpy as np, cv2, sys
from scipy.interpolate import RBFInterpolator
sys.path.insert(0, '.')
from outline import catmull
REFL = [(419,110),(405,103),(385,100),(365,100),(350,106),(335,118),(322,133),(312,150),(307,168),(307,188),(311,206),(319,222),(333,236),(352,245),(372,247),(392,244),(408,237),(418,226),(421,205),(421,170),(420,135)]
REFR = [(443,110),(455,104),(470,100),(492,99),(512,102),(530,112),(546,129),(556,149),(560,168),(559,190),(552,210),(542,227),(527,240),(505,247),(480,247),(460,240),(447,230),(442,215),(442,190),(442,160),(442,130)]
OURL = [(213,152),(200,148),(186,147),(172,150),(162,157),(157,167),(155,180),(155.5,192),(158,201),(165,207),(175,212),(188,214.5),(200,213.5),(208,210),(212.5,204),(213,190),(213,170)]
OURR = [(2 * 216.5 - x, y) for x, y in OURL]

def boundary(pts, n=720):
    c = catmull(pts, 24)
    seg = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([c, c[:1]]), axis=0).T))]
    t = np.linspace(0, seg[-1], n, endpoint=False)
    cc = np.vstack([c, c[:1]])
    return np.stack([np.interp(t, seg, cc[:, 0]), np.interp(t, seg, cc[:, 1])], 1)

def corr(our, ref, n=72):
    """Randpunkte gleicher Richtung (in der auf den Rahmen normierten Form) einander zuordnen."""
    bo, br = boundary(our), boundary(ref)
    def norm(b):
        lo, hi = b.min(0), b.max(0); return (b - lo) / (hi - lo), lo, hi
    no, lo_o, hi_o = norm(bo); nr, lo_r, hi_r = norm(br)
    ao = np.arctan2(no[:, 1] - 0.5, no[:, 0] - 0.5); ar = np.arctan2(nr[:, 1] - 0.5, nr[:, 0] - 0.5)
    P, Q = [], []
    for th in np.linspace(-np.pi, np.pi, n, endpoint=False):
        i = np.argmin(np.abs(np.angle(np.exp(1j * (ao - th))))); j = np.argmin(np.abs(np.angle(np.exp(1j * (ar - th)))))
        P.append(bo[i]); Q.append(br[j])
    P.append(lo_o + 0.5 * (hi_o - lo_o)); Q.append(lo_r + 0.5 * (hi_r - lo_r))
    return np.array(P), np.array(Q)

def mapping(our, ref):
    P, Q = corr(our, ref)
    return RBFInterpolator(P, Q, kernel='thin_plate_spline', smoothing=2.0)
