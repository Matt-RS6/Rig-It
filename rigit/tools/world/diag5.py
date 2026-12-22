import pickle,numpy as np,collections
from common import *
R=pickle.load(open('roads5.pkl','rb')); H=np.load('height_roads.npy'); H0=np.load('height.npy'); px=W/(N-1)
def hs(H,p):
    q=np.clip(p/px,0,N-1.001); i=q[:,0].astype(int); j=q[:,1].astype(int); a=q[:,0]-i; b=q[:,1]-j
    return H[j,i]*(1-a)*(1-b)+H[j,i+1]*a*(1-b)+H[j+1,i]*(1-a)*b+H[j+1,i+1]*a*b
gap=collections.Counter(); ex={}; kk=[]
for r in R:
    g=hs(H,r['xz']); m=(r['y']-g>.8)&~r['bridge']
    if m.any(): gap[r['name']]+=int(m.sum()); ex.setdefault(r['name'],(r['xz'][m][0]/W).round(3))
    d=np.linalg.norm(np.diff(r['xz'],axis=0),axis=1).clip(.3); s=np.diff(r['y'])/d; k=np.abs(np.diff(s))
    for i in np.argsort(-k)[:2]: kk.append((k[i] if len(k) else 0,r['name'],(r['xz'][i+1]/W).round(4),round(float(d[i]),1),round(float(d[i+1]),1),bool(r['bridge'][i+1])))
print('hanging:',[(k,v,tuple(ex[k])) for k,v in gap.most_common(14)])
kk.sort(key=lambda q:-q[0]); print('kinks:'); [print('  ',q) for q in kk[:14]]
for r in R:
    if 'exit ramp' in r['name']:
        s=np.abs(np.gradient(r['y'])/8).max()
        if s>.075: print(r['name'],(r['xz'][-1]/W).round(4),'%.1f%% from %.1f to %.1f ground %.1f'%(100*s,r['y'][12],r['y'][-1],hs(H0,r['xz'][-1:])[0]))
