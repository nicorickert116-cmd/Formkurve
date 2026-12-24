"""Knie und Ellbogen aus dem, was darunter liegt: Knochen, Sehnen und Muskeln als Körper (cm), darüber die Haut. Die Netzpunkte rund ums Gelenk werden auf diese Fläche gelegt.
So treten beim Beugen Ellenbogenspitze, Oberarmknorren, Kniescheibe, Sehnen und Muskelbäuche hervor, statt dass sich ein glattes Rohr biegt."""
from anat import *
# ---------- Grundkörper ----------
def kegel(p,a,b,ra,rb):
    """Kapsel mit zwei Radien"""
    ba=b-a; L=ba@ba; h=np.clip((p-a)@ba/L,0,1); return np.linalg.norm(p-a-h[:,None]*ba,axis=1)-(ra+(rb-ra)*h)
def band(p,a,b,quer,ba_,bb_,r):
    """flache Sehne: Strecke a–b, in Richtung quer halbe Breite ba_..bb_, Rundung r"""
    d=b-a; L=np.linalg.norm(d); d=d/L; q=nrm(quer-(quer@d)*d); x=p-a; h=np.clip(x@d,0,L); w=ba_+(bb_-ba_)*h/L; s=x@q; s=s-np.clip(s,-w,w); y=x@d-h; n=np.cross(d,q); return np.sqrt(s*s+y*y+(x@n)**2)-r
def platte(p,c,y,q,n,hy,hq,hn,r):
    x=np.abs(np.c_[(p-c)@y,(p-c)@q,(p-c)@n])-[hy,hq,hn]; return np.linalg.norm(np.maximum(x,0),axis=1)+np.minimum(x.max(1),0)-r
def smin(a,b,k): h=np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h*h*k*.25
def vereint(L,k):
    f=L[0]
    for g in L[1:]: f=smin(f,g,k)
    return f
# ---------- Ellbogen ----------
def ellbogen(p,A,f):
    """p in cm um die Gelenkmitte (Koordinaten der Figur). f: fu/fl Muskelmaß Ober-/Unterarm, fb Knochenmaß, haut Hautdicke, weich Rundung. Rückgabe: Abstand zu Oberarm-Anteil, Unterarm-Anteil, Knochen/Sehnen"""
    u,l,m,bu,bl=(A[k] for k in('u','l','m','bu','bl')); fu,fl,fb,sp=f['fu'],f['fl'],f['fb'],np.clip((A['phi']-25)/95,0,1); H=lambda t,x,b,q=fu:u*t+m*x*q+bu*b*q; V=lambda t,x,b,q=fl:l*t+m*x*q+bl*b*q; HB_=lambda t,x,b:H(t,x,b,fb); VB=lambda t,x,b:V(t,x,b,fb); K=lambda a,b,ra,rb,q:kegel(p,a,b,ra*q,rb*q)
    kopf=1+.12*sp                                                                 # Bizeps zieht sich beim Beugen zusammen und wird dicker
    ob=[K(H(-20,.3,-1.9),H(-11,.2,-2.5),1.7,2.2*kopf,fu),K(H(-11,.2,-2.5),H(-4.2,0,-1.9),2.2*kopf,.9,fu),K(H(-12,-.4,-1.1),H(-3,-.1,-1.4),1.9,1.6,fu),K(H(-21,1.0,1.7),H(-11,1.0,1.9),2.1,2.0,fu),K(H(-11,1.0,1.9),H(-4.6,.8,1.35),2.0,.95,fu),K(H(-21,-1.2,1.7),H(-12,-1.3,1.9),2.0,1.9,fu),K(H(-12,-1.3,1.9),H(-6,-1.0,1.35),1.9,.95,fu)]
    un=[K(HB_(-.6,2.6,0),V(4.6,1.75,-.55),1.0,1.85,fl),K(V(4.6,1.75,-.55),V(13,1.1,-.75),1.85,1.25,fl),K(V(1.2,1.7,.55),V(9,1.35,.5),1.1,1.05,fl),K(HB_(-.5,-2.3,.1),V(4.8,-1.55,.7),.85,1.5,fl),K(V(4.8,-1.55,.7),V(13,-.9,.6),1.5,1.0,fl),K(V(1.5,-1.3,-.2),V(14,-1.2,-.2),1.2,1.0,fl)]
    br=[K(H(-7.5,-1.9,-.5),H(-2.2,-2.3,-1.2),.9,1.3,.5*(fu+fl)),K(H(-2.2,-2.3,-1.2),V(4.2,-2.0,-1.15),1.3,1.6,.5*(fu+fl)),K(V(4.2,-2.0,-1.15),V(12.5,-1.5,-.95),1.6,.9,fl)]
    kn=[K(HB_(-7,0,.1),HB_(-2.5,0,.2),1.25,1.3,fb),K(HB_(0,1.6,0),HB_(0,-1.6,0),1.15,1.15,fb),K(HB_(-4.6,1.5,.1),HB_(-.7,2.85,.35),.75,.72,fb),K(HB_(-5,-1.5,0),HB_(-.6,-2.35,.1),.8,.72,fb),
        K(VB(-1.75,.1,.95),VB(.2,.15,1.35),.72,.78,fb),K(VB(.2,.15,1.35),VB(4.5,.45,1.25),.78,.62,fb),K(VB(4.5,.45,1.25),VB(14,.5,1.15),.62,.5,fb),
        band(p,H(-8,0,1.9),VB(-1.6,.1,1.05),m,1.2*fb,.7*fb,.5*fb),K(H(-4.2,.1,-1.9),VB(3.6,-.2,-1.1),.42,.40,fb)]
    return vereint(ob,f['weich']*1.1),vereint(un,f['weich']*1.0),vereint(br,f['weich']*1.0),vereint(kn,.45)
