"""Every junction is one flat plate, tilted the way the land goes.
Roads used to meet as level strips on a slope: a road climbing at 6 % stood a foot over the lane it crossed. Here each junction gets a
plane that has the grade of every road in it, as real intersections have. Within the junction the roads lie in that plane, and lean
with it; further out they turn back into themselves.   tilt(ROADS) changes xz, y, and adds bank (rise per metre to the right), flat, stop"""
import numpy as np
from scipy.spatial import cKDTree
WEIGHT = {'interstate': 1000., 'state': 12., 'arterial': 4., 'ramp': 1.5, 'street': 1.}; BLEND = {'interstate': 0., 'state': 38., 'arterial': 24., 'ramp': 30., 'street': 18.}
arclen = lambda p: np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
sm = lambda t: (lambda q: q*q*(3-2*q))(np.clip(t, 0, 1))
def at(r, s): return np.array([np.interp(s, r['s'], r['xz'][:, 0]), np.interp(s, r['s'], r['xz'][:, 1])])
def slope(r, s, d=9.): a, b = max(0, s-d), min(r['s'][-1], s+d); return (np.interp(b, r['s'], r['y'])-np.interp(a, r['s'], r['y']))/(b-a)
def heading(r, s, d=5.): v = at(r, min(r['s'][-1], s+d))-at(r, max(0, s-d)); return v/np.linalg.norm(v)

def junctions(R):
    """[(place, [(road, s, is it an end)])]: where roads share a point, and where one ends on another"""
    pts = []; who = []
    for k, r in enumerate(R):
        n = len(r['xz'])-1; idx = {0, n} | (set(np.flatnonzero(r['jn']).tolist()) if r['jn'] is not None else set())
        for i in idx: pts.append(r['xz'][i]); who.append((k, float(r['s'][i]), i in (0, n)))
    P = np.array(pts); T = cKDTree(P); seen = np.full(len(P), -1); J = []
    for a in range(len(P)):
        if seen[a] >= 0: continue
        g = [a]; seen[a] = len(J)
        for q in g:
            for b in T.query_ball_point(P[q], 3.2):
                if seen[b] < 0 and abs(np.interp(who[b][1], R[who[b][0]]['s'], R[who[b][0]]['y'])-np.interp(who[a][1], R[who[a][0]]['s'], R[who[a][0]]['y'])) < 3: seen[b] = len(J); g.append(b)
        J.append((P[g].mean(0), [who[b] for b in g]))
    # ends that touch another road along its length
    A = np.vstack([np.c_[r['xz'], r['y']] for r in R]); O = np.concatenate([np.full(len(r['xz']), k) for k, r in enumerate(R)]); S = np.concatenate([r['s'] for r in R]); T = cKDTree(A[:, :2]); out = []
    for p, m in J:
        own = {k for k, *_ in m}; y0 = np.mean([np.interp(s, R[k]['s'], R[k]['y']) for k, s, _ in m])
        if len(own) == 1 or all(R[k]['cls'] == 'ramp' for k in own):
            best = {}
            for i in T.query_ball_point(p, 26.):
                k = O[i]
                if k in own or abs(A[i, 2]-y0) > 3.: continue
                r = R[k]; s = S[i]; t = heading(r, s); s = float(np.clip(s+(p-at(r, s))@t, 0, r['s'][-1])); d = np.linalg.norm(p-at(r, s))
                if d < r['width']/2+5 and (k not in best or d < best[k][0]): best[k] = (d, s)
            for k, (d, s) in best.items(): m = m+[(k, s, s < 1 or s > R[k]['s'][-1]-1)]
        if len({k for k, *_ in m}) > 1 or len(m) > 1: out.append((p, m))
    return out

