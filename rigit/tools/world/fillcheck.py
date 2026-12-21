"""How far roads sit above (embankment) or below (cut) the ORIGINAL terrain, and above the final terrain."""
import numpy as np, json, collections
from common import *
H=np.load('height_roads.npy'); H0=np.load('height.npy'); px=W/(N-1)
R=json.load(open('roads.json')); blocks=[]; cur=[]
for l in open('roads.tobj'):
    l=l.strip()
    if l=='begin_procedural_roads': cur=[]
    elif l=='end_procedural_roads': blocks.append(cur)
    else:
        p=l.split(',')
        if len(p)==10: cur.append((float(p[0]),float(p[1]),float(p[2]),p[9].strip()))
F=[];G=[];bad=collections.Counter();worst={}
for b,r in zip(blocks,R):
    a=np.array([q[:3] for q in b]); m=np.array([q[3]=='flat' for q in b])
    i=(a[:,2]/px+.5).astype(int); j=(a[:,0]/px+.5).astype(int)
    fill=a[:,1]-H0[i,j]; gap=a[:,1]-H[i,j]; F+=list(fill[m]); G+=list(gap[m])
    mm=m&(fill>6)
    if (m&(fill<-100)).any(): print('DEEP CUT', r['name'], '%.0f'%fill[m].min(), a[np.argmin(np.where(m,fill,0)),[0,2]]/W)
    if mm.any(): bad[r['name']]+=int(mm.sum()); worst[r['name']]=max(worst.get(r['name'],0),float(fill[mm].max()))
F=np.array(F);G=np.array(G)
print('embankment over original ground: median %.2f, 95%% %.1f, 99%% %.1f, max %.1f m; >6 m: %d of %d' % (np.median(F),np.percentile(F,95),np.percentile(F,99),F.max(),(F>6).sum(),len(F)))
print('cut below original ground:       95%% %.1f, 99%% %.1f, max %.1f m' % (-np.percentile(F,5),-np.percentile(F,1),-F.min()))
print('above final ground: 99%% %.2f, 99.9%% %.2f, max %.2f; >1 m: %d' % (np.percentile(G,99),np.percentile(G,99.9),G.max(),(G>1).sum()))
for k,v in bad.most_common(8): print('  ',k,v,'worst %.0f'%worst[k])

# kerb check: ground at each road edge vs the road surface (what shows as a brick wall in game)
def bil(A, x, z):
    i=np.clip(x/px,0,N-1.001); j=np.clip(z/px,0,N-1.001); i0=i.astype(int); j0=j.astype(int); fi=i-i0; fj=j-j0
    return A[j0,i0]*(1-fi)*(1-fj)+A[j0,i0+1]*fi*(1-fj)+A[j0+1,i0]*(1-fi)*fj+A[j0+1,i0+1]*fi*fj
K=[]; KC=[]
for b,r in zip(blocks,R):
    a=np.array([q[:3] for q in b]); m=np.array([q[3]=='flat' for q in b])
    if len(a)<3: continue
    t=np.gradient(a[:,[0,2]],axis=0); t/=np.linalg.norm(t,axis=1)[:,None]+1e-9; n=np.stack([-t[:,1],t[:,0]],1)
    e={'interstate':4.0+1.6,'state':3.7+1.2,'arterial':5.5+1.0,'street':3.7+0.8,'ramp':2.8+1.0}[r['cls']]
    for sgn in (1,-1):
        g=bil(H,a[:,0]+n[:,0]*e*sgn,a[:,2]+n[:,1]*e*sgn); drop=(a[:,1]-0.6)-g
        K+=list(drop[m]); 
        if r['name'].startswith('Harbor'): KC+=list(drop[m])
K=np.array(K); KC=np.array(KC)
print('kerb wall height (all roads): median %.2f, 95%% %.2f, 99%% %.2f m; walls >0.3 m: %.1f%%' % (np.median(K),np.percentile(K,95),np.percentile(K,99),100*(K>0.3).mean()))
print('kerb wall height (Harbor City): median %.2f, 95%% %.2f, 99%% %.2f m; walls >0.3 m: %.1f%%' % (np.median(KC),np.percentile(KC,95),np.percentile(KC,99),100*(KC>0.3).mean()))
