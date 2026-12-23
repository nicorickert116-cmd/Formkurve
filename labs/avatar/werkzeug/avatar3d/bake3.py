"""Haut- und Hosentextur aus allen Bildern (Licht herausgerechnet): Grundton aus allen, Feinzeichnung aus den frontalsten Bildern"""
from tex import *; import sys
q=dict(np.load(sys.argv[1])); fl=np.load(sys.argv[2],mmap_mode='r'); L_=np.load(sys.argv[3]); mc=L_['mc']; hg=L_['hg'].mean(2); out=sys.argv[4]; fmax=float(sys.argv[5]) if len(sys.argv)>5 else 7
SKm=np.load(A_+f'SK{SX}.npy',mmap_mode='r'); BDm=np.load(A_+f'BD{SX}.npy',mmap_mode='r')
X=q['X'].astype(np.float64); N=vnorm(X,T2); I,Bc=texgeo(X); ok=I>=0; tt=T2[I[ok]]; b=np.c_[1-Bc[ok].sum(1),Bc[ok]]
P=(X[tt]*b[...,None]).sum(1).astype(np.float32); Nn=(N[tt]*b[...,None]).sum(1); Nn/=np.linalg.norm(Nn,axis=1,keepdims=True); Nn=Nn.astype(np.float32); L=len(P); print('Texel',L)
def rm(im,x,y):
    n=len(x); w=1024; h=(n+w-1)//w; mx=np.zeros(h*w,np.float32); my=mx.copy(); mx[:n]=x-.5; my[:n]=y-.5
    o=cv2.remap(im,mx.reshape(h,w),my.reshape(h,w),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); return o.reshape(h*w,*o.shape[2:])[:n]
skS=np.zeros(L,np.float32); wS=np.zeros(L,np.float32); lowS=np.zeros((L,3),np.float32); lowW=np.zeros(L,np.float32)
K=5; topW=np.zeros((L,K),np.float32); topH=np.zeros((L,K,3),np.float32); topS=np.zeros((L,K),np.float32)
Pm=cam_P=None
import cam; Pm=cam.pmats(q['th'],q['dxy'],F_,BETA,XC,YC)
_h=np.clip(P[:,1]/650*15,0,15); gs=np.exp(np.interp(_h,np.arange(16),hg[0])).astype(np.float32); gh=np.exp(np.interp(_h,np.arange(16),hg[1])).astype(np.float32); MT=np.load(sys.argv[6])['mt'][ok] if len(sys.argv)>6 else None
for k in range(96):
    V=proj_np(X,q['th'][k:k+1],q['dxy'][k:k+1]); _,_,Z=rast(V,T2,bary=False); Z=np.where(Z[0]>1e20,1e5,Z[0]).astype(np.float32); er=cv2.erode(Z,np.ones((5,5))); BI=cv2.distanceTransform((np.array(BDm[k])>.5).astype(np.uint8),cv2.DIST_L2,5)
    h=P@Pm[k][:,:3].T.astype(np.float32)+Pm[k][:,3].astype(np.float32); x,y,z=h[:,0]/h[:,2],h[:,1]/h[:,2],h[:,2]; ix=np.clip(x.astype(int),0,431); iy=np.clip(y.astype(int),0,719)
    n=toview(Nn@camR(q['th'][k]).T.astype(np.float32),VD[iy,ix].astype(np.float32)); nz=n[:,2]
    i=np.nonzero((nz>.2)&(z<Z[iy,ix]+3)&(z-er[iy,ix]<12))[0]
    f=np.array(fl[k]).astype(np.float32); nn=np.linalg.norm(f,axis=-1,keepdims=True); f*=np.minimum(1,fmax/np.maximum(nn,1e-6)); fx=rm(f,x[i],y[i]); px,py=x[i]+fx[:,0],y[i]+fx[:,1]
    bd=rm(BI,px,py); j=bd>2.6; i,px,py=i[j],px[j],py[j]
    im=np.array(IMG[k]).astype(np.float32)/255; sk=np.array(SKm[k]).astype(np.float32)
    s=rm(sk,px,py)
    if MT is not None: j=np.abs(s-MT[i])<.3; i,px,py,s=i[j],px[j],py[j],s[j]
    lit=np.where((s>.5)[:,None],mclook(mc[0],n[i])*gs[i][:,None],mclook(mc[1],n[i])*gh[i][:,None])*np.exp(q['ex'][k]); 
    # Tiefpass des Bildes je Material
    def lp(m): w=m[...,None]; return cv2.GaussianBlur(im*w,(0,0),5)/np.maximum(cv2.GaussianBlur(m,(0,0),5),1e-3)[...,None]
    bdm=np.array(BDm[k]).astype(np.float32); Ls,Lh=lp(sk*bdm),lp((1-sk)*bdm); hp=np.log(im+.02)-np.log(np.where(sk[...,None]>.5,Ls,Lh)+.02)
    c=rm(im,px,py); H=rm(hp.astype(np.float32),px,py); low=np.log(np.clip(c,0,1)+.004)-H-np.log(np.clip(lit,.004,None)); w=np.clip((nz[i]-.2)/.6,0,1)**2
    lowS[i]+=low*w[:,None]; lowW[i]+=w; skS[i]+=s*w; wS[i]+=w
    wt=w**2; mi=topW[i].argmin(1); r=np.arange(len(i)); up=wt>topW[i,mi]; ii,mm=i[up],mi[up]; topW[ii,mm]=wt[up]; topH[ii,mm]=H[up]
W=topW.sum(1); ll=topH.mean(2); med=np.empty(L,np.float32)
o_=np.argsort(ll,1); lw=np.take_along_axis(topW,o_,1); cs_=np.cumsum(lw,1)/np.maximum(W,1e-6)[:,None]; med=np.take_along_axis(np.take_along_axis(ll,o_,1),(cs_<.5).sum(1).clip(0,K-1)[:,None],1); rw=topW*np.exp(-((ll-med)/.09)**2); spread=(np.abs(ll-med)*topW).sum(1)/np.maximum(W,1e-6); hi=(topH*rw[...,None]).sum(1)/np.maximum(rw.sum(1),1e-6)[:,None]; W=W*np.exp(-(spread/.13)**2); lo=lowS/np.maximum(lowW,1e-6)[:,None]; seen=lowW>.05
sk=np.where(seen,skS/np.maximum(wS,1e-6),1)
def img(v,ch=3):
    a=np.zeros((TS,TS)+((ch,) if ch>1 else ()),np.float32); a[ok]=v; return a
np.savez(out,lo=img(lo),hi=img(hi),sk=img(sk,1),seen=img(seen.astype(np.float32),1),ok=ok,tw=img(W,1))
v=np.where(seen[:,None],np.exp(lo+hi),0)*.6; cv2.imwrite('/tmp/tex.png',cv2.resize((img(v)*255).clip(0,255).astype(np.uint8),(1024,1024),interpolation=cv2.INTER_AREA)); cv2.imwrite('/tmp/texs.png',cv2.resize((img(np.where(seen,sk*.8+.2,0),1)*255).astype(np.uint8),(1024,1024),interpolation=cv2.INTER_AREA)); print('gesehen',seen.mean())
