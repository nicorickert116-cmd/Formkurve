"""Alles für die Seite klein packen: liest seite4/*.json (Ergebnis der Rechenkette) und die Bewegungen (mensch.py, takt.py) -> seite5/v12/koerper.json, uebung.json
Netzdaten werden aus Nachbarpunkten vorhergesagt, nur der Rest wird gespeichert (deflate, als Text). Genauigkeit: hundertstel Pixel"""
import sys; sys.argv=['x']; import json,base64,zlib,os,shutil
from netzpack import *; from mensch import *; import takt; from uebung import bank,zug,BANK,ZUG; import uebung as U
ZIEL=os.environ.get('SEITE','seite6')+'/'+(os.environ.get('VER','v13'))+'/'; os.makedirs(ZIEL,exist_ok=True)
J=json.load(open('seite4/avatar.json')); D=json.load(open('seite4/stufen.json')); UE=json.load(open('seite4/uebung.json')); nu,nv,nt,hn,ht=(J[k] for k in('nu','nv','nt','hn','ht')); b64=lambda s:base64.b64decode(s); arr=lambda s,t:np.frombuffer(b64(s),t)
class Leser:
    def __init__(s,b): s.b,s.o=b64(b),0
    def __call__(s,t,n): a=np.frombuffer(s.b,t,n,s.o); s.o+=a.nbytes+3&~3; return a
r=Leser(J['body']); q16=r('<u2',nu*3).reshape(-1,3); gm=r('u1',nu*11).reshape(nu,-1); fl_=r('u1',nu*4).reshape(nu,-1); feld=r('u1',nu*11).reshape(nu,-1); von=r('<u2',nv); uv=r('<u2',nv*2).reshape(-1,2); ski=r('u1',nv*4).reshape(-1,4); wgt=r('u1',nv*4).reshape(-1,4); idx=r('<u2',nt*3).reshape(-1,3); tri=von[idx].astype(np.int32)
h=Leser(J['hose']); K,K16,KS,KS16=(J[k] for k in('K','K16','KS','KS16')); hr=h('<f4',hn*3).reshape(-1,3); hz=h('<f4',hn*4).reshape(-1,4); hgm=h('u1',hn*11).reshape(hn,-1); hnah=h('<u2',hn*3).reshape(-1,3); hi=h('<u2',ht*3).reshape(-1,3); hm=h('<f4',hn*3).reshape(-1,3); hc=h('<i2',hn*3*K16).reshape(K16,hn,3); hd=h('i1',hn*3*(K-K16)).reshape(-1,hn,3); hao=h('u1',hn*2).reshape(-1,2)
PL=dict(netz=plan(tri,nu),hose=plan(hi.astype(np.int32),hn)); N_={'netz':nu,'hose':hn}
PRUEF=[]
class Paket:
    """art: n = auf dem Netz vorhergesagt, f = nur in Netzreihenfolge, d = Unterschied zur Zeile davor, r = roh; typ i4/u1/i2.. ist die Ausgabe"""
    def __init__(s): s.liste=[]; s.teile=[]; s.gr={}
    def __call__(s,name,A,art='r',netz='netz',typ='i2',faktor=0,fein=0):
        A=np.asarray(A); A=A.reshape(len(A),-1); 
        if fein: A=np.round(A/fein); faktor=fein
        A=A.astype(np.int64); PRUEF.append((name,A,typ,faktor)); B_=dict(n=lambda:rest(A,*PL[netz]),f=lambda:A[PL[netz][0]],d=lambda:np.diff(A,axis=0,prepend=0),r=lambda:A)[art](); z=np.where(B_<0,-2*B_-1,2*B_); m=int(z.max()) if z.size else 0; e=1 if m<256 else 2 if m<65536 else 3; t=b''.join(((z.T.ravel()>>(8*k))&255).astype('u1').tobytes() for k in range(e)); s.liste.append([name,art,netz if art in'nf' else '',len(A),A.shape[1],e,typ,faktor]); s.teile.append(t); s.gr[name]=len(zlib.compress(t,6))
    def schreiben(s,datei,kopf):
        roh=b''.join(s.teile); c=zlib.compressobj(9,zlib.DEFLATED,-15,9); d=c.compress(roh)+c.flush(); json.dump(dict(kopf=kopf,liste=s.liste,n=len(roh),daten=base64.b64encode(d).decode()),open(ZIEL+datei,'w'),separators=(',',':')); print(datei,'gepackt',len(d),'roh',len(roh),sorted(((v,k) for k,v in s.gr.items()),reverse=True)[:9],flush=True)
