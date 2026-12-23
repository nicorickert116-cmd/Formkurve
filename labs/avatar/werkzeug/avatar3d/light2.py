"""Lichtkugel (gleichwinklig) + farbiger Höhenverlauf, abwechselnd, mit Textur-Albedo"""
from tex import *; import sys
q=dict(np.load(sys.argv[1])); fl=np.load(sys.argv[2],mmap_mode='r'); t=np.load(sys.argv[3]); TX,MT=t['tex'],t['mt']; BDm=np.load(A_+f'BD{SX}.npy',mmap_mode='r'); R=96
X=q['X'].astype(np.float64); N=vnorm(X,T2); xs,ys=np.meshgrid(np.arange(432,dtype=np.float32),np.arange(720,dtype=np.float32)); data=[]
hand=sum(S2@Wn[:,i] for i,n in enumerate(order) if any(a in n for a in('hand','index','middle','ring','pinky','thumb')))[:,None]
for k in range(0,96):
    V=proj_np(X,q['th'][k:k+1],q['dxy'][k:k+1]); I,Bc,Z=rast(V,T2); I,Bc=I[0],Bc[0]; M=I>=0; n=interp(N,T2,I,Bc)@camR(q['th'][k]).T; n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9; n=toview(n,VD)
    uv=interp(VT2,TU2,I,Bc); y=interp(X,T2,I,Bc)[...,1]; mx,my=(uv[...,0]*TS-.5).astype(np.float32),((1-uv[...,1])*TS-.5).astype(np.float32); a=cv2.remap(TX,mx,my,cv2.INTER_LINEAR); m=cv2.remap(MT,mx,my,cv2.INTER_LINEAR)
    f=np.array(fl[k]).astype(np.float32); im=cv2.remap(np.array(IMG[k]),xs+f[...,0],ys+f[...,1],cv2.INTER_LINEAR).astype(np.float32)/255; b=cv2.remap(np.array(BDm[k]).astype(np.float32),xs+f[...,0],ys+f[...,1],cv2.INTER_LINEAR)
    nzw=np.clip((n[...,2:3]-.15)/.3,0,1); rat=im/np.exp(a*nzw+q['ex'][k]); ok=M&(b>.6)&(np.abs(m-.5)>.48)&(interp(hand,T2,I,Bc)[...,0]<.3); u,v=uvang(n[ok]); data.append(np.c_[u,v,m[ok]>.5,rat[ok],y[ok]].astype(np.float32))
D=np.concatenate(data); out=[]; HG=np.zeros((2,16,3),np.float32); yy,xx=np.mgrid[0:R,0:R]; rho=np.hypot(xx-R/2+.5,yy-R/2+.5)/(R/2)
for mi,mm in enumerate((1,0)):
    d=D[D[:,2]==mm]; key=np.clip((d[:,1]*R).astype(int),0,R-1)*R+np.clip((d[:,0]*R).astype(int),0,R-1); o=np.argsort(key,kind='stable'); d=d[o]; key=key[o]; bb=np.searchsorted(key,np.arange(R*R+1)); h=np.clip(d[:,6]/650*15,0,14.999); g=np.zeros((16,3)); 
    g[:]=q['gy'][mi][:,None]
    for it in range(4):
        G=np.exp(np.stack([np.interp(h,np.arange(16),g[:,c]) for c in range(3)],1)); r=d[:,3:6]/G; mc=np.zeros((R*R,3)); w=np.zeros(R*R)
        for i in range(R*R):
            c=bb[i+1]-bb[i]
            if c>=8: mc[i]=np.median(r[bb[i]:bb[i+1]],0); w[i]=min(c,300)
        m3=mc.reshape(R,R,3); ww=w.reshape(R,R)
        def sm(s): return cv2.GaussianBlur(m3*ww[...,None],(0,0),s)/np.maximum(cv2.GaussianBlur(ww,(0,0),s),1e-9)[...,None]
        a1,a2,a3=sm(1.2),sm(4.5),sm(10.); tt_=np.clip((rho-.6)/.2,0,1)[...,None]; rr=a2*(1-tt_)+a1*tt_; low=np.clip(cv2.GaussianBlur((ww>8).astype(np.float64),(0,0),1.2)*1.5,0,1)[...,None]; rr=rr*low+a3*(1-low)
        if it<3:
            pr=rr.reshape(-1,3)[key]*G; nzok=np.hypot(d[:,0]-.5,d[:,1]-.5)<.33; e=np.log(d[:,3:6]+.01)-np.log(pr+.01); hb=np.round(h).astype(int)
            for j in range(16):
                s=(hb==j)&nzok
                if s.sum()>300: g[j]+=np.median(e[s],0)
            g=cv2.GaussianBlur(g.astype(np.float32),(1,0),sigmaX=.01,sigmaY=.9,borderType=cv2.BORDER_REPLICATE) if False else np.stack([np.convolve(np.pad(g[:,c],1,'edge'),[.2,.6,.2],'valid') for c in range(3)],1); g-=g[4:12].mean()
    out.append(rr); HG[mi]=g
np.savez(sys.argv[4],mc=np.array(out).astype(np.float32),hg=HG); print(np.round(np.exp(HG[0]),2).tolist()); cv2.imwrite('/tmp/mc1.png',cv2.resize((np.hstack(out)*255).clip(0,255).astype(np.uint8),None,fx=6,fy=6,interpolation=cv2.INTER_CUBIC))
