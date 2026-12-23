"""Körper- und Hautmaske je Körperstufe im selben Format wie bei Stufe 2 (BD/SK als weiche Flächen)"""
import sys,os; WZ='/home/claude/Formkurve/labs/avatar/werkzeug/'; s=sys.argv[1]; os.chdir(WZ); sys.argv=['stufen.py']; sys.path.insert(0,WZ)
import numpy as np,cv2; import stufen as st; from multiprocessing import Pool
I=np.load(f'arbeit/s{s}_96.npy',mmap_mode='r'); B=np.unpackbits(np.load(f'arbeit/b{s}_96.npy'),axis=-1)[...,:432].astype(bool)
def one(k):
    im=np.array(I[k]); sh=st.shorts_of(im,B[k]); g=lambda m:cv2.GaussianBlur(m.astype(np.float32),(0,0),1.2).astype(np.float16); return g(B[k]),g(B[k]&~sh)
if __name__=='__main__':
    with Pool(2) as p: r=p.map(one,range(96))
    np.save(f'arbeit/BD{s}.npy',np.stack([a[0] for a in r])); np.save(f'arbeit/SK{s}.npy',np.stack([a[1] for a in r]))
    o=[]
    for k in range(0,96,12):
        im=np.array(I[k]).copy(); b=r[k][0]>.5; q=r[k][1]>.5; im[b&~q]=im[b&~q]//2+np.array([120,0,0],np.uint8); im[~b]=im[~b]//3; o.append(im[:,20:410])
    cv2.imwrite(f'/tmp/sm{s}.png',np.vstack([np.hstack(o[:4]),np.hstack(o[4:])]))
