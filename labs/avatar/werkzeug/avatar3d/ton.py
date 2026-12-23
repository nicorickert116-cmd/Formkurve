"""Tonmodell neben dem Gemini-Bild: python3 ton.py Stufe datei.npz ausgabe k,k,k [x0,y0,x1,y1]"""
import sys,os; s,fn,o_,ks=sys.argv[1:5]; box=[int(a) for a in sys.argv[5].split(',')] if len(sys.argv)>5 else [30,20,410,710]; os.environ['STUFE']=s; sys.argv=['x','w/ph12.npz','w/fl12.npy']
from tex import *
g=np.load(fn); Y=g['X'].astype(np.float64); N=vnorm(Y,T2); o=[]; S=3
for k in map(int,ks.split(',')):
    V=proj_np(Y,g['th'][k:k+1],g['dxy'][k:k+1]).copy(); V[...,:2]*=S; I,Bc,Z=rast(V,T2,720*S,432*S); n=interp(N,T2,I[0],Bc[0])@camR(g['th'][k]).T; n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9
    L=[(-.45,.6,.66,.75),(.8,.25,.55,.3),(0,-.5,.85,.12)]; c=sum(np.clip(n@(np.array(l[:3])/np.linalg.norm(l[:3])),0,1)*l[3] for l in L)+.03; c=np.where(I[0]>=0,np.nan_to_num(c)*235,12).clip(0,255).astype(np.uint8); c=cv2.cvtColor(c,cv2.COLOR_GRAY2BGR)
    x0,y0,x1,y1=box; im=cv2.resize(np.array(IMG[k]),None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC); o+=[im[y0*S:y1*S,x0*S:x1*S],c[y0*S:y1*S,x0*S:x1*S]]
r=np.hstack(o); f=min(1,2400/r.shape[1]); cv2.imwrite(o_,cv2.resize(r,None,fx=f,fy=f,interpolation=cv2.INTER_AREA))
