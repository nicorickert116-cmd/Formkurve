"""Labor-Seite mit 3D-Avatar und Körperstufen: ein Netz, ein Skelett, je Stufe Verschiebung + Haut + Verdeckung + Stoffablauf"""
import json,base64,os,shutil,sys; sys.argv=['x','w/ph12.npz','w/fl12.npy']
from squat import *; from anim import N1,VOR,SF
from scipy.ndimage import distance_transform_edt; from scipy.spatial.transform import Rotation as Ro; from scipy.spatial import cKDTree
glg=lambda v:np.convolve(np.pad(v,1,'edge'),[.25,.5,.25],'valid')
Z='seite4/'; ST='01345'; L=np.load('w/L12f.npz'); d=np.load('w/stufen.npz'); st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); b6=lambda x:base64.b64encode(x).decode()
arm=sum(Ws[:,B[n]] for n in order if any(k in n for k in('hand','index','middle','ring','pinky','thumb','lowerarm'))); yr=X0[:,1]; rumpf=1-np.clip(arm/.05,0,1); wy_=355.-.066*X0[:,2]; hy_=241.+.08*(np.clip(np.abs(X0[:,0]),8,85)-45)
unter=1.8*rumpf*st(3,16,yr-hy_)*st(1,12,wy_-yr); zu=rumpf*st(4,16,yr-hy_)*st(-14,2,wy_-yr); voll=beckenmaske(X0,Ws)
# Muskelgruppen weich, damit Regler sanft übergehen
P12=np.load('w/mbereich3.npz')['P'].astype(np.float64); Pb=P12[:,:11]; E=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0); n=len(X0); Ad=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)).tocsr(); Wm=sp.diags(1/np.asarray(Ad.sum(1)).ravel())@Ad
Pw=Pb.clip(0,1)
for _ in range(45): Pw=.4*Pw+.6*(Wm@Pw)
Pw=np.clip(Pw*1.12,0,1); Q9=Pb[:,9:].clip(0,1)
for s_ in 'lr':
    a_,b_=J0[B['lowerarm_'+s_]],J0[B['hand_'+s_]]; t_=((X0-a_)@(b_-a_))/((b_-a_)@(b_-a_)); k_=Ws[:,[B[q+s_] for q in('lowerarm_','lowerarm2_','lowerarm3_','hand_')]].sum(1)>.3; Q9[k_,1]*=np.interp(t_[k_],[0,.16,.45,.78,.9],[.25,1,1,.18,0])      # zum Handgelenk hin auslaufend
Q9[:,0]*=np.interp(X0[:,1]-.36*np.abs(X0[:,0]),[494,514],[.35,1])
for _ in range(110): Q9=.4*Q9+.6*(Wm@Q9)
Pw[:,9:]=np.clip(Q9*[.80,.60],0,1); t=Pw.sum(1,keepdims=True); Pw=Pw/np.maximum(t,1)
u,inv=np.unique(np.stack([T2.ravel(),TU2.ravel()],1),axis=0,return_inverse=True); tri=inv.reshape(-1,3); UV=VT2[u[:,1]]; W=Ws[u[:,0]]; j=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,j,1); w/=w.sum(1,keepdims=True); wi=np.floor(w*255).astype(int); wi[:,0]+=255-wi.sum(1)
# Achsel und Kinnfalte: verdeckte Knicke glätten (Form und Stufen)
ao0=np.load('w/ao_2.npz')['b']; d=dict(d); y_,ax_=X0[:,1],np.abs(X0[:,0]); achsel=st(425,440,y_)*st(545,520,y_)*st(48,58,ax_)*st(118,104,ax_); fk={}
for s in '2'+ST: a_=np.load(f'w/ao_{s}.npz')['b']; fk[s]=achsel*st(.62,.38,a_)
hk=Ws[:,B['head']]; kinn=st(.02,.25,hk)*st(.985,.8,hk)*st(-20,10,X0[:,2]); wf=np.maximum(np.max([fk[s] for s in fk],0),.8*kinn); Xf=X0.copy()
for _ in range(14): Xf+=(wf*.6)[:,None]*(Wm@Xf-Xf)
gl_=1-np.clip(sum(Ws[:,B[k_]] for k_ in order if any(a in k_ for a in('hand','index','middle','ring','pinky','thumb','foot','ball','head'))),0,1)
def ruhig(X,t=.24):
    # einzelne Spitzen im Relief (Messrauschen) kappen, Muskelkanten bleiben
    for _ in range(6): N_=vnorm(X,T2); l=((Wm@X-X)*N_).sum(1); l2=l-(Wm@(Wm@l)); X=X+N_*(np.sign(l2)*np.maximum(np.abs(l2)-t,0)*.7*gl_)[:,None]
    return X
