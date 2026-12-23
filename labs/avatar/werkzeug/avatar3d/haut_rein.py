"""Hautbilder säubern: eingebrannte Schatten (Achsel, Flanke), petrolfarbene Streifen und dunkle Flecken an Armen und Beinen durch die Hautfarbe der Umgebung ersetzen. w/haut_vor -> seite4/haut*.webp"""
import sys; sys.argv=['x','w/ph12.npz','w/fl12.npy']
from squat import *; from tex import texgeo; import cv2, scipy.sparse.linalg as sl; from scipy.ndimage import map_coordinates
E=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0); n=len(X0); Ad=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)).tocsr(); Wm=sp.diags(1/np.asarray(Ad.sum(1)).ravel())@Ad
st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); x,y,z=X0.T
def gl(v,k):
    for _ in range(k): v=v+.6*(Wm@v-v)
    return v
w=lambda *k:np.clip(sum(Ws[:,i] for i,q in enumerate(order) if any(a in q for a in k)),0,1); arm=gl(w('upperarm','lowerarm'),6); hand=w('hand','index','middle','ring','pinky','thumb'); bein=st(250,225,y)*(1-w('foot','ball')); fuss=w('foot','ball'); kopf=w('head')
rein=np.load('w/rein.npz')['m']; kern=np.maximum(rein,0); 
I,Bc=texgeo(X0); ok=I>=0; tv=T2[I.clip(0)]; bb=np.concatenate([1-Bc.sum(-1,keepdims=True),Bc],-1); auf=lambda v:np.where(ok[...,None],(v[tv]*bb[...,None]).sum(2),0).astype(np.float32); TS=I.shape[0]; print('Textur',TS)
# je Netzpunkt eine Stelle in der Textur
VT_=np.zeros((n,2)); VT_[T2.ravel()]=VT2[TU2.ravel()]
def fuellen_(D,m,fest_=.03):
    """in der Maske weich aus der Umgebung ergänzen"""
    o=m<=fest_; i=~o; A=(sp.identity(n)-Wm).tocsr(); L=A[i][:,i].tocsc(); r=-(A[i][:,o]@D[o]); X=D.copy(); lu=sl.splu(L+1e-6*sp.identity(i.sum(),format='csc')); X[i]=np.c_[tuple(lu.solve(r[:,c]) for c in range(3))]; return X
for s in '012345':
    t=cv2.imread(f'w/haut_vor/haut{s}.webp').astype(np.float32)/255.; H=t.shape[0]; lg=np.log(np.maximum(t,.02)); weich=cv2.GaussianBlur(lg,(0,0),3.); uvp=np.c_[VT_[:,0]*H-.5,(1-VT_[:,1])*H-.5].astype(np.float32); V=np.stack([map_coordinates(weich[...,c],[uvp[:,1],uvp[:,0]],order=1,mode='nearest') for c in range(3)],1).astype(float)          # b,g,r
    V=gl(V,2); med=np.median(V[(y>380)&(np.abs(x)<50)&(z>0)],0)
    # Petrol: Rot gegen Grün/Blau zu schwach
    rot=V[:,2]-.5*(V[:,0]+V[:,1]); r0=np.median(rot[(kopf<.5)&(y>60)]); zu=st(.015,.07,r0-rot)*(kopf<.5); zu=gl(zu,3); lum=V@np.array([.114,.587,.299]); D=V.copy(); soll=(lum-med@np.array([.114,.587,.299]))[:,None]+med; petrol=np.clip(zu*1.2,0,1)[:,None]; D=D*(1-petrol)+soll*petrol; hellp=petrol[:,0]
    # eingebrannte Schatten: Achsel und Flanke ganz, dazu alles Petrol an Armen
    m=np.clip(np.maximum(rein,hellp*np.clip(arm*1.2,0,1)*.9),0,1); m=gl(m,3); Fu=fuellen_(D,m); g=st(.03,.5,m)[:,None]; D2=D*(1-g)+gl(Fu,4)*g
    # Flecken an Beinen und Armen dämpfen: mittlere Größen gegen die weite Umgebung
    gebiet=np.maximum(bein,arm*(1-st(.2,.8,hand))); fern=D2.copy(); M=np.clip(gebiet+.02,0,1)[:,None]; a_=fern*M; b_=M.copy()
    for _ in range(420): a_=a_+.6*(Wm@a_-a_); b_=b_+.6*(Wm@b_-b_)
    fern=a_/np.maximum(b_,1e-4); band=gl(D2,3)-fern; D3=D2-(gebiet*{'0':.95,'1':.95,'4':.95,'2':.9}.get(s,.82))[:,None]*band
    d=auf(D3-V); d=cv2.resize(d,(H,H),interpolation=cv2.INTER_LINEAR) if TS!=H else d
    okh=cv2.resize(ok.astype(np.uint8),(H,H),interpolation=cv2.INTER_NEAREST)>0; fe=cv2.resize(auf(g),(H,H))[...,None] if TS!=H else auf(g)
    glatt_=auf(D3); fk=auf(np.maximum(g[:,0]*.97,gebiet*(.85 if s in '014' else .7))[:,None]); aus=(lg+d)*(1-fk)+glatt_*fk; aus=np.where(okh[...,None],aus,0)
    from scipy.ndimage import distance_transform_edt; q=distance_transform_edt(~okh,return_distances=False,return_indices=True); aus=aus[q[0],q[1]]
    im=(np.exp(aus)*255).clip(0,255).astype(np.uint8); cv2.imwrite(f'seite4/haut{s}.webp',im,[cv2.IMWRITE_WEBP_QUALITY,93]); print(s,'r0 %.3f'%r0,'Petrol',(hellp>.3).mean().round(3),flush=True)
cv2.imwrite('/tmp/b.png',np.hstack([cv2.resize(cv2.imread(p),(900,900),interpolation=cv2.INTER_AREA) for p in('w/haut_vor/haut2.webp','seite4/haut2.webp')]))
