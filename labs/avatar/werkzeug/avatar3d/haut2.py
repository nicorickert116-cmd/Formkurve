"""Haut auch unter der alten aufgemalten Hose; schwach gesehene Stellen (Oberschenkel innen) weich auffüllen"""
import sys; sys.argv=['x','w/ph12.npz','w/fl12.npy']
from tex import *; from scipy.ndimage import distance_transform_edt
q=dict(np.load('w/ph12.npz')); t=np.load('w/tex13.npz'); d=np.load('w/t13.npz'); I,Bc=texgeo(q['X']); ok=I>=0; tt=T2[I[ok]]; b=np.c_[1-Bc[ok].sum(1),Bc[ok]]; Y=q['X'][:,1].astype(float)
RH=t['RH'].copy(); E=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0); nv=len(Y); Ad=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(nv,nv)).tocsr(); M=sp.diags(1/np.asarray(Ad.sum(1)).ravel())@Ad
unter=(t['mv']<.98); s=M@(M@(M@unter.astype(float)))>0; 
# Grundton unter der Hose: harmonisch aus Bauch/Rücken und Oberschenkel fortsetzen
import scipy.sparse.linalg as spl
fr=np.nonzero(s)[0]; fx=np.nonzero(~s)[0]; Lp=(sp.eye(nv)-M).tocsr(); RH[fr]=spl.spsolve(Lp[fr][:,fr].tocsc(),-(Lp[fr][:,fx]@RH[fx]))
base=np.zeros((TS,TS,3),np.float32); base[ok]=(RH[tt]*b[...,None]).sum(1); T=t['tex'].copy(); old=np.zeros((TS,TS),np.float32); old[ok]=(s[tt].astype(float)*b).sum(1); old=cv2.GaussianBlur(old,(0,0),6); w=np.clip(old*2.2,0,1)
# Oberschenkel innen: wenig gesehen -> Feinzeichnung ausblenden
sicht=np.clip(d['tw']/.5,0,1)*(d['seen']>.5); thigh=np.zeros((TS,TS),np.float32); yy=(Y[tt]*b).sum(1); th=sum(S2@Wn[:,bi[n]] for n in('thigh_l','thigh_r','calf_l','calf_r')); thigh[ok]=(th[tt]*b).sum(1); lowc=thigh*(1-cv2.GaussianBlur(cv2.erode(sicht.astype(np.float32),np.ones((15,15))),(0,0),12)); w=np.maximum(w,np.clip(lowc*1.6,0,1))[...,None]
T=T*(1-w)+base*w; ii=distance_transform_edt(~ok,return_distances=False,return_indices=True); T=T[ii[0],ii[1]]; np.savez('w/tex14.npz',tex=T,mt=np.ones((TS,TS),np.float32)); cv2.imwrite('/tmp/tex.png',cv2.resize((np.exp(T)*.6*255).clip(0,255).astype(np.uint8),(1024,1024),interpolation=cv2.INTER_AREA))