hgk=np.zeros(len(X0))                                                      # Handgelenk glätten (kleine Stufe am Übergang zur Hand)
for s_ in 'lr':
    a_,b_=J0[B['lowerarm_'+s_]],J0[B['hand_'+s_]]; t_=((X0-a_)@(b_-a_))/((b_-a_)@(b_-a_)); k_=Ws[:,[B[q+s_] for q in('lowerarm_','lowerarm2_','lowerarm3_','hand_')]].sum(1)>.5; hgk[k_]=np.maximum(hgk[k_],np.exp(-((t_[k_]-.99)/.085)**2))
def gelenk(X):
    for _ in range(26): X=X+(hgk*.6)[:,None]*(Wm@X-X)
    return X
Xf=gelenk(ruhig(Xf))
so_=np.sort(P12,1); feld=np.clip(.5+.5*(Pb-np.where(Pb>=so_[:,-1:]-1e-12,so_[:,-2:-1],so_[:,-1:])),0,1)
for s in ST:
    Xs=X0+d['D'+s]; w_=np.maximum(fk[s],np.maximum(fk['2'],.8*kinn))
    for _ in range(14): Xs=Xs+(w_*.6)[:,None]*(Wm@Xs-Xs)
    d['D'+s]=gelenk(ruhig(Xs))-Xf
D4s=d['D4'].copy()                                                       # mehr Fett: ruhige Form für jeden Körper, Einzelheiten nur, wo auch Muskelrelief da ist
for _ in range(90): D4s=.4*D4s+.6*(Wm@D4s)
d['Dd']=d['D4']-D4s; d['D4']=D4s
print('geglättet bis px',np.linalg.norm(Xf-X0,axis=1).max().round(2)); X0q=Xf
lo,hi=X0q.min(0),X0q.max(0); ds={s:float(np.abs(d['D'+s]).max()) for s in ST+'d'}; pad3=lambda b:b+b'\0'*(-len(b)%4)
# Dunkelheit, die nur im Stehen gilt (Achsel, Flanke, Halsgrube): wird in der Hocke wieder aufgehellt
ge=-(np.load('w/hr2.npz')['ges']@np.array([.114,.587,.299])); reg=np.maximum(st(375,400,y_)*st(545,520,y_)*st(34,46,ax_)*(1-Ws[:,[i for i,n_ in enumerate(order) if 'lowerarm' in n_ or 'hand' in n_]].sum(1).clip(0,1)),st(470,485,y_)*st(560,545,y_)*(hk<.8)); hb=np.clip(ge,0,1)*reg
for _ in range(4): hb=.5*hb+.5*(Wm@hb)
teile2=[np.round(d['D'+s]/ds[s]*32767).astype('<i2').tobytes() for s in ST+'d']
teile=[np.round((X0q-lo)/(hi-lo)*65535).astype('<u2').tobytes()]+[np.round(Pw*255).astype('u1').tobytes(),np.stack([np.round(unter/1.8*255),np.round(zu*255),np.round(voll*255),np.round(hb.clip(0,1)*255)],1).astype('u1').tobytes(),np.round(feld*255).astype('u1').tobytes(),u[:,0].astype('<u2').tobytes(),np.round(UV.clip(0,1)*65535).astype('<u2').tobytes(),j.astype('u1').tobytes(),wi.astype('u1').tobytes(),tri.astype('<u2').tobytes()]
body=b''.join(pad3(x) for x in teile)
fr=range(0,N1,2); Q=[];Op=[]
for i in fr: G,O=pose_s(zeit(i/SF)); Q.append(Ro.from_matrix(G).as_quat()); Op.append(O)
Q=np.array(Q); Op=np.array(Op)
for i in range(1,len(Q)): f=(Q[i]*Q[i-1]).sum(1)<0; Q[i][f]*=-1
# Stoff
H=dict(np.load('w/hose.npz')); Tg=H['T'].astype(int); n0=len(H['P']); e=np.unique(np.sort(np.concatenate([Tg[:,[0,1]],Tg[:,[1,2]],Tg[:,[2,0]]]),1),axis=0); A=sp.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n0,n0)).tocsr(); Wh=sp.diags(1/np.asarray(A.sum(1)).ravel())@A
def glatt(v,k,mi=.3):
    v=np.maximum(v,mi)
    for _ in range(k): v=.4*v+.6*(Wh@v)
    return v
