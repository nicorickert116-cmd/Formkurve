"""Körpermodell MHR (Meta, Apache 2.0) ohne Zusatzpakete: Punkte zu Form- und Haltungswerten; liefert die Vorlage für die Gelenkverformung"""
import sys,torch,numpy as np; sys.path.insert(0,'/home/claude/mhr/pkg')
from mhr import MHR
torch.set_num_threads(2)
M=MHR.from_files('/home/claude/mhr/k/assets',device='cpu',lod=1); NAMEN=[str(x) for x in np.load('/home/claude/mhr/k/assets/rig.npz')['parameter_names']][:204]; PI={n:i for i,n in enumerate(NAMEN)}; FM=M.faces.numpy().astype(np.int32); GEL=[str(x) for x in np.load('/home/claude/mhr/k/assets/rig.npz')['joint_names']]
rig=np.load('/home/claude/mhr/k/assets/rig.npz'); GRENZ={int(i):(float(a),float(b)) for i,a,b in zip(rig['limit_parameter_index'],rig['limit_min'],rig['limit_max'])}
def punkte(form,param,korr=True):
    v,sk=M(form,param,None,korr); return v,sk
if __name__=='__main__':
    import cv2; from rast import rast
    def interp(A,F,I,B): t=F[np.maximum(I,0)]; w=np.stack([1-B[...,0]-B[...,1],B[...,0],B[...,1]],-1); return (A[t]*w[...,None]).sum(-2)
    def vnorm(V,F): n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); o=np.zeros_like(V); [np.add.at(o,F[:,k],n) for k in range(3)]; return o/np.maximum(np.linalg.norm(o,axis=1,keepdims=True),1e-9)
    def bild(V,th,S=3.2,box=(-60,-5,60,185)):
        a=np.radians(th); R=np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]]); P=V@R.T; q=np.c_[(P[:,0]-box[0])*S,(box[3]-P[:,1])*S,1000-P[:,2]].astype(np.float32)[None]; H,W=int((box[3]-box[1])*S),int((box[2]-box[0])*S); I,B,Z=rast(q,FM,H,W); n=interp(vnorm(P,FM),FM,I[0],B[0]); n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9; L=np.array([-.35,.6,.72]); L/=np.linalg.norm(L); return (np.nan_to_num(np.clip(n@L,0,1)*.8+.14)*235*(I[0]>=0)).clip(0,255).astype(np.uint8)
    p=torch.zeros(4,204); g=lambda n,v,i=slice(None): p.__setitem__((i,PI[n]),np.radians(v))
    with torch.no_grad():
        v,_=punkte(torch.zeros(1,45),p); print('Ruhe',v[0].min(0)[0],v[0].max(0)[0])
        for sd in 'lr':
            g(sd+'_knee_bend',100,1); g(sd+'_upleg_rz',90,1); g(sd+'_elbow_bend',95,1); g(sd+'_elbow_bend',130,2); g(sd+'_knee_bend',60,2); g(sd+'_uparm_ry',60,3)
        for ko in(True,False):
            V=punkte(torch.zeros(1,45),p,ko)[0].numpy(); r=np.vstack([np.hstack([bild(V[i],t) for i in range(4)]) for t in(0,60)]); cv2.imwrite(f'/tmp/mhr{int(ko)}.png',r)
    print({n:GRENZ.get(PI[n]) for n in NAMEN if 'knee' in n or 'elbow' in n or 'uparm' in n or 'upleg' in n})
