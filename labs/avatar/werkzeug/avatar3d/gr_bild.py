import sys; sys.argv=['x','w/ph12.npz','w/fl12.npy']
from squat import *; import cv2
def gruppen(P_,out,ws=(0,45,90,135,180),box=(60,40,380,300),S=2.4,gitter=True,X=X0):
    C=np.array([(60,60,255),(255,220,60),(0,220,255),(60,220,60),(255,90,60),(90,90,200),(60,160,60),(0,180,255),(255,60,255),(200,255,255),(60,255,180),(150,170,200)],float); o=[]; N=vnorm(X,T2)
    for t in ws:
        th=np.radians(t); V=proj_np(X,np.array([th]),np.zeros((1,2))).copy(); V[...,0]=(V[...,0]-box[0])*S; V[...,1]=(V[...,1]-box[1])*S; I,Bc,Z=rast(V,T2,int((box[3]-box[1])*S),int((box[2]-box[0])*S)); I,Bc=I[0],Bc[0]; p=interp(P_,T2,I,Bc); a=p.argmax(-1); a=np.where(a==P_.shape[1]-1,11,a); c=C[a]; Q=interp(X,T2,I,Bc); n=interp(N,T2,I,Bc)@camR(th).T; sh=np.clip(n@np.array([-.35,.5,.79]),0,1)*.7+.3; im=c*sh[...,None]
        if gitter: g=(np.abs((Q[...,1]+10)%20-10)<.5)|(np.abs((Q[...,0]+10)%20-10)<.4); im=np.where(g[...,None],im*.5,im); g=(np.abs((Q[...,1]+50)%100-50)<.9); im=np.where(g[...,None],0,im)
        o.append(np.where((I>=0)[...,None],np.nan_to_num(im),0).clip(0,255).astype(np.uint8))
    r=np.hstack(o); f=min(1,2400/r.shape[1]); cv2.imwrite(out,cv2.resize(r,None,fx=f,fy=f,interpolation=cv2.INTER_AREA))
if __name__=='__main__': gruppen(np.load('w/mbereich2.npz')['P'],'/tmp/b.png')
