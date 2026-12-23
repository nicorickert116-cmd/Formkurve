"""Muskeln fest aufs Modell: Bereiche aus den Farbkarten (8 Winkel), Aussehen aus den Gemini-Vorbildern (Licht herausgerechnet)"""
import sys; sys.argv=['x','w/ph12.npz','w/fl12.npy']
from tex import *; import cam,pickle; from scipy.spatial import cKDTree; import scipy.sparse.linalg as spl
G=['Brust','Rücken','Schultern','Bizeps','Trizeps','Beine','Po & Beinbeuger','Waden','Rumpf']; q=dict(np.load('w/ph12.npz')); fl=np.load('w/fl12.npy',mmap_mode='r'); L_=np.load('w/L12f.npz'); mc=L_['mc']; hg=L_['hg'].mean(2); BDm=np.load(A_+'BD.npy',mmap_mode='r')
KA=pickle.load(open('w/karten.pkl','rb')); VB=pickle.load(open(A_+'punkte/vorbilder.pkl','rb')); X=q['X'].astype(np.float64); N=vnorm(X,T2); nv=len(X); Pm=cam.pmats(q['th'],q['dxy'],F_,BETA,XC,YC); Pr=S2@P0; _,mir=cKDTree(Pr).query(Pr*[-1,1,1])
def rm(im,x,y,s=1.):
    n=len(x); w=1024; h=(n+w-1)//w; mx=np.zeros(h*w,np.float32); my=mx.copy(); mx[:n]=x*s-.5; my[:n]=y*s-.5
    o=cv2.remap(im,mx.reshape(h,w),my.reshape(h,w),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); return o.reshape(h*w,*o.shape[2:])[:n]
def sicht(P,Nn,k,nmin=.12,fmax=7):
    """sichtbare Punkte in Bild k: Index, Bildort, Normale im Blick"""
    V=proj_np(X,q['th'][k:k+1],q['dxy'][k:k+1]); _,_,Z=rast(V,T2,bary=False); Z=np.where(Z[0]>1e20,1e5,Z[0]).astype(np.float32); er=cv2.erode(Z,np.ones((3,3)))
    h=P@Pm[k][:,:3].T+Pm[k][:,3]; x,y,z=h[:,0]/h[:,2],h[:,1]/h[:,2],h[:,2]; ix=np.clip(x.astype(int),0,431); iy=np.clip(y.astype(int),0,719); n=toview(Nn@camR(q['th'][k]).T,VD[iy,ix]); i=np.nonzero((n[:,2]>nmin)&(z<Z[iy,ix]+3)&(z-er[iy,ix]<10))[0]
    f=np.array(fl[k]).astype(np.float32); nn=np.linalg.norm(f,axis=-1,keepdims=True); f*=np.minimum(1,fmax/np.maximum(nn,1e-6)); fx=rm(f,x[i],y[i]); return i,x[i]+fx[:,0],y[i]+fx[:,1],n[i]
# --- Bereiche je Netzpunkt
S=np.zeros((nv,10)); Wv=np.zeros(nv)
for k in (0,12,24,36,48,60,72,84):
    i,px,py,n=sicht(X,N,k); w=np.clip((n[:,2]-.12)/.6,0,1)**1.5; sm=0
    for j,g in enumerate(G):
        if k in KA.get(g,{}): m=rm(cv2.GaussianBlur(KA[g][k].astype(np.float32),(0,0),1.2),px,py); S[i,j]+=m*w; sm=sm+m
    S[i,9]+=np.clip(1-sm,0,1)*w; Wv[i]+=w
S=S+S[mir]; Wv=Wv+Wv[mir]; E=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0); Ad=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(nv,nv)).tocsr(); dg=np.asarray(Ad.sum(1)).ravel(); Lp=(sp.diags(dg)-Ad).tocsc()
P_=spl.splu((sp.diags(Wv+1e-3)+.5*Lp).tocsc()).solve(S); lab=P_.argmax(1); print({(G+['frei'])[j]:int((lab==j).sum()) for j in range(10)},'ungesehen',(Wv<.05).mean())
np.savez('w/mbereich.npz',P=P_,lab=lab,Wv=Wv)
if __name__=='__main__':
    C=np.array([(60,60,255),(255,220,60),(0,220,255),(60,220,60),(255,90,60),(90,90,200),(60,160,60),(0,180,255),(255,60,255),(150,170,200)],float); o=[]
    for t in(0,45,90,135,180,225,270,315):
        th=np.radians(t); V=proj_np(X,np.array([th]),np.zeros((1,2))); I,Bc,Z=rast(V,T2); I,Bc=I[0],Bc[0]; p=interp(P_,T2,I,Bc); c=C[p.argmax(-1)]; n=interp(N,T2,I,Bc)@camR(th).T; sh=np.clip(n@np.array([-.35,.5,.79]),0,1)*.7+.3; o.append(np.where((I>=0)[...,None],c*sh[...,None],0)[:,60:372].clip(0,255).astype(np.uint8))
    cv2.imwrite('/tmp/b.png',cv2.resize(np.hstack(o),None,fx=.8,fy=.8))
