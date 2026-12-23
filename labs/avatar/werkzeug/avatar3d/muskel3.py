"""Muskel-Textur fertig: Grundton je Gruppe ruhig und seitengleich, Zeichnung aus Gemini, Lücken gespiegelt/fortgesetzt"""
import sys; sys.argv=['x','w/ph12.npz','w/fl12.npy']
from tex import *; from scipy.spatial import cKDTree; import scipy.sparse.linalg as spl; from scipy.ndimage import distance_transform_edt,gaussian_filter1d
G=['Brust','Rücken','Schultern','Bizeps','Trizeps','Beine','Po & Beinbeuger','Waden','Rumpf']; r=np.load('w/mroh.npz'); col,cw,lab,M,Q3,ok=[r[k] for k in('col','cw','lab','M','Q3','ok')]; Q3=Q3*np.float32(640/np.ptp(Q3[:,1])); L=len(lab); X=np.load('w/ph12.npz')['X'].astype(float); I,Bc=texgeo(X); tt=T2[I[ok]]; b=np.c_[1-Bc[ok].sum(1),Bc[ok]].astype(np.float32); nv=len(X); Pr_y=Q3[:,1]
E=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0); Lw=np.array([.114,.587,.299],np.float32)
out=np.zeros((L,3),np.float32); ton=np.log(np.array([.50,.60,1.62],np.float32))          # BGR Grundton Muskelrot
def grid(v,s,sm):
    """im Texturbild weich mitteln (nur gültige Texel)"""
    a=np.zeros((TS,TS)+v.shape[1:],np.float32); m=np.zeros((TS,TS),np.float32); a[ok]=v*(s[:,None] if v.ndim>1 else s); m[ok]=s; a=cv2.GaussianBlur(a,(0,0),sm); m=cv2.GaussianBlur(m,(0,0),sm); return (a/np.maximum(m,1e-4)[...,None] if v.ndim>1 else a/np.maximum(m,1e-4))[ok],m[ok]
def weich(w,s,sm):
    a=np.zeros((TS,TS),np.float32); m=np.zeros((TS,TS),np.float32); f=np.zeros(L,np.float32); f[s]=w; a[ok]=f; f[:]=0; f[s]=1; m[ok]=f; a=cv2.GaussianBlur(a,(0,0),sm); m=cv2.GaussianBlur(m,(0,0),sm); return (a/np.maximum(m,1e-3))[ok][s]
from scipy.ndimage import map_coordinates
rg=np.random.default_rng(3).random((64,64,64)).astype(np.float32); f3=lambda p:map_coordinates(rg,(p%64).T,order=1,mode='grid-wrap')-.5
def faser(p,r):
    """Faserzeichnung: Rauschen, entlang der Faserrichtung gestreckt"""
    r=np.asarray(r,np.float32); r=r/np.linalg.norm(r); l=p@r; q_=p-l[:,None]*r; return f3(q_*np.float32(.62)+l[:,None]*r*np.float32(.035)+7)*.6+f3(q_*np.float32(.28)+l[:,None]*r*np.float32(.03)+31)*.55