# ---------- Knie ----------
def scheibe(A,fb):
    """Kniescheibe: fester Abstand zur Drehachse und feste Länge der Kniescheibensehne -> Lage bei jeder Beugung"""
    K=np.zeros(3); u,l,bu,bl=(A[k] for k in('u','l','bu','bl')); T=l*6.3*fb+bl*2.45*fb; R,S=4.15*fb,6.7*fb; d=np.linalg.norm(T); x=(R*R-S*S+d*d)/2/d; h=np.sqrt(max(R*R-x*x,0)); e=T/d; n=np.cross(e,np.cross(u,l)); n=nrm(n); C1,C2=e*x+n*h,e*x-n*h; C=C1 if C1@(-u+bu)>C2@(-u+bu) else C2; y=nrm(C-T); q=A['m']; n=nrm(np.cross(y,q)); n=n if n@C>0 else -n; y=nrm(y*.8+nrm(np.cross(q,n) if np.cross(q,n)@y>0 else -np.cross(q,n))*.2); return C,y,n,T
def knie(p,A,f):
    u,l,m,bu,bl=(A[k] for k in('u','l','m','bu','bl')); fu,fl,fb,sp=f['fu'],f['fl'],f['fb'],np.clip((A['phi']-25)/95,0,1); H=lambda t,x,b,q=fu:u*t+m*x*q+bu*b*q; V=lambda t,x,b,q=fl:l*t+m*x*q+bl*b*q; HB_=lambda t,x,b:H(t,x,b,fb); VB=lambda t,x,b:V(t,x,b,fb); K=lambda a,b,ra,rb,q:kegel(p,a,b,ra*q,rb*q); C,y,n,T=scheibe(A,fb); mi=.5*(fu+fl)
    ob=[K(H(-18,2.4,1.5),H(-8,2.8,1.7),2.7,2.3,fu),K(H(-8,2.8,1.7),H(-3.4,2.6,1.9),2.3,1.1,fu),K(H(-19,-2.7,1.5),H(-10,-2.8,1.5),2.9,2.2,fu),K(H(-10,-2.8,1.5),H(-5,-2.5,1.6),2.2,1.0,fu),K(H(-19,-.2,3.0),H(-11,-.1,2.8),2.6,2.0,fu),K(H(-11,-.1,2.8),H(-6.5,-.1,2.7),2.0,1.0,fu),
        K(H(-18,-2.0,-3.0),H(-8,-2.6,-2.7),2.6,1.6,fu),K(H(-18,1.7,-3.2),H(-8,2.4,-2.8),2.7,1.8,fu),K(H(-18,0,-1),H(-5,0,-1.2),3.4,2.2,fu)]
    un=[K(HB_(-.8,1.6,-2.0),V(6,2.0,-2.4),1.0,2.1,fl),K(V(6,2.0,-2.4),V(12,2.2,-2.7),2.1,2.45,fl),K(V(12,2.2,-2.7),V(20,1.4,-2.0),2.45,1.4,fl),K(HB_(-.8,-1.6,-2.0),V(6,-1.7,-2.4),1.0,2.0,fl),K(V(6,-1.7,-2.4),V(11,-1.9,-2.5),2.0,2.25,fl),K(V(11,-1.9,-2.5),V(18,-1.3,-1.9),2.25,1.3,fl),K(V(8,0,-1.2),V(21,0,-1.4),2.3,2.2,fl),
        K(V(6,-1.9,1.1),V(13,-1.6,1.2),1.1,1.55,fl),K(V(13,-1.6,1.2),V(24,-1.0,1.2),1.55,.9,fl),K(V(6.5,-2.9,-.6),V(15,-2.6,-.5),1.0,1.3,fl)]
    seh=[K(H(-8,-2.6,-2.7),HB_(-2.2,-3.3,-2.3),1.5*fu/fb,.7,fb),K(HB_(-2.2,-3.3,-2.3),VB(4.4,-3.6,-1.4),.7,.75,fb),K(H(-8,2.4,-2.8),HB_(-2.0,2.9,-2.4),1.7*fu/fb,.85,fb),K(HB_(-2.0,2.9,-2.4),VB(4.6,2.9,-.8),.85,.7,fb),K(VB(4.6,2.9,-.8),VB(7.5,2.1,1.0),.7,.5,fb)]
    kn=[K(HB_(-12,0,.2),HB_(-4,0,.2),1.7,1.9,fb),K(HB_(-.1,3.0,-.5),HB_(-.1,1.5,-.3),2.05,2.35,fb),K(HB_(-.1,-2.9,-.5),HB_(-.1,-1.4,-.3),2.05,2.4,fb),K(HB_(-1.8,1.5,1.5),HB_(-1.8,-1.7,1.7),1.3,1.4,fb),K(HB_(-.3,3.6,-.1),HB_(-.3,3.9,-.1),.95,.85,fb),K(HB_(-.3,-3.4,-.1),HB_(-.3,-3.7,-.1),.95,.85,fb),
        platte(p,C,y,m,n,1.45*fb,1.35*fb,.25*fb,.85*fb),band(p,C-y*1.9*fb+n*.25*fb,T+bl*.35*fb,m,1.15*fb,.85*fb,.5*fb),band(p,C+y*1.8*fb+n*.1*fb,H(-9,-.1,3.4),m,1.5*fb,1.3*fu,.6*fb),
        K(VB(3.5,2.6,0),VB(3.5,-2.5,.1),1.65,1.65,fb),K(VB(4.3,2.4,1.1),VB(8,1.2,1.4),1.1,.9,fb),K(VB(4.1,-2.6,1.5),VB(4.6,-2.4,1.5),.8,.8,fb),K(T,V(14,.1,1.9),.95*fb,.75*fb,1),K(V(14,.1,1.9),V(27,.3,1.5),.75*fb,.65*fb,1),K(VB(4.4,-3.6,-1.2),VB(5.2,-3.6,-1.1),.85,.8,fb),K(VB(5,0,.4),V(20,0,.4),1.9*fb,1.3*fb,1)]
    return vereint(ob,f['weich']*1.4),vereint(un,f['weich']*1.4),vereint(seh,.5),vereint(kn,.55)
