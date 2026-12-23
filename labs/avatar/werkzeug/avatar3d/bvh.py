import numpy as np
from scipy.spatial.transform import Rotation as Ro
def lies(p):
    L=open(p).read().split('\n'); names=[];par=[];off=[];ch=[];st=[]; i=0; ende=False
    while not L[i].startswith('MOTION'):
        t=L[i].split()
        if t and t[0] in('ROOT','JOINT'): names.append(t[1]); par.append(st[-1] if st else -1); off.append(None); ch.append([]); cur=len(names)-1
        elif t and t[0]=='End': names.append(names[st[-1]]+'_End'); par.append(st[-1]); off.append(None); ch.append([]); cur=len(names)-1
        elif t and t[0]=='{': st.append(cur)
        elif t and t[0]=='}': st.pop()
        elif t and t[0]=='OFFSET': off[cur]=[float(x) for x in t[1:4]]
        elif t and t[0]=='CHANNELS': ch[cur]=t[2:]
        i+=1
    n=int(L[i+1].split()[1]); dt=float(L[i+2].split()[2]); D=np.array([[float(x) for x in l.split()] for l in L[i+3:i+3+n] if l.strip()]); off=np.array(off); F=len(D); R=np.zeros((F,len(names),3,3)); P=np.zeros((F,len(names),3)); k=0
    for j in range(len(names)):
        c=ch[j]; q=np.tile(np.eye(3),(F,1,1)); t=np.tile(off[j],(F,1))
        if c:
            v=D[:,k:k+len(c)]; k+=len(c); rot=[(x[0],v[:,m]) for m,x in enumerate(c) if 'rotation' in x]; q=Ro.from_euler(''.join(a for a,_ in rot),np.stack([b for _,b in rot],1),degrees=True).as_matrix(); pos=[v[:,m] for m,x in enumerate(c) if 'position' in x]
            if pos: t=np.stack(pos,1)
        if par[j]<0: R[:,j]=q; P[:,j]=t
        else: R[:,j]=R[:,par[j]]@q; P[:,j]=P[:,par[j]]+np.einsum('fij,fj->fi',R[:,par[j]],t)
    return dict(n=names,par=par,off=off,R=R,P=P,dt=dt)
