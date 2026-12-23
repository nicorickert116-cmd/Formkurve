"""Lichtkugel mit schmalem Randlicht (gleichwinklige Abbildung) aus allen Bildern, Albedo/Höhe/Belichtung herausgerechnet"""
from rend import *; import sys
q=dict(np.load(sys.argv[1])); fl=np.load(sys.argv[2],mmap_mode='r'); BDm=np.load(A_+f'BD{SX}.npy',mmap_mode='r'); R=96; VD=viewdirs()
def toview(n,vd):
    """Normale so drehen, dass die Blickrichtung z ist (kleiner Winkel)"""
    ax=np.cross(vd,[0,0,1.]); c=vd[...,2:3]; return n*c+np.cross(ax,n)+ax*((ax*n).sum(-1,keepdims=True))/(1+c)
def uvang(n):
    r=np.arccos(np.clip(n[...,2],0,1))*2/np.pi; l=np.linalg.norm(n[...,:2],axis=-1)+1e-9; return .5+.5*r*n[...,0]/l,.5-.5*r*n[...,1]/l
if __name__=='__main__':
    acc=np.zeros((2,2,R*R,4)); prev=[None,None]; X=q['X'].astype(np.float64); N=vnorm(X,T2)
    xs,ys=np.meshgrid(np.arange(432,dtype=np.float32),np.arange(720,dtype=np.float32)); data=[]
    for k in range(96):
        V=proj_np(X,q['th'][k:k+1],q['dxy'][k:k+1]); I,Bc,Z=rast(V,T2); I,Bc=I[0],Bc[0]; M=I>=0
        n=interp(N,T2,I,Bc)@camR(q['th'][k]).T; n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9; n=toview(n,VD)
        m=interp((q['mat']>.5).astype(np.float64)[:,None],T2,I,Bc)[...,0]; y=interp(X,T2,I,Bc)[...,1]; a=interp(q['al'].astype(np.float64),T2,I,Bc)
        h=np.clip(np.nan_to_num(y)/650*15,0,15); G=np.where(m>.5,np.exp(np.interp(h,np.arange(16),q['gy'][0])),np.exp(np.interp(h,np.arange(16),q['gy'][1])))
        f=np.array(fl[k]).astype(np.float32); im=cv2.remap(np.array(IMG[k]),xs+f[...,0],ys+f[...,1],cv2.INTER_LINEAR).astype(np.float32)/255; b=cv2.remap(np.array(BDm[k]).astype(np.float32),xs+f[...,0],ys+f[...,1],cv2.INTER_LINEAR)
        rat=im/(np.exp(np.clip(a,-1,1)*np.clip(n[...,2:3]*3,0,1)+q['ex'][k])*G[...,None]); ok=M&(b>.9)&(np.abs(m-.5)>.45)&(n[...,2]>0.02)
        u,v=uvang(n[ok]); data.append(np.c_[u,v,m[ok]>.5,rat[ok]].astype(np.float32))
    D=np.concatenate(data); out=[]
    for mm in (1,0):
        d=D[D[:,2]==mm]; key=np.clip((d[:,1]*R).astype(int),0,R-1)*R+np.clip((d[:,0]*R).astype(int),0,R-1); o=np.argsort(key,kind='stable'); d=d[o]; key=key[o]; b=np.searchsorted(key,np.arange(R*R+1)); mc=np.zeros((R*R,3)); w=np.zeros(R*R)
        for i in range(R*R):
            c=b[i+1]-b[i]
            if c>=12: s=d[b[i]:b[i+1],3:]; mc[i]=np.median(s,0); w[i]=min(c,400)
        mc=mc.reshape(R,R,3); w=w.reshape(R,R); yy,xx=np.mgrid[0:R,0:R]; rho=np.hypot(xx-R/2+.5,yy-R/2+.5)/(R/2)
        # innen stark, am Rand fein glätten; fehlende Bereiche aus Nachbarn
        def sm(s): return cv2.GaussianBlur(mc*w[...,None],(0,0),s)/np.maximum(cv2.GaussianBlur(w,(0,0),s),1e-9)[...,None],cv2.GaussianBlur((w>0).astype(np.float64),(0,0),s)
        a1,_=sm(1.6); a2,_=sm(5.); a3,c3=sm(10.); t=np.clip((rho-.55)/.2,0,1)[...,None]; r=a2*(1-t)+a1*t
        low=cv2.GaussianBlur((w>12).astype(np.float64),(0,0),1.6)[...,None]; r=r*np.clip(low*1.5,0,1)+a3*(1-np.clip(low*1.5,0,1)); out.append(r)
    np.save(sys.argv[3],np.array(out).astype(np.float32)); cv2.imwrite('/tmp/mc1.png',cv2.resize((np.hstack(out)*255).clip(0,255).astype(np.uint8),None,fx=6,fy=6,interpolation=cv2.INTER_CUBIC))
