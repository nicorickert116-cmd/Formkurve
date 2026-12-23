"""Kniebeuge: Füße stehen fest, Schienbein/Becken/Rücken/Arme als Ablauf. Liefert je Bild Knochendrehungen (Welt) und Punkte."""
import numpy as np
from geo import *
f_=np.load('w/fit2h.npz'); J0=f_['J'].copy(); q_=np.load('w/ph12.npz'); X0=q_['X'].astype(np.float64); Ws=np.maximum(S2@Wn,0); Ws/=Ws.sum(1,keepdims=True)
B={n:i for i,n in enumerate(order)}; nb_=len(order)
# Gelenke spiegelgleich machen
for n in order:
    if n.endswith('_l'):
        a,b=B[n],B[n[:-2]+'_r']; m=(J0[a]+J0[b]*[-1,1,1])/2; 
        if any(k in n for k in('thigh','calf','foot','ball')): J0[a]=m; J0[b]=m*[-1,1,1]
# Zusatzknochen gegen "Bonbonpapier": Unterarm verdreht sich stufenweise (0, halb, ganz), Oberarm oben ohne Verdrehung
order=list(order); par=list(par); _n0=len(order)
for _sd in('l','r'):
    for _n,_p in(('lowerarm2_','lowerarm_'),('lowerarm3_','lowerarm_'),('upperarm0_','upperarm_')): order.append(_n+_sd); par.append(B[_p+_sd]); J0=np.vstack([J0,J0[B[_p+_sd]]])
B={n:i for i,n in enumerate(order)}; nb_=len(order); Ws=np.hstack([Ws,np.zeros((len(Ws),nb_-_n0))])
for _sd in('l','r'):
    _a,_b=J0[B['lowerarm_'+_sd]],J0[B['hand_'+_sd]]; _t=np.clip(((X0-_a)@(_b-_a))/((_b-_a)@(_b-_a)),0,1); _w=Ws[:,B['lowerarm_'+_sd]].copy()
    Ws[:,B['lowerarm_'+_sd]]=_w*np.clip(1-2*_t,0,1); Ws[:,B['lowerarm2_'+_sd]]=_w*(1-np.abs(2*_t-1)); Ws[:,B['lowerarm3_'+_sd]]=_w*np.clip(2*_t-1,0,1)
    _a,_b=J0[B['upperarm_'+_sd]],J0[B['lowerarm_'+_sd]]; _t=np.clip(((X0-_a)@(_b-_a))/((_b-_a)@(_b-_a)),0,1); _t=_t*_t*(3-2*_t); _w=Ws[:,B['upperarm_'+_sd]].copy(); Ws[:,B['upperarm_'+_sd]]=_w*_t; Ws[:,B['upperarm0_'+_sd]]=_w*(1-_t)
def R_(ax,deg):
    ax=np.asarray(ax,float); ax=ax/np.linalg.norm(ax); a=np.radians(deg); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
def frame(y,fwd):
    y=y/np.linalg.norm(y); x=np.cross(y,fwd); x/=np.linalg.norm(x); return np.stack([x,y,np.cross(x,y)],1)
ez=np.array([0,0,1.]); ex=np.array([1.,0,0])
def knee(H,A,L1,L2,pole):
    d=A-H; D=np.linalg.norm(d); D=min(D,(L1+L2)*.99999); u=d/np.linalg.norm(d); a=(L1*L1-L2*L2+D*D)/(2*D); h=np.sqrt(max(L1*L1-a*a,0)); p=pole-u*(pole@u); p/=np.linalg.norm(p); return H+u*a+p*h
def ease(t): return t*t*t*(t*(6*t-15)+10)
P=dict(becken=41.,brust=7.,knieaus=20.,yb=160.,ziel=6.)          # ziel: Schwerpunkt unten, z (Ferse -40, Knöchel -14, Ballen 35)
ARM=[.16,-.72,.66,-.575,.52,.58]
def pose_s(s):
    """Haltung zur Tiefe s; die Hüfte steht so, dass der Schwerpunkt über der Fußmitte liegt"""
    if s<1e-6: return haltung(0.,J0[B['thigh_l']][2])
    z=lerp(SCHW0,P['ziel'],ease(min(s**.5,1.))); lo,hi=-170.,40.
    for _ in range(26):
        m=(lo+hi)/2; lo,hi=(m,hi) if schwerpunkt(*haltung(s,m))[2]<z else (lo,m)
    return haltung(s,(lo+hi)/2)
