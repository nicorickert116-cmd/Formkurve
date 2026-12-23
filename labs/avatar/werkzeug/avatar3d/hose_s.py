"""Sporthose je Körperstufe: gleiche Stoffpunkte wie bei Stufe 2, auf den Körper der Stufe übertragen, gleicher ruhiger Ablauf"""
import sys; STU=sys.argv[1]; sys.argv=['x','w/ph12.npz','w/fl12.npy']
from squat import *; import trimesh
from stoff import sim,netz
h_=np.load('w/hose.npz'); P2,Wn_,top,hem,Tn,F=(h_[k] for k in('P','W','top','hem','T','F')); Tn=Tn.astype(int); n=len(P2); Wn_=np.hstack([Wn_,np.zeros((n,nb_-Wn_.shape[1]))]) if Wn_.shape[1]<nb_ else Wn_; YH=241.; D=1.2
XS=X0+np.load('w/stufen.npz')['D'+STU]; mK=beckenmaske(X0,Ws); mH=beckenmaske(P2,Wn_)
arm=sum(Ws[:,B[k]] for k in order if any(a in k for a in('hand','index','middle','ring','pinky','thumb','lowerarm'))); sub=(X0[T2][:,:,1].mean(1)>150)&(X0[T2][:,:,1].mean(1)<430)&(arm[T2].max(1)<.05); Ts=T2[sub]
c,_,t=trimesh.proximity.closest_point(trimesh.Trimesh(X0,Ts,process=False),P2); bc=trimesh.triangles.points_to_barycentric(X0[Ts[t]],c); d=((XS-X0)[Ts[t]]*bc[...,None]).sum(1)
E2,_=netz(P2,Tn); A2=sp.coo_matrix((np.ones(len(E2)*2),(np.r_[E2[:,0],E2[:,1]],np.r_[E2[:,1],E2[:,0]])),shape=(n,n)).tocsr(); M2=sp.diags(1/np.asarray(A2.sum(1)).ravel())@A2
for _ in range(6): d=.4*d+.6*(M2@d)
Pn=P2+d; body=trimesh.Trimesh(XS,Ts,process=False); g0=np.linalg.norm(P2-c,axis=1)   # gleiche Luft wie bei Stufe 2
for r in range(4):
    c,_,t=trimesh.proximity.closest_point(body,Pn); nn=body.face_normals[t]; Pn=Pn+nn*np.maximum(np.minimum(g0,3.5)-((Pn-c)*nn).sum(1),0)[:,None]
    if r<3: Pn=Pn+.35*(M2@Pn-Pn)*(~(top|hem))[:,None]
print('Hose Stufe',STU,'Verschiebung',np.linalg.norm(Pn-P2,axis=1).mean().round(2),np.linalg.norm(Pn-P2,axis=1).max().round(1))
NS=300; V0=40; S=np.r_[np.zeros(V0),np.linspace(0,1,NS+1)**2,np.ones(30)]; armu=sum(Ws[:,B[n]] for n in order if any(k in n for k in('hand','index','middle','ring','pinky','thumb','lowerarm','upperarm'))); kp=(X0[T2][:,:,1].mean(1)>110)&(X0[T2][:,:,1].mean(1)<440)&(armu[T2].max(1)<.05); u,inv=np.unique(T2[kp],return_inverse=True); Tb=inv.reshape(-1,3); Yb=[];Yg=[]; ca={}
# Stoßkörper: Gesäßfalte aufgefüllt, Stoff spannt sich von einer Seite zur anderen
Xk=XS.copy(); wk=np.clip((26-np.abs(X0[:,0]))/8,0,1)*np.clip((-X0[:,2]-2)/8,0,1)*np.clip((X0[:,1]-255)/12,0,1)*np.clip((345-X0[:,1])/10,0,1)*(armu<.05); En=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0); An=sp.coo_matrix((np.ones(len(En)*2),(np.r_[En[:,0],En[:,1]],np.r_[En[:,1],En[:,0]])),shape=(len(X0),)*2).tocsr(); An=sp.diags(1/np.asarray(An.sum(1)).ravel())@An; n0=vnorm(XS,T2); hint=np.array([0,-.35,-1.]); hint/=np.linalg.norm(hint)
for _ in range(400): dk=(An@Xk-Xk); h_=dk@hint; Xk+=(np.maximum(h_,0)*wk*.9)[:,None]*hint
print('Falte aufgefüllt bis px',np.linalg.norm(Xk-XS,axis=1).max().round(1))
for a in S:
    k=round(a,6)
    if k not in ca: G,O=pose_s(a); ca[k]=(skin(G,O,Xk[u],Ws[u],mK[u]).astype(np.float32),skin(G,O,Pn,Wn_,mH).astype(np.float32))
    Yb.append(ca[k][0]); Yg.append(ca[k][1])
