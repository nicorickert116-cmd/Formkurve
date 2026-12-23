"""Hose glatt: Gesäßfalte, Schritt und Bauchnabel-Relikte unter der Hose werden überspannt"""
from geo import *
f=dict(np.load('w/fit2.npz')); X=S2@f['X']; q=np.load('w/ph2.npz'); N=vnorm(X,T2)
sh=(q['mat']<.5)&q['seen']; x,y,z=X.T; J=f['J']; pel=J[bi['pelvis']]; print('Becken',pel,'Hose y',np.percentile(y[sh],[1,99]))
y0,y1=np.percentile(y[sh],[1,99]); inn=(y>y0-5)&(y<y1+12)&(np.abs(x)<95)
def ss(a,lo,hi): t=np.clip((a-lo)/(hi-lo),0,1); return t*t*(3-2*t)
back=ss(-N[:,2],-.4,.1)
w=inn*(1-ss(np.abs(x),14,34))*np.maximum(back,ss(-(y-y0),-45,-15)*0+ (y<y0+75)*1.)*ss(y,y0+18,y0+40)
E=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0); nv=len(X)
Ad=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(nv,nv)).tocsr(); M=sp.diags(1/np.asarray(Ad.sum(1)).ravel())@Ad
Y=X.copy(); w=np.clip(w,0,1)[:,None]
for i in range(400): Y=Y+ w*.9*(M@Y-Y)
# alle Hosenpunkte leicht glätten
w2=(inn*ss(y,y0-5,y0+6)*(1-ss(y,y1-2,y1+10)))[:,None]
for i in range(25): Y=Y+w2*.6*(M@Y-Y)
f['Xb']=Y; np.savez('w/fit2c.npz',**f); print('verschoben max',np.linalg.norm(Y-X,axis=1).max())
