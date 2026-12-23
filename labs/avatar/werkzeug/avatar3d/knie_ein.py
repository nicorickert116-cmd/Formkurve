"""Knie (alle Übungen) und Ellbogen (gebeugt) aus der gelernten Körperform einsetzen: ändert w/weich_<übung>.npz"""
import sys; NUR=sys.argv[1:]; sys.argv=['x']; from knie import *
def phi(G,sd,o,m,u,r): a=G[B[o+sd]]@(J0[B[m+sd]]-J0[B[o+sd]]); b=G[B[u+sd]]@(J0[B[r+sd]]-J0[B[m+sd]]); return np.degrees(np.arccos(np.clip(a@b/np.linalg.norm(a)/np.linalg.norm(b),-1,1)))
for name in NUR:
    f=np.load(f'w/weich_{name}.npz'); ge=np.load(f'w/gelenk_{name}.npz')['C']; C=f['C'].astype(float).copy(); S=f['S']; Gs,Os=f['G'],f['O']; ks=[k for k in range(len(S)) if not(name=='squat' and k==0)]
    for a in range(5):
        X=(ROH if name=='squat' else MITTE)[a]; Zk=uebertragen(name,a,ks if name=='squat' else ks[:1],X)
        for k in ks:
            G,O=Gs[k],Os[k]; Y=skin(G,O,X,Wq,mk); D=np.einsum('vij,vj->vi',G[HB],C[a,k]); Z=Y+D; info=[]
            for sd in 'lr':
                p=phi(G,sd,'thigh_','calf_','calf_','foot_'); w=(anteil(sd,'knie')*st(12,42,p))[:,None]; q=Zk[k] if name=='squat' else (Zk[ks[0]]-Os[ks[0]][B['pelvis']])@Gs[ks[0]][B['pelvis']]@G[B['pelvis']].T+O[B['pelvis']]; unten=(1-st(236,262,X0[:,1]))[:,None]; Z=Z*(1-w*unten)+q*w*unten; p2=phi(G,sd,'upperarm_','lowerarm_','lowerarm_','hand_'); w=(anteil(sd,'ell')*st(35,75,p2))[:,None]; Z=Z*(1-w)+(Y+np.einsum('vij,vj->vi',G[HB],ge[a,k].astype(float)))*w; info+=[round(p),round(p2)]
            C[a,k]=np.einsum('vji,vj->vi',G[HB],Z-Y)
        print(name,a,info,flush=True)
    np.savez(f'w/weich_{name}.npz',C=C.astype(np.float32),S=S,G=Gs,O=Os,q=f['q'])
