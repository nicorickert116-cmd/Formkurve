"""Schulter, Schulterblatt und Handgelenk bei gehobenem Arm: Muskelbäuche, Rinnen und Knöchel in Pixeln über der Grundform. Orte in Ruhelage (die Haut wandert mit), das Schulterblatt dreht sich mit dem Arm mit."""
from relief import *
MU=[1.0,.62,.88,1.25,.55]
def linie(p,a,b,r,ende=6.):
    """Glocke um die Strecke a–b in der Ebene, Breite r"""
    a,b=np.array(a,float),np.array(b,float); d=b-a; L=np.linalg.norm(d); d/=L; q=p-a; t=q@d; n=q@np.array([-d[1],d[0]]); return np.exp(-(n/r)**2)*st(-ende,ende*.5,t)*st(L+ende,L-ende*.5,t)
fleck=lambda p,c,sx,sy,w=0.: (lambda q:np.exp(-((q[:,0]*np.cos(np.radians(w))+q[:,1]*np.sin(np.radians(w)))/sx)**2-((-q[:,0]*np.sin(np.radians(w))+q[:,1]*np.cos(np.radians(w)))/sy)**2))(p-np.array(c,float))
def hebung(G,O,sd):
    """Winkel des Oberarms gegen die Ruhelage im Brustkorb, Anteil nach oben (0..1)"""
    s,e=B['upperarm_'+sd],B['lowerarm_'+sd]; T=G[B['spine_03']]; a=T.T@nrm(O[e]-O[s]); r=nrm(J0[e]-J0[s]); return np.degrees(np.arccos(np.clip(a@r,-1,1))),a
def schulter(Z,a,sd,G,O):
    vz=1 if sd=='l' else -1; X=X0*[vz,1,1]; S=J0[B['upperarm_l']]; E_=J0[B['lowerarm_l']]; H_=J0[B['hand_l']]; mu=MU[a]; win,ri=hebung(G,O,sd); an=float(st(8,50,win)); ob=float(st(-.2,.7,ri[1])); h=np.zeros(len(X)); seite=st(-2,4,X[:,0])
    # --- Oberarm oben: Schultermuskel mit drei Köpfen, V-förmig zum Ansatz hin ---
    r=nrm(E_-S); q=(X-S)/CMP; t=q@r; p=q-np.outer(t,r); aus=nrm(np.array([1.,0,0])-r[0]*r); vor=np.cross(aus,r); vor=vor*np.sign(vor[2]); th=np.degrees(np.arctan2(p@vor,p@aus)); arm=st(.25,.75,AX)*st(-5,-1,t)*(X[:,0]>20); nah=st(20,15,np.linalg.norm(q,axis=1))
    k=5.0*gl_(t,3.6,4.0)*wi(th,-6,34)+6.2*gl_(t,3.4,3.6)*wi(th,-76,28)+4.6*gl_(t,3.4,3.6)*wi(th,62,27)
    gr=13.2-np.abs(th+4)/100*8.6; k-=3.0*gl_(t,gr+.6,2.0)*st(135,95,np.abs(th))+1.4*gl_(t,4.5,4.5)*(wi(th,-40,9)+wi(th,30,9))
    k+=3.4*gl_(t,14.5,4.6)*(wi(th,78,30)+wi(th,-70,30))-2.2*gl_(t,15,4.6)*wi(th,8,14)          # Bizeps und Trizeps unter dem Ansatz
    hoch=1-.62*st(.35,.95,ob)*st(60,110,win); h+=gl(k*st(.30,.8,AX)*nah,5)*hoch*.85
    # --- Rücken: Schulterblatt dreht sich mit ---
    N0=vnorm(X0,T2)*[vz,1,1]; hinten=st(-.05,.45,-N0[:,2])*st(-3,6,X[:,0]); psi=np.radians(34*an*max(.25,ob)); dreh=np.array([30.,490.]); c,s_=np.cos(psi),np.sin(psi); P=X[:,:2]-dreh; P=np.c_[c*P[:,0]+s_*P[:,1],-s_*P[:,0]+c*P[:,1]]; P+=dreh
    b=5.2*fleck(P,(47,470),15,12,-25)+4.4*linie(P,(33,444),(66,478),6.5)-3.6*linie(P,(21,498),(27,442),5.0)-3.2*linie(P,(24,490),(60,507),4.2)-3.0*linie(P,(34,432),(72,462),5.5)
    b+=3.2*linie(X[:,:2],(12,520),(52,517),8.)+4.6*fleck(X[:,:2],(56,424),17,26,12)-.9*linie(X[:,:2],(3,505),(2,400),4.5)+1.6*linie(X[:,:2],(12,440),(13,370),6.)
    h+=gl(b*hinten*(1-.85*st(.35,.9,AX)),4)*.82
    # --- vorn: Rinne zwischen Brust und Schultermuskel, Schlüsselbein ---
    vo=st(.0,.5,N0[:,2])*st(8,16,X[:,0]); f=-3.4*linie(X[:,:2],(40,507),(62,474),4.5)+2.2*linie(X[:,:2],(14,517),(56,519),3.6)-1.8*linie(X[:,:2],(18,526),(50,527),3.8); h+=f*vo*(1-.6*st(.5,1,AX))
    h*=mu*an
    # --- Handgelenk: Ellenknöchel, Griffelfortsatz, Handballen, Beugefalte, Sehnen ---
    r=nrm(H_-E_); q=(X-H_)/CMP; t=q@r; d=J0[B['thumb_01_l']]-H_; dau=nrm(d-(d@r)*r); rue=np.cross(dau,r); rue*=np.sign(rue[0]); x,y=q@dau,q@rue; th=np.degrees(np.arctan2(y,x)); R=np.hypot(x,y); w=(AX>.5)*(R<6)*(t>-13)*(t<6); mh=[1.,.75,.85,.95,.4][a]; g_=3.9*gl_(t,-2.1,1.7)*wi(th,142,34)+2.4*gl_(t,-.8,1.3)*wi(th,12,28)                                  # Elle außen zur Kleinfingerseite, Speiche am Daumen
    g_+=-1.5*gl_(t,-5.4,2.0)*wi(th,142,34)-1.8*gl_(t,.1,.9)*wi(th,-90,70)+1.6*gl_(t,-4.5,3.4)*(wi(th,-72,13)+wi(th,-108,12))-1.5*gl_(t,-5,3.6)*wi(th,-90,9)+2.4*gl_(t,2.0,1.4)*(wi(th,-45,26)+wi(th,-138,26))-1.6*gl_(t,.2,1.2)*wi(th,82,34)
    h+=g_*w*mh; N=gl(vnorm(gl(Z,3),T2),2); N/=np.linalg.norm(N,axis=1,keepdims=True); h=gl(h,2); return N*h[:,None],np.clip(np.maximum(st(.3,.8,AX)*nah,hinten*st(385,430,X[:,1])*(X[:,0]>0))*an*.42,0,1)*st(9,24,X[:,0])
