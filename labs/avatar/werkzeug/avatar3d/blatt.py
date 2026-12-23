import sys,cv2,numpy as np
v=cv2.VideoCapture(sys.argv[1]); a,e,n,sp=float(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]); f=v.get(cv2.CAP_PROP_FPS); I=[]; F=[]
while 1:
    ok,x=v.read()
    if not ok: break
    F.append(x)
for t in np.linspace(a,e,n): x=F[min(int(t*f),len(F)-1)].copy(); cv2.putText(x,'%.2f'%t,(8,24),0,.7,(200,200,200),1,cv2.LINE_AA); I.append(x)
while len(I)%sp: I.append(I[0]*0)
r=np.vstack([np.hstack(I[i:i+sp]) for i in range(0,len(I),sp)]); g=min(1,2000/r.shape[1]); cv2.imwrite('/tmp/a.png',cv2.resize(r,None,fx=g,fy=g,interpolation=cv2.INTER_AREA))
