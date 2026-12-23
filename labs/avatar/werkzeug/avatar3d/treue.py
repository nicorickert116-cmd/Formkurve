"""Formtreue: jeder Körperabschnitt in jeder Haltung gegen denselben Abschnitt im Stand. Rest nach bester starrer Deckung (px, 3,56 px = 1 cm), Dicke und Verdrehung."""
import sys; sys.argv=['x']
from gelenk import *
TEILE=[]
for sd in 'lr':
    for nm,a_,b_,ks in(('Oberarm','upperarm_','lowerarm_',('upperarm_'+sd,'upperarm0_'+sd)),('Unterarm','lowerarm_','hand_',('lowerarm_'+sd,'lowerarm2_'+sd,'lowerarm3_'+sd)),('Oberschenkel','thigh_','calf_',('thigh_'+sd,)),('Unterschenkel','calf_','foot_',('calf_'+sd,))):
        t=lage(0,a_+sd,b_+sd); w=sw(*ks)
        for u,v in((0,.25),(.25,.5),(.5,.75),(.75,1.)):
            k=(w>.5)&(t>=u)&(t<v)&~((nm=='Oberschenkel')&(y>228)); 
            if k.sum()>40: TEILE.append((nm+' '+sd,f'{int(u*100)}-{int(v*100)}%',np.nonzero(k)[0],J0[B[a_+sd]],J0[B[b_+sd]]))
def pruefe(X,Z):
    o=[]
    for nm,ab_,k,p,q in TEILE:
        a_,b_=X[k],Z[k]; ca,cb=a_.mean(0),b_.mean(0); u,_,v=np.linalg.svd((b_-cb).T@(a_-ca)); R=u@np.diag([1,1,np.sign(np.linalg.det(u@v))])@v; e=np.linalg.norm((a_-ca)@R.T+cb-b_,axis=1); ax=(q-p)/np.linalg.norm(q-p); ra=a_-ca; ra=np.linalg.norm(ra-np.outer(ra@ax,ax),axis=1).mean(); bx=R@ax; rb=b_-cb; rb=np.linalg.norm(rb-np.outer(rb@bx,bx),axis=1).mean(); o.append((np.sqrt((e**2).mean()),np.percentile(e,95),rb/ra))
    return np.array(o)
if __name__=='__main__':
    for name in KEY:
        g=np.load(f'w/weich_{name}.npz'); K=len(g['S'])
        for a in(2,0):
            X=(ROH if name=='squat' else MITTE)[a]; P=np.array([pruefe(X,(Y:=skin(g['G'][k],g['O'][k],X,Wq,mk))+np.einsum('vij,vj->vi',g['G'][k][HB],g['C'][a,k])) for k in range(K)]); L_=np.array([pruefe(X,skin(g['G'][k],g['O'][k],X,Wq,mk)) for k in range(K)]); print(name,'Stufe',ANK[a])
            for i,(nm,ab_,*_ ) in enumerate(TEILE):
                if ' l' in nm: print('  %-15s %-8s Rest rms max %.1f px (nur Knochen %.1f)  Dicke %.2f..%.2f'%(nm,ab_,P[:,i,0].max(),L_[:,i,0].max(),P[:,i,2].min(),P[:,i,2].max()))
