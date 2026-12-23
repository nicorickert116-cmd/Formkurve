"""Neue Gelenkorte, Gewichte und Haltungen der Kniebeuge in seite4/avatar.json eintragen (Netz, Haut und Hose bleiben)"""
import sys; sys.argv=['x','w/ph12.npz','w/fl12.npy']
from squat import *; from anim import N1,VOR,SF; import json,base64; from scipy.spatial.transform import Rotation as Ro
b6=lambda x:base64.b64encode(x).decode(); p='seite4/avatar.json'; J=json.load(open(p)); b=bytearray(base64.b64decode(J['body'])); nu,nv=J['nu'],J['nv']; pad=lambda n:n+3&~3; o=pad(nu*6)+pad(nu*11)+pad(nu*4)+pad(nu*11); von=np.frombuffer(bytes(b[o:o+nv*2]),'<u2'); o+=pad(nv*2)+pad(nv*4)
j=np.argsort(-Ws,1)[:,:4]; w=np.take_along_axis(Ws,j,1); w/=w.sum(1,keepdims=True); wi=np.floor(w*255); wi[:,0]+=255-wi.sum(1); a=np.frombuffer(bytes(b[o:o+nv*4]),'u1').reshape(-1,4); print('gleiche Leitknochen',(a[:,0]==j[von,0]).mean()); b[o:o+nv*4]=j[von].astype('u1').tobytes(); o+=pad(nv*4); b[o:o+nv*4]=wi[von].astype('u1').tobytes(); J['body']=b6(bytes(b))
fr=range(0,N1,2); Q=[];Op=[];hub=[]
for i in fr: s=zeit(i/SF); G,O=pose_s(s); Q.append(Ro.from_matrix(G).as_quat()); Op.append(O); hub.append(float(O[B['pelvis']][1]-ALT.pose_s(s)[1][B['pelvis']][1]))
Q=np.array(Q); Op=np.array(Op)
for i in range(1,len(Q)): f=(Q[i]*Q[i-1]).sum(1)<0; Q[i][f]*=-1
assert len(Q)==J['bilder']; J.update(bind=np.round(J0,3).ravel().tolist(),quat=b6(np.round(Q*32767).astype('<i2').tobytes()),ort=b6(Op.astype('<f4').tobytes()),hub=np.round(hub,3).tolist()); json.dump(J,open(p,'w'),separators=(',',':')); print('Hub max',max(hub),'Schritt max',np.abs(np.diff(hub)).max())