Ek=np.concatenate([Tg[:,[0,1]],Tg[:,[1,2]],Tg[:,[2,0]]]); key=lambda e:np.minimum(e[:,0],e[:,1])*100000+np.maximum(e[:,0],e[:,1]); kk=key(Ek); uu,cc=np.unique(kk,return_counts=True); ra=Ek[np.isin(kk,uu[cc==1])]; ra=ra[H['hem'][ra].all(1)]; rv=np.unique(ra); neu={a:n0+i for i,a in enumerate(rv)}
def ablauf(s):
    Y=np.load(f'w/loop{s}.npz')['Y'][::2].astype(np.float64); return np.concatenate([Y,np.array([y[rv]-vnorm(y,Tg)[rv]*1.7 for y in Y])],1)
quelle=np.r_[np.arange(n0),rv]; T3=np.concatenate([Tg,[[b,a,neu[a]] for a,b in ra],[[b,neu[a],neu[b]] for a,b in ra]])
Y2=ablauf('2'); KO=[]
def pca(Y,K,K16,name):
    m=Y.mean(0); D=(Y-m).reshape(len(Y),-1); U,S_,Vt=np.linalg.svd(D,full_matrices=False); C_=U[:,:K]*S_[:K]; er=np.linalg.norm((C_@Vt[:K]-D).reshape(len(Y),-1,3),axis=2); print(name,'Stoff-Fehler px mittel/max',er.mean().round(3),er.max().round(2)); sk=np.abs(Vt[:K]).max(1); KO.append(C_*sk)
    return [m.astype('<f4').tobytes(),np.round(Vt[:K16]/sk[:K16,None]*32767).astype('<i2').tobytes(),np.round(Vt[K16:K]/sk[K16:K,None]*127).astype('i1').tobytes()]
K,K16,KS,KS16=28,6,14,3
P3=H['P'][quelle]; dd,ii=cKDTree(X0).query(H['P'],k=8); Wd=1/(dd+1); Wd/=Wd.sum(1,keepdims=True); zone=(Pb[ii]*Wd[...,None]).sum(1); zone=np.stack([(glatt(zone[:,k]+.3,6)-.3)[quelle] for k in(5,6,8,1)],1).clip(0,1); Ph=(Pw[ii]*Wd[...,None]).sum(1)[quelle]
_,hb_=cKDTree(X0).query(P3,k=3); hose=[P3.astype('<f4').tobytes(),zone.astype('<f4').tobytes(),np.round(Ph*255).astype('u1').tobytes(),hb_.astype('<u2').tobytes(),T3.astype('<u2').tobytes()]+pca(Y2,K,K16,'2')
hose2=[]
for s in ST: hose2+=pca(ablauf(s)-Y2,KS,KS16,s)
for s in '2'+ST: a=np.load(f'w/ao_{s}.npz'); (hose if s=='2' else hose2).append(np.round(np.stack([glatt(a['h0'],4)[quelle],glatt(a['h1'],10)[quelle]],1).clip(0,1)*255).astype('u1').tobytes())
hose=b''.join(pad3(x) for x in hose); hose2=b''.join(pad3(x) for x in hose2)
J=dict(becken=B['pelvis'],schenkel=[B['thigh_l'],B['thigh_r']],nu=n,nv=len(u),nt=len(tri),lo=lo.tolist(),hi=hi.tolist(),body=b6(body),nb=len(order),bind=np.round(J0,3).ravel().tolist(),eltern=[int(p) for p in par],arme=[int(a) for a in d['ARMS']],bilder=len(Q),tiefe=[round(float(zeit(i/SF)),4) for i in fr],fps=SF/2,quat=b6(np.round(Q*32767).astype('<i2').tobytes()),ort=b6(Op.astype('<f4').tobytes()),hn=len(P3),ht=len(T3),K=K,K16=K16,KS=KS,KS16=KS16,hose=b6(hose),koef=b6(KO[0].astype('<f4').tobytes()),
  mc=b6(np.concatenate([L['mc'][...,::-1],np.ones(L['mc'].shape[:3]+(1,),np.float32)],-1).astype('<f2').tobytes()),mcR=L['mc'].shape[1],gain=np.exp(L['hg'].mean(2)).round(4).tolist(),F=F_,beta=BETA,xc=XC,yc=YC,ppy=PPY)
