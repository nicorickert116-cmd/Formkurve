"""Zeichnung für Nacken und Unterarme im Stil der übrigen Muskeln, dazu die vorhandene Textur -> w/mfertig4.npz, seite4/muskel.webp"""
import sys; sys.argv=['x','w/ph12.npz','w/fl12.npy']
from squat import *; from tex import texgeo,TS; import cv2; from scipy.ndimage import map_coordinates,distance_transform_edt
P=np.load('w/mbereich3.npz')['P']; F=np.load('w/mfertig.npz'); img=F['img'].astype(np.float32); I,Bc=texgeo(X0); ok=I>=0; tt=T2[I[ok]]; b=np.c_[1-Bc[ok].sum(1),Bc[ok]].astype(np.float32); Q=(X0[tt]*b[...,None]).sum(1).astype(np.float32); M=(P[tt]*b[...,None]).sum(1); alt=np.load('w/mbereich2.npz')['P']; Ma=(alt[tt]*b[...,None]).sum(1); L=len(Q)
rg=np.random.default_rng(3).random((64,64,64)).astype(np.float32); f3=lambda p:map_coordinates(rg,(p%64).T.astype(np.float32),order=1,mode='grid-wrap')-.5; st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); ton=np.log(np.array([.50,.60,1.62],np.float32)); hl=np.zeros(L,np.float32); seh=np.zeros(L,np.float32)
out=np.log(np.maximum(img[ok],1e-3))
# Unterarm: Muskelstränge vom Ellbogen, die zum Handgelenk in helle Sehnen übergehen
for s,sx in(('l',1),('r',-1)):
    k=np.nonzero((M[:,10]>.02)&(Q[:,0]*sx>0))[0]; a,e_=J0[B['lowerarm_'+s]],J0[B['hand_'+s]]; Ln=np.linalg.norm(e_-a); u=(e_-a)/Ln; q=Q[k]-a; l=q@u; t=l/Ln; m=np.array([sx,1,1.]); e1=np.array([0,0,1.]); e1=e1-u*(u@e1); e1/=np.linalg.norm(e1); e2=np.cross(u,e1)*sx; r_=q-l[:,None]*u; ph=np.arctan2(r_@e2,r_@e1); r=np.hypot(r_@e1,r_@e2)
    gr=np.array([-3.14159,-2.45,-1.72,-1.15,-.42,.36,.98,1.62,2.42]); n0=len(gr); ph2=ph+.75*(t-.35)+.07*np.sin(5*t+1.7*ph)+.05*np.sin(11*t+3*ph+1); ph2=(ph2+np.pi)%(2*np.pi)-np.pi; i=np.clip(np.searchsorted(gr,ph2,side='right')-1,0,n0-1); lo=gr[i]; hi=np.r_[gr[1:],np.pi][i]; w0=hi-lo; fr=(ph2-lo)/w0; ung=np.array([.2,.9,.45,.05,.7,1.,.3,.8,.55])[i]
    ende=.50+.20*ung; zu=st(ende-.24,ende+.10,t); halb=.5*(1-.70*zu); m_=.5+.10*np.sin(4*t+i); ab=(halb-np.abs(fr-m_))*w0*r      # Muskelbauch läuft spitz in die Sehne aus; ab: px bis zum Rand des Strangs
    innen=st(-.5,.6,ab); fur=np.exp(-((ab+.1)/.75)**2)*.42*(.6+.4*ung)+np.exp(-((ab-2.6)/1.5)**2)*-.10; run=np.clip(ab/np.maximum(halb*w0*r,1),0,1); bauch=np.sqrt(np.maximum(1-(1-run)**2,0))-.62
    p=np.c_[ph2*r*.62+.9*run*np.sign(fr-m_),l*.045,r*.2+i*5.7]; q2=np.c_[ph2*r*.27+9,l*.03,i*3.1]; fz=f3(p)*.6+f3(q2)*.55+f3(np.c_[ph2*r*1.25,l*.08,i*2.])*.22
    se=st(ende-.10,ende+.12,t)*innen*np.exp(-((1-run)/.75)**2); tief_=1-innen
    hl[k]=np.where(innen>.5,bauch*.20,-.30)*1.-fur+fz*.66+.26*se-.10*st(.12,0,t); seh[k]=se*.62+.12*st(.76,.95,t)
