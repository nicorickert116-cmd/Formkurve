"""Textur fertigstellen: Grundton je Punkt symmetrisch/geglättet, Farbstich begrenzt, Lücken gefüllt, saubere Hosenkante"""
from tex import *; import sys; ARMF=.1 if STUFE in '35' else .45
from scipy.spatial import cKDTree
q=dict(np.load(sys.argv[1])); d=np.load(sys.argv[2]); out=sys.argv[3]
lo,hi,sk,seen,ok=d['lo'],d['hi'],d['sk'],d['seen']>.5,d['ok']; conf=np.clip(cv2.distanceTransform((seen|~ok).astype(np.uint8),cv2.DIST_L2,5)/14.,0,1)*np.clip(d['tw']/.12,0,1); I,Bc=texgeo(q['X']); tt=T2[I[ok]]; b=np.c_[1-Bc[ok].sum(1),Bc[ok]]; nv=len(q['X'])
def nblur(v,m,s): w=cv2.GaussianBlur(m.astype(np.float32),(0,0),s); r=cv2.GaussianBlur(v*(m[...,None] if v.ndim==3 else m),(0,0),s); return r/np.maximum(w[...,None] if v.ndim==3 else w,1e-6),w
# Material je Punkt auf dem Netz (nahtfrei), Hände/Füße/Kopf immer Haut
def tov(v):
    s=np.zeros((nv,)+v.shape[1:]); w=np.zeros(nv); g=seen[ok]
    for j in range(3): 
        for c in range(v.shape[1]): s[:,c]+=np.bincount(tt[g,j],v[g,c]*b[g,j],nv)
        w+=np.bincount(tt[g,j],b[g,j],nv)
    return s/np.maximum(w,1e-9)[:,None],w
Y=q['X'][:,1]; hand=np.zeros(nv)
for i,n in enumerate(order):
    if any(a in n for a in('hand','index','middle','ring','pinky','thumb','lowerarm','upperarm','head','foot','ball')): hand+=S2@Wn[:,i]
sk=sk.copy(); hh=(hand[tt]*b).sum(1); yy=(Y[tt]*b).sum(1); s1=sk[ok]; s1[(hh>.35)|(yy<215)|(yy>395)]=1; inn=(yy>268)&(yy<338)&(hh<.35); s1[inn]=0
sm=np.ones((TS,TS),np.float32); sm[ok]=s1; good=seen|False; gg=np.zeros((TS,TS),bool); gg[ok]=seen[ok]|inn|(yy<215)|(yy>395); sb,w=nblur(sm,gg,5.); mt=np.clip((sb-.5)*5+.5,0,1); mt[~ok]=1
mt=np.where(ok,mt,cv2.dilate(np.where(ok,1-mt,0).astype(np.float32),np.ones((9,9)))*-1+1)
# Grundton
lv,wv=tov(lo[ok]); mv,_=tov(np.repeat(mt[ok][:,None],1,1)); mv=mv[:,0]; Pr=S2@P0; _,mir2=cKDTree(Pr).query(Pr*[-1,1,1])
E=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0); Ad=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(nv,nv)).tocsr(); dg=np.asarray(Ad.sum(1)).ravel(); Lp=(sp.diags(dg)-Ad)
import scipy.sparse.linalg as spl
lum=lv@np.array([.114,.587,.299]); chrom=lv-lum[:,None]
wv=np.minimum(wv,30)/30*(wv>.3); wv=(wv)*(1); 
res=np.zeros((nv,3))
for mat in (1,0):
    wm=wv*((mv>.9) if mat else (mv<.1)); dc=np.median(lum[wm>.5]); lc=np.clip(lum,dc-1.1,dc+.2); ws=wm+wm[mir2]; 
    ls=(lc*wm+lc[mir2]*wm[mir2])/np.maximum(ws,1e-6); cs=(chrom*wm[:,None]+chrom[mir2]*wm[mir2][:,None])/np.maximum(ws,1e-6)[:,None]; dcc=np.median(chrom[wm>.5],0); cs=np.clip(cs,dcc-.12,dcc+.12)
    s=spl.splu((sp.diags(ws+.02)+(1.2 if mat else 3.)*Lp).tocsc()); l=s.solve(ls*ws+.02*(dc-.1)); s=spl.splu((sp.diags(ws+.05)+25*Lp).tocsc()); c=s.solve(cs*ws[:,None]+.05*dcc); print('Haut' if mat else 'Hose','Grundton',round(dc,3),np.round(dcc,3),'Spanne',np.round(np.percentile(l,[2,50,98]),2))
    res0=(l*.9+dc*.1)[:,None]+c*.5+dcc*.5
    if mat: RH=res0
    else: RS=res0
