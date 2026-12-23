import numpy as np, ctypes
_L=ctypes.CDLL('/home/claude/m3d/librast.so'); _p=lambda a:a.ctypes.data_as(ctypes.c_void_p)
def rast(V,T,H=720,W=432,bary=True,cull=0):
    """V: K,nv,3 (x,y Bild, z Tiefe) T: nt,3"""
    V=np.ascontiguousarray(V,np.float32); T=np.ascontiguousarray(T,np.int32); K=len(V)
    I=np.empty((K,H,W),np.int32); Z=np.empty((K,H,W),np.float32); B=np.empty((K,H,W,2),np.float32) if bary else None
    _L.rast(K,V.shape[1],len(T),_p(V),_p(T),H,W,_p(I),_p(B) if bary else None,_p(Z),cull); return I,B,Z
