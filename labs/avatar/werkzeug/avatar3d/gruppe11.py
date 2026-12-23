"""Zwei neue Muskelgruppen: Nacken (oberer Trapezmuskel) und Unterarme. Bereich je Netzpunkt -> w/mbereich3.npz (11 Gruppen + frei)"""
from gr_bild import *
P=np.load('w/mbereich2.npz')['P'].clip(0,1); P/=P.sum(1,keepdims=True); x,y,z=X0.T; ax=np.abs(x); n=len(X0)
E=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0); Ad=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)).tocsr(); Wm=sp.diags(1/np.asarray(Ad.sum(1)).ravel())@Ad
arm=Ws[:,[i for i,b in enumerate(order) if any(k in b for k in('upperarm','lowerarm','hand'))]].sum(1)
def weichmin(*f,k=3.): f=np.array(f); return -k*np.log(np.exp(-f/k).sum(0))
fn=weichmin(y-(494+.36*ax),np.interp(ax,[0,24,34,50,72],[6,-1,-6,-13,-20])-z,564-y+.05*z,71-ax); fn=np.where(arm>.6,-20,fn)
fu=np.full(n,-99.); T_=np.zeros(n)
for s in 'lr':
    a,b=J0[B['lowerarm_'+s]],J0[B['hand_'+s]]; L=np.linalg.norm(b-a); t=((X0-a)@(b-a))/L**2; w=Ws[:,[B[k+s] for k in('lowerarm_','lowerarm2_','lowerarm3_','hand_')]].sum(1); q=weichmin((t+.02)*L,(.90-t)*L); k=w>.35; fu[k]=q[k]; T_[k]=t[k]
def feld(f,b=9.):
    m=np.clip(.5+f/b/2,0,1)
    for _ in range(5): m=.4*m+.6*(Wm@m)
    return m
N_,U_=feld(fn),feld(fu); Q=np.zeros((n,12)); Q[:,:9]=P[:,:9]*(1-np.maximum(N_,U_))[:,None]; Q[:,9]=N_; Q[:,10]=U_; Q[:,11]=np.maximum(1-Q[:,:11].sum(1),0); Q/=Q.sum(1,keepdims=True)
np.savez('w/mbereich3.npz',P=Q); lab=Q.argmax(1); print(np.bincount(lab,minlength=12))
if __name__=='__main__': gruppen(Q,'/tmp/b.png',(0,35,90,145,180,215),(40,40,392,400),2.,False)
