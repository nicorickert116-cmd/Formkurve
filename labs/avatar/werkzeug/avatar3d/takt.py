"""Zeitlicher Ablauf von Bankdrücken und Klimmzug: Weg s je Bild (30/s) für drei leicht verschiedene Wiederholungen, dazu Atem und beim Klimmzug das Pendeln des Körpers.
Geschwindigkeiten nach dem gemessenen Verlauf echter Wiederholungen: ruhig ablassen, kurze Berührung, kräftiger Beginn, langsamer in der Mitte, zügig bis zum Ende."""
import numpy as np
from scipy.ndimage import gaussian_filter1d as gf
FPS=30
def weg(v):
    """Geschwindigkeitsverlauf (Form) -> Weg 0..1"""
    q=np.r_[0,np.cumsum((v[1:]+v[:-1])/2)]; return q/q[-1]
gl=lambda t,m,b:np.exp(-((t-m)/b)**2); st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def ab(n,an=.28,aus=.34): t=np.linspace(0,1,n); return weg(st(0,an,t)*st(1,1-aus,t)*(1-.16*t))                            # gleichmäßig, unten weich abgebremst
def auf_bank(n): t=np.linspace(0,1,n); return weg(st(0,.12,t)*st(1,.86,t)*(.95*gl(t,.20,.17)+.50+.62*gl(t,.72,.20)))        # Absprung von der Brust, zäher Bereich, Durchstrecken
def auf_zug(n): t=np.linspace(0,1,n); return weg(st(0,.20,t)*st(1,.72,t)*(1.15*gl(t,.32,.26)+.50))                          # kräftig aus dem Hang, oben langsamer
def feder(kraft,w,d,x0=0.):
    x,v,o=x0,0.,[]
    for k in np.r_[kraft,kraft,kraft]:
        for _ in range(8): v+=(-w*w*x-2*d*w*v+k)/FPS/8; x+=v/FPS/8
        o.append(x)
    n=len(kraft); return np.array(o[2*n:])
def bench():
    s=[]
    for r,(oben,runter,unten,hoch) in enumerate(((.55,1.50,.13,1.10),(.45,1.42,.10,1.16),(.62,1.55,.15,1.28))): z=lambda q:int(round(q*FPS)); s+=[np.zeros(z(oben)),ab(z(runter)+1)[1:],np.ones(z(unten)),1-auf_bank(z(hoch)+1)[1:]]
    s=np.concatenate(s); s=gf(s,1.0,mode='wrap'); v=np.gradient(gf(s,2,mode='wrap'))*FPS; at=feder(np.where(v>.08,1.,np.where(v<-.12,-.9,np.where(s<.1,.25,.9)))*3.4**2,3.4,1.); return dict(s=s,atem=at)
def pullup():
    s=[]
    for oben,runter,unten,hoch in((.16,1.50,.55,1.02),(.12,1.42,.62,1.08),(.18,1.58,.70,1.20)): z=lambda q:int(round(q*FPS)); s+=[np.zeros(z(unten)),auf_zug(z(hoch)+1)[1:],np.ones(z(oben)),1-ab(z(runter)+1,.22,.30)[1:]]
    s=np.concatenate(s); s=gf(s,1.2,mode='wrap'); v=np.gradient(gf(s,1.5,mode='wrap'))*FPS; a=np.gradient(gf(v,1.5,mode='wrap'))*FPS; at=feder(np.where(v>.1,-.9,np.where(v<-.08,1.,np.where(s<.1,.3,-.5)))*3.2**2,3.2,1.)
    pe=feder(-a*1.6,2*np.pi/2.25,.13); pe=pe-pe.mean(); pe*=1.9/np.abs(pe).max(); bp=feder(-(2*np.pi/1.15)**2*0+np.gradient(np.gradient(pe))*FPS**2*-1.+-a*.9,2*np.pi/1.25,.20); bp=bp-bp.mean(); bp*=3.2/np.abs(bp).max()
    return dict(s=s,atem=at,pendel=pe,beine=bp)
if __name__=='__main__':
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; f,x=plt.subplots(2,1,figsize=(16,8))
    for a,(n,d) in zip(x,(('Bank',bench()),('Klimmzug',pullup()))):
        t=np.arange(len(d['s']))/FPS; a.plot(t,d['s'],label='Weg'); a.plot(t,np.gradient(d['s'])*FPS*.3,label='Tempo x.3'); [a.plot(t,d[k]*(.3 if k in('atem','pendel','beine') else 1),label=k) for k in d if k!='s']; a.legend(); a.set_title(n); a.grid(alpha=.3)
    plt.savefig('/tmp/a.png',dpi=65)