hi=np.where(seen[...,None],hi,0); cf=conf*ok; hf=np.zeros_like(hi); lf=np.ones((TS,TS),bool)
for s_ in (6,14,34,70):
    n_=cv2.GaussianBlur(hi*cf[...,None],(0,0),s_); d_=cv2.GaussianBlur(cf.astype(np.float32),(0,0),s_); p_=lf&(d_>.03); hf[p_]=(n_/np.maximum(d_,1e-6)[...,None])[p_]; lf&=~p_
hi=hi*cf[...,None]+hf*(1-cf[...,None]); hc=hi@np.array([.114,.587,.299],np.float32); hi=hc[...,None]+(hi-hc[...,None])*.6
edge=np.abs(mt-.5)<.5; hx=cv2.dilate(edge.astype(np.uint8),np.ones((5,5)))>0
hnd=np.zeros((TS,TS),np.float32); hnd[ok]=np.clip(hh*0+ (sum(S2@Wn[:,i] for i,n in enumerate(order) if any(a in n for a in('hand','index','middle','ring','pinky','thumb'))))[tt].__mul__(b).sum(1),0,1)
hdm=np.zeros((TS,TS),np.float32); hdm[ok]=((S2@Wn[:,bi['head']])[tt]*b).sum(1); hi=hi*(1-.75*hnd-.0*hdm)[...,None]*(1-.75*np.clip(hdm*1.3-.2,0,1))[...,None]; ftm=np.zeros((TS,TS),np.float32); ftm[ok]=np.clip(sum(S2@Wn[:,i] for i,n in enumerate(order) if 'foot' in n or 'ball' in n)[tt].__mul__(b).sum(1),0,1); hi=hi*(1-.6*ftm)[...,None]; nah=np.clip(1-cv2.distanceTransform((mt>.5).astype(np.uint8),cv2.DIST_L2,5)/16.,0,1)*(mt>.5)+(mt<=.5); lo_=-.42*(1-nah)-.9*nah; armm=np.zeros((TS,TS),np.float32); armm[ok]=np.clip(((S2@(Wn[:,bi['lowerarm_l']]+Wn[:,bi['lowerarm_r']]))[tt]*b).sum(1),0,1); hi=hi*(1-ARMF*armm)[...,None]; hi=np.clip(hi,np.maximum(lo_,-.42+.44*ARMF*armm*(1-nah))[...,None],.3)
T_=np.zeros((TS,TS,3),np.float32); m1=mt[ok][:,None]; base=(RH[tt]*b[...,None]).sum(1)*m1+(RS[tt]*b[...,None]).sum(1)*(1-m1); T_[ok]=base+hi[ok]
# Naht im Hosenbund und Saum etwas betonen; Rand außerhalb der Inseln auffüllen
from scipy.ndimage import distance_transform_edt
ii=distance_transform_edt(~ok,return_distances=False,return_indices=True); r=T_[ii[0],ii[1]]; mt=mt[ii[0],ii[1]]
np.savez(out,tex=r,mt=mt.astype(np.float32),RH=RH,RS=RS,mv=mv); cv2.imwrite('/tmp/tex.png',cv2.resize((np.exp(r)*.6*255).clip(0,255).astype(np.uint8),(1024,1024),interpolation=cv2.INTER_AREA)); cv2.imwrite('/tmp/texs.png',cv2.resize((mt*255).astype(np.uint8),(1024,1024),interpolation=cv2.INTER_AREA))
