"""Schritt 2: Gelenkverformung aus dem MHR-Körper. Er wird in jede Schlüsselhaltung der drei Übungen gestellt; der Avatar folgt an Knie, Ellbogen, Schulter seiner Oberfläche.
Ergebnis je Übung: Verschiebung und Flächenrichtung gegen die einfache Knochenverformung, im Achsenkreuz des Leitknochens -> w/gelenk_<übung>.npz"""
import time; t0=time.time(); from mensch import schluessel
from vorlage import *; sys.argv=['x']; import uebung as U; from uebung import bank,zug; from squat import pose_s
KEY=dict(squat=np.array([0,.05,.14,.28,.46,.66,.84,1.]),bench=np.linspace(0,1,7),pullup=np.linspace(0,1,8)); FU=dict(squat=lambda s:schluessel(s),bench=lambda s:bank(s,-2.)[:2],pullup=lambda s:zug(s)[:2])
# --- Formen je Körperstufe wie auf der Seite, Arme auf der Knochenlinie
j=np.argsort(-Ws,1)[:,:4]; w=np.take_along_axis(Ws,j,1); w/=w.sum(1,keepdims=True); wi=np.floor(w*255); wi[:,0]+=255-wi.sum(1); Wq=np.zeros_like(Ws); np.put_along_axis(Wq,j,wi/255,1); HB=j[:,0]; mk=beckenmaske(X0,Ws); ST='01345'; d=np.load('w/stufen.npz')
src=open('ueb_pack.py').read(); a=src.index("# Mittellinie der Arme"); b=src.index("print('Armversatz"); exec(src[a:b])
sj=json.load(open('seite4/stufen.json')); fo=np.frombuffer(base64.b64decode(sj['form']),'<i2').reshape(-1,nu,3)
def schieb(q):
    k=np.array(kurv[q]).reshape(2,NT,3); t=tau/2*(NT-1); i=np.minimum(t.astype(int),NT-2); u=(t-i)[:,None]; return (k[seite,i]*(1-u)+k[seite,i+1]*u)*fade[:,None]
ROH=[XP]+[XP+fo[q]/32767*sj['ds'][q] for q in(0,1,2)]; ROH.append(ROH[2]+1.5*fo[3]/32767*sj['ds'][3]); MITTE=[XP]+[ROH[q+1]-schieb(q) for q in(0,1,2)]; MITTE.append(MITTE[2]+1.5*(fo[3]/32767*sj['ds'][3]-schieb(3))); ANK=['2','0','1','3','1+Fett']
# --- Ruhe: ein Skelett für alle, Formwerte je Stufe
def formfit(X,p,f0,n=170):
    N=vnorm(X,T2); f=f0.clone().requires_grad_(); opt=torch.optim.Adam([f],lr=.06); Xt,Nt=(torch.tensor(q,dtype=torch.float32) for q in(X,N)); wahl=np.arange(0,len(X),3); ge=torch.ones(len(X)); ge[torch.tensor(KOPF)]=.05; ge[torch.tensor(FINGER)]=.1
    for it in range(n):
        opt.zero_grad(); v=punkte(f,p,False)[0][0]*CM; nm=tnorm(v,FT)
        if it%6==0:
            with torch.no_grad(): vn=np.c_[v.numpy(),nm.numpy()*14]; av_=torch.tensor(cKDTree(vn).query(np.c_[X[wahl],N[wahl]*14],workers=2)[1]); bv=torch.tensor(cKDTree(np.c_[X,N*14]).query(vn,workers=2)[1])
        hu=lambda q:64*((1+(q/8)**2).sqrt()-1); e=(hu(((v[av_]-Xt[wahl])*Nt[wahl]).sum(1))*ge[wahl]).mean()*2+(hu(((v-Xt[bv])*nm).sum(1))*ge[bv]).mean()+3e-2*(f**2).sum(); e.backward(); opt.step()
    return f.detach()
import os
if os.path.exists('w/vorlage.npz'): q=np.load('w/vorlage.npz'); p=torch.tensor(q['p']); FO=torch.tensor(q['f'])
else:
    p,f,_=ruhefit(XP); FO=[f]+[formfit(X,p,f) for X in MITTE[1:]]; FO=torch.cat(FO); np.savez('w/vorlage.npz',p=p.numpy(),f=FO.numpy())
