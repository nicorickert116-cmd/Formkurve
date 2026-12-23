import numpy as np, ctypes
from stufe import *
A='/home/claude/Formkurve/labs/avatar/werkzeug/arbeit/'
H,W=720,432
L=ctypes.CDLL('/home/claude/m3d/carve.so')
def pmats(th,dxy,F,beta,xc,yc,ppy=360.):
    al=np.arctan((yc-ppy)/F); phi=beta-al; hc=F*np.tan(beta); D=F
    sp,cp=np.sin(phi),np.cos(phi); out=[]
    for k in range(len(th)):
        c,s=np.cos(th[k]),np.sin(th[k])
        xr=np.array([c,0,s,0.]); vz=np.array([-s,0,c,-D]); vy=np.array([0,1,0,-hc])
        dep=-vy*sp-vz*cp; up=vy*cp-vz*sp
        out.append(np.stack([F*xr+(xc+dxy[k,0])*dep, -F*up+(ppy+dxy[k,1])*dep, dep]))
    return np.array(out)
def project(P,X):
    q=X@P[:3,:3].T+P[:3,3]; return q[...,:2]/q[...,2:],q[...,2]
def masks(): 
    b=np.load(A+f'BD{SX}.npy'); return (b>0.5).astype(np.uint8)
fp=lambda a:a.ctypes.data_as(ctypes.c_void_p)
def carve(P,M,o=(-190,-6,-130),n=(96,166,66),vs=4.,tol=2):
    v=np.zeros((n[1],n[2],n[0]),np.uint8); P=np.ascontiguousarray(P,np.float32); o=np.array(o,np.float32); M=np.ascontiguousarray(M)
    L.carve(len(P),fp(P),fp(M),n[0],n[1],n[2],fp(o),ctypes.c_float(vs),tol,fp(v)); return v
def splat(P,v,o=(-190,-6,-130),vs=4.):
    out=np.zeros((len(P),H,W),np.uint8); P=np.ascontiguousarray(P,np.float32); o=np.array(o,np.float32); n=v.shape
    L.splat(len(P),fp(P),n[2],n[0],n[1],fp(o),ctypes.c_float(vs),fp(v),fp(out)); return out
