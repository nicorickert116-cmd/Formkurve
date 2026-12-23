"""Übungen für die Seite: Haltungen über den Weg s, Gelenkform aus gelenk.py (auch für die Kniebeuge), ruhende Hose je Körperstufe, Verdeckung, Geräte -> seite4/uebung.json"""
import json,base64,os,sys
import uebung as U; from uebung import *; from geraet import *; from ao_u import ZB
from scipy.spatial.transform import Rotation as Ro
b6=lambda x:base64.b64encode(x).decode(); Zi='seite4/'; ST='01345'; d=np.load('w/stufen.npz'); av=json.load(open(Zi+'avatar.json')); nu=av['nu']; body=base64.b64decode(av['body']); lo,hi=np.array(av['lo']),np.array(av['hi']); X=lo+np.frombuffer(body,'<u2',nu*3).reshape(-1,3)/65535*(hi-lo)
j=np.argsort(-Ws,1)[:,:4]; w=np.take_along_axis(Ws,j,1); w/=w.sum(1,keepdims=True); wi=np.floor(w*255); wi[:,0]+=255-wi.sum(1); Wq=np.zeros_like(Ws); np.put_along_axis(Wq,j,wi/255,1); U.Ws=Wq; U.HB=j[:,0]; mk=U.mK_     # genau die Gewichte der Seite
NS=25; VC=[-12.,-2.,8.]; S=np.linspace(0,1,NS); H=dict(np.load('w/hose.npz')); Tg=H['T'].astype(int); n0=len(H['P']); Ek=np.concatenate([Tg[:,[0,1]],Tg[:,[1,2]],Tg[:,[2,0]]]); key=lambda e:np.minimum(e[:,0],e[:,1])*100000+np.maximum(e[:,0],e[:,1]); kk=key(Ek); uu,cc=np.unique(kk,return_counts=True); ra=Ek[np.isin(kk,uu[cc==1])]; ra=ra[H['hem'][ra].all(1)]; rv=np.unique(ra); BK=B['pelvis']; assert n0+len(rv)==av['hn']
# Brust- und Rückenhöhe auf der Bank je Stufe (gegen Stufe 2)
G,O,P_,_=bank(1.); hinten=~ARMV&(X0[:,2]<0)&(X0[:,1]>440)&(X0[:,1]<520); br0=None; mass={}
for s in '2'+ST:
    Y=skin(G,O,X0+(d['D'+s] if s!='2' else 0),Ws,mk); br=~ARMV&(np.abs(Y[:,2]-BANK['zunten'])<6)&(np.abs(X0[:,0])<75)&(Y[:,1]>200)&~HEAD; mass[s]=(Y[br,1].max(),np.percentile(Y[hinten,1],2)); br0=np.nonzero(br)[0][Y[br,1].argmax()] if s=='2' else br0
# Mittellinie der Arme je Stufe: in der Übung sitzen Arm und Hand genau auf den Knochen, damit die Hand die Stange trifft
armw=np.clip(Ws[:,[i for i,q in enumerate(order) if any(k in q for k in('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb'))]].sum(1),0,1); handw=Ws[:,[i for i,q in enumerate(order) if any(k in q for k in('hand','index','middle','ring','pinky','thumb'))]].sum(1); tau=np.zeros(len(X0)); seite=(X0[:,0]<0).astype(int); from scipy.ndimage import gaussian_filter1d
for k,sd in enumerate('lr'):
    m=(seite==k)&(armw>.02); a_,b_,c_=(J0[B[q+sd]] for q in('upperarm_','lowerarm_','hand_')); t1=((X0-a_)@(b_-a_))/((b_-a_)@(b_-a_)); t2=((X0-b_)@(c_-b_))/((c_-b_)@(c_-b_)); u_=Ws[:,[i for i,q in enumerate(order) if q.endswith('_'+sd) and any(k_ in q for k_ in('lowerarm','hand','index','middle','ring','pinky','thumb'))]].sum(1)<.5; t_=np.where(u_,np.clip(t1,0,1),1+np.clip(t2,0,1)); tau[m]=np.where(handw>.5,2.,t_)[m]