CMG=dict(ell=3.35,knie=3.5)
# je Körperstufe (0 normal trainiert, 1 schwach, 2 Durchschnitt, 3 sehr muskulös, 4 mehr Fett): Knochenmaß, Hautdicke cm, Rundung cm, Muskelzeichnung
MASS={'ell':[dict(fb=1.20,haut=.30,weich=.75,mu=1.3),dict(fb=.99,haut=.28,weich=.70,mu=.85),dict(fb=1.12,haut=.36,weich=.85,mu=1.1),dict(fb=1.24,haut=.32,weich=.95,mu=1.15),dict(fb=1.14,haut=.55,weich=1.3,mu=.75)],
      'knie':[dict(fb=1.24,haut=.32,weich=.9,mu=1.3),dict(fb=1.08,haut=.30,weich=.8,mu=.85),dict(fb=1.18,haut=.38,weich=1.0,mu=1.1),dict(fb=1.32,haut=.30,weich=.8,mu=1.6),dict(fb=1.20,haut=.62,weich=1.5,mu=.75)]}
gl_=lambda x,m,b:np.exp(-((x-m)/b)**2)
def wi(th,m,b): d=(th-m+180)%360-180; return np.exp(-(d/b)**2)
def knochen(p,A,was,f):
    """nur was dicht unter der Haut liegt: Knochen und Sehnen"""
    u,l,m,bu,bl=(A[k] for k in('u','l','m','bu','bl')); fb=f['fb']; H=lambda t,x,b:(u*t+m*x+bu*b)*fb; V=lambda t,x,b:(l*t+m*x+bl*b)*fb; K=lambda a,b,ra,rb:kegel(p,a,b,ra*fb,rb*fb)
    if was=='ell': return vereint([K(H(-4.6,1.5,.1),H(-.7,2.85,.35),.7,.72),K(H(-5,-1.5,0),H(-.6,-2.4,.15),.75,.72),K(H(0,1.7,0),H(0,-1.7,0),1.15,1.15),K(V(-1.75,.1,.95),V(.2,.15,1.35),.72,.80),K(V(.2,.15,1.35),V(4.5,.45,1.25),.80,.62),K(V(4.5,.45,1.25),V(13,.5,1.15),.62,.45),band(p,H(-7,0,1.7),V(-1.6,.1,1.05),m,1.1*fb,.7*fb,.5*fb)],.45)
    C,y,n,T=scheibe(A,fb); return vereint([K(H(-.2,2.05,-.3),H(-.1,1.2,-.1),2.25,2.6),K(H(-.2,-1.9,-.3),H(-.1,-1.1,-.1),2.25,2.65),K(H(-1.8,1.6,1.5),H(-1.8,-1.8,1.7),1.5,1.6),
        platte(p,C+n*.22*fb,y,m,n,1.30*fb,1.20*fb,.30*fb,.80*fb),band(p,C-y*1.9*fb+n*.25*fb,T+bl*.35*fb,m,1.15*fb,.85*fb,.5*fb),band(p,C+y*1.8*fb+n*.1*fb,H(-7,-.1,4.6),m,1.5*fb,1.6*fb,.7*fb),
        K(V(3.6,2.3,.2),V(3.6,-2.2,.3),1.65,1.65),K(V(4.3,2.1,1.1),V(8,1.2,1.4),1.1,.9),K(T,V(14,.1,1.9),.95,.7)],.9)
