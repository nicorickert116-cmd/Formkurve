"""Schwerpunkt je Körperstufe mit derselben Kniebeuge: Masse je Körperteil nach dem Volumen der Stufe"""
import sys; sys.argv=['x','w/ph12.npz','w/fl12.npy']
import squat as q; from squat import *
d=np.load('w/stufen.npz')
def teile(X):
    a=X[T2]; W3=Ws[T2].mean(1); v=np.einsum('ij,ij->i',a[:,0],np.cross(a[:,1],a[:,2]))/6; o={}
    for n,(m,ks) in SEG.items():
        for sd in(('l','r') if n not in('kopf','rumpf') else (None,)):
            K=[i for i,b in enumerate(order) if any(k in b for k in ks) and (sd is None or b.endswith('_'+sd))]; o[(n,sd)]=W3[:,K].sum(1)
    return a,v,o
def mit(X):
    a,v,o=teile(X); fl=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)/2; mi=a.mean(1); W3=Ws[T2].mean(1); r=[]
    a2,_,_=teile(X0); 
    for (n,sd),w in o.items():
        K=[i for i,b in enumerate(order) if any(k in b for k in SEG[n][1]) and (sd is None or b.endswith('_'+sd))]; A=fl*w; c=(mi*A[:,None]).sum(0)/A.sum(); wk=np.array([(W3[:,k]*fl).sum() for k in K])
        # Volumen über Kegel vom Teilschwerpunkt aus
        vol=lambda b:np.abs((np.einsum('ij,ij->i',b[:,0]-c,np.cross(b[:,1]-c,b[:,2]-c))/6*w).sum()); r.append((n,SEG[n][0]/(2 if sd else 1)*vol(a)/vol(a2),c,K,wk/wk.sum()))
    t=sum(x[1] for x in r); return [(n,m/t,c,K,w) for n,m,c,K,w in r],t
for s in '21345':
    X=X0+(d['D'+s] if s!='2' else 0); q.SP,t=mit(X); print('Stufe',s,'Masse',round(t*100,1),'Schwerpunkt z', [round(float(q.schwerpunkt(*POS)[2]),1) for POS in [pose_s0 for pose_s0 in HALT]] if 'HALT' in globals() else '') if False else None
    if s=='2': HALT=None; sp2=q.SP
    q.SP=sp2; H_=[pose_s(a) for a in(0,.25,.5,.75,1)]; q.SP=mit(X)[0]; print('Stufe',s,'Masse %',round(t*100,1),'Schwerpunkt z',[round(float(q.schwerpunkt(*h)[2]),1) for h in H_])
