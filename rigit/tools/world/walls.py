#!/usr/bin/env python3
"""Where two roads run into each other on a bridge neither may keep its wall there: it would stand across the other one's lanes.
walls.py FILE.tobj ...: takes those walls out of the roads in the file ('bridge' becomes bridge_left, bridge_right or bridge_open: what is left standing). Needs roads5.pkl."""
import sys, pickle, numpy as np
from scipy.spatial import cKDTree
def open_sides(R):
    """for every road: per point two flags, wall wanted at +n and at -n; n = (-dz, dx)"""
    P, K, W, Y = [], [], [], []
    for k, r in enumerate(R):
        p, y = np.asarray(r['xz'], float), np.asarray(r['y'], float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        if s[-1] < 1: continue
        q = np.linspace(0, s[-1], int(s[-1]/2)+2); P.append(np.c_[np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])]); Y.append(np.interp(q, s, y)); K.append(np.full(len(q), k)); W.append(np.full(len(q), r['width']/2+.35))
    P, K, W, Y = np.vstack(P), np.concatenate(K), np.concatenate(W), np.concatenate(Y); T = cKDTree(P); out = []; n_ = 0
    for k, r in enumerate(R):
        p, y = np.asarray(r['xz'], float), np.asarray(r['y'], float); n = len(p); ok = np.ones((n, 2), bool); br = np.asarray(r.get('wall', r['bridge']), bool)
        if n < 2 or not br.any(): out.append(ok); continue
        for i in range(n-1):
            if not (br[i] or br[i+1]): continue
            d = p[i+1]-p[i]; L = np.linalg.norm(d)
            if L < .01: continue
            d /= L; m = np.array([-d[1], d[0]]); f = np.linspace(0, 1, max(2, int(L/1.5)+1))
            for e, sg in ((0, 1), (1, -1)):
                b = p[i]+(p[i+1]-p[i])*f[:, None]+sg*m*(r['width']/2+r['bwidth']*.5); h = y[i]+(y[i+1]-y[i])*f; D, J = T.query(b, 24, distance_upper_bound=6.5); g = np.isfinite(D); J = np.where(g, J, 0)
                if (g & (K[J] != k) & (D < W[J]) & (abs(Y[J]-h[:, None]) < 1.6)).any(): ok[i, e] = ok[i+1, e] = False
        n_ += int((~ok & br[:, None]).sum()); out.append(ok)
    return out, n_
NAME = {(True, True): 'bridge', (True, False): 'bridge_left', (False, True): 'bridge_right', (False, False): 'bridge_open'}
if __name__ == '__main__':
    R = pickle.load(open('roads5.pkl', 'rb'))
    for fn in sys.argv[1:]:
        L = open(fn).read().split('\n'); blocks = []; cur = None
        for i, l in enumerate(L):
            if l.startswith('begin_procedural_roads'): cur = []
            elif l.startswith('end_procedural_roads'): blocks.append(cur); cur = None
            elif cur is not None and l.count(',') >= 8: cur.append(i)
        assert len(blocks) == len(R) and all(len(b) == len(r['xz']) for b, r in zip(blocks, R)), (len(blocks), len(R))
        for r, b in zip(R, blocks): r['wall'] = np.array([L[i].split(', ')[-1].startswith('bridge') for i in b])
        ok, n = open_sides(R)
        for b, o in zip(blocks, ok):
            for i, q in zip(b, o):
                h, t = L[i].rsplit(', ', 1)
                if t.startswith('bridge'): L[i] = h+', '+NAME[(bool(q[0]), bool(q[1]))]
        open(fn, 'w').write('\n'.join(L)); print(fn, n, 'walls taken out')
