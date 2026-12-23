"""Stufe 0: wirklich schwacher Körper. Von Stufe 1 aus weiter in dieselbe Richtung: Muskelrelief geglättet, Arme/Beine/Schultern/Brust/Nacken schmaler, Gelenke bleiben"""
import sys; sys.argv=['x','w/ph12.npz','w/fl12.npy']
from squat import *; from ruhe_s import bild,ARMS
st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); d=dict(np.load('w/stufen.npz')); n=len(X0); X1=X0+d['D1']
E=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0); Ad=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)).tocsr(); W=sp.diags(1/np.asarray(Ad.sum(1)).ravel())@Ad
w=lambda *ks:np.clip(sum(Ws[:,i] for i,b in enumerate(order) if any(k in b for k in ks)),0,1); fest=np.clip(w('hand','index','middle','ring','pinky','thumb','foot','ball')+w('head'),0,1)
def sm(v,k):
    for _ in range(k): v=.4*v+.6*(W@v)
    return v
# 1 Relief glätten, ohne zu schrumpfen (Taubin)
Y=X1.copy(); g=(1-st(.0,.5,sm(fest,6)))[:,None]
for _ in range(90): Y=Y+g*.6*(W@Y-Y); Y=Y-g*.615*(W@Y-Y)
nabel=np.exp(-((X0[:,0])**2+(X0[:,1]-383)**2)/2/9**2)*(X0[:,2]>20); g2=.88*(1-.7*nabel); Y=X1+(Y-X1)*g2[:,None]
# 2 Gliedmaßen um die Knochenachse schmaler, an den Gelenken kaum
def stab(X,a,b,wt,prof):
    u=b-a; L=np.linalg.norm(u); u/=L; t=((X-a)@u)/L; q=a+u*np.clip(t,-.25,1.1)[:,None]*L; return X+(q-X)*(np.interp(t,*prof)*wt)[:,None]
for s in 'lr':
    Ju,Je,Jh=(J0[B[k+s]] for k in('upperarm_','lowerarm_','hand_')); Jt,Jk,Jf=(J0[B[k+s]] for k in('thigh_','calf_','foot_'))
    Y=stab(Y,Ju,Je,sm(w('upperarm_'+s,'upperarm0_'+s),3),([-.25,0,.2,.45,.7,.93,1.05],[.12,.19,.29,.35,.31,.14,.08]))
    Y=stab(Y,Je,Jh,sm(w('lowerarm_'+s,'lowerarm2_'+s,'lowerarm3_'+s),3),([-.1,0,.22,.5,.85,1],[.08,.13,.28,.24,.10,.04]))
    Y=stab(Y,Jt,Jk,sm(w('thigh_'+s),4)*(X0[:,1]<300),([0,.2,.45,.75,.95,1.05],[.10,.15,.17,.14,.06,.03])) if False else Y
    tw=sm(w('thigh_'+s),10); Y=stab(Y,Jt+np.array([0,0,0]),Jk,tw,([-.1,.05,.25,.5,.78,.95,1.05],[.02,.09,.21,.25,.19,.08,.04])); Y=stab(Y,Jk,Jf,sm(w('calf_'+s),4),([-.05,.05,.3,.55,.85,1],[.04,.08,.28,.24,.08,.02]))
