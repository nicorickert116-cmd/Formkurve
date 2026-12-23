"""Bankdrücken und Klimmzug: Haltung aus Gelenkketten, Hände fest an der Stange. Liefert wie squat.py je Bild Weltdrehung und Ort aller Knochen."""
from squat import *
nz=lambda v:v/np.linalg.norm(v); rot=lambda v,a:R_(v,a); perp=lambda v,u:nz(v-u*(v@u)); ey=np.array([0,1.,0])
def arc(a,b,t=1.):
    a,b=nz(a),nz(b); c=np.cross(a,b); w=np.arctan2(np.linalg.norm(c),a@b); return R_(c,np.degrees(w)*t) if np.linalg.norm(c)>1e-9 else np.eye(3)
# seitengleiche Arme und Hände (Gelenke der linken Seite gelten gespiegelt auch rechts nur für Winkel, Orte bleiben)
HAND={}
for sd,sx in(('l',1),('r',-1)):
    h=J0[B['hand_'+sd]]; f0=nz(np.mean([J0[B[f'{n}_01_{sd}']] for n in('index','middle','ring','pinky')],0)-h); k0=perp(J0[B['index_01_'+sd]]-J0[B['pinky_01_'+sd]],f0); p0=np.cross(f0,k0)*(-sx); p0=p0 if p0[0]*sx<0 else -p0
    HAND[sd]=(np.stack([f0,k0,p0],1),nz(J0[B['lowerarm_'+sd]]-J0[B['upperarm_'+sd]]),nz(h-J0[B['lowerarm_'+sd]]))
GRIFF=dict(vor=36.5,ab=13.,fing=(62.,68.,58.),streck=18.)      # Stange liegt vor=.. Richtung Finger, ab=.. vor der Handfläche
def finger(sd):
    F0,_,_=HAND[sd]; h=J0[B['hand_'+sd]]; c=np.array([GRIFF['vor'],GRIFF['ab']]); aus={}
    for fi in('index','middle','ring','pinky'):
        P_=[F0.T@(J0[B[f'{fi}_0{k}_{sd}']]-h) for k in(1,2,3)]; k=Ws[:,B[f'{fi}_03_{sd}']]>.6; q=(X0[k]-h)@F0; P_.append(q[np.argsort(q[:,0])[-12:]].mean(0)); P_=np.array(P_)[:,[0,2]]; j=P_[0].copy(); th0=0.; o=[]
        for n,D in enumerate((9.2,8.9,8.4)):
            v=P_[n+1]-P_[n]; L=np.hypot(*v); r=np.arctan2(v[1],v[0]); T=np.arange(th0,th0+np.radians((95,112,80)[n]),.005); d=(c[1]-j[1])*np.cos(T)-(c[0]-j[0])*np.sin(T); g=np.nonzero(d<=D)[0]; t=T[g[0]] if len(g) else T[-1]; o.append(np.degrees(t-r)); j=j+L*np.array([np.cos(t),np.sin(t)]); th0=t
        aus[fi]=o
    return aus
