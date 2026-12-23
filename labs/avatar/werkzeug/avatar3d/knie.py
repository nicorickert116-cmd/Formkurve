"""Form von Knie und Ellbogen aus dem gelernten Körper MHR (echte Scans): Beuge, Wadenansatz und Kniekehle wie beim Menschen; der Rest des Glieds bleibt, wie ihn das Weichgewebe liefert"""
from gelenk import *
def uebertragen(name,a,ks,X):
    """MHR-Oberfläche je Haltung ohne Nachrücken der starren Bereiche auf das Netz der Stufe übertragen"""
    g=np.load(f'w/gelenk_{name}.npz'); I,gw=binden(MITTE[a],VR[a]); out={}
    with torch.no_grad(): V=punkte(FO[a:a+1].repeat(len(ks),1),torch.tensor(g['q'][ks]),True)[0].numpy()*CM
    for v,k in zip(V,ks):
        R=dreh(VR[a],v); Rv=orth(np.einsum('vk,vkij->vij',gw,R[I])); Z=(gw[...,None]*(v[I]+np.einsum('vkij,vkj->vki',R[I],MITTE[a][:,None]-VR[a][I]))).sum(1)
        A=MITTE[a]; Z=gl(Z,3)+np.einsum('vij,vj->vi',orth(gl(Rv.reshape(-1,9),3)),A-gl(A,3)); out[k]=beuge(Z,g['O'][k])
    return out
def anteil(sd,was):
    """wo die MHR-Form gilt: rund ums Gelenk, zu den Gliedmitten hin weich aus"""
    p,q,r=(J0[B[n+sd]] for n in(('thigh_','calf_','foot_') if was=='knie' else ('upperarm_','lowerarm_','hand_'))); L1,L2=np.linalg.norm(q-p),np.linalg.norm(r-q); t1=((X0-p)@(q-p))/L1**2; t2=((X0-q)@(r-q))/L2**2; s=np.sign(X0[:,0])==(1 if sd=='l' else -1)
    if was=='knie': w=st(.62,.80,t1)*st(.80,.50,t2)*(LX>.5)
    else: w=st(.60,.80,t1)*st(.50,.28,t2)*(AX>.5)
    return gl(w*s,4)
if __name__=='__main__':
    import sys
    from gschau import *; import cv2
    r=[]
    for z in "pullup:7:0:lowerarm_l:55:200/110/20 pullup:4:0:lowerarm_l:55:200/110/20 bench:6:0:lowerarm_l:60:60/100/180 squat:7:3:calf_l:75:90/300/20".split():
        n,k,a,b,h,ws=z.split(':'); k,a=int(k),int(a); wa='knie' if 'calf' in b else 'ell'; g=np.load(f'w/gelenk_{n}.npz' if wa=='ell' else f'w/weich_{n}.npz'); G,O=g['G'][k],g['O'][k]; X=(ROH if n=='squat' else MITTE)[a]; Y=skin(G,O,X,Wq,mk)+np.einsum('vij,vj->vi',G[HB],g['C'][a,k]); Z=uebertragen(n,a,[k],X)[k]; w=(anteil('l',wa)+anteil('r',wa))[:,None]; M=skin(G,O,X,Wq,mk)*(1-w)+Z*w if wa=='ell' else Y*(1-w)+Z*w
        r.append(np.hstack([kam(q,T2,float(x),O[B[b]],float(h),330) for q in(Y,M) for x in ws.split('/')]))
    r=np.vstack(r); f=min(1,2000/r.shape[1]); cv2.imwrite('/tmp/b.png',cv2.resize(r,None,fx=f,fy=f,interpolation=cv2.INTER_AREA))
