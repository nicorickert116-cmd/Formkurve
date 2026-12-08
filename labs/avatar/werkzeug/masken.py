"""Erzeugt aus den Gemini-Bildern (front.jpg, bench.jpg, back.webp) die Dateien für das Avatar-Labor:
   *_m0..m2.png  Muskelgruppen (je 3 Kanäle, Reihenfolge wie GROUPS), halbe Auflösung
   *_m3.png      R = Haut, G = Körper (Haut + Shorts), B = Leuchten im Original (nur Bank)
   *_blur.jpg    unscharfe Fassung für die Muskeldefinition
   bench_off.jpg Bankdrückbild ohne das rote Leuchten (das Original zeigt es beim Bankdrücken)
Aufruf: python3 masken.py <Ordner mit front.jpg/bench.jpg/back.webp> <Zielordner> [--vorschau]
Benötigt numpy, scipy, pillow. Die Formen (Polygone/Kapseln in Bildpixeln) sind von Hand auf die Bilder gelegt."""
import json, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

SRC, OUT = sys.argv[1], sys.argv[2]
W, H = 2000, 1116                                          # wird je Bild mit set_size gesetzt
GROUPS = ['Brust', 'Rücken', 'Schultern', 'Bizeps', 'Trizeps', 'Beine', 'Po & Beinbeuger', 'Waden', 'Rumpf']
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

def set_size(w, h):
    global W, H, yy, xx
    W, H = w, h; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def poly(pts, feather=8):
    im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=255)
    m = np.asarray(im, np.float32) / 255
    return nd.gaussian_filter(m, feather / 2) if feather else m

def capsule(a, b, r0, r1=None, feather=8, side=None):
    """Weiche Kapsel von a nach b (Radius r0 -> r1). side: (Richtung der Normalen +1/-1, Schwelle) -> Längsteilung."""
    r1 = r0 if r1 is None else r1
    a, b = np.array(a, np.float32), np.array(b, np.float32); d = b - a; L2 = float(d @ d)
    t = np.clip(((xx - a[0]) * d[0] + (yy - a[1]) * d[1]) / L2, 0, 1)
    px, py = a[0] + t * d[0], a[1] + t * d[1]
    dist = np.hypot(xx - px, yy - py); r = r0 + (r1 - r0) * t
    m = 1 - ss(r - feather, r + feather, dist)
    if side is not None:
        out, outer = side                                    # Außenrichtung (Trizeps-Seite), True = äußerer Teil
        n = np.array([-d[1], d[0]]) / np.sqrt(L2)
        if n @ np.array(out, np.float32) < 0: n = -n
        sd = ((xx - px) * n[0] + (yy - py) * n[1]) / np.maximum(r, 1)
        k = ss(-0.15, 0.25, sd)
        m = m * (k if outer else 1 - k)
    return m

def ellipse(c, rx, ry, feather=8):
    d = np.hypot((xx - c[0]) / rx, (yy - c[1]) / ry)
    return 1 - ss(1 - feather / max(rx, ry), 1 + feather / max(rx, ry), d)

def skin_of(img, extra=None):
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    warm = ss(4, 12, r - b) * ss(22, 48, r)
    return warm

