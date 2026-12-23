"""Restabweichung Gemini/Modell je Netzpunkt (Median über alle Winkel) und Ergänzung der Haut damit: rest.py Stufe geo tex licht fluss ausgabe"""
import sys,os; s,fn,tn,ln,fl_,o_=sys.argv[1:7]; os.environ['STUFE']=s; sys.argv=['x','w/ph12.npz','w/fl12.npy']
from tex import *; from scipy.ndimage import distance_transform_edt
q=dict(np.load(fn)); L=np.load(ln); q['hg']=L['hg']; mc=L['mc']; t=np.load(tn); TX=t['tex'].copy(); MT=np.ones((TS,TS),np.float32); fl=np.load(fl_,mmap_mode='r'); BDm=np.load(A_+f'BD{SX}.npy',mmap_mode='r'); SKm=np.load(A_+f'SK{SX}.npy',mmap_mode='r')
X=q['X'].astype(np.float64); N=vnorm(X,T2); nv=len(X); E=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0); Ad=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(nv,nv)).tocsr(); W=sp.diags(1/np.asarray(Ad.sum(1)).ravel())@Ad
I4,B4=texgeo(X); ok=I4>=0; xs,ys=np.meshgrid(np.arange(432,dtype=np.float32),np.arange(720,dtype=np.float32))
def rm(im,x,y):
    n=len(x); w=1024; h=(n+w-1)//w; mx=np.zeros(h*w,np.float32); my=mx.copy(); mx[:n]=x-.5; my[:n]=y-.5; o=cv2.remap(im,mx.reshape(h,w),my.reshape(h,w),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); return o.reshape(h*w,*o.shape[2:])[:n]
ges=np.zeros((nv,3))
for dg in range(2):
    R=np.full((96,nv,3),np.nan,np.float32)
    for k in range(96):
        c,M=trender(q,mc,TX,MT,k); f=np.array(fl[k]).astype(np.float32); im=cv2.remap(np.array(IMG[k]),xs+f[...,0],ys+f[...,1],cv2.INTER_LINEAR); b=cv2.remap(np.array(BDm[k]).astype(np.float32),xs+f[...,0],ys+f[...,1],cv2.INTER_LINEAR); sk=cv2.remap(np.array(SKm[k]).astype(np.float32),xs+f[...,0],ys+f[...,1],cv2.INTER_LINEAR)
        g=(M&(b>.95)&(sk>.95)).astype(np.float32); g=cv2.erode(g,np.ones((3,3))); lr=(np.log(im.astype(np.float32)+6)-np.log(c.astype(np.float32)+6))*g[...,None]; w=cv2.GaussianBlur(g,(0,0),1.2); lr=cv2.GaussianBlur(lr,(0,0),1.2)/np.maximum(w,1e-3)[...,None]
        V=proj_np(X,q['th'][k:k+1],q['dxy'][k:k+1])[0]; _,_,Z=rast(V[None],T2,bary=False); Z=np.where(Z[0]>1e20,1e5,Z[0]); ix=np.clip(V[:,0].astype(int),1,430); iy=np.clip(V[:,1].astype(int),1,718); n=N@camR(q['th'][k]).T; nz=(n*VD[iy,ix]).sum(1); v=np.nonzero((nz>.28)&(V[:,2]<Z[iy,ix]+3)&(g[iy,ix]>.5))[0]; R[k,v]=rm(lr,V[v,0],V[v,1])
    cnt=np.isfinite(R[...,0]).sum(0); lu=R@np.array([.114,.587,.299],np.float32); med=np.nan_to_num(np.nanmedian(lu,0)); chr_=np.nan_to_num(np.nanmedian(R-lu[...,None],0)); wv=np.clip(cnt/8.,0,1); conf=np.clip((cnt-5)/22.,0,1)
    for _ in range(3): conf=.5*conf+.5*(W@conf)
    r=np.clip(med,-1.1,.3)[:,None]*1.+np.clip(chr_,-.16,.16)*.8; r=r*wv[:,None]; ww=wv.copy()
    for _ in range(3): r=.5*r+.5*(W@r); ww=.5*ww+.5*(W@ww)
    r=r/np.maximum(ww,.35)[:,None]; rg=r*conf[:,None]; cg=conf.copy()
    for _ in range(60): rg=.4*rg+.6*(W@rg); cg=.4*cg+.6*(W@cg)
    rg=rg/np.maximum(cg,.25)[:,None]; r=r*conf[:,None]+rg*(1-conf[:,None])*.7; hn_=np.clip(S2@sum(Wn[:,i] for i,n in enumerate(order) if any(a in n for a in('hand','index','middle','ring','pinky','thumb'))),0,1)[:,None]; rh=r.copy()
    for _ in range(25): rh=.4*rh+.6*(W@rh)
    lh=(rh@np.array([.114,.587,.299]))[:,None]; rh=lh*.6+(rh-lh)*.2; r=r*(1-hn_)+rh*hn_; hd=np.clip(S2@Wn[:,bi['head']],0,1)[:,None]; r=r*(1-.6*hd); fak=.8; ges+=fak*r
    d=np.zeros((TS,TS,3),np.float32); tt=T2[I4[ok]]; bb=np.c_[1-B4[ok].sum(1),B4[ok]]; d[ok]=(r[tt]*bb[...,None]).sum(1); ii=distance_transform_edt(~ok,return_distances=False,return_indices=True); d=d[ii[0],ii[1]]; TX=TX+fak*d
    print(s,'Rest Helligkeit |Median| vorher',np.abs(med[cnt>8]).mean().round(3),'5/95%',np.percentile(med[cnt>8],[5,95]).round(2),flush=True)
np.savez(o_,tex=TX,ges=ges,mt=MT)
