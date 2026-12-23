"""Stellen, an denen die Hautfarbe aus dem Stand eingebrannte Schatten hat (Achsel, Flanke, Halsgrube): in den Übungen dort ruhige Hautfarbe -> w/rein.npz"""
import sys; sys.argv=['x','w/ph12.npz','w/fl12.npy']
from squat import *
E=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0); n=len(X0); Ad=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)).tocsr(); Wm=sp.diags(1/np.asarray(Ad.sum(1)).ravel())@Ad
st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); x,y,z=X0.T; ax=np.abs(x); b=np.load('w/ao_2.npz')['b']; ge=-(np.load('w/hr2.npz')['ges']@np.array([.114,.587,.299])); N=vnorm(X0,T2)
w=lambda *k:np.clip(sum(Ws[:,i] for i,q in enumerate(order) if any(a in q for a in k)),0,1); ua=w('upperarm'); un=w('lowerarm','hand','index','middle','ring','pinky','thumb'); kopf=w('head')
seite=(np.sign(x)*N[:,0]>.72)&(ua<.5)&(un<.1)&(y>350)&(y<505)&(ax>34)                       # Rumpfseite
arm=(ua>.35)&(y>415)&(np.sign(x)*N[:,0]<-.05)                                                # Innenseite des Oberarms
achsel=((b<.50)&(y>440)&(y<515)&(ax>34)&(un<.1))|((np.hypot(ax-61,y-472)<19)&(un<.1)); hals=(y>520)&(y<560)&(kopf<.6)&(ax<34)&((ge>.10)|(b<.62))
m=(seite|arm|achsel|hals).astype(float)
for _ in range(2): m=np.maximum(m,(Ad@m>0)*1.)
Ng=N.copy()
for _ in range(12): Ng=.4*Ng+.6*(Wm@Ng)
m=m*(1-st(.62,.85,Ng[:,2])*(un<.5)*(ua<.5)*(y<500)*(y>350))*(np.hypot(ax-38,y-452)>9)
for _ in range(14): m=.4*m+.6*(Wm@m)
m=st(.12,.80,m); np.savez('w/rein.npz',m=m.astype(np.float32)); print('Anteil',m.mean().round(3))
if __name__=='__main__':
    from gr_bild import gruppen; P=np.zeros((n,12)); P[:,4]=m; P[:,11]=1-m; gruppen(P,'/tmp/b.png',(0,45,90,135,180),(60,60,380,340),2.4,False)
