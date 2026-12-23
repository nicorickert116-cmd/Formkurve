"""Seite neben Gemini, gleicher Winkel: neben.py ausgabe box(x0,y0,x1,y1 in Bildpunkten 432x720) k,k  Stufe Stufe …"""
import sys,subprocess,cv2,numpy as np
o=sys.argv[1]; box=[int(a) for a in sys.argv[2].split(',')]; ks=[int(a) for a in sys.argv[3].split(',')]; ST=sys.argv[4:]; REG={'1':'0:50','2':'60:50','3':'100:50','4':'60:100','5':'60:0'}
yaw=dict(np.load('w/yaw.npz')) if __import__('os').path.exists('w/yaw.npz') else {}
A='/home/claude/Formkurve/labs/avatar/werkzeug/arbeit/'; L=[];T=[]
for s in ST:
    th=np.load('w/ph12.npz' if s=='2' else f'w/p{s}.npz')['th']
    for k in ks: L.append(f"0:{np.rad2deg(th[k])-float(yaw.get(s,0)):.2f}:{REG[s]}"); T.append((s,k))
subprocess.run(['python3','shot4.py','/tmp/nb',*L,'--','418,710,3','--voll'],check=True); r=[]
for i,(s,k) in enumerate(T):
    a=cv2.imread(f'/tmp/nb_{i}.png'); g=cv2.resize(np.array(np.load(A+f's{s}_96.npy',mmap_mode='r')[k]),None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC); f=a.shape[1]/3/418
    # Seite: Ausschnitt FOCUS 23..421 passt in 398 breit → Maßstab bestimmen
    W,H=418,710; top=float(open('/tmp/nb_top').read()) if False else None
    r.append((g,a))
import json
def ausschnitt(a,s,ax,ay,cx,cy):
    x=lambda u:(u-cx)*s+ax; y=lambda v:(v-cy)*s+ay; return a[int(y(box[1])*3):int(y(box[3])*3),int(x(box[0])*3):int(x(box[2])*3)]
m=json.load(open('/tmp/nb_karte.json')); Z=[]
for g,a in r:
    c=ausschnitt(a,m['s'],m['ax'],m['ay'],m['cx'],m['cy']); h=(box[3]-box[1])*3; c=cv2.resize(c,((box[2]-box[0])*3,h),interpolation=cv2.INTER_CUBIC); Z+=[g[box[1]*3:box[3]*3,box[0]*3:box[2]*3],c]
n=2*len(ks); R=np.vstack([np.hstack(Z[i:i+n]) for i in range(0,len(Z),n)]); f=min(1,2400/R.shape[1]); cv2.imwrite(o,cv2.resize(R,None,fx=f,fy=f,interpolation=cv2.INTER_AREA))