NT=33; tg=np.linspace(0,2,NT); st_=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); fade=st_(.12,.75,tau)*st_(.3,.9,armw); kurv=[]
for s in ST:
    D=d['D'+s]; q=[]
    for k in(0,1):
        m=(seite==k)&(armw>.9); hk=m&(handw>.9); c=np.array([(D[m&(handw<.5)]*(w_:=np.exp(-((tau[m&(handw<.5)]-t)/.09)**2))[:,None]).sum(0)/max(w_.sum(),1e-6) for t in tg]); h_=D[hk].mean(0); c=c*(1-st_(1.75,2.,tg))[:,None]+h_*st_(1.75,2.,tg)[:,None]; q.append(gaussian_filter1d(c,1.,axis=0,mode='nearest'))
    kurv.append(np.round(np.array(q),3).ravel().tolist())
print('Armversatz an der Hand je Stufe',[np.round(np.array(k).reshape(2,NT,3)[0,-1],1).tolist() for k in kurv])
def gelenkform(name):
    '''Verschiebungen aller Schlüsselhaltungen und Stufen als wenige Grundformen: fein (16 Bit) für die großen, 8 Bit für die kleinen'''
    g=np.load(f'w/weich_{name}.npz'); C=g['C'].astype(float); KN=C.shape[1]; idx=np.nonzero(np.abs(C).max((0,1,3))>.05)[0]; C=C[:,:,idx]; F=np.concatenate([C[0],C[1]-C[0],C[2]-C[0],C[3]-C[0],C[4]-C[2]]).reshape(5*KN,-1); A=C.reshape(5*KN,-1)
    w_,V=np.linalg.eigh(A@A.T); V=V[:,::-1]; e=[]
    for r in range(6,24):
        q=A-V[:,:r]@(V[:,:r].T@A); e=np.linalg.norm(q.reshape(5*KN,-1,3),axis=2)
        if np.percentile(e,99.9)<.45 and e.max()<1.3: break
    Bs=V[:,:r].T@A; Bs/=np.linalg.norm(Bs,axis=1,keepdims=True); ko=F@Bs.T; mx=np.abs(Bs).max(1); hub=mx*np.abs(ko).max(0); n16=int((hub>1.6).sum()); o=np.argsort(-hub); Bs,ko,mx=Bs[o],ko[:,o],mx[o]
    q16=np.round(Bs[:n16]/mx[:n16,None]*32767).astype('<i2'); q8=np.round(Bs[n16:]/mx[n16:,None]*127).astype('i1'); koef=(ko*mx).reshape(5,KN,r); koef[...,:n16]/=32767; koef[...,n16:]/=127
    Qk=[]
    for G in g['G']: q=Ro.from_matrix(G).as_quat(); Qk.append(np.round(q,5).ravel().tolist())
    print(name,'Grundformen',r,'fein',n16,'Punkte',len(idx),'Rest max %.2f 99,9%% %.2f px'%(e.max(),np.percentile(e,99.9)),flush=True)
    return dict(s=np.round(g['S'],4).tolist(),r=r,n16=n16,idx=b6(idx.astype('<u2').tobytes()),f16=b6(q16.tobytes()),f8=b6(q8.tobytes()),koef=b6(koef.astype('<f4').tobytes()),quat=Qk,ort=[np.round(o_,3).ravel().tolist() for o_ in g['O']])
def rand(was):
    a=np.load(f'w/ao_u_{was}.npz'); ka=np.c_[a['ka'],np.load('w/rein.npz')['m'],a['a']]; return b6(np.round(ka.clip(0,1)*255).astype('u1').tobytes())
