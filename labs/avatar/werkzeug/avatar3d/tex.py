"""Gemeinsames: Texel-Geometrie und Zeichnen mit Textur + Lichtkugel"""
from rend import *; from light1 import toview,uvang
TS=2048
def texgeo(X,ts=TS):
    vt=VT2.copy(); V=np.c_[vt[:,0]*ts,(1-vt[:,1])*ts,np.zeros(len(vt))].astype(np.float32)[None]; I,Bc,_=rast(V,TU2,ts,ts); return I[0],Bc[0]
def mclook(mc,n):
    u,v=uvang(n); R=mc.shape[0]; sh=u.shape; u=u.reshape(sh[0],-1) if len(sh)>1 else u[None]; v=v.reshape(u.shape)
    if u.shape[1]>30000:
        w=1024; L=u.size; h=(L+w-1)//w; uu=np.zeros(h*w); vv=uu.copy(); uu[:L]=u.ravel(); vv[:L]=v.ravel(); o=cv2.remap(mc,(uu*R-.5).astype(np.float32).reshape(h,w),(vv*R-.5).astype(np.float32).reshape(h,w),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).reshape(h*w,3)[:L]; return o.reshape(*sh,3)
    return cv2.remap(mc,(u*R-.5).astype(np.float32),(v*R-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).reshape(*sh,3)
def gainy(q,y,m):
    h=np.clip(np.nan_to_num(y)/650*15,0,15)
    if 'hg' in q: a=[np.exp(np.interp(h,np.arange(16),q['hg'][j].mean(1))) for j in(0,1)]; return np.where(m>.5,a[0],a[1])
    return np.where(m>.5,np.exp(np.interp(h,np.arange(16),q['gy'][0])),np.exp(np.interp(h,np.arange(16),q['gy'][1])))
VD=viewdirs()
def trender(q,mc,tex,mt,k,nmap=None,th=None,dxy=None):
    """tex: log-Albedo TSxTSx3, mt: Haut 1 / Hose 0"""
    X=q['X'].astype(np.float64); N=vnorm(X,T2); t=q['th'][k] if th is None else th; d=q['dxy'][k] if dxy is None else dxy
    V=proj_np(X,np.array([t]),np.array([d])); I,Bc,Z=rast(V,T2); I,Bc=I[0],Bc[0]; M=I>=0; ts=tex.shape[0]
    n=interp(N,T2,I,Bc)@camR(t).T; n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9; n=toview(n,VD); uv=interp(VT2,TU2,I,Bc); y=interp(X,T2,I,Bc)[...,1]
    mx,my=(uv[...,0]*ts-.5).astype(np.float32),((1-uv[...,1])*ts-.5).astype(np.float32)
    a=cv2.remap(tex,mx,my,cv2.INTER_LINEAR); m=cv2.remap(mt,mx,my,cv2.INTER_LINEAR); g0=gainy(q,y,np.ones_like(y)); g1=gainy(q,y,np.zeros_like(y))
    c=(mclook(mc[0],n)*(m*g0)[...,None]+mclook(mc[1],n)*((1-m)*g1)[...,None])*np.exp(a)
    return np.where(M[...,None],np.nan_to_num(c)*255,0).clip(0,255).astype(np.uint8),M