def zeichnung(t,th,A,was,mu):
    """Muskelbäuche und Mulden in Pixeln über der Grundform; t cm entlang des Glieds (oben negativ), th Winkel rundum: 0 Außenseite der Beuge (Ellbogen hinten, Knie vorn), 90 innen, -90 außen, 180 Beuge"""
    sp=np.clip((A['phi']-20)/80,0,1); o=t<0
    if was=='ell':
        h=4.4*mu*gl_(t,5.0,3.6)*wi(th,-118,36)+2.8*mu*gl_(t,-2.8,3.0)*wi(th,-120,30)                       # Oberarmspeichenmuskel: Wulst außen über die Beuge
        h+=3.6*mu*gl_(t,5.4,3.6)*wi(th,112,38)+2.4*mu*gl_(t,6.0,3.6)*wi(th,-55,26)                         # Beuger innen, Strecker außen
        h-=2.2*mu*gl_(t,6,4.6)*wi(th,-22,13)+1.4*mu*gl_(t,6.5,4.4)*wi(th,42,14)                          # Rinnen neben der Elle
        h+=(1.4+3.0*sp)*mu*gl_(t,-11.5,4.6)*wi(th,180,46)-1.9*mu*gl_(t,-10,4.5)*(wi(th,95,16)+wi(th,-95,16))   # Bizeps, Rinnen zwischen Beuger und Strecker
        h+=2.4*mu*gl_(t,-11.5,3.6)*(wi(th,44,28)+wi(th,-44,28))-2.2*mu*gl_(t,-6,2.8)*wi(th,0,32); return h  # Trizepsköpfe, flache Sehne darunter
    h=5.8*mu*gl_(t,-6.6,3.4)*wi(th,50,29)+5.0*mu*gl_(t,-9.5,4.0)*wi(th,-50,30)-2.4*mu*gl_(t,-5.2,2.4)*wi(th,0,17)      # innerer und äußerer Schenkelmuskel
    h+=5.0*mu*gl_(t,12.5,5.2)*wi(th,138,34)+3.6*mu*gl_(t,11.5,5)*wi(th,-138,34)-2.0*mu*gl_(t,10,5)*wi(th,180,12)-2.0*mu*gl_(t,11,5)*wi(th,84,15)-1.4*mu*gl_(t,11,5)*wi(th,-84,15)      # zwei Wadenköpfe, Rinnen zum Schienbein
    h-=2.2*mu*gl_(t,-3,3)*wi(th,180,24)*(1-sp*.5); return h
