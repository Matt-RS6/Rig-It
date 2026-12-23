"""Picks gas station spots beside main roads in every town and levels the ground there. A station stands on a level lot that
starts right behind the sidewalk; two driveways lead down to the edge of the road (lots.py makes that surface).
Station frame: +x along the road, +z away from it, middle of the canopy at z = -3, the lot from z = LOT0 on.
python3 stations.py  (after finish5.py and tunnels.py)  ->  stations.json, height_roads.npy"""
import numpy as np, json, math, pickle
from common import *
from scipy.spatial import cKDTree as KD
import lots
H = np.load('height_roads.npy').astype(np.float64); px = W/(N-1); R = pickle.load(open('roads5.pkl', 'rb'))
arclen = lambda p: np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
RP = np.vstack([r['xz'] for r in R]); RI = np.concatenate([np.full(len(r['xz']), i) for i, r in enumerate(R)]); RT = KD(RP)
SITES = json.load(open('sites.json')) if __import__('os').path.exists('sites.json') else []
def hs(p): q = np.clip(np.atleast_2d(p)/px, 0, N-1.001); i = q[:, 0].astype(int); j = q[:, 1].astype(int); a = q[:, 0]-i; b = q[:, 1]-j; return H[j, i]*(1-a)*(1-b)+H[j, i+1]*a*(1-b)+H[j+1, i]*(1-a)*b+H[j+1, i+1]*a*b
want = {'metro': 6, 'capital': 3, 'town': 2}; out = []
for name, (cu, cv, kind, r) in CITIES.items():
    c = np.array([cu, cv])*W; cands = []
    for i, rd in enumerate(R):
        if rd['cls'] not in ('state', 'arterial') + (('street',) if kind == 'town' else ()) or 'exit' in rd['name']: continue
        xz, y = rd['xz'], rd['y']; s = arclen(xz); m = np.linalg.norm(xz-c, axis=1)
        if s[-1] < 70 or m.min() > 1.9*r*W: continue
        jn = s[rd['jn']] if rd['jn'] is not None else s[[0, -1]]; jn = np.r_[jn, 0, s[-1]]
        for q in np.arange(34, s[-1]-34, 9.):
            if np.abs(jn-q).min() < 34: continue                       # a junction in front of it
            k = [np.interp(q+d, s, xz[:, 0]) for d in (-24, 0, 24)], [np.interp(q+d, s, xz[:, 1]) for d in (-24, 0, 24)]; a, p, b = np.stack(k, 1); d = np.linalg.norm(p-c)
            if not (0.1*r*W < d < 1.8*r*W): continue
            t = (b-a)/np.linalg.norm(b-a)
            if abs((p-a)@np.array([-t[1], t[0]])) > .5: continue        # in a bend
            yy = np.interp(q+np.arange(-22, 23, 4.), s, y); fall = np.ptp(yy); w = np.flatnonzero((s > q-30) & (s < q+30))
            if fall > .75 or (len(w) and rd['bridge'][w].any()): continue
            edge = rd['width']/2+rd['bwidth']
            for side in (1, -1):
                n = np.array([-t[1], t[0]])*side; e = np.array([n[1], -n[0]]); D = edge+lots.WALK-lots.LOT0; O = p+n*D
                G = np.array([O+e*x+n*z for x in (-22, -11, 0, 11, 22) for z in (-15, -6, 4, 14, 23)]); g = hs(G)
                if g.min() < 2.0 or g.max()-g.min() > 6: continue
                dd, kk = RT.query(G, 6)                                  # no other road on it
                if any(RI[k2] != i and d2 < 13 for a2, b2 in zip(dd, kk) for d2, k2 in zip(a2, b2)) or (dd[5:] < edge+1).any(): continue
                if any(math.hypot(O[0]-q_['x'], O[1]-q_['z']) < 120 for q_ in SITES) or min(math.hypot(O[0]-a_, O[1]-b_) for a_, b_ in ((21036.28, 20816.02), (26370.30, 16400.50))) < 75: continue       # the livery shops
                cost = abs(d-.6*r*W)/(r*W)*4+fall*4+np.abs(g-yy.mean()).max()*.8+(1.5 if rd['cls'] == 'street' else 0)
                cands.append((cost, O, e, n, i, float(q), float(np.interp(q, s, y)), fall, D, edge))
    cands.sort(key=lambda a: a[0]); got = []
    for gap in (900, 500):
        for q in cands:
            if len(got) < want[kind] and all(np.linalg.norm(q[1]-g[1]) > gap for g in got): got.append(q)
    for cost, O, e, n, i, q, yr, fall, D, edge in got: out.append(dict(town=name, x=float(O[0]), z=float(O[1]), y=yr+.06, yaw=math.degrees(math.atan2(-e[1], e[0])), road=i, at=q, D=float(D), edge=float(edge), fall=round(float(fall), 2)))
    if len(got) < want[kind]: print('  only', len(got), 'of', want[kind], 'in', name)
K = np.load('roadmask.npy') > 0                         # ground nothing later may touch: roads and these lots
for s in out: lots.level(H, lots.frame(s), lots.STATION, s['y'], R[s['road']], s['at'], s['D'], RT, RP, RI, R, K)
json.dump(out, open('stations.json', 'w'), indent=1); np.save('height_roads.npy', H.astype(np.float32)); np.save('keepmask.npy', K.astype(np.uint8)); print(len(out), 'gas stations, road falls at most %.2f m along the front' % max(s['fall'] for s in out))
