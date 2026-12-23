"""Knie und Ellbogen als Weichgewebe um feste Knochen: Oberschenkel-, Schienbein-, Oberarmknochen, Elle, Kniescheibe. Das eigene Netz des Avatars (jede Körperstufe) wird mit einem
Tetraedergitter gefüllt, die Knochen gehen in die Haltung, Haut und Muskeln folgen formtreu und raumtreu; in der Beuge liegen die Flächen aneinander. Schulter und Achsel führt gelenk.py.  -> w/weich_<übung>.npz"""
import ctypes,scipy.sparse as sps,scipy.sparse.linalg as spl,trimesh
from gelenk import *; from squat import ACHSE
_F=ctypes.CDLL('/home/claude/m3d/libfem.so'); pp_=lambda a:None if a is None else a.ctypes.data_as(ctypes.c_void_p); nz1=lambda v:v/np.linalg.norm(v); H_=3.6; import os; EB_=float(os.environ.get('EB','7.'))
TB=cKDTree(XP)
def nachglatt(X,Z,vi,mitte,r,n=5,hoecker=()):
    '''Gitterspuren und Zacken am Gelenk herausnehmen, Feinform bleibt'''
    V=X.copy(); V[vi]=Z; m=np.zeros(len(X)); m[vi]=1; w=(st(1.,.55,np.linalg.norm(X-mitte,axis=1)/r)*m); ro=drehung_(X,V); a=gl(V,n)+np.einsum('vij,vj->vi',orth(gl(ro.reshape(-1,9),n)),X-gl(X,n)); in_=gl((m<.5)*1.,n+1)<.02; w=w*in_; V=V+(a-V)*w[:,None]
    for p,rr,k,stark in hoecker: V=gl(V,k,(stark*np.exp(-(np.linalg.norm(X-p,axis=1)/rr)**2)*in_)[:,None])      # Höcker seitlich am Gelenk nicht übertreiben
    return V[vi]
drehung_=U.drehung
def anlegen(X,Zm,x,nv_):
    '''Knoten gehen starr mit den nächsten Oberflächenpunkten der Vorlage mit'''
    ro=orth(gl(drehung_(X,Zm).reshape(-1,9),8)); d=x[:,None]-X[nv_]; g=1/(np.linalg.norm(d,axis=2)+1.5); g/=g.sum(1,keepdims=True); return (g[...,None]*(Zm[nv_]+np.einsum('nkij,nkj->nki',ro[nv_],d))).sum(1)
