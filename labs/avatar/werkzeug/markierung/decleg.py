"""Gemini-Texturbilder auspacken: beine_b64/k{W}.b64 (Beine, Ausschnitt ab Zeile 270) oder
beine_b64/schultern_k{W}.b64 (Schultern, ab Zeile 80) -> vb/<name>_k{W}.png in voller Bildgröße."""
import base64, numpy as np, cv2, sys
CROP = {'beine': (483, 270), 'schultern': (483, 80)}
for arg in sys.argv[1:]:
    pfx, K = arg.split(':') if ':' in arg else ('beine', arg)
    src = f'beine_b64/k{K}.b64' if pfx == 'beine' else f'beine_b64/{pfx}_k{K}.b64'
    b = base64.b64decode(open(src).read().strip())
    open('/tmp/leg.webp', 'wb').write(b); im = cv2.imread('/tmp/leg.webp')
    raw = cv2.imread(f'stufe2_k{K}.jpg'); out = raw.copy()
    x0, y0 = CROP[pfx]; h, w = im.shape[:2]
    reg = out[y0:y0 + h, x0:x0 + w]
    m = im.astype(int).sum(-1) > 15
    reg[m] = im[m]
    cv2.imwrite(f'vorbild/{pfx}_k{K}.png', out)
    cv2.imwrite(f'chk_{pfx}{K}.jpg', np.hstack([raw[y0:y0 + h, x0:x0 + w], out[y0:y0 + h, x0:x0 + w]]))
    print(pfx, K, im.shape, m.mean().round(3))
