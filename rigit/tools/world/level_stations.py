"""Gas stations: level the ground under each one to the height of its road, like sites.py does for the depots.
Run after roads (and straighten_i95.py), before buildings.py; then places.py."""
import numpy as np, json, math, cv2
from common import *
H = np.load('height_roads.npy'); RM = np.load('roadmask.npy'); px = W/(N-1); S = json.load(open('stations.json')); sites = json.load(open('sites.json'))
P = []                                              # every road point with its height
for l in open('roads.tobj'):
    if l.count(',') == 9: q = l.split(','); P.append((float(q[0]), float(q[1]), float(q[2]), q[9].strip()))
xz = np.array([[p[0], p[2]] for p in P]); y = np.array([p[1] for p in P]); flat = np.array([p[3] == 'flat' for p in P])
RMd = cv2.dilate(RM, np.ones((3, 3), np.uint8)); Hn = H.copy()
road_d = cv2.distanceTransform((RM == 0).astype(np.uint8), cv2.DIST_L2, 5)*px
def ang(s): return math.atan2(-s['dirz'], s['dirx'])+(0 if s['side'] > 0 else math.pi)
def room(s):                                        # metres between the building and the closest road that isn't its own
    a = ang(s); q = [(s['x']+x*math.cos(a)+z*math.sin(a), s['z']-x*math.sin(a)+z*math.cos(a)) for x in (-11, -5, 0, 5, 11) for z in (-8, 0, 6, 12, 18)]
    return min(road_d[int(b/px+.5), int(c/px+.5)] for c, b in q)
R = json.load(open('roads.json'))
for k, s in enumerate(S):
    if room(s) > 7.9: continue
    best = None
    for r in R:
        if r['cls'] not in ('state', 'arterial', 'street'): continue
        L = np.array(r['xz']); d = np.linalg.norm(L-[s['x'], s['z']], axis=1)
        for i in np.flatnonzero(d < 900):
            if i < 3 or i > len(L)-4: continue
            t = L[i+1]-L[i-1]; t /= np.linalg.norm(t)
            for side in (1, -1):
                n = np.array([-t[1], t[0]]); c = L[i]+n*side*24; q = dict(s, x=float(c[0]), z=float(c[1]), dirx=float(t[0]), dirz=float(t[1]), side=side)
                if any(math.hypot(c[0]-o['x'], c[1]-o['z']) < 130 for o in S[:k]+S[k+1:]+sites): continue
                j, e = int(c[1]/px+.5), int(c[0]/px+.5); win = H[j-5:j+6, e-5:e+6]
                if win.size < 121 or win.min() < 1.2 or room(q) < 11: continue
                cost = d[i]/60+np.ptp(win)*1.5+(3 if r['cls'] == 'street' else 0)
                if best is None or cost < best[0]: best = (cost, q)
    print('%s: a street ran through it, moved %.0f m' % (s['town'], math.hypot(best[1]['x']-s['x'], best[1]['z']-s['z']))); S[k] = best[1]
for s in S:
    yaw = math.atan2(-s['dirz'], s['dirx'])+(0 if s['side'] > 0 else math.pi); at = lambda x, z: np.array([s['x']+x*math.cos(yaw)+z*math.sin(yaw), s['z']-x*math.sin(yaw)+z*math.cos(yaw)])
    d = np.linalg.norm(xz-at(0, -24), axis=1)+(~flat)*1e6; near = np.argsort(d)[:4]; yr = float(np.average(y[near], weights=1/(d[near]+1)))
    slope = [float(y[np.argmin(np.linalg.norm(xz-at(q, -24), axis=1)+(~flat)*1e6)]-yr) for q in (-20, 20)]
    s['y'] = yr-.02; c = at(0, 4); r0, r1 = 27, 64
    i0, i1 = int((c[0]-r1)/px), int((c[0]+r1)/px)+2; j0, j1 = int((c[1]-r1)/px), int((c[1]+r1)/px)+2; jj, ii = np.mgrid[j0:j1, i0:i1]
    w = np.clip((r1-np.hypot(ii*px-c[0], jj*px-c[1]))/(r1-r0), 0, 1); w = w*w*(3-2*w); b = Hn[j0:j1, i0:i1]; keep = RMd[j0:j1, i0:i1] > 0
    # under the building and the canopy the pad always wins, also over the shoulder of a side street
    dx, dz = ii*px-s['x'], jj*px-s['z']; lx, lz = dx*math.cos(yaw)-dz*math.sin(yaw), dx*math.sin(yaw)+dz*math.cos(yaw); keep &= ~((np.abs(lx) < 20) & (lz > -14) & (lz < 27) & (RM[j0:j1, i0:i1] == 0))
    Hn[j0:j1, i0:i1] = np.where(keep, b, b*(1-w)+(s['y']-.04)*w)
    def g(p): i, j = p/px; a, e = int(i), int(j); u, v = i-a, j-e; return Hn[e, a]*(1-u)*(1-v)+Hn[e, a+1]*u*(1-v)+Hn[e+1, a]*(1-u)*v+Hn[e+1, a+1]*u*v
    e = [g(at(x, z))-s['y'] for x, z in ((-9, 6), (9, 6), (9, 18), (-9, 18), (-11, -9), (11, -9), (11, 3), (-11, 3), (0, 0), (-4, -3), (4, -3), (0, -15))]
    print('%-12s y %.1f  road falls %.1f / %.1f over 20 m  ground under it %.2f .. %.2f' % (s['town'], s['y'], *slope, min(e), max(e)))
np.save('height_roads.npy', Hn.astype(np.float32)); json.dump(S, open('stations.json', 'w'), indent=1)
