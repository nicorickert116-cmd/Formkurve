"""Schulter/Achsel (gelenk.py) und Knie/Ellbogen/Gliedmaßen (weich.py) zusammensetzen -> w/weich_<übung>.npz (Verschiebung im Achsenkreuz des Leitknochens, wie gelenk_*.npz)"""
import sys,time; NUR_=sys.argv[1:]; sys.argv=['x']
from weich import *; from weich import arm_,bein,schulter,buegeln,BUS
import os; ALT_=os.environ.get('BEINE',''); OHNE_=ALT_=='ohne'            # Ordner mit fertigen Beinen, wenn sich nur Arme und Schultern geändert haben
from concurrent.futures import ProcessPoolExecutor
def stufe(q):
    name,a=q; t=time.time(); g=np.load(f'w/gelenk_{name}.npz'); Gs,Os,S_=g['G'],g['O'],g['S']; ks=[k for k in range(len(S_)) if not(name=='squat' and k==0)]; X,XM=(ROH if name=='squat' else MITTE)[a],MITTE[a]; Y=np.array([skin(G,O,X,Wq,mk) for G,O in zip(Gs,Os)]); Z=Y+np.einsum('kvij,kvj->kvi',Gs[:,HB],g['C'][a].astype(float)); Zn=Z.copy(); info=[]; N0x=vnorm(XM,T2)
    if OHNE_: lm=(LX>.5)&(X0[:,1]<268); Zn[:,lm]=Y[:,lm]
    elif ALT_: lm=(LX>.5)&(X0[:,1]<268); Zn[:,lm]=(Y+np.einsum('kvij,kvj->kvi',Gs[:,HB],np.load(f'{ALT_}/weich_{name}.npz')['C'][a].astype(float)))[:,lm]
    for sd in 'lr':
        vs,Ss,gw=schulter(XM,sd,Gs[ks],Os[ks],Z[ks])
        for i,k in enumerate(ks): Zn[k][vs]=Ss[i]*gw[:,None]+Zn[k][vs]*(1-gw[:,None])
    for k in ks: Zn[k]=buegeln(Zn[k],N0x,BUS)
    Zs_=Zn.copy(); info.append(schulter.info)
    for sd in 'lr':
        lk=(ks if name=='squat' else ks[:1]) if not ALT_ else []
        if not ALT_: vi,B_=bein(X,sd,Gs[lk],Os[lk]); b=st(236,222,X0[vi,1])*st(9,16,X0[vi,1]); b=b[:,None]; info.append(bein.info)
        for i,k in enumerate((lk if name=='squat' else ks) if not ALT_ else []):
            Bi=B_[i] if name=='squat' else (B_[0]-Os[lk[0]][B['pelvis']])@Gs[lk[0]][B['pelvis']]@Gs[k][B['pelvis']].T+Os[k][B['pelvis']]; Zn[k][vi]=Bi*b+Y[k][vi]*(1-b)
        va,A_=arm_(XM,sd,Gs[ks],Os[ks],Zs_[ks]); p,q_=J0[B['upperarm_'+sd]],J0[B['lowerarm_'+sd]]; tu=((XM[va]-p)@(q_-p))/((q_-p)@(q_-p)); w=J0[B['hand_'+sd]]; tl=((XM[va]-q_)@(w-q_))/((w-q_)@(w-q_)); b=(st(.46,.62,tu)*st(1.04,.94,tl))[:,None]; hand=skin
        for i,k in enumerate(ks): YM=skin(Gs[k],Os[k],XM,Wq,mk)[va]; rand_=np.where((tl>.5)[:,None],YM,Zn[k][va]); Zn[k][va]=A_[i]*b+rand_*(1-b)
        info.append(arm_.info)
    # Hände und Rest des Arms ebenfalls auf der Knochenlinie; am Anfang der Kniebeuge weich aus dem Stand dorthin
    if name=='squat':
        hd=(hand_w>.02)|(AX>.5); sch=X-XM
        for k in ks:
            YM=skin(Gs[k],Os[k],XM,Wq,mk); m=(st(.0,.5,hand_w))[:,None]; Zn[k]=Zn[k]*(1-m)+YM*m; c=1-st(0,.32,S_[k]); Zn[k]+=c*np.einsum('vij,vj->vi',Gs[k][HB],sch)
    C=np.einsum('kvji,kvj->kvi',Gs[:,HB],Zn-Y); C[0]*=0 if name=='squat' else 1; print(name,a,round(time.time()-t),'s',info[0],info[1],flush=True); return C.astype(np.float32)
hand_w=sw('hand','index','middle','ring','pinky','thumb')
if __name__=='__main__':
    for name in NUR_ or KEY:
        with ProcessPoolExecutor(2) as ex: C=np.array(list(ex.map(stufe,[(name,a) for a in range(5)])))
        g=np.load(f'w/gelenk_{name}.npz'); np.savez(f'w/weich_{name}.npz',C=C,S=g['S'],G=g['G'],O=g['O'],q=g['q']); print(name,'max px',np.linalg.norm(C,axis=-1).max((1,2)).round(1),flush=True)