def arm(sd,G,O,Bp,pw,pol,streck=None,tw0=1.):
    """Arm so beugen, dass die Hand die Stange bei Bp umschließt; pw: Richtung der Handfläche, pol: wohin der Ellbogen zeigt"""
    sx=1 if sd=='l' else -1; F0,u0,l0=HAND[sd]; st_=GRIFF['streck'] if streck is None else streck; iu,il,ih=(B[n+sd] for n in('upperarm_','lowerarm_','hand_')); C=O[iu]; L1,L2=np.linalg.norm(J0[il]-J0[iu]),np.linalg.norm(J0[ih]-J0[il]); k1=np.array([-sx,0,0.]); l=nz(Bp-C)
    for _ in range(12):
        lp=perp(l,k1); pp=perp(pw,k1); pp=perp(pp,lp); f1=lp*np.cos(np.radians(st_))-pp*np.sin(np.radians(st_)); p1=perp(pp,f1); Rh=np.stack([f1,k1,p1],1)@F0.T; W=Bp-f1*GRIFF['vor']-p1*GRIFF['ab']; D=min(np.linalg.norm(W-C),(L1+L2)*.995); K=knee(C,C+nz(W-C)*D,L1,L2,pol); l=nz(W-K)
    u=nz(K-C); Ru,Rl=scharnier(sd,u,l); tau=arm_setzen(sd,G,O,Ru,Rl,Rh,K,K+l*L2)
    ax0=F0[:,1]*(-sx); ax0=ax0 if (np.cross(ax0,F0[:,0])@F0[:,2])>0 else -ax0                                 # Beugeachse der Finger
    for fi in('index','middle','ring','pinky'):                                                               # jedes Fingerglied liegt außen an der Stange an
        for j,g in enumerate(FING[sd][fi]): i=B[f'{fi}_0{j+1}_{sd}']; p=par[i]; O[i]=O[p]+G[p]@(J0[i]-J0[p]); G[i]=Rh@R_(ax0,g)
    lo=lambda n:F0.T@(J0[B[n+sd]]-J0[B['hand_'+sd]]); t1,t2,t3=lo('thumb_01_'),lo('thumb_02_'),lo('thumb_03_'); sp_=F0.T@(X0[Ws[:,B['thumb_03_'+sd]]>.8].mean(0)-J0[B['hand_'+sd]])      # Daumen schließt um die Stange und liegt auf dem Zeigefinger
    for n,a_,b_ in(('thumb_01_',t2-t1,np.array([4.7,6.4,9.8])),('thumb_02_',t3-t2,np.array([5.6,-3.4,14.6])),('thumb_03_',sp_-t3,np.array([10.5,-8.,5.5]))):
        i=B[n+sd]; p=par[i]; O[i]=O[p]+G[p]@(J0[i]-J0[p]); G[i]=Rh@F0@arc(a_,b_)@F0.T
    return tau,np.linalg.norm(W-C)/(L1+L2),W
def twist(R,ax):
    from scipy.spatial.transform import Rotation as Ro
    q=Ro.from_matrix(R).as_quat(); a=2*np.arctan2(q[:3]@ax,q[3]); return np.degrees((a+np.pi)%(2*np.pi)-np.pi)
def arc_twist(R,ax,t): return R_(ax,twist(R,ax)*t)
def kette(Gp,pc,loc,G=None):
    """Rumpf, Hals, Kopf, Schlüsselbeine aus lokalen Drehungen"""
    G=np.tile(np.eye(3),(nb_,1,1)); O=J0.copy()
    for i,n in enumerate(order):
        p=par[i]
        if n=='Root': continue
        if n=='pelvis': G[i]=Gp; O[i]=pc; continue
        O[i]=O[p]+G[p]@(J0[i]-J0[p]); G[i]=G[p]@loc.get(n,np.eye(3))
    return G,O
def bein(sd,G,O,A,pol,Rf):
    """Oberschenkel wie abgestimmt (dazu passt die Hose), Unterschenkel vom anatomischen Knie; der Fuß rückt dafür auf dem Boden nach"""
    JA=ALT.J0; H=O[B['thigh_'+sd]]; rH,rK,rA=(JA[B[n+sd]] for n in('thigh_','calf_','foot_')); K=knee(H,A,np.linalg.norm(rK-rH),np.linalg.norm(rA-rK),pol); sx=1 if sd=='l' else -1; fr=np.array([np.sin(np.radians(8))*sx,0,np.cos(np.radians(8))]); it,ic,iF=(B[n+sd] for n in('thigh_','calf_','foot_'))
    G[it]=frame(K-H,pol)@frame(rK-rH,fr).T; O[ic]=H+G[it]@(J0[ic]-J0[it]); L=np.linalg.norm(J0[iF]-J0[ic]); d=A-O[ic]; A=np.array([A[0],A[1],O[ic][2]+np.sqrt(max(L*L-d[0]**2-d[1]**2,0))]); unterschenkel(sd,G,O,A,pol); O[iF]=A; G[iF]=Rf; i=B['ball_'+sd]; O[i]=A+Rf@(J0[i]-J0[iF]); G[i]=Rf
