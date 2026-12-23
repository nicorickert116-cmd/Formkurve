"""Kontrastvergleich Modell/Gemini auf der Haut (log-Helligkeit, versatzkorrigiert)"""
from tex import *; import sys
q=dict(np.load(sys.argv[1])); L=np.load(sys.argv[2]); q['hg']=L['hg']; t=np.load(sys.argv[3]); fl=np.load(sys.argv[4],mmap_mode='r'); xs,ys=np.meshgrid(np.arange(432,dtype=np.float32),np.arange(720,dtype=np.float32)); BDm=np.load(A_+f'BD{SX}.npy',mmap_mode='r'); A=[];B=[];E=[]
for k in range(0,96,6):
    c,M=trender(q,L['mc'],t['tex'],t['mt'],k); f=np.array(fl[k]).astype(np.float32); im=cv2.remap(np.array(IMG[k]),xs+f[...,0],ys+f[...,1],cv2.INTER_LINEAR); m=cv2.erode((M&(np.array(BDm[k])>.9)).astype(np.uint8),np.ones((5,5)))>0; g=lambda i:np.log(cv2.GaussianBlur(cv2.cvtColor(i,cv2.COLOR_BGR2GRAY).astype(np.float32),(0,0),1)+3)
    a,b=g(c),g(im); s=m&(a>np.log(45)); A.append(a[s]);B.append(b[s]); E.append(np.abs(c.astype(int)-im.astype(int))[m].mean())
A=np.concatenate(A);B=np.concatenate(B); print('Haut: Streuung Modell',A.std().round(3),'Gemini',B.std().round(3),'Steigung',np.polyfit(A.astype(float),B.astype(float),1).round(3),'Korr',np.corrcoef(A,B)[0,1].round(3),'mittl. Farbfehler',np.mean(E).round(2),'/255')
