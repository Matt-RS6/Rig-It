"""Which paint each piece of road gets: road_sheet.py has the pictures, traffic.py knows which way they drive and where a ramp runs beside the highway.
python3 paint.py  (after traffic.py)  ->  roads.tobj, with the kind behind the shape: "flat/3"; 16 more turns the picture over"""
import pickle, numpy as np, collections
from scipy.spatial import cKDTree as KD
R = pickle.load(open('roads5.pkl', 'rb')); I = pickle.load(open('paint.pkl', 'rb')); K = dict(street=0, state=1, solid=2, arterial=3, interstate=4, aux=5, ramp=6, lane=7, dirt=8)
arc = lambda p: np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
def dense(P, step=4.): P = np.asarray(P)[:, [0, 2]] if np.asarray(P).shape[1] == 3 else np.asarray(P); s = arc(P); q = np.linspace(0, s[-1], max(2, int(s[-1]/step)+1)); return np.c_[np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])], q
kind = []
for k, r in enumerate(R):
    c = r['cls']; n = len(r['xz']); a = np.full(n, K[c] if c != 'state' else K['solid'])
    if r['name'][:3] == 'FR-': a[:] = K['dirt']
    if c == 'ramp' and I['flip'].get(k): a += 16
    if c == 'interstate':
        s = arc(r['xz'])                                            # driven against its points; the picture knows that
        for e, on in enumerate(r['one']):
            if on: a[(s if e == 0 else s[-1]-s) < 122] = K['ramp']+16
    kind.append(a)
for k, P, hw in I['aux']:                                          # a lane beside the highway: no line between them but short dashes, and those belong to the highway
    q, _ = dense(P); T = KD(q); d = T.query(R[k]['xz'])[0]; m = d < 6; kind[k][m] = K['lane']+(16 if I['flip'].get(k) else 0)
    # not where the lane is still, or already, inside the one beside it
    h = R[hw]['xz']; d = T.query(h)[0]; H = KD(dense(h)[0]); gap = H.query(q)[0]; on = KD(q[(gap > 5.6)]) if (gap > 5.6).any() else None
    if on is not None: m = (on.query(h)[0] < 10.5) & (kind[hw] == K['interstate']); kind[hw][m] = K['aux']
over = collections.defaultdict(list)
for k, P, st in I['over']:
    if st: q, s = dense(P); over[k].append(q[np.any([(s >= a) & (s <= b) for a, b in st], axis=0)])
for k, Q in over.items(): m = KD(np.vstack(Q)).query(R[k]['xz'])[0] < 9; kind[k][m & (kind[k] != K['dirt'])] = K['state']
L = open('roads.tobj').read().split('\n'); k = -1; i = 0; out = []
for l in L:
    if l.startswith('begin_procedural_roads'): k += 1; i = 0
    elif l.count(',') == 9: l = l.split('/')[0].rstrip()+'/%d' % kind[k][i]; i += 1
    elif l.startswith('end_procedural_roads'): assert i == len(kind[k]), (k, i, len(kind[k]))
    out.append(l)
assert k == len(R)-1; open('roads.tobj', 'w').write('\n'.join(out)); names = {v: n for n, v in K.items()}; print('paint:', {names[int(a) & 15]+(' back' if a > 15 else ''): int(b) for a, b in zip(*np.unique(np.concatenate(kind), return_counts=True))})
