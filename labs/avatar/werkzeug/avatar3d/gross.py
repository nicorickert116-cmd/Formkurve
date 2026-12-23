"""gross.py out spalten "zeit@übung:winkel:muskel:fett[:an]" ... : ganze Figur groß, auf den Körper zugeschnitten"""
import sys,subprocess,cv2,numpy as np,glob,os
out,sp=sys.argv[1],int(sys.argv[2]); a=sys.argv[3:]; [os.remove(f) for f in glob.glob('/tmp/gr_*.png')]; subprocess.run(['python3','-W','ignore','shot5.py','/tmp/gr',*a,'--','390,700,3','--voll']); n=len(glob.glob('/tmp/gr_*.png')); o=[]
for i in range(n):
    im=cv2.imread(f'/tmp/gr_{i}.png'); h,w=im.shape[:2]; o.append(cv2.resize(im[int(h*.10):int(h*.80),int(w*.10):int(w*.90)],None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA))
while len(o)%sp: o.append(o[0]*0)
r=np.vstack([np.hstack(o[i:i+sp]) for i in range(0,len(o),sp)]); f=min(1,2000/r.shape[1]); cv2.imwrite(out,cv2.resize(r,None,fx=f,fy=f,interpolation=cv2.INTER_AREA))
