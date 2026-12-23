"""Vorschau in Ton: Avatar vorher (einfach + alte Korrektur aus) / Vorlage / nachher, Nahaufnahme an Gelenken. gschau.py out uebung k knochen halb winkel..."""
from vorlage import *; sys.argv0=sys.argv
def kam(V,F,th,ziel,h,px=420):
    """Ansicht aus Winkel th (Grad) orthographisch auf ziel"""
    t=np.radians(th); R=np.array([[np.cos(t),0,-np.sin(t)],[0,1,0],[np.sin(t),0,np.cos(t)]]); b=np.radians(8); Rx=np.array([[1,0,0],[0,np.cos(b),-np.sin(b)],[0,np.sin(b),np.cos(b)]]); M=Rx@R; Q=(V-ziel)@M.T; P=np.c_[px/2+Q[:,0]/h*px/2,px/2-Q[:,1]/h*px/2,2000-Q[:,2]]
    I,Bc,Z=rast(P[None],F,px,px); n=interp(vnorm(V,F),F,I[0],Bc[0])@M.T; n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9; return (np.nan_to_num(np.clip(n@np.array([-.35,.55,.76]),0,1)*.8+.14)*235*(I[0]>=0)).clip(0,255).astype(np.uint8)
if __name__=='__main__':
    import cv2,re; av_=sys.argv0
PUNKT=dict(knie=('calf_l',40),kniehinten=('calf_l',36),ellbogen=('lowerarm_l',30),schulter=('upperarm_l',44),huefte=('thigh_l',55),knoechel=('foot_l',30),hand=('hand_l',26),ganz=('spine_02',190),rumpf=('spine_02',110),brust=('spine_03',75))
def lade(name): 
    import uebung as U; g=np.load(f'w/gelenk_{name}.npz'); return g
def reihe(name,liste,a=0,px=330):
    """liste: (k,punkt,winkel) -> oben einfache Knochenverformung, unten Vorlage"""
    g=lade(name); from gelenk import MITTE,ROH,Wq,mk,HB; X=(ROH if name=='squat' else MITTE)[a]; o,u=[],[]
    for k,pk,wi in liste:
        kn,h=PUNKT[pk]; G,O=g['G'][k],g['O'][k]; Y=skin(G,O,X,Wq,mk); Z=Y+np.einsum('vij,vj->vi',G[HB],g['C'][a,k]); z=O[B[kn]]; o.append(kam(Y,T2,wi,z,h,px)); u.append(kam(Z,T2,wi,z,h,px))
    return np.vstack([np.hstack(o),np.hstack(u)])
