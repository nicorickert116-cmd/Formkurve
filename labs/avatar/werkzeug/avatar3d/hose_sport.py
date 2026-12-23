"""Normal sitzende Sporthose: Bund fest, am Bein etwas Luft, dickerer Stoff; hängt nur von der Beugetiefe ab, kein Nachschwingen"""
from squat import *; from scipy.spatial import cKDTree; import trimesh,gpytoolbox as gp
from stoff import sim,netz
wy=lambda x,z:355.-.066*z; YH=241.; hy=lambda x,z:YH+.08*(np.clip(np.abs(x),8,85)-45)
arm=sum(Ws[:,B[n]] for n in order if any(k in n for k in('hand','index','middle','ring','pinky','thumb','lowerarm'))); X=X0.copy(); N=vnorm(X,T2)
fy=X[F2][:,:,1]; keep=(fy.mean(1)<375)&(fy.mean(1)>218)&(arm[F2].max(1)<.05); Fq=F2[keep]; v=np.unique(Fq); re=-np.ones(len(X),int); re[v]=np.arange(len(v)); Fq=re[Fq]; P=X[v]; Wg=Ws[v]; Nv=N[v]
from scipy.sparse.csgraph import connected_components
g=sp.coo_matrix((np.ones(Fq.size),(Fq.ravel(),np.roll(Fq,1,1).ravel())),shape=(len(P),)*2); _,l=connected_components(g,directed=False); k2=l==np.bincount(l).argmax(); re=-np.ones(len(P),int); re[k2]=np.arange(k2.sum()); Fq=re[Fq[k2[Fq].all(1)]]; P,Wg,Nv=P[k2],Wg[k2],Nv[k2]
E=np.unique(np.sort(np.concatenate([Fq[:,[0,1]],Fq[:,[1,2]],Fq[:,[2,3]],Fq[:,[3,0]]]),1),axis=0); n=len(P); Ad=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)).tocsr(); M=sp.diags(1/np.asarray(Ad.sum(1)).ravel())@Ad
sub=(X[T2][:,:,1].mean(1)>150)&(X[T2][:,:,1].mean(1)<430)&(arm[T2].max(1)<.05); body=trimesh.Trimesh(X,T2[sub],process=False)
def push(P,d,it=2):
    for _ in range(it): c,_,t=trimesh.proximity.closest_point(body,P); nn=body.face_normals[t]; P=P+nn*np.maximum(d-((P-c)*nn).sum(1),0)[:,None]
    return P
D=1.2; frei=lambda y:np.clip((322-y)/(322-YH),0,1); soll=lambda Q:D+4.6*frei(Q[:,1])**1.15; Q=P+Nv*D
for r in range(10):                                  # überspannt Leiste und Gesäßfalte, nach unten etwas Luft
    for _ in range(5): Q=Q+.5*(M@Q-Q)
    Q=push(Q,np.minimum(soll(Q),D+3.6*frei(Q[:,1])) if r==9 else soll(Q))