def gitter(X,reg,H_=H_,marke=None,fuge=None):
    """Tetraedergitter für den Teil des Körpers, dessen Oberfläche reg ist"""
    lo_=X[reg].min(0)-H_*1.5; n=np.ceil((X[reg].max(0)+H_*1.5-lo_)/H_).astype(int); I=np.stack(np.meshgrid(*[np.arange(k) for k in n],indexing='ij'),-1).reshape(-1,3); c=lo_+(I+.5)*H_; d,j_=cKDTree(X).query(c,workers=2); ok=reg[j_]&(d<60); k=np.nonzero(ok)[0]; me=trimesh.Trimesh(X,T2,process=False); innen=np.zeros(len(c),bool); innen[k]=me.contains(c[k])
    key=lambda I:I[:,0]*n[1]*n[2]+I[:,1]*n[2]+I[:,2]; cv=np.floor((X[reg]-lo_)/H_).astype(int); innen[key(cv)]=True; I=I[innen]; P=np.array([[0,0,0],[1,0,0],[0,1,0],[1,1,0],[0,0,1],[1,0,1],[0,1,1],[1,1,1]]); N=n+1; kn=(I[:,None]+P); kn=kn[...,0]*N[1]*N[2]+kn[...,1]*N[2]+kn[...,2]; ge=(I.sum(1)%2)==0
    if marke is not None:                                               # Arm und Rumpf nur im Inneren verbunden: im Spalt der Achsel bekommen beide eigene Knoten
        c2=lo_+(I+.5)*H_; dd,nn_=cKDTree(X).query(c2,workers=2); ma=marke[nn_].astype(int); vk={}; [vk.__setitem__(int(a),int(m)) for a,m in zip(key(cv),marke[reg])]; ma=np.array([vk.get(int(a),m) for a,m in zip(key(I),ma)]); uk=np.unique(kn); xk=lo_+np.stack([uk//(N[1]*N[2]),(uk//N[2])%N[1],uk%N[2]],1)*H_; tief=np.zeros(len(uk),bool); dk=cKDTree(X).query(xk,workers=2)[0]; fr_=fuge(xk); tief[fr_]=me.contains(xk[fr_])&(dk[fr_]>H_*.9); tief|=~fr_; tm=dict(zip(uk.tolist(),tief.tolist())); T_f=np.array([[tm[int(a)] for a in r_] for r_ in kn]); gross=int(N[0]*N[1]*N[2]); kn=np.where(T_f,kn,kn+(ma[:,None]*gross))
    else: gross=None
    A5=np.array([[0,1,2,4],[3,2,1,7],[5,4,7,1],[6,7,4,2],[1,2,4,7]]); B5=np.array([[1,0,5,3],[2,3,6,0],[4,5,0,6],[7,6,3,5],[0,3,6,5]]); T=np.where(ge[:,None,None],kn[:,A5],kn[:,B5]); T=T.reshape(-1,4); u,inv=np.unique(T,return_inverse=True); T=inv.reshape(-1,4).astype(np.int32); u=u if gross is None else u%gross; x=lo_+np.stack([u//(N[1]*N[2]),(u//N[2])%N[1],u%N[2]],1)*H_
    D=np.stack([x[T[:,k]]-x[T[:,0]] for k in(1,2,3)],2); de=np.linalg.det(D); f=de<0; T[f]=T[f][:,[0,2,1,3]]; D=np.stack([x[T[:,k]]-x[T[:,0]] for k in(1,2,3)],2); iD=np.linalg.inv(D); V=np.abs(np.linalg.det(D))/6; G=np.concatenate([-iD.sum(1,keepdims=True),iD],1)      # Zeilen: Ableitung je Ansatzfunktion
    # Oberfläche einbetten
    ci={int(a):i for i,a in enumerate(key(I))}; vi=np.nonzero(reg)[0]; z=np.array([ci[int(a)] for a in key(cv)]); best=np.full(len(vi),-9.); tet=np.zeros(len(vi),int); ba=np.zeros((len(vi),4))
    for q in range(5): e=z*5+q; b3=np.einsum('vij,vj->vi',iD[e],X[vi]-x[T[e,0]]); b=np.c_[1-b3.sum(1),b3]; m=b.min(1); w_=m>best; best[w_]=m[w_]; tet[w_]=e[w_]; ba[w_]=b[w_]
    return dict(x=x,T=np.ascontiguousarray(T),G=np.ascontiguousarray(G),V=V,vi=vi,tet=tet,ba=ba)
def loese(g,anh,start,kv=4.,n=220,koll=(),S=None,tot=None,rho=.985):
    """anh: [(Knoten, Ziel, Gewicht)] fest gezogene Knoten; koll: [(Knoten, Funktion Lage->nächste erlaubte Lage, Gewicht)]"""
    x0,T,G,V=g['x'],g['T'],g['G'],g['V']; N=len(x0); w=V/H_*(1. if tot is None else tot); w=np.ascontiguousarray(w); r=np.repeat(T,4,1).ravel(); c=np.tile(T,(1,4)).ravel(); val=(np.einsum('eai,ebi->eab',G,G)*(w*(1+kv))[:,None,None]).ravel(); dg=np.full(N,1e-6); b0=1e-6*start
    for k,z,wt in anh: wt=np.broadcast_to(wt,len(k)); np.add.at(dg,k,wt); np.add.at(b0,k,z*wt[:,None])
    for k,f,wt in koll: np.add.at(dg,k,wt)
    A=sps.coo_matrix((val,(r,c)),shape=(N,N)).tocsc()+sps.diags(dg).tocsc(); lu=spl.splu(A,permc_spec='MMD_AT_PLUS_A',options=dict(SymmetricMode=True)); x=np.ascontiguousarray(start.copy()); q=np.tile([1.,0,0,0],(len(T),1)); S=None if S is None else np.ascontiguousarray(S); det=np.zeros(len(T)); xa=x.copy(); om=1.
    for it in range(n):
        b=b0.copy(); _F.schritt(len(T),pp_(T),pp_(G),pp_(w),ctypes.c_double(kv),pp_(S),pp_(x),pp_(q),pp_(b),pp_(det))
        for k,f,wt in koll: np.add.at(b,k,f(x[k])*wt)
        y_=lu.solve(b); om=1. if it<12 else (2/(2-rho*rho) if it==12 else 4/(4-rho*rho*om)); xn=om*(.9*(y_-x)+x-xa)+xa if it>=12 else y_; d=np.abs(xn-x).max(); xa=x; x=np.ascontiguousarray(xn)
        if d<.004: break
        if d>60: x=np.ascontiguousarray(y_); xa=x; om=1.
    return x,det,it,d
def kugelstoss(m,R): 
    def f(x): d=x-m; r=np.linalg.norm(d,axis=1,keepdims=True); return np.where(r<R,m+d*R/np.maximum(r,1e-6),x)
    return f
def ebene(o,nr,sg):
    def f(x): a=(x-o)@nr*sg; return x+np.outer(np.maximum(.25-a,0)*sg,nr)
    return f
def drehw(v,ax,a): c,s=np.cos(a),np.sin(a); return v*c+np.cross(ax,v)*s+ax*(ax@v)*(1-c)
def vorn(X,k,p,d,quer,breite,laengs,hoehe):
    """Hautpunkt am weitesten in Richtung d nahe der Höhe p"""
    q=X-p; m=k&(np.abs(q@quer)<breite)&(np.abs(q@laengs)<hoehe); i=np.nonzero(m)[0]; return X[i[(q[i]@d).argmax()]] if len(i) else p
def knochen_knie(X,sd):
    a,b,c=(J0[B[n+sd]] for n in('thigh_','calf_','foot_')); u,l=nz1(b-a),nz1(c-b); fr=np.array([np.sin(np.radians(4))*(1 if sd=='l' else -1),0,np.cos(np.radians(4))]); f=nz1(fr-u*(fr@u)); h=np.cross(u,f); k=(LX>.5)&(np.sign(X0[:,0])==(1 if sd=='l' else -1)); sl=k&(np.abs((X-b)@u)<4); oh=np.clip((np.percentile((X[sl]-b)@h,3)+np.percentile((X[sl]-b)@h,97))/2,-4,4); b=b+h*oh; s=vorn(X,k,b-u*5.,f,h,5.,u,2.5); pc=s-f*4.6; return dict(a=a,b=b,c=c,u=u,l=l,f=f,h=h,reg=k,ps=s,pc=pc,tub=vorn(X,k,b+l*17.,f,h,4.,l,2.5)-f*2.)
def bein(X,sd,Gs,Os,st_x=None):
    """alle Haltungen eines Beins"""
    K=knochen_knie(X,sd); a,b,c,u,l,f,h=(K[q] for q in('a','b','c','u','l','f','h')); reg=K['reg']&(X0[:,1]<268)&(X0[:,1]>8); g=gitter(X,reg); x=g['x']; it_,ic,if_=(B[n+sd] for n in('thigh_','calf_','foot_')); nb=cKDTree(X[reg]).query(x,k=4)[1]; Wn_=Wq[np.nonzero(reg)[0][nb]].mean(1); fuss=Wn_[:,if_]+Wn_[:,B['ball_'+sd]]
    au=(b-x)@u; al=(x-b)@l; lin=lambda p,d:np.linalg.norm((x-p)-np.outer((x-p)@d,d),axis=1); ru,rl=lin(b,u),lin(b,l); oben=au>0
    fem=(ru<6.5)&(au>24)&(x[:,1]>177); tib=((rl<6.5)&(al>24)|(np.hypot((x-b)@h/1.15,((x-b)@f-2.)/.9)<9.)&(al>6)&(al<=24)|(np.linalg.norm(x-K['tub'],axis=1)<4.2))&(fuss<.3); q=x-K['pc']; pat=((q@h/7.8)**2+(q@u/7.8)**2+((q@f+.3)/3.6)**2)<1.; tib&=~pat; fem&=~pat; ta,tb_=K['pc']+u*7.2,K['tub']; tl_=np.clip(((x-ta)@(tb_-ta))/((tb_-ta)@(tb_-ta)),0,1); seh=(np.linalg.norm(x-ta-np.outer(tl_,tb_-ta),axis=1)<2.9)&~pat&~tib
    vorne=(K['pc']-b)@f; rt=max(vorne-3.4-3.,5.); tot=np.ones(len(g['T'])); mi=x[g['T']].mean(1); innen=np.zeros(len(mi),bool)
    kug=[(b+h*7.-f*1.,8.3),(b-h*7.-f*1.,8.3),(b+f*3.2-u*1.5,rt)]
    fett=b+l*5.+f*max(vorne-9.5,2.); kug_t=(fett,5.8)
    for m,R in kug: innen|=np.linalg.norm(mi-m,axis=1)<R-1.2
    innen&=~pat[g['T']].any(1); tot[innen]=.02; nahe=(np.linalg.norm(x-b,axis=1)<34)&~pat&~tib&~fem&~seh; ram=np.where(oben,st(22,52,au),st(20,44,al)); out=[]; T0=K['tub']; ap0=K['pc']+u*7.
    for G,O in zip(Gs,Os):
        F_=lambda p:(p-a)@G[it_].T+O[it_]; C_=lambda p:(p-b)@G[ic].T+O[ic]; P=skin(G,O,x,Wn_,np.zeros(len(x))); R_rel=G[it_].T@G[ic]; phi=np.degrees(np.arccos(np.clip((np.trace(R_rel)-1)/2,-1,1))); L=np.linalg.norm(ap0-T0); T1=b+R_rel@(T0-b); sg=1. if np.cross(l,R_rel@l)@h>0 else -1.; be=None
        al_=np.radians(phi*(1-.26*st(0,60,phi))); r_=K['pc']-b; be=(0,al_,b+drehw(r_*(1-.10*st(40,115,phi)),h*sg,al_))                      # Kniescheibe gleitet auf der Rolle, bleibt hinter dem Schienbein zurück
        pt=lambda p:F_(np.array([be[2]+drehw(v,h*sg,be[1]) for v in p-K['pc']])); ok_,oa,oc=O[ic],O[it_],O[if_]; d1,d2=nz1(oa-ok_),nz1(oc-ok_); m=nz1(d1+d2); n_=nz1(d1-d2); start=P.copy()
        mm=nz1(nz1(a-b)+nz1(c-b)); inn=((x-b)@f<4.); kp=np.nonzero(inn&(au>2)&(au<95)&~fem)[0]; kd=np.nonzero(inn&(al>2)&(al<95)&~tib)[0]; wk=25.
        kol=[(kp,ebene(ok_,n_,1.),wk),(kd,ebene(ok_,n_,-1.),wk)] if phi>50 else []; ns=np.nonzero(nahe)[0]; kol+=[(ns,kugelstoss(F_(m_[None])[0],R),40.) for m_,R in kug]+[(ns,kugelstoss(C_(kug_t[0][None])[0],kug_t[1]),25.)]; se=np.nonzero(seh)[0]; pa,pb=pt(ta[None])[0],C_(tb_[None])[0]; d0,d1_=nz1(tb_-ta),nz1(pb-pa); f0,f1=nz1(f-d0*(f@d0)),pt((K['pc']+f)[None])[0]-pt(K['pc'][None])[0]; f1=nz1(f1-d1_*(f1@d1_)); Rs=np.stack([d1_,f1,np.cross(d1_,f1)],1)@np.stack([d0,f0,np.cross(d0,f0)],1).T; qs=x[se]-ta-np.outer(tl_[se],tb_-ta); zs=pa+np.outer(tl_[se],pb-pa)+qs@Rs.T
        i=np.nonzero(fem)[0]; j_=np.nonzero(tib)[0]; k=np.nonzero(pat)[0]; fs=np.nonzero(fuss>.55)[0]; pr=np.nonzero(ram>0)[0]; ob=np.nonzero(x[:,1]>238)[0]
        anh=[(i,F_(x[i]),2e3),(j_,C_(x[j_]),2e3),(k,pt(x[k]),2e3),(se,zs,60.),(fs,P[fs],150.),(pr,P[pr],5.*ram[pr]),(ob,P[ob],60.)]; y_,det,it,d=loese(g,anh,start,koll=kol,tot=tot); Z=(y_[g['T'][g['tet']]]*g['ba'][...,None]).sum(1); out.append(nachglatt(X,Z,g['vi'],b,52.)); bein.info=(phi,np.degrees(be[1]),it,d,np.percentile(det[~innen],[1,50,99]).round(2),len(x))
    return g['vi'],np.array(out)
def arm_(X,sd,Gs,Os,Zs):
    """alle Haltungen eines Arms; Zs: Oberfläche nach gelenk.py (führt Schulterseite)"""
    a,b,c=(J0[B[n+sd]] for n in('upperarm_','lowerarm_','hand_')); u,l=nz1(b-a),nz1(c-b); h=ACHSE[sd]; m0=nz1(nz1(a-b)+nz1(c-b)); m0=nz1(m0-h*(m0@h)); seite_=np.sign(X0[:,0])==(1 if sd=='l' else -1); Lu,Ll=np.linalg.norm(b-a),np.linalg.norm(c-b); tu=(X-a)@u/Lu; tl=(X-b)@l/Ll; reg=(AX>.5)&seite_&(tu>.08)&(tl<1.12); g=gitter(X,reg); x=g['x']; ri=np.nonzero(reg)[0]; nb=cKDTree(X[ri]).query(x,k=4)[1]; nv_=ri[nb]; Wn_=Wq[nv_].mean(1); iu,il,ih=(B[n+sd] for n in('upperarm_','lowerarm_','hand_')); handw_=sum(Wn_[:,i] for i,q in enumerate(order) if q.endswith('_'+sd) and any(k in q for k in('hand','index','middle','ring','pinky','thumb')))
    au=(b-x)@u; al=(x-b)@l; lin=lambda p,d:np.linalg.norm((x-p)-np.outer((x-p)@d,d),axis=1); ru,rl=lin(b,u),lin(b,l); tx=1-au/Lu; q=x-b; kq=reg&(np.linalg.norm(X-b,axis=1)<30); br=np.percentile(np.abs((X[kq&(np.abs((X-b)@nz1(u+l))<4)]-b)@h),90); sl=kq&(np.abs((X-b)@nz1(u+l))<4); oh=np.clip((np.percentile((X[sl]-b)@h,3)+np.percentile((X[sl]-b)@h,97))/2,-6,6); hb=(np.percentile((X[sl]-b)@h,97)-np.percentile((X[sl]-b)@h,3))/2; eb=min(EB_,.5*hb)
    hum=(ru<3.8)&(au>9)&(tx>.30)|((((q@h-oh)/eb)**2+(q@nz1(u+l)/4.4)**2+((q@m0-.3)/4.)**2)<1.); ps=vorn(X,kq,b+h*oh*.5,-m0,h,5.,nz1(u+l),6.); ole=(np.linalg.norm(x-(ps+m0*3.6),axis=1)<4.4)&~hum; fuss_=b-m0*2.5; ell=(np.linalg.norm((x-fuss_)-np.outer((x-fuss_)@l,l),axis=1)<3.)&(al>8)&(al<.62*Ll)&~hum; ulna=ole
    ram=np.where((au>0)&(au>-al),st(13,34,au)*st(.22,.36,tx),st(13,36,al)); sch=st(.36,.14,tx); out=[]; LB=lambda G,O,V,W:skin(G,O,V,W,np.zeros(len(V)))
    for G,O,Zm in zip(Gs,Os,Zs):
        Hu=lambda p:(p-a)@G[iu].T+O[iu]; Un=lambda p:(p-b)@G[il].T+O[il]; P=LB(G,O,x,Wn_); hm=(au>0)&(au>-al); P[hm]=Hu(x[hm]); Ps=anlegen(X,Zm,x,nv_); ok_,oa,oc=O[il],O[iu],O[ih]; d1,d2=nz1(oa-ok_),nz1(oc-ok_); n_=nz1(d1-d2); phi=180-np.degrees(np.arccos(d1@d2)); inn=(q@m0>-2.)
        kp=np.nonzero(inn&(au>1.5)&(au<70)&~hum)[0]; kd=np.nonzero(inn&(al>1.5)&(al<70)&~ulna&~ell)[0]; kol=[(kp,ebene(ok_,n_,1.),25.),(kd,ebene(ok_,n_,-1.),25.)] if phi>60 else []
        i=np.nonzero(hum)[0]; j_=np.nonzero(ulna)[0]; e_=np.nonzero(ell)[0]; hd=np.nonzero(handw_>.55)[0]; pr=np.nonzero(ram>0)[0]; sc=np.nonzero(sch>0)[0]; start=P*(1-sch[:,None])+Ps*sch[:,None]
        # angespannter Beuger: Muskelbauch kürzer und dicker
        anh=[(i,Hu(x[i]),2e3),(j_,Un(x[j_]),2e3),(e_,P[e_],2e2),(hd,P[hd],150.),(pr,P[pr],5.*ram[pr]),(sc,Ps[sc],50.*sch[sc])]; y_,det,it,d=loese(g,anh,start,koll=kol); out.append(nachglatt(X,(y_[g['T'][g['tet']]]*g['ba'][...,None]).sum(1),g['vi'],b,44.,8,[(b+h*(oh+q_*hb),15.,22,.8*st(35,95,phi)) for q_ in(-1,1)])); arm_.info=(phi,it,d,np.percentile(det,[1,50,99]).round(2),len(x),round(br,1))
    return g['vi'],np.array(out)

def schulter(X,sd,Gs,Os,Zs,h_=4.3):
    """Schulter mit Achsel, Brust- und Rückenansatz bis zur Mitte des Oberarms; Zs: Oberfläche nach gelenk.py als sanfter Wegweiser"""
    a,b=(J0[B[n+sd]] for n in('upperarm_','lowerarm_')); u=nz1(b-a); Lu=np.linalg.norm(b-a); sx=1 if sd=='l' else -1; seite_=np.sign(X0[:,0])==sx; tu=(X-a)@u/Lu; d_s=np.linalg.norm((X-a)*[1,.85,1],axis=1); armv=AX>.5; reg=seite_&((armv&(tu<.80))|(~armv&(d_s<88)&(kopf<.2)&(np.abs(X0[:,0])>6))); ed=E_[armv[E_[:,0]]!=armv[E_[:,1]]]; rnd=cKDTree(X[ed].mean(1)); g=gitter(X,reg,h_,armv,lambda p:(p[:,1]<a[1]-10.)&(np.linalg.norm(p-a,axis=1)<150)&(rnd.query(p)[0]>9.)); x=g['x']; ri=np.nonzero(reg)[0]; iu,ic=B['upperarm_'+sd],B['clavicle_'+sd]
    # Zuordnung der Knoten zur Oberfläche: nur zum eigenen Teil (Arm oder Rumpf)
    eig=np.zeros(len(x)); cnt=np.zeros(len(x)); tv=np.zeros(len(x)); np.add.at(cnt,g['T'][g['tet']].ravel(),1); np.add.at(tv,g['T'][g['tet']].ravel(),np.repeat(armv[g['vi']]*1.,4)); teil=np.where(cnt>0,tv/np.maximum(cnt,1),-1); da,ia=cKDTree(X[ri[armv[ri]]]).query(x,k=5); dr,ir=cKDTree(X[ri[~armv[ri]]]).query(x,k=5); nimm=np.where(teil>=0,teil>.5,da[:,0]<dr[:,0]); nv_=np.where(nimm[:,None],ri[armv[ri]][ia],ri[~armv[ri]][ir]); nr=rnd.query(x)[0]<14.; nv_[nr]=ri[cKDTree(X[ri]).query(x[nr],k=5)[1]]; dd=np.where(nimm,da[:,0],dr[:,0]); Wn_=Wq[nv_].mean(1)
    ax=(x-a)@u/Lu; r_=np.linalg.norm((x-a)-np.outer((x-a)@u,u),axis=1); ds=np.linalg.norm((x-a)*[1,.85,1],axis=1); hum=((r_<4.6)&(ax>.05)&(ax<.9))|(np.linalg.norm(x-a,axis=1)<6.2); oben=np.clip(ax,0,1); fern=st(46,82,ds)*(~nimm); rarm=nimm*st(.34,.62,ax); haut=(dd<h_*1.3); nah_=np.where(nimm,1-st(.30,.52,ax),1.)
    out=[]; LB=lambda G,O,V,W:skin(G,O,V,W,np.zeros(len(V)))
    for G,O,Zm in zip(Gs,Os,Zs):
        Hu=lambda p:(p-a)@G[iu].T+O[iu]; Ps=anlegen(X,Zm,x,nv_); P=np.where(rarm[:,None]>.5,Hu(x),Ps); start=Ps*(1-rarm[:,None])+Hu(x)*rarm[:,None]
        i=np.nonzero(hum)[0]; fe=np.nonzero(fern>0)[0]; ra=np.nonzero(rarm>0)[0]; ha=np.nonzero(haut&(fern<1)&(nah_>0)&~hum)[0]
        anh=[(i,Hu(x[i]),2e3),(fe,Ps[fe],60.*fern[fe]**2),(ra,Hu(x[ra]),12.*rarm[ra]),(ha,Ps[ha],WEG_*nah_[ha])]; y_,det,it,d=loese(g,anh,start,n=200,rho=.95); Z=(y_[g['T'][g['tet']]]*g['ba'][...,None]).sum(1); out.append(nachglatt(X,Z,g['vi'],a,75.,8)); schulter.info=(it,d,np.percentile(det,[1,50,99]).round(2),len(x))
    gew=np.where(armv[g['vi']],st(.72,.5,tu[g['vi']]),st(84,62,d_s[g['vi']])); return g['vi'],np.array(out),gew
WEG_=float(os.environ.get('WEG','1.6'))
BUS=np.max([np.exp(-(np.linalg.norm(X0-(J0[B['upperarm_'+q]]+np.array([(-6,6)[q=='r'],-14,0])),axis=1)/58)**4) for q in 'lr'],0)
