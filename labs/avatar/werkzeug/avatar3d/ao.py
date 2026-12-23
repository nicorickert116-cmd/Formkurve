"""Umgebungsverdeckung je Punkt (kurze Reichweite), damit Randlicht nicht in Falten und unter dem Kinn leuchtet"""
from geo import *; import sys,trimesh
q=np.load(sys.argv[1]); X=q['X'].astype(np.float64); N=vnorm(X,T2); m=trimesh.Trimesh(X,T2,process=False); from trimesh.ray.ray_pyembree import RayMeshIntersector; R=RayMeshIntersector(m); nr=64; g=(np.sqrt(5)-1)/2; i=np.arange(nr); u=(i+.5)/nr; r=np.sqrt(u); ph=2*np.pi*i*g; L=np.stack([r*np.cos(ph),r*np.sin(ph),np.sqrt(1-u)],1)
a=np.where(np.abs(N[:,:1])<.8,[[1.,0,0]],[[0,1.,0]]); t=np.cross(N,a); t/=np.linalg.norm(t,axis=1,keepdims=True); b=np.cross(N,t); O=X+N*.35; vis=np.zeros(len(X))
for l in L:
    d=t*l[0]+b*l[1]+N*l[2]; tri,ray,loc=R.intersects_id(O,d,multiple_hits=False,return_locations=True); h=np.ones(len(X)); dist=np.linalg.norm(loc-O[ray],axis=1); h[ray]=np.clip(dist/130,0,1); vis+=h
ao=vis/nr; E=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0); Ad=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(len(X),)*2).tocsr(); W=sp.diags(1/np.asarray(Ad.sum(1)).ravel())@Ad
for _ in range(2): ao=.5*ao+.5*(W@ao)
np.save(sys.argv[2],ao); print('Verdeckung',np.percentile(ao,[1,10,50,90]).round(2))