def bein_bank(sd,sx,G,O,kh=176.,az=33.,fx=-4.):
    """Auf der Bank: Oberschenkel fast waagerecht und nach außen, Unterschenkel fast senkrecht, Füße flach knapp hinter dem Knie"""
    it,ic,iF,ib=(B[n+sd] for n in('thigh_','calf_','foot_','ball_')); H=O[it]; L1,L2=np.linalg.norm(J0[ic]-J0[it]),np.linalg.norm(J0[iF]-J0[ic]); dy=kh-H[1]; q=np.sqrt(L1*L1-dy*dy); a=np.radians(az); K=H+np.array([sx*q*np.sin(a),dy,q*np.cos(a)]); y=J0[iF][1]; A=np.array([K[0]+sx*fx,y,K[2]-np.sqrt(max(L2*L2-(kh-y)**2-fx*fx,0))])
    fr=np.array([np.sin(np.radians(8))*sx,0,np.cos(np.radians(8))]); pl=nz(nz(K-H)+nz(K-A)); G[it]=frame(K-H,pl)@frame(J0[ic]-J0[it],fr).T; G[ic]=frame(A-K,pl)@frame(J0[iF]-J0[ic],fr).T; O[ic]=K; O[iF]=A; Rf=R_(ey,sx*(az-8.)*.75); G[iF]=G[ib]=Rf; O[ib]=A+Rf@(J0[ib]-J0[iF])
# ---------- Bankdrücken ----------
BANK=dict(y=157.,griff=126.,zu=48.)
def bank(s,c=0.):
    """s: 0 = Arme gestreckt, 1 = Stange an der Brust; c: wie viel dicker die Brust ist als bei Stufe 2"""
    Gp=R_(ex,-90+BANK.get('gam',0.)); loc={'spine_01':R_(ex,2.5),'spine_02':R_(ex,.5),'spine_03':R_(ex,-4.),'neck_01':R_(ex,BANK.get('hals',5.)),'head':R_(ex,2.)}
    for sd,sx in(('l',1),('r',-1)): loc['clavicle_'+sd]=R_(ey,sx*lerp(3.,9.,s))@R_(ez,-sx*lerp(1.,4.,s))
    G,O=kette(Gp,np.array([J0[1][0],BANK['py'],BANK['pz']]),loc)
    for sd,sx in(('l',1),('r',-1)): bein_bank(sd,sx,G,O)
    ob=np.array([0,BANK['oben'],BANK['zoben']]); un=np.array([0,BANK['unten']+c,BANK['zunten']]); w=ease(s) if False else s; P_=ob+(un-ob)*w; P_=P_+np.array([0,0,BANK.get('bogen',0.)*np.sin(np.pi*w)])
    inf={}
    for sd,sx in(('l',1),('r',-1)): inf[sd]=arm(sd,G,O,P_+np.array([sx*BANK['griff'],0,0]),np.array([0,.0,1.]),nz(np.array([sx*.62,-.70,.42])))
    return G,O,P_,inf
# ---------- Klimmzug ----------
ZUG=dict(y=712.,griff=126.,z=0.)
def zug(s,dz=None,hy=None):
    """s: 0 = hängen, 1 = Kinn über der Stange"""
    be=lerp(2.,13.,s); Gp=R_(ex,-be-4.*(1-s)); loc={'spine_01':R_(ex,lerp(2,-2,s)),'spine_02':R_(ex,lerp(1,-4,s)),'spine_03':R_(ex,lerp(0,-4,s)),'neck_01':R_(ex,lerp(4.,2,s)),'head':R_(ex,lerp(2.,8.,s))}
    for sd,sx in(('l',1),('r',-1)): loc['clavicle_'+sd]=R_(ez,sx*lerp(27.,9.,s))@R_(ey,sx*lerp(0.,8.,s))
    G,O=kette(Gp,np.zeros(3),loc); sch=(O[B['upperarm_l']]+O[B['upperarm_r']])/2; ziel=np.array([0,ZUG['y']-(lerp(ZUG['h0'],ZUG['h1'],s) if hy is None else hy),ZUG['z']-(np.interp(s,ZUG['ds'],ZUG['dz']) if dz is None else dz)]); v=ziel-sch; v[0]=0; O=O+v
    for sd,sx in(('l',1),('r',-1)):                                    # Knie locker angewinkelt, Füße hinten fast zusammen, Fußspitzen hängen; links und rechts nicht ganz gleich
        th=Gp@R_(ex,-9.+sx*1.5)@R_(ez,-sx*2.5); i,j,k,l=(B[n+sd] for n in('thigh_','calf_','foot_','ball_')); G[i]=th; O[j]=O[i]+th@(J0[j]-J0[i]); G[j]=th@R_(ez,-sx*1.5)@R_(ex,71.-sx*5.)@R_(ey,-sx*2.); O[k]=O[j]+G[j]@(J0[k]-J0[j]); G[k]=G[j]@R_(ex,36.)@R_(ey,-sx*4.); O[l]=O[k]+G[k]@(J0[l]-J0[k]); G[l]=G[k]
    P_=np.array([0,ZUG['y'],ZUG['z']]); inf={}
    for sd,sx in(('l',1),('r',-1)): inf[sd]=arm(sd,G,O,P_+np.array([sx*ZUG['griff'],0,0]),np.array([0,0,1.]),nz(np.array([sx*lerp(.9,.55,s),lerp(-.4,-.9,s),lerp(.35,.18,s)])),streck=lerp(4.,16.,s))
    return G,O,P_,inf
