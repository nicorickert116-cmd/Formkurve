"""Hautmaske je Bild aus dem angepassten Modell: Hose sitzt auf allen Stufen an denselben Netzpunkten. Prüfbild dazu."""
import sys,os; s=sys.argv[1]; fit=sys.argv[2]; os.environ['STUFE']=s; sys.argv=['x','w/ph12.npz','w/fl12.npy']
from tex import *
g=np.load(fit); Y=(g['Xb'] if 'Xb' in g.files else g['X']).astype(np.float64); mv=np.load('w/tex13.npz')['mv']; mv=mv.copy(); X2=np.load('w/ph12.npz')['X']; armw=sum(S2@Wn[:,i] for i,n in enumerate(order) if any(a in n for a in('hand','index','middle','ring','pinky','thumb','lowerarm','upperarm'))); mv[(X2[:,1]<225)|(X2[:,1]>372)|(armw>.3)]=1; BD=np.load(A_+f'BD{s}.npy').astype(np.float32); out=[]; o=[]
sharp=np.clip((mv-.5)*4+.5,0,1)[:,None]
from scipy.ndimage import distance_transform_edt
for k in range(96):
    V=proj_np(Y,g['th'][k:k+1],g['dxy'][k:k+1]); I,Bc,Z=rast(V,T2); m=np.nan_to_num(interp(sharp,T2,I[0],Bc[0])[...,0]); ok=I[0]>=0; ii=distance_transform_edt(~ok,return_distances=False,return_indices=True); m=m[ii[0],ii[1]].astype(np.float32); out.append((cv2.GaussianBlur(m,(0,0),.8)*BD[k]).astype(np.float16))
    if k%12==0:
        im=np.array(IMG[k]).copy(); c,_=cv2.findContours(ok.astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); big=cv2.resize(im,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC); cv2.polylines(big,[a*2+1 for a in c],True,(0,255,0),1); e=((m>.5)&ok).astype(np.uint8); c,_=cv2.findContours(e,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); cv2.polylines(big,[a*2+1 for a in c],True,(0,0,255),1); o.append(big[:,40:824])
np.save(A_+f'SK{s}.npy',np.stack(out)); cv2.imwrite('/tmp/skm.png',cv2.resize(np.vstack([np.hstack(o[:4]),np.hstack(o[4:])]),None,fx=.6,fy=.6,interpolation=cv2.INTER_AREA))
