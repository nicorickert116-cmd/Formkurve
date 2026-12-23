import numpy as np, pickle, torch, math
torch.set_num_threads(2)
B=pickle.load(open('/home/claude/m3d/pipe/B1.pkl','rb'))
def tri(F):
    T=[]
    for f in F:
        T.append([f[0],f[1],f[2]])
        if len(f)==4: T.append([f[0],f[2],f[3]])
    return np.array(T,np.int32)
T=tri(B['F'])
bones=B['bones']; order=[]
def add(b):
    if b in order: return
    p=B['rig'][b]
    if p: add(p)
    order.append(b)
for b in bones: add(b)
par=[order.index(B['rig'][b]) if B['rig'][b] else -1 for b in order]
bi={b:i for i,b in enumerate(order)}
Wn=np.stack([B['W'][:,bones.index(b)] for b in order],1).astype(np.float64); Wn/=np.maximum(Wn.sum(1,keepdims=True),1e-9)
P0=B['P'].astype(np.float64); J0=np.array([B['jpos'][b] for b in order]); TL0=np.array([B['tails'][b] for b in order])
DN=['muscle','untrained','fat','reg_chest','reg_lats','reg_vshape','reg_delts','reg_upperarm','reg_forearm','reg_thigh','reg_calf','reg_glutes']
DD=np.stack([B['D'][k] for k in DN])
# Gelenke wandern mit den nächsten Hautpunkten mit
from scipy.spatial import cKDTree
_,nn=cKDTree(P0).query(J0,k=60); DJ=DD[:,nn].mean(2)
t64=lambda a:torch.tensor(a,dtype=torch.float64)
tP0,tJ0,tDD,tDJ,tW=map(t64,(P0,J0,DD,DJ,Wn))
def rodr(r):
    a=torch.sqrt((r*r).sum(-1)+1e-12)[...,None,None]; k=r/a[...,0]; z=torch.zeros_like(k[...,0])
    K=torch.stack([z,-k[...,2],k[...,1],k[...,2],z,-k[...,0],-k[...,1],k[...,0],z],-1).reshape(*r.shape[:-1],3,3)
    return torch.eye(3,dtype=r.dtype)+torch.sin(a)*K+(1-torch.cos(a))*(K@K)
def pose(rest,J,rot,ls,trans,scale):
    """ls: log-Maßstab je Knochen (auf Länge und Dicke). Liefert Punkte und Gelenke."""
    R=rodr(rot); G=[None]*len(order); O=[None]*len(order); s=torch.exp(ls)
    for i,p in enumerate(par):
        if p<0: G[i]=R[i]; O[i]=J[i]
        else: G[i]=G[p]@R[i]; O[i]=O[p]+G[p]@((J[i]-J[p])*s[p])
    G=torch.stack(G); O=torch.stack(O)
    A=G*s[:,None,None]; t=O-(A@J[...,None])[...,0]
    M=torch.einsum('vb,bij->vij',tW,A); m=tW@t
    return scale*((M@rest[...,None])[...,0]+m)+trans, scale*O+trans
F_,BETA,XC,YC,PPY=2000.,math.radians(11.),222.,662.7,360.
def project(X,th,dxy,F=F_,beta=BETA):
    """X: nv,3 ; th: K ; -> K,nv,2 und Tiefe"""
    al=math.atan((YC-PPY)/F); phi=beta-al; hc=F*math.tan(beta); sp,cp=math.sin(phi),math.cos(phi)
    c,s=torch.cos(th)[:,None],torch.sin(th)[:,None]
    x,y,z=X[...,0],X[...,1],X[...,2]
    if x.dim()==1: x,y,z=x[None],y[None],z[None]
    Xr=x*c+z*s; vz=-x*s+z*c-F; vy=y-hc; dep=-vy*sp-vz*cp
    return torch.stack([XC+F*Xr/dep+dxy[:,None,0],PPY-F*(vy*cp-vz*sp)/dep+dxy[:,None,1]],-1),dep
