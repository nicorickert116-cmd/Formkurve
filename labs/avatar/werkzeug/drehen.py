"""Baut aus Nicos Gemini-Drehvideo (werkzeug/quelle/drehung.mp4) die 360°-Ansicht des Avatar-Labors.
   turn_base_0..11.webp 96 Bilder (je 8 nebeneinander, 384 x 720), Schritt 3,75°, Bild 0 = vorne
   turn_blur.jpg        unscharfe Fassung (96 x 180 je Bild, Raster 8 x 12)
   turn_m0..m3.png      Masken wie bei den Einzelbildern (128 x 240 je Bild, Raster 8 x 12)
   turn_wm.png          Verformungsmasken (je Bild 4 Kacheln 80 x 150 nebeneinander: 9 Gruppen, dann geschützte Haut)
   turn_flow.png        Bewegung zum nächsten Bild für das flüssige Drehen (je Bild 2 x 96 x 180, Raster 8 x 12)
   turn_plate.jpg       ruhender Studiohintergrund in ganzer Videobreite (1280 x 720), liegt hinter dem Ausschnitt
Ablauf: Winkel je Videobild bestimmen, Farbdrift des Videos ausgleichen, die Lücke vorne (Video endet etwa 40° vor dem Startbild) mit Zwischenbildern
aus Passpunkten füllen, Muskelmasken der Einzelansichten (masken.py) auf Schlüsselbilder legen und über den
optischen Fluss auf alle Bilder übertragen.
Vorher masken.py laufen lassen (die Masken der Ansichten schräg, Seite und hinten sind die Vorlage).
Aufruf: python3 drehen.py <assets-Ordner> [--vorschau]   (benötigt numpy, scipy, pillow, opencv-python-headless, ffmpeg)"""
import os, subprocess, sys, tempfile, warnings
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.interpolate import RBFInterpolator

ASSETS = sys.argv[1]
VORSCHAU = '--vorschau' in sys.argv
VIDEO = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'quelle', 'drehung.mp4')
N = 96                         # Bilder für 360°
X0, X1 = 448, 832              # Ausschnitt um die Drehachse (x = 639,5 = Bildmitte)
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
print('Winkel: Start %.1f°, Ende %.1f°, Lücke %.1f°' % (TH[0], TH[-1], 360 + TH[0] - TH[-1]))