# ---------- Körper, Hose, Stufen ----------
P_=Paket(); erst=np.full(nu,-1); erst[von[::-1]]=np.arange(nv)[::-1]; doppelt=np.nonzero(erst[von]!=np.arange(nv))[0]
P_('idx',idx.ravel()[:,None],'d',typ='u2'); P_('hi',hi.ravel()[:,None],'d',typ='u2'); P_('von',von[:,None],'d',typ='u2')
P_('q16',q16,'n',typ='u2'); P_('gm',gm,'n',typ='u1'); P_('fl',fl_,'n',typ='u1'); P_('feld',feld,'n',typ='u1'); P_('uv',uv[erst],'n',typ='u2'); P_('uv2',uv[doppelt],'d',typ='u2')
assert (ski==ski[erst[von]]).all() and (wgt==wgt[erst[von]]).all(); P_('ski',ski[erst],'f',typ='u1'); P_('wgt',wgt[erst],'f',typ='u1')
P_('hr',hr,'n','hose','f4',fein=.01); P_('hz',hz,'n','hose','f4',fein=.004); P_('hgm',hgm,'n','hose','u1'); P_('hnah',hnah,'f','hose','u2'); P_('hao',hao,'n','hose','u1')
# Hose der Kniebeuge als Formen über die Tiefe (Weg nach unten), dazu die Knochen, zu denen sie gehört
ti=np.array(J['tiefe']); u_=int(ti.argmax()); fr=[i for i in range(u_+1) if i==0 or ti[i]>ti[i-1]+1e-4]; fr=fr[:1]+fr[1:][::1]; ko=arr(J['koef'],'<f4').reshape(-1,K)[fr].astype(float); ko=ko-ko.mean(0)*0
hub=np.array(J['hub'])[fr]; Qa=arr(J['quat'],'<i2').reshape(-1,J['nb'],4)[fr]/32767.; Oa=arr(J['ort'],'<f4').reshape(-1,J['nb'],3)[fr].astype(float); Oa[:,:,1]-=hub[:,None]; drei=[J['becken'],*J['schenkel']]
P_('hm',hm,'n','hose','f4',fein=.01)
def modi(M,ko,na,netz,sch=.02):
    """Grundformen (r,n,3) mit Beiwerten (z,r): jede so fein ablegen, dass ihr größter Beitrag auf .02 Pixel genau ist"""
    M=M.astype(float); mx=np.abs(ko).max(0); q=[]; k2=[]
    for i in range(len(M)): f=sch/max(mx[i],1e-12); a=np.round(M[i]/f); g=max(np.abs(a).max()/32767,1); a=np.round(M[i]/(f*g)); q.append(a); k2.append(ko[:,i]*f*g)
    P_(na,np.concatenate(q,1),'n',netz,'i2'); return np.array(k2).T
KO=ko.copy(); KO[:,:K16]/=32767; KO[:,K16:]/=127; KO=modi(np.concatenate([hc,hd]),KO,'hc','hose',.012)
kopf=dict(J={k:J[k] for k in('becken','schenkel','nu','nv','nt','lo','hi','nb','bind','eltern','arme','hn','ht','K','KS','mcR','gain','F','beta','xc','yc','ppy')},tuch=dict(s=np.round(ti[fr],5).tolist(),koef=KO.tolist(),q=np.round(Qa[:,drei],6).tolist(),o=np.round(Oa[:,drei],3).tolist()))
mc=arr(J['mc'],'<u2').reshape(-1,4); P_('mc',mc[:,:3].reshape(-1,3),'d',typ='u2')
form=Leser(D['form']); FO_=[form('<i2',nu*3).reshape(-1,3) for _ in range(6)]
for i,(f,ds) in enumerate(zip(FO_,D['ds'])): P_(f'form{i}',f*(ds/32767),'n',typ='f4',fein=.01)
hs=Leser(D['hose']); hst=[(hs('<f4',hn*3).reshape(-1,3),hs('<i2',hn*3*KS16).reshape(KS16,hn,3),hs('i1',hn*3*(KS-KS16)).reshape(-1,hn,3)) for _ in range(5)]; hA=[hs('u1',hn*2).reshape(-1,2) for _ in range(5)]; KS_=[]
for i,(m,c1,c2) in enumerate(hst):
    P_(f'hst{i}',m,'n','hose','f4',fein=.01); k=arr(D['koef'][i],'<f4').reshape(-1,KS)[fr].astype(float); k[:,:KS16]/=32767; k[:,KS16:]/=127; KS_.append(modi(np.concatenate([c1,c2]),k,f'hsc{i}','hose',.012).tolist()); P_(f'hao{i}',hA[i].astype(int)-hao,'n','hose','i2')