f=(Q[:,1]-hy(Q[:,0],Q[:,2]))/(wy(Q[:,0],Q[:,2])-hy(Q[:,0],Q[:,2])); Qw=Q.copy(); Qw[:,1]=YH+f*(353-YH)
T=np.concatenate([Fq[:,[0,1,2]],Fq[:,[0,2,3]]]); m=trimesh.Trimesh(Qw,T,process=False); m=trimesh.intersections.slice_mesh_plane(m,[0,-1,0],[0,353,0]); m=trimesh.intersections.slice_mesh_plane(m,[0,1,0],[0,YH,0]); m.merge_vertices(digits_vertex=3); m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
Pn,Tn=gp.remesh_botsch(np.asarray(m.vertices,float).copy(),np.asarray(m.faces).astype(np.int32).copy(),i=25,h=3.1,project=True); Tn=Tn.astype(int)
Eb=np.sort(np.concatenate([Tn[:,[0,1]],Tn[:,[1,2]],Tn[:,[2,0]]]),1); Eu,cn=np.unique(Eb,axis=0,return_counts=True); bd=np.unique(Eu[cn==1]); n=len(Pn); top=np.zeros(n,bool); hem=np.zeros(n,bool); top[bd]=Pn[bd,1]>300; hem[bd]=Pn[bd,1]<300; Pn[top,1]=353; Pn[hem,1]=YH
kd=cKDTree(Qw); dd,ii=kd.query(Pn,k=4); ww=1/(dd+.3); ww/=ww.sum(1,keepdims=True); Wo=Wg
for _ in range(6): Wo=M@Wo*.6+Wo*.4
Wn_=(Wo[ii]*ww[...,None]).sum(1); Wn_/=Wn_.sum(1,keepdims=True)
F=(Pn[:,1]-YH)/(353-YH); y=Pn[:,1].copy()
for _ in range(12): h_,w_=hy(Pn[:,0],Pn[:,2]),wy(Pn[:,0],Pn[:,2]); y=h_+F*(w_-h_)
Pn[:,1]=y; NQ=vnorm(Pn,Tn); 
if (NQ*Nv[cKDTree(P).query(Pn)[1]]).sum(1).mean()<0: Tn=Tn[:,::-1]
Pn=push(Pn,D); print('Netz',n,len(Tn),'Rand',top.sum(),hem.sum())
np.savez('w/hose.npz',P=Pn,W=Wn_,top=top,hem=hem,T=Tn,F=F)
# --- ruhiger Ablauf nur über die Beugetiefe
NS=300; V0=40; S=np.r_[np.zeros(V0),np.linspace(0,1,NS+1)**2,np.ones(30)]; armu=sum(Ws[:,B[n]] for n in order if any(k in n for k in('hand','index','middle','ring','pinky','thumb','lowerarm','upperarm'))); kp=(X0[T2][:,:,1].mean(1)>110)&(X0[T2][:,:,1].mean(1)<440)&(armu[T2].max(1)<.05); u,inv=np.unique(T2[kp],return_inverse=True); Tb=inv.reshape(-1,3); Yb=[];Yg=[]; ca={}
# Stoßkörper: Gesäßfalte aufgefüllt, Stoff spannt sich von einer Seite zur anderen
Xk=X0.copy(); wk=np.clip((26-np.abs(X0[:,0]))/8,0,1)*np.clip((-X0[:,2]-2)/8,0,1)*np.clip((X0[:,1]-255)/12,0,1)*np.clip((345-X0[:,1])/10,0,1)*(armu<.05); En=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0); An=sp.coo_matrix((np.ones(len(En)*2),(np.r_[En[:,0],En[:,1]],np.r_[En[:,1],En[:,0]])),shape=(len(X0),)*2).tocsr(); An=sp.diags(1/np.asarray(An.sum(1)).ravel())@An; n0=vnorm(X0,T2); hint=np.array([0,-.35,-1.]); hint/=np.linalg.norm(hint)
for _ in range(400): dk=(An@Xk-Xk); h_=dk@hint; Xk+=(np.maximum(h_,0)*wk*.9)[:,None]*hint
print('Falte aufgefüllt bis px',np.linalg.norm(Xk-X0,axis=1).max().round(1))
for a in S:
    k=round(a,6)
    if k not in ca: G,O=pose_s(a); ca[k]=(skin(G,O,Xk[u],Ws[u]).astype(np.float32),skin(G,O,Pn,Wn_).astype(np.float32))
    Yb.append(ca[k][0]); Yg.append(ca[k][1])
Yb,Yg=np.array(Yb),np.array(Yg); vorn=np.clip((Pn[:,2]+10)/25,0,1); pin=np.where(F>.92,1.,np.where(F<.14,.09,.002*vorn)); hb=np.clip((353-Pn[:,1])/20,0,1); L0f=np.stack([1+.012*hb*np.clip((Pn[:,2]+15)/20,0,1)-.03*np.clip((-Pn[:,2]-12)/15,0,1)*np.clip((Pn[:,1]-262)/14,0,1),1-.09*hb*np.clip((Pn[:,2]+5)/20,0,1)*np.clip((Pn[:,1]-255)/15,0,1)],1); kap=np.stack([S,1+0*S,0*S,0*S+1e6],1)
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
t_=np.sqrt(np.array([zeit(i/SF) for i in range(N1)]))*NS; a=np.floor(t_).astype(int).clip(0,NS-1); w=(t_-a)[:,None,None]; L=Y[a]*(1-w)+Y[a+1]*w; np.savez('w/loop.npz',Y=L.astype(np.float32)); np.savez('w/sport.npz',Y=Y[::2].astype(np.float32))
