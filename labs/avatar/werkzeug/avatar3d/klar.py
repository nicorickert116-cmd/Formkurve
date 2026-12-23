"""Knetansicht: Durchschnittskörper in der Übung, oben Ausgleich von Stufe 2, unten eigener Ausgleich"""
import sys; sys.argv=['x','w/ph12.npz','w/fl12.npy']
import json,base64,uebung as U; from uebung import *; import cv2
src=open('ueb_pack.py').read(); a=src.index("j=np.argsort"); b=src.index("NS=25"); d=np.load('w/stufen.npz'); av=json.load(open('seite4/avatar.json')); nu=av['nu']; lo,hi=np.array(av['lo']),np.array(av['hi']); X=lo+np.frombuffer(base64.b64decode(av['body']),'<u2',nu*3).reshape(-1,3)/65535*(hi-lo); exec(src[a:b]); ST='01345'; a=src.index("# Mittellinie der Arme"); b=src.index("print('Armversatz"); exec(src[a:b])
K=np.array([np.array(k).reshape(2,NT,3) for k in kurv])
def schieb(w):
    s=np.zeros_like(X); t=tau/2*(NT-1); i=np.minimum(t.astype(int),NT-2); u=(t-i)[:,None]
    for q,ws in enumerate(w): s+=ws*(K[q][seite,i]*(1-u)+K[q][seite,i+1]*u)
    return s*fade[:,None]
def form(w): return X+sum(ws*d['D'+s] for s,ws in zip(ST,w))-schieb(w)
if __name__=='__main__':
    w=[float(v) for v in open('/tmp/w.txt').read().split(',')]; XM=form(w); F=[('zug',0,25),('zug',.5,320),('bank',.3,59),('bank',.7,255),('bank',.3,283),('bank',.5,20)]; R=[]
    for art in(0,1):
        o=[]
        for was,s,wi in F:
            fu=bank if was=='bank' else zug; G,O,P_,_=fu(s); c,nn=U.ausgleich(G,O,X if art==0 else XM); Y=skin(G,O,XM,Wq,mk)+np.einsum('vij,vj->vi',G[U.HB],c); m=(O[B['upperarm_l']]+O[B['upperarm_r']])/2; th=np.radians(wi); q=proj_np(m[None],np.array([th]),np.zeros((1,2)))[0,0]; N0_=vnorm(XM,T2); S=5; bx=(int(q[0]-65),int(q[1]-62),int(q[0]+65),int(q[1]+62)); o.append(bildchen(Y,[],th,bx,S))
        R.append(np.hstack(o))
    r=np.vstack(R); cv2.imwrite('/tmp/b.png',cv2.resize(r,None,fx=2400/r.shape[1],fy=2400/r.shape[1],interpolation=cv2.INTER_AREA))
