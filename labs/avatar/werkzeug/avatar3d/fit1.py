"""Schritt 1: Pose, Knochenlängen, Körperbau und Winkel je Bild gemeinsam an Umrisse + verfolgte Hautpunkte anpassen."""
import numpy as np, torch, cv2, math, sys, time, cam
from scipy.spatial import cKDTree
from body import *; from rast import rast
M=cam.masks(); H,W=M.shape[1:]
def contour(m):
    cs,_=cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
    c=np.concatenate([c[:,0] for c in cs if len(c)>25]); g=cv2.GaussianBlur(m.astype(np.float32),(0,0),2)
    gx=cv2.Sobel(g,cv2.CV_32F,1,0); gy=cv2.Sobel(g,cv2.CV_32F,0,1); n=-np.stack([gx,gy],-1)[c[:,1],c[:,0]]; n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
    return c,n
GT=[]
for k in range(96):
    c,n=contour(M[k]); GT.append((c+.5+n*.5,n))
# Spuren
d=np.load('w/cam.npz'); O=d['obs']; grp=d['grp']
first=np.unique(O[:,0],return_index=True)[1]; S0={int(O[i,0]):(int(O[i,1]),O[i,2:4]) for i in first}
pid=O[:,0].astype(int); kk=O[:,1].astype(int); st=np.array([S0[p][0] if p in S0 else -1 for p in range(len(grp))]); sx=np.array([S0[p][1] if p in S0 else (0,0) for p in range(len(grp))])
dk=np.abs((kk-st[pid]+48)%96-48); keep=(dk>0)&(dk<=20)&(np.random.default_rng(0).random(len(O))<.25); O=O[keep]; pid=pid[keep]; kk=kk[keep]
bylist=[np.nonzero(kk==k)[0] for k in range(96)]
def zeros(*s): return torch.zeros(*s,dtype=torch.float64)
nb=len(order)
p=dict(rot=zeros(nb,3),ls=zeros(nb),w=zeros(len(DN)),trans=t64([0,8.19*36.5,0]),logs=t64(math.log(36.5)),th=t64(d['th'].copy()),dxy=zeros(96,2))
for v in p.values(): v.requires_grad_(True)
finger=[i for i,b in enumerate(order) if any(x in b for x in('index','middle','ring','pinky','thumb'))]
noscale=[i for i,b in enumerate(order) if b=='Root' or i in finger or 'ball' in b]
mir=[bi[b[:-2]+('_r' if b.endswith('_l') else '_l')] if b[-2:] in('_l','_r') else i for i,b in enumerate(order)]
lsmask=torch.ones(nb,dtype=torch.float64); lsmask[noscale]=0
def shape():
    ls=(p['ls']+p['ls'][mir])/2*lsmask
    rest=tP0+torch.tensordot(p['w'],tDD,1); J=tJ0+torch.tensordot(p['w'],tDJ,1)
    return pose(rest,J,p['rot'],ls,p['trans'],torch.exp(p['logs']))
def rho(r,s): return s*s*(torch.sqrt(1+(r/s)**2)-1)
opt=torch.optim.Adam([{'params':[p['rot']],'lr':.012},{'params':[p['ls']],'lr':.004},{'params':[p['w']],'lr':.02},{'params':[p['trans']],'lr':1.},{'params':[p['logs']],'lr':.004},{'params':[p['th']],'lr':.004},{'params':[p['dxy']],'lr':.05}])
anchor=None; rng=np.random.default_rng(1); NIT=int(sys.argv[1]) if len(sys.argv)>1 else 400; t0=time.time()
def anchors(X):
    """Startpunkt jeder Spur auf der Oberfläche"""
    u,z=project(X,p['th'],p['dxy']); V=torch.cat([u,z[...,None]],-1).detach().numpy(); I,Bc,Z=rast(V,T)
    ii=np.clip(sx.astype(int),0,[W-1,H-1]); tid=I[st,ii[:,1],ii[:,0]]; bc=Bc[st,ii[:,1],ii[:,0]]; tid[st<0]=-1
    return tid,bc
