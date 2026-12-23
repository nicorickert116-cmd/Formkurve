"""Schritt 2: Pose + freie, glatte Verformung in der Ruhelage gemeinsam an Umrisse und (robust) verfolgte Hautpunkte."""
import numpy as np, torch, cv2, math, sys, time, cam, scipy.sparse as sp, scipy.sparse.linalg as spl
from scipy.spatial import cKDTree
from body import *; from rast import rast
src=open('fit1.py').read(); exec(src.split("def zeros")[0].split("from body import *; from rast import rast")[1])
import argparse; ap=argparse.ArgumentParser(); ap.add_argument('--sym',type=int,default=1); ap.add_argument('--n',type=int,default=400); ap.add_argument('--ini',default='w/fit1.npz'); ap.add_argument('--out',default='w/fit2.npz'); ap.add_argument('--bend',type=float,default=6.); ap.add_argument('--tr',type=float,default=.4); ap.add_argument('--lam',type=float,default=40.); a_=ap.parse_args()
f=np.load(a_.ini); nb=len(order); nv=len(P0)
mir=[bi[b[:-2]+('_r' if b.endswith('_l') else '_l')] if b[-2:] in('_l','_r') else i for i,b in enumerate(order)]
finger=[i for i,b in enumerate(order) if any(x in b for x in('index','middle','ring','pinky','thumb'))]
lsm=torch.ones(nb,dtype=torch.float64); lsm[[i for i,b in enumerate(order) if b=='Root' or i in finger or 'ball' in b]]=0
E=np.unique(np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1),axis=0)
A_=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(nv,nv)).tocsr(); dg=np.asarray(A_.sum(1)).ravel(); Lp=(sp.diags(dg)-A_).tocsr(); LN=(sp.diags(1/dg)@Lp).tocoo()
chol=spl.splu((sp.eye(nv)+a_.lam*Lp).tocsc())
class Solve(torch.autograd.Function):
    @staticmethod
    def forward(ctx,u): return t64(chol.solve(u.detach().numpy()))
    @staticmethod
    def backward(ctx,g): return t64(chol.solve(g.numpy()))
LNt=torch.sparse_coo_tensor(np.array(LN.coords),LN.data,LN.shape).coalesce().double()
hand=np.zeros(nv)
for i,b in enumerate(order):
    if 'hand' in b or i in finger or 'ball' in b: hand+=Wn[:,i]
foot=np.zeros(nv)
for i,b in enumerate(order):
    if 'foot' in b or 'ball' in b: foot+=Wn[:,i]
stiff=t64(1+hand*60+np.clip(foot-hand,0,1)*40)[:,None]
sole=np.nonzero((P0[:,1]<P0[:,1].min()+.22)&(foot>.9))[0]; sole_t=torch.tensor(sole); print('Sohle',len(sole))
p={k:t64(f[k].copy()).requires_grad_(True) for k in ('rot','ls','w','trans','logs','th','dxy')}
u=(t64(f['u'].copy()) if 'u' in f.files else torch.zeros(nv,3,dtype=torch.float64)).requires_grad_(True)
from scipy.spatial import cKDTree as _K
dm,mi=_K(P0).query(P0*[-1,1,1]); mi_t=torch.tensor(mi); flip=t64([-1,1,1]); flipr=t64([1,-1,-1])
if a_.sym:
    with torch.no_grad(): u.copy_((u+u[mi_t]*flip)/2); p['rot'].copy_((p['rot']+p['rot'][mir]*flipr)/2)
rot0=p['rot'].detach().clone(); ls0=p['ls'].detach().clone()
opt=torch.optim.Adam([{'params':[u],'lr':.8},{'params':[p['rot']],'lr':.004},{'params':[p['ls']],'lr':.001},{'params':[p['trans']],'lr':.2},{'params':[p['th']],'lr':.003},{'params':[p['dxy']],'lr':.05}],betas=(.9,.98))
rho=lambda r,s: s*s*(torch.sqrt(1+(r/s)**2)-1); gm=lambda r,s:s*s*r**2/(r**2+s**2)
def shape():
    d=Solve.apply((u+u[mi_t]*flip)/2 if a_.sym else u); ls=(p['ls']+p['ls'][mir])/2*lsm
    X,J=pose(tP0+torch.tensordot(p['w'].detach(),tDD,1)+d/36.45,tJ0+torch.tensordot(p['w'].detach(),tDJ,1),p['rot'],ls,p['trans'],torch.exp(p['logs'].detach())); return X,J,d