def haltung(s,hz):
    """s 0 = Stehen, 1 = unten. Liefert G (nb,3,3) Weltdrehung, O (nb,3) Gelenkorte"""
    out=[ (J0[B['calf_l']]-J0[B['foot_l']]) ]; side='l'; Hr,Kr,Ar=(J0[B[n]] for n in('thigh_l','calf_l','foot_l')); L1,L2=np.linalg.norm(Kr-Hr),np.linalg.norm(Ar-Kr)
    pel=J0[B['pelvis']]; hoff=Hr-pel; Rp=R_(ex,P['becken']*s**.62)
    po=lambda ph:np.array([np.sin(np.radians(ph)),0,np.cos(np.radians(ph))]); pole=po(8+(P['knieaus']-8)*s)
    y0=Hr[1]; yb=P['yb']; hy=y0+(yb-y0)*s   # Hüfthöhe
    dmax=np.sqrt(max(((L1+L2)*.9995)**2-(hy-Ar[1])**2-(Hr[0]-Ar[0])**2,0)); hz=float(np.clip(hz,Ar[2]-dmax,Ar[2]+dmax)) if s>=1e-6 else hz
    G=np.tile(np.eye(3),(nb_,1,1)); O=J0.copy()
    H=np.array([Hr[0],hy,hz]); pc=H-Rp@hoff; pc[0]=pel[0]
    loc={}   # lokale Drehung je Knochen (relativ zum Elternknochen, Ruhelage = Einheit)
    e=ease(s) if False else s
    add=lambda n,R:loc.__setitem__(n,R)
    w_=s**.62; add('spine_01',R_(ex,P['brust']*.3*w_)); add('spine_02',R_(ex,P['brust']*.45*w_)); add('spine_03',R_(ex,P['brust']*.25*w_)); add('neck_01',R_(ex,-15*w_)); add('head',R_(ex,-14*w_))
    glob={}
    for sd,sx in(('l',1),('r',-1)):
        m=np.array([sx,1,1.]); Hh=pc+Rp@(J0[B['thigh_'+sd]]-pel); A=J0[B['foot_'+sd]]; pl=pole*m; K=knee(Hh,A,L1,L2,pl); rK,rH=J0[B['calf_'+sd]],J0[B['thigh_'+sd]]; fr=po(8)*m
        glob['thigh_'+sd]=frame(K-Hh,pl)@frame(rK-rH,fr).T; glob['calf_'+sd]=frame(A-K,pl)@frame(A-rK,fr).T; glob['foot_'+sd]=np.eye(3); O[B['foot_'+sd]]=A
        # Arme: angewinkelt, Hände vor der Brust (kompakt, passt auch von der Seite ins Handybild)
        rU,rL,rHn=(J0[B[n+sd]] for n in('upperarm_','lowerarm_','hand_')); nz=lambda v:v/np.linalg.norm(v); u0,l0=nz(rL-rU),nz(rHn-rL); u1=nz(np.array([sx*ARM[0],ARM[1],ARM[2]])); d1=nz(np.array([sx*ARM[3],ARM[4],ARM[5]]))
        def arc(a,b,t):
            a=a/np.linalg.norm(a); c=np.cross(a,b); w=np.arctan2(np.linalg.norm(c),a@b); return R_(c,np.degrees(w)*t)
        ta=ease(min(np.sqrt(e)*1.1,1.)); u=arc(u0,u1,ta)@u0; f0=nz(ez-u0*u0[2]); f=arc(f0,d1,ta)@f0; Ra=frame(-u,f)@frame(-u0,f0).T; glob['upperarm_'+sd]=Ra; l=arc(l0,d1,ta)@l0; glob['lowerarm_'+sd]=arc(Ra@l0,l,1)@Ra
        add('clavicle_'+sd,R_([0,1,0],-5*sx*ta))
    for i,n in enumerate(order):
        p=par[i]
        if n=='Root': continue
        if n=='pelvis': G[i]=Rp; O[i]=pc; continue
        O[i]=O[p]+G[p]@(J0[i]-J0[p])
        G[i]=glob[n] if n in glob else G[p]@loc.get(n,np.eye(3))
    return G,O
