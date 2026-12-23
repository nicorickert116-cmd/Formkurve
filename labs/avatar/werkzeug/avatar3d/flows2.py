"""Restversatz mit fertiger Textur; am Umriss exakt auf die Körperkante des Gemini-Bilds gezogen"""
import sys; from tex import *; from multiprocessing.pool import ThreadPool; from scipy.spatial import cKDTree
q=dict(np.load(sys.argv[1])); L_=np.load(sys.argv[2]); mc=L_['mc']; q['hg']=L_['hg']; t=np.load(sys.argv[3]); TX,MT=t['tex'],t['mt']; BDm=np.load(A_+f'BD{SX}.npy',mmap_mode='r')
def cont(m):
    cs,_=cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); c=np.concatenate([c[:,0] for c in cs if len(c)>25]); g=cv2.GaussianBlur(m.astype(np.float32),(0,0),2); n=-np.stack([cv2.Sobel(g,cv2.CV_32F,1,0),cv2.Sobel(g,cv2.CV_32F,0,1)],-1)[c[:,1],c[:,0]]; return c.astype(np.float32),n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-9)
def prep(i,mm):
    g=cv2.cvtColor(i,cv2.COLOR_BGR2GRAY).astype(np.float32); g=np.where(mm,g,40); lo=cv2.GaussianBlur(g,(0,0),10); sd=np.sqrt(cv2.GaussianBlur((g-lo)**2,(0,0),10))+3; return np.clip(128+(g-lo)/sd*45,0,255).astype(np.uint8)
def one(k):
    c,m=trender(q,mc,TX,MT,k); im=np.array(IMG[k]); b=np.array(BDm[k])>.5
    d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setVariationalRefinementAlpha(60.); d.setVariationalRefinementIterations(10); d.setFinestScale(1); d.setPatchSize(12)
    f=d.calc(prep(c,m),prep(im,b),None); w=m.astype(np.float32); f=cv2.GaussianBlur(f*w[...,None],(0,0),4)/np.maximum(cv2.GaussianBlur(w,(0,0),4),1e-3)[...,None]; n=np.linalg.norm(f,axis=-1,keepdims=True); f*=np.minimum(1,5/np.maximum(n,1e-6))
    cm,nm=cont(m.astype(np.uint8)); cg,ng=cont(b.astype(np.uint8)); dd,ig=cKDTree(np.c_[cg,12*ng]).query(np.c_[cm,12*nm]); s=dd<12; dn=((cg[ig]-cm)*nm).sum(1)[s]; ci=cm[s].astype(int); nmS=nm[s]
    # Fehler des Flusses entlang der Kantennormale auf Kantenversatz korrigieren
    fd=(f[ci[:,1],ci[:,0]]*nmS).sum(1); corr=np.zeros((720,432,2),np.float32); ww=np.zeros((720,432),np.float32); corr[ci[:,1],ci[:,0]]=(dn-fd)[:,None]*nmS; ww[ci[:,1],ci[:,0]]=1
    G=cv2.GaussianBlur(ww,(0,0),3.5); co=cv2.GaussianBlur(corr,(0,0),3.5)/np.maximum(G,1e-4)[...,None]; dist=cv2.distanceTransform(m.astype(np.uint8),cv2.DIST_L2,5); a=np.exp(-(dist/7)**2)*np.clip(G*20,0,1); f=f+co*a[...,None]
    n=np.linalg.norm(f,axis=-1); return f.astype(np.float16),float(np.median(n[m])),float(np.percentile(n[m],90))
if __name__=='__main__':
    cv2.setNumThreads(1)
    with ThreadPool(2) as p: r=p.map(one,range(96))
    np.save(sys.argv[4],np.stack([a[0] for a in r])); print('Versatz Median',np.round(np.median([a[1] for a in r]),2),'90%',np.round(np.median([a[2] for a in r]),2))
