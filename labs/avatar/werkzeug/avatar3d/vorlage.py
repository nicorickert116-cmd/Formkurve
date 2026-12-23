"""Schritt 1: MHR-Körper an den Avatar in Ruhelage anpassen, je Körperstufe -> w/vorlage.npz (Formwerte, Haltung, Bindung je Punkt)"""
from mhr_ import *; sys.argv=['x','w/ph12.npz','w/fl12.npy']
import json,base64; from squat import *; from scipy.spatial import cKDTree
CM=3.56; av=json.load(open('seite4/avatar.json')); nu=av['nu']; lo,hi=np.array(av['lo']),np.array(av['hi']); XP=lo+np.frombuffer(base64.b64decode(av['body']),'<u2',nu*3).reshape(-1,3)/65535*(hi-lo)
PAAR={'thigh_l':'l_upleg','calf_l':'l_lowleg','foot_l':'l_talocrural','ball_l':'l_ball','upperarm_l':'l_uparm','lowerarm_l':'l_lowarm','hand_l':'l_wrist','index_01_l':'l_index1','middle_01_l':'l_middle1','pinky_01_l':'l_pinky1','index_02_l':'l_index2','pinky_02_l':'l_pinky2','thumb_02_l':'l_thumb2','neck_01':'c_neck','head':'c_head'}
PAAR|={k[:-1]+'r':'r'+v[1:] for k,v in PAAR.items() if k.endswith('_l')}
IA=torch.tensor([B[k] for k in PAAR]); IM=torch.tensor([GEL.index(v) for v in PAAR.values()])
HALT=[i for i,n in enumerate(NAMEN) if not n.startswith(('scale','blend')) and 'flexible' not in n]; SKAL=[i for i,n in enumerate(NAMEN) if n.startswith('scale') and not any(k in n for k in('eye','index','middle','ring','pinky','thumb','null'))]; FREI=sorted(HALT+SKAL)
def grenze(p):
    e=0.
    for i in FREI:
        if i in GRENZ: a,b=GRENZ[i]; e=e+(torch.relu(a-p[:,i])**2+torch.relu(p[:,i]-b)**2).sum()
    return e
tnorm=lambda V,F:(lambda n:n/n.norm(dim=-1,keepdim=True).clamp_min(1e-9))(torch.zeros_like(V).index_add(0,F.reshape(-1),torch.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]],dim=-1).repeat_interleave(3,0)))
FT=torch.tensor(FM.astype(np.int64)); KOPF=Ws[:,B['head']]>.5; FINGER=Ws[:,[i for i,n in enumerate(order) if any(k in n for k in('index','middle','ring','pinky','thumb'))]].sum(1)>.5
def ruhefit(X,p0=None,f0=None,n1=220,n2=420):
    N=vnorm(X,T2); Xt=torch.tensor(X,dtype=torch.float32); Nt=torch.tensor(N,dtype=torch.float32); Jt=torch.tensor(J0,dtype=torch.float32); p=torch.zeros(1,204) if p0 is None else p0.clone(); f=torch.zeros(1,45) if f0 is None else f0.clone(); fre=torch.zeros(204); fre[FREI]=1; p.requires_grad_(); f.requires_grad_(); verschieb=torch.zeros(3)
    if p0 is None:
        with torch.no_grad(): v,sk=punkte(f,p,False); p[0,:3]=0
    gew=torch.ones(len(X)); gew[torch.tensor(KOPF)]=.05; gew[torch.tensor(FINGER)]=.25; opt=torch.optim.Adam([{'params':[p],'lr':.02},{'params':[f],'lr':.05}]); a_v=None; wahl=torch.tensor(np.arange(0,len(X),3)); 
    def vor(): 
        v,sk=punkte(f,p*fre,False); return v[0]*CM,sk[0,:,:3]*CM
    s0=0 if p0 is None else n1
    for it in range(s0,n1+n2):
        opt.zero_grad(); v,j=vor(); ej=((j[IM]-Jt[IA])**2).sum(1).mean()
        if it<n1: e=ej+1e-1*(f**2).sum()+2.*(p*fre)[0,SKAL].pow(2).sum()
        else:
            nm=tnorm(v,FT)
            if it%6==0 or a_v is None:
                with torch.no_grad(): vn=np.c_[v.numpy(),nm.numpy()*14]; a_v=torch.tensor(cKDTree(vn).query(np.c_[X[::3],N[::3]*14],workers=2)[1]); b_v=torch.tensor(cKDTree(np.c_[X,N*14]).query(vn,workers=2)[1])
            d1=((v[a_v]-Xt[wahl])*Nt[wahl]).sum(1); d1t=(v[a_v]-Xt[wahl]).norm(dim=1); d2=((v-Xt[b_v])*nm).sum(1); g1=gew[wahl]; g2=gew[b_v]; hu=lambda d,c:(c*c*((1+(d/c)**2).sqrt()-1))
            e=(hu(d1,8.)*g1).mean()*2+(hu(d2,8.)*g2).mean()+.03*(d1t**2*g1).mean()+.12*ej+4e-2*(f**2).sum()+1.*(p*fre)[0,SKAL].pow(2).sum()
        e=e+300*grenze(p); e.backward(); opt.step()
        if it in(n1,n1+n2//2): [g.__setitem__('lr',g['lr']*.4) for g in opt.param_groups]
    with torch.no_grad(): v,j=vor(); nm=tnorm(v,FT); d,_=cKDTree(v.numpy()).query(X); k=~KOPF&~FINGER; print('  Abstand Mittel %.2f 95%% %.2f px, Gelenke %.1f'%(d[k].mean(),np.percentile(d[k],95),(j[IM]-Jt[IA]).norm(dim=1).mean()),flush=True)
    return (p*fre).detach(),f.detach(),v.numpy()
if __name__=='__main__':
    import cv2,time; t=time.time(); p,f,v=ruhefit(XP); print('s',time.time()-t); np.savez('/tmp/ruhe2.npz',p=p.numpy(),f=f.numpy(),v=v)
    def bild(V,F,th,S=1.,box=(60,40,384,680)):
        P=proj_np(V.astype(float),np.array([np.radians(th)]),np.zeros((1,2))).copy(); P[...,0]=(P[...,0]-box[0])*S; P[...,1]=(P[...,1]-box[1])*S; I,Bc,Z=rast(P,F,int((box[3]-box[1])*S),int((box[2]-box[0])*S)); n=interp(vnorm(V,F),F,I[0],Bc[0])@camR(np.radians(th)).T; n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9; return (np.nan_to_num(np.clip(n@np.array([-.35,.55,.76]),0,1)*.8+.14)*235*(I[0]>=0)).clip(0,255).astype(np.uint8)
    cv2.imwrite('/tmp/b.png',np.hstack([bild(*q,t) for t in(0,90,180) for q in((XP,T2),(v,FM))]))