FING={sd:finger(sd) for sd in 'lr'}
HEAD=Ws[:,B['head']]>.9; ARMV=sum(Ws[:,i] for i in ARMK)>.3; mK_=beckenmaske(X0,Ws); XM=[X0+np.load('w/stufen.npz')['D3'],X0+1.7*np.load('w/stufen.npz')['D4'],X0]
def einrichten():
    # Bank: Rücken und Gesäß liegen auf dem Polster, Stange unten auf Höhe der Brustwarzen
    BANK.update(py=200.,pz=0.,oben=400.,zoben=0.,unten=300.,zunten=0.); lo,hi=-10.,25.; hinten=~ARMV&(X0[:,2]<0); po=hinten&(X0[:,1]>270)&(X0[:,1]<345); ob_=hinten&(X0[:,1]>440)&(X0[:,1]<520)
    for _ in range(16):
        BANK['gam']=(lo+hi)/2; G,O,_,_=bank(0.); Y=skin(G,O,X0,Ws,mK_); a,b=np.percentile(Y[po,1],2),np.percentile(Y[ob_,1],2); lo,hi=(lo,BANK['gam']) if a<b else (BANK['gam'],hi)
    BANK['py']+=BANK['y']-1.5-min(a,b)
    lo,hi=-32.,30.                                                     # Hinterkopf liegt auf
    for _ in range(14): BANK['hals']=(lo+hi)/2; G,O,_,_=bank(0.); Y=skin(G,O,X0,Ws,mK_); h_=Y[HEAD,1].min(); lo,hi=(BANK['hals'],hi) if h_<BANK['y']-1 else (lo,BANK['hals'])
    G,O,_,_=bank(0.); Y=skin(G,O,X0,Ws,mK_); br=~ARMV&(np.abs(X0[:,0])<60)&(np.abs(X0[:,1]-447)<5)&(X0[:,2]>0); sch=O[B['upperarm_l']]; BANK['zunten']=float(np.median(Y[br,2])); BANK['unten']=float(Y[~ARMV&(np.abs(Y[:,2]-BANK['zunten'])<6)&(np.abs(X0[:,0])<75)][:,1].max())+5.6; BANK['zoben']=float(sch[2])+6.; L=np.linalg.norm(J0[B['lowerarm_l']]-J0[B['upperarm_l']])+np.linalg.norm(J0[B['hand_l']]-J0[B['lowerarm_l']])
    lo,hi=sch[1]+100,sch[1]+240
    for _ in range(20): BANK['oben']=(lo+hi)/2; f=max(v[1] for v in bank(0.)[3].values()); lo,hi=(lo,BANK['oben']) if f>.975 else (BANK['oben'],hi)
    print('Bank',{k:round(v,1) for k,v in BANK.items()},'Schulter',sch.round(1),'Kopf unten',Y[HEAD,1].min().round(1))
    # Klimmzug: unten Arme fast gestreckt, oben Kinn über der Stange, Gesicht streift die Stange nicht
    ZUG.update(ds=[0,1],dz=[8.,45.],h0=180.,h1=60.); lo,hi=120.,230.
    for _ in range(20): m=(lo+hi)/2; f=max(v[1] for v in zug(0.,8.,m)[3].values()); lo,hi=(lo,m) if f>.978 else (m,hi)
    ZUG['h0']=(lo+hi)/2; G,O,P_,_=zug(1.,45.,60.); Y=skin(G,O,X0,Ws,mK_); kinn=Y[HEAD&(X0[:,2]>25)&(X0[:,1]<575),1].min(); ZUG['h1']=60.-(P_[1]+9.-kinn); print('Kinn',kinn.round(1),'h',round(ZUG['h0'],1),round(ZUG['h1'],1))
    S=np.linspace(0,1,15); D=[]
    for s in S:
        n=0.
        for X in XM: G,O,P_,_=zug(s,0.); Y=skin(G,O,X,Ws,mK_); k=~ARMV&(np.abs(Y[:,1]-P_[1])<9)&(np.abs(Y[:,0])<100); n=max(n,(Y[k,2].max()+9.) if k.any() else 0.)
        D.append(max(lerp(8.,30.,s),n))
    from scipy.ndimage import maximum_filter1d,gaussian_filter1d
    ZUG['ds']=S; ZUG['dz']=gaussian_filter1d(maximum_filter1d(np.array(D),3),1.3,mode='nearest'); print('Abstand',np.round(D,0),np.round(ZUG['dz'],0))
