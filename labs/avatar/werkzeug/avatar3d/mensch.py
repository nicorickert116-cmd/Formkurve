"""Kniebeuge nach einer echten Aufnahme (CMU Motion Capture 86_02, drei Wiederholungen): Ablauf von Hüfte, Rumpf, Kopf und die kleinen seitlichen Bewegungen stammen vom Menschen,
die Haltung ist auf den Avatar übertragen (Füße fest, Schwerpunkt über dem Fuß). Arme gehen als Gegengewicht nach vorn und schwingen mit Trägheit nach."""
import sys; sys.path.insert(0,'/home/claude/mocap/py')
from squat import *; from squat import _teil; import glob; from bvh import lies; from scipy.ndimage import gaussian_filter1d as gf; from scipy.spatial.transform import Rotation as Ro
FPS_=30; DEHN=1.26                                     # etwas ruhiger als die Aufnahme
ey=np.array([0,1.,0]); st01=lambda t:(lambda q:q*q*(3-2*q))(np.clip(t,0,1)); nz=lambda v:np.asarray(v,float)/np.linalg.norm(v); _n=nz
def aufnahme(f='86_02',a=1040,e=1960):
    b=lies(glob.glob(f'/home/claude/mocap/cmu/data/*/{f}.bvh')[0]); N=b['n']; P=b['P'][a:e]; p=lambda n:P[:,N.index(n)]; un=lambda v:v/np.linalg.norm(v,axis=-1,keepdims=True); x=un((p('LeftUpLeg')-p('RightUpLeg')).mean(0)*[1,0,1]); z=np.cross(x,[0,1.,0]); g=lambda v:gf(v,4.,mode='nearest')
    L=np.linalg.norm(p('LeftUpLeg')-p('LeftLeg'),axis=1).mean()+np.linalg.norm(p('LeftFoot')-p('LeftLeg'),axis=1).mean(); hm=(p('LeftUpLeg')+p('RightUpLeg'))/2; fm=(p('LeftFoot')+p('RightFoot'))/2; pit=lambda v:np.degrees(np.arctan2(v@z,v[:,1])); dr=lambda q:np.degrees(np.arcsin(np.clip(un(q*[1,0,1])@z,-1,1))); ro=lambda q:np.degrees(np.arcsin(np.clip(un(q)[:,1],-1,1)))
    hu,sc=p('LeftUpLeg')-p('RightUpLeg'),p('LeftArm')-p('RightArm'); return dict(h=g((hm-fm)[:,1]/L),rumpf=g(pit(p('Neck')-hm)),seit=g((hm-fm)@x/L),kopf=g(pit(p('Head_End')-p('Head'))),bdreh=g(dr(hu)),broll=g(ro(hu)),sdreh=g(dr(sc)),sroll=g(ro(sc)),dt=b['dt'])
def folge(z,dt,w=9.5,d=.72,x0=None):
    """Masse an der Feder: folgt dem Ziel mit Trägheit und schwingt leicht nach"""
    x=z[0] if x0 is None else x0; v=0.; o=[]; n=8
    for q in z:
        for _ in range(n): v+=(w*w*(q-x)-2*d*w*v)*dt/n; x+=v*dt/n
        o.append(x)
    return np.array(o)
def kreis(v,n):
    """Schleife schließen: die letzten n Werte gehen weich in den Anfang über (v ist um n länger als die Schleife)"""
    T=len(v)-n; o=v[:T].copy(); w=st01(np.arange(n)/n); o[:n]=v[T:]*(1-w)+v[:n]*w; return o
def ablauf():
    A=aufnahme(); dt=A.pop('dt')*DEHN; n=len(A['h']); t=np.arange(n)*dt; h=A['h']; hoch=np.percentile(h,96); tief=[h[i] for i in range(5,n-5) if h[i]==h[i-5:i+6].min() and h[i]<.6]; d=(hoch-h)/(hoch-np.mean(tief[:3])); T=(A['rumpf']-np.percentile(A['rumpf'][:760],3))/(np.percentile(A['rumpf'][:760],97)-np.percentile(A['rumpf'][:760],3))
    ob=[i for i in range(1,n) if (d[i]>.06)!=(d[i-1]>.06)]; ti=lambda i:i*dt; up=[i for i in ob if d[i]<=.06]; run=[i for i in ob if d[i]>.06]; print('oben/unten',[round(ti(i),2) for i in up],[round(ti(i),2) for i in run])
    # Schleife: von kurz nach dem Aufrichten der Wiederholung 0 (oder Anfang) bis nach der dritten
    t0=ti(run[0])-.50; t1=ti(run[2])-.50; rep3=None; neu=np.arange(t0,t1+.40,1/FPS_); K={k:np.interp(neu,t,v) for k,v in dict(d=d,T=T,**{q:A[q] for q in('seit','kopf','bdreh','broll','sdreh','sroll')}).items()}; m=int(round(.40*FPS_)); K={k:kreis(v,m) for k,v in K.items()}
    for k in('seit','bdreh','broll','sdreh','sroll','kopf'): K[k]=K[k]-K[k].mean()
    # zwei Wiederholungen, dann dieselben seitenverkehrt: vier leicht verschiedene, bevor sich etwas wiederholt
    m=int(round(.5*FPS_)); T_=len(K['d']); aus={}
    for k,v in K.items():
        w=-v if k in('seit','bdreh','broll','sdreh','sroll') else v; q=np.r_[v,w]
        if w is not v:
            for c in(T_,2*T_): i=np.arange(c-m,c+m); a,b=q[(c-m)%len(q)],q[(c+m)%len(q)]; q[i%len(q)]=a+(b-a)*st01((np.arange(2*m)+.5)/(2*m))
        aus[k]=q
    K=aus; K['d']=np.maximum(K['d'],0); return K
