"""Baut aus Nicos Gemini-Drehvideo (werkzeug/quelle/drehung.mp4) die 360°-Ansicht des Avatar-Labors.
   turn_base_0..11.webp 96 Bilder (je 8 nebeneinander, 384 x 720), Schritt 3,75°, Bild 0 = genau vorne
   turn_blur.jpg        unscharfe Fassung nur aus Haut (96 x 180 je Bild, Raster 8 x 12), Grundlage der Muskeldefinition
   turn_m0..m3.png      Masken wie bei den Einzelbildern (128 x 240 je Bild, Raster 8 x 12)
   turn_wm.png          Verformungsmasken (je Bild 4 Kacheln 80 x 150 nebeneinander: 9 Gruppen, dann geschützte Haut)
   turn_flow.png        Bewegung zum nächsten Bild für das flüssige Drehen (je Bild 2 x 96 x 180, Raster 8 x 12)
   turn_plate.jpg       ruhender Studiohintergrund in ganzer Videobreite (1280 x 720), liegt hinter dem Ausschnitt
Ablauf: Die zweite Hälfte des Videos (Videobild 143 hinten bis 240 fast vorne, 180° bis 350°) ist die eine Hälfte der
Drehung, ihr Spiegelbild die andere (Gemini dreht die Figur symmetrisch, Licht und Körper passen gespiegelt aufeinander).
Nur vorne bleibt eine Lücke von knapp 20° zwischen Videobild 240 und seinem Spiegelbild; sie wird mit Passpunkten
überbrückt. Die Muskelgruppen sind auf Schlüsselbildern des Videos von Hand eingezeichnet (drehmasken.py) und
werden über den Fluss auf die Bilder dazwischen übertragen; die Shorts kommen aus der Farbe.
Aufruf: python3 drehen.py <assets-Ordner> [--vorschau]   (benötigt numpy, scipy, pillow, opencv-python-headless, ffmpeg)"""
import os, subprocess, sys, tempfile, warnings
import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.interpolate import RBFInterpolator

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drehmasken import KEY

ASSETS = sys.argv[1]
VORSCHAU = '--vorschau' in sys.argv
VIDEO = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'quelle', 'drehung.mp4')
N = 96                         # Bilder für 360°
X0, X1 = 448, 832              # Ausschnitt um die Drehachse (x = 639,5 = Bildmitte, im Ausschnitt 191,5)
H, W = 720, 384
DW, DH = 80, 150               # Raster der Verformung
COLS = 8
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
warnings.filterwarnings('ignore', 'All-NaN slice')   # Stellen, die immer verdeckt sind, werden danach aufgefüllt

# ------------------------------------------------------------------ Videobilder
tmp = tempfile.mkdtemp()
subprocess.run(['ffmpeg', '-v', 'error', '-i', VIDEO, f'{tmp}/%03d.png'], check=True)
FR = np.stack([cv2.imread(f'{tmp}/{i:03d}.png')[:, X0:X1] for i in range(1, 241)])   # BGR, Index 0 = Videobild 1
NF = len(FR)
S0 = 142                       # Videobild 143: genau hinten; ab hier bis zum Ende wird verwendet

# ------------------------------------------------------------------ Winkel je Videobild
# Spiegelpaare (Bild i gespiegelt ≈ Bild j, also θi + θj = 360°), gefunden über Silhouettenvergleich; Rücken genau
# hinten bei Bild 143,5, Profile bei 74,5 und 192. Daraus ein glatter Verlauf (Stützstellen alle ~18 Bilder).
PAIRS = [(10, 225), (13, 223), (25, 220), (28, 219), (31, 219), (36, 217), (39, 214), (45, 215), (51, 210), (66, 197), (67, 199),
         (89, 189), (91, 188), (93, 186), (95, 185), (97, 183), (100, 181), (102, 179), (105, 178), (111, 169), (115, 169), (120, 165),
         (122, 163), (125, 161), (127, 159), (129, 157), (131, 155), (141, 145), (143, 144)]
