import base64, numpy as np, cv2, sys
for K in sys.argv[1:]:
    b = base64.b64decode(open(f'beine_b64/k{K}.b64').read().strip())
    open('/tmp/leg.webp', 'wb').write(b); im = cv2.imread('/tmp/leg.webp')
    raw = cv2.imread(f'stufe2_k{K}.jpg'); out = raw.copy()
    reg = out[270:660, 483:803]
    m = im.astype(int).sum(-1) > 15
    reg[m] = im[m]
    cv2.imwrite(f'vorbild/beine_k{K}.png', out)
    cv2.imwrite(f'chk{K}.jpg', np.hstack([raw[270:660, 483:803], out[270:660, 483:803]]))
    print(K, im.shape, m.mean().round(3))