# Nacken: Fasern laufen vom Nackenband fächerförmig zur Schulterhöhe
k=np.nonzero(M[:,9]>.02)[0]; q=Q[k]; ax=np.abs(q[:,0]); A=np.array([80.,517.]); d=np.hypot(A[0]-ax,q[:,1]-A[1]); w=np.arctan2(q[:,1]-A[1],A[0]-ax); g=w*46; sd=np.sign(q[:,0])*3.7
fz=f3(np.c_[g*.72,d*.045,sd+7])*.6+f3(np.c_[g*.30+5,d*.035,sd+31])*.55+f3(np.c_[g*1.5,d*.08,sd+3])*.2; fug=sum(np.exp(-(((w-c)*np.maximum(d,14))/1.3)**2)*a for c,a in((-.10,.26),(.22,.34),(.55,.26),(.86,.2))); band=np.exp(-(ax/2.0)**2)*st(505,530,q[:,1])
hn=fz*.78-fug+.10*np.sin(np.clip((w+.35)/1.4,0,1)*np.pi)-.05; hn=hn-np.exp(-((ax-4.5)/2.2)**2)*.22*st(500,520,q[:,1]); hn=hn*(1-band)+.33*band
# wo Gemini den Rücken gezeichnet hat, bleibt dessen Zeichnung
al=st(.10,.42,Ma[k,1]-np.delete(Ma[k],1,1).max(1)); so=np.array([1.25,1.2,.72],np.float32); neu=ton+hn[:,None]*so+band[:,None]*np.array([.42,.34,.0])
a_=(M[k,9]>.02); out[k]=np.where(a_[:,None],out[k]*al[:,None]+neu*(1-al[:,None]),out[k])
k=np.nonzero((M[:,10]>.02)&(M[:,10]>=M[:,:9].max(1)))[0]; out[k]=ton+hl[k][:,None]*so+seh[k][:,None]*np.array([.46,.40,.03])
im=np.zeros((TS,TS,3),np.float32); im[ok]=np.exp(out); neu_=np.zeros((TS,TS),bool); neu_[ok]=(M[:,:11].max(1)>.02); ii=distance_transform_edt(~neu_,return_distances=False,return_indices=True); im=im[ii[0],ii[1]]
import os; os.makedirs('seite4',exist_ok=True); cv2.imwrite('seite4/muskel.webp',(im*.42*255).clip(0,255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,90]); np.savez('w/mfertig4.npz',img=im.astype(np.float16)); print(os.path.getsize('seite4/muskel.webp'))
# Ansicht
o=[]; N=vnorm(X0,T2)
for th,box,S in((0,(40,60,392,400),3),(90,(100,60,330,400),3),(180,(40,60,392,400),3),(35,(40,60,392,400),3)):
    a=np.radians(th); V=proj_np(X0,np.array([a]),np.zeros((1,2))).copy(); V[...,0]=(V[...,0]-box[0])*S; V[...,1]=(V[...,1]-box[1])*S; Ir,Br,Z=rast(V,T2,int((box[3]-box[1])*S),int((box[2]-box[0])*S)); Ir,Br=Ir[0],Br[0]; uv=interp(VT2,TU2,Ir,Br); c=cv2.remap(im,(uv[...,0]*TS-.5).astype(np.float32),((1-uv[...,1])*TS-.5).astype(np.float32),cv2.INTER_LINEAR); m=interp(P,T2,Ir,Br); lab=m.argmax(-1); so_=np.sort(m,-1); e=(so_[...,-1]-so_[...,-2])*.5; n=interp(N,T2,Ir,Br)@camR(a).T; sh=np.clip(n@np.array([-.35,.5,.79]),0,1)*.8+.12; inn=(lab<11)*np.clip(e/.05,0,1); im_=(c*inn[...,None]*.5+np.array([.25,.33,.45])*(1-inn[...,None])*.6)*sh[...,None]; o.append(np.where((Ir>=0)[...,None],np.nan_to_num(im_)*255,0).clip(0,255).astype(np.uint8))
r=np.hstack(o); cv2.imwrite('/tmp/b.png',cv2.resize(r,None,fx=2400/r.shape[1],fy=2400/r.shape[1],interpolation=cv2.INTER_AREA)); cv2.imwrite('/tmp/c.png',np.hstack([o[0][300:900,650:1050],o[2][180:780,250:850],o[1][300:900,150:650]]))
