"""Lichtkugel am äußersten Rand (kaum Messwerte) aus dem verlässlichen Bereich fortsetzen; Randlicht rechts erhalten"""
import numpy as np,cv2,sys
d=dict(np.load(sys.argv[1])); mc=d['mc']; R=mc.shape[1]; out=[]
yy,xx=np.mgrid[0:R,0:R]; px=(xx+.5)/R*2-1; py=1-(yy+.5)/R*2; rho=np.hypot(px,py); phi=np.arctan2(py,px)
NA,NR=180,64; ph=np.arange(NA)/NA*2*np.pi; rr=(np.arange(NR)+.5)/NR
for j,m in enumerate(mc):
    X=((np.cos(ph)[:,None]*rr+1)/2*R-.5).astype(np.float32); Y=((1-np.sin(ph)[:,None]*rr)/2*R-.5).astype(np.float32); P=cv2.remap(m,X,Y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    deg=(np.rad2deg(ph)+180)%360-180; right=np.clip((50-np.abs(deg-2))/16,0,1); lim=.70+.19*right   # bis hierhin gemessen
    if j==1: right=np.clip((50-np.abs(deg-8))/14,0,1); lim=.60+.27*right
    Q=P.copy()
    for a in range(NA):
        i=int(lim[a]*NR); Q[a,i:]=P[a,max(i-4,0):i].mean(0)
    # entlang des Winkels glätten (außen stärker)
    q3=np.concatenate([Q[-30:],Q,Q[:30]]); s=cv2.GaussianBlur(q3,(1,0),sigmaX=.01,sigmaY=4)[30:-30] if False else np.stack([cv2.GaussianBlur(q3[...,c],(0,0),sigmaX=.6,sigmaY=5)[30:-30] for c in range(3)],-1); w=np.clip((rr-.45)/.2,0,1)[None,:,None]; Q=Q*(1-w)+s*w
    if j==0: Q=Q*(1+ (np.clip((rr-.72)/.14,0,1)[None,:]*right[:,None])[...,None]*np.array([.42,.42,.24]))   # Randlicht: Mittelung über die Bilder dämpft es
    else: Q=Q*(1+(np.clip((rr-.6)/.2,0,1)[None,:]*right[:,None])[...,None]*.35)
    Qp=np.concatenate([Q,Q[:1]]); a=((phi%(2*np.pi))/(2*np.pi)*NA).astype(np.float32); r=np.clip(rho*NR-.5,0,NR-1).astype(np.float32); o=cv2.remap(Qp.astype(np.float32),r,a,cv2.INTER_LINEAR); t=np.clip(rho*4,0,1)[...,None]; o=o*t+m*(1-t); out.append(o)
mm=np.median(out[0][24:72,24:72].reshape(-1,3),0); out[0]=mm*np.power(np.maximum(out[0],1e-4)/mm,1.08); d['mc']=np.array(out).astype(np.float32); np.savez(sys.argv[2],**d); cv2.imwrite('/tmp/mc1.png',cv2.resize((np.hstack(out)*255).clip(0,255).astype(np.uint8),None,fx=6,fy=6,interpolation=cv2.INTER_CUBIC))
