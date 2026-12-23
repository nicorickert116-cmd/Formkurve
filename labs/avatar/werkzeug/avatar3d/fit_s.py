"""Körperstufe anpassen: vom fertigen Modell der Stufe 2 aus (gleiche Punkte, gleiches Skelett).
Unbekannt: Pose (klein), Körperbau-Richtungen, glatte freie Verformung, Winkel/Versatz je Bild.
Daten: Umrisse aller Winkel + Merkmale (Brustkante, Bauchmuskeln, Knie, Hosennähte) über den Bildfluss vom gezeichneten Modell zum Gemini-Bild."""
import sys,os,time,argparse
ap=argparse.ArgumentParser(); ap.add_argument('--n',type=int,default=420); ap.add_argument('--bend',type=float,default=2.); ap.add_argument('--lam',type=float,default=60.); ap.add_argument('--fl',type=float,default=.35); ap.add_argument('--ini',default=''); ap.add_argument('--tex',default='w/tex13.npz'); ap.add_argument('--out',default=''); A=ap.parse_args()
from stufe import *; OUT=A.out or f'w/f{STUFE}.npz'
sys.argv=['x','w/ph12.npz','w/fl12.npy']
from tex import *; import squat as sq, cam, scipy.sparse.linalg as spl
from scipy.spatial import cKDTree
q2_=dict(np.load('w/ph12.npz')); X0=q2_['X'].astype(np.float64); nv=len(X0); Ws=sq.Ws; J0=sq.J0; order=sq.order; par=sq.par; nb=len(order); B=sq.B
src=open('fit1.py').read(); M=cam.masks(); H,W=720,432; exec("def contour(m):"+src.split("def contour(m):")[1].split("# Spuren")[0])
# Körperbau-Richtungen in die Haltung der Stufe 2 bringen
f=np.load('w/fit2h.npz'); fp={k:t64(f[k]) for k in('rot','ls','w','trans','logs')}
import body as bd
_o=bd.order; _m=[bd.bi[b[:-2]+('_r' if b.endswith('_l') else '_l')] if b[-2:] in('_l','_r') else i for i,b in enumerate(_o)]; ls0=(fp['ls']+fp['ls'][_m])/2
def bp(w): return bd.pose(tP0+torch.tensordot(w,tDD,1),tJ0+torch.tensordot(fp['w'],tDJ,1),fp['rot'],ls0,fp['trans'],torch.exp(fp['logs']))[0].numpy()
b0=bp(fp['w']); DS=np.stack([S2@(bp(fp['w']+t64(np.eye(len(DN))[i]*.5))-b0)*2 for i in range(len(DN))]); hdw=S2@Wn[:,bi['head']]; DS*=(1-np.clip(hdw,0,1))[None,:,None]; print('Richtungen px',dict(zip(DN,np.abs(DS).max((1,2)).round(1))))
E=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0); Ad=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(nv,nv)).tocsr(); dg=np.asarray(Ad.sum(1)).ravel(); Lp=(sp.diags(dg)-Ad).tocsr(); LN=(sp.diags(1/dg)@Lp).tocoo(); LNt=torch.sparse_coo_tensor(np.array(LN.coords),LN.data,LN.shape).coalesce().double()
ch=spl.splu((sp.eye(nv)+A.lam*Lp).tocsc())
class Solve(torch.autograd.Function):
    @staticmethod
    def forward(c,u): return t64(ch.solve(u.detach().numpy()))
    @staticmethod
    def backward(c,g): return t64(ch.solve(g.numpy()))
Pr=S2@P0; _,mir2=cKDTree(Pr).query(Pr*[-1,1,1]); mt2=torch.tensor(mir2); flip=t64([-1,1,1]); flipr=t64([1,-1,-1])
mir=[B[b[:-2]+('_r' if b.endswith('_l') else '_l')] if b[-2:] in('_l','_r') else i for i,b in enumerate(order)]
frei=torch.zeros(nb,dtype=torch.float64)
for i,b in enumerate(order):
    if any(k in b for k in('spine','neck','head','clavicle','upperarm_','lowerarm_','hand','thigh','calf','foot')): frei[i]=1
hf=np.clip(sum(Ws[:,i] for i,b in enumerate(order) if any(k in b for k in('hand','index','middle','ring','pinky','thumb','foot','ball'))),0,1); steif=t64(1+20*hf+6*hdw)[:,None]
tX0=t64(X0); tJ=t64(J0); tWs=t64(Ws); tDS=t64(DS)
def lbs(X,rot,tr):
    R=rodr(rot*frei[:,None]); G=[None]*nb; O=[None]*nb
    for i,p in enumerate(par):
        if p<0: G[i]=R[i]; O[i]=tJ[i]+tr
        else: G[i]=G[p]@R[i]; O[i]=O[p]+G[p]@(tJ[i]-tJ[p])
    G=torch.stack(G); O=torch.stack(O); t=O-(G@tJ[...,None])[...,0]; Mv=(tWs@G.reshape(nb,9)).reshape(-1,3,3); m=tWs@t; return (Mv@X[...,None])[...,0]+m,Mv,m