def half(m):
    return np.asarray(Image.fromarray(np.clip(m * 255, 0, 255).astype(np.uint8)).resize((W // 2, H // 2), Image.BOX), np.float32) / 255

def save_rgb(chs, path):
    a = np.stack([np.clip(c * 255 + 0.5, 0, 255).astype(np.uint8) for c in chs], -1)
    Image.fromarray(a).save(path, optimize=True)

def clean(m, thr=0.35):
    """Weiche Maske ohne Sprenkel: schwellen, Löcher schließen, leicht glätten."""
    b = nd.binary_closing(m > thr, structure=np.ones((5, 5)))
    b = nd.binary_opening(nd.binary_fill_holes(b), structure=np.ones((3, 3)))
    return nd.gaussian_filter(b.astype(np.float32), 1.2)

def build(view, img, groups, body, glow=None, cloth=None):
    skin = skin_of(img)
    if cloth is not None: skin = skin * (1 - cloth)          # Shorts sind nie Haut (dunkle Nähte wirken sonst warm)
    # Randlicht (Türkis) am Körperrand gehört dazu: Haut leicht ausdehnen, nur dort, wo Körper ist
    skin = np.maximum(skin, nd.grey_dilation(nd.gaussian_filter(skin, 1.0), size=(5, 5)) * body)
    skin = clean(np.clip(skin, 0, 1))
    body = clean(np.maximum(body, skin))
    # Rangfolge bei Überlappung (sonst entstehen Flächen mit genau 0,5, an denen die Umrisslinie flimmert).
    # Bizeps/Trizeps teilen sich den Oberarm und stehen deshalb auf derselben Stufe.
    order = [['Schultern'], ['Rücken'], ['Waden'], ['Po & Beinbeuger'], ['Beine'], ['Brust'], ['Trizeps', 'Bizeps'], ['Rumpf']]
    raw = {n: np.clip(groups[n], 0, 1) if n in groups else np.zeros((H, W), np.float32) for n in GROUPS}
    acc = np.zeros((H, W), np.float32)
    for level in order:
        for n in level: raw[n] = raw[n] * (1 - np.clip(acc, 0, 1))
        for n in level: acc = acc + raw[n]
    G = np.stack([raw[n] for n in GROUPS])
    tot = np.clip(G.sum(0), 0, 1); P = G ** 4               # Überlappung: stärkere Gruppe gewinnt, Übergang schmal, zusammen höchstens 1
    G = P / np.maximum(P.sum(0), 1e-6) * tot
    # Beine und Po reichen unter die Shorts, alle anderen Gruppen nur auf Haut
    clip = np.stack([body if name in ('Beine', 'Po & Beinbeuger') else skin for name in GROUPS])
    G = np.stack([nd.gaussian_filter(g, 1.6) for g in G * clip])
    hs = [half(g) for g in G]
    save_rgb(hs[0:3], f'{OUT}/{view}_m0.png'); save_rgb(hs[3:6], f'{OUT}/{view}_m1.png'); save_rgb(hs[6:9], f'{OUT}/{view}_m2.png')
    save_rgb([half(skin), half(body), half(glow) if glow is not None else half(np.zeros_like(skin))], f'{OUT}/{view}_m3.png')
    return G, skin

def blur_img(img, path, sigma=7):
    b = np.stack([nd.gaussian_filter(img[..., c], sigma) for c in range(3)], -1)
    Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)).resize((W // 2, H // 2), Image.BILINEAR).save(path, quality=88)

# ------------------------------------------------------------------ Stehend (Bild 1)
f = np.asarray(Image.open(f'{SRC}/front.jpg').convert('RGB'), np.float32)
lum = f @ np.array([.2126, .7152, .0722], np.float32)
clothF = poly([(893, 478), (960, 486), (1040, 480), (1100, 470), (1106, 560), (1104, 668), (1012, 670), (1000, 600), (990, 668), (894, 666), (890, 560)], 4)
shorts = clothF                                   # ganze Shorts (auch dunkle Nähte) gehören zum Körper
skinF = skin_of(f) * (1 - clothF)
bodyF = np.clip(np.maximum(nd.grey_dilation(skinF, size=(5, 5)) * ss(9, 22, lum), shorts), 0, 1)
bodyF *= 1 - ss(990, 1010, yy) * (1 - ss(30, 60, f[..., 0] - f[..., 2]))   # Boden mit Ring nicht mitnehmen
gF = {
    'Brust': poly([(903, 248), (935, 236), (962, 232), (1002, 240), (1048, 228), (1090, 236), (1100, 262), (1100, 300), (1090, 330), (1060, 340), (1003, 347), (950, 350), (915, 345), (902, 325), (898, 290)], 12),
    'Schultern': np.maximum(poly([(898, 236), (910, 250), (906, 290), (904, 330), (892, 352), (868, 348), (862, 320), (866, 280), (880, 250)], 10),
                            poly([(1088, 224), (1112, 230), (1138, 250), (1155, 278), (1162, 310), (1152, 338), (1130, 345), (1112, 325), (1100, 295), (1100, 255)], 10)),
    'Rücken': np.maximum.reduce([
        poly([(962, 196), (960, 216), (930, 228), (900, 238), (912, 244), (950, 236), (972, 230)], 6),
        poly([(1040, 196), (1046, 212), (1080, 220), (1108, 228), (1096, 236), (1060, 232), (1035, 228)], 6),
        poly([(900, 305), (903, 340), (911, 390), (917, 432), (930, 428), (924, 380), (917, 335), (910, 305)], 6),
        poly([(1099, 305), (1090, 340), (1074, 380), (1073, 432), (1087, 428), (1095, 380), (1102, 330)], 6)]),
    'Bizeps': np.maximum(capsule((897, 322), (858, 404), 29, 26, 7, side=((-1, 0), False)),
                         capsule((1122, 318), (1172, 402), 32, 27, 7, side=((1, 0), False))),
    'Trizeps': np.maximum(capsule((897, 322), (858, 404), 29, 26, 7, side=((-1, 0), True)),
                          capsule((1122, 318), (1172, 402), 32, 27, 7, side=((1, 0), True))),
    'Rumpf': poly([(915, 345), (960, 352), (1003, 350), (1060, 344), (1088, 335), (1085, 380), (1080, 430), (1084, 482), (1040, 484), (990, 488), (940, 490), (916, 482), (915, 430), (910, 380)], 10),
    'Beine': np.maximum(capsule((950, 572), (952, 790), 54, 38, 9), capsule((1050, 572), (1068, 795), 52, 40, 9)),
    'Waden': np.maximum(capsule((952, 806), (955, 975), 40, 25, 9), capsule((1066, 810), (1088, 985), 38, 24, 9)),
}
GF, skinFm = build('front', f, gF, bodyF, cloth=clothF)
import os, shutil
if not os.path.exists(f'{OUT}/front.jpg') or not os.path.samefile(f'{SRC}/front.jpg', f'{OUT}/front.jpg'): shutil.copy(f'{SRC}/front.jpg', f'{OUT}/front.jpg')
blur_img(f, f'{OUT}/front_blur.jpg')

# ------------------------------------------------------------------ Bankdrücken (Bild 2)
b = np.asarray(Image.open(f'{SRC}/bench.jpg').convert('RGB'), np.float32)
R, Gc, B = b[..., 0], b[..., 1], b[..., 2]
glowZone = poly([(950, 415), (1205, 415), (1265, 470), (1355, 560), (1355, 655), (1150, 660), (950, 650)], 20)
red = np.clip((0.74 - Gc / np.maximum(R, 1)) / 0.2, 0, 1) * ss(14, 50, R) * glowZone
# Glühen entfernen: Rotanteil auf Hautverhältnis zurück (R/G ≈ 1,29), Grün/Blau bleiben
ratio = 1.29
tgtR = np.minimum(R, Gc * ratio + 4)
w = ss(0.0, 0.35, red) * glowZone
lift = 1 + 0.10 * w                                       # tiefe Rottöne waren dunkel: etwas aufhellen
off = np.stack([R * (1 - w) + tgtR * w, Gc * (1 - w * (1 - lift)), B * (1 - w * (1 - lift))], -1)
lo = off @ np.array([.2126, .7152, .0722], np.float32); lb = b @ np.array([.2126, .7152, .0722], np.float32)
off *= (1 + w * np.clip(0.88 * lb / np.maximum(lo, 1) - 1, 0, 0.6))[..., None]   # Helligkeit tiefroter Stellen halten
off = np.clip(off, 0, 255)
lumB = b @ np.array([.2126, .7152, .0722], np.float32)
head = ellipse((1225, 487), 70, 62, 5)
clothB = poly([(600, 505), (700, 490), (800, 470), (880, 470), (950, 482), (958, 560), (948, 640), (880, 660), (800, 668), (760, 640), (752, 600), (700, 602), (650, 645), (600, 645)], 5)
shortsB = clothB
skinB = skin_of(off) * (1 - clothB)
bodyB = np.clip(np.maximum(nd.grey_dilation(skinB, size=(5, 5)) * ss(9, 22, lumB), shortsB), 0, 1) * (1 - head)
gB = {
    'Brust': poly([(1000, 445), (1040, 437), (1090, 440), (1130, 460), (1165, 490), (1188, 515), (1183, 545), (1168, 575), (1148, 598), (1100, 604), (1050, 598), (1010, 580), (995, 540), (992, 490)], 14),
    'Schultern': poly([(1160, 505), (1185, 515), (1215, 538), (1238, 560), (1232, 588), (1202, 594), (1172, 586), (1157, 556), (1152, 525)], 10),
    'Bizeps': capsule((1200, 575), (1318, 600), 37, 36, 7, side=((0, 1), False)),
    'Trizeps': capsule((1200, 575), (1318, 600), 37, 36, 7, side=((0, 1), True)),
    'Rumpf': poly([(880, 440), (930, 432), (990, 440), (1000, 490), (1005, 540), (1010, 585), (1002, 615), (950, 622), (905, 612), (885, 560), (876, 500)], 12),
    'Rücken': poly([(1005, 596), (1060, 606), (1110, 610), (1158, 604), (1172, 628), (1100, 642), (1020, 634)], 8),
    'Beine': np.maximum(capsule((468, 610), (745, 545), 44, 46, 9), capsule((712, 615), (905, 570), 50, 56, 9)),
    'Po & Beinbeuger': capsule((468, 610), (650, 572), 44, 46, 12, side=((0.2, 1), True)) * (1 - ss(600, 660, xx)),
    'Waden': np.maximum(capsule((478, 672), (521, 925), 50, 31, 9), capsule((728, 690), (757, 1000), 53, 33, 9)),
}
GB, skinBm = build('bench', off, gB, bodyB, glow=w, cloth=clothB)
Image.fromarray(off.astype(np.uint8)).save(f'{OUT}/bench_off.jpg', quality=90)
if not os.path.exists(f'{OUT}/bench.jpg') or not os.path.samefile(f'{SRC}/bench.jpg', f'{OUT}/bench.jpg'): shutil.copy(f'{SRC}/bench.jpg', f'{OUT}/bench.jpg')
blur_img(off, f'{OUT}/bench_blur.jpg')

# ------------------------------------------------------------------ Rückansicht (Bild 3, 1344 x 756, WebP von Gemini)
set_size(1344, 756)
k = np.asarray(Image.open(f'{SRC}/back.webp').convert('RGB'), np.float32)
lumK = k @ np.array([.2126, .7152, .0722], np.float32)
clothK = poly([(603, 319), (672, 322), (744, 318), (746, 400), (745, 458), (684, 460), (674, 432), (668, 432), (662, 460), (601, 460), (601, 400)], 3)
skinK = skin_of(k) * (1 - clothK)
bodyK = np.clip(np.maximum(nd.grey_dilation(skinK, size=(3, 3)) * ss(9, 22, lumK), clothK * ss(6, 14, lumK)), 0, 1)
gK = {
    'Schultern': np.maximum(poly([(578, 152), (602, 147), (611, 170), (607, 199), (593, 210), (577, 201), (571, 176)], 6),
                            poly([(742, 149), (768, 154), (777, 177), (773, 204), (758, 211), (744, 200), (739, 172)], 6)),
    'Rücken': poly([(600, 150), (625, 135), (648, 124), (700, 124), (722, 135), (746, 150), (742, 200), (736, 240), (723, 262), (718, 318),
                    (700, 322), (672, 324), (644, 322), (628, 318), (622, 262), (608, 240), (601, 200)], 6),
    'Rumpf': np.maximum(poly([(604, 256), (624, 262), (630, 320), (610, 320)], 4), poly([(728, 256), (742, 260), (736, 320), (716, 320)], 4)),
    'Trizeps': np.maximum(capsule((584, 196), (552, 272), 23, 21, 5), capsule((760, 196), (789, 272), 23, 21, 5)),
    'Po & Beinbeuger': np.maximum.reduce([
        poly([(600, 328), (672, 330), (672, 418), (640, 428), (602, 422)], 6), poly([(672, 330), (745, 326), (748, 422), (705, 428), (672, 418)], 6),
        capsule((634, 345), (634, 522), 37, 31, 6), capsule((712, 345), (714, 522), 37, 31, 6)]),
    'Waden': np.maximum(capsule((624, 534), (622, 682), 30, 17, 6), capsule((722, 534), (724, 682), 30, 17, 6)),
}
GK, skinKm = build('back', k, gK, bodyK, cloth=clothK)
if not os.path.exists(f'{OUT}/back.webp') or not os.path.samefile(f'{SRC}/back.webp', f'{OUT}/back.webp'): shutil.copy(f'{SRC}/back.webp', f'{OUT}/back.webp')
blur_img(k, f'{OUT}/back_blur.jpg', 4.7)

# ------------------------------------------------------------------ Vorschau
def preview(img, G, path):
    cols = np.array([[1, .2, .2], [.2, .5, 1], [1, .8, .1], [.2, 1, .3], [1, .3, 1], [.1, 1, 1], [1, .5, 0], [.6, .3, 1], [1, 1, 1]], np.float32)
    ov = np.tensordot(G.transpose(1, 2, 0), cols, axes=([2], [0]))
    a = np.clip(G.sum(0), 0, 1)[..., None] * 0.55
    out = img * (1 - a) + ov * 255 * a
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize((img.shape[1] // 2, img.shape[0] // 2)).save(path)
if '--vorschau' in sys.argv: preview(f, GF, f'{OUT}/prev_front.png'); preview(off, GB, f'{OUT}/prev_bench.png'); preview(k, GK, f'{OUT}/prev_back.png')
print('ok')

def crop_prev(img, G, box, path, sc=1.5):
    cols = np.array([[1, .2, .2], [.2, .5, 1], [1, .8, .1], [.2, 1, .3], [1, .3, 1], [.1, 1, 1], [1, .5, 0], [.6, .3, 1], [1, 1, 1]], np.float32)
    ov = np.tensordot(G.transpose(1, 2, 0), cols, axes=([2], [0])); a = np.clip(G.sum(0), 0, 1)[..., None] * 0.5
    out = Image.fromarray(np.clip(img * (1 - a) + ov * 255 * a, 0, 255).astype(np.uint8)).crop(box)
    out.resize((int(out.width * sc), int(out.height * sc))).save(path)
if '--vorschau' in sys.argv: crop_prev(f, GF, (820, 190, 1200, 520), f'{OUT}/prev_f_arms.png')
if '--vorschau' in sys.argv: crop_prev(off, GB, (850, 400, 1360, 680), f'{OUT}/prev_b_torso.png')
if '--vorschau' in sys.argv: crop_prev(off, GB, (400, 480, 960, 1040), f'{OUT}/prev_b_legs.png', 1.0)
if '--vorschau' in sys.argv: crop_prev(k, GK, (500, 100, 850, 740), f'{OUT}/prev_k.png', 1.3)
