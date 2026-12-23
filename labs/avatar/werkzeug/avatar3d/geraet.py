"""Geräte als Netze: Langhantel, Bank, Klimmzugstange. Punkte, Normalen, Werkstoff (0 Stahl, 1 Gummi, 2 Polster, 3 Rahmen)"""
import numpy as np
def dreh(prof,ax='x',n=40,mat=0,knick=35.):
    """Drehkörper: prof = [(Lage, Radius[, Werkstoff])…]; scharfe Kanten bekommen eigene Punkte"""
    p=[(q[0],q[1],q[2] if len(q)>2 else mat) for q in prof]; V=[];N=[];M=[];T=[]; w=np.arange(n+1)*2*np.pi/n; c,s=np.cos(w),np.sin(w)
    for (l0,r0,m0),(l1,r1,m1) in zip(p[:-1],p[1:]):
        d=np.array([l1-l0,r1-r0]); L=np.hypot(*d)
        if L<1e-6: continue
        nl,nr=-d[1]/L,d[0]/L; k=len(V)*0+sum(len(v) for v in V)
        for l,r in((l0,r0),(l1,r1)): V.append(np.stack([np.full(n+1,l),r*c,r*s],1)); N.append(np.stack([np.full(n+1,nl),nr*c,nr*s],1)); M.append(np.full(n+1,m1))
        i=np.arange(n); T.append(np.r_[np.c_[k+i,k+n+1+i,k+i+1],np.c_[k+i+1,k+n+1+i,k+n+2+i]])
    V,N,M,T=np.concatenate(V),np.concatenate(N),np.concatenate(M),np.concatenate(T)
    # glatte Übergänge: gleiche Orte mit ähnlicher Normale mitteln
    key=np.round(V,3); u,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel(); S=np.zeros((len(u),3)); np.add.at(S,inv,N); S/=np.maximum(np.linalg.norm(S,axis=1,keepdims=True),1e-9); g=(S[inv]*N).sum(1)>np.cos(np.radians(knick)); N=np.where(g[:,None],S[inv],N)
    fa=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); f=(fa*N[T].mean(1)).sum(1)<0; T[f]=T[f][:,::-1]; T=T[np.linalg.norm(fa,axis=1)>1e-6]
    if ax=='y': V,N=V[:,[1,0,2]]*[1,1,-1],N[:,[1,0,2]]*[1,1,-1]
    if ax=='z': V,N=V[:,[2,1,0]]*[-1,1,1],N[:,[2,1,0]]*[-1,1,1]
    return V,N,M,T
def quader(a,b,r=4.,mat=3,nx=1,nz_=1,k=4):
    """Kasten von a nach b mit gerundeten Kanten; oben fein unterteilt (für den Schatten)"""
    a,b=np.array(a,float),np.array(b,float); g=lambda lo,hi,n:np.r_[lo+r*(1-np.cos(np.linspace(0,np.pi/2,k+1)))*0+np.linspace(0,r,k+1),np.linspace(lo+r,hi-r,n+1)[1:-1],hi-r+np.linspace(0,r,k+1)]
    V=[];N=[];T=[]; ns=(nx,max(1,int((b[1]-a[1]-2*r)/12)),nz_)
    for ax in range(3):
        u,v=[(1,2),(2,0),(0,1)][ax]; gu,gv=g(a[u],b[u],ns[u]),g(a[v],b[v],ns[v]); U,W=np.meshgrid(gu,gv,indexing='ij')
        for sg in(-1,1):
            P=np.zeros(U.shape+(3,)); P[...,u]=U; P[...,v]=W; P[...,ax]=b[ax] if sg>0 else a[ax]; C=np.clip(P,a+r,b-r); D=P-C; L=np.linalg.norm(D,axis=-1,keepdims=True); n=D/np.maximum(L,1e-9); Q=C+n*r; k0=sum(len(x) for x in V); nu,nv=U.shape; i,j=np.meshgrid(np.arange(nu-1),np.arange(nv-1),indexing='ij'); q=(k0+i*nv+j).ravel(); t=np.r_[np.c_[q,q+nv,q+1],np.c_[q+1,q+nv,q+nv+1]]; T.append(t if sg>0 else t[:,::-1]); V.append(Q.reshape(-1,3)); N.append(n.reshape(-1,3))
    V,N,T=map(np.concatenate,(V,N,T)); return V,N,np.full(len(V),mat),T
