"""Erzeugt aus den Gemini-Bildern (front.jpg, bench.jpg, back.webp, side.webp, q34.webp) die Dateien für das Avatar-Labor:
   *_m0..m2.png  Muskelgruppen (je 3 Kanäle, Reihenfolge wie GROUPS), halbe Auflösung; Po und auf der Bank die
                 Oberschenkel reichen unter die Shorts (dort leuchten sie durch den Stoff)
   *_m3.png      R = Haut, G = Körper (Haut + Shorts), B = Leuchten im Original (nur Bank)
   *_wm.png      Verformungsmasken im Raster 250 x 140 (drei Kacheln mit je drei Gruppen), ganze Muskelform auch unter den Shorts
   *_blur.jpg    unscharfe Fassung für die Muskeldefinition
   bench_off.jpg Bankdrückbild ohne das rote Leuchten (das Original zeigt es beim Bankdrücken)
Aufruf: python3 masken.py <Ordner mit den Bildern> <Zielordner> [--vorschau]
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

def build(view, img, groups, body, glow=None, cloth=None, exclude=None, rim=None, warp_extra=None, under=()):
    skin = skin_of(img)
    if rim is not None: skin = np.maximum(skin, rim)            # helles Randlicht am Körperrand zählt zur Haut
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
    # Der Po reicht unter die Shorts (seine Form zeichnet sich dort ab), alle anderen Gruppen nur auf sichtbare Haut
    clip = np.stack([body if name == 'Po & Beinbeuger' else skin for name in GROUPS])
    # Verformungsmasken (Raster 250 x 140, drei Kacheln nebeneinander): ganze Muskelform auf dem Körper, auch unter den Shorts
    keep = body * (1 - exclude) if exclude is not None else body
    WM = [np.clip(np.maximum(G[gi], (warp_extra or {}).get(n, 0)), 0, 1) * keep for gi, n in enumerate(GROUPS)]
    WM = [np.asarray(Image.fromarray(np.clip(m * 255, 0, 255).astype(np.uint8)).resize((250, 140), Image.BOX), np.float32) / 255 for m in WM]
    save_rgb([np.concatenate([WM[3 * t + c] for t in range(3)], 1) for c in range(3)], f'{OUT}/{view}_wm.png')   # Kachel t: Gruppen 3t..3t+2
    if exclude is not None: clip = clip * (1 - exclude)[None]   # z. B. Hände und Unterarme vor dem Körper
    G = G * clip
    # Gruppen in "under" leuchten auch durch die Shorts (Form wie in der Verformungsmaske), z. B. die Oberschenkel
    for n in under: gi = GROUPS.index(n); G[gi] = np.maximum(G[gi], np.clip(warp_extra[n], 0, 1) * np.clip(body - skin, 0, 1))
    # Splitter entfernen (z. B. ein Rest Shorts neben der Hand): kleine, abgetrennte Stücke einer Gruppe fallen weg
    for gi in range(len(G)):
        lab, n = nd.label(G[gi] > 0.3)
        if n > 1:
            sizes = nd.sum(np.ones_like(G[gi]), lab, range(1, n + 1))
            small = np.isin(lab, 1 + np.nonzero(sizes < 0.0003 * W * H)[0])
            G[gi][nd.binary_dilation(small, iterations=2)] = 0
    G = np.stack([nd.gaussian_filter(np.clip(g, 0, 1), 1.6) for g in G])
    hs = [half(g) for g in G]
    save_rgb(hs[0:3], f'{OUT}/{view}_m0.png'); save_rgb(hs[3:6], f'{OUT}/{view}_m1.png'); save_rgb(hs[6:9], f'{OUT}/{view}_m2.png')
    save_rgb([half(skin), half(body), half(glow) if glow is not None else half(np.zeros_like(skin))], f'{OUT}/{view}_m3.png')
    return G, skin

def blur_img(img, path, sigma=7, skin=None):
    b = np.stack([nd.gaussian_filter(img[..., c], sigma) for c in range(3)], -1)
    if skin is not None:                                    # nur aus Haut mitteln: kein Saum am Körperrand, wenn die Definition steigt
        den = nd.gaussian_filter(skin.astype(np.float32), sigma)[..., None]
        num = np.stack([nd.gaussian_filter(img[..., c] * skin, sigma) for c in range(3)], -1)
        b = np.where(den > 0.03, num / np.maximum(den, 1e-4), b)
    Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)).resize((W // 2, H // 2), Image.BILINEAR).save(path, quality=88)

# ------------------------------------------------------------------ Stehend (Bild 1)
f = np.asarray(Image.open(f'{SRC}/front.jpg').convert('RGB'), np.float32)
lum = f @ np.array([.2126, .7152, .0722], np.float32)
clothF = poly([(893, 478), (960, 486), (1040, 480), (1100, 470), (1106, 560), (1104, 668), (1012, 670), (1000, 600), (990, 668), (894, 666), (890, 560)], 4)
shorts = clothF                                   # ganze Shorts (auch dunkle Nähte) gehören zum Körper
skinF = skin_of(f) * (1 - clothF)
bodyF = np.clip(np.maximum(nd.grey_dilation(skinF, size=(5, 5)) * ss(9, 22, lum), shorts), 0, 1)
bodyF *= 1 - ss(990, 1010, yy) * (1 - ss(30, 60, f[..., 0] - f[..., 2]))   # Boden mit Ring nicht mitnehmen
F3 = 3                                                      # 2000er Bild: etwas weicher als bei 1344
gF = {
    'Brust': poly([(901, 296), (903, 280), (908, 262), (915, 245), (920, 236), (945, 238), (975, 243), (1000, 247), (1025, 240), (1050, 232), (1068, 222), (1072, 240),
                   (1074, 260), (1077, 280), (1086, 292), (1080, 305), (1070, 320), (1055, 333), (1035, 338), (1012, 338), (1000, 333), (985, 339), (960, 342), (940, 342),
                   (920, 338), (908, 328), (903, 312)], F3),
    'Schultern': np.maximum(poly([(884, 250), (892, 243), (903, 237), (918, 233), (915, 245), (908, 262), (903, 280), (901, 296), (893, 304), (882, 306), (875, 300),
                                  (873, 285), (876, 268)], F3),
                            poly([(1068, 222), (1085, 214), (1105, 214), (1125, 222), (1142, 240), (1151, 262), (1153, 285), (1150, 300), (1135, 300), (1115, 296),
                                  (1095, 293), (1086, 292), (1077, 280), (1074, 260), (1072, 240)], F3)),
    'Rücken': np.maximum.reduce([
        poly([(966, 208), (970, 222), (955, 232), (935, 236), (918, 233), (903, 237), (912, 228), (930, 220), (950, 212)], F3),
        poly([(1035, 206), (1050, 212), (1070, 214), (1085, 214), (1068, 222), (1050, 232), (1035, 228), (1031, 218)], F3),
        poly([(903, 312), (908, 328), (915, 342), (918, 370), (918, 400), (921, 425), (912, 425), (908, 395), (905, 360), (902, 330)], F3),
        poly([(1086, 300), (1093, 305), (1104, 330), (1100, 350), (1093, 370), (1085, 395), (1080, 420), (1072, 420), (1076, 395), (1080, 370), (1080, 345), (1080, 318)], F3)]),
    'Bizeps': np.maximum(poly([(884, 304), (901, 302), (900, 320), (899, 341), (896, 358), (893, 375), (889, 390), (858, 389), (867, 362), (877, 331)], F3),
                         poly([(1095, 293), (1115, 296), (1131, 300), (1144, 328), (1157, 355), (1165, 383), (1167, 402), (1150, 404), (1138, 383), (1121, 355),
                               (1104, 328), (1093, 300)], F3)),
    'Trizeps': np.maximum(poly([(874, 303), (884, 304), (877, 331), (867, 362), (858, 389), (841, 388), (846, 375), (852, 362), (859, 346), (865, 331), (869, 318)], F3),
                          poly([(1131, 300), (1152, 300), (1166, 328), (1176, 355), (1180, 383), (1182, 400), (1167, 402), (1165, 383), (1157, 355), (1144, 328)], F3)),
    'Rumpf': poly([(910, 335), (920, 341), (940, 343), (960, 343), (985, 340), (1000, 334), (1012, 339), (1035, 339), (1055, 334), (1072, 322), (1080, 330), (1080, 345),
                   (1080, 370), (1076, 395), (1072, 420), (1075, 450), (1078, 485), (1000, 490), (918, 486), (921, 450), (921, 425), (918, 400), (918, 370), (915, 345)], F3),
    'Beine': np.maximum(poly([(895, 655), (1000, 655), (998, 690), (995, 720), (991, 750), (985, 770), (976, 772), (970, 755), (960, 742), (945, 737), (930, 738),
                              (920, 745), (912, 735), (905, 710), (901, 685)], F3),
                        poly([(1005, 655), (1105, 655), (1102, 690), (1099, 720), (1097, 745), (1090, 752), (1080, 748), (1065, 745), (1050, 748), (1040, 762),
                              (1033, 775), (1024, 770), (1017, 745), (1012, 715), (1008, 690)], F3)),
    'Waden': np.maximum(poly([(919, 800), (950, 795), (980, 800), (988, 830), (988, 860), (983, 893), (972, 920), (962, 945), (940, 948), (931, 920), (926, 880),
                              (921, 840)], F3),
                        poly([(1048, 802), (1075, 798), (1106, 800), (1112, 830), (1112, 860), (1106, 895), (1100, 925), (1095, 948), (1065, 950), (1056, 920),
                              (1050, 880), (1047, 840)], F3)),
}
GF, skinFm = build('front', f, gF, bodyF, cloth=clothF,
                   warp_extra={'Beine': poly([(893, 560), (985, 575), (1000, 610), (1015, 575), (1106, 560), (1106, 668), (893, 668)], 6)})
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
    'Brust': poly([(1035, 430), (1100, 433), (1150, 452), (1182, 478), (1200, 505), (1196, 530), (1160, 528), (1130, 520), (1100, 512), (1070, 500), (1045, 490), (1033, 472)], F3),
    'Schultern': poly([(1196, 510), (1215, 520), (1235, 540), (1240, 560), (1232, 578), (1210, 580), (1190, 570), (1178, 550), (1180, 532), (1196, 530)], F3),
    'Bizeps': poly([(1228, 532), (1260, 540), (1290, 553), (1305, 570), (1300, 592), (1270, 590), (1240, 580), (1222, 575), (1225, 555)], F3),
    'Trizeps': poly([(1222, 575), (1240, 580), (1270, 590), (1300, 592), (1330, 598), (1350, 610), (1345, 638), (1300, 637), (1260, 628), (1230, 618), (1215, 600)], F3),
    'Rumpf': poly([(945, 445), (990, 438), (1035, 430), (1033, 472), (1045, 490), (1070, 500), (1100, 512), (1130, 520), (1160, 528), (1170, 560), (1160, 590), (1120, 600),
                   (1070, 603), (1020, 605), (985, 610), (955, 612), (948, 580), (948, 520)], F3),
    'Rücken': poly([(1005, 603), (1060, 603), (1120, 600), (1160, 590), (1178, 605), (1170, 625), (1120, 640), (1060, 640), (1010, 630)], F3),
    'Beine': np.maximum(poly([(482, 550), (500, 534), (540, 523), (574, 517), (609, 514), (640, 512), (640, 598), (600, 598), (560, 600), (520, 602), (490, 600), (480, 585)], F3),
                        poly([(745, 550), (770, 535), (800, 528), (840, 523), (870, 520), (870, 620), (830, 620), (800, 618), (770, 620), (752, 612), (745, 590)], F3)),
    'Po & Beinbeuger': poly([(480, 600), (520, 602), (560, 600), (600, 598), (640, 598), (640, 660), (600, 656), (560, 650), (520, 646), (495, 642), (482, 630)], F3),
    'Waden': np.maximum(poly([(470, 670), (510, 662), (548, 662), (556, 700), (556, 740), (548, 800), (535, 860), (522, 900), (495, 905), (488, 860), (480, 800), (475, 740),
                              (470, 700)], F3),
                        poly([(705, 708), (740, 700), (765, 703), (790, 725), (805, 760), (809, 808), (800, 860), (791, 895), (780, 940), (770, 975), (745, 978), (735, 940),
                              (722, 890), (712, 840), (706, 790), (703, 740)], F3)),
}
GB, skinBm = build('bench', off, gB, bodyB, glow=w, cloth=clothB, exclude=head, under=('Beine',),
                   warp_extra={'Beine': np.maximum(poly([(609, 514), (700, 495), (760, 500), (745, 560), (640, 598)], 6),
                                                   poly([(745, 550), (800, 505), (950, 480), (955, 560), (870, 620), (752, 612)], 6))})
Image.fromarray(off.astype(np.uint8)).save(f'{OUT}/bench_off.jpg', quality=90)
if not os.path.exists(f'{OUT}/bench.jpg') or not os.path.samefile(f'{SRC}/bench.jpg', f'{OUT}/bench.jpg'): shutil.copy(f'{SRC}/bench.jpg', f'{OUT}/bench.jpg')
blur_img(off, f'{OUT}/bench_blur.jpg', skin=skinBm)

# ------------------------------------------------------------------ Rückansicht (Bild 3, 1344 x 756, WebP von Gemini)
set_size(1344, 756)
F2 = 2                                                      # Kanten folgen den sichtbaren Muskelrillen, deshalb nur wenig weich
k = np.asarray(Image.open(f'{SRC}/back.webp').convert('RGB'), np.float32)
lumK = k @ np.array([.2126, .7152, .0722], np.float32)
clothK = poly([(603, 319), (672, 322), (744, 318), (746, 400), (745, 458), (684, 460), (674, 432), (668, 432), (662, 460), (601, 460), (601, 400)], 3)
skinK = skin_of(k) * (1 - clothK)
bodyK = np.clip(np.maximum(nd.grey_dilation(skinK, size=(3, 3)) * ss(9, 22, lumK), clothK * ss(6, 14, lumK)), 0, 1)
gK = {
    'Schultern': np.maximum(poly([(614, 143), (604, 148), (600, 160), (603, 177), (601, 199), (594, 210), (583, 213), (575, 206), (572, 190), (574, 175), (581, 162), (596, 151)], F2),
                            poly([(733, 145), (745, 150), (762, 162), (771, 177), (774, 192), (770, 206), (760, 213), (750, 210), (742, 199), (740, 177), (742, 160)], F2)),
    'Rücken': poly([(614, 143), (630, 133), (648, 125), (695, 125), (712, 133), (733, 145), (742, 160), (740, 177), (742, 199), (740, 220), (735, 245), (729, 265), (723, 290),
                    (721, 318), (700, 322), (672, 324), (644, 322), (625, 318), (623, 290), (614, 265), (608, 245), (603, 220), (601, 199), (603, 177), (600, 160), (604, 148)], F2),
    'Rumpf': np.maximum(poly([(601, 240), (608, 245), (614, 265), (623, 290), (625, 318), (608, 318), (604, 295), (601, 270)], F2),
                        poly([(742, 240), (735, 245), (729, 265), (723, 290), (721, 318), (738, 318), (741, 295), (743, 270)], F2)),
    'Trizeps': np.maximum(poly([(575, 206), (583, 213), (594, 210), (601, 206), (598, 225), (596, 240), (590, 255), (581, 266), (572, 278), (560, 282), (548, 276), (550, 260),
                                (556, 240), (564, 222)], F2),
                          poly([(746, 206), (750, 210), (760, 213), (770, 206), (776, 215), (786, 235), (794, 255), (797, 272), (787, 280), (777, 277), (768, 262), (756, 245),
                                (751, 230)], F2)),
    'Po & Beinbeuger': np.maximum(
        poly([(603, 330), (672, 332), (674, 380), (673, 430), (668, 450), (662, 452), (660, 470), (656, 495), (652, 515), (640, 522), (625, 524), (610, 520), (605, 500),
              (603, 475), (601, 450), (601, 400), (601, 360)], F2),
        poly([(672, 332), (744, 328), (746, 360), (746, 400), (746, 430), (746, 452), (743, 475), (740, 500), (738, 518), (722, 524), (705, 522), (694, 516), (688, 495),
              (684, 470), (681, 452), (675, 445), (673, 430), (674, 380)], F2)),
    'Waden': np.maximum(poly([(602, 528), (625, 526), (650, 528), (648, 550), (643, 575), (637, 605), (633, 635), (630, 660), (610, 662), (606, 635), (601, 600), (597, 565)], F2),
                        poly([(696, 528), (720, 526), (744, 528), (747, 560), (745, 590), (741, 620), (738, 645), (736, 662), (712, 662), (708, 635), (704, 605), (700, 575)], F2)),
}
GK, skinKm = build('back', k, gK, bodyK, cloth=clothK)
if not os.path.exists(f'{OUT}/back.webp') or not os.path.samefile(f'{SRC}/back.webp', f'{OUT}/back.webp'): shutil.copy(f'{SRC}/back.webp', f'{OUT}/back.webp')
blur_img(k, f'{OUT}/back_blur.jpg', 4.7)

# ------------------------------------------------------------------ Seite (Bild 4, Profil nach links) und schräg vorne (Bild 5), je 1344 x 756
def rim_of(img, cloth, ymax):
    """Körperrand im Gegenlicht: deutlich heller als der gleichmäßige Hintergrund (Helligkeit ~13-17), ohne Shorts und Boden."""
    lum = nd.gaussian_filter(img @ np.array([.2126, .7152, .0722], np.float32), 0.8)
    return clean(ss(20, 30, lum) * (yy < ymax)) * (1 - cloth)

def hands(img, parts):
    """Haut innerhalb der angegebenen Formen (Hände/Unterarme), damit sie keiner Gruppe und nicht den Shorts zugeschlagen wird."""
    return np.clip(np.maximum.reduce([*parts, np.zeros((H, W), np.float32)]) * clean(skin_of(img)), 0, 1)

s4 = np.asarray(Image.open(f'{SRC}/side.webp').convert('RGB'), np.float32)
# Unterarm und Hand liegen vor Bauch und Shorts: gehören zu keiner Gruppe
handS = poly([(678, 258), (690, 262), (702, 268), (706, 276), (694, 294), (683, 320), (672, 347), (674, 362), (673, 425), (652, 431), (625, 421),
              (625, 350), (641, 346), (648, 339), (657, 313), (668, 286)], 2)
clothS = poly([(634, 321), (700, 321), (716, 322), (725, 332), (729, 350), (731, 368), (729, 388), (722, 400), (715, 410), (713, 435), (714, 460), (641, 460), (636, 420), (631, 370)], 3) * (1 - handS)
skinS = skin_of(s4) * (1 - clothS)
bodyS = np.clip(np.maximum(nd.grey_dilation(skinS, size=(3, 3)) * ss(9, 22, s4 @ np.array([.2126, .7152, .0722], np.float32)), clothS), 0, 1)
gS = {
    'Brust': poly([(641, 162), (652, 157), (665, 151), (668, 160), (663, 172), (661, 186), (664, 195), (670, 201), (668, 209), (660, 218), (650, 226), (640, 230),
                   (632, 229), (628, 218), (629, 203), (632, 188), (636, 175)], F2),
    'Schultern': poly([(668, 151), (684, 147), (700, 147), (714, 152), (723, 163), (727, 180), (725, 197), (716, 208), (703, 214), (692, 219), (683, 216), (675, 209),
                       (668, 200), (663, 188), (663, 172)], F2),
    'Bizeps': poly([(675, 210), (683, 216), (692, 219), (696, 226), (693, 240), (690, 255), (687, 268), (683, 276), (676, 278), (672, 268), (671, 250), (671, 232), (671, 218)], F2),
    'Trizeps': poly([(692, 219), (703, 214), (716, 208), (719, 220), (718, 240), (717, 258), (714, 270), (708, 279), (698, 281), (688, 278), (683, 276), (687, 268), (690, 255),
                     (693, 240), (696, 226)], F2),
    'Rücken': np.maximum(poly([(684, 147), (690, 134), (700, 126), (712, 128), (722, 142), (728, 158), (723, 163), (714, 152), (700, 147)], F2),
                         poly([(723, 163), (729, 170), (732, 185), (733, 210), (732, 235), (729, 260), (725, 285), (721, 305), (719, 322), (704, 322), (706, 305), (710, 292),
                               (714, 280), (717, 262), (718, 240), (718, 215), (720, 200), (725, 197), (727, 180)], F2)),
    'Rumpf': poly([(630, 231), (640, 231), (650, 227), (660, 219), (668, 210), (671, 220), (671, 245), (673, 265), (678, 280), (690, 286), (708, 285), (712, 288), (708, 300),
                   (705, 312), (704, 322), (670, 324), (631, 324), (629, 300), (628, 270), (628, 245)], F2),
    'Beine': poly([(634, 350), (648, 345), (665, 352), (680, 360), (692, 372), (695, 390), (694, 405), (690, 425), (689, 450), (690, 480), (692, 500), (684, 498), (672, 492),
                   (660, 490), (648, 488), (642, 475), (640, 458), (638, 430), (636, 400), (634, 375)], F2),
    'Po & Beinbeuger': poly([(700, 326), (712, 325), (721, 330), (727, 345), (730, 365), (728, 385), (724, 398), (716, 407), (714, 425), (713, 445), (713, 465), (713, 490),
                             (710, 510), (707, 525), (698, 527), (692, 505), (690, 480), (689, 450), (690, 425), (694, 405), (694, 385), (695, 360), (697, 340)], F2),
    'Waden': poly([(690, 530), (700, 528), (708, 527), (714, 540), (719, 560), (720, 585), (717, 610), (712, 635), (709, 655), (700, 657), (695, 640), (692, 615), (688, 590),
                   (686, 560), (686, 540)], F2),
}
GS, _ = build('side', s4, gS, bodyS, cloth=clothS, exclude=handS, rim=rim_of(s4, clothS, 660),
              warp_extra={'Beine': poly([(634, 350), (648, 345), (665, 352), (680, 360), (692, 372), (695, 390), (694, 405), (690, 425), (689, 450), (690, 462),
                                         (640, 462), (636, 420), (634, 380)], 4)})

q4 = np.asarray(Image.open(f'{SRC}/q34.webp').convert('RGB'), np.float32)
handQ = hands(q4, [poly([(526, 343), (574, 343), (577, 422), (526, 422)], 3), poly([(728, 338), (792, 338), (792, 426), (728, 426)], 3)])
clothQ = poly([(607, 322), (672, 333), (730, 318), (734, 380), (734, 456), (675, 459), (672, 432), (668, 457), (609, 456), (605, 400)], 3) * (1 - handQ)
skinQ = skin_of(q4) * (1 - clothQ)
bodyQ = np.clip(np.maximum(nd.grey_dilation(skinQ, size=(3, 3)) * ss(9, 22, q4 @ np.array([.2126, .7152, .0722], np.float32)), clothQ), 0, 1)
gQ = {
    'Brust': poly([(645, 148), (655, 147), (680, 148), (703, 153), (708, 175), (714, 190), (720, 199), (711, 211), (700, 220), (685, 227), (670, 230), (652, 226),
                   (640, 227), (629, 227), (613, 222), (611, 210), (611, 200), (616, 192), (622, 180), (630, 168), (640, 158)], F2),
    'Schultern': np.maximum(poly([(618, 157), (632, 150), (645, 148), (640, 158), (630, 168), (622, 180), (616, 192), (611, 200), (608, 190), (610, 175), (613, 165)], F2),
                            poly([(703, 153), (712, 145), (728, 143), (745, 150), (763, 172), (772, 199), (775, 217), (765, 222), (752, 220), (738, 213), (726, 205),
                                  (720, 199), (714, 190), (708, 175)], F2)),
    'Rücken': np.maximum.reduce([
        poly([(700, 128), (712, 130), (728, 138), (745, 150), (728, 143), (712, 145), (703, 153), (698, 142)], F2),
        poly([(628, 150), (640, 142), (652, 138), (653, 146), (645, 148), (632, 152)], F2),
        poly([(720, 199), (726, 205), (735, 235), (741, 250), (737, 270), (733, 300), (726, 300), (728, 270), (726, 245), (718, 225), (711, 211)], F2)]),
    'Bizeps': np.maximum(poly([(611, 247), (620, 252), (616, 270), (610, 288), (604, 300), (590, 296), (596, 278), (603, 262)], F2),
                         poly([(722, 201), (738, 213), (752, 220), (762, 256), (768, 290), (770, 305), (756, 305), (753, 290), (747, 262), (735, 235)], F2)),
    'Trizeps': np.maximum(poly([(603, 245), (611, 247), (603, 262), (596, 278), (590, 296), (580, 293), (588, 280), (596, 262)], F2),
                          poly([(752, 220), (765, 222), (775, 217), (780, 247), (783, 272), (784, 300), (770, 305), (768, 290), (762, 256)], F2)),
    'Rumpf': poly([(613, 222), (629, 227), (640, 227), (652, 226), (670, 230), (685, 227), (700, 220), (711, 211), (718, 225), (726, 245), (728, 270), (726, 300),
                   (728, 322), (700, 327), (672, 333), (640, 330), (616, 330), (614, 300), (618, 275), (620, 252)], F2),
    'Beine': np.maximum(poly([(605, 445), (672, 445), (670, 470), (667, 495), (664, 512), (657, 518), (650, 505), (640, 498), (628, 500), (621, 505), (615, 488), (611, 465)], F2),
                        poly([(672, 445), (735, 445), (731, 470), (728, 495), (722, 505), (712, 503), (700, 502), (688, 505), (682, 515), (677, 505), (673, 480)], F2)),
    'Waden': np.maximum(poly([(628, 540), (648, 536), (668, 540), (675, 570), (672, 605), (666, 635), (662, 650), (640, 652), (635, 620), (630, 585)], F2),
                        poly([(700, 542), (720, 538), (737, 542), (748, 572), (746, 605), (740, 635), (736, 652), (710, 654), (705, 620), (700, 585)], F2)),
}
GQ, _ = build('q34', q4, gQ, bodyQ, cloth=clothQ, exclude=handQ, rim=rim_of(q4, clothQ, 660),
              warp_extra={'Beine': poly([(607, 380), (665, 395), (672, 430), (680, 395), (733, 380), (733, 457), (607, 457)], 4)})
for n, img, sig in (('side', s4, 4.7), ('q34', q4, 4.7)):
    if not os.path.exists(f'{OUT}/{n}.webp') or not os.path.samefile(f'{SRC}/{n}.webp', f'{OUT}/{n}.webp'): shutil.copy(f'{SRC}/{n}.webp', f'{OUT}/{n}.webp')
    blur_img(img, f'{OUT}/{n}_blur.jpg', sig)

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
if '--vorschau' in sys.argv: crop_prev(s4, GS, (560, 100, 800, 740), f'{OUT}/prev_s.png', 1.3)
if '--vorschau' in sys.argv: crop_prev(q4, GQ, (500, 100, 850, 740), f'{OUT}/prev_q.png', 1.3)