K_=ablauf(); NF=len(K_['d']); DT=1/FPS_
if __name__=='__main__': print('Bilder',NF,'Dauer',NF/FPS_); print(np.round(K_['d'][::4],2)); print(np.round(K_['T'][::4],2))
# ---------- Haltung ----------
HB_={k:B[k] for k in B}; H0=(J0[B['thigh_l']]+J0[B['thigh_r']])/2; Y0H=H0[1]; po=lambda ph:np.array([np.sin(np.radians(ph)),0,np.cos(np.radians(ph))])
M=dict(becken=40.,lende=2.,brust=-5.,oben=-6.,kopf=13.,yb=160.,knieaus=22.,ziel=6.,arm=77.,armaus=9.,ell=9.,grund=.022)
def beinpol(sd):
    H,K,A=(J0[B[n+sd]] for n in('thigh_','calf_','foot_')); u=nz(A-H); v=K-H; v=v-u*(v@u); return nz(v),np.linalg.norm(v)
def koerper(d,T,seit=0.,kopf=0.,bdreh=0.,broll=0.,sdreh=0.,sroll=0.,al=0.,ar=0.,fl=None,fr=None,atem=0.,z=None):
    """d Tiefe (0 Stand, 1 unten), T Vorneigung (0..1), al/ar Armhebung 0..1, fl/fr nachschwingender Unterarm; Winkel in Grad, seit in Pixel"""
    G=np.tile(np.eye(3),(nb_,1,1)); w=float(T); Gp=R_(ey,bdreh)@R_(ez,broll)@R_(ex,M['becken']*w); hy=Y0H+(M['yb']-Y0H)*d; pel=J0[B['pelvis']]
    dr,ro=sdreh-bdreh,sroll-broll; loc={}; an=[.25,.4,.35]
    for n,a,v in(('spine_01',an[0],M['lende']*w),('spine_02',an[1],M['brust']*w),('spine_03',an[2],M['oben']*w-1.2*atem)): loc[n]=R_(ey,dr*a)@R_(ez,ro*a)@R_(ex,v)
    def bau(hz):
        O=J0.copy(); Hm=np.array([seit,hy,hz]); pc=Hm-Gp@(H0-pel); g=G.copy(); arme={}
        for i,n in enumerate(order):
            p=par[i]
            if n=='Root': continue
            if n=='pelvis': g[i]=Gp; O[i]=pc; continue
            O[i]=O[p]+g[p]@(J0[i]-J0[p]); q=g[p]@loc.get(n,np.eye(3))
            if n=='neck_01': Gn=q; Gh=R_(ey,.35*sdreh)@R_(ex,M['kopf']*w+kopf); k_=_teil(Gn.T@Gh,.5); q=Gn@k_                   # Blick bleibt vorn: Hals und Kopf teilen sich den Ausgleich
            if n=='head': q=Gh
            if n.startswith('clavicle'): sx=1 if n.endswith('l') else -1; a=al if sx>0 else ar; q=g[p]@R_(ey,-sx*7.*a)@R_(ez,sx*(5.*a+.9*atem))
            g[i]=q
        for sd,sx in(('l',1),('r',-1)):
            it,ic,iF,ib=(B[k+sd] for k in('thigh_','calf_','foot_','ball_')); Hh=O[it]; A=J0[iF]; L1,L2=np.linalg.norm(J0[ic]-J0[it]),np.linalg.norm(A-J0[ic]); m=np.array([sx,1,1.]); p0,_=beinpol(sd); e=float(st01(d/.12)); pl=po(8+(M['knieaus']-8)*d)*m; K=knee(Hh,A,L1,L2,nz(p0*(1-e)+pl*e)); fr_=po(8)*m
            g[it]=frame(K-Hh,pl)@frame(J0[ic]-J0[it],fr_).T; g[ic]=frame(A-K,pl)@frame(A-J0[ic],fr_).T; O[ic]=K; O[iF]=A; O[ib]=J0[ib]; g[iF]=g[ib]=np.eye(3)
        for sd,sx,a,f in(('l',1,al,fl),('r',-1,ar,fr)): arm_vor(sd,sx,g,O,a,a if f is None else f)
        return g,O
    if z is None: z=lerp(SCHW0,M['ziel'],float(st01(min(d**.5,1.)))) if d>0 else SCHW0
    lo,hi=-170.,60.
    for _ in range(22):
        q=(lo+hi)/2; lo,hi=(q,hi) if schwerpunkt(*bau(q))[2]<z else (lo,q)
    return bau((lo+hi)/2)
