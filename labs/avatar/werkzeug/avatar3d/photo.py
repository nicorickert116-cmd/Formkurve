"""Schritt 3: Muskelrelief aus der Schattierung über alle Winkel (Licht steht fest, Körper dreht sich).
Farbe = Albedo(Haut) * Lichtkugel(Normale im Kamerasystem) * Höhenverlauf * Belichtung je Bild. Gelöst: Verschiebung je Punkt, Albedo, Licht."""
from geo import *
import sys, time, argparse, scipy.sparse.linalg as spl, torch.nn.functional as F
ap=argparse.ArgumentParser(); ap.add_argument('--light',default=''); ap.add_argument('--mclr',type=float,default=.006); ap.add_argument('--con',type=float,default=.35); ap.add_argument('--al2',type=float,default=2.); ap.add_argument('--n',type=int,default=500); ap.add_argument('--mcs',type=float,default=2e4); ap.add_argument('--ini',default=''); ap.add_argument('--out',default='w/ph1.npz'); ap.add_argument('--flow',default=''); ap.add_argument('--lam',type=float,default=6.); ap.add_argument('--bend',type=float,default=.6); ap.add_argument('--alb',type=float,default=.25); ap.add_argument('--pw',type=float,default=1.); ap.add_argument('--fit',default='w/fit2h.npz'); A=ap.parse_args()
np.seterr(all='ignore'); t32=lambda a:torch.tensor(np.asarray(a),dtype=torch.float32)
f=np.load(A.fit); th,dxy=f['th'],f['dxy']; Xb=(f['Xb'] if 'Xb' in f.files else S2@f['X']); nv=len(Xb)
SKm=np.load(A_+f'SK{SX}.npy',mmap_mode='r'); BDm=np.load(A_+f'BD{SX}.npy',mmap_mode='r'); Rk=np.stack([camR(t) for t in th]); VD=viewdirs()
E=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0)
Ad=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(nv,nv)).tocsr(); dg=np.asarray(Ad.sum(1)).ravel(); Lp=(sp.diags(dg)-Ad).tocsr(); LN=(sp.diags(1/dg)@Lp).tocoo()
LNt=torch.sparse_coo_tensor(np.array(LN.coords),LN.data.astype(np.float32),LN.shape).coalesce()
ch=spl.splu((sp.eye(nv)+A.lam*Lp).tocsc())
class Solve(torch.autograd.Function):
    @staticmethod
    def forward(c,u): return t32(ch.solve(u.detach().numpy().astype(np.float64)))
    @staticmethod
    def backward(c,g): return t32(ch.solve(g.numpy().astype(np.float64)))
flow=np.load(A.flow,mmap_mode='r') if A.flow else None
BL=[cv2.GaussianBlur(np.array(IMG[k]),(0,0),.7) for k in range(96)]
def rm(im,x,y):
    n=len(x); w=1024; h=(n+w-1)//w; mx=np.zeros(h*w,np.float32); my=mx.copy(); mx[:n]=x-.5; my[:n]=y-.5
    o=cv2.remap(im,mx.reshape(h,w),my.reshape(h,w),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); return o.reshape(h*w,*o.shape[2:])[:n]
def sample(X):
    """je Bild: sichtbare Punkte, Farbe, Haut/Hose, Gewicht"""
    N=vnorm(X,T2); V=proj_np(X,th,dxy); out=[]
    for k in range(96):
        I,Bc,Z=rast(V[k:k+1],T2); Z=np.where(Z[0]>1e20,1e5,Z[0]).astype(np.float32); n=N@Rk[k].T
        x,y,z=V[k].T; ix=np.clip(x.astype(int),1,430); iy=np.clip(y.astype(int),1,718)
        zm=np.minimum.reduce([Z[iy+a,ix+b] for a in(-1,0,1) for b in(-1,0,1)]); zx=np.maximum.reduce([Z[iy+a,ix+b] for a in(-1,0,1) for b in(-1,0,1)])
        vd=VD[iy,ix]; nz=(n*vd).sum(1); vis=(nz>.22)&(z<Z[iy,ix]+3)&(z-zm<9)
        px,py=x.copy(),y.copy()
        if flow is not None: fl=np.array(flow[k]).astype(np.float32); fx=rm(fl,x,y); px+=fx[:,0]; py+=fx[:,1]
        bdy=rm(np.array(BDm[k]).astype(np.float32),px,py); vis&=bdy>.97
        i=np.nonzero(vis)[0]; col=rm(BL[k],px,py)[i].astype(np.float32)/255; sk=rm(np.array(SKm[k]).astype(np.float32),px,py)[i]
        out.append((torch.tensor(i),t32(col),t32(np.clip((nz[i]-.2)/.5,0,1)**A.pw),sk))
    return out
