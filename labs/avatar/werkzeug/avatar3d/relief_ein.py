"""Relief (Knochen, Sehnen, Muskeln) an Knie und Ellbogen in alle Schlüsselhaltungen einsetzen: w/alt12/weich_<übung>.npz -> w/weich_<übung>.npz, dazu w/beuge_<übung>.npz: wie weit das Gelenk an jedem Punkt gebeugt ist"""
import sys; NUR=sys.argv[1:]; sys.argv=['x']; from schulter import *
for name in NUR:
    f=np.load(f'w/alt12/weich_{name}.npz'); C=f['C'].astype(float).copy(); S,Gs,Os=f['S'],f['G'],f['O']; bg=np.zeros((len(S),len(X0)))
    for k in range(len(S)):
        if name=='squat' and k==0: continue
        G,O=Gs[k],Os[k]
        for a in range(5):
            X=(ROH if name=='squat' else MITTE)[a]; Y=skin(G,O,X,Wq,mk); Z=Y+np.einsum('vij,vj->vi',G[HB],C[a,k]); E=np.zeros_like(Z)
            for sd in 'lr':
                for was in('ell','knie'):
                    A=achsen(G,O,sd,was); z,D,w=anlegen(Z,A,was,a,sd,G); q=np.zeros_like(Z); q[z]=D*w[:,None]; E+=glatt(q,was)
                    if a==0: n=(B['upperarm_'+sd],B['lowerarm_'+sd]) if was=='ell' else (B['thigh_'+sd],B['calf_'+sd]); r=np.linalg.norm(X0-J0[n[1]],axis=1); bg[k]=np.maximum(bg[k],zone(sd,was)*st(*((44,20) if was=='ell' else (58,30)),r)*st(20,75,A['phi']))
            for sd in 'lr':
                q,w=schulter(Z,a,sd,G,O); E+=q
                if a==0: bg[k]=np.maximum(bg[k],w)
            C[a,k]=np.einsum('vji,vj->vi',G[HB],Z+E-Y)
        print(name,k,flush=True)
    np.savez(f'w/weich_{name}.npz',C=C.astype(np.float32),S=S,G=Gs,O=Os,q=f['q']); np.savez(f'w/beuge_{name}.npz',b=np.array([gl(b,3) for b in bg]).astype(np.float32))