print('Ruhe',round(time.time()-t0),flush=True)
# --- Haltung: starre Bereiche (Gliedmitte, Rumpf, Hand, Fuß) decken sich mit dem Avatar
with torch.no_grad(): VR=[punkte(FO[a:a+1],p,True)[0][0].numpy()*CM for a in range(5)]; VR0=punkte(FO[:1],p,False)[0][0].numpy()*CM
def lage(k,a_,b_): return ((X0-J0[B[a_]])@(J0[B[b_]]-J0[B[a_]]))/((J0[B[b_]]-J0[B[a_]])@(J0[B[b_]]-J0[B[a_]]))
sw=lambda *k:sum(Ws[:,i] for i,n in enumerate(order) if any(q in n for q in k)); zone=np.zeros(len(X0),int); y=X0[:,1]; z_=1
for sd in 'lr':
    for a_,b_,ks,lo_,hi_ in(('thigh_','calf_',('thigh_'+sd,),.30,.80),('calf_','foot_',('calf_'+sd,),.22,.85),('upperarm_','lowerarm_',('upperarm_'+sd,'upperarm0_'+sd),.38,.80),('lowerarm_','hand_',('lowerarm_'+sd,'lowerarm2_'+sd,'lowerarm3_'+sd),.25,.92)):
        t=lage(0,a_+sd,b_+sd); zone[(sw(*ks)>.9)&(t>lo_)&(t<hi_)]=z_; z_+=1
    zone[(Ws[:,B['hand_'+sd]]>.95)]=z_; z_+=1; zone[(sw('foot_'+sd)>.95)]=z_; z_+=1
zone[(sw('pelvis')>.55)&(y>262)&(y<325)]=z_; zone[(sw('spine_02','spine_03')>.93)&(y>395)&(y<470)&(np.abs(X0[:,0])<45)]=z_+1; zone[(sw('spine_01','spine_02')>.93)&(y>345)&(y<395)]=z_+2; zone[(sw('head')>.95)]=z_+3; NZ=z_+4
NR0=vnorm(VR0,FM); na=cKDTree(np.c_[XP,vnorm(XP,T2)*14]).query(np.c_[VR0,NR0*14],workers=2)[1]; zm=zone[na]; ab=np.linalg.norm(XP[na]-VR0,axis=1); km=np.nonzero((zm>0)&(ab<14))[0]; gz=1/np.maximum(np.bincount(zm[km],minlength=NZ),1); gw=torch.tensor(gz[zm[km]]*np.where(zm[km]==NZ-1,.3,np.where(zm[km]==NZ-4,.08,1.)),dtype=torch.float32); kt=torch.tensor(km)
POS=sorted(HALT+[i for i,n in enumerate(NAMEN) if n.startswith('spine') and n.endswith('_flexible') and 'length' not in n]); pf=torch.zeros(204); pf[POS]=1; FEST=[i for i in POS if any(k in NAMEN[i] for k in('thumb','index','middle','ring','pinky'))]; pf[FEST]=0
for n_ in NAMEN:
    if n_.startswith('spine') and n_.endswith('_flexible') and 'length' not in n_: GRENZ[PI[n_]]=(-.35,.35)
    if 'clavicle_rx' in n_: GRENZ[PI[n_]]=(-.3,.3)
def haltungen_(Gs,Os,n=520,q0=None):
    Z=[]
    for G,O in zip(Gs,Os):
        Y=skin(G,O,XP,Wq,mk); i=na[km]; R=np.einsum('vb,bij->vij',Wq[i],G); u_,_,v_=np.linalg.svd(R); R=u_@v_; Z.append(Y[i]+np.einsum('vij,vj->vi',R,VR0[km]-XP[i]))
    Z=torch.tensor(np.array(Z),dtype=torch.float32); K=len(Z); q=p.repeat(K,1) if q0 is None else q0; dq=torch.zeros(K,204,requires_grad=True); opt=torch.optim.Adam([dq],lr=.05); f1=FO[:1].repeat(K,1)
    # Start: Wurzel grob ausrichten
    with torch.no_grad(): v0=torch.tensor(VR0[km],dtype=torch.float32); 
    for it in range(n):
        opt.zero_grad(); v=punkte(f1,q+dq*pf,False)[0][:,kt]*CM; e2=((v-Z)**2).sum(2); e=((64*((1+e2/64).sqrt()-1))*gw).sum(1).sum()/NZ+.6*(dq*pf)[:,[PI[k] for k in NAMEN if 'spine' in k and k in PI and PI[k] in POS]].pow(2).sum()+.05*(dq*pf)[:,[i for i in POS if i>5]].pow(2).sum()+200*grenze(q+dq*pf); e.backward(); opt.step()
        if it in(int(n*.45),int(n*.75)): [g.__setitem__('lr',g['lr']*.35) for g in opt.param_groups]
    r=(e2.detach()*gw).sum(1)/NZ; print('  Restabstand px',np.sqrt(r.numpy()).round(1),flush=True); return (q+dq*pf).detach(),Z.numpy(),r.numpy()
