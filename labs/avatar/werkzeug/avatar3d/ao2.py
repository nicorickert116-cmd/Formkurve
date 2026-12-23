"""Verdeckung mit Hose, im Stehen und unten in der Kniebeuge (Körper und Stoff)"""
from squat import *; from anim import N1,SF; import trimesh; from trimesh.ray.ray_pyembree import RayMeshIntersector
H=np.load('w/hose.npz'); Y=np.load('w/loop.npz')['Y'].astype(np.float64); Th=H['T']
E=np.unique(np.sort(np.concatenate([T2[:,[0,1]],T2[:,[1,2]],T2[:,[2,0]]]),1),axis=0); n=len(X0); Ad=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)).tocsr(); W=sp.diags(1/np.asarray(Ad.sum(1)).ravel())@Ad
nr=96; g=(np.sqrt(5)-1)/2; i=np.arange(nr); u=(i+.5)/nr; r=np.sqrt(u); ph=2*np.pi*i*g; L=np.stack([r*np.cos(ph),r*np.sin(ph),np.sqrt(1-u)],1)
def ao(Xb,Xh):
    P=np.concatenate([Xb,Xh]); T=np.concatenate([T2,Th+n]); N=np.concatenate([vnorm(Xb,T2),vnorm(Xh,Th)]); boden=np.array([[-600,0,-600],[600,0,-600],[600,0,600],[-600,0,600]],float); m=trimesh.Trimesh(np.r_[P,boden],np.r_[T,[[len(P),len(P)+2,len(P)+1],[len(P),len(P)+3,len(P)+2]]],process=False); R=RayMeshIntersector(m)
    a=np.where(np.abs(N[:,:1])<.8,[[1.,0,0]],[[0,1.,0]]); t=np.cross(N,a); t/=np.linalg.norm(t,axis=1,keepdims=True); b=np.cross(N,t); O=P+N*.35; v=np.zeros(len(P))
    for l in L:
        tri,ray,loc=R.intersects_id(O,t*l[0]+b*l[1]+N*l[2],multiple_hits=False,return_locations=True); h=np.ones(len(P)); h[ray]=np.clip(np.linalg.norm(loc-O[ray],axis=1)/130,0,1); v+=h
    v/=nr; k=v[:n]
    for _ in range(2): k=.5*k+.5*(W@k)
    return k,v[n:]
f=int(1.9*SF)//2*2; G,O=pose_s(zeit(f/SF)); a0,h0=ao(X0,Y[0]); a1,h1=ao(skin(G,O,X0,Ws),Y[f]); np.savez('w/ao2.npz',a0=a0,a1=a1,h0=h0,h1=h1); print([x.mean().round(3) for x in(a0,a1,h0,h1)])
