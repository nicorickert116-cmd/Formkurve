"""Verdeckung und freie Sicht zum Kantenlicht im Stand und unten in der Kniebeuge -> w/ao_u_stand.npz, w/ao_u_squat.npz"""
import json,base64
from ao_u import *; from tuch import anlegen; J=json.load(open('seite4/avatar.json')); hn,ht,K,K16=J['hn'],J['ht'],J['K'],J['K16']; b=base64.b64decode(J['hose']); o=0
def rd(t,n):
    global o; a=np.frombuffer(b,t,n,o); o+=a.nbytes+3&~3; return a
rd('<f4',hn*3); rd('<f4',hn*4); rd('u1',hn*11); rd('<u2',hn*3); hi=rd('<u2',ht*3).reshape(-1,3).astype(int); hm=rd('<f4',hn*3).reshape(-1,3); hc=rd('<i2',hn*3*K16).reshape(K16,hn,3); hd=rd('i1',hn*3*(K-K16)).reshape(-1,hn,3); koef=np.frombuffer(base64.b64decode(J['koef']),'<f4').reshape(-1,K)
hose=lambda f:hm+np.tensordot(koef[f,:K16]/32767,hc,1)+np.tensordot(koef[f,K16:]/127,hd,1); ti=np.array(J['tiefe'])
if __name__=='__main__':
    g=np.load('w/weich_squat.npz')
    for was,ss in(('stand',(0,)),('squat',(1.,.66))):
        A=[];H=[];KA=[];KH=[]
        for s in ss:
            k=int(np.abs(g['S']-s).argmin()); G,O=g['G'][k],g['O'][k]; Y=mit(G,O,X0,g['C'][0,k]); f=int(np.abs(ti-s).argmin()); hh=anlegen(hose(f),f,G,O); te=[(Y,T2,vnorm(Y,T2)),(hh,hi,vnorm(hh,hi))]
            if s==ss[0] : print(was,'Hose y',hh[:,1].min().round(),hh[:,1].max().round(),'Becken',O[B['pelvis']].round())
            ka,kh=kante(te); KA.append(ka); KH.append(kh); r_=ao(te,range(2)); A.append(r_[0]*(1-(mulden(Y,'squat',k) if was=='squat' else 0))); H.append(r_[1])
        A,H=np.mean(A,0),np.mean(H,0)
        for _ in range(2): A=.5*A+.5*(Wl@A)
        KA=fuellen(KA,lambda v:gl(v,14)); KH=fuellen(KH); np.savez(f'w/ao_u_{was}.npz',a=A,h=H,ka=KA.astype(np.float32),kh=KH.astype(np.float32)); print(was,A.mean().round(3),flush=True)
