"""Drehwinkel je Videobild für stufen.py.
Gemini dreht die Figur nicht gleichmäßig (langsamer Anfang, schneller in der Mitte). Der Winkel jedes Bildes wird
deshalb aus dem Bild selbst bestimmt:
  - Vorne (0°/360°) und hinten (180°): das Bild ist spiegelsymmetrisch zur Drehachse (Mitte des Leuchtrings).
  - Spiegelpaare: Bild i gespiegelt ≈ Bild j  =>  Winkel(i) + Winkel(j) = 360°. Verglichen werden die feinen
    Hell-Dunkel-Muster im Körper, nicht nur der Umriss (der Umriss sieht von vorne und hinten gleich aus).
  - Seitenansichten (90°/270°): die Silhouette ist an den Waden und Schultern am schmalsten. Dazwischen liefert die
    Wadenbreite |cos(Winkel)| (Beine nebeneinander vorne, hintereinander von der Seite).
Aus allem wird eine glatte, monoton steigende Winkelkurve gefittet. Dreht ein Video andersherum, wird gespiegelt
gezählt (Winkel -> 360° - Winkel), damit alle Stufen dieselbe Richtung haben."""
import cv2
import numpy as np
from scipy import ndimage as nd


def mirror_map(h, w, xc):
    xx = np.arange(w, dtype=np.float32)
    return np.tile((2 * np.float32(xc) - xx)[None], (h, 1)).astype(np.float32), np.tile(np.arange(h, dtype=np.float32)[:, None], (1, w))


def body_feat(gray, mask, w, h):
    g = cv2.GaussianBlur(gray.astype(np.float32), (0, 0), 2)
    hp = g - cv2.GaussianBlur(g, (0, 0), 12)
    f = cv2.resize(hp * cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 3), (w // 8, h // 8), interpolation=cv2.INTER_AREA)
    f = f.ravel()
    return f / (np.linalg.norm(f) + 1e-6)


def span(m, y0, y1, step=4):
    out = []
    for y in range(y0, y1, step):
        xs = np.nonzero(m[y])[0]
        out.append(xs.max() - xs.min() + 1 if len(xs) else 0)
    return float(np.mean(out))


def estimate(grays, masks, xc, calf=(540, 600), shoulder=(150, 200)):
    """grays, masks: Bilder als Graustufen und Körpermasken (gleicher Ausschnitt, Drehachse bei x = xc).
    Liefert Winkel je Bild in Grad (0 … 360, steigend) und Kennwerte zur Prüfung."""
    n, h, w = grays.shape
    mx, my = mirror_map(h, w, xc)
    A = np.stack([body_feat(grays[i], masks[i], w, h) for i in range(n)])
    B = np.stack([body_feat(cv2.remap(grays[i].astype(np.float32), mx, my, cv2.INTER_LINEAR),
                            cv2.remap(masks[i].astype(np.float32), mx, my, cv2.INTER_LINEAR) > 0.5, w, h) for i in range(n)])
    C = B @ A.T                                   # Spiegel i gegen j
    wc = nd.gaussian_filter1d(np.array([span(m, *calf) for m in masks]), 2)
    ws = nd.gaussian_filter1d(np.array([span(m, *shoulder) for m in masks]), 2)
    selfc = nd.gaussian_filter1d(np.diag(C), 1.5)
    # Hinten: symmetrischstes Bild in der Mitte (25 … 75 % des Videos), Seiten: schmalste Silhouette davor/danach
    a, b = int(n * 0.25), int(n * 0.75)
    back = a + int(np.argmax(selfc[a:b]))
    narrow = wc / wc.max() + ws / ws.max()
    s1 = int(np.argmin(narrow[: back]))
    s2 = back + int(np.argmin(narrow[back:]))
    # Vorne: Anfang und Ende (Gemini beginnt und endet vorne); genauer: symmetrischstes Bild in den Randbereichen
    f0 = int(np.argmax(selfc[: max(3, s1 // 3)]))
    f1 = n - 1 - int(np.argmax(selfc[::-1][: max(3, (n - s2) // 3)]))
    # Winkel zwischen den Marken: aufintegrierte Drehgeschwindigkeit (waagerechter Bewegungsfluss im Oberkörper),
    # damit langsame und schnelle Stellen von Gemini richtig verteilt werden.
    sp = speed(grays, masks)
    marks = [(f0, 0.0), (s1, 90.0), (back, 180.0), (s2, 270.0), (f1, 360.0)]
    ang = np.zeros(n)
    cum = np.concatenate([[0.0], np.cumsum(sp)])
    for (fa, va), (fb, vb) in zip(marks[:-1], marks[1:]):
        seg = cum[fa:fb + 1] - cum[fa]
        ang[fa:fb + 1] = va + (vb - va) * seg / max(seg[-1], 1e-6)
    if f0 > 0:
        ang[:f0] = -(cum[f0] - cum[:f0]) * (90.0 / max(cum[s1] - cum[f0], 1e-6))
    if f1 < n - 1:
        ang[f1:] = 360.0 + (cum[f1:n] - cum[f1]) * (90.0 / max(cum[f1] - cum[s2], 1e-6))
    # Prüfung über Spiegelpaare: Winkel(i) + Winkel(j) sollte 360° sein
    res = []
    for i in range(f0 + 1, back):
        j = back + int(np.argmax(C[i, back:f1 + 1]))
        if C[i, j] > 0.45:
            res.append(ang[i] + ang[j] - 360.0)
    info = dict(front0=f0, side1=s1, back=back, side2=s2, front1=f1,
                pair_err=float(np.median(np.abs(res))) if res else -1.0)
    return ang, info


def speed(grays, masks):
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    out = []
    for i in range(len(grays) - 1):
        f = dis.calc(np.clip(grays[i], 0, 255).astype(np.uint8), np.clip(grays[i + 1], 0, 255).astype(np.uint8), None)
        m = nd.binary_erosion(masks[i], iterations=6)
        m[int(0.58 * m.shape[0]):] = False
        out.append(float(np.mean(np.abs(f[..., 0][m]))) if m.any() else 0.0)
    return nd.gaussian_filter1d(np.array(out), 1.0) + 1e-3


def direction(grays, masks, k0, k1):
    """Drehrichtung aus dem Bewegungsfluss im Körper zwischen zwei frühen Bildern: Vorzeichen der waagerechten
    Bewegung in der Körpermitte (bei gleicher Richtung wie Stufe 2 positiv)."""
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    f = dis.calc(np.clip(grays[k0], 0, 255).astype(np.uint8), np.clip(grays[k1], 0, 255).astype(np.uint8), None)
    m = nd.binary_erosion(masks[k0], iterations=8)
    m[400:] = False                               # Oberkörper (Beine bewegen sich weniger)
    return float(np.median(f[..., 0][m]))