def haltungen(Gs,Os):
    """verirrte Anpassungen starten von der nächsten guten Haltung neu"""
    q,Z,r=haltungen_(Gs,Os)
    for v in range(3):
        gut=r<max(2.2*np.median(r),1e-3)
        if gut.all(): break
        bad=np.nonzero(~gut)[0]; ok=np.nonzero(gut)[0]; q0=torch.stack([q[ok[np.abs(ok-b).argmin()]] for b in bad]); q1,_,r1=haltungen_(np.asarray(Gs)[bad],np.asarray(Os)[bad],420,q0)
        for i,b in enumerate(bad):
            if r1[i]<r[b]: q[b]=q1[i]; r[b]=r1[i]
        print('  neu gestartet',bad,np.sqrt(r[bad]).round(1),flush=True)
    return q,Z
# --- Bindung: gewichtete Nachbarn auf dem MHR-Körper (gleiche Körperteile, ähnliche Flächenrichtung)
sk_i=np.load('/home/claude/mhr/k/assets/lod1.npz'); si,sg=sk_i['skin_indices'],sk_i['skin_weights']; tn=lambda ks:np.array([any(k in g for k in ks) for g in GEL]); teil=lambda ks:(sg*tn(ks)[si]).sum(1)
AM=teil(('uparm','lowarm','wrist','pinky','ring','middle','index','thumb')); UM=teil(('lowarm','wrist','pinky','ring','middle','index','thumb')); LM=teil(('upleg','lowleg','foot','talo','subt','transv','ball')); WM=teil(('lowleg','foot','talo','subt','transv','ball'))
AX=sw('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb'); UX=sw('lowerarm','hand','index','middle','ring','pinky','thumb'); LX=sw('thigh','calf','foot','ball'); WX=sw('calf','foot','ball')
def binden(X,V):
    N,Nv=vnorm(X,T2),vnorm(V,FM); si_=np.sign(X[:,0]); sv=np.sign(V[:,0]); fx=np.c_[X,N*16,AX*34,UX*26,LX*20,WX*26,si_*LX*30]; fv=np.c_[V,Nv*16,AM*34,UM*26,LM*20,WM*26,sv*LM*30]; D,I=cKDTree(fv).query(fx,k=14,workers=2); g=np.exp(-((D-D[:,:1]*.8)/6.)**2)+1e-9; return I,g/g.sum(1,keepdims=True)
# --- Restabweichung der starren Bereiche weich herausnehmen: danach liegen Gliedmitte und Rumpf genau auf dem Avatar
def zonengewicht():
    q=np.load('/home/claude/mhr/k/assets/lod1.npz'); si,sg=q['skin_indices'],q['skin_weights']; g=np.zeros((len(sg),NZ-1)); HA=('wrist','pinky','ring','middle','index','thumb'); FU_=('foot','talocrural','subtalar','transversetarsal','ball')
    def zu(n):
        for o,sd in((0,'l_'),(6,'r_')):
            if n.startswith(sd):
                for i,ks in enumerate((('upleg',),('lowleg',),('uparm',),('lowarm',),HA,FU_)):
                    if any(k in n[2:] for k in ks): return o+i
                if 'clavicle' in n: return 13
        if any(k in n for k in('neck','head','jaw','eye','teeth','tongue')): return 15
        return {'c_spine0':14,'c_spine1':14,'c_spine2':13,'c_spine3':13}.get(n[:8],12)
    zuo=np.array([zu(n) for n in GEL])
    for k in range(sg.shape[1]): np.add.at(g,(np.arange(len(g)),zuo[si[:,k]]),sg[:,k])
    E=np.unique(np.sort(np.concatenate([FM[:,[0,1]],FM[:,[1,2]],FM[:,[2,0]]]),1),axis=0); A=sp_.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(len(g),)*2).tocsr(); W=sp_.diags(1/np.asarray(A.sum(1)).ravel())@A
    for _ in range(10): g=g+.6*(W@g-g)
    return g/g.sum(1,keepdims=True).clip(1e-6)