def rinne(P,A,f):
    """Vertiefung rund um die Kniescheibe und beidseits ihrer Sehne, in den Koordinaten der Scheibe: wandert beim Beugen mit"""
    fb=f['fb']; C,y,n,T=scheibe(A,fb); q=nrm(np.cross(y,n)); X=P-C; a,b,h=X@y/fb,X@q/fb,X@n/fb; vor=st(-3.2,-.8,h); ro=np.sqrt((a/2.35)**2+(b/2.15)**2); g=-6.0*gl_(ro,1.45,.36)*(1-.75*wi(np.degrees(np.arctan2(b,-a)),0,38))
    t=nrm(T-C); L=np.linalg.norm(T-C)/fb; x=X@t/fb; g-=4.6*gl_(np.abs(b),2.2,.85)*st(1.6,2.8,x)*st(L+.8,L-1.2,x); g+=2.8*gl_(x,L+.2,1.1)*gl_(b,0,1.3); return g*vor*(1.15 if f['haut']<.34 else .4 if f['haut']>.5 else .9)
def anlegen(Z,A,was,a,sd,G,staerke=1.):
    """Netzpunkte rund ums Gelenk: Grundform etwas eingezogen, Muskelbäuche dazu, Knochen und Sehnen drücken von innen durch"""
    c=CMG[was]; z=np.nonzero(zone(sd,was)&(np.linalg.norm(Z-A['K'],axis=1)<(78 if was=='ell' else 100)))[0]; f=MASS[was][a]; P=(Z[z]-A['K'])/c
    n=(B['upperarm_'+sd],B['lowerarm_'+sd],B['hand_'+sd]) if was=='ell' else (B['thigh_'+sd],B['calf_'+sd],B['foot_'+sd]); r0,r1=nrm(J0[n[1]]-J0[n[0]]),nrm(J0[n[2]]-J0[n[1]]); Q=(X0[z]-J0[n[1]])/c; t0=np.where(Q@(r0+r1)<0,Q@r0,Q@r1)
    ax=nrm(r0+r1); side=Q-(Q@ax)[:,None]*ax; Bo,Mo=G[n[0]].T@A['bu'],G[n[0]].T@A['m']; th=np.degrees(np.arctan2(side@Mo,side@Bo)); ph=float(st(12,60,A['phi']))*staerke
    voll=np.zeros(len(z))
    if was=='knie':      # Delle über der Kniescheibe aus dem Stand verschwindet, sobald der Schenkelmuskel gespannt ist
        N_=vnorm(gl(Z,6),T2); F_=np.zeros(len(Z)); F_[z]=np.clip(((gl(Z,45)-Z)*N_).sum(1)[z]*1.7+((gl(Z,12)-Z)*N_).sum(1)[z]*.6,0,9)*st(-17,-12,t0)*st(1.5,-1.5,t0)*np.maximum(wi(th,0,75),.0); voll=gl(F_,4)[z]
    N=gl(vnorm(gl(Z,2),T2),1)[z]; N/=np.linalg.norm(N,axis=1,keepdims=True); enge=(5.6 if was=='ell' else 5.6)*f['fb']*gl_(t0,.2,3.2 if was=='ell' else 4.4)*(1-.8*wi(th,180,62))*(1 if was=='ell' else 1-.75*(wi(th,92,42)+wi(th,-92,42))); mb=zeichnung(t0,th,A,was,f['mu'])
    if was=='knie': mb=mb+rinne(P,A,f)+voll
    enge=enge-mb; mb=0
    if was=='knie': enge=np.where(enge>3.5,3.5+3.2*np.tanh((enge-3.5)/5.),enge)      # keine Löcher, wo sich Mulden überlagern
    d=np.full(len(z),6.)
    for _ in range(16):
        kn=(knochen(P+N*(d/c)[:,None],A,was,f)-f['haut'])*c; F=smin(d+enge-mb,kn,f['weich']*c); d-=np.clip(F,-2.5,2.5)*.85
    d=np.clip(d,-9,12); w=np.where(t0<0,st(18 if was=='ell' else 17,10 if was=='ell' else 9,-t0),st(18 if was=='ell' else 24,10 if was=='ell' else 14,t0))*ph; w*=1-.92*wi(th,180,40 if was=='ell' else 62)*gl_(t0,0,3.2 if was=='ell' else 5.5); return z,N*d[:,None],w
