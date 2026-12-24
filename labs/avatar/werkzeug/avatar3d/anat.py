"""Achsen und Maße rund um Ellbogen und Knie in einer Haltung (Figurpixel; 3,56 px = 1 cm)"""
import os; from gelenk import *
CMP=3.56; nrm=lambda v:v/np.linalg.norm(v)
def achsen(G,O,sd,was):
    """Gelenkmitte K, Richtung u (oberes Glied zum Gelenk), l (unteres Glied vom Gelenk weg), m (nach innen, zur Körpermitte des Glieds), bu/bl: außen an der Beuge (Ellbogen hinten, Knie vorn), phi Beugung"""
    n=('thigh_','calf_','foot_') if was=='knie' else ('upperarm_','lowerarm_','hand_'); p,q,r=(O[B[x+sd]] for x in n); u,l=nrm(q-p),nrm(r-q); c=np.cross(u,l); phi=np.degrees(np.arctan2(np.linalg.norm(c),u@l)); c=nrm(c); s=(1 if sd=='l' else -1)*(-1 if was=='knie' else 1); m=c*s; bu=nrm(-(l-(l@u)*u)); bl=nrm(u-(u@l)*l); return dict(K=q,u=u,l=l,m=m,bu=bu,bl=bl,phi=phi,L1=np.linalg.norm(q-p),L2=np.linalg.norm(r-q))
def zone(sd,was):
    s=np.sign(X0[:,0])==(1 if sd=='l' else -1); return s&((LX>.5) if was=='knie' else (AX>.5))
def laden(name,k,a):
    g=np.load(f'w/alt12/weich_{name}.npz'); G,O=g['G'][k],g['O'][k]; X=(ROH if name=='squat' else MITTE)[a]; return G,O,skin(G,O,X,Wq,mk)+np.einsum('vij,vj->vi',G[HB],g['C'][a,k])
if __name__=='__main__':
    for name,k,was in(('bench',0,'ell'),('bench',6,'ell'),('pullup',7,'ell'),('squat',1,'knie'),('squat',7,'knie')):
        for a in range(5):
            G,O,Z=laden(name,k,a); A=achsen(G,O,'l',was); z=zone('l',was); P=Z[z]-A['K']; o=[]
            for d,tt in((A['u'],(-60,-40,-25,-12)),(A['l'],(0,12,25,40,60,90))):
                b=A['bu'] if d is A['u'] else A['bl']; t=P@d
                for x in tt:
                    s=np.abs(t-x)<2.5; h=P[s]; h=h[(np.abs(h@A['m'])<45)&(np.abs(h@b)<45)]
                    o.append('/'.join(str(int(round(v))) for v in((h@A['m']).max(),-(h@A['m']).min(),(h@b).max(),-(h@b).min())) if len(h) else '-')
            print(name,k,'Stufe',a,'phi',A['phi'].round(),'innen/außen/Außenseite/Beuge  u:',o[:4],' l:',o[4:],'Spitze -l',(-(P@A['l'])[np.linalg.norm(P,axis=1)<35]).max().round(1),'bl',(P@A['bl'])[np.linalg.norm(P,axis=1)<35].max().round(1),'L',A['L1'].round(),A['L2'].round())
