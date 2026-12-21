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
    if mm.any(): bad[r['name']]+=int(mm.sum()); worst[r['name']]=max(worst.get(r['name'],0),float(fill[mm].max()))
F=np.array(F);G=np.array(G)
print('embankment over original ground: median %.2f, 95%% %.1f, 99%% %.1f, max %.1f m; >6 m: %d of %d' % (np.median(F),np.percentile(F,95),np.percentile(F,99),F.max(),(F>6).sum(),len(F)))
print('cut below original ground:       95%% %.1f, 99%% %.1f, max %.1f m' % (-np.percentile(F,5),-np.percentile(F,1),-F.min()))
print('above final ground: 99%% %.2f, 99.9%% %.2f, max %.2f; >1 m: %d' % (np.percentile(G,99),np.percentile(G,99.9),G.max(),(G>1).sum()))
for k,v in bad.most_common(8): print('  ',k,v,'worst %.0f'%worst[k])
