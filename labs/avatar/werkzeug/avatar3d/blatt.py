"""blatt.py out spalten "bild1 .. " -- W,H,S : shot5 aufrufen und als ein Blatt speichern"""
import sys,subprocess,cv2,numpy as np,glob,os
out,sp=sys.argv[1],int(sys.argv[2]); a=sys.argv[3:]; [os.remove(f) for f in glob.glob('/tmp/bl_*.png')]; subprocess.run(['python3','-W','ignore','shot5.py','/tmp/bl',*a]); n=len(glob.glob('/tmp/bl_*.png')); I=[cv2.imread(f'/tmp/bl_{i}.png') for i in range(n)]
while len(I)%sp: I.append(np.zeros_like(I[0]))
r=np.vstack([np.hstack(I[i:i+sp]) for i in range(0,len(I),sp)]); f=min(1,2000/r.shape[1]); cv2.imwrite(out,cv2.resize(r,None,fx=f,fy=f,interpolation=cv2.INTER_AREA))
