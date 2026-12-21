import numpy as np, cv2, glob, sys
from common import *
from layout import *
H=np.load('height.npy'); S=1024; k=N//S
h=cv2.resize(H,(S,S),interpolation=cv2.INTER_AREA)
gx=cv2.Sobel(h,cv2.CV_32F,1,0,ksize=3); gz=cv2.Sobel(h,cv2.CV_32F,0,1,ksize=3)
shade=np.clip(0.6-0.004*(gx*0.7-gz*0.7),0.15,1)
col=np.dstack([np.interp(h,[0,200,800,2000,3500],[90,110,120,140,240]),np.interp(h,[0,200,800,2000,3500],[150,150,125,130,240]),np.interp(h,[0,200,800,2000,3500],[80,90,95,120,240])])
img=(col*shade[...,None]).astype(np.uint8); img[h<0.5]=(150,90,40)
cols={1:(0,0,255),2:(255,0,255),0:(0,0,0)}
for f in sorted(glob.glob('/tmp/rt_*.npy')):
    c=np.load(f); p=(c[:,:2]/W*S).astype(int)
    for a in range(len(p)-1): cv2.line(img,tuple(p[a]),tuple(p[a+1]),cols[int(c[a+1,2])],2 if c[a+1,2] else 1)
for n,wp in ROUTE_WAYPOINTS.items():
    for u,v in wp: cv2.circle(img,(int(u*S),int(v*S)),3,(0,255,255),-1)
x0,y0,x1,y1=[float(a) for a in sys.argv[1:5]] if len(sys.argv)>4 else (0,0,1,1)
crop=img[int(y0*S):int(y1*S),int(x0*S):int(x1*S)]
cv2.imwrite('/tmp/routes.png',cv2.resize(crop,None,fx=max(1,int(900/crop.shape[1])),fy=max(1,int(900/crop.shape[1])),interpolation=cv2.INTER_NEAREST))
