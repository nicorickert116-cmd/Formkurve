"""Verdeckung in den Übungshaltungen (Körper, Hose, Bank): Mittel aus drei Bildern der Bewegung -> w/ao_u_<übung>.npz"""
import sys
from uebung import *; from geraet import *; import trimesh; from trimesh.ray.ray_pyembree import RayMeshIntersector
Th=np.load('w/hose.npz')['T'].astype(int); n=len(X0); nr=96; g=(np.sqrt(5)-1)/2; i=np.arange(nr); u=(i+.5)/nr; r=np.sqrt(u); ph=2*np.pi*i*g; Lr=np.stack([r*np.cos(ph),r*np.sin(ph),np.sqrt(1-u)],1); G,O,_,_=bank(0.); ZB=(float(O[B['head']][2]-64),float(O[B['thigh_l']][2]+34)); print('Bank z',ZB)
def ao(teile,ziel,weit=130.):
    """teile: [(Punkte, Dreiecke, Normalen)], ziel: für welche Teile gerechnet wird"""
    V=[];T=[];k=0
    for p,t,_ in teile: V.append(p); T.append(t+k); k+=len(p)
    V.append(np.array([[-900,0,-900],[900,0,-900],[900,0,900],[-900,0,900]],float)); T.append(np.array([[0,2,1],[0,3,2]])+k); R=RayMeshIntersector(trimesh.Trimesh(np.concatenate(V),np.concatenate(T),process=False)); aus=[]
    for z in ziel:
        P,_,N=teile[z]; a=np.where(np.abs(N[:,:1])<.8,[[1.,0,0]],[[0,1.,0]]); t=np.cross(N,a); t/=np.linalg.norm(t,axis=1,keepdims=True); b=np.cross(N,t); Q=P+N*.45; v=np.zeros(len(P))
        for l in Lr:
            tri,ray,loc=R.intersects_id(Q,t*l[0]+b*l[1]+N*l[2],multiple_hits=False,return_locations=True); h=np.ones(len(P)); h[ray]=np.clip(np.linalg.norm(loc-Q[ray],axis=1)/weit,0,1); v+=h
        aus.append(v/nr)
    return aus
def mulden(Y,name,k):
    """Kleine Schatten in Vertiefungen am gebeugten Gelenk (0..1 Abzug), Kuppen leicht heller"""
    N=vnorm(Y,T2); c=((gl(Y,5)-Y)*N).sum(1)*.9+((gl(Y,22)-Y)*N).sum(1)*.35; oben=(X0[:,1]>J0[B['pelvis']][1]).astype(float); return gl(np.clip(c*.30,-.10,.42)*oben+np.clip(c*.17,-.08,.20)*(1-oben),1)*np.load(f'w/beuge_{name}.npz')['b'][k]
def kante(teile):
    """Freie Sicht zum Kantenlicht: 6 waagerechte Himmelsrichtungen, je 9 Strahlen; (offen, Zahl) je Punkt und Richtung"""
    V=[];T=[];k=0
    for p,t,_ in teile: V.append(p); T.append(t+k); k+=len(p)
    R=RayMeshIntersector(trimesh.Trimesh(np.concatenate(V),np.concatenate(T),process=False)); aus=[]
    for P,_,N in teile[:2]:
        s=np.zeros((len(P),6)); c=np.zeros((len(P),6)); Q=P+N*.8
        for q in range(6):
            for da in(-20,0,20):
                for el in(-8,10,28):
                    a,e=np.radians(q*60+da),np.radians(el); d=np.array([np.cos(e)*np.cos(a),np.sin(e),np.cos(e)*np.sin(a)]); k=np.nonzero(N@d>.03)[0]; h=R.intersects_any(Q[k],np.tile(d,(len(k),1))); s[k,q]+=~h; c[k,q]+=1
        aus.append((s,c))
    return aus
def fuellen(L,glaetten=None):
    s=sum(a for a,_ in L); c=sum(b for _,b in L); w=c+.35*(np.roll(c,1,1)+np.roll(c,-1,1))+.05*c.sum(1,keepdims=True)+1e-6; v=(s+.35*(np.roll(s,1,1)+np.roll(s,-1,1))+.05*s.sum(1,keepdims=True))/w; return v if glaetten is None else glaetten(v)
if __name__=='__main__':
    for was,fu in(('bank',bank),('zug',zug)):
        ge_=np.load('w/weich_'+dict(bank='bench',zug='pullup')[was]+'.npz'); KO=[ge_['C'][0,int(np.abs(ge_['S']-a).argmin())] for a in(0,.5,1)]; A=[];H=[];Ge=[];KA=[];KH=[]; h=np.load(f'w/hu_{was}2.npz')['Y']; k=B['pelvis']
        for s,c in zip((0,.5,1),KO):
            G,O,P_,_=fu(s); Y=mit(G,O,X0,c); Y=Y-0*Y; hh=(h-J0[k])@G[k].T+O[k]; te=[(Y,T2,vnorm(Y,T2)),(hh,Th,vnorm(hh,Th))]
            if was=='bank': b=bank_(*ZB); te.append((b[0],b[3],b[1]))
            ka,kh=kante(te); KA.append(ka); KH.append(kh); r_=ao(te,range(len(te))); A.append(r_[0]*(1-mulden(Y,dict(bank='bench',zug='pullup')[was],int(np.abs(ge_['S']-s).argmin())))); H.append(r_[1]); Ge.append(r_[2] if was=='bank' else 0)
        A,H=np.mean(A,0),np.mean(H,0); 
        for _ in range(2): A=.5*A+.5*(Wl@A)
        KA=fuellen(KA,lambda v:gl(v,14)); KH=fuellen(KH); np.savez(f'w/ao_u_{was}.npz',a=A,h=H,g=np.mean(Ge,0),ka=KA.astype(np.float32),kh=KH.astype(np.float32)); print(was,A.mean().round(3),H.mean().round(3),flush=True)