def tilt(R):
    for r in R: r['s'] = arclen(r['xz']); r['at'] = []; r['bank'] = np.zeros(len(r['xz'])); r['flat'] = np.zeros(len(r['xz']), bool)
    J = junctions(R); lean = []; plates = []
    for p, m in J:
        E = []
        for k, s, end in m:
            r = R[k]; t = heading(r, s); E.append((k, s, t, slope(r, s), WEIGHT[r['cls']], np.interp(s, r['s'], r['y'])))
        W = np.array([e[4] for e in E]); t = np.array([e[2] for e in E]); g = np.array([e[3] for e in E]); top = max(E, key=lambda e: e[4])
        if R[top[0]]['cls'] == 'interstate': G = top[2]*top[3]; y0 = top[5]                                  # nobody tilts an interstate
        else:
            n = np.array([-top[2][1], top[2][0]]); A = np.vstack([t*np.sqrt(W)[:, None], n*np.sqrt(W.max()*.02)]); G = np.linalg.lstsq(A, np.r_[g*np.sqrt(W), 0], rcond=None)[0]; G *= min(1, .085/max(1e-9, np.linalg.norm(G))); y0 = (W*[e[5] for e in E]).sum()/W.sum()
        lean.append(np.linalg.norm(G)); plates.append((p, y0, G))
        for k, s, tt, _, _, _ in E:
            w = R[k]['width']; z = 5.
            for k2, s2, t2, *_ in E:
                sn = abs(tt[0]*t2[1]-tt[1]*t2[0]); cs = abs(tt@t2)
                if k2 != k and sn > .2: z = max(z, (R[k2]['width']/2+1.2+w/2*cs)/sn)
            if any(R[e[0]]['name'].endswith(' end') for e in E): z = 24.                                      # the two halves run together here
            if R[k]['cls'] != 'interstate': R[k]['at'].append((s, min(z, 26.), p, y0, G))
    for r in R:
        if not r['at']: continue
        B = BLEND[r['cls']]; L = r['s'][-1]; q = [r['s']]
        for s, z, *_ in r['at']: q.append(s+np.r_[-z-B*np.array([1, .75, .5, .25, 0]), 0, z+B*np.array([0, .25, .5, .75, 1])])
        keep = np.r_[[a[0] for a in r['at']], 0, L]; q = np.sort(np.concatenate(q)); q = q[(q >= 0) & (q <= L)]; new = [0.]
        hard = np.unique(np.clip(np.round(np.concatenate([[s-z, s, s+z] for s, z, *_ in r['at']]+[[0, L]]), 3), 0, L))
        cand = np.unique(np.r_[np.round(q, 3), hard]); isn = np.isin(cand, hard); sel = []
        for v, h in zip(cand, isn):
            if sel and v-sel[-1][0] < 2.4:
                if h and not sel[-1][1]: sel[-1] = (v, h)
                elif h and v-sel[-1][0] > .8: sel.append((v, h))
                continue
            sel.append((v, h))
        s = np.array([a[0] for a in sel]); s[0] = 0; s[-1] = L; P = np.c_[np.interp(s, r['s'], r['xz'][:, 0]), np.interp(s, r['s'], r['xz'][:, 1])]; own = np.interp(s, r['s'], r['y']); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]+1e-9; nr = np.c_[-t[:, 1], t[:, 0]]
        WW = np.zeros(len(s)); Y = np.zeros(len(s)); K = np.zeros(len(s)); fl = np.zeros(len(s), bool)
        for sj, z, p, y0, G in r['at']: d = np.abs(s-sj); w = sm((z+B-d)/B); w = np.where(d <= z+.01, 1., w)*np.where(d <= z+.01, 6., 1.); WW += w; Y += w*(y0+(P-p)@G); K += w*(nr@G); fl |= d <= z+2.5
        c = np.maximum(1-WW, 0); D = np.maximum(WW, 1.); nb = lambda a: np.interp(s, r['s'], a.astype(float)) > .01
        r['bridge'] = nb(r['bridge']); r['tunnel'] = nb(r['tunnel']); r['y'] = (own*c+Y)/np.where(WW < 1, 1., WW); r['bank'] = K/D; j = np.zeros(len(s), bool); j[[int(np.argmin(np.abs(s-a[0]))) for a in r['at']]] = True; r['jn'] = j if r['jn'] is not None else None; r['xz'] = P; r['flat'] = fl; r['s'] = s
    print('%d junctions, leaning %.1f%% on average, 99%% under %.1f%%' % (len(J), 100*np.mean(lean), 100*np.percentile(lean, 99)))
    for r in R: r.pop('at')
    return plates                             # place, height, and how it rises to the east and south