# ------------------------------------------------------------------ Hilfen
def gray(a): return cv2.cvtColor(np.clip(a, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
def dis(a, b, fs=1, s=4, patch=12):
    d = cv2.DISOpticalFlow.create(2); d.setFinestScale(fs); d.setPatchSize(patch); d.setPatchStride(max(2, patch // 3))
    d.setVariationalRefinementIterations(10); d.setVariationalRefinementAlpha(40)
    F = d.calc(gray(a), gray(b), None)
    return np.stack([cv2.GaussianBlur(F[..., c], (0, 0), s) for c in range(2)], -1) if s else F
def lnorm(a, s=6):
    """Bild ohne Helligkeitsverlauf (lokaler Kontrast): Abgleich unabhängig von der Lichtrichtung."""
    g = gray(a).astype(np.float32); d = g - cv2.GaussianBlur(g, (0, 0), s); sd = np.sqrt(cv2.GaussianBlur(d * d, (0, 0), s)) + 4
    return np.clip(128 + 40 * d / sd, 0, 255).astype(np.uint8)
def dis_n(a, b, fs=1, s=4):
    d = cv2.DISOpticalFlow.create(2); d.setFinestScale(fs); d.setPatchSize(12); d.setPatchStride(4)
    d.setVariationalRefinementIterations(10); d.setVariationalRefinementAlpha(40)
    F = d.calc(lnorm(a), lnorm(b), None)
    return np.stack([cv2.GaussianBlur(F[..., c], (0, 0), s) for c in range(2)], -1)
def remap(I, off, border=cv2.BORDER_REPLICATE):
    off = off.astype(np.float32, copy=False)
    return cv2.remap(I, xx + off[..., 0], yy + off[..., 1], cv2.INTER_LINEAR, borderMode=border)
def remap_stack(M, off): return np.stack([remap(m, off, cv2.BORDER_CONSTANT) for m in M])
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
# Hintergrund in ganzer Videobreite (außerhalb des Ausschnitts ist nie Körper): liegt im Viewer hinter den Bildern
_full = np.stack([cv2.imread(f'{tmp}/{i:03d}.png') for i in range(1, NF + 1, 4)])
PLATE_FULL = np.median(_full, 0).astype(np.float32); del _full
PLATE_FULL[:, X0:X1] = PLATE

# ------------------------------------------------------------------ Farbdrift
# Gemini lässt die Figur im Lauf des Videos heller und blasser werden (Anfang und Ende stehen beide fast vorne,
# unterscheiden sich aber deutlich). Ausgleich als gleichmäßiger Verlauf über das Video: Anfang und Ende treffen sich
# in der Mitte, jedes Bild ändert sich um höchstens die Hälfte.
def _skin_med(f): return np.array([np.median(f[..., c][skin_warm(f)]) for c in range(3)], np.float32)
DRIFT = np.mean([_skin_med(f) for f in FR[-5:]], 0) / np.mean([_skin_med(f) for f in FR[:5]], 0)
FIG = [cv2.GaussianBlur(figure(f, PLATE).astype(np.float32), (0, 0), 1.5) for f in FR]
for s in range(NF):
    g = DRIFT ** (0.5 - s / (NF - 1)); a = FIG[s][..., None]
    FR[s] = np.clip(FR[s].astype(np.float32) * (1 + (g - 1) * a) + 0.5, 0, 255).astype(np.uint8)
print('Farbdrift (B, G, R):', np.round(DRIFT, 3))

# ------------------------------------------------------------------ Lücke vorne: Zwischenbilder aus Passpunkten
# Videobild 240 (≈350°) und Videobild 1 (≈29°), Punkte (x, y) im Ausschnitt: Kopf, Hals, Schultern, Arme, Hände,
# Rumpf, Nabel, Bund, Knie, Waden, Knöchel, Zehen. Dünne Platten-Splines verformen beide Bilder in die Zwischenform,
# ein geglätteter optischer Fluss gleicht den Rest an.
LM = [((190, 35), (188.5, 34)), ((161.5, 70), (155, 70)), ((220, 70), (221, 70)), ((169, 117.5), (173.5, 115)), ((214, 110), (218.5, 120)),
      ((120, 147.5), (161, 147.5)), ((99, 180), (133.5, 180)), ((255, 151), (256, 137.5)), ((271, 185), (276, 185)),
      ((78, 250), (112.8, 250)), ((112, 250), (138.8, 250)), ((260, 250), (254.8, 250)), ((293, 250), (295.6, 250)),
      ((62, 340), (74.8, 340)), ((82, 340), (96.8, 340)), ((76, 406), (68.8, 394)), ((300, 340), (268.8, 340)), ((320, 340), (294.8, 340)), ((314, 400), (268.8, 396)),
      ((142.5, 280), (143.5, 280)), ((250, 280), (243.5, 280)), ((201, 287.5), (161, 287.5)), ((140, 311), (143.5, 312.5)), ((200, 315), (188.5, 316)), ((245, 311), (246, 307.5)),
      ((135, 370), (136, 370)), ((92, 376), (88.8, 384)), ((304, 374), (248, 368)), ((94, 200), (132.8, 200)), ((134, 200), (142.8, 200)), ((67, 300), (92.8, 300)),
      ((96, 300), (122.8, 300)), ((272, 200), (282.8, 200)), ((280, 300), (266.8, 300)), ((316, 300), (296.8, 300)), ((138, 300), (140.8, 300)), ((250, 330), (246.8, 330)),
      ((130, 470), (133.5, 470)), ((177.5, 470), (186, 470)), ((205, 470), (193.5, 470)), ((252.5, 470), (246, 470)),
      ((119, 540), (151, 540)), ((165, 540), (186, 540)), ((211, 540), (221, 540)), ((245, 540), (263.5, 540)),
      ((127.5, 630), (156, 630)), ((150, 630), (183.5, 630)), ((217.5, 630), (226, 630)), ((240, 630), (248.5, 630)),
      ((145, 679), (111, 665)), ((265, 667.5), (193.5, 680))]
LA = np.array([a for a, b in LM], np.float64); LB = np.array([b for a, b in LM], np.float64)
FIX = np.array([(x, y) for x in (0, 40, 344, 383) for y in range(0, 721, 60)] + [(x, y) for x in range(0, 384, 48) for y in (0, 719)], np.float64)
GRID = np.stack([xx.ravel(), yy.ravel()], 1).astype(np.float64)
def tps(src, dst):
    S = np.vstack([src, FIX]); D = np.vstack([dst, FIX])
    return RBFInterpolator(S, D - S, kernel='thin_plate_spline', smoothing=1.0)(GRID).reshape(H, W, 2).astype(np.float32)
def gap_maps(t):
    """Abbildungen für das Zwischenbild bei t (0 = Bild 240, 1 = Bild 1): je Bild eine Verschiebung zum Abtasten."""
    Pt = (1 - t) * LA + t * LB
    oa, ob = tps(Pt, LA), tps(Pt, LB)
    A, B = remap(FR[-1], oa), remap(FR[0], ob)
    rab, rba = dis(A, B), dis(B, A)
    # Gesamtabbildung: erst Restfluss, dann Spline (x -> x + r(x) -> + o(x + r(x)))
    ra, rb = t * rba, (1 - t) * rab
    return ra + remap(oa, ra), rb + remap(ob, rb)

def gap_frame(t):
    """Zwischenbild der Lücke: ein Nachbarbild allein in die Zwischenform verformen und vor den ruhenden Hintergrund
    setzen. Überblenden beider Bilder ergäbe doppelte, halbdurchsichtige Arme und Kanten; den Wechsel glättet beim
    Drehen die Überblendung entlang der Bewegung im Viewer. Bild 240 trägt weiter als Bild 1 (dessen Hüfte verzieht
    sich bei großer Verformung), deshalb wird erst bei t = 0,72 gewechselt."""
    ma, mb = gap_maps(t)
    tw = 1.0 if t >= 0.72 else 0.0
    src, fg, m = (FR[0], FIG[0], mb) if tw else (FR[-1], FIG[-1], ma)
    fig = remap(src, m).astype(np.float32)
    sil = cv2.GaussianBlur((remap(fg, m, cv2.BORDER_CONSTANT) > 0.5).astype(np.float32), (0, 0), 0.8)[..., None]
    img = np.clip(PLATE * (1 - sil) + fig * sil + 0.5, 0, 255).astype(np.uint8)
    return img, ma, mb, tw

# ------------------------------------------------------------------ Bildfolge festlegen
PHI = (TH[-1] + np.arange(N) * 360 / N)                       # Bild 0 = Videoende (vorne)
SPAN = 360 + TH[0] - TH[-1]
SEQ = []                                                       # je Bild: ('real', Videoindex) oder ('gap', t)
for p in PHI:
    a = p - TH[-1]
    if 0 < a < SPAN:
        t = a / SPAN
        SEQ.append(('real', 0) if t > 0.95 else ('gap', t))
    else:
        q = p % 360; SEQ.append(('real', int(np.argmin(np.abs(TH - q)))))
print('Folge:', ' '.join(f'{s[1]+1}' if s[0] == 'real' else f'g{s[1]:.2f}' for s in SEQ))

# ------------------------------------------------------------------ Masken der Einzelansichten als Schlüsselbilder
GROUPS = ['Brust', 'Rücken', 'Schultern', 'Bizeps', 'Trizeps', 'Beine', 'Po & Beinbeuger', 'Waden', 'Rumpf']
PO, BEINE = GROUPS.index('Po & Beinbeuger'), GROUPS.index('Beine')
def still_img(name, mir):
    im = cv2.resize(cv2.imread(f'{ASSETS}/{name}'), (1280, 720), interpolation=cv2.INTER_AREA)
    return np.ascontiguousarray((im[:, ::-1] if mir else im)[:, X0:X1])
def still_masks(view, mir):
    """22 Kanäle: 9 Gruppen, Haut, Körper, Sonstige Haut (Kopf, Hände, Füße), 9 Verformungsmasken; alle im Ausschnitt."""
    ch = []
    for k in range(4):
        m = cv2.imread(f'{ASSETS}/{view}_m{k}.png')[..., ::-1].astype(np.float32) / 255
        ch += [m[..., c] for c in range(3)]
    G = ch[:9]; skin, body = ch[9], ch[10]
    big = lambda a: cv2.resize(a, (1280, 720), interpolation=cv2.INTER_LINEAR)
    G = [big(g) for g in G]; skin = big(skin); body = big(body)
    other = np.clip(skin - sum(G[g] for g in range(9) if g != PO) - G[PO] * skin, 0, 1)
    wm = cv2.imread(f'{ASSETS}/{view}_wm.png')[..., ::-1].astype(np.float32) / 255
    WMs = [big(wm[:, t * 250:(t + 1) * 250, c]) for t in range(3) for c in range(3)]
    out = np.stack(G + [skin, body, other] + WMs)
    if mir: out = out[:, :, ::-1]
    return np.ascontiguousarray(out[:, :, X0:X1])
NCH = 22
KEYS = {}                                                     # Videoindex -> Masken
for idx, view, name, mir in [(1, 'q34', 'q34.webp', False), (67, 'side', 'side.webp', False), (143, 'back', 'back.webp', False),
                             (198, 'side', 'side.webp', True), (223, 'q34', 'q34.webp', True)]:
    S = still_img(name, mir); M = still_masks(view, mir)
    KEYS[idx] = remap_stack(M, dis_n(FR[idx], S))
KI = sorted(KEYS)
STRONG = {1, 67, 143}                                        # direkt aufgelegt (nicht gespiegelt)

# Fluss zwischen aufeinanderfolgenden Videobildern
print('Fluss zwischen Videobildern …')
FWD = [dis(FR[k], FR[k + 1], fs=1, s=2, patch=8).astype(np.float16) for k in range(NF - 1)]    # Bild k -> k+1
BWD = [dis(FR[k + 1], FR[k], fs=1, s=2, patch=8).astype(np.float16) for k in range(NF - 1)]    # Bild k+1 -> k
def carry(s, k):
    """Masken des Schlüsselbilds k auf Videobild s übertragen (Abbildungen verketten, einmal abtasten)."""
    p = np.zeros((H, W, 2), np.float32)
    if k < s:
        for j in range(s - 1, k - 1, -1): p = p + remap(BWD[j].astype(np.float32), p)
    else:
        for j in range(s, k): p = p + remap(FWD[j].astype(np.float32), p)
    return remap_stack(KEYS[k], p)
_PM = {}
def prop_masks(s):
    if s not in (0, NF - 1): return _prop(s)
    if s not in _PM: _PM[s] = _prop(s)          # Enden der Lücke werden mehrfach gebraucht
    return _PM[s]
def _prop(s):
    if s in KEYS: return KEYS[s]
    lo = [k for k in KI if k < s]; hi = [k for k in KI if k > s]
    if not lo: return carry(s, hi[0])
    if not hi: return carry(s, lo[-1])
    a, b = lo[-1], hi[0]; w = (TH[s] - TH[a]) / (TH[b] - TH[a])
    # Zwischen zwei direkt aufgelegten Ansichten mischen. Gespiegelte Schlüsselbilder passen weniger genau (Gemini dreht
    # nicht exakt symmetrisch): dort gilt das nähere Schlüsselbild allein, sonst entstehen Mischformen.
    if a in STRONG and b in STRONG or a not in STRONG and b not in STRONG:
        return (1 - w) * carry(s, a) + w * carry(s, b)
    return carry(s, a if (w < 0.85 if a in STRONG else w < 0.15) else b)

# ------------------------------------------------------------------ Masken eines Bildes fertig machen
def cloth_cand(img):
    """Mögliche Shorts: dunkel, nicht hautwarm und nicht wie der Hintergrund. Der Hintergrund ist dunkles Petrol (Grün
    und Blau deutlich über Rot, Helligkeit wie im ruhenden Hintergrund), die Shorts sind neutral schwarz bis grau."""
    f = cv2.GaussianBlur(img.astype(np.float32), (0, 0), 1.5)
    lum = f.mean(-1); teal = (f[..., 1] + f[..., 0]) / 2 - f[..., 2]
    bg = (teal > 7.5) & (np.abs(lum - PLATE.mean(-1)) < 6)
    return (lum < 60) & ~skin_warm(img) & ~bg
def finish(img, M):
    shorts_p = np.clip(M[10] - M[9], 0, 1) > 0.45
    # Die schwarzen Shorts heben sich kaum vom dunklen Hintergrund ab: Farbe entscheidet, nahe der übertragenen Form.
    # Wo in der Vorlage die Hand vor den Shorts lag, fehlt diese Form; dort zählt der Bereich der Hand mit.
    ys = np.nonzero(shorts_p)[0]
    band = (yy >= np.percentile(ys, 2)) & (yy <= np.percentile(ys, 98)) if len(ys) else np.zeros((H, W), bool)
    near = nd.binary_dilation(shorts_p | ((M[11] > 0.3) & band), iterations=10)
    cc = nd.binary_opening(cloth_cand(img) & near, np.ones((3, 3)))
    body = nd.binary_closing(figure(img, PLATE) | cc, np.ones((5, 5)))
    body = (body | (nd.binary_fill_holes(body) & (M[10] - M[9] > 0.4))) & nd.binary_dilation(M[10] > 0.3, iterations=12)
    shorts = nd.binary_closing(body & cc, np.ones((5, 5))) & body & ~skin_warm(img)
    holes = nd.binary_fill_holes(shorts) & ~shorts & ~skin_warm(img)      # kleine Lücken im Stoff schließen
    lb, n = nd.label(holes)
    if n: shorts = shorts | np.isin(lb, 1 + np.nonzero(nd.sum(holes, lb, range(1, n + 1)) < 200)[0])
    lb, n = nd.label(shorts)                                   # dunkle Splitter neben den Händen gehören nicht dazu
    if n > 1: shorts = np.isin(lb, 1 + np.nonzero(nd.sum(shorts, lb, range(1, n + 1)) >= 600)[0])
    skin = body & ~shorts
    # Klassen auf der Haut: 9 Gruppen + sonstige Haut; Lücken (neu sichtbar gewordene Stellen) vom nächsten Nachbarn
    C = np.concatenate([M[:9], M[11:12]])
    C[PO] = C[PO] * M[9]
    tot = C.sum(0); known = tot > 0.15
    idx = nd.distance_transform_edt(~known, return_distances=False, return_indices=True)
    lab = np.argmax(C, 0)[idx[0], idx[1]]
    # Unter den Shorts: jede Spalte erbt die Gruppe der Haut direkt unter dem Hosenbein (vorne Beine, hinten Po &
    # Beinbeuger), Lücken vom nächsten Nachbarn. So leuchten die Oberschenkel durch den Stoff. Die Beine reichen nicht bis
    # zum Bund (dort sitzt das Becken), der Po schon.
    under = np.full((H, W), -1, np.int16); carry = np.full(W, -1, np.int16)
    for y in range(H - 1, -1, -1):
        carry = np.where(skin[y], np.where((lab[y] == BEINE) | (lab[y] == PO), lab[y], -1), np.where(shorts[y], carry, -1)).astype(np.int16)
        under[y] = np.where(shorts[y], carry, -1)
    if (under >= 0).any():
        i2 = nd.distance_transform_edt(under < 0, return_distances=False, return_indices=True)
        under = np.where(shorts, under[i2[0], i2[1]], -1)
    ys = np.nonzero(shorts)[0]
    y0, y1 = (np.percentile(ys, 2), np.percentile(ys, 98)) if len(ys) else (0, 1)
    hip = y0 + 0.18 * (y1 - y0)                                  # darüber nichts, bis 0,42 weich auslaufend
    fade = np.clip((yy - hip) / (0.24 * (y1 - y0) + 1), 0, 1); fade = fade * fade * (3 - 2 * fade)
    po_sh = shorts & ((M[PO] > 0.5) | (under == PO))
    G = np.zeros((9, H, W), np.float32)
    for g in range(9):
        m = (lab == g) & skin
        if g == PO: m = m | po_sh
        if g == BEINE: m = m | (shorts & (under == BEINE) & ~po_sh & (yy > hip))
        m = nd.binary_opening(m, np.ones((3, 3)))
        lb, n = nd.label(m)
        if n > 1:
            sz = nd.sum(m, lb, range(1, n + 1)); m = np.isin(lb, 1 + np.nonzero(sz >= 0.0006 * W * H)[0])
        G[g] = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.6)
        if g == BEINE: G[g] = np.where(shorts, G[g] * fade, G[g])
    sk = cv2.GaussianBlur(skin.astype(np.float32), (0, 0), 1.2); bd = cv2.GaussianBlur(body.astype(np.float32), (0, 0), 1.2)
    bodys = cv2.GaussianBlur(body.astype(np.float32), (0, 0), 2)
    WM = [np.clip(M[12 + g], 0, 1) * bodys for g in range(9)]
    # Geschützte Haut (Kopf, Hals, Hände, Füße): wird beim Wachsen der Muskeln nicht überdeckt
    WM.append(cv2.GaussianBlur(((lab == 9) & skin).astype(np.float32), (0, 0), 3))
    return G, sk, bd, WM

# ------------------------------------------------------------------ Bilder und Masken erzeugen
print('Bilder und Masken …')
IMG, MSK = [], []
for k, (kind, v) in enumerate(SEQ):
    if kind == 'real':
        img = FR[v]; M = prop_masks(v)
    else:
        img, ma, mb, tw = gap_frame(v)
        M = (1 - tw) * remap_stack(prop_masks(NF - 1), ma) + tw * remap_stack(prop_masks(0), mb)
    IMG.append(img); MSK.append(finish(img, M))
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
blur = [cv2.resize(cv2.GaussianBlur(im.astype(np.float32), (0, 0), 6.5), (W // 4, H // 4), interpolation=cv2.INTER_AREA) for im in RGB]
Image.fromarray(sheet([np.clip(b, 0, 255).astype(np.uint8) for b in blur])).save(f'{ASSETS}/turn_blur.jpg', quality=90)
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