json.dump(J,open(Z+'avatar.json','w'),separators=(',',':'))
json.dump(dict(ds=[ds[s] for s in ST+'d'],form=b6(b''.join(pad3(x) for x in teile2)),armr=[np.round(d['r'+s],5).ravel().tolist() for s in ST],hose=b6(hose2),koef=[b6(c.astype('<f4').tobytes()) for c in KO[1:]],mcs=b6(np.stack([np.load(f'w/Ln{s}.npz')['mc'][0][...,::-1] for s in ST]).astype('<f2').tobytes()),gains=[np.exp(glg(np.load(f'w/Ln{s}.npz')['hg'][0].mean(1))).round(4).tolist() for s in ST]),open(Z+'stufen.json','w'),separators=(',',':'))
kopfw=(Ws[:,B['head']]>.9).astype(float)     # Kopf: eine Haut für alle Stufen, am Hals weich übergehend
for _ in range(90): kopfw=np.maximum(.4*kopfw+.6*(Wm@kopfw),Ws[:,B['head']]>.9)
# Haut und Verdeckung je Stufe
R=1024; V=np.c_[VT2[:,0]*R,(1-VT2[:,1])*R,np.zeros(len(VT2))].astype(np.float32)[None]; I,Bc,_=rast(V,TU2,R,R); I,Bc=I[0],Bc[0]; ok=I>=0; ii=distance_transform_edt(~ok,return_distances=False,return_indices=True)
def nabel(tx,I4,B4,q_):
    Q=np.nan_to_num(interp(X0,T2,I4,B4)); Q[I4<0]=1e4; ok=(I4>=0).astype(np.float32); v=Q[...,2]>5; k=v&(np.abs(Q[...,0])<16)&(Q[...,1]>388)&(Q[...,1]<425); l=tx.mean(-1)-cv2.GaussianBlur(tx.mean(-1),(0,0),14); l=np.where(k,cv2.GaussianBlur(l,(0,0),2),9); i=np.unravel_index(l.argmin(),l.shape); y0,x0=Q[i][1],Q[i][0]; print('Nabel Stufe 4 bei',Q[i].round(1),l[i].round(2)); r=np.hypot(Q[...,0]-x0,Q[...,1]-y0); m=np.where(v,np.clip((13-r)/5,0,1),0).astype(np.float32); m0=cv2.dilate(m,np.ones((5,5))); g=lambda a:cv2.GaussianBlur(a*(1-m0)[...,None],(0,0),12)/np.maximum(cv2.GaussianBlur(1-m0,(0,0),12),1e-3)[...,None]; tx=tx*(1-m0[...,None])+g(tx)*m0[...,None]
    t2=np.load('w/hr2.npz')['tex']; r=np.hypot(Q[...,0],Q[...,1]-383); m=np.where(v,np.clip((11-r)/4,0,1),0).astype(np.float32)[...,None]; return tx+m*(t2-cv2.GaussianBlur(t2,(0,0),16))
for s in '2'+ST:
    tx=np.load(f'w/hr{s}.npz')['tex']; q_=tx.shape[0]; V4=np.c_[VT2[:,0]*q_,(1-VT2[:,1])*q_,np.zeros(len(VT2))].astype(np.float32)[None]; I4,B4,_=rast(V4,TU2,q_,q_); m4=np.nan_to_num(interp(np.maximum(fk[s],fk['2'])[:,None],T2,I4[0],B4[0])[...,0]).astype(np.float32); m4[I4[0]<0]=0; m4=cv2.GaussianBlur(cv2.dilate(m4,np.ones((9,9))),(0,0),5)[...,None]; gl=cv2.GaussianBlur(tx,(0,0),22); tx=tx*(1-m4)+gl*m4; km_=np.nan_to_num(interp(kopfw[:,None],T2,I4[0],B4[0])[...,0]).astype(np.float32); km_[I4[0]<0]=0; km_=cv2.dilate(km_,np.ones((7,7)))[...,None]; tx=nabel(tx,I4[0],B4[0],q_) if s=='4' else tx; tx2=tx if s=='2' else tx2; tx=tx*(1-km_)+tx2*km_; i4=distance_transform_edt(I4[0]<0,return_distances=False,return_indices=True); tx=tx[i4[0],i4[1]]; tx2=tx if s=='2' else tx2; cv2.imwrite(Z+f'haut{s}.webp',(np.exp(tx)*.5*255).clip(0,255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,93])
    a=np.load(f'w/ao_{s}.npz'); am=[np.nan_to_num(interp(a[k][:,None],T2,I,Bc)[...,0])[ii[0],ii[1]] for k in('b','a1','a0')]; cv2.imwrite(Z+f'licht{s}.webp',(np.dstack(am)*255).clip(0,255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,90])
print({f:os.path.getsize(Z+f) for f in sorted(os.listdir(Z)) if os.path.isfile(Z+f)})
