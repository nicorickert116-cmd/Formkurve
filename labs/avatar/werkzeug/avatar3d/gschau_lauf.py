import sys; ARG_=sys.argv[1:]; sys.argv=['x']
from gschau import *; import cv2
r_=reihe(ARG_[0],[(int(q.split(':')[0]),q.split(':')[1],float(q.split(':')[2])) for q in ARG_[2:]],int(ARG_[1])); r_=cv2.resize(r_,None,fx=min(1,2000/r_.shape[1]),fy=min(1,2000/r_.shape[1]),interpolation=cv2.INTER_AREA); cv2.imwrite('/tmp/b.png',r_)
