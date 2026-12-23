"""Hose der Kniebeuge an eine andere Haltung anlegen: Form aus der Stoffreihe (Tiefe), dazu die kleine Bewegung von Becken und Oberschenkeln gegen die Haltung, für die sie gerechnet ist"""
import numpy as np,json,base64
from squat import *; from scipy.spatial.transform import Rotation as Ro
_J=json.load(open('seite4/avatar.json')); _t=np.array(_J['tiefe']); _Q=np.frombuffer(base64.b64decode(_J['quat']),'<i2').reshape(-1,_J['nb'],4)/32767.; _O=np.frombuffer(base64.b64decode(_J['ort']),'<f4').reshape(-1,_J['nb'],3).astype(float).copy(); _O[:,:,1]-=np.array(_J['hub'])[:,None]; _r=np.frombuffer(base64.b64decode(_J['hose']),'<f4',_J['hn']*3).reshape(-1,3); _s=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def anlegen(H,f,G,O):
    oP=_s(235,310,_r[:,1])[:,None]; lr=_s(-10,10,_r[:,0])[:,None]; D=[]
    for b in(_J['becken'],*_J['schenkel']): R=G[b]@Ro.from_quat(_Q[f,b]).as_matrix().T; D.append((H-_O[f,b])@R.T+O[b])
    return oP*D[0]+(1-oP)*(lr*D[1]+(1-lr)*D[2])
