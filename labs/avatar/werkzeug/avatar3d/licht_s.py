"""Lichtkugel je Stufe: Kontrast und Glanz des jeweiligen Videos, Hautton wie Stufe 2"""
import numpy as np
b=np.load('w/L12f.npz'); mc2,hg2=b['mc'],b['hg']; R=mc2.shape[1]; yy,xx=np.mgrid[0:R,0:R]; rho=np.hypot(xx-R/2+.5,yy-R/2+.5)/(R/2); m=rho<.62
for s in '1345':
    a=np.load(f'w/Ls{s}f.npz'); mc=a['mc'].copy(); f=np.median(mc2[0][m],0)/np.median(mc[0][m],0); L=mc[0]*f; lu=lambda x:x@np.array([.114,.587,.299]); print(s,'Tonfaktor',f.round(3),'Kontrast 5/50/95 %',np.percentile(lu(L)[m],[5,50,95]).round(3),'Stufe 2',np.percentile(lu(mc2[0])[m],[5,50,95]).round(3),'Rand',lu(L)[(rho>.8)&(rho<.95)].mean().round(3),lu(mc2[0])[(rho>.8)&(rho<.95)].mean().round(3)); hg=a['hg']; print('   Höhe',np.exp(hg[0].mean(1)-hg[0,4:12].mean()).round(2).tolist()); np.savez(f'w/Ln{s}.npz',mc=np.stack([L,mc2[1]]).astype(np.float32),hg=np.stack([hg[0],hg2[1]]))
print('   Höhe 2',np.exp(hg2[0].mean(1)-hg2[0,4:12].mean()).round(2).tolist())