import scipy.sparse as sp_
ZG=zonengewicht()
def rest(V,Zk):
    '''V: MHR-Punkte (Stufe 2) in der Haltung, Zk: Ziel der starren Punkte km -> starre Bewegung je Bereich'''
    T=[]
    for z in range(1,NZ):
        k=zm[km]==z; a_,b_=V[km[k]],Zk[k]; ca,cb=a_.mean(0),b_.mean(0); u,_,v=np.linalg.svd((b_-cb).T@(a_-ca)); D=u@np.diag([1,1,np.sign(np.linalg.det(u@v))])@v
        if z in(3,4,9,10):                                                # Arm: Drehung um die eigene Achse nicht erzwingen, der Ellbogen bestimmt sie
            e=np.linalg.svd(a_-ca,full_matrices=False)[2][0]; f=D@e; c=np.cross(e,f); si_,co=np.linalg.norm(c),e@f; c/=max(si_,1e-9); K_=np.array([[0,-c[2],c[1]],[c[2],0,-c[0]],[-c[1],c[0],0]]); D=np.eye(3)+si_*K_+(1-co)*K_@K_
        T.append((D,ca,cb))
    return T
def setzen(V,T): return sum(ZG[:,z:z+1]*((V-ca)@R.T+cb) for z,(R,ca,cb) in enumerate(T))
def melden(T): print('   Rest je Bereich px/Grad '+' '.join('%.0f/%.0f'%(np.linalg.norm(ca-cb),np.degrees(np.arccos(np.clip((np.trace(R)-1)/2,-1,1)))) for R,ca,cb in T))
Ev=np.unique(np.sort(np.concatenate([FM[:,[0,1]],FM[:,[1,2]],FM[:,[2,0]]]),1),axis=0); Er=np.r_[Ev,Ev[:,::-1]]
def dreh(V,Z):
    """örtliche Drehung je MHR-Punkt von Ruhe V nach Haltung Z"""
    a,b=V[Er[:,1]]-V[Er[:,0]],Z[Er[:,1]]-Z[Er[:,0]]; S_=np.zeros((len(V),3,3)); L=np.linalg.norm(a,axis=1).mean()**2
    for i in range(3):
        for k in range(3): S_[:,i,k]=np.bincount(Er[:,0],b[:,i]*a[:,k],len(V))
    n1,n2=vnorm(V,FM),vnorm(Z,FM); S_+=np.einsum('vi,vj->vij',n2,n1)*L*3; u,_,v=np.linalg.svd(S_); s=np.sign(np.linalg.det(u@v)); u[:,:,2]*=s[:,None]; return u@v
# --- Wo die Vorlage gilt: Arme, Schultern, Beine unter der Hose heraus; nicht Hände, Füße, Kopf, unter der Hose
st=st_; E_=U.E_; Wl=U.Wl; gl=U.gl; hand=sw('hand','index','middle','ring','pinky','thumb'); fuss=sw('foot','ball'); kopf=sw('head')
bein=(LX>.5)*st(232,205,y); arm_=AX.clip(0,1); schulter=(1-st(44,84,np.minimum(*[np.linalg.norm((X0-J0[B['upperarm_'+q]])*[1,.8,1],axis=1) for q in 'lr'])))*(1-kopf); MASKE=np.maximum(np.maximum(bein,arm_),schulter*(LX<.1))*(1-st(.02,.5,hand))*(1-st(.35,.95,fuss)); MASKE=gl(MASKE.astype(float),6)*(1-st(.3,.9,hand))*(1-(kopf>.8))
ACHSEL=gl(np.max([np.exp(-(np.linalg.norm((X0-(J0[B['upperarm_'+q]]+np.array([(-4,4)[q=='r'],-42,-8])))*[1,.72,.8],axis=1)/29)**2) for q in 'lr'],0),4)
def glatt(X,Z,Rv):
    '''Feinform der Ruhelage auf geglätteter Lage: nimmt Zacken aus der Übertragung, in der Achsel stärker'''
    def st_(n): r=orth(gl(Rv.reshape(-1,9),n)); return gl(Z,n)+np.einsum('vij,vj->vi',r,X-gl(X,n))
    a,b,c_=st_(3),st_(60),st_(24); w=st(.15,.6,ACHSEL)[:,None]; w2=OBEN[:,None]; a=a*(1-w2)+gl(c_,6,w2)*w2; return gl(a*(1-w)+b*w,45,st(.12,.55,ACHSEL)[:,None])
def buegeln(Z,N0,M):
    '''Falten an Schulter und Achsel, die es in der Ruhelage nicht gibt, ausbügeln'''
    f=lambda N_:1-(N_*U.nz_(gl(N_,8))).sum(1); f0=np.minimum(f(N0),.03)
    for r in range(5): m=np.clip((f(vnorm(Z,T2))-f0-.05)/.12,0,1)*M; m=np.clip(gl(m,12)*3,0,1); Z=gl(Z,60,m[:,None])
    return Z
