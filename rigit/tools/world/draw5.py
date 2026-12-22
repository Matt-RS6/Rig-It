import pickle,numpy as np,cv2,sys
from layout import *
D=pickle.load(open(sys.argv[1],'rb')); RD,LINE,SR,S7,OK=D[:5]; H=np.load('height.npy')
n=int(sys.argv[2]) if len(sys.argv)>2 else 2400; im=cv2.resize(np.clip(H/2500,0,1),(n,n)); im=np.dstack([60+im*120]*3).astype(np.uint8); im[cv2.resize(H,(n,n))<0.5]=(110,70,40)
def pl(p,c,w): cv2.polylines(im,[np.round(p/W*n*8).astype(np.int32).reshape(-1,1,2)],False,c,w,cv2.LINE_AA,3)
k=max(1,n//2400)
for r in RD: pl(r['xz'],{1:(255,255,255),2:(210,210,210),3:(160,200,160),4:(120,160,200)}[r.get('zone',4)] if r['cls']=='street' else (60,180,255) if r['cls']=='arterial' else (255,120,200) if r['cls']=='ramp' else (80,255,80),k if r['cls'] in('street','ramp') else 2*k)
for q,v in LINE.items():
    pl(v[0],(60,60,255),4*k)
    if len(sys.argv)<=3: [cv2.circle(im,tuple(np.round(p/W*n).astype(int)),3,(0,255,0),-1) for p in v[0][OK[q]][::8]]
for r in SR: pl(r['xz'],(255,120,200),k)
for q,v in CITIES.items(): cv2.putText(im,q,(int(v[0]*n)+6,int(v[1]*n)-6),0,.5*k,(255,255,255),k,cv2.LINE_AA)
if len(sys.argv)>3: x0,x1,z0,z1=[int(float(q)*n) for q in sys.argv[3].split(',')]; im=im[z0:z1,x0:x1]
cv2.imwrite('/tmp/net.png',im)
