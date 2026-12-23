"""Einfacher Nachbau der Beleuchtung zum Prüfen: Bild je Winkel aus Modell"""
from geo import *
np.seterr(all='ignore')
def mcs(mc,n): 
    R=mc.shape[-1]; return cv2.remap(mc.transpose(1,2,0).astype(np.float32),((n[...,0]+1)/2*R-.5).astype(np.float32),((1-n[...,1])/2*R-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def render(q,k,al=True,X=None):
    X=q['X'].astype(np.float64) if X is None else X; N=vnorm(X,T2); V=proj_np(X,q['th'][k:k+1],q['dxy'][k:k+1]); I,Bc,Z=rast(V,T2); I,Bc=I[0],Bc[0]
    n=interp(N,T2,I,Bc)@camR(q['th'][k]).T; n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9
    m=interp((q['mat']>.5).astype(np.float64)[:,None],T2,I,Bc); y=interp(X,T2,I,Bc)[...,1]; a=interp(q['al'].astype(np.float64),T2,I,Bc)
    h=np.clip(np.nan_to_num(y)/650*15,0,15); g=[np.interp(h,np.arange(16),q['gy'][j]) for j in(0,1)]; G=np.exp(g[0]*m[...,0]+g[1]*(1-m[...,0]))
    c=mcs(q['mc'][0],n)*m+mcs(q['mc'][1],n)*(1-m); c=c*G[...,None]*np.exp(q['ex'][k]) 
    if al: c=c*np.exp(a)
    return np.where((I>=0)[...,None],np.nan_to_num(c)*255,0).clip(0,255).astype(np.uint8),I>=0
if __name__=='__main__':
    import sys
    q=np.load(sys.argv[1]); o=[]
    for k in [int(a) for a in sys.argv[3].split(',')]:
        c,m=render(q,k); im=np.array(IMG[k]); comp=np.where(m[...,None],c,(im*.0).astype(np.uint8)); g,_=render(q,k,al=False); o+= [im[:,40:400],comp[:,40:400],g[:,40:400]]
    cv2.imwrite(sys.argv[2],np.hstack(o))