lerp=lambda a,b,t:a+(b-a)*t
# --- Schwerpunkt: Segmentmassen nach de Leva 1996 (Männer), Ort je Körperteil aus dem Netz
SEG=dict(kopf=(.0694,('head','neck')),rumpf=(.4346,('pelvis','spine','clavicle')),oberarm=(.0542,('upperarm',)),unterarm=(.0324,('lowerarm',)),hand=(.0122,('hand','index','middle','ring','pinky','thumb')),oberschenkel=(.2832,('thigh',)),unterschenkel=(.0866,('calf',)),fuss=(.0274,('foot','ball')))
def seg_punkte():
    a=X0[T2]; o=[]; W3=Ws[T2].mean(1); fl=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)/2; mi=a.mean(1)
    for n,(m,ks) in SEG.items():
        for sd in(('l','r') if n not in('kopf','rumpf') else (None,)):
            K=[i for i,b in enumerate(order) if any(k in b for k in ks) and (sd is None or b.endswith('_'+sd))]; A=fl*W3[:,K].sum(1); wk=np.array([(W3[:,k]*fl).sum() for k in K]); o.append((n,m/(2 if sd else 1),(mi*A[:,None]).sum(0)/A.sum(),K,wk/wk.sum()))
    return o
SP=seg_punkte()
def schwerpunkt(G,O): return sum(m*sum(wi*(G[k]@(p-J0[k])+O[k]) for k,wi in zip(K,w)) for n,m,p,K,w in SP)
SCHW0=schwerpunkt(np.tile(np.eye(3),(nb_,1,1)),J0)[2]
ARMK=[i for i,n in enumerate(order) if any(k in n for k in('clavicle','upperarm','lowerarm','hand','index','middle','ring','pinky','thumb'))]
def beckenmaske(X,Wt):
    """1 = volumenerhaltend verformen (Becken und Oberschenkel), 0 = normal"""
    st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); y=X[:,1]; return st(212,236,y)*st(385,362,y)*(1-np.clip(Wt[:,ARMK].sum(1)/.05,0,1))
def dualq(G,O):
    from scipy.spatial.transform import Rotation as Ro
    q=Ro.from_matrix(G).as_quat()[:,[3,0,1,2]]; q*=np.where((q@q[B['pelvis']])<0,-1,1)[:,None]; t=O-np.einsum('bij,bj->bi',G,J0); w,x,y,z=q.T; tx,ty,tz=t.T
    return q,.5*np.stack([-tx*x-ty*y-tz*z, tx*w+ty*z-tz*y, -tx*z+ty*w+tz*x, tx*y-ty*x+tz*w],1)
def skin(G,O,X=X0,Wt=Ws,m=None):
    t=O-np.einsum('bij,bj->bi',G,J0); M=np.einsum('vb,bij->vij',Wt,G); Y=np.einsum('vij,vj->vi',M,X)+Wt@t
    m=beckenmaske(X,Wt) if m is None else m; k=np.nonzero(m>0)[0]
    if len(k):                                                            # Po und Hüfte behalten in der Hocke ihr Volumen
        q,d=dualq(G,O); r=Wt[k]@q; e=Wt[k]@d; n=np.linalg.norm(r,axis=1,keepdims=True); r/=n; e/=n; w0,v,we,ve=r[:,:1],r[:,1:],e[:,:1],e[:,1:]; Xk=X[k]
        Z=Xk+2*np.cross(v,np.cross(v,Xk)+w0*Xk)+2*(w0*ve-we*v+np.cross(v,ve)); Y[k]+=(Z-Y[k])*m[k][:,None]
    return Y
FPS=30; T_=dict(oben=.35,runter=1.45,unten=.2,hoch=1.2)
def zeit(t):
    a,b,c,d=T_['oben'],T_['runter'],T_['unten'],T_['hoch']; t=t%(a+b+c+d)
    if t<a: return 0.
    if t<a+b: return ease((t-a)/b)**2                  # Quadrat: Hüfte setzt sich ohne Ruck in Bewegung
    if t<a+b+c: return 1.
    return (1-ease((t-a-b-c)/d))**2
DAUER=sum(T_.values())
if __name__=='__main__':
    import cv2; print('Schienbein Ruhe',SH0,'Dauer',DAUER); o=[]
    for s in(0,.35,.7,1.):
        G,O=pose_s(s); Y=skin(G,O); print(s,'Hüfte',O[B['thigh_l']].round(),'Knie',O[B['calf_l']].round(),'Fußfehler',np.abs(O[B['foot_l']]-J0[B['foot_l']]).max().round(2),'min y',Y[:,1].min().round(1))
        for th in(0,np.radians(50),np.radians(90)):
            V=proj_np(Y,np.array([th]),np.zeros((1,2))); I,Bc,Z=rast(V,T2); n=interp(vnorm(Y,T2),T2,I[0],Bc[0])@camR(th).T; n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9; g=np.nan_to_num((np.clip(n@np.array([-.35,.5,.79]),0,1)*.8+.15)*230)*(I[0]>=0); o.append(g[60:700].astype(np.uint8))
    cv2.imwrite('/tmp/q.png',np.vstack([np.hstack(o[i::3]) for i in range(3)]))