Yb,Yg=np.array(Yb),np.array(Yg); vorn=np.clip((P2[:,2]+10)/25,0,1); pin=np.where(F>.92,1.,np.where(F<.14,.09,.002*vorn)); hb=np.clip((353-P2[:,1])/20,0,1); L0f=np.stack([1+.012*hb*np.clip((P2[:,2]+15)/20,0,1)-.03*np.clip((-P2[:,2]-12)/15,0,1)*np.clip((P2[:,1]-262)/14,0,1),1-.09*hb*np.clip((P2[:,2]+5)/20,0,1)*np.clip((P2[:,1]-255)/15,0,1)],1); kap=np.stack([S,1+0*S,0*S,0*S+1e6],1)
Y=sim(Yb,Tb,Yg,Tn,Pn,pin,np.full(n,D),kap,reib=.25,druck=1.5e-4,zug=3e-9,bieg=3e-7,selbst=2.,ns=16,damp=14.,L0f=L0f)
E2,_=netz(Pn,Tn); A2=sp.coo_matrix((np.ones(len(E2)*2),(np.r_[E2[:,0],E2[:,1]],np.r_[E2[:,1],E2[:,0]])),shape=(n,n)).tocsr(); M2=sp.diags(1/np.asarray(A2.sum(1)).ravel())@A2; rd=top|hem; ER=E2[rd[E2[:,0]]&rd[E2[:,1]]]; Ar=sp.coo_matrix((np.ones(len(ER)*2),(np.r_[ER[:,0],ER[:,1]],np.r_[ER[:,1],ER[:,0]])),shape=(n,n)).tocsr(); Mr=sp.diags(1/np.maximum(np.asarray(Ar.sum(1)).ravel(),1))@Ar
def glatt(q):
    for _ in range(5):
        for lam in(.5,-.52): d=M2@q-q; d[rd]=(Mr@q-q)[rd]; q=q+lam*d
    a=np.clip((.13-F)/.10,0,1)[:,None]*(~top)[:,None]                # doppelt gelegter Saum ist steif und läuft glatt
    for _ in range(14):
        for lam in(.6,-.62): d=M2@q-q; d[rd]=(Mr@q-q)[rd]; q=q+lam*d*a
    return q
from scipy.ndimage import gaussian_filter1d
Y=np.array([glatt(a.astype(float)) for a in Y]); YG=Yg.astype(float); Y=YG+gaussian_filter1d(Y-YG,7.,axis=0,mode='nearest')
def raus(Q,YB,d=.95):
    m=trimesh.Trimesh(YB,Tb,process=False); c,_,t=trimesh.proximity.closest_point(m,Q); nn=m.face_normals[t]; sd=((Q-c)*nn).sum(1); nz=np.maximum(d-sd,0)*np.clip((sd+12)/6,0,1); v=nn*nz[:,None]
    for _ in range(2): v=.5*v+.5*(M2@v)
    return Q+v*1.5
for i in range(len(Y)): Y[i]=raus(Y[i],Yb[i].astype(float))
Y=(YG+gaussian_filter1d(Y-YG,5.,axis=0,mode='nearest'))[V0:V0+NS+1]
from anim import N1,SF
t_=np.sqrt(np.array([zeit(i/SF) for i in range(N1)]))*NS; a=np.floor(t_).astype(int).clip(0,NS-1); w=(t_-a)[:,None,None]; L=Y[a]*(1-w)+Y[a+1]*w; np.savez(f'w/loop{STU}.npz',Y=L.astype(np.float32),P=Pn)