BUEG=np.max([np.exp(-(np.linalg.norm(X0-(J0[B['upperarm_'+q]]+np.array([(-6,6)[q=='r'],-8,0])),axis=1)/48)**4) for q in 'lr'],0)
OBEN=gl(np.max([st(1.,.62,np.linalg.norm((X0-(J0[B['upperarm_'+q]]+np.array([(-14,14)[q=='r'],14,2])))*[1,1.1,1],axis=1)/50) for q in 'lr'],0),6)
def beuge(Z,O):
    '''Beugefalte innen an Ellbogen und Knie glätten, damit sich die Haut dort nicht zackig durchdringt'''
    for sd in 'lr':
        for a_,b_,c_,r in(('upperarm_','lowerarm_','hand_',23),('thigh_','calf_','foot_',27)):
            pa,pb,pc=(O[B[q+sd]] for q in(a_,b_,c_)); u,v=(pa-pb)/np.linalg.norm(pa-pb),(pc-pb)/np.linalg.norm(pc-pb); f=st(-.3,.45,u@v)
            if f<=0: continue
            d=u+v; d/=np.linalg.norm(d); q=Z-pb; m=np.exp(-(np.linalg.norm(q-d*7,axis=1)/r)**4)*st(-2,9,q@d)*f; m[(sw(a_+sd,b_+sd,a_[:-1]+'0_'+sd)<.3)]=0; m=gl(m,3); Z=gl(Z,40,.85*m[:,None])
    return Z
def orth(M): u,_,v=np.linalg.svd(M.reshape(-1,3,3)); s_=np.sign(np.linalg.det(u@v)); u[:,:,2]*=s_[:,None]; return u@v
if __name__=='__main__':
    H={}

    for name in(os.environ.get("NUR","").split() or KEY):
        S=KEY[name]; GO=[FU[name](s) for s in S]; Gs=np.array([g[0] for g in GO]); Os=np.array([g[1] for g in GO]); print(name,flush=True); q,Zi=haltungen(Gs,Os)
        with torch.no_grad(): V=punkte(FO[:1].repeat(len(S),1),q,True)[0].numpy()*CM
        REST=[rest(V[k],Zi[k]) for k in range(len(S))]; [melden(T) for T in REST]; C=np.zeros((5,len(S),len(X0),3),np.float32); Nn=C.copy()
        for a in range(5):
            Xc,Xr=MITTE[a],(MITTE[a] if name!='squat' else ROH[a]); I,g=binden(Xc,VR[a]); N0_=vnorm(Xr,T2)
            with torch.no_grad(): V=punkte(FO[a:a+1].repeat(len(S),1),q,True)[0].numpy()*CM
            for k in range(len(S)):
                if name=='squat' and k==0: continue
                G,O=Gs[k],Os[k]; TT=REST[k]; V[k]=setzen(V[k],TT); R=dreh(VR[a],V[k]); Rv=orth(np.einsum('vk,vkij->vij',g,R[I])); Z=(g[...,None]*(V[k][I]+np.einsum('vkij,vkj->vki',R[I],Xc[:,None]-VR[a][I]))).sum(1); Z=glatt(Xc,Z,Rv); Z=buegeln(Z,N0_,BUEG if name!='squat' else BUEG*.8); Z=beuge(Z,O); Y=skin(G,O,Xr,Wq,mk); Yc=skin(G,O,Xc,Wq,mk); m=MASKE[:,None]; Zz=Yc+(Z-Yc)*m
                C[a,k]=np.einsum('vji,vj->vi',G[HB],Zz-Y); Mr=np.einsum('vb,bij->vij',Wq,G); N1=np.einsum('vij,vj->vi',Mr,N0_); N2=vnorm(Zz,T2); mn=np.clip(np.abs(Zz-Y).max(1)/.15,0,1)*(1-mk); Nn[a,k]=np.einsum('vji,vj->vi',G[HB],(N2-N1)*mn[:,None])
            print('  Stufe',ANK[a],'Verschiebung 99%%/max px %.1f %.1f'%(np.percentile(np.linalg.norm(C[a],axis=-1),99),np.linalg.norm(C[a],axis=-1).max()),round(time.time()-t0),flush=True)
        np.savez(f'w/gelenk_{name}.npz',C=C,N=Nn,S=S,q=q.numpy(),G=Gs,O=Os)
