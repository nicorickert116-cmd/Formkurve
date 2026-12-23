"""Sporthose in der Übungshaltung (Bank, Klimmzug) je Körperstufe: aus dem Stand in die Haltung bewegt, zur Ruhe gekommen, im Achsenkreuz des Beckens abgelegt"""
import sys; UEB,STS=sys.argv[1],sys.argv[2]
src=open('hose_s.py').read(); from scipy.spatial.transform import Rotation as Ro, Slerp
from uebung import *; import trimesh; from stoff import sim,netz
G1,O1,_,_=(bank if UEB=='bank' else zug)(.5); BK=B['pelvis']
def halt_(t):
    """Weg vom Stand in die Haltung"""
    G=np.array([Slerp([0,1],Ro.from_matrix(np.stack([np.eye(3),G1[i]])))(t).as_matrix() for i in range(nb_)]); O=J0.copy(); O[0]=0
    for i,n in enumerate(order):
        if n=='Root': continue
        if n=='pelvis': O[i]=lerp(J0[i],O1[i],t); continue
        O[i]=O[par[i]]+G[par[i]]@(J0[i]-J0[par[i]])
    return G,O
N_=70; S=np.r_[np.zeros(6),[ease(k/N_) for k in range(N_+1)],np.ones(60)]; POS={}
for a in S:
    k=round(float(a),6)
    if k not in POS: POS[k]=halt_(k)
teil=src.split("for r in range(4):")[0].split("h_=np.load('w/hose.npz')")[1]; rest=src.split("print('Hose Stufe',STU")[0].split("for r in range(4):")[1]
for STU in STS:
    exec("h_=np.load('w/hose.npz')"+teil.replace("X0+np.load('w/stufen.npz')['D'+STU]","X0+(np.load('w/stufen.npz')['D'+STU] if STU!='2' else 0)")+"for r in range(4):"+rest)
    armu=sum(Ws[:,B[n_]] for n_ in order if any(k in n_ for k in('hand','index','middle','ring','pinky','thumb','lowerarm','upperarm'))); kp=(X0[T2][:,:,1].mean(1)>110)&(X0[T2][:,:,1].mean(1)<440)&(armu[T2].max(1)<.05); u,inv=np.unique(T2[kp],return_inverse=True); Tb=inv.reshape(-1,3)
    a_=src.index("Xk=XS.copy()"); b_=src.index("print('Falte aufgefüllt"); exec(src[a_:b_])
    ca={k:(skin(G,O,Xk[u],Ws[u],mK[u]).astype(np.float32),skin(G,O,Pn,Wn_,mH).astype(np.float32)) for k,(G,O) in POS.items()}; Yb=np.array([ca[round(float(a),6)][0] for a in S]); Yg=np.array([ca[round(float(a),6)][1] for a in S])
    a_=src.index("vorn=np.clip("); b_=src.index("Y=sim("); exec(src[a_:b_]); hoch=np.stack([0*S,0*S+1,0*S,0*S+1e6],1); n=len(P2)
    Y=sim(Yb,Tb,Yg,Tn,Pn,pin,np.full(n,D),hoch,reib=.25,druck=1.5e-4,zug=3e-9,bieg=3e-7,selbst=2.,ns=16,damp=14.,L0f=L0f)
    a_=src.index("E2,_=netz(Pn,Tn)"); b_=src.index("from scipy.ndimage import gaussian_filter1d"); exec(src[a_:b_]); y=glatt(Y[-12:].mean(0).astype(float)); a_=src.index("def raus("); b_=src.index("for i in range(len(Y))"); exec(src[a_:b_])
    for _ in range(2): y=raus(y,Yb[-1].astype(float))
    np.savez(f'w/hu_{UEB}{STU}.npz',Y=((y-O1[BK])@G1[BK]+J0[BK]).astype(np.float32),W=y.astype(np.float32),P=Pn); print(UEB,STU,'fertig',flush=True)
