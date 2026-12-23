"""Schulterkuppe: erst runden, dann glatt (Biegung) auf die Umrisse aller Winkel zurückführen; Sohlen plan auf den Boden"""
from geo import *; import sys, cam, scipy.sparse.linalg as spl
from scipy.spatial import cKDTree
q=dict(np.load(sys.argv[1])); f=np.load('w/fit2h.npz'); X=q['X'].astype(np.float64); J=f['J']; nv=len(X); th,dxy=q['th'],q['dxy']; E=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0); Ad=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(nv,nv)).tocsr(); dg=np.asarray(Ad.sum(1)).ravel(); W=sp.diags(1/dg)@Ad; Lp=(sp.diags(dg)-Ad).tocsr(); LN=(sp.eye(nv)-W).tocoo()
src=open('fit1.py').read(); M=cam.masks(); H,W_=720,432; exec("def contour(m):"+src.split("def contour(m):")[1].split("# Spuren")[0])
ss=lambda a,l,h:(lambda t:t*t*(3-2*t))(np.clip((a-l)/(h-l),0,1)); w=np.zeros(nv)
for s in 'lr':
    j=J[bi['upperarm_'+s]]; d=X-j; sx=np.sign(j[0]); a=ss(d[:,1],-6,12)*ss(d[:,0]*sx,-58,-34)*(1-ss(d[:,0]*sx,30,44)); w=np.maximum(w,a)
w*=1-ss(S2@Wn[:,bi['head']],0,.12); Y=X.copy()
for i in range(45): Y+=w[:,None]*.6*(W@Y-Y)
ch=spl.splu((sp.eye(nv)+60*Lp).tocsc())
class Solve(torch.autograd.Function):
    @staticmethod
    def forward(c,u): return t64(ch.solve(u.detach().numpy()))
    @staticmethod
    def backward(c,g): return t64(ch.solve(g.numpy()))
LNt=torch.sparse_coo_tensor(np.array(LN.coords),LN.data,LN.shape).coalesce().double(); Pm=t64(cam.pmats(th,dxy,F_,BETA,XC,YC)); wt=t64(w)[:,None]; u=torch.zeros(nv,3,dtype=torch.float64,requires_grad=True); opt=torch.optim.Adam([u],lr=.6); rng=np.random.default_rng(0); inp=w>.05; ks0=[*range(0,13),*range(36,60),*range(84,96)]
for it in range(260):
    if it==180: opt.param_groups[0]['lr']=.2
    d=Solve.apply(u)*wt; Xn=t64(Y)+d; Lc=0; er=[]
    for k in rng.choice(ks0,8,replace=False):
        p=Xn@Pm[k][:,:3].T+Pm[k][:,3]; p2=p[:,:2]/p[:,2:]; I,Bc,Z=rast(np.c_[p2.detach().numpy(),p[:,2].detach().numpy()][None],T2); c,n=contour((I[0]>=0).astype(np.uint8)); g,gn=GT[k]; idx=I[0][c[:,1],c[:,0]]; s=(idx>=0)&inp[T2[np.maximum(idx,0),0]]&(c[:,1]<230)&(n[:,1]<.35); c,n,idx=c[s],n[s],idx[s]; bc=Bc[0][c[:,1],c[:,0]]
        if len(c)<5: continue
        tr=torch.tensor(T2[idx].astype(np.int64)); b=t64(np.c_[1-bc.sum(1),bc]); pp=(p2[tr]*b[...,None]).sum(1)+t64(n*.5); dd,ig=cKDTree(np.c_[g,10*gn]).query(np.c_[c+.5+n*.5,10*n]); ok=torch.tensor(dd<20); r=((pp-t64(g[ig]))*t64(gn[ig])).sum(1)[ok]; Lc=Lc+(torch.sqrt(1+r**2)-1).mean(); er.append(r.detach().abs().mean().item())
    bend=(torch.sparse.mm(LNt,d)**2).sum(1).sum()/w.sum(); (Lc/8+12*bend).backward(); opt.step(); opt.zero_grad()
    if it%80==0 or it==259: print(it,'Schulterumriss',round(np.mean(er),2),'bend',round(bend.item(),4))
Y=Xn.detach().numpy(); foot=S2@(Wn[:,bi['foot_l']]+Wn[:,bi['foot_r']]+Wn[:,bi['ball_l']]+Wn[:,bi['ball_r']]); y=Y[:,1].copy(); k=2.; y2=1.+k*np.log1p(np.exp(np.clip((y-1.)/k,-30,30))); Y[:,1]=np.where((foot>.5)&(y<14),y2,y); q['X']=Y.astype(np.float32); np.savez(sys.argv[2],**q)