def richtung(u0,sx,a,aus):
    """Hebung nach vorn: aus der hängenden Lage über die Schulterachse, dabei auf Schulterbreite zusammen"""
    u=R_(ex,-a)@u0; k=np.clip(a/80.,0,1); u=u+np.array([(np.sin(np.radians(aus))*sx-u[0])*k,0,0]); return nz(u)
FING_=('index','middle','ring','pinky','thumb')
def arm_vor(sd,sx,G,O,a,f):
    iu,il,ih=(B[k+sd] for k in('upperarm_','lowerarm_','hand_')); u0,l0=nz(J0[il]-J0[iu]),nz(J0[ih]-J0[il]); L1,L2=np.linalg.norm(J0[il]-J0[iu]),np.linalg.norm(J0[ih]-J0[il]); th=M['arm']*a+4.; ph=M['arm']*f+4.; e0=np.degrees(np.arcsin(np.clip(np.cross(u0,l0)@np.array([-1.,0,0]),-1,1)))
    a_=min(max(th-0*4,0),130); u=richtung(u0,sx,a_-4*(1-min(a*4,1)),M['armaus']); w=float(st01(a/.5)); el=np.clip((ph-th)+M['ell']*w,-8.,60.); l=nz(R_(ex,-(a_-4*(1-min(a*4,1)))-el)@l0); l=nz(l+np.array([(-.13*sx-l[0])*np.clip(a_/80.,0,1),0,0]))
    Ru0,Rl0=RUHE[sd]; Ru,Rl=scharnier(sd,u,l); Ru,Rl=Ru@Ru0.T,Rl@Rl0.T; K=O[iu]+u*L1; W=K+l*L2; Rh=Rl@R_(ex,-6.*w)@R_(ex,-.35*(ph-th)); arm_setzen(sd,G,O,Ru,Rl,Rh,K,W)
    for i,n in enumerate(order):
        if n.endswith('_'+sd) and any(k in n for k in FING_): G[i]=Rh; O[i]=O[par[i]]+G[par[i]]@(J0[i]-J0[par[i]])
RUHE={sd:scharnier(sd,J0[B['lowerarm_'+sd]]-J0[B['upperarm_'+sd]],J0[B['hand_'+sd]]-J0[B['lowerarm_'+sd]]) for sd in 'lr'}
def spur():
    """Haltung je Bild der Schleife: Knochen, Tiefe, Armhebung, Atem"""
    d=K_['d']; T=np.clip(K_['T'],0,1.1); n=len(d); drei=lambda v:np.r_[v,v,v]; mitte=lambda v:v[n:2*n]; zi=st01(np.clip(np.r_[d[2:],d[:2]]/.80,0,1))*.98+.02
    al=mitte(folge(drei(zi),DT,9.5,.74)); ar=mitte(folge(drei(np.r_[zi[-1:],zi[:-1]]*.985),DT,9.2,.76)); fl=mitte(folge(drei(al),DT,15.,.8)); fr=mitte(folge(drei(ar),DT,14.5,.8))
    v=np.gradient(gf(d,2,mode='wrap'))*FPS_; at=mitte(folge(drei(np.where(v>.12,1.,np.where(v<-.12,-.8,np.where(d<.1,.35*np.sin(np.arange(n)/FPS_*2*np.pi/1.47),1.)))),DT,3.2,1.))
    return dict(d=M['grund']+d*(1-M['grund']),T=T*(1-.02)+.02,al=al,ar=ar,fl=fl,fr=fr,atem=at,seit=K_['seit']*300*.8,kopf=np.clip(K_['kopf'],-6,6)*.5,bdreh=K_['bdreh']*.7,broll=K_['broll']*.6,sdreh=K_['sdreh']*.7,sroll=K_['sroll']*.7)
def _t_von_d():
    d,T=K_['d'],np.clip(K_['T'],0,1); x=np.linspace(0,1,41); ab=np.gradient(gf(d,2,mode='wrap')); return x,np.array([(T*(g:=np.exp(-((d-q)/.06)**2)*(np.abs(ab)>.004))).sum()/g.sum() for q in x])*st01(x/.1)
_TD=_t_von_d()
def schluessel(s):
    """Schlüsselhaltung für die Gelenkform: Beine zur Tiefe s, Arme zur Hebung s"""
    s=float(s)
    if s<1e-6: return np.tile(np.eye(3),(nb_,1,1)),J0.copy()
    return koerper(s,float(np.interp(s,*_TD)),al=s,ar=s)