einrichten()
E_=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0); Ad_=sp.coo_matrix((np.ones(len(E_)*2),(np.r_[E_[:,0],E_[:,1]],np.r_[E_[:,1],E_[:,0]])),shape=(len(X0),)*2).tocsr(); Wl=sp.diags(1/np.asarray(Ad_.sum(1)).ravel())@Ad_
def gl(v,k,m=None):
    for _ in range(k): v=v+(.6 if m is None else .6*m)*(Wl@v-v)
    return v
def drehung(A,C_):
    """örtliche Drehung von Fläche A nach C_ (je Punkt aus den Nachbarn)"""
    n=len(A); S=np.zeros((n,3,3)); co=Ad_.tocoo(); da=A[co.col]-A[co.row]; dc=C_[co.col]-C_[co.row]
    for a in range(3):
        for b in range(3): S[:,a,b]=np.bincount(co.row,dc[:,a]*da[:,b],n)
    na,nc=vnorm(A,T2),vnorm(C_,T2); S+=np.einsum('vi,vj->vij',nc,na)*(np.trace(S,axis1=1,axis2=2)[:,None,None]*0+np.linalg.norm(S,axis=(1,2))[:,None,None]*.5); U,_,V=np.linalg.svd(S); d=np.sign(np.linalg.det(U@V)); U[:,:,2]*=d[:,None]; return U@V
