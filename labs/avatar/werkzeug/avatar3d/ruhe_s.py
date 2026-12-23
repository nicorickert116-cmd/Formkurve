"""Körperstufen in die gemeinsame Ruhelage bringen: Armhaltung herausrechnen (bleibt als kleine Knochendrehung je Stufe), Beine und Rumpf bleiben Form"""
import sys; sys.argv=['x','w/ph12.npz','w/fl12.npy']
from squat import *
ARMS=[B[n+s] for s in 'lr' for n in('clavicle_','upperarm_','lowerarm_','hand_')]; mir_=[B[b[:-2]+('_r' if b.endswith('_l') else '_l')] if b[-2:] in('_l','_r') else i for i,b in enumerate(order)]
def rot_nur_arme(r):
    q=np.zeros_like(r); q[ARMS]=r[ARMS]; return q
def bild(rot):
    R=rodr(t64(rot)).numpy(); G=np.zeros((nb_,3,3)); O=np.zeros((nb_,3))
    for i,p in enumerate(par):
        if p<0: G[i]=R[i]; O[i]=J0[i]
        else: G[i]=G[p]@R[i]; O[i]=O[p]+G[p]@(J0[i]-J0[p])
    t=O-np.einsum('bij,bj->bi',G,J0); return np.einsum('vb,bij->vij',Ws,G),Ws@t
def lade(s):
    f=np.load(f'w/f{s}.npz'); X=np.load(f'w/p{s}.npz')['X'].astype(np.float64); M,m=bild(rot_nur_arme(f['rot'])); Xr=np.linalg.solve(M,(X-m)[...,None])[...,0]; r=rot_nur_arme(f['rot']); r=(r+r[mir_]*[1,-1,-1])/2; return Xr,r,X
import os; sys_s=os.environ.get('ST','1345')
if __name__=='__main__':
    E=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0); n=len(X0); Ad=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)).tocsr(); W=sp.diags(1/np.asarray(Ad.sum(1)).ravel())@Ad
    kopf=np.clip(Ws[:,B['head']],0,1); kopf=np.where(X0[:,1]>X0[Ws[:,B['head']]>.9][:,1].min()+6,1,kopf); hd=np.clip(sum(Ws[:,B[n]] for n in order if any(k in n for k in('index','middle','ring','pinky','thumb','hand'))),0,1); fu=np.clip(sum(Ws[:,B[n]] for n in order if 'ball' in n)+.6*sum(Ws[:,B[n]] for n in order if 'foot' in n),0,1)
    fk=(sum(Ws[:,B[n]] for n in order if 'foot' in n or 'ball' in n)>.6); tk=sum(Ws[:,B[n]] for n in order if 'spine' in n or 'clavicle' in n or 'upperarm' in n)>.6; armk=sum(Ws[:,i] for i in ARMK)>.5; kopfm=(Ws[:,B['head']]>.9).astype(float)
    for _ in range(170): kopfm=np.maximum(.4*kopfm+.6*(W@kopfm),Ws[:,B['head']]>.9)
    o={}
    for s in sys_s:
        Xr,r,X=lade(s)
        # Drehung um die Hochachse und Versatz am Boden: Füße stehen auf allen Stufen gleich
        def yaw(k):
            a,b=Xr[k][:,[0,2]],X0[k][:,[0,2]]; ma,mb=a.mean(0),b.mean(0); H_=(a-ma).T@(b-mb); return np.arctan2(H_[0,1]-H_[1,0],H_[0,0]+H_[1,1]),ma,mb
        st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); f1,ma1,mb1=yaw(fk); f2,ma2,mb2=yaw(tk); h=np.where(armk,1,st(40,330,X0[:,1])); w_=f1*(1-h)+f2*h; ma=ma1*(1-h[:,None])+ma2*h[:,None]; mb=mb1*(1-h[:,None])+mb2*h[:,None]; q=Xr[:,[0,2]]-ma; c_,s_=np.cos(w_),np.sin(w_); Xr[:,[0,2]]=np.stack([q[:,0]*c_-q[:,1]*s_,q[:,0]*s_+q[:,1]*c_],1)+mb; D=Xr-X0; w_=np.array([f1,f2]); ma=ma1; mb=mb1
        kk=Ws[:,B['head']]>.9; mh=D[kk].mean(0); hoch=st(300,545,X0[:,1])*(1-np.clip(sum(Ws[:,i] for i in ARMK),0,1)*0); D=D-hoch[:,None]*mh; print('   Drehung °',np.rad2deg(w_).round(2),'Versatz',(mb-ma).round(1),'Kopfversatz entfernt',mh.round(1))
        # Hände, Zehen und Kopf: nur glatter Anteil des Unterschieds (Finger wackeln im Video, sind aber dieselben)
        km=kopfm; Dg=D.copy()
        for _ in range(70): Dg=Dg+np.clip(km*2.2,0,1)[:,None]*.7*(W@Dg-Dg)
        D=Dg*(1-km[:,None])          # Kopf ist auf allen Stufen derselbe
        for part,it in((hd,60),(fu,40)):
            Dg=D.copy()
            for _ in range(it): Dg=Dg+(part>.02)[:,None]*(W@Dg-Dg)
            D=D*(1-part[:,None])+Dg*part[:,None]
        o[f'D{s}']=D; o[f'r{s}']=r[ARMS]; print(s,'|D|',np.linalg.norm(D,axis=1).mean().round(2),np.linalg.norm(D,axis=1).max().round(1),'Kopf',np.linalg.norm(D[kopf>.9],axis=1).mean().round(2),'Hand',np.linalg.norm(D[hd>.9],axis=1).mean().round(2),'Fuß',np.linalg.norm(D[fu>.9],axis=1).mean().round(2),'Arme °',np.rad2deg(r[ARMS[:4]]).round(1).tolist())
    o['D2']=np.zeros_like(X0); o['r2']=np.zeros((len(ARMS),3)); np.savez('w/stufen.npz',ARMS=ARMS,**o)