p=dict(rot=torch.zeros(nb,3,dtype=torch.float64),w=torch.zeros(len(DN),dtype=torch.float64),u=torch.zeros(nv,3,dtype=torch.float64),tr=torch.zeros(3,dtype=torch.float64),th=t64(q2_['th'].astype(float)),dxy=t64(q2_['dxy'].astype(float)))
if A.ini: g_=np.load(A.ini); p={k:t64(g_[k]) for k in p}
for v in p.values(): v.requires_grad_(True)
th0=t64(q2_['th'].astype(float)); d2_0=None
opt=torch.optim.Adam([{'params':[p['rot']],'lr':.006},{'params':[p['w']],'lr':.03},{'params':[p['u']],'lr':1.},{'params':[p['tr']],'lr':.15},{'params':[p['th']],'lr':.003},{'params':[p['dxy']],'lr':.06}],betas=(.9,.98))
rho=lambda r,s: s*s*(torch.sqrt(1+(r/s)**2)-1); gm=lambda r,s:s*s*r**2/(r**2+s**2)
def shape():
    d=torch.tensordot(p['w'],tDS,1)+Solve.apply(p['u']); Xr=tX0+d; Y,Mv,m=lbs(Xr,p['rot'],p['tr']); return Y,Xr,d,Mv,m
def pm(th,dxy):
    """Projektionsmatrizen, ableitbar"""
    al=math.atan((YC-PPY)/F_); phi=BETA-al; hc=F_*math.tan(BETA); sp_,cp=math.sin(phi),math.cos(phi); c,s=torch.cos(th),torch.sin(th); z=torch.zeros_like(c); o=torch.ones_like(c)
    xr=torch.stack([c,z,s,z],-1); vz=torch.stack([-s,z,c,-F_*o],-1); vy=torch.stack([z,o,z,-hc*o],-1); dep=-vy*sp_-vz*cp; up=vy*cp-vz*sp_
    return torch.stack([F_*xr+(XC+dxy[:,:1])*dep,-F_*up+(PPY+dxy[:,1:])*dep,dep],1)
GTc=[]
for k in range(96): c,n=contour(M[k]); GTc.append((c+.5+n*.5,n))
L_=np.load('w/L12f.npz'); mc=L_['mc']; t_=np.load(A.tex); TX,MT=t_['tex'],t_['mt']; BDm=np.load(A_+f'BD{SX}.npy',mmap_mode='r')
def prep(i,mm):
    g=cv2.cvtColor(i,cv2.COLOR_BGR2GRAY).astype(np.float32); g=np.where(mm,g,40); lo=cv2.GaussianBlur(g,(0,0),12); sd=np.sqrt(cv2.GaussianBlur((g-lo)**2,(0,0),12))+4; return np.clip(128+(g-lo)/sd*45,0,255).astype(np.uint8)
