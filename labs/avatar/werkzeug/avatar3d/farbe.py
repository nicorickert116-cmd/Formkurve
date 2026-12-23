"""Modell mit Haut und Licht neben Gemini: farbe.py Stufe geo tex licht ausgabe k,k [box]"""
import sys,os; s,fn,tn,ln,o_,ks=sys.argv[1:7]; box=[int(a) for a in sys.argv[7].split(',')] if len(sys.argv)>7 else [30,20,410,710]; os.environ['STUFE']=s; sys.argv=['x','w/ph12.npz','w/fl12.npy']
from tex import *
g=np.load(fn); L=np.load(ln); t=np.load(tn); mc,hg=L['mc'],L['hg']; TX,MT=t['tex'],t['mt']; Y=g['X'].astype(np.float64); N=vnorm(Y,T2); o=[]; S=3
def zeich(k):
    V=proj_np(Y,g['th'][k:k+1],g['dxy'][k:k+1]).copy(); V[...,:2]*=S; I,Bc,Z=rast(V,T2,720*S,432*S); I,Bc=I[0],Bc[0]; n=interp(N,T2,I,Bc)@camR(g['th'][k]).T; n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9; vd=cv2.resize(VD.astype(np.float32),None,fx=S,fy=S); n=toview(n,vd); uv=interp(VT2,TU2,I,Bc); y=interp(Y,T2,I,Bc)[...,1]
    mx,my=(uv[...,0]*TS-.5).astype(np.float32),((1-uv[...,1])*TS-.5).astype(np.float32); a=cv2.remap(TX,mx,my,cv2.INTER_LINEAR); m=cv2.remap(MT,mx,my,cv2.INTER_LINEAR); q={'hg':hg}; c=(mclook(mc[0],n)*(m*gainy(q,y,np.ones_like(y)))[...,None]+mclook(mc[1],n)*((1-m)*gainy(q,y,np.zeros_like(y)))[...,None])*np.exp(a)
    return np.where((I>=0)[...,None],np.nan_to_num(c)*255,12).clip(0,255).astype(np.uint8)
for k in map(int,ks.split(',')):
    x0,y0,x1,y1=box; im=cv2.resize(np.array(IMG[k]),None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC); c=zeich(k); o+=[im[y0*S:y1*S,x0*S:x1*S],c[y0*S:y1*S,x0*S:x1*S]]
r=np.hstack(o); f=min(1,2400/r.shape[1]); cv2.imwrite(o_,cv2.resize(r,None,fx=f,fy=f,interpolation=cv2.INTER_AREA))