Tt=torch.tensor(T2.astype(np.int64)); Xbt=t32(Xb); Nb=t32(vnorm(Xb,T2)); Rt=t32(Rk)
def normals(X):
    a,b,c=X[Tt[:,0]],X[Tt[:,1]],X[Tt[:,2]]; fn=torch.cross(b-a,c-a,dim=1); n=torch.zeros_like(X); 
    for i in range(3): n=n.index_add(0,Tt[:,i],fn)
    return n/(n.norm(dim=1,keepdim=True)+1e-9)
mc0=[np.load(f'w/mc0_{m}.npy')/255 for m in('haut','hose')]
def fillmc(m):
    w=(m.sum(-1)>0).astype(np.float32); a=m.copy(); 
    for s in (1,2,4,8,16): 
        g=cv2.GaussianBlur(m*w[...,None],(0,0),s); h=cv2.GaussianBlur(w,(0,0),s); r=(a.sum(-1)==0)&(h>.02); a[r]=(g/np.maximum(h,1e-6)[...,None])[r]
    return cv2.GaussianBlur(a,(0,0),6)
if A.ini:
    q=np.load(A.ini); u=t32(q['u']); al=t32(q['al']); mc=t32(q['mc']); gy=t32(q['gy']); ex=t32(q['ex'])
else:
    u=torch.zeros(nv,3); al=torch.zeros(nv,3); mc=t32(np.stack([fillmc(m) for m in mc0])).permute(0,3,1,2); gy=torch.zeros(2,16); ex=torch.zeros(96,3)
if A.light: q=np.load(A.light); mc=t32(q['mc']); gy=t32(q['gy']); ex=t32(q['ex'])
for v in (u,al,mc,gy,ex): v.requires_grad_(True)
hx=t32(np.clip(Xb[:,1]/650*15,0,14.999)); hi=hx.long(); hf=hx-hi
opt=torch.optim.Adam([{'params':[u],'lr':.12},{'params':[al],'lr':.01},{'params':[mc],'lr':A.mclr},{'params':[gy],'lr':.004},{'params':[ex],'lr':.002}],betas=(.9,.97))
def light(n,mat):
    g=torch.stack([n[:,0],-n[:,1]],-1)[None,None]; c=F.grid_sample(mc,g.expand(2,-1,-1,-1),align_corners=False,padding_mode='border')[:,:,0]  # 2,3,N
    return c[0].T*(mat[:,None])+c[1].T*(1-mat[:,None])
src=open('fit1.py').read(); exec(src.split("def contour(m):")[0].split("from body import *; from rast import rast")[1].replace('M=cam.masks()','import cam; M=cam.masks()')+"def contour(m):"+src.split("def contour(m):")[1].split("# Spuren")[0])
from scipy.spatial import cKDTree
def contours(X):
    V=proj_np(X,th,dxy); out=[]
    for k in range(96):
        I,Bc,Z=rast(V[k:k+1],T2); m=(I[0]>=0).astype(np.uint8); c,n=contour(m); g,gn=GT[k]; idx=I[0][c[:,1],c[:,0]]; bc=Bc[0][c[:,1],c[:,0]]; ok=idx>=0; c,n,idx,bc=c[ok],n[ok],idx[ok],bc[ok]
        dd,ig=cKDTree(np.c_[g,15*gn]).query(np.c_[c+.5+n*.5,15*n]); s=dd<12
        out.append((torch.tensor(T2[idx[s]].astype(np.int64)),t32(np.c_[1-bc.sum(1),bc][s]),t32(g[ig[s]]-n[s]*.5),t32(gn[ig[s]])))
    return out
Pm=t32(cam.pmats(th,dxy,F_,BETA,XC,YC))
hw=np.zeros(len(P0))
for i,b in enumerate(order):
    if 'hand' in b or any(q in b for q in('index','middle','ring','pinky','thumb')): hw+=Wn[:,i]
    if 'ball' in b: hw+=Wn[:,i]*1.
    if 'foot' in b: hw+=Wn[:,i]*.55