KN = np.linspace(1, 240, 14)
def _basis(x):
    b = np.zeros(len(KN)); j = int(np.clip(np.searchsorted(KN, x) - 1, 0, len(KN) - 2)); t = (x - KN[j]) / (KN[j + 1] - KN[j])
    b[j] = 1 - t; b[j + 1] = t; return b
rows, rhs = [], []
for i, j in PAIRS: rows.append(_basis(i) + _basis(j)); rhs.append(360)
for x, v, w in [(143.5, 180, 4), (74.5, 90, 1), (192, 270, 1)]: rows.append(w * _basis(x)); rhs.append(w * v)
for k in range(1, len(KN) - 1):
    r = np.zeros(len(KN)); r[k - 1:k + 2] = [1, -2, 1]; rows.append(r * 3 / (KN[1] - KN[0]) * 10); rhs.append(0)
kv = np.linalg.lstsq(np.array(rows), np.array(rhs), rcond=None)[0]
TH = np.array([_basis(i) @ kv for i in range(1, NF + 1)])        # Winkel je Videobild, steigt von ~29° bis ~350°
TE = TH[-1]
print('Winkel: Videobild 143 %.1f°, Ende %.1f°, Lücke vorne %.1f°' % (TH[S0], TE, 2 * (360 - TE)))

