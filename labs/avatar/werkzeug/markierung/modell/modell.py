"""Unsichtbares 3D-Modell für die Markierung: Umrisse, Kamera, Hülle und verschmolzene Oberfläche.
Reihenfolge (Arbeitsordner wie in README beschrieben):
  python3 track.py && python3 sfm.py && python3 sfm4.py      # Winkel je Bild aus verfolgten Punkten (grob)
  python3 track2.py && python3 sfm5.py && python3 sfm6.py    # dichte Spuren: Winkel, Versatz, 3D-Punkte
  python3 modell.py                                         # dieses Skript
Danach keys3d.py, lab3d.py (RCD=rc3 MOUT=out3 BOOST=1000), carry.py, mkexport4.py (QU=2 SM=0.8)."""
import os, subprocess, sys
import numpy as np, cv2
from scipy import ndimage as nd
sys.path.insert(0, '.')
WK = '../arbeit/'
for c in ('carve', 'raycast', 'tsdf'):
    if not os.path.exists(c): subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-o', c, c + '.c', '-lm'], check=True)
# Umrisse (und etwas aufgeweitet, damit wackelnde Arme und Beine nicht weggeschnitten werden)
S = (np.load(WK + 'BD.npy', mmap_mode='r') > 0.5).astype(np.uint8)
S.tofile('sil.bin')
k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
np.stack([cv2.dilate(S[i], k3) for i in range(len(S))]).tofile('sil_d3.bin')
import cam
def params(path, tol):
    with open(path, 'w') as f:
        f.write(f'{cam.F} {cam.BETA} {cam.XC} {cam.YC} {cam.XC} {cam.PPY} 1\n')
        f.write(f'-170 170 -40 760 -170 170 2\n{tol} 96\n')
        f.write(' '.join(f'{a:.4f} {d[0]:.3f} {d[1]:.3f}' for a, d in zip(cam.TH, cam.DXY)) + '\n')
# Hülle aus den Umrissen (2-px-Voxel, bis zu 8 Bilder dürfen widersprechen) -> rc3
params('p_hull.txt', 8)
subprocess.run(['./carve', 'sil_d3.bin', 'p_hull.txt', 'g_hull.bin', 'iou_hull.txt'], check=True)
g = np.fromfile('g_hull.bin', np.uint8).reshape(400, 170, 170).astype(np.float32)
nd.gaussian_filter(g, 1.0).astype(np.float32).tofile('field_hull.bin')
os.makedirs('rc3', exist_ok=True)
subprocess.run(['./raycast', 'field_hull.bin', 'p_hull.txt', 'sil.bin', 'rc3'], check=True)
# Verschmolzene Oberfläche aus den Tiefen der Spurpunkte (genauere Bewegung) -> rc4
subprocess.run([sys.executable, 'depth.py'], check=True)
params('p_ts.txt', 8)
subprocess.run(['./tsdf', 'depth.bin', 'sil_d3.bin', 'p_ts.txt', 'field_ts.bin'], check=True)
f = np.fromfile('field_ts.bin', np.float32).reshape(400, 170, 170)
nd.gaussian_filter(f, 1.0).astype(np.float32).tofile('field_ts2.bin')
gs = nd.gaussian_filter(f, 3.0).astype(np.float32)
np.save('grad_ts.npy', np.stack(np.gradient(gs), 0).astype(np.float16))
os.makedirs('rc4', exist_ok=True)
subprocess.run(['./raycast', 'field_ts2.bin', 'p_ts.txt', 'sil.bin', 'rc4'], check=True)
print('Modell fertig')
