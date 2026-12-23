import numpy as np, pickle, cv2, math, torch, scipy.sparse as sp
from stufe import *
from body import *; from rast import rast
C=pickle.load(open('/home/claude/m3d/pipe/B2.pkl','rb')); S2=C['S']; F2=np.array(C['F']); T2=np.concatenate([F2[:,[0,1,2]],F2[:,[0,2,3]]]).astype(np.int32)
FU2=np.array(C['FU']); TU2=np.concatenate([FU2[:,[0,1,2]],FU2[:,[0,2,3]]]).astype(np.int32); VT2=np.array(C['vt'])
A_='/home/claude/Formkurve/labs/avatar/werkzeug/arbeit/'
IMG=np.load(A_+f's{STUFE}_96.npy',mmap_mode='r')
def vnorm(X,T):
    fn=np.cross(X[T[:,1]]-X[T[:,0]],X[T[:,2]]-X[T[:,0]]); vn=np.zeros_like(X)
    for i in range(3):
        for c in range(3): vn[:,c]+=np.bincount(T[:,i],fn[:,c],len(X))
    return vn/(np.linalg.norm(vn,axis=1,keepdims=True)+1e-12)
def proj_np(X,th,dxy):
    u,z=project(t64(X),t64(th),t64(dxy)); return np.concatenate([u.numpy(),z.numpy()[...,None]],-1)
def camR(t):
    # Drehung ins Kamerasystem (x rechts, y hoch, z zur Kamera), mit Neigung der Kamera
    al=math.atan((YC-PPY)/F_); phi=BETA-al; c,s=math.cos(t),math.sin(t); Ry=np.array([[c,0,s],[0,1,0],[-s,0,c]]); cp,sp_=math.cos(phi),math.sin(phi)
    return np.array([[1,0,0],[0,cp,-sp_],[0,sp_,cp]])@Ry
def viewdirs(H=720,W=432):
    """Blickrichtung je Pixel (zur Kamera) im Kamerasystem"""
    ys,xs=np.mgrid[0:H,0:W]+.5; d=np.stack([-(xs-XC)/F_,(ys-PPY)/F_,np.ones_like(xs)],-1); return d/np.linalg.norm(d,axis=-1,keepdims=True)
def interp(A,T,I,B):
    t=T[np.maximum(I,0)]; w0=1-B.sum(-1); return A[t[...,0]]*w0[...,None]+A[t[...,1]]*B[...,:1]+A[t[...,2]]*B[...,1:]