RI={'Brust':(1,.25,0),'Rücken':(.45,.8,0),'Schultern':(.35,-.94,0),'Bizeps':(.34,-.94,0),'Trizeps':(.34,-.94,0),'Beine':(.05,1,0),'Po & Beinbeuger':(.05,1,0),'Waden':(0,1,0),'Rumpf':(.5,.8,.2)}
for j,g in enumerate(G):
    s=np.nonzero(lab==j)[0]; c=col[s]; w=np.clip((cw[s]-.12)/.35,0,1); lum=c@Lw
    # Ausreißer (Haut/Hand/Randlicht im Vorbild) heraus
    rot=c[:,2]-c[:,1]; w*=np.clip((rot-.25)/.3,0,1)
    w=w*np.clip(weich(w,s,5.)*1.8-.5,0,1); w=np.clip(weich(w,s,2.)*1.15-.1,0,1)*(w>0)     # Rand der belegten Fläche weich auslaufen lassen
    v=np.zeros((nv,3)); wv=np.zeros(nv)
    for a in range(3):
        for ch in range(3): v[:,ch]+=np.bincount(tt[s,a],c[:,ch]*w*b[s,a],nv)
        wv+=np.bincount(tt[s,a],w*b[s,a],nv)
    e=E; Ad=sp.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(nv,nv)).tocsr(); Lp=sp.diags(np.asarray(Ad.sum(1)).ravel())-Ad
    wn=np.minimum(wv/20,1); med=np.array([np.median(c[w>.5][:,ch]) for ch in range(3)]); lo=spl.splu((sp.diags(wn+.004)+14*Lp).tocsc()).solve(v/np.maximum(wv,1e-6)[:,None]*wn[:,None]+.004*med); lot=(lo[tt[s]]*b[s][...,None]).sum(1); hi=c-lot
    # gespiegelt
    kd=cKDTree(Q3[s]); dm,im=kd.query(Q3[s]*[-1,1,1]); wm=w[im]*(dm<1.5); hm=hi[im]; 
    hq=np.abs(hi@Lw); hp=np.abs(hm@Lw); vor=np.clip(wm*1.6,0,1); a=np.clip(w*1.6,0,1)*(1-vor*(1-np.exp(-(np.maximum(weich(hq,s,2.5)-weich(hp,s,2.5)-.34,0)/.12)**2))*np.clip((np.abs(Q3[s][:,0])-1.2)/1.,0,1)); a=np.minimum(a,1); h=hi*a[:,None]+hm*((1-a)*np.clip(wm*1.6,0,1))[:,None]; wa=a+(1-a)*np.clip(wm*1.6,0,1)
    gut=wa>.9; frei=np.nonzero(~gut)[0]; kg=cKDTree(Q3[s][gut]); hg=h[gut]; dd,ii=kg.query(Q3[s][frei]); v0=Q3[s][gut][ii]; dv,iv=kg.query(2*v0-Q3[s][frei],k=24); wq=np.exp(-dv/2.); wq/=np.maximum(wq.sum(1,keepdims=True),1e-9); hr=(hg[iv]*wq[...,None]).sum(1)*np.exp(-dd/7.)[:,None]; f=wa[frei][:,None]
    ps=Q3[s][frei]*np.array([1,1,1],np.float32); ps[:,0]=np.abs(ps[:,0]); fz=faser(ps,RI[g]); h[frei]=h[frei]+(hr+(fz*.42*(1-np.exp(-dd/7.)))[:,None])*(1-f)
    # Helligkeit der Zeichnung angleichen
    hl=h@Lw; st=hl.std(); k=np.clip(.21/st,.6,1.6); chro=h-hl[:,None]; hl=np.clip(hl*k,-.75,.62); lml=(lot@Lw)-(med@Lw)
    out[s]=ton+hl[:,None]*np.array([1.25,1.2,.72],np.float32)+chro*.5*k+(np.clip(lml,-.4,.4)*.22)[:,None]; print(g,'belegt',round(float((w>.5).mean()),2),'mit Spiegel',round(float(gut.mean()),2),'Streuung',round(float(st),2))
# Bereich und Rand: Randfeld .5 = Grenze, darüber innen, darunter außen (für den Schein)
g9=M[:,:9]; bst=g9.argmax(1); so=np.sort(g9,1); innen=np.minimum(so[:,-1]-so[:,-2],so[:,-1]-M[:,9]); aussen=so[:,-1]-M[:,9]; d=np.where(lab<9,np.maximum(innen,0),np.minimum(aussen,0))
def bild(v,fil=None): a=np.zeros((TS,TS)+v.shape[1:],np.float32); a[ok]=v; return a
mus=bild((lab<9).astype(np.float32))>.5; ii=distance_transform_edt(~mus,return_distances=False,return_indices=True); io=distance_transform_edt(~ok,return_distances=False,return_indices=True)
img=bild(np.exp(out))[ii[0],ii[1]]; al=bild(np.clip(.5+d*.5,0,1).astype(np.float32))[io[0],io[1]]; lm=bild(bst.astype(np.float32))[io[0],io[1]]
np.savez('w/mfertig.npz',img=img.astype(np.float16),al=al,lm=lm.astype(np.uint8)); cv2.imwrite('/tmp/mt.png',cv2.resize((img*np.clip(al*4-2,0,1)[...,None]*.45*255).clip(0,255).astype(np.uint8),(1400,1400),interpolation=cv2.INTER_AREA))
