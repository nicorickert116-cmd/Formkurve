"""Packen: ganze Zahlen auf dem Netz werden aus schon bekannten Nachbarn vorhergesagt, gespeichert wird nur der Rest (verlustfrei), danach gzip"""
import numpy as np, gzip, numba as nb
@nb.njit(cache=True)
def nachbarn(tri,n):
    m=len(tri); g=np.zeros(n+1,np.int32)
    for t in range(m):
        for k in range(3): g[tri[t,k]+1]+=1
    for i in range(n): g[i+1]+=g[i]
    f=g[:-1].copy(); z=np.zeros(3*m,np.int32)
    for t in range(m):
        for k in range(3): z[f[tri[t,k]]]=t; f[tri[t,k]]+=1
    return g,z
@nb.njit(cache=True)
def plan(tri,n):
    """Reihenfolge (Breitensuche) und Vorhersage je Punkt: bis zu 3 Parallelogramme (a,b,c -> a+b-c), sonst bis zu 3 Nachbarn (a,a,a)"""
    g,z=nachbarn(tri,n); o=np.full(n,-1,np.int32); R=np.zeros(n,np.int32); k=0; V=np.full((n,9),-1,np.int32)
    for s in range(n):
        if o[s]>=0: continue
        o[s]=k; R[k]=s; k+=1; h=k-1
        while h<k:
            u=R[h]; h+=1
            for q in range(g[u],g[u+1]):
                for e in range(3):
                    w=tri[z[q],e]
                    if o[w]<0: o[w]=k; R[k]=w; k+=1
    for v in range(n):
        c=0
        for q in range(g[v],g[v+1]):
            t=z[q]; i=0
            while tri[t,i]!=v: i+=1
            a=tri[t,(i+1)%3]; b=tri[t,(i+2)%3]
            if o[a]<o[v] and o[b]<o[v] and c<3:
                for p in range(g[a],g[a+1]):
                    r=z[p]
                    if r==t: continue
                    x=tri[r,0]; y=tri[r,1]; w=tri[r,2]
                    if x==b or y==b or w==b:
                        d=x if x!=a and x!=b else (y if y!=a and y!=b else w)
                        if o[d]<o[v]: V[v,3*c]=a; V[v,3*c+1]=b; V[v,3*c+2]=d; c+=1
                        break
        if c==0:
            for q in range(g[v],g[v+1]):
                for e in range(3):
                    w=tri[z[q],e]
                    if o[w]<o[v] and c<3:
                        neu=True
                        for j in range(c):
                            if V[v,3*j]==w: neu=False
                        if neu: V[v,3*c]=w; V[v,3*c+1]=w; V[v,3*c+2]=w; c+=1
    return R,V
@nb.njit(cache=True)
def rest(A,R,V):
    n,m=A.shape; D=np.zeros((n,m),np.int32)
    for h in range(n):
        v=R[h]
        for c in range(m):
            s=0; k=0
            for j in range(3):
                a=V[v,3*j]
                if a<0: break
                s+=A[a,c]+A[V[v,3*j+1],c]-A[V[v,3*j+2],c]; k+=1
            D[h,c]=A[v,c]-(0 if k==0 else int(np.floor(s/k+.5)))
    return D
def ebenen(D,b):
    """Rest -> Zickzack -> Bytes getrennt nach niedrig/hoch, Kanal für Kanal"""
    z=(D.astype(np.int64)<<1)^(D.astype(np.int64)>>63); z=z.T.ravel(); 
    if b==1: return (z&255).astype('u1').tobytes() if z.max()<256 else None
    assert z.max()<65536*4; return b''.join(((z>>(8*k))&255).astype('u1').tobytes() for k in range(b))