_w=lambda *k:np.clip(sum(Ws[:,i] for i,n in enumerate(order) if any(a in n for a in k)),0,1); FESTH=gl((_w('hand','index','middle','ring','pinky','thumb','foot','ball')>.02).astype(float),4); FESTH=np.maximum(FESTH,_w('head')>.9)
MUSH=gl(((_w('clavicle','upperarm','lowerarm','spine_03','neck','calf')>.05)&(X0[:,1]<560)|(np.abs(X0[:,1]-166)<45)).astype(float),12)*(1-FESTH)*(1-mK_)
nz_=lambda v:v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9)
HB=Ws.argmax(1)                                                          # Leitknochen je Punkt: in seinem Achsenkreuz liegt der Ausgleich
def ausgleich(G,O,X=X0,K=70,K2=190):
    """Verschiebung (im Achsenkreuz des Leitknochens), die Schulter, Achsel und Ellbogen in dieser Haltung rund macht"""
    Y=skin(G,O,X,Ws,mK_); Z=None
    for k,m in((K,1-SCHU),(K2,SCHU)):
        Xs,Ys=gl(X,k),gl(Y,k); R=drehung(Xs,Ys); z=Ys+np.einsum('vij,vj->vi',R,X-Xs); Z=z*m[:,None] if Z is None else Z+z*m[:,None]
    d=(Z-Y)*MUSH[:,None]; Z=Y+d; N0=vnorm(X,T2); f=lambda N_:1-(N_*nz_(gl(N_,8))).sum(1); f0=f(N0); f0=f0*(1-ACHS*BW)+np.minimum(f0,.02)*ACHS*BW      # in der Achsel zählt auch die Falte aus dem Stand nicht
    for r in range(9):                                                    # Falten, die es in der Ruhelage nicht gibt, ausbügeln
        N_=vnorm(Z,T2); m=np.clip((f(N_)-f0-.10)/.18,0,1)*MUSH*BW*(_w('lowerarm')<.75); m=np.clip(gl(m,10)*3.2,0,1); m=np.maximum(m,np.clip(gl(np.clip((f(N_)-f0-.022)/.07,0,1)*SCHU*MUSH*BW,16)*4,0,1)); Z=gl(Z,110,m[:,None])
    Z=gl(Z,14,(ACHS*MUSH*BW*.7)[:,None])
    d=(Z-Y)*MUSH[:,None]; N1=np.einsum('vij,vj->vi',np.einsum('vb,bij->vij',Ws,G),N0); N2=vnorm(Y+d,T2);      # N1: so dreht die Seite die Flächenrichtung aus der Ruhelage mit
    return np.einsum('vji,vj->vi',G[HB],d),np.einsum('vji,vj->vi',G[HB],(N2-N1)*(np.clip(MUSH*12,0,1)*(1-mK_))[:,None])
SCHU=gl(((X0[:,1]>440)&(X0[:,1]<545)&(np.abs(X0[:,0])>30)&(_w('lowerarm')<.05)).astype(float),14)
BW=gl((np.hypot(np.abs(X0[:,0])-38,X0[:,1]-452)>13).astype(float),5)                          # Brustwarze bleibt, wie sie ist
ACHS=gl(((X0[:,1]>425)&(X0[:,1]<530)&(np.abs(X0[:,0])>38)&(np.abs(X0[:,0])<92)&(_w('lowerarm')<.05)).astype(float),10)
def mit(G,O,X,c): return skin(G,O,X,Ws,mK_)+np.einsum('vij,vj->vi',G[HB],c)
def stab(a,b,r,n=20):
    a,b=np.array(a,float),np.array(b,float); u=nz(b-a); h=perp(np.array([.3,.5,.8]),u); g=np.cross(u,h); w=np.arange(n)*2*np.pi/n; c=np.cos(w)[:,None]*h+np.sin(w)[:,None]*g; V=np.r_[a+c*r,b+c*r,[a,b]]; i=np.arange(n); j=(i+1)%n; return V,np.r_[np.c_[i,j,n+j],np.c_[i,n+j,n+i],np.c_[j,i,0*i+2*n],np.c_[n+i,n+j,0*i+2*n+1]]
if __name__=='__main__':
    was=sys.argv[1] if len(sys.argv)>1 and sys.argv[1] in('bank','zug') else None
def bildchen(Y,extra,th,box,S=2,N=None):
    V,T=[Y],[T2]; k=len(Y)
    for v,t in extra: V.append(v); T.append(t+k); k+=len(v)
    V=np.concatenate(V); T=np.concatenate(T); Nn=vnorm(V,T); PV=proj_np(V,np.array([th]),np.zeros((1,2))).copy(); PV[...,0]=(PV[...,0]-box[0])*S; PV[...,1]=(PV[...,1]-box[1])*S; H_,W_=int((box[3]-box[1])*S),int((box[2]-box[0])*S); I,Bc,Z=rast(PV,T,H_,W_); n=interp(Nn,T,I[0],Bc[0])@camR(th).T; n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9; g=np.nan_to_num((np.clip(n@nz(np.array([-.35,.6,.72])),0,1)*.75+np.clip(n@nz(np.array([.8,.2,.5])),0,1)*.2+.08)*235)*(I[0]>=0); g=np.where((I[0]>=len(T2)),g*.6+30,g); return g.clip(0,255).astype(np.uint8)
