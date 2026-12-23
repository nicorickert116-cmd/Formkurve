python3 shot3.py /tmp/u 0:0:alle,0:90:alle,0:180:alle,0:315:alle,1.85:0:knie,1.85:50:knie,1.85:90:knie,1.85:150:knie && python3 -c "
import cv2,numpy as np
z=[cv2.imread(f'/tmp/u_{i}.png') for i in range(8)]
cv2.imwrite('/tmp/z.png',np.vstack([np.hstack([z[0][230:830,150:700],z[1][200:800,150:700],z[2][200:800,150:700]]),np.hstack([z[3][560:1160,150:700],z[6][650:1250,100:650],z[7][650:1250,100:650]])]))"