hw=t32(np.clip(S2@hw,0,1)); hd=t32(np.clip(S2@Wn[:,bi['head']],0,1)); hy=((t32(Xb[:,1])-t32(Xb[:,1]).max()+52)/22).clamp(0,1); hy=hy*hy*(3-2*hy); free=(1-hw)**2*(1-hy)
arm=t32(np.clip(sum(S2@Wn[:,i]*(5. if 'lowerarm' in n else 1.5) for i,n in enumerate(order) if 'lowerarm' in n or 'upperarm' in n),0,5)); rng=np.random.default_rng(0); t0=time.time(); mat=None
for it in range(A.n):
    if it%120==0:
        with torch.no_grad(): Xc=Xbt+Solve.apply(u)*free[:,None]
        obs=sample(Xc.numpy().astype(np.float64)); con=contours(Xc.numpy().astype(np.float64)); s=np.zeros(nv); w=np.zeros(nv)
        for i,c,wt,sk in obs: np.add.at(s,i.numpy(),sk*wt.numpy()); np.add.at(w,i.numpy(),wt.numpy())
        seen=w>0; m=np.where(seen,s/np.maximum(w,1e-9),1.); mat=t32((m>.5).astype(np.float32)); pure=t32(((m>.9)|(m<.1))*1.); unsicher=t32(60*np.clip(1-w/9.,0,1)**1.5)
    if it in(int(A.n*.6),int(A.n*.85)):
        for g in opt.param_groups: g['lr']*=.4
    opt.zero_grad(); d=Solve.apply(u)*free[:,None]; X=Xbt+d; n=normals(X); L=0.; er=0.
    gain=(gy[:,hi]*(1-hf)+gy[:,hi+1]*hf); gain=torch.exp(gain[0]*mat+gain[1]*(1-mat))
    ks=rng.permutation(96)[:12]
    for k in ks:
        i,c,w,_=obs[k]; nc=n[i]@Rt[k].T; pr=light(nc,mat[i])*torch.exp(al[i]+ex[k])*gain[i][:,None]; r=(pr-c); ww=(w*pure[i])[:,None]*(1+2*(1-mat[i]))[:,None]
        L=L+(torch.sqrt((r/.03)**2+1)-1).mul(ww).mean(); er+=r.abs().mul(ww).sum().item()/ (ww.sum().item()*3)
    Lc=0.
    for k in ks:
        tr,b,g,gn=con[k]; x=(X[tr]*b[...,None]).sum(1); q=x@Pm[k][:,:3].T+Pm[k][:,3]; q=q[:,:2]/q[:,2:]; rr=((q-g)*gn).sum(1); Lc=Lc+(torch.sqrt(1+rr**2)-1).mean()
    L=L/len(ks)+A.con*Lc/len(ks); dn=(d*Nb).sum(1); tang=(d-dn[:,None]*Nb)
    bend=((torch.sparse.mm(LNt,d)**2).sum(1)*(1+6*(1-mat)+2*hd+arm+unsicher)).mean(); La=torch.sparse.mm(LNt,al)
    lapm=((mc[:,:,1:-1,1:-1]*4-mc[:,:,2:,1:-1]-mc[:,:,:-2,1:-1]-mc[:,:,1:-1,2:]-mc[:,:,1:-1,:-2])**2).mean()
    reg=A.bend*bend+(.004*(1+hd*8)*(d**2).sum(1)).mean()+.05*(tang**2).sum(1).mean()+A.alb*(((torch.sqrt((La/.05)**2+1)-1)*(1+3*(1-mat))[:,None]).mean())+1.5*((al**2)*(1-mat)[:,None]).mean()+A.al2*((al**2)*mat[:,None]).mean()+.3*(al**2).mean()+4*((al-al.mean(1,keepdim=True))**2).mean()+A.mcs*lapm+5*(ex**2).mean()+2*((gy[:,2:]-2*gy[:,1:-1]+gy[:,:-2])**2).mean()+.5*gy.pow(2).mean()
    (L+reg).backward(); opt.step()
    if it%50==0 or it==A.n-1: print(it,f'Umriss {(Lc/len(ks)).item():.3f} Farbfehler {er/len(ks)*255:.2f}/255 Bend {bend.item():.4f} |d| {d.norm(dim=1).mean().item():.2f}/{d.norm(dim=1).max().item():.1f} alb {al.abs().mean().item():.3f} {time.time()-t0:.0f}s',flush=True)
np.savez(A.out,X=X.detach().numpy(),u=u.detach().numpy(),al=al.detach().numpy(),mc=mc.detach().numpy(),gy=gy.detach().numpy(),ex=ex.detach().numpy(),mat=m,seen=seen,th=th,dxy=dxy); cv2.imwrite('/tmp/mcf.png',cv2.resize(np.hstack([m.transpose(1,2,0) for m in mc.detach().numpy()])*255,None,fx=5,fy=5)); print('Höhe',np.round(np.exp(gy.detach().numpy()),2).tolist())
