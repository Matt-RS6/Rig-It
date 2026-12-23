"""How high the edge of one road stands over the road it meets.   python3 check_steps.py [roads.pkl]"""
import pickle,numpy as np,collections,sys
from scipy.spatial import cKDTree
R=pickle.load(open(sys.argv[1] if len(sys.argv)>1 else 'roads5.pkl','rb'))
def dn(q,st=1.5):
    xz=np.asarray(q['xz'],float);y=np.asarray(q['y'],float);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xz,axis=0),axis=1))];t=np.linspace(0,d[-1],max(3,int(d[-1]/st)+1));p=np.c_[np.interp(t,d,xz[:,0]),np.interp(t,d,xz[:,1])];h=np.interp(t,d,y);g=np.gradient(p,axis=0);g/=np.linalg.norm(g,axis=1)[:,None]+1e-9;b=np.interp(t,d,np.asarray(q['bank'],float) if 'bank' in q else np.zeros(len(d)));return p,h,g,b
A=[dn(q) for q in R]; P=np.vstack([a[0] for a in A]);Y=np.concatenate([a[1] for a in A]);G=np.vstack([a[2] for a in A]);B=np.concatenate([a[3] for a in A]);O=np.concatenate([[i]*len(a[0]) for i,a in enumerate(A)]);W=np.array([q['width'] for q in R]);C=np.array([q['cls'] for q in R]);T=cKDTree(P)
res=collections.defaultdict(list); worst=[]
for sgn in (-1,1):
    N=np.c_[-G[:,1],G[:,0]]; E=P+N*(W[O]/2)[:,None]*sgn                       # both edges of every strip
    for k,nb in enumerate(T.query_ball_point(E,7.)):
        i=O[k]; nb=np.array(nb); nb=nb[O[nb]!=i]
        if not len(nb): continue
        for o in np.unique(O[nb]):
            m=nb[O[nb]==o]; r=E[k]-P[m]; al=(r*G[m]).sum(1); ls=r[:,0]*-G[m][:,1]+r[:,1]*G[m][:,0]; la=np.abs(ls); b=np.argmin(np.abs(al))
            if abs(al[b])<1. and la[b]<W[o]/2-.3:
                dy=(Y[k]+B[k]*sgn*W[i]/2)-(Y[m[b]]+B[m[b]]*ls[b]+al[b]*((Y[min(m[b]+1,len(Y)-1)]-Y[m[b]])/1.5 if O[min(m[b]+1,len(Y)-1)]==o else 0))
                if abs(dy)<4.2: res[tuple(sorted((C[i],C[o])))].append((abs(dy),*E[k])) 
for k,v in sorted(res.items()):
    v=np.array(v); q=[np.percentile(v[:,0],p) for p in (50,90,99,100)]; print(k,len(v),'step 50/90/99/max %.2f %.2f %.2f %.2f'%tuple(q),'over .15 m: %.1f%%'%(100*(v[:,0]>.15).mean()), 'worst at',v[np.argmax(v[:,0]),1:].round())