# ------------------------------------------------------------------ Hilfen
def gray(a): return cv2.cvtColor(np.clip(a, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
def dis(a, b, fs=1, s=4, patch=12):
    d = cv2.DISOpticalFlow.create(2); d.setFinestScale(fs); d.setPatchSize(patch); d.setPatchStride(max(2, patch // 3))
    d.setVariationalRefinementIterations(10); d.setVariationalRefinementAlpha(40)
    F = d.calc(gray(a), gray(b), None)
    return np.stack([cv2.GaussianBlur(F[..., c], (0, 0), s) for c in range(2)], -1) if s else F
def remap(I, off, border=cv2.BORDER_REPLICATE):
    off = off.astype(np.float32, copy=False)
    return cv2.remap(I, xx + off[..., 0], yy + off[..., 1], cv2.INTER_LINEAR, borderMode=border)
def remap_stack(M, off): return np.stack([remap(m, off, cv2.BORDER_CONSTANT) for m in M])
def mir(a): return np.ascontiguousarray(a[..., ::-1, :] if a.ndim == 3 and a.shape[-1] == 3 else a[..., ::-1])
def skin_warm(f):
    f = cv2.GaussianBlur(f.astype(np.float32), (0, 0), 1)
    return ((f[..., 2] - f[..., 0]) > 8) & (f[..., 2] > 30)

# Hintergrund (Kamera steht): Median über die Bilder an Stellen, die gerade nicht vom Körper verdeckt sind
def _plate(masks):
    P = np.zeros((H, W, 3), np.float32); free = ~masks; cnt = free.sum(0)
    with np.errstate(all='ignore'):
        for c in range(3):
            v = np.where(free, FR[..., c].astype(np.float32), np.nan); P[..., c] = np.nan_to_num(np.nanmedian(v, 0))
    ok = (cnt >= 12).astype(np.float32)
    for c in range(3):
        num = cv2.GaussianBlur(P[..., c] * ok, (0, 0), 12); den = cv2.GaussianBlur(ok, (0, 0), 12)
        P[..., c] = np.where(ok > 0, P[..., c], num / np.maximum(den, 1e-4))
    return P
def figure(f, P, thr=5.5):
    d = np.abs(cv2.GaussianBlur(f.astype(np.float32), (0, 0), 1.5) - P).max(-1)
    m = nd.binary_opening((d > thr) | skin_warm(f), np.ones((3, 3)))
    lab, n = nd.label(m)
    if n > 1:                                                  # große Teile behalten (dunkle Shorts trennen manchmal Ober- und Unterkörper)
        sz = nd.sum(m, lab, range(1, n + 1)); m = np.isin(lab, 1 + np.nonzero(sz >= 0.1 * sz.max())[0])
    m = nd.binary_closing(m, np.ones((5, 5)))
    holes = nd.binary_fill_holes(m) & ~m                      # nur kleine Löcher füllen, der Spalt zwischen den Beinen bleibt
    lab, n = nd.label(holes)
    if n: m = m | np.isin(lab, 1 + np.nonzero(nd.sum(holes, lab, range(1, n + 1)) < 300)[0])
    return m
PLATE = _plate(np.stack([nd.binary_dilation(skin_warm(f), iterations=30) for f in FR]))
PLATE = _plate(np.stack([nd.binary_dilation(figure(f, PLATE), iterations=6) for f in FR]))
PLATE_M = mir(PLATE)
# Hintergrund in ganzer Videobreite (außerhalb des Ausschnitts ist nie Körper): liegt im Viewer hinter den Bildern
_full = np.stack([cv2.imread(f'{tmp}/{i:03d}.png') for i in range(1, NF + 1, 4)])
PLATE_FULL = np.median(_full, 0).astype(np.float32); del _full
PLATE_FULL[:, X0:X1] = PLATE

# ------------------------------------------------------------------ Gruppen der Schlüsselbilder
GROUPS = ['Brust', 'Rücken', 'Schultern', 'Bizeps', 'Trizeps', 'Beine', 'Po & Beinbeuger', 'Waden', 'Rumpf']
PO, BEINE = GROUPS.index('Po & Beinbeuger'), GROUPS.index('Beine')
CH = GROUPS + ['shorts', 'frei', 'sonst', 'körper']          # übertragene Kanäle
SH, FREI, SONST, KOERPER = 9, 10, 11, 12
def raster(polys):
    img = Image.new('L', (W * 4, H * 4), 0); d = ImageDraw.Draw(img)
    for p in polys: d.polygon([(x * 4 + 2, y * 4 + 2) for x, y in p], fill=255)
    return np.asarray(img.resize((W, H), Image.BOX), np.float32) / 255
def cloth_cand(img):
    """Mögliche Shorts: dunkel, nicht hautwarm und nicht wie der Hintergrund. Der Hintergrund ist dunkles Petrol (Grün
    und Blau deutlich über Rot, Helligkeit wie im ruhenden Hintergrund), die Shorts sind neutral schwarz bis grau."""
    f = cv2.GaussianBlur(img.astype(np.float32), (0, 0), 1.5)
    lum = f.mean(-1); teal = (f[..., 1] + f[..., 0]) / 2 - f[..., 2]
    bg = (teal > 7.5) & (np.abs(lum - PLATE.mean(-1)) < 6)
    return (lum < 60) & ~skin_warm(img) & ~bg
def key_masks(i):
    M = np.zeros((len(CH), H, W), np.float32)
    for name, polys in KEY[i + 1].items(): M[CH.index(name)] = raster(polys)
    body = nd.binary_closing(figure(FR[i], PLATE) | (cloth_cand(FR[i]) & (M[SH] > 0.5)), np.ones((5, 5)))
    M[SONST] = (body & (M[:9].sum(0) < 0.5)).astype(np.float32)
    M[KOERPER] = body.astype(np.float32)
    return M
KEYS = {k - 1: key_masks(k - 1) for k in KEY}                 # Videoindex -> Kanäle
KI = sorted(KEYS)
assert KI[0] == S0 and KI[-1] == NF - 1

# ------------------------------------------------------------------ Übertragen zwischen den Schlüsselbildern
print('Fluss zwischen Videobildern …')
FWD = [dis(FR[k], FR[k + 1], s=2, patch=8).astype(np.float16) for k in range(S0, NF - 1)]   # Bild k -> k+1
BWD = [dis(FR[k + 1], FR[k], s=2, patch=8).astype(np.float16) for k in range(S0, NF - 1)]   # Bild k+1 -> k
def carry(s, k):
    """Kanäle des Schlüsselbilds k auf Videobild s übertragen (Abbildungen verketten, einmal abtasten)."""
    p = np.zeros((H, W, 2), np.float32)
    if k < s:
        for j in range(s - 1, k - 1, -1): p = p + remap(BWD[j - S0].astype(np.float32), p)
    else:
        for j in range(s, k): p = p + remap(FWD[j - S0].astype(np.float32), p)
    return remap_stack(KEYS[k], p)
def chans(s):
    if s in KEYS: return KEYS[s]
    a = max(k for k in KI if k < s); b = min(k for k in KI if k > s); w = (TH[s] - TH[a]) / (TH[b] - TH[a])
    return (1 - w) * carry(s, a) + w * carry(s, b)

# ------------------------------------------------------------------ Masken eines Bildes fertig machen
def finish(img, C):
    # Shorts aus der Farbe, nahe der übertragenen Form (die Hände davor sind hautwarm und fallen heraus)
    near = nd.binary_dilation(C[SH] > 0.5, iterations=12) & (yy > 280) & (yy < 460)
    cc = nd.binary_opening(cloth_cand(img) & near, np.ones((3, 3)))
    body = nd.binary_closing(figure(img, PLATE) | cc, np.ones((5, 5)))
    body = (body | (nd.binary_fill_holes(body) & (C[KOERPER] > 0.5))) & nd.binary_dilation(C[KOERPER] > 0.3, iterations=12)
    shorts = nd.binary_closing(body & cc, np.ones((5, 5))) & body & ~skin_warm(img)
    holes = nd.binary_fill_holes(shorts) & ~shorts & ~skin_warm(img)      # kleine Lücken im Stoff schließen
    lb, n = nd.label(holes)
    if n: shorts = shorts | np.isin(lb, 1 + np.nonzero(nd.sum(holes, lb, range(1, n + 1)) < 200)[0])
    lb, n = nd.label(shorts)                                   # dunkle Splitter neben den Händen gehören nicht dazu
    if n > 1: shorts = np.isin(lb, 1 + np.nonzero(nd.sum(shorts, lb, range(1, n + 1)) >= 600)[0])
    skin = body & ~shorts
    # Haut: 9 Gruppen + sonstige Haut (Kopf, Hals, Unterarme, Hände, Knie, Füße). Unterarm und Hand ('frei') liegen vor
    # den Muskeln dahinter. Neu sichtbare Stellen am Rand erben die nächste bekannte Klasse.
    L = np.concatenate([C[:9], np.maximum(C[SONST], C[FREI])[None]])
    L = np.stack([cv2.GaussianBlur(l, (0, 0), 1.2) for l in L])
    known = L.sum(0) > 0.2
    idx = nd.distance_transform_edt(~known, return_distances=False, return_indices=True)
    lab = np.argmax(L, 0)[idx[0], idx[1]]
    lab[C[FREI] > 0.5] = 9
    # Hände vor den Shorts sind nie Oberschenkel oder Po
    cols = shorts.any(0)
    top = np.where(cols, shorts.argmax(0), H); bot = np.where(cols, H - 1 - shorts[::-1].argmax(0), -1)
    inside = (yy > top[None, :]) & (yy < bot[None, :] - 4)
    lab[skin & inside & ((lab == BEINE) | (lab == PO))] = 9
    # Unter den Shorts: Oberschenkel und Po, wie eingezeichnet (leuchten durch den Stoff)
    cb, cp = cv2.GaussianBlur(C[BEINE], (0, 0), 1.5), cv2.GaussianBlur(C[PO], (0, 0), 1.5)
    under = np.where((cb >= cp) & (cb > 0.35), BEINE, np.where(cp > 0.35, PO, -1))
    G = np.zeros((9, H, W), np.float32); RAW = []
    for g in range(9):
        m = (lab == g) & skin
        if g in (BEINE, PO): m = m | (shorts & (under == g))
        m = nd.binary_opening(m, np.ones((3, 3)))
        lb, n = nd.label(m)
        if n > 1:
            sz = nd.sum(m, lb, range(1, n + 1)); m = np.isin(lb, 1 + np.nonzero(sz >= 0.0005 * W * H)[0])
        RAW.append(m); G[g] = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2)
    sk = cv2.GaussianBlur(skin.astype(np.float32), (0, 0), 1.2); bd = cv2.GaussianBlur(body.astype(np.float32), (0, 0), 1.2)
    bodys = cv2.GaussianBlur(body.astype(np.float32), (0, 0), 2)
    WM = [cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2) * bodys for m in RAW]
    # Geschützte Haut (Kopf, Hals, Hände, Füße): wird beim Wachsen der Muskeln nicht überdeckt
    WM.append(cv2.GaussianBlur(((lab == 9) & skin).astype(np.float32), (0, 0), 3))
    return G, sk, bd, WM

def mir_masks(R):
    G, sk, bd, WM = R
    return mir(G), mir(sk), mir(bd), [mir(m) for m in WM]
def on_plate(img, alpha, w=1.0):
    """Bild mit gespiegeltem Hintergrund (Anteil w) auf den echten Hintergrund setzen; der Körper (alpha) bleibt."""
    a = cv2.GaussianBlur(alpha.astype(np.float32), (0, 0), 2)[..., None]
    return np.clip(img.astype(np.float32) + (1 - a) * w * (PLATE - PLATE_M) + 0.5, 0, 255).astype(np.uint8)

# ------------------------------------------------------------------ Bildfolge: Bild k bei k · 3,75°, 0° = vorne
SPAN = 2 * (360 - TE)                                          # Lücke vorne: Videobild 240 (TE) bis sein Spiegelbild (360 - TE)
RS = np.arange(S0, NF)
SEQ = []                                                       # je Bild: ('real', Videoindex), ('mir', Videoindex), ('gap', t)
for k in range(N):
    p = k * 360 / N
    a = (p - TE) % 360
    if 0 < a < SPAN: SEQ.append(('gap', a / SPAN))
    elif p >= 180: SEQ.append(('real', int(RS[np.argmin(np.abs(TH[RS] - p))])))
    else: SEQ.append(('mir', int(RS[np.argmin(np.abs(360 - TH[RS] - p))])))
print('Folge:', ' '.join(f'{v + 1}' if s == 'real' else f'm{v + 1}' if s == 'mir' else f'g{v:.2f}' for s, v in SEQ))

# Lücke vorne: Videobild 240 in die Zwischenform zum eigenen Spiegelbild verformen. Passpunkte sind Paare links/rechts
# (Hals, Schultern, Arme, Hände, Taille, Bund, Knie, Waden, Knöchel, Füße) und Punkte auf der Mitte (Kopf, Brustbein,
# Nabel, Schritt): Ein Punkt links im Bild 240 entspricht im Spiegelbild dem gespiegelten Punkt rechts. Dünne
# Platten-Splines verformen, ein geglätteter Fluss gleicht den Rest an. Es wird nur ein Bild verformt (kein Überblenden,
# also keine doppelten Kanten); die Bilder jenseits der Mitte sind die Spiegelbilder der Bilder davor.
PAIRS_LR = [((161.5, 70), (220, 70)), ((169, 117.5), (214, 110)), ((120, 147.5), (255, 151)), ((99, 180), (271, 185)),
            ((78, 250), (293, 250)), ((112, 250), (260, 250)), ((67, 300), (316, 300)), ((96, 300), (280, 300)),
            ((62, 340), (320, 340)), ((82, 340), (300, 340)), ((76, 406), (314, 400)), ((92, 376), (304, 374)),
            ((142.5, 280), (250, 280)), ((140, 311), (245, 311)), ((130, 470), (252.5, 470)), ((177.5, 470), (205, 470)),
            ((119, 540), (245, 540)), ((165, 540), (211, 540)), ((127.5, 630), (240, 630)), ((150, 630), (217.5, 630)),
            ((145, 679), (265, 667.5))]
MIDLINE = [(190, 35), (200, 150), (201, 287.5), (200, 315), (191, 410)]
mp = lambda p: (W - 1 - p[0], p[1])
LA = np.array([a for a, b in PAIRS_LR] + [b for a, b in PAIRS_LR] + MIDLINE, np.float64)
LB = np.array([mp(b) for a, b in PAIRS_LR] + [mp(a) for a, b in PAIRS_LR] + [mp(m) for m in MIDLINE], np.float64)
FIX = np.array([(x, y) for x in (0, 30, 353, 383) for y in range(0, 721, 60)] + [(x, y) for x in range(0, 384, 48) for y in (0, 719)], np.float64)
GRID = np.stack([xx.ravel(), yy.ravel()], 1).astype(np.float64)
def tps(src, dst):
    S = np.vstack([src, FIX]); D = np.vstack([dst, FIX])
    return RBFInterpolator(S, D - S, kernel='thin_plate_spline', smoothing=1.0)(GRID).reshape(H, W, 2).astype(np.float32)
GA = FR[NF - 1]; GB = mir(GA); CA = KEYS[NF - 1]
_GAP = {}
def gap_frame(t):
    """Zwischenbild bei t (0 = Videobild 240, 1 = sein Spiegelbild), für t <= 0,5 aus Bild 240 verformt."""
    if t > 0.5:
        img, R = gap_frame(1 - t); R = mir_masks(R)
        return on_plate(mir(img), R[2] > 0.5), R
    key = round(t, 4)
    if key not in _GAP:
        Pt = (1 - t) * LA + t * LB
        oa, ob = tps(Pt, LA), tps(Pt, LB)
        Aw, Bw = remap(GA, oa), remap(GB, ob)
        rba = dis(Bw, Aw, s=4)
        ma = t * rba; ma = ma + remap(oa, ma)
        C = remap_stack(CA, ma); R = finish(remap(GA, ma), C)
        a = cv2.GaussianBlur(nd.binary_dilation(R[2] > 0.5, iterations=3).astype(np.float32), (0, 0), 1.5)[..., None]
        img = np.clip(remap(GA, ma).astype(np.float32) * a + PLATE * (1 - a) + 0.5, 0, 255).astype(np.uint8)
        _GAP[key] = (img, R)
    return _GAP[key]

# ------------------------------------------------------------------ Bilder und Masken erzeugen
print('Bilder und Masken …')
REAL = {}
def real(s):
    if s not in REAL: REAL[s] = finish(FR[s], chans(s))
    return REAL[s]
IMG, MSK = [], []
for k, (kind, v) in enumerate(SEQ):
    if kind == 'real':
        img, R = FR[v], real(v)
    elif kind == 'mir':
        R = mir_masks(real(v)); img = on_plate(mir(FR[v]), R[2] > 0.5)
    else:
        img, R = gap_frame(v)
    IMG.append(img); MSK.append(R)
    print(f'  {k + 1}/{N}', end='\r')
print()

# ------------------------------------------------------------------ Speichern
def sheet(tiles, cols=COLS):
    h, w = tiles[0].shape[:2]; rows = (len(tiles) + cols - 1) // cols
    S = np.zeros((rows * h, cols * w) + tiles[0].shape[2:], tiles[0].dtype)
    for i, t in enumerate(tiles): S[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w] = t
    return S
def u8(a): return np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8)
def save_png(a, path): Image.fromarray(a).save(path, optimize=True)
RGB = [im[..., ::-1] for im in IMG]
for s in range(N // COLS):
    Image.fromarray(np.concatenate(RGB[s * COLS:(s + 1) * COLS], 1)).save(f'{ASSETS}/turn_base_{s}.webp', quality=86, method=6)
Image.fromarray(np.clip(PLATE_FULL[..., ::-1] + 0.5, 0, 255).astype(np.uint8)).save(f'{ASSETS}/turn_plate.jpg', quality=92)
# Unscharfe Fassung nur aus der Haut gemittelt: am Körperrand und an den Shorts entsteht so kein Hell-Dunkel-Saum,
# wenn der Viewer die Muskelzeichnung verstärkt
def skin_blur(im, sk, s=6.5):
    im = im.astype(np.float32); m = sk[..., None]
    num = cv2.GaussianBlur(im * m, (0, 0), s); den = cv2.GaussianBlur(sk, (0, 0), s)[..., None]
    return np.where(den > 0.03, num / np.maximum(den, 1e-4), cv2.GaussianBlur(im, (0, 0), s))
blur = [cv2.resize(skin_blur(im, sk), (W // 4, H // 4), interpolation=cv2.INTER_AREA) for im, (_, sk, _, _) in zip(RGB, MSK)]
Image.fromarray(sheet([np.clip(b + 0.5, 0, 255).astype(np.uint8) for b in blur])).save(f'{ASSETS}/turn_blur.jpg', quality=90)
half = lambda a: cv2.resize(a, (W // 3, H // 3), interpolation=cv2.INTER_AREA)
for k in range(3):
    save_png(sheet([u8(np.stack([half(G[3 * k + c]) for c in range(3)], -1)) for G, _, _, _ in MSK]), f'{ASSETS}/turn_m{k}.png')
save_png(sheet([u8(np.stack([half(sk), half(bd), np.zeros_like(half(sk))], -1)) for _, sk, bd, _ in MSK]), f'{ASSETS}/turn_m3.png')
grid = lambda a: cv2.resize(a, (DW, DH), interpolation=cv2.INTER_AREA)
WM4 = lambda WM: WM + [WM[9], WM[9]]                          # vierte Kachel: geschützte Haut in allen drei Kanälen
save_png(sheet([u8(np.stack([np.concatenate([grid(WM4(WM)[3 * t + c]) for t in range(4)], 1) for c in range(3)], -1)) for _, _, _, WM in MSK]), f'{ASSETS}/turn_wm.png')
# Fluss zum Nachbarbild (Bild k -> k+1 und zurück), Viertelauflösung, 128 = 0, eine Stufe = 0,5 Pixel
print('Fluss zwischen den Drehbildern …')
FL = []
for k in range(N):
    a, b = IMG[k], IMG[(k + 1) % N]
    fab, fba = dis(a, b, fs=1, s=3), dis(b, a, fs=1, s=3)
    q = lambda F: np.clip(np.round(cv2.resize(F, (W // 4, H // 4), interpolation=cv2.INTER_AREA) * 2 + 128), 0, 255).astype(np.uint8)
    t = np.concatenate([q(fab), q(fba)], 1)
    FL.append(np.concatenate([t, np.full(t.shape[:2] + (1,), 128, np.uint8)], -1))
save_png(sheet(FL), f'{ASSETS}/turn_flow.png')

if VORSCHAU:
    COL = np.array([(255, 80, 80), (80, 160, 255), (255, 200, 0), (0, 220, 120), (200, 0, 255), (255, 120, 0), (0, 255, 255), (255, 0, 150), (160, 255, 60)], np.float32)
    tiles = []
    for img, (G, sk, bd, WM) in zip(RGB, MSK):
        v = img.astype(np.float32) * 0.55
        for g in range(9):
            e = (G[g] > 0.5).astype(np.uint8); v[(e - cv2.erode(e, np.ones((3, 3), np.uint8))) > 0] = COL[g]
        tiles.append(cv2.resize(np.clip(v, 0, 255).astype(np.uint8), (W // 2, H // 2), interpolation=cv2.INTER_AREA))
    tiles = tiles[::2]
    Image.fromarray(sheet(tiles, 12)).save(f'{ASSETS}/prev_turn.png')
print('fertig')
