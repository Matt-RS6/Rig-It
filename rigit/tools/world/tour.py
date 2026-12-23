"""tour.py <name> <kmh> <road name> <x> <z> <metres> [back]: bot that drives along a road and measures bumps"""
import sys,os,pickle,numpy as np
n,kmh,name,x,z,L=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]),float(sys.argv[5]),float(sys.argv[6]); back=len(sys.argv)>7
R=pickle.load(open(os.environ.get('RIGIT_WORLD','/home/claude/world6')+'/roads5.pkl','rb')); best=min((r for r in R if name.lower() in r['name'].lower()),key=lambda r:np.linalg.norm(r['xz']-[x,z],axis=1).min())
p=best['xz']; y=best['y']; k=int(np.argmin(np.linalg.norm(p-[x,z],axis=1)))
if back: p=p[::-1]; y=y[::-1]; k=len(p)-1-k
p=p[k:]; y=y[k:]; s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; L=min(L,s[-1]-5); q=np.arange(0,L,18.); P=np.stack([np.interp(q,s,p[:,0]),np.interp(q,s,p[:,1])],1); Y=np.interp(q,s,y)
t=np.gradient(P,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; off=0 if best['cls'] in('interstate','ramp') else best['width']/4; P+=np.stack([-t[:,1],t[:,0]],1)*off
yaw=np.degrees(np.arctan2(t[0,1],-t[0,0])); print(best['name'],best['cls'],best['town'],'%.0f m'%L,'width',best['width'],'start',P[0],'grade max %.1f%%'%(100*np.abs(np.gradient(Y,q)).max()))
V=','.join('vector3(%.1f,%.2f,%.1f)'%(a,b+50,c) for (a,c),b in zip(P,Y))
open('/home/claude/ror/bots/_tour.as','w').write(open('/home/claude/ror/bots/tour.as').read().replace('{PTS}',V).replace('{YAW}','%.1f'%yaw).replace('{KMH}',kmh))
