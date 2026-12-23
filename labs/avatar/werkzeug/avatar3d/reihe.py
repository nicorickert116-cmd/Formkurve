"""Lauf der Übung als Bildfolge: reihe.py seite ex winkel t0 t1 n [muskel fett] -> /tmp/a.png"""
import sys,subprocess,cv2,numpy as np
SE,ex,w,t0,t1,n=sys.argv[1:7]; n=int(n); mf=sys.argv[7:9] if len(sys.argv)>8 else ['50','35']; sp=int(sys.argv[9]) if len(sys.argv)>9 else min(n,6)
q=[f"avatar.set({{reset:1,muscle:{mf[0]},fat:{mf[1]}}});avatar.lauf({t},{w},'{ex}')" for t in np.linspace(float(t0),float(t1),n)]
subprocess.run(['python3','/tmp/zwei.py',SE,'390,700,2',*q]); I=[cv2.imread(f'/tmp/zw_{i}.png')[60:1330] for i in range(n)]
while len(I)%sp: I.append(I[0]*0)
r=np.vstack([np.hstack(I[i:i+sp]) for i in range(0,len(I),sp)]); f=min(1,2000/r.shape[1]); cv2.imwrite('/tmp/a.png',cv2.resize(r,None,fx=f,fy=f,interpolation=cv2.INTER_AREA))