# 3 Rumpf: Brust flach, Latissimus weg, Nacken schmal, Po flacher, Bauch weich
x,y,z=X0.T; ax=np.abs(x); arm=w('upperarm','lowerarm'); tor=1-sm(arm,4)
seite=st(388,440,y)*st(520,475,y)*st(4,74,ax)*tor; Y[:,0]-=np.sign(x)*10.*seite
brust=st(428,452,y)*st(512,484,y)*st(0,12,z)*st(78,52,ax)*tor; Y[:,2]-=6.5*brust
ruecken=st(400,440,y)*st(525,490,y)*st(5,-12,z)*st(85,60,ax)*tor; Y[:,2]+=5.5*ruecken
hals=st(520,540,y)*(1-st(.3,.9,w('head'))); hc=np.array([0,0,J0[B['neck_01']][2]]); Y[:,0]-=(Y[:,0])*.14*hals; Y[:,2]-=(Y[:,2]-hc[2])*.12*hals
trap=st(488,508,y)*st(562,530,y)*st(4,30,ax)*st(92,48,ax); Y[:,1]-=6.*sm(trap,8); 
po=st(262,290,y)*st(352,322,y)*st(-5,-30,z)*st(75,50,ax)*(1-arm); Y[:,2]+=10.*po
huefte=st(205,250,y)*st(392,345,y)*(1-arm); Y[:,0]-=Y[:,0]*.085*huefte; Y[:,2]-=(Y[:,2]+4)*.05*huefte
taille=st(345,365,y)*st(440,410,y)*(1-arm); Y[:,0]-=Y[:,0]*.05*taille
# Schultern schmaler: der ganze Arm rückt nach innen, zum Handgelenk hin nicht mehr
arml=sm(w('upperarm','lowerarm'),3); Je,Jh,Ju=(J0[B[k+'l']] for k in('lowerarm_','hand_','upperarm_')); lauf=np.interp(y,[Jh[1],Je[1],Ju[1]],[0,.55,1.]); schl=st(455,500,y)*st(8,76,ax)*(1-arml); Y[:,0]-=np.sign(x)*8.*np.maximum(arml*lauf,schl*st(545,515,y))
bauch=st(352,368,y)*st(425,398,y)*st(8,30,z)*st(52,30,ax); Y[:,2]+=1.5*bauch
flach=np.maximum(st(415,438,y)*st(520,500,y)*st(-2,14,z)*st(80,60,ax)*(1-.6*arm),.6*ruecken/ max(ruecken.max(),1e-6)); flach=sm(flach,6)
for _ in range(140): Nn_=vnorm(Y,T2); Y=Y+Nn_*((flach*.6)*((W@Y-Y)*Nn_).sum(1))[:,None]      # nur senkrecht zur Haut, sonst zieht es sich an den Brustwarzen zusammen
for sx in(-1,1):                                                          # Brustwarze: Fläche aus der Umgebung (quadratisch) statt Spitze
    i0=np.argmin(np.hypot(X0[:,0]-sx*37,X0[:,1]-452)+1e3*(X0[:,2]<10)); c0=Y[i0]; r_=np.hypot(Y[:,0]-c0[0],Y[:,1]-c0[1]); v_=(Y[:,2]>0)&(arm<.3); ri=v_&(r_>13)&(r_<27); f_=lambda p:np.stack([1+0*p[:,0],p[:,0],p[:,1],p[:,0]**2,p[:,1]**2,p[:,0]*p[:,1]],1); q_=Y[:,:2]-c0[:2]; ko=np.linalg.lstsq(f_(q_[ri]),Y[ri,2],rcond=None)[0]; k_=v_&(r_<22); m_=st(22,9,r_[k_]); Y[k_,2]=Y[k_,2]*(1-m_)+(f_(q_[k_])@ko+.7*np.exp(-(r_[k_]/2.6)**2))*m_
D=Y-X0; fg=(sm((fest>.5).astype(float),10))[:,None]; D=sm(D,3); D=D*(1-fg)+(d['D1'])*fg*np.where(w('head')[:,None]>.5,1,1)
r=d['r1'].copy(); r[0]+=np.radians([0,-3.,-5.5]); r[4]+=np.radians([0,3.,5.5]); r[1]+=np.radians([0,0,3.]); r[5]+=np.radians([0,0,-3.])   # Schultern hängen etwas, Arme bleiben locker am Körper
d['D0']=D; d['r0']=r; np.savez('w/stufen.npz',**d); print('|D0-D1|',np.linalg.norm(D-d['D1'],axis=1).mean().round(2),np.linalg.norm(D-d['D1'],axis=1).max().round(1))

# Haut: Muskelschatten heraus, Brustwarzen, Nabel, Hände, Füße, Knie bleiben
import os; os.environ['STUFE']='1'
from tex import texgeo,TS; t=np.load('w/hr1.npz'); T=t['tex']; I,Bc=texgeo(X0); ok=I>=0; Q=np.zeros((TS,TS,3),np.float32); tt=T2[I[ok]]; b=np.c_[1-Bc[ok].sum(1),Bc[ok]]; Q[ok]=(X0[tt]*b[...,None]).sum(1); fe=np.zeros((TS,TS),np.float32); fe[ok]=(fest[tt]*b).sum(1)
def bl(v,s): a=cv2.GaussianBlur(v*ok[...,None],(0,0),s); m=cv2.GaussianBlur(ok.astype(np.float32),(0,0),s); return a/np.maximum(m,1e-3)[...,None]
lo=bl(T,34.); mid=bl(T,3.); q=Q; nip=np.exp(-((np.abs(q[...,0])-37)**2+(q[...,1]-452)**2)/2/7**2)*(q[...,2]>10); nab=np.exp(-(q[...,0]**2+(q[...,1]-383)**2)/2/7**2)*(q[...,2]>10); beh=np.clip(np.maximum(np.maximum(nip,nab)*1.3,fe),0,1)[...,None]
print('Brustwarze?',np.round([np.nanmin(T[(np.abs(np.abs(q[...,0])-37)<12)&(np.abs(q[...,1]-452)<14)&(q[...,2]>20)][:,1])],2))
T0=lo+.16*(mid-lo)+(T-mid)*.7; T0=T0*(1-beh)+T*beh; T0[~ok]=T[~ok]; from scipy.ndimage import distance_transform_edt; ii=distance_transform_edt(~ok,return_distances=False,return_indices=True); T0=T0[ii[0],ii[1]]; np.savez('w/hr0.npz',tex=T0.astype(np.float32),ges=t['ges'],mt=t['mt'])