P_('mcs',arr(D['mcs'],'<u2').reshape(-1,3),'d',typ='u2'); kopf['stufen']=dict(armr=D['armr'],gains=D['gains'],koef=KS_)
P_.schreiben('koerper.json',kopf)
# ---------- Übungen ----------
P_=Paket(); FINGER=[i for i,n in enumerate(order) if any(k in n for k in('index','middle','ring','pinky','thumb'))]; FEST=[i for i,n in enumerate(order) if n in('Root',) or 'foot' in n or 'ball' in n]; TRAG=[i for i in range(nb_) if i not in FINGER and i not in FEST]
def gleich(Q):
    for i in range(1,len(Q)): f=(Q[i]*Q[i-1]).sum(-1)<0; Q[i][f]*=-1
    return Q
def fk(Q,p0,nur=None):
    O=np.zeros((nb_,3)); G=Ro.from_quat(Q).as_matrix()
    for i,n in enumerate(order): O[i]=J0[i] if n=='Root' else p0 if n=='pelvis' else O[par[i]]+G[par[i]]@(J0[i]-J0[par[i]])
    return O
BK=B['pelvis']; aus={}
# Kniebeuge: ganze Schleife Bild für Bild
S_=spur(); GO=[koerper(**{k:float(v[i]) for k,v in S_.items()}) for i in range(NF)]; Q=gleich(np.array([Ro.from_matrix(g).as_quat() for g,_ in GO])); Op=np.array([o for _,o in GO]); print('Gelenkorte aus der Kette, Abweichung px',max(np.abs(fk(Q[i],Op[i,BK])-Op[i]).max() for i in range(0,NF,11)))
beug=lambda G,a,b,p,q:np.degrees(np.arccos(np.clip(nz(G[B[a]]@(J0[B[p]]-J0[B[a]]))@nz(G[B[b]]@(J0[B[q]]-J0[B[b]])),-1,1)))
hf=lambda Gp,Gt,sd:np.degrees(np.arctan2(*(lambda v:(v[2],-v[1]))(Gp.T@Gt@(J0[B['calf_'+sd]]-J0[B['thigh_'+sd]]))))           # Hüftbeugung gegen das Becken
Qf=Ro.from_quat(Qa[:,drei].reshape(-1,4)).as_matrix().reshape(-1,3,3,3); hfam=np.array([np.mean([hf(g[0],g[1+k],'lr'[k]) for k in(0,1)]) for g in Qf]); hist=np.array([np.mean([hf(g[BK],g[B['thigh_'+s]],s) for s in 'lr']) for g,_ in GO]); hfam=np.maximum.accumulate(hfam+np.arange(len(hfam))*1e-6); tuch=gf(np.interp(hist,hfam,ti[fr]),1.,mode='wrap'); print('Hüftbeugung',hist.min().round(1),hist.max().round(1),'Stoffreihe bis',hfam.max().round(1))
sk=np.linspace(0,1,41); kfam=np.maximum.accumulate(np.array([np.mean([beug(schluessel(s)[0],'thigh_'+q,'calf_'+q,'calf_'+q,'foot_'+q) for q in 'lr']) for s in sk])+sk*1e-6); kist=np.array([np.mean([beug(g,'thigh_'+q,'calf_'+q,'calf_'+q,'foot_'+q) for q in 'lr']) for g,_ in GO]); beine=np.interp(kist,kfam,sk); print('Kniebeugung',kist.min().round(1),kist.max().round(1),'Schlüssel bis',kfam.max().round(1))
P_('squat.q',np.round(Q[:,TRAG]*32767).reshape(NF,-1),'d',typ='i2'); P_('squat.p',Op[:,BK],'d',typ='f4',fein=.01); P_('squat.w',np.c_[tuch,beine,(S_['al']+S_['ar'])/2,S_['atem']],'d',typ='f4',fein=.0005)
aus['squat']=dict(n=NF,trag=TRAG,fest=FEST)
# Bank, Klimmzug: Haltungen über den Weg, dazu der Zeitablauf
NS=UE['ns']
for name,f in(('bench',bank),('pullup',zug)):
    E=UE[name]; vc=E['vc']; q=arr(E['quat'],'<i2').reshape(-1,nb_,4); o=arr(E['ort'],'<f4').reshape(-1,nb_,3); print(name,'Abweichung Gelenkorte px',max(np.abs(fk(q[i]/32767.,o[i,BK])-o[i]).max() for i in range(0,len(q),7))); T=getattr(takt,name)(); ks=list(T); P_(name+'.q',q.reshape(len(q),-1),'d',typ='i2'); P_(name+'.p',o[:,BK],'d',typ='f4',fein=.01); P_(name+'.w',np.stack([T[k] for k in ks],1),'d',typ='f4',fein=.0005); aus[name]=dict(vc=vc,bar=E['bar'],n=len(T['s']),kanal=ks)
    ho=[arr(x,'<i2').reshape(-1,3).astype(int) for x in E['hose']]; P_(name+'.hose0',ho[0],'n','hose','i2'); [P_(f'{name}.hose{i}',ho[i]-ho[0],'n','hose','i2') for i in range(1,6)]
    P_(name+'.ao',arr(E['ao'],'u1')[:,None],'n',typ='u1'); P_(name+'.hao',arr(E['hao'],'u1')[:,None],'n','hose','u1'); aus[name]['geraete']=[]
    for i,g in enumerate(E['geraete']): P_(f'{name}.g{i}p',arr(g['pos'],'<i2').reshape(-1,3),'d',typ='i2'); P_(f'{name}.g{i}n',arr(g['nm'],'i1').reshape(-1,4),'d',typ='i1'); P_(f'{name}.g{i}a',arr(g['ao'],'u1')[:,None],'d',typ='u1'); P_(f'{name}.g{i}i',arr(g['idx'],'<u2')[:,None],'d',typ='u2'); aus[name]['geraete'].append(dict(art=g['art']))
