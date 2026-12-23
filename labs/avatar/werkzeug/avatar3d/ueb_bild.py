import sys; was,out=sys.argv[1:3]; ss=[float(a) for a in sys.argv[3].split(',')]; ws=[float(a) for a in sys.argv[4].split(',')]; box=[int(a) for a in sys.argv[5].split(',')] if len(sys.argv)>5 else None; stu=sys.argv[6] if len(sys.argv)>6 else '2'; SK=float(sys.argv[7]) if len(sys.argv)>7 else 2; sys.argv=['x','w/ph12.npz','w/fl12.npy']
from uebung import *; import cv2
X=X0+np.load('w/stufen.npz')['D'+stu]; R=[]; fu=bank if was=='bank' else zug; KO=[ausgleich(*fu(a)[:2])[0] for a in(0,.5,1)]; KOR=lambda s:KO[0]*(1-2*s)+KO[1]*2*s if s<.5 else KO[1]*(2-2*s)+KO[2]*(2*s-1)
for s in ss:
    G,O,P_,inf=(bank if was=='bank' else zug)(s); Y=mit(G,O,X,KOR(s)); ex_=[stab(P_-[250,0,0],P_+[250,0,0],5.)]
    if was=='bank': ex_+=[stab(P_+[sx*205,0,0],P_+[sx*222,0,0],56,40) for sx in(1,-1)]; z0,z1=O[B['head']][2]-60,O[B['thigh_l']][2]+30; v=np.array([[x,y,z] for x in(-50,50) for y in(135,157) for z in(z0,z1)],float); t=np.array([[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],[2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]]); ex_.append((v,t))
    print(s,{k:(round(float(v[0]),0),round(float(v[1]),3)) for k,v in inf.items()},'min y',Y[:,1].min().round(1))
    R.append(np.hstack([bildchen(Y,ex_,np.radians(a),box or ([-60,250,500,720] if was=='bank' else [20,-200,420,700]),SK) for a in ws]))
r=np.vstack(R); f=min(1,2400/r.shape[1]); cv2.imwrite(out,cv2.resize(r,None,fx=f,fy=f,interpolation=cv2.INTER_AREA)); print(r.shape)
