"""Kopf neu: glatte sternförmige Form (Kugelflächenfunktionen, symmetrisch) nur aus den Umrissen aller Winkel"""
from geo import *; import sys, cam
from scipy.special import sph_harm_y
from scipy.spatial import cKDTree
src=open('fit1.py').read(); M=cam.masks(); H,W=720,432; exec("def contour(m):"+src.split("def contour(m):")[1].split("# Spuren")[0])
f=dict(np.load('w/fit2c.npz')); X=f['Xb'].copy(); th,dxy=f['th'],f['dxy']; hw=S2@Wn[:,bi['head']]; Jh=f['J'][bi['head']]
top=X[:,1].max(); jaw=X[(hw>.9)][:,1].min(); c0=np.array([0,top-62.,X[hw>.95][:,2].mean()]); print('Kopf',top,jaw,Jh,c0)
sel=np.nonzero(hw>.02)[0]; d=X[sel]-c0; r0=np.linalg.norm(d,axis=1); u=d/r0[:,None]; blend=np.clip((hw[sel]-.25)/.6,0,1); blend=blend*blend*(3-2*blend)
def basis(u,L):
    t=np.arccos(np.clip(u[:,1],-1,1)); p=np.arctan2(u[:,0],u[:,2]); return np.stack([sph_harm_y(l,m,t,p).real for l in range(L+1) for m in range(l+1)],1)   # cos(m*phi): links/rechts gleich
L=10; Bm=basis(u,L); lm=np.array([l for l in range(L+1) for m in range(l+1)]); w=np.where(blend>0,.2+blend,0); A=(Bm*w[:,None]).T@Bm+np.diag(1e-3*lm**4*.05+1e-6)*len(u)*1e-2; c=np.linalg.solve(A,(Bm*w[:,None]).T@r0); print('Startabw',np.abs(Bm@c-r0)[blend>.9].mean())
cT=t64(c).requires_grad_(True); BT=t64(Bm); Xt=t64(X); bl=t64(blend); ut=t64(u); r0t=t64(r0); opt=torch.optim.Adam([cT],lr=.15); reg=t64(lm**4.); Pm=t64(cam.pmats(th,dxy,F_,BETA,XC,YC)); st=torch.tensor(sel); cs0=cT.detach().clone(); rng=np.random.default_rng(0)
yl=Jh[1]-5; Tk=T2[(hw[T2]>.02).any(1)]
for it in range(700):
    if it==450: opt.param_groups[0]['lr']=.04
    r=r0t*(1-bl)+(BT@cT)*bl; Xn=Xt.index_put((st,),t64(c0)+ut*r[:,None]); Lc=0; er=[]
    for k in rng.permutation(96)[:8]:
        q=Xn@Pm[k][:,:3].T+Pm[k][:,3]; q2=q[:,:2]/q[:,2:]; V=np.c_[q2.detach().numpy(),q[:,2].detach().numpy()]; I,Bc,Z=rast(V[None],T2); m=(I[0]>=0).astype(np.uint8); m[160:]=0; cc,n=contour(m); g,gn=GT[k]; j=g[:,1]<112+6; g,gn=g[j],gn[j]; j=cc[:,1]<112; cc,n=cc[j],n[j]
        idx=I[0][cc[:,1],cc[:,0]]; bc=Bc[0][cc[:,1],cc[:,0]]; tr=torch.tensor(T2[idx].astype(np.int64)); b=t64(np.c_[1-bc.sum(1),bc]); p=(q2[tr]*b[...,None]).sum(1)+t64(n*.5); dd,ig=cKDTree(np.c_[g,8*gn]).query(np.c_[cc+.5+n*.5,8*n]); s=torch.tensor(dd<14); rr=((p-t64(g[ig]))*t64(gn[ig])).sum(1)[s]; Lc=Lc+(torch.sqrt(1+rr**2)-1).mean(); er.append(rr.detach().abs().mean().item())
    loss=Lc/8+1.2e-6*(reg*cT**2).sum()+0*cs0.sum(); opt.zero_grad(); loss.backward(); opt.step()
    if it%100==0 or it==699: print(it,'Kopfumriss',round(np.mean(er),3))
f['Xb']=Xn.detach().numpy(); f['hw2']=np.where(np.isin(np.arange(len(X)),sel),0,0.); np.savez('w/fit2h.npz',**f)