for name in('bench','pullup','stand','squat'):
    ka=arr(UE[name]['kante'],'u1').reshape(nu,8); P_(name+'.ka',(ka[:,[0,1,2,3,4,5,7]].astype(int)+1)//2,'n',typ='u1'); P_(name+'.hk',(arr(UE[name]['hkante'],'u1').reshape(hn,8)[:,:6].astype(int)+1)//2,'n','hose','u1')
    if name=='stand': P_('rein',ka[:,6:7],'n',typ='u1')
for name in('squat','bench','pullup'):
    g=UE[name]['gelenk']; ix=arr(g['idx'],'<u2').astype(int); m=len(ix); R=g['r']; n16=g['n16']; M=np.zeros((R,nu,3)); M[:n16,ix]=arr(g['f16'],'<i2').reshape(-1,m,3); M[n16:,ix]=arr(g['f8'],'i1').reshape(-1,m,3); k=arr(g['koef'],'<f4').reshape(-1,R).astype(float); k=modi(M,k,name+'.form','netz',.02); da=np.zeros(nu,int); da[ix]=1; P_(name+'.da',da[:,None],'n',typ='u1'); P_(name+'.beuge',np.round(np.load(f'w/beuge_{name}.npz')['b'].T*60).astype(int),'n',typ='u1'); aus[name]['gelenk']=dict(s=g['s'],r=R,koef=np.round(k,7).ravel().tolist(),quat=g['quat'],p=[o_[3*BK:3*BK+3] for o_ in g['ort']])
aus['squat']['gelenk']['arm']=1; arm_=np.clip(sum(Ws[:,i] for i in ARMK),0,1); P_('oben',((arm_>.02)|(X0[:,1]>340)).astype(int)[:,None],'n',typ='u1')
P_('armt',arr(UE['armt'],'u1')[:,None],'n',typ='u1'); P_('armf',arr(UE['armf'],'u1')[:,None],'n',typ='u1')
# ---------- Ausschnitt je Blickwinkel: so weit reicht die Figur samt Gerät über die ganze Bewegung ----------
def rahmen(YL,n=72):
    from scipy.ndimage import maximum_filter1d
    Y=np.concatenate(YL); R=[]
    for k in range(n):
        p=proj_np(Y,np.array([2*np.pi*k/n]),np.zeros((1,2)))[0]; R.append([p[:,0].min(),p[:,1].min(),p[:,0].max(),p[:,1].max()])
    R=np.array(R); v=np.array([-1,-1,1,1.]); R=gf(maximum_filter1d(R*v,5,axis=0,mode='wrap'),2.,axis=0,mode='wrap')*v; return np.round(R,1).tolist()
wahl=np.arange(0,len(X0),23); X3=X0+.6*np.load('w/stufen.npz')['D3']; YS=[skin(*GO[i],X3[wahl],Ws[wahl]) for i in list(range(0,NF//2,6))]; aus['squat']['rahmen']=rahmen(YS)
for name,f in(('bench',bank),('pullup',zug)):
    YS=[]
    for s in(0,.25,.5,.75,1.):
        z=f(s); YS.append(skin(z[0],z[1],X3[wahl],Ws[wahl]))
        for i,g in enumerate(UE[name]['geraete']):
            V=arr(g['pos'],'<i2').reshape(-1,3)[::9]/25.; V=V if g['art']=='bank' else V+z[2]; YS.append(V[V[:,1]<760])
    aus[name]['rahmen']=rahmen(YS)
aus.update({k:UE[k] for k in('farbe','nt','armkurve','ns','brust','ruecken','brustpunkt','becken')}); P_.schreiben('uebung.json',aus)
for f in os.listdir('seite4'):
    if f.endswith('.webp') or f=='studio.jpg': shutil.copy('seite4/'+f,ZIEL+f)
import pickle; pickle.dump(PRUEF,open('/tmp/pruef.pkl','wb')); print('zusammen',sum(os.path.getsize(ZIEL+f) for f in os.listdir(ZIEL)))
