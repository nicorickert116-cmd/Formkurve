"""Harte Kante zwischen Flanke und Rücken (Naht der alten Vorder- und Rückansicht) in allen Körperstufen weich machen: w/*_vor.json -> seite4/avatar.json, stufen.json"""
import sys; sys.argv=['x','w/ph12.npz','w/fl12.npy']
from squat import *; import json,base64
E=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0); n=len(X0); Ad=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)).tocsr(); Wm=sp.diags(1/np.asarray(Ad.sum(1)).ravel())@Ad; st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); x,y,z=X0.T
def gl(v,k,m=1.):
    for _ in range(k): v=v+.6*m*(Wm@v-v)
    return v
w=lambda *k:np.clip(sum(Ws[:,i] for i,q in enumerate(order) if any(a in q for a in k)),0,1); ua=w('upperarm','lowerarm','hand'); N=gl(vnorm(X0,T2),25); N/=np.linalg.norm(N,axis=1,keepdims=True); q=np.sign(x)*N[:,0]
m=st(.30,.55,q)*st(.25,-.05,N[:,2])*st(338,362,y)*(1-st(478,505,y))*(ua<.25)*(np.abs(x)>25); m=gl(m,10)[:,None]; print('Fläche',(m>.3).mean().round(3))
A=json.load(open('w/avatar_vor.json')); S=json.load(open('w/stufen_vor.json')); nu=A['nu']; lo,hi=np.array(A['lo']),np.array(A['hi']); b=bytearray(base64.b64decode(A['body'])); X=lo+np.frombuffer(bytes(b[:nu*6]),'<u2').reshape(-1,3)/65535*(hi-lo); fo=np.frombuffer(base64.b64decode(S['form']),'<i2').reshape(-1,nu,3); D=[fo[k]/32767*S['ds'][k] for k in range(len(fo))]; print('Felder',len(fo))
glatt=lambda V,s:V+s*(gl(V,90,m)-V)
X2=glatt(X,.9); D2=[]
for k,(d,s) in enumerate(zip(D,(1.,1.,.5,1.,.5,None))): D2.append(glatt(d,.9) if s is None else (glatt(X+d,.9*s)-X2 if k!=5 else 0))
# Stufe 4 und 5 liegen auf einer Zwischenform: nur ihren eigenen Anteil glätten
b[:nu*6]=np.round((X2-lo)/(hi-lo)*65535).clip(0,65535).astype('<u2').tobytes(); A['body']=base64.b64encode(bytes(b)).decode(); S['ds']=[float(max(np.abs(d).max(),1e-6)) for d in D2]; S['form']=base64.b64encode(np.stack([np.round(d/s*32767).astype('<i2') for d,s in zip(D2,S['ds'])]).tobytes()).decode()
print('größte Verschiebung px',np.linalg.norm(X2-X,axis=1).max().round(1),[round(float(np.linalg.norm(a-c,axis=1).max()),1) for a,c in zip(D2,D)]); json.dump(A,open('seite4/avatar.json','w'),separators=(',',':')); json.dump(S,open('seite4/stufen.json','w'),separators=(',',':'))
