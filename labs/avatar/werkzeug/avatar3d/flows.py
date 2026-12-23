"""Restversatz je Bild: Modellbild -> Gemini-Bild (glatter Fluss), weil sich der Gemini-Körper nicht ganz starr dreht"""
import sys; from rend import *; from multiprocessing.pool import ThreadPool as Pool
q=dict(np.load(sys.argv[1])); prev=np.load(sys.argv[3],mmap_mode='r') if len(sys.argv)>3 else None; BDm=np.load(A_+'BD.npy',mmap_mode='r')
def one(k):
    c,m=render(q,k); im=np.array(IMG[k]); b=(np.array(BDm[k])>.5); 
    def prep(i,mm):
        g=cv2.cvtColor(i,cv2.COLOR_BGR2GRAY).astype(np.float32); g=np.where(mm,g,40); lo=cv2.GaussianBlur(g,(0,0),12); sd=np.sqrt(cv2.GaussianBlur((g-lo)**2,(0,0),12))+4; return np.clip(128+(g-lo)/sd*45,0,255).astype(np.uint8)
    d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setVariationalRefinementAlpha(40.); d.setVariationalRefinementIterations(10); d.setFinestScale(1); d.setPatchSize(12)
    f=d.calc(prep(c,m),prep(im,b),None); w=m.astype(np.float32); sg=5; fs=cv2.GaussianBlur(f*w[...,None],(0,0),sg)/np.maximum(cv2.GaussianBlur(w,(0,0),sg),1e-3)[...,None]
    n=np.linalg.norm(fs,axis=-1,keepdims=True); fs*=np.minimum(1,7/np.maximum(n,1e-6)); return fs.astype(np.float16),float(np.median(n[m])),float(np.percentile(n[m],90))
if __name__=='__main__':
    cv2.setNumThreads(1)
    with Pool(2) as p: r=p.map(one,range(96))
    F=np.stack([a[0] for a in r]); 
    np.save(sys.argv[2],F); print('Versatz Median',np.round(np.median([a[1] for a in r]),2),'90%',np.round(np.median([a[2] for a in r]),2),'max',np.round(max(a[2] for a in r),2))
