"""Kamera + Drehwinkel + 3D-Punkte aus den CoTracker-Spuren (Drehscheibe, feste Lochkamera). 1 Einheit = 1 Pixel an der Drehachse."""
import numpy as np, glob, torch, os
A='/home/claude/Formkurve/labs/avatar/werkzeug/arbeit/'
torch.manual_seed(0)
obs=[]; pid=0; grp=[]
for f in sorted(glob.glob(A+'punkte/spur_*.npz')):
    g=int(os.path.basename(f).split('_')[1]); d=np.load(f)
    n=len(d['pts']); K=int(d['f_seq'][0])
    sub=np.arange(0,n)
    if g in (2,3,4): pass
    ids=pid+np.arange(n); pid+=n; grp+= [g]*n
    for s in 'fb':
        key=f'{s}_tr' if f'{s}_tr' in d else f'{s}_raw'
        T=d[key]; V=d[f'{s}_vis']*d[f'{s}_conf']; q=d[f'{s}_seq']
        st=1 if s=='b' else 0
        for j in range(st,len(q)):
            if j>26: break           # nur bis ~100° (danach verdeckt)
            m=V[j]>0.6
            obs.append(np.c_[ids[m],np.full(m.sum(),q[j]),T[j][m]])
O=np.concatenate(obs); grp=np.array(grp)
print('Punkte',pid,'Beob',len(O))
pi=torch.tensor(O[:,0].astype(np.int64)); ki=torch.tensor(O[:,1].astype(np.int64)); xy=torch.tensor(O[:,2:4],dtype=torch.float64)
rig=torch.tensor(~np.isin(grp,[2,3,4]))[pi]   # Arme/Schultern gehen nicht in die Kamera ein
sgn=[1,-1]
def proj(P,th,dxy,logF,beta,xc,yc,ppy=360.):
    F=torch.exp(logF); D=F
    # Kamera blickt um phi nach unten; Achsenfuß (0,0,0) fällt auf yc
    al=torch.arctan((yc-ppy)/F); phi=beta-al; hc=D*torch.tan(beta)
    c,s=torch.cos(th),torch.sin(th)
    X,Y,Z=P[:,0],P[:,1],P[:,2]
    Xr=X*c+Z*s; Zr=-X*s+Z*c
    vy=Y-hc; vz=Zr-D
    sp,cp=torch.sin(phi),torch.cos(phi)
    dep=-vy*sp-vz*cp
    return torch.stack([xc+F*Xr/dep+dxy[:,0], ppy-F*(vy*cp-vz*sp)/dep+dxy[:,1]],-1),dep
best=None
for sg in (1,-1):
    th=torch.tensor(sg*np.deg2rad(np.arange(96)*3.75),dtype=torch.float64)
    dxy=torch.zeros(96,2,dtype=torch.float64)
    logF=torch.tensor(np.log(2000.),dtype=torch.float64); beta=torch.tensor(np.deg2rad(9.),dtype=torch.float64)
    xc=torch.tensor(222.,dtype=torch.float64); yc=torch.tensor(662.7,dtype=torch.float64)
    P=torch.zeros(pid,3,dtype=torch.float64)
    # Startwerte: ersten Blick auf Kugel vor der Achse
    first=np.unique(O[:,0],return_index=True)[1]
    P0=np.zeros((pid,3)); ids=O[first,0].astype(int); k0=O[first,1].astype(int)
    xr=O[first,2]-222; y=662.7-O[first,3]; z=np.full(len(ids),40.); a=sg*np.deg2rad(k0*3.75)
    P0[ids,0]=xr*np.cos(a)-z*np.sin(a); P0[ids,2]=xr*np.sin(a)+z*np.cos(a); P0[ids,1]=y
    P=torch.tensor(P0)
    prm=dict(P=P,th=th,dxy=dxy,logF=logF,beta=beta,xc=xc,yc=yc)
    for v in prm.values(): v.requires_grad_(True)
    opt=torch.optim.Adam([{'params':[P],'lr':2.0},{'params':[th],'lr':1e-3},{'params':[dxy],'lr':.02},{'params':[logF],'lr':3e-3},{'params':[beta],'lr':1e-3},{'params':[xc,yc],'lr':.05}])
    for it in range(1500 if best is None else 1500):
        if it in (700,1100): 
            for q in opt.param_groups: q['lr']*=.3
        opt.zero_grad()
        cam=it>150
        q,_=proj(P[pi],th[ki] if cam else th[ki].detach(),dxy[ki] if cam else dxy[ki].detach(),logF if cam else logF.detach(),beta if cam else beta.detach(),xc if cam else xc.detach(),yc if cam else yc.detach())
        r=(q-xy).norm(dim=1)
        rho=torch.sqrt(1+(r/1.5)**2)-1
        loss=(rho*(rig.double()+0.05*(~rig).double())).mean()+1e-2*(dxy**2).mean()+1e2*(th[0]**2)+ 2.*((th[1:]-th[:-1]-sg*np.deg2rad(3.75))**2).mean()*100
        loss.backward(); opt.step()
        if it%250==0 or it==1499: print(sg,it,round(loss.item(),4),'med',round(r[rig].median().item(),3),'arme',round(r[~rig].median().item(),3),'F',round(float(torch.exp(logF)),1),'beta',round(float(torch.rad2deg(beta)),2),'xc',round(xc.item(),2),'yc',round(yc.item(),2),flush=True)
        if it==400 and best is not None and loss.item()>best[0]*3: break
    if best is None or loss.item()<best[0]: best=(loss.item(),{k:v.detach().numpy().copy() for k,v in prm.items()},r.detach().numpy())
b=best[1]; np.savez('w/cam.npz',**b,grp=grp,obs=O,res=best[2])
print('th-Abw',np.round(np.rad2deg(b['th'])-np.sign(b['th'][10])*np.arange(96)*3.75,2)); print('dxy',np.abs(b['dxy']).max(0))
for g in range(9):
    m=grp[O[:,0].astype(int)]==g; print(g,np.round(np.percentile(best[2][m],[50,90]),2))