for it in range(NIT):
    if it in (int(NIT*.6),int(NIT*.85)):
        for g in opt.param_groups: g['lr']*=.35
    phase=it<60
    ks=np.sort(rng.choice([0,1,2,3,4,92,93,94,95,46,47,48,49,50,22,24,26,70,72,74] if phase else 96,16,replace=False)); tk=torch.tensor(ks)
    opt.zero_grad(); X,J=shape()
    u,z=project(X,p['th'][tk],p['dxy'][tk]); V=torch.cat([u,z[...,None]],-1).detach().numpy(); I,Bc,Z=rast(V,T)
    La=0.;n1=0; Lt=zeros(1)
    A=15.; scl=20. if it<120 else 6.
    e1=[]
    for j,k in enumerate(ks):
        m=(I[j]>=0).astype(np.uint8); c,n=contour(m); g,gn=GT[k]
        idx=I[j][c[:,1],c[:,0]]; bc=Bc[j][c[:,1],c[:,0]]; ok=idx>=0; c,n,idx,bc=c[ok],n[ok],idx[ok],bc[ok]
        tr=torch.tensor(T[idx].astype(np.int64)); b=t64(np.c_[1-bc.sum(1),bc]); q=(u[j][tr]*b[...,None]).sum(1)+t64(n*.5)
        fm=np.c_[c+.5+n*.5,A*n]; fg=np.c_[g,A*gn]
        dd,ig=cKDTree(fg).query(fm); s=dd<60
        r1=((q-t64(g[ig]))*t64(gn[ig])).sum(1)
        dd2,im=cKDTree(fm).query(fg); s2=dd2<60
        r2=((q[torch.tensor(im)]-t64(g))*t64(gn)).sum(1)
        La=La+rho(r1[torch.tensor(s)],scl).mean()+rho(r2[torch.tensor(s2)],scl).mean(); e1.append(np.abs(r2.detach().numpy()).mean())
    La=La/len(ks); loss=La
    if it>=150:
        if it%25==0 or anchor is None: anchor=anchors(X)
        tid,bcA=anchor; sel=np.concatenate([bylist[k] for k in ks]); sel=sel[tid[pid[sel]]>=0]
        tr=torch.tensor(T[tid[pid[sel]]].astype(np.int64)); bb=bcA[pid[sel]]; b=t64(np.c_[1-bb.sum(1),bb]); x=(X[tr]*b[...,None]).sum(1)
        kj=torch.tensor(np.searchsorted(ks,kk[sel]))
        al=math.atan((YC-PPY)/F_); phi=BETA-al; hc=F_*math.tan(BETA); sp,cp=math.sin(phi),math.cos(phi)
        tt=p['th'][tk][kj]; dd_=p['dxy'][tk][kj]; cc,ss=torch.cos(tt),torch.sin(tt)
        Xr=x[:,0]*cc+x[:,2]*ss; vz=-x[:,0]*ss+x[:,2]*cc-F_; vy=x[:,1]-hc; dep=-vy*sp-vz*cp
        q=torch.stack([XC+F_*Xr/dep+dd_[:,0],PPY-F_*(vy*cp-vz*sp)/dep+dd_[:,1]],-1); r=(q-t64(O[sel,2:4])).norm(dim=1)
        vis=dep.detach().numpy()<Z[np.searchsorted(ks,kk[sel]),np.clip(q[:,1].detach().numpy().astype(int),0,H-1),np.clip(q[:,0].detach().numpy().astype(int),0,W-1)]+8
        r=r[torch.tensor(vis)]; Lt=rho(r,3.).mean(); loss=loss+.7*Lt; et=r.median().item()
    rt=p['rot']; symR=rt*t64([1,-1,-1])-rt[mir]
    dt=torch.cat([p['th'][1:]-p['th'][:-1],p['th'][:1]+2*math.pi-p['th'][-1:]]); d2=dt-torch.roll(dt,1)
    reg=2.*(rt**2).sum(1).mean()*3+15*(rt[finger]**2).mean()+4*(symR**2).mean()+30*(p['ls']**2).mean()+.15*(p['w']**2).mean()+ .02*(p['dxy']**2).mean()+400*(d2**2).mean()+500*p['th'][0]**2+50*(rt[0]**2).sum()
    (loss+reg).backward(); opt.step()
    if it%25==0 or it==NIT-1: print(it,f'Umriss {np.mean(e1):.2f}px  Spuren {et if it>=150 else 0:.2f}px  reg {reg.item():.3f} scale {math.exp(p["logs"].item()):.2f} {time.time()-t0:.0f}s',flush=True)
np.savez('w/fit1.npz',**{k:v.detach().numpy() for k,v in p.items()}); print('w',dict(zip(DN,np.round(p['w'].detach().numpy(),2)))); print('ls',{order[i]:round(float(v),2) for i,v in enumerate(p['ls'].detach().numpy()) if abs(v)>.03})
print('th-Abw',np.round(np.rad2deg(p['th'].detach().numpy())-np.arange(96)*3.75,1)[::4],'dxy max',np.abs(p['dxy'].detach().numpy()).max(0))
