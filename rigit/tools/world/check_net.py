"""Looks for what a driver can't use: roads that end nowhere, that lie on each other, or that meet with a step.   python3 check_net.py [-v] [roads.pkl]"""
import sys, pickle, collections
import numpy as np
from scipy.spatial import cKDTree
def dense(q, step=4.):
    xz, y = np.asarray(q['xz'], float), np.asarray(q['y'], float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xz, axis=0), axis=1))]; t = np.linspace(0, d[-1], max(2, int(d[-1]/step)+1))
    return np.c_[np.interp(t, d, xz[:,0]), np.interp(t, d, xz[:,1]), np.interp(t, d, y)], t
def audit(R, verbose=False):
    P, own, along = [], [], []
    for i, q in enumerate(R): p, t = dense(q); P.append(p); own += [i]*len(p); along += list(t)
    A = np.vstack(P); own = np.array(own); along = np.array(along); w = np.array([q['width'] for q in R]); tree = cKDTree(A[:,:2]); out = dict(step=[], lies_on=[], dead=[])
    run = collections.defaultdict(list)
    for k, near in enumerate(tree.query_ball_point(A[:,:2], 14.)):
        i = own[k]; near = np.array(near); j = own[near]; ok = j != i
        if not ok.any(): continue
        near = near[ok]; j = j[ok]; d = np.linalg.norm(A[near,:2]-A[k,:2], axis=1); dy = abs(A[near,2]-A[k,2]); hit = d < (w[i]+w[j])*.5*.85
        for o in set(j[hit]):
            m = hit & (j == o); b = np.argmin(np.where(m, d, 1e9))
            if dy[b] < 4.2: run[i, o].append((along[k], d[b], dy[b], k))
    for (i, o), L in run.items():
        if R[i]['name'] == R[o]['name'] and R[i]['cls'] == 'interstate': continue
        L.sort(); s = np.array([a[0] for a in L]); cuts = np.flatnonzero(np.diff(s) > 9)+1
        for part in np.split(np.arange(len(L)), cuts):
            q = [L[a] for a in part]; length = q[-1][0]-q[0][0]; step = max(a[2] for a in q); mid = max(q, key=lambda a: a[2])[3]
            if step > .12: out['step'].append((R[i]['name'], R[i]['cls'], R[o]['name'], R[o]['cls'], round(step, 2), *A[mid,:2].round().astype(int)))
            if i < o and length > 1.6*(w[i]+w[o]) and 'ramp' not in (R[i]['cls'], R[o]['cls']): out['lies_on'].append((R[i]['name'], R[i]['cls'], R[o]['name'], R[o]['cls'], round(length), *A[q[len(q)//2][3],:2].round().astype(int)))
    for i, q in enumerate(R):
        for e in (0, -1):
            p = P[i][e]; near = [k for k in tree.query_ball_point(p[:2], w[i]*.5+9) if own[k] != i and abs(A[k,2]-p[2]) < 1.5]
            if not near: out['dead'].append((q['name'], q['cls'], q.get('town', ''), *p[:2].round().astype(int)))
    return out
if __name__ == '__main__':
    f = [a for a in sys.argv[1:] if a != '-v']; R = pickle.load(open(f[0] if f else 'roads5.pkl', 'rb')); out = audit(R)
    for k, t in (('step', 'meet with a step'), ('lies_on', 'lie on each other'), ('dead', 'end nowhere')):
        print(f'{len(out[k]):4d} {t}', dict(collections.Counter(' x '.join(sorted((a[1], a[3]))) if k != 'dead' else a[1] for a in out[k])))
        if '-v' in sys.argv: [print('    ', *a) for a in sorted(out[k], key=lambda a: -a[4] if k != 'dead' else a[1])[:25]]
