"""Prüfung: Markierung einer Gruppe darf nirgends außerhalb der Gruppe Farbe hinterlassen (Differenz mit/ohne Markierung, zusammenhängende Flecken)"""
import subprocess,cv2,numpy as np,sys
seite=sys.argv[1] if len(sys.argv)>1 else 'shot5.py'; n=int(sys.argv[2]) if len(sys.argv)>2 else 11; G=['Brust','Rücken','Schultern','Bizeps','Trizeps','Beine','Po','Waden','Bauch','Nacken','Unterarme'][:n]; W=[0,45,90,150,180,270]
L=[f'0:{w}:60:40:an='+'/'.join('0'*n) for w in W]+[f'0:{w}:60:40:an='+'/'.join('1' if i==j else '0' for i in range(n)) for j in range(n) for w in W]
subprocess.run(['python3',seite,'/tmp/p',*L,'--','432,720,2','--voll'],check=True); B=[cv2.imread(f'/tmp/p_{i}.png').astype(int) for i in range(len(W))]; o=[]
for j,g in enumerate(G):
    for k,w in enumerate(W):
        d=np.abs(cv2.imread(f'/tmp/p_{len(W)*(j+1)+k}.png').astype(int)-B[k]).max(-1); m=(d>14).astype(np.uint8); c,l,s,_=cv2.connectedComponentsWithStats(m,connectivity=8); f=s[1:,4]; kl=[int(a) for a in f if a<150]; 
        if kl: o.append((g,w,len(kl),sorted(kl)[-5:]))
print('kleine Flecken je Gruppe/Winkel:',o or 'keine')