EL=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(13,13))
rng=np.random.default_rng(2); t0=time.time()
for it in range(a_.n):
    if it in (int(a_.n*.55),int(a_.n*.8)):
        for g in opt.param_groups: g['lr']*=.35
    ks=np.sort(rng.permutation(96)[:16]); tk=torch.tensor(ks); opt.zero_grad(); X,J,dX=shape(); th,dxy=p['th'],p['dxy']
    q2,z=project(X,th[tk],dxy[tk]); V=torch.cat([q2,z[...,None]],-1).detach().numpy(); I,Bc,Z=rast(V,T)
    La=0.; e1=[]; Aw=15.
    for j,k in enumerate(ks):
        m=(I[j]>=0).astype(np.uint8); c,n=contour(m); g,gn=GT[k]
        idx=I[j][c[:,1],c[:,0]]; bc=Bc[j][c[:,1],c[:,0]]; ok=idx>=0; c,n,idx,bc=c[ok],n[ok],idx[ok],bc[ok]
        tr=torch.tensor(T[idx].astype(np.int64)); b=t64(np.c_[1-bc.sum(1),bc]); q=(q2[j][tr]*b[...,None]).sum(1)+t64(n*.5)
        fm=np.c_[c+.5+n*.5,Aw*n]; fgx=np.c_[g,Aw*gn]
        dd,ig=cKDTree(fgx).query(fm); s=dd<25; dd2,im=cKDTree(fm).query(fgx); s2=dd2<25
        r1=((q-t64(g[ig]))*t64(gn[ig])).sum(1); r2=((q[torch.tensor(im)]-t64(g))*t64(gn)).sum(1)
        La=La+rho(r1[torch.tensor(s)],2.).mean()+rho(r2[torch.tensor(s2)],2.).mean(); e1.append(np.abs(r2.detach().numpy()[s2]).mean())
    La=La/len(ks); Lt=torch.zeros(()); rm=[0,0]
    if a_.tr>0:
        if it%25==0:
            with torch.no_grad(): qq,zz=project(X,th,dxy); VV=torch.cat([qq,zz[...,None]],-1).numpy()
            IA,BA_,ZA=rast(VV,T); ii=np.clip(sx.astype(int),0,[W-1,H-1]); tid=IA[st,ii[:,1],ii[:,0]]; bcA=BA_[st,ii[:,1],ii[:,0]]; tid[st<0]=-1
            zc=np.where(ZA>1e20,9999,ZA).astype(np.float32); jump=np.stack([cv2.dilate(q,EL)-cv2.erode(q,EL) for q in zc]); tid[jump[st,ii[:,1],ii[:,0]]>22]=-1
        sel=np.concatenate([bylist[k] for k in ks]); sel=sel[tid[pid[sel]]>=0]; sel=sel[np.abs((kk[sel]-st[pid[sel]]+48)%96-48)<=12]
        tr=torch.tensor(T[tid[pid[sel]]].astype(np.int64)); bb=bcA[pid[sel]]; b=t64(np.c_[1-bb.sum(1),bb]); x=(X[tr]*b[...,None]).sum(1); jj=np.searchsorted(ks,kk[sel]); kj=torch.tensor(jj)
        al=math.atan((YC-PPY)/F_); phi=BETA-al; hc=F_*math.tan(BETA); sp_,cp=math.sin(phi),math.cos(phi)
        tt=th[tk][kj]; dd_=dxy[tk][kj]; cc,ss=torch.cos(tt),torch.sin(tt); Xr=x[:,0]*cc+x[:,2]*ss; vz=-x[:,0]*ss+x[:,2]*cc-F_; vy=x[:,1]-hc; dep=-vy*sp_-vz*cp
        q=torch.stack([XC+F_*Xr/dep+dd_[:,0],PPY-F_*(vy*cp-vz*sp_)/dep+dd_[:,1]],-1); r=(q-t64(O[sel,2:4])).norm(dim=1)
        qi=q.detach().numpy().astype(int); vis=dep.detach().numpy()<Z[jj,np.clip(qi[:,1],0,H-1),np.clip(qi[:,0],0,W-1)]+6
        r=r[torch.tensor(vis)]; Lt=gm(r,3.).mean(); rm=np.percentile(r.detach().numpy(),[50,90])
    dt=torch.cat([th[1:]-th[:-1],th[:1]+2*math.pi-th[-1:]]); d2=dt-torch.roll(dt,1)
    bend=((torch.sparse.mm(LNt,dX))**2*stiff).sum(1).mean()
    reg=a_.bend*bend+3e-4*(dX**2*stiff).sum(1).mean()+400*(d2**2).mean()+500*th[0]**2+.01*(dxy**2).mean()+20*((p['rot']-rot0)**2).mean()+400*((p['rot']-p['rot'][mir]*flipr)**2).mean()+60*((p['ls']-ls0)**2).mean()+30*(p['rot'][finger]**2).mean()
    fl=.02*((X[sole_t,1]-1.2)**2).mean()+.05*(torch.relu(-X[:,1])**2).sum()/200; (La+a_.tr*Lt+reg+fl).backward(); opt.step()
    if it%50==0 or it==a_.n-1: print(it,f'Umriss {np.mean(e1):.2f}  Spuren {rm[0]:.2f}/{rm[1]:.2f}  bend {bend.item():.4f} |d| {dX.norm(dim=1).mean().item():.2f}/{dX.norm(dim=1).max().item():.1f}  {time.time()-t0:.0f}s',flush=True)
X,J,d=shape(); np.savez(a_.out,X=X.detach().numpy(),J=J.detach().numpy(),u=u.detach().numpy(),**{k:v.detach().numpy() for k,v in p.items()})