aus={}
for name,was,fu in(('bench','bank',bank),('pullup','zug',zug)):
    vs=VC if was=='bank' else [0.]; Q=[];Op=[];Ba=[]
    for c in vs:
        for s in S:
            G,O,P_,_=fu(s,c) if was=='bank' else fu(s); Q.append(Ro.from_matrix(G).as_quat()); Op.append(O); Ba.append(P_)
    Q=np.array(Q); 
    for i in range(1,len(Q)): f=(Q[i]*Q[0 if i%NS==0 else i-1]).sum(1)<0; Q[i][f]*=-1
    ho=[]
    for s in '2'+ST: y=np.load(f'w/hu_{was}{s}.npz')['Y'].astype(float); y=np.r_[y,y[rv]-vnorm(y,Tg)[rv]*1.7]-[0,300,0]; ho.append(np.round(y*200).clip(-32767,32767).astype('<i2'))
    a=np.load(f'w/ao_u_{was}.npz'); b2=np.load('w/ao_2.npz')['b']; ver=np.clip(a['a']/np.maximum(b2,.05),0,1.5); ha=np.r_[a['h'],a['h'][rv]]; ka=np.c_[a['ka'],np.load('w/rein.npz')['m'],a['a']]; hk_=np.c_[np.r_[a['kh'],a['kh'][rv]],np.zeros((len(ha),2))]
    if was=='bank': ge=[dict(zip('VNMT',bank_(*ZB)),ao=a['g'],art='bank'),dict(zip('VNMT',hantel()),art='hantel')]
    else: st_=stange(); ge=[dict(V=st_[0]-[0,ZUG['y'],0],N=st_[1],M=st_[2],T=st_[3],art='stange')]
    gg=[dict(art=g['art'],n=len(g['V']),nt=len(g['T']),pos=b6(np.round(g['V']*25).astype('<i2').tobytes()),nm=b6(np.c_[np.round(g['N']*127),g['M']].astype('i1').tobytes()),ao=b6(np.round(np.clip(g.get('ao',np.ones(len(g['V']))),0,1)*255).astype('u1').tobytes()),idx=b6(g['T'].astype('<u2').tobytes())) for g in ge]
    aus[name]=dict(vc=vs,quat=b6(np.round(Q*32767).astype('<i2').tobytes()),ort=b6(np.array(Op).astype('<f4').tobytes()),bar=np.round(Ba,3).ravel().tolist(),gelenk=gelenkform(name),ao=b6(np.round(ver/1.5*255).astype('u1').tobytes()),hose=[b6(h.tobytes()) for h in ho],kante=b6(np.round(ka.clip(0,1)*255).astype('u1').tobytes()),hkante=b6(np.round(hk_.clip(0,1)*255).astype('u1').tobytes()),hao=b6(np.round(ha.clip(0,1)*255).astype('u1').tobytes()),geraete=gg)
def hrand(was): h=np.load(f'w/ao_u_{was}.npz')['kh']; return b6(np.round(np.c_[h,np.zeros((len(h),2))].clip(0,1)*255).astype('u1').tobytes())
aus.update(stand=dict(kante=rand('stand'),hkante=hrand('stand')),squat=dict(kante=rand('squat'),hkante=hrand('squat'),gelenk=gelenkform('squat')))
# ruhige Hautfarbe je Stufe (Mittel der Brust), für Achsel und Flanke in der Übung
import cv2; sys.argv=['x','w/ph12.npz','w/fl12.npy']; from tex import texgeo; Ib,Bb=texgeo(X0); okb=Ib>=0; tb=T2[Ib[okb]]; bb=np.c_[1-Bb[okb].sum(1),Bb[okb]]; Qb=(X0[tb]*bb[...,None]).sum(1); kb=(np.abs(Qb[:,0])<50)&(Qb[:,1]>400)&(Qb[:,1]<500)&(Qb[:,2]>0); TSb=Ib.shape[0]; farbe=[]
for s in '2'+ST: im=cv2.resize(cv2.imread(Zi+f'haut{s}.webp'),(TSb,TSb),interpolation=cv2.INTER_AREA)[...,::-1]/255.; farbe.append(np.median(im[okb][kb],0).round(4).tolist())
print('Hautfarbe je Stufe',farbe); aus.update(farbe=farbe,nt=NT,armkurve=kurv,armt=b6(np.round(tau/2*255).astype('u1').tobytes()),armf=b6(np.round(fade*255).astype('u1').tobytes()),ns=NS,brust=[round(float(mass[s][0]-mass['2'][0]),2) for s in ST],ruecken=[round(float(mass[s][1]-mass['2'][1]),2) for s in ST],brustpunkt=int(br0),becken=np.round(J0[BK]-[0,300,0],3).tolist()); print({k:aus[k] for k in('brust','ruecken','brustpunkt')})
json.dump(aus,open(Zi+'uebung.json','w'),separators=(',',':')); print(os.path.getsize(Zi+'uebung.json'))
