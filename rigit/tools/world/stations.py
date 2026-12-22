"""Picks gas station spots beside main roads in every town and city."""
import numpy as np, json, math
from common import *
H = np.load('height_roads.npy'); RM = np.load('roadmask.npy'); px = W/(N-1)
import cv2
road_d = cv2.distanceTransform((RM == 0).astype(np.uint8), cv2.DIST_L2, 5)*px
R = json.load(open('roads.json'))
want = {'metro': 6, 'capital': 3, 'town': 2}
out = []
for name, (cu, cv, kind, r) in CITIES.items():
    c = np.array([cu, cv])*W; got = []
    cands = []
    for rd in R:
        if rd['cls'] not in (('state', 'arterial', 'street') if kind == 'town' else ('state', 'arterial')): continue
        xz = np.array(rd['xz'])
        for i in range(2, len(xz)-2, 3):
            d = np.linalg.norm(xz[i]-c)
            if not (0.1*r*W < d < 1.8*r*W): continue
            t = xz[i+1]-xz[i-1]; t /= np.linalg.norm(t); n = np.array([-t[1], t[0]])
            for side in (1, -1):
                p = xz[i] + n*side*24
                j, k = int(p[1]/px+.5), int(p[0]/px+.5)
                win = H[j-4:j+5, k-4:k+5]
                if win.size == 0 or win.min() < 1.0 or np.ptp(win) > 3.0: continue
                if road_d[j, k] < 11: continue
                cands.append((abs(d-0.6*r*W), p, t, side))
    cands.sort(key=lambda a: a[0])
    for _, p, t, side in cands:
        if all(np.linalg.norm(p-q[0]) > 900 for q in got):
            got.append((p, t, side))
        if len(got) >= want[kind]: break
    for p, t, side in got:
        j, k = int(p[1]/px+.5), int(p[0]/px+.5)
        out.append(dict(town=name, x=float(p[0]), z=float(p[1]), y=float(H[j-4:j+5, k-4:k+5].max()), dirx=float(t[0]), dirz=float(t[1]), side=side))
json.dump(out, open('stations.json', 'w'), indent=1)
print(len(out), 'gas stations:', ', '.join(s['town'] for s in out))

# flatten a pad under each station
px = W/(N-1); Hn = H.copy(); RMd = cv2.dilate(RM, np.ones((7, 7), np.uint8))
for s in out:
    c = np.array([s['x'], s['z']]); r0, r1 = 26, 46
    i0, i1 = int((c[0]-r1)/px), int((c[0]+r1)/px)+1; j0, j1 = int((c[1]-r1)/px), int((c[1]+r1)/px)+1
    jj, ii = np.mgrid[j0:j1, i0:i1]; d = np.hypot(ii*px-c[0], jj*px-c[1])
    w = np.clip((r1-d)/(r1-r0), 0, 1); w = w*w*(3-2*w)
    keep = RMd[j0:j1, i0:i1] > 0         # don't touch road surfaces or their edges
    Hn[j0:j1, i0:i1] = np.where(keep, Hn[j0:j1, i0:i1], Hn[j0:j1, i0:i1]*(1-w) + s['y']*w)
np.save('height_roads.npy', Hn.astype(np.float32))
