python3 shot2.py /tmp/n 0:0,0:50,0:90,0:180,1.85:0,1.85:50,1.85:90,1.85:150,1.2:30,2.4:120 && python3 -c "
import cv2,numpy as np
a=[cv2.imread(f'/tmp/n_{i}.png') for i in range(10)]; cv2.imwrite('/tmp/n.png',cv2.resize(np.vstack([np.hstack(a[:4]),np.hstack(a[4:8])]),None,fx=.55,fy=.55,interpolation=cv2.INTER_AREA))
s=[a[0][520:920,220:680],a[1][520:920,220:680],a[2][520:920,220:680],a[3][520:920,220:680]]; q=[a[4][720:1120,200:660],a[5][720:1120,140:600],a[6][720:1120,120:580],a[7][720:1120,120:580]]
cv2.imwrite('/tmp/z.png',np.vstack([np.hstack(s),np.hstack(q)]))"
