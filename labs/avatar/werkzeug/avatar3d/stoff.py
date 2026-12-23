import numpy as np,ctypes,time,sys
L=ctypes.CDLL('/home/claude/m3d/libstoff.so'); p=lambda a:a.ctypes.data_as(ctypes.c_void_p)
def netz(P,T):
    E=np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1); o=np.concatenate([T[:,2],T[:,0],T[:,1]]); u,inv=np.unique(E,axis=0,return_inverse=True); s=np.argsort(inv,kind='stable'); iv=inv[s]; oo=o[s]; j=np.nonzero(iv[1:]==iv[:-1])[0]; Q=np.stack([oo[j],oo[j+1]],1); r=np.random.default_rng(0); return u[r.permutation(len(u))],Q
def kappe(Yg,top):
    o=[]
    for y in Yg[:,top]:
        c=y.mean(0); u,_,v=np.linalg.svd(y-c,full_matrices=False); n=v[2]*np.sign(v[2][1]); o.append(np.r_[n,n@c])
    return np.array(o)
def sim(Yb,Tb,Yg,Tg,P,pin,dick,kap,ns=14,dt=1/60,g=3488.,zug=1e-9,druck=3e-6,bieg=2e-5,dicke=1.,reib=.35,damp=1.2,selbst=3.,rad=14.,L0f=None):
    E,Q=netz(P,Tg); l=np.linalg.norm(P[E[:,0]]-P[E[:,1]],axis=1); q=np.linalg.norm(P[Q[:,0]]-P[Q[:,1]],axis=1); 
    if L0f is not None:                                                  # mehr Stoff als Körperumfang: (quer, längs) je Punkt
        def masz(K,l):
            d=P[K[:,0]]-P[K[:,1]]; a=(L0f[K[:,0]]+L0f[K[:,1]])/2; v=np.abs(d[:,1]); h=np.sqrt(np.maximum(l*l-v*v,0)); return np.sqrt((a[:,0]*h)**2+(a[:,1]*v)**2)
        l,q=masz(E,l),masz(Q,q)
    f=lambda a:np.ascontiguousarray(a,np.float32); i=lambda a:np.ascontiguousarray(a,np.int32); a=[f(Yb),i(Tb),f(Yg),f(pin),i(E),f(l),i(Q),f(q),f([ns,dt,g,zug,druck,bieg,dicke,reib,damp,selbst,rad]),f(dick),f(kap)]; out=np.empty(Yg.shape,np.float32); t=time.time()
    L.stoff(len(Yb),Yb.shape[1],len(Tb),p(a[0]),p(a[1]),len(P),p(a[2]),p(a[3]),len(E),p(a[4]),p(a[5]),len(Q),p(a[6]),p(a[7]),p(a[8]),p(a[9]),p(a[10]),p(out)); print('Simulation',round(time.time()-t,1),'s'); return out
