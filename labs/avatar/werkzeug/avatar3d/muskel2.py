"""Muskel-Textur: Gemini-Farbe je Bereich ohne Licht, fehlende Stellen gespiegelt bzw. mit passender Faserzeichnung"""
exec(open('muskel.py').read().split("# --- Bereiche je Netzpunkt")[0].replace('np.ones((3,3))','np.ones((11,11))')); b_=np.load('w/mbereich.npz'); P_=b_['P'].copy()
# Hüfte seitlich: kleine Lücke im Gesäßbereich schließen
y=X[:,1]; hu=(y>298)&(y<336)&(np.abs(X[:,0])>38)&(sum(S2@Wn[:,i] for i,n in enumerate(order) if any(a in n for a in('hand','lowerarm','index','middle','ring','pinky','thumb')))<.1); P_[hu,9]=np.minimum(P_[hu,9],P_[hu,:9].max(1)-.05)
hnd=np.clip(sum(S2@Wn[:,i] for i,n in enumerate(order) if any(a in n for a in('hand','index','middle','ring','pinky','thumb','foot','ball','head')))*2,0,1); P_[:,:9]*=(1-hnd)[:,None]; P_[:,9]+=hnd   # Hände, Füße, Kopf bleiben Haut
E=np.unique(np.sort(np.concatenate([F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,3]],F2[:,[3,0]]]),1),axis=0); Ad=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(nv,nv)).tocsr(); Lp=sp.diags(np.asarray(Ad.sum(1)).ravel())-Ad
ho=np.clip((y-222)/10,0,1)*np.clip((346-y)/8,0,1); P_=np.maximum(P_,0); P_=P_/np.maximum(P_.sum(1,keepdims=True),1e-6); hart=np.eye(10)[P_.argmax(1)]; P_=np.where((ho>.5)[:,None],hart,P_); P_=spl.splu((sp.eye(nv)+sp.diags(.8+9*ho)@Lp).tocsc()).solve(P_)   # unter der Hose glattere Grenzen
P_=P_/np.maximum(P_.sum(1,keepdims=True),1e-6)
I,Bc=texgeo(X); ok=I>=0; tt=T2[I[ok]]; b=np.c_[1-Bc[ok].sum(1),Bc[ok]].astype(np.float32); PT=(X[tt]*b[...,None]).sum(1); Nn=(N[tt]*b[...,None]).sum(1); Nn/=np.linalg.norm(Nn,axis=1,keepdims=True); Q3=(Pr[tt]*b[...,None]).sum(1).astype(np.float32); M=(P_[tt]*b[...,None]).sum(1).astype(np.float32); L=len(PT); lab=M.argmax(1); gs=np.exp(np.interp(np.clip(PT[:,1]/650*15,0,15),np.arange(16),hg[0]))
col=np.zeros((L,3),np.float32); cw=np.zeros(L,np.float32)
for j,g in enumerate(G):
    refs=[]
    for r in VB[g]:
        k=r['K']; i,px,py,n=sicht(PT,Nn,k,nmin=.15); i_=(M[i,j]>.25); i,px,py,n=i[i_],px[i_],py[i_],n[i_]; S_=r['S']; pt=cv2.GaussianBlur(cv2.erode(r['paint'].astype(np.float32),np.ones((3,3))),(0,0),1.); bd=cv2.distanceTransform((np.array(BDm[k])>.5).astype(np.uint8),cv2.DIST_L2,5)
        p=rm(pt,px,py)*np.clip((rm(bd,px,py)-2)/3,0,1); c=rm(r['tex'],px,py,S_).astype(np.float32)/255; lit=mclook(mc[0],n)*gs[i][:,None]; ll=lit@np.array([.114,.587,.299]); a=np.log(np.clip(c,.004,1))-np.log(np.clip(ll,.05,None))[:,None]   # nur Helligkeit des Lichts herausrechnen, Farbstich des Randlichts nicht
        refs.append((k,i,a,p*np.clip((n[:,2]-.15)/.6,0,1)**2)); print(g,k,'Punkte',len(i),'gedeckt',round(float((p>.5).mean()),2),'Median',np.round(np.exp(np.median(a[p>.5],0))[::-1],2))
    # Vorbilder im Grundton angleichen (Bezug: größtes)
    base=max(refs,key=lambda r:(r[3]).sum()); mb=np.median(base[2][base[3]>.2],0); num=np.zeros((L,3),np.float32); den=np.zeros(L,np.float32)
    for k,i,a,w in refs: a=a+(mb-np.median(a[w>.2],0)); w=w**3+1e-9*0; num[i]+=a*w[:,None]; den[i]+=w
    s=(lab==j)|(M[:,j]>.3); z=s&(den>1e-6)&(M[:,j]>=np.where(lab==j,0,M.max(1))); z=(lab==j)&(den>1e-6); col[z]=(num[z]/den[z][:,None]); cw[z]=den[z]**(1/3)
np.savez('w/mbereich2.npz',P=P_)
np.savez('w/mroh.npz',col=col,cw=cw,lab=lab.astype(np.int8),M=M,Q3=Q3,ok=ok)
im=np.zeros((TS,TS,3),np.float32); im[ok]=np.where((cw>.02)[:,None],np.exp(col),.15); cv2.imwrite('/tmp/mt.png',cv2.resize((im*.6*255).clip(0,255).astype(np.uint8),(1400,1400),interpolation=cv2.INTER_AREA))
for j,g in enumerate(G): s=lab==j; print(g,'Texel',s.sum(),'belegt',round(float((cw[s]>.15).mean()),2))