def fluss(Y,th,dxy,ks,s):
    """Zielpunkt je sichtbarem Punkt und Winkel"""
    q=dict(X=Y.astype(np.float32),th=th,dxy=dxy,hg=L_['hg'],mat=None); N=vnorm(Y,T2); out={}; md=[]
    for k in ks:
        c,m=trender(q,mc,TX,MT,k); im=np.array(IMG[k]); b=np.array(BDm[k])>.5; a0,a1=prep(c,m),prep(im,b)
        d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setVariationalRefinementAlpha(50.); d.setVariationalRefinementIterations(10); d.setFinestScale(1); d.setPatchSize(12); f=d.calc(a0,a1,None); g=d.calc(a1,a0,None)
        xs,ys=np.meshgrid(np.arange(432,dtype=np.float32),np.arange(720,dtype=np.float32)); gb=cv2.remap(g,xs+f[...,0],ys+f[...,1],cv2.INTER_LINEAR); ok=(np.linalg.norm(f+gb,axis=-1)<1.5+.1*np.linalg.norm(f,axis=-1))&m
        V=proj_np(Y,th[k:k+1],dxy[k:k+1]); _,_,Z=rast(V,T2,bary=False); Z=np.where(Z[0]>1e20,1e5,Z[0]); x,y,z=V[0].T; ix=np.clip(x.astype(int),1,430); iy=np.clip(y.astype(int),1,718); n=N@camR(th[k]).T; nz=(n*VD[iy,ix]).sum(1); vis=np.nonzero((nz>.45)&(z<Z[iy,ix]+3)&ok[iy,ix])[0]
        fv=np.stack([cv2.remap(f[...,c].astype(np.float32),np.resize(x[vis]-.5,(1+len(vis)//1024)*1024).reshape(-1,1024).astype(np.float32),np.resize(y[vis]-.5,(1+len(vis)//1024)*1024).reshape(-1,1024).astype(np.float32),cv2.INTER_LINEAR).ravel()[:len(vis)] for c in(0,1)],1)
        out[k]=(vis,(V[0,vis,:2]+fv).astype(np.float64),np.clip((nz[vis]-.4)/.4,0,1)); md.append(np.median(np.linalg.norm(fv,axis=1)))
    print('   Merkmalsversatz Median px',np.median(md).round(2),flush=True); return out
rng=np.random.default_rng(3); t0=time.time(); ziele={}; NF=[int(A.n*x) for x in(.3,.45,.6,.75,.88)]
for it in range(A.n):
    if it in (int(A.n*.6),int(A.n*.85)):
        for g in opt.param_groups: g['lr']*=.4
    opt.zero_grad(); Y,Xr,d,Mv,_=shape()
    if it in NF:
        with torch.no_grad(): ziele=fluss(Y.numpy(),p['th'].numpy(),p['dxy'].numpy(),range(it%2,96,2),0)
    ks=rng.permutation(96)[:7]; ks=np.r_[ks,rng.choice([0,24,48,72])] ; ks=np.unique(ks); PM=pm(p['th'],p['dxy']); La=0.; Lf=0.; e1=[]; ef=[]
    for k in ks:
        h=Y@PM[k][:,:3].T+PM[k][:,3]; uv=h[:,:2]/h[:,2:]; V=np.c_[uv.detach().numpy(),h[:,2].detach().numpy()][None]; I,Bc,Z=rast(V,T2); c,n=contour((I[0]>=0).astype(np.uint8)); g,gn=GTc[k]; idx=I[0][c[:,1],c[:,0]]; bc=Bc[0][c[:,1],c[:,0]]; ok=idx>=0; c,n,idx,bc=c[ok],n[ok],idx[ok],bc[ok]
        tr=torch.tensor(T2[idx].astype(np.int64)); b=t64(np.c_[1-bc.sum(1),bc]); qq=(uv[tr]*b[...,None]).sum(1)+t64(n*.5); fm=np.c_[c+.5+n*.5,15*n]; fg=np.c_[g,15*gn]; far=40 if it<100 else 20
        dd,ig=cKDTree(fg).query(fm); s=dd<far; dd2,im=cKDTree(fm).query(fg); s2=dd2<far; s2&=g[:,1]<690
        r1=((qq-t64(g[ig]))*t64(gn[ig])).sum(1)[torch.tensor(s)]; r2=((qq[torch.tensor(im)]-t64(g))*t64(gn)).sum(1)[torch.tensor(s2)]; La=La+rho(r1,2.).mean()+rho(r2,2.).mean(); e1.append(r2.detach().abs().mean().item())
        kk=k if k in ziele else (k+1)%96
        if ziele and kk in ziele:
            vi,zi,gw=ziele[kk]; s=rng.integers(0,len(vi),4000); h=Y[torch.tensor(vi[s])]@PM[kk][:,:3].T+PM[kk][:,3]; r=(h[:,:2]/h[:,2:]-t64(zi[s])).norm(dim=1); Lf=Lf+(gm(r,5.)*t64(gw[s])).mean(); ef.append(r.detach().median().item())
    La=La/len(ks); Lf=Lf/len(ks); us=d-torch.tensordot(p['w'],tDS,1); bend=((torch.sparse.mm(LNt,us)**2)*steif).sum(1).mean(); sy=((d-d[mt2]*flip)**2).sum(1).mean(); dt=torch.cat([p['th'][1:]-p['th'][:-1],p['th'][:1]+2*math.pi-p['th'][-1:]]); d2=dt-torch.roll(dt,1)
    if d2_0 is None: d2_0=d2.detach().clone()
    reg=A.bend*bend*100+3e-3*(us**2*steif).sum(1).mean()+.05*sy+.02*(p['w']**2).sum()+60*(p['rot']**2).sum(1).mean()*3+300*((p['rot']-p['rot'][mir]*flipr)**2).mean()+400*((d2-d2_0)**2).mean()*4+500*p['th'][0]**2+.02*(p['dxy']**2).mean()+.05*(p['tr']**2).sum()
    (La+A.fl*Lf+reg).backward(); opt.step()
    if it%40==0 or it==A.n-1: print(it,f'Umriss {np.mean(e1):.2f} Merkmale {np.mean(ef) if ef else 0:.2f} |frei| {us.norm(dim=1).mean().item():.2f}/{us.norm(dim=1).max().item():.1f} bend {bend.item():.4f} {time.time()-t0:.0f}s',flush=True)
with torch.no_grad(): Y,Xr,d,Mv,m=shape()
np.savez(OUT,X=Y.numpy(),Xb=Y.numpy(),Xr=Xr.numpy(),Mv=Mv.numpy(),mv=m.numpy(),**{k:v.detach().numpy() for k,v in p.items()})
print('w',dict(zip(DN,p['w'].detach().numpy().round(2)))); r=np.rad2deg(p['rot'].detach().numpy()); print('Drehung',{order[i]:r[i].round(1).tolist() for i in range(nb) if np.abs(r[i]).max()>1}); print('th-Abw',np.rad2deg((p['th']-th0).detach().numpy()).round(1)[::6],'tr',p['tr'].detach().numpy().round(1))
