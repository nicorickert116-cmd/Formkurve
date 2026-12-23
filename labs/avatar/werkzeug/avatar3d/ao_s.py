"""Verdeckung je Körperstufe: ohne Hose, mit Hose stehend, mit Hose unten in der Kniebeuge (Körper und Stoff)"""
import sys,os; ST=sys.argv[1]; sys.argv=['x','w/ph12.npz','w/fl12.npy']
from squat import *; from anim import N1,SF; import trimesh; from trimesh.ray.ray_pyembree import RayMeshIntersector
H=np.load('w/hose.npz'); Th=H['T'].astype(int); n=len(X0); mK=beckenmaske(X0,Ws); d=np.load('w/stufen.npz'); from ruhe_s import bild
E=np.unique(np.sort(np.concatenate([T2[:,[0,1]],T2[:,[1,2]],T2[:,[2,0]]]),1),axis=0); Ad=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)).tocsr(); W=sp.diags(1/np.asarray(Ad.sum(1)).ravel())@Ad
nr=96; g=(np.sqrt(5)-1)/2; i=np.arange(nr); u=(i+.5)/nr; r=np.sqrt(u); ph=2*np.pi*i*g; L=np.stack([r*np.cos(ph),r*np.sin(ph),np.sqrt(1-u)],1)
def ao(Xb,Xh=None):
    P=Xb if Xh is None else np.concatenate([Xb,Xh]); T=T2 if Xh is None else np.concatenate([T2,Th+n]); N=vnorm(Xb,T2) if Xh is None else np.concatenate([vnorm(Xb,T2),vnorm(Xh,Th)]); y=0; boden=np.array([[-600,y,-600],[600,y,-600],[600,y,600],[-600,y,600]],float); m=trimesh.Trimesh(np.r_[P,boden],np.r_[T,[[len(P),len(P)+2,len(P)+1],[len(P),len(P)+3,len(P)+2]]],process=False) if Xh is not None else trimesh.Trimesh(P,T,process=False); R=RayMeshIntersector(m)
    a=np.where(np.abs(N[:,:1])<.8,[[1.,0,0]],[[0,1.,0]]); t=np.cross(N,a); t/=np.linalg.norm(t,axis=1,keepdims=True); b=np.cross(N,t); O=P+N*.35; v=np.zeros(len(P))
    for l in L:
        tri,ray,loc=R.intersects_id(O,t*l[0]+b*l[1]+N*l[2],multiple_hits=False,return_locations=True); h=np.ones(len(P)); h[ray]=np.clip(np.linalg.norm(loc-O[ray],axis=1)/130,0,1); v+=h
    v/=nr; k=v[:n]
    for _ in range(2): k=.5*k+.5*(W@k)
    return k,v[n:]
f=int(1.9*SF)//2*2; G,O=pose_s(zeit(f/SF))
for s in ST:
    X=X0+d['D'+s]; Y=np.load(f'w/loop{s}.npz')['Y'].astype(np.float64); r=np.zeros((nb_,3)); r[d['ARMS']]=d['r'+s]; M,m=bild(r); Xs=np.einsum('vij,vj->vi',M,X)+m
    b,_=ao(Xs); a0,h0=ao(Xs,Y[0]); a1,h1=ao(skin(G,O,X,Ws,mK),Y[f]); np.savez(f'w/ao_{s}.npz',b=b,a0=a0,a1=a1,h0=h0,h1=h1); print(s,[x.mean().round(3) for x in(b,a0,a1,h0,h1)],flush=True)
