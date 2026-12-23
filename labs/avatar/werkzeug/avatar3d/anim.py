"""Körperpunkte je Simulationsbild (60/s) und Hose als mitgeführte Vorlage"""
from squat import *
SF=60; h=np.load('w/hose.npz'); P,Tg,Wg=h['P'],h['T'],h['W']; N1=int(round(DAUER*SF)); VOR=45
def folge():
    s=[0.]*VOR+[zeit(i/SF) for i in range(2*N1+1)]; return np.array(s)
if __name__=='__main__':
    s=folge(); hands=sum(Ws[:,B[n]] for n in order if any(k in n for k in('hand','index','middle','ring','pinky','thumb','lowerarm','upperarm')))
    keep=(X0[T2][:,:,1].mean(1)>110)&(X0[T2][:,:,1].mean(1)<440)&(hands[T2].max(1)<.05); u,inv=np.unique(T2[keep],return_inverse=True); Tb=inv.reshape(-1,3)
    cache={}; Yb=[]; Yg=[]; tP=None
    for a in s:
        k=round(a,5)
        if k not in cache: G,O=pose_s(a); cache[k]=(skin(G,O,X0[u],Ws[u]).astype(np.float32),skin(G,O,P,Wg).astype(np.float32))
        Yb.append(cache[k][0]); Yg.append(cache[k][1])
    np.savez('w/anim.npz',Yb=np.array(Yb),Yg=np.array(Yg),Tb=Tb,Tg=Tg,s=s,P=P,ub=u); print(np.array(Yb).shape,np.array(Yg).shape,len(Tb))