def zusammen(*L):
    k=0; V=[];N=[];M=[];T=[]
    for v,n,m,t in L: V.append(v); N.append(n); M.append(m); T.append(t+k); k+=len(v)
    return tuple(map(np.concatenate,(V,N,M,T)))
versetzt=lambda g,d:(g[0]+np.array(d,float),g[1],g[2],g[3])
def hantel():
    st=dreh([(-180,0),(-180,5),(180,5),(180,0)]); L=[st]
    for sx in(-1,1):
        p=[(176,5),(177.5,8.6),(182,8.6),(183.5,6.8),(229,6.8),(230.5,5.6),(230.5,0)]; L.append(dreh([(sx*l,r) for l,r in p]))
        for x0,R,D in((184.5,66,12),(197.5,50,9.5)):   # Scheiben: Nabe, vertiefte Fläche, Wulst, schmaler Zierring
            q=[(0,6.8,0),(0,13,0),(1.8,14.5,1),(2.4,R*.70,1),(2.0,R*.715,4),(2.0,R*.745,4),(2.4,R*.76,1),(.2,R*.82,1),(0,R-3.2,1),(1.0,R-1.0,1),(3.2,R,1)]; q=q+[(D-a,r,m) for a,r,m in q[::-1]]; q=[(l,r,(q[i-1][2] if i>len(q)//2 else m)) for i,(l,r,m) in enumerate(q)]; L.append(dreh([(sx*(x0+l),r,m) for l,r,m in q],n=72))
        L.append(dreh([(sx*l,r) for l,r in((207.5,6.8),(208,10.5),(215,10.5),(215.6,6.8))]))
    return zusammen(*L)
def bank_(z0,z1,y=157.):
    zf,zh=z1-52,z0+74; L=[quader((-47,y-25,z0),(47,y,z1),8.,2,10,46),quader((-44,y-29,z0+6),(44,y-24.5,z1-6),1.,3),quader((-11,y-49,z0+34),(11,y-28,z1-20),3.,3)]
    for z in(zf,zh): L+=[quader((-9,10,z-9),(9,y-40,z+9),3.,3),quader((-66,3,z-10),(66,17,z+10),4.,3)]+[quader((sx*66-7,0,z-12),(sx*66+7,18,z+12),4.,1) for sx in(-1,1)]
    return zusammen(*L)
def stange(y=712.):
    L=[dreh([(-206,0),(-206,3.6),(-204.5,5.4),(204.5,5.4),(206,3.6),(206,0)])]
    for sx in(-1,1): L+=[versetzt(dreh([(-1,0),(-1,7.4),(560,7.4)],'y',mat=3),(sx*188,8,0)),versetzt(dreh([(-9,5.4),(-8,8.6),(8,8.6),(9,5.4)],mat=3),(sx*188,0,0)),versetzt(dreh([(4,8.6),(10,8.6),(12,7.4)],'y',mat=3),(sx*188,0,0))]
    return versetzt(zusammen(*L),(0,y,0))
if __name__=='__main__':
    for n,g in(('Hantel',hantel()),('Bank',bank_(-250,120)),('Stange',stange())): print(n,len(g[0]),'Punkte',len(g[3]),'Dreiecke',np.isnan(g[1]).sum(),g[0].min(0).round(),g[0].max(0).round(),'außen',np.mean((np.cross(g[0][g[3][:,1]]-g[0][g[3][:,0]],g[0][g[3][:,2]]-g[0][g[3][:,0]])*g[1][g[3]].mean(1)).sum(1)>0).round(3))