def glatt(E,was): return gl(E,3) if was=='ell' else gl(E,5)
if __name__=='__main__':
    import sys
    from gschau import *; import cv2
    import gschau
    NEIG=float(os.environ.get('NEIG','8'))
    def kam(V,F,th,ziel,h,px=420):
        t=np.radians(th); R=np.array([[np.cos(t),0,-np.sin(t)],[0,1,0],[np.sin(t),0,np.cos(t)]]); b=np.radians(NEIG); Rx=np.array([[1,0,0],[0,np.cos(b),-np.sin(b)],[0,np.sin(b),np.cos(b)]]); M=Rx@R; Q=(V-ziel)@M.T; P=np.c_[px/2+Q[:,0]/h*px/2,px/2-Q[:,1]/h*px/2,2000-Q[:,2]]; I,Bc,Zz=rast(P[None],F,px,px); n=interp(vnorm(V,F),F,I[0],Bc[0])@M.T; n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9; L1=np.array([-.5,.62,.6]); L2=np.array([.8,.1,.35]); return (np.nan_to_num(np.clip(n@L1,0,1)*.78+np.clip(n@L2,0,1)*.25+.08)*235*(I[0]>=0)).clip(0,255).astype(np.uint8)
    r=[]; px=int(os.environ.get('PX','380'))
    for q in os.environ['BILD'].split():
        n,k,a,b,h,ws=q.split(':'); k,a=int(k),int(a); was='knie' if 'calf' in b else 'ell'; G,O,Z=laden(n,k,a); sd=b[-1]; A=achsen(G,O,sd,was); z,D,w=anlegen(Z,A,was,a,sd,G); E=np.zeros_like(Z); E[z]=D*w[:,None]; E=glatt(E,was); M=Z+E; print(q,'phi',A['phi'].round(),'Versatz px 5/50/95%',np.percentile((D*vnorm(Z,T2)[z]).sum(1)[w>.5],[5,50,95]).round(1),'Rand',(D*vnorm(Z,T2)[z]).sum(1)[(w>.1)&(w<.5)].mean().round(1))
        r.append(np.vstack([np.hstack([kam(x,T2,float(v),O[B[b]],float(h),px) for v in ws.split('/')]) for x in(Z,M)]))
    r=np.vstack(r); f=min(1,2000/r.shape[1]); cv2.imwrite('/tmp/b.png',cv2.resize(r,None,fx=f,fy=f,interpolation=cv2.INTER_AREA))
