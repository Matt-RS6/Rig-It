"""The lanes for the traffic: which way they go, how fast, what stands at their end and where they lead.   python3 traffic.py  ->  out/rigit_traffic.bin
Read by source/main/gameplay/Traffic.cpp. All little endian:
  'RITR' version:u32(2) lanes:u32, then per lane:
  class:u8 speed:u8(mph) control:u8(0 nothing, 1 stop sign, 2 light a, 3 light b, 4 give way) zone:u8  points:u16 next:u16  node:i32(junction at its end, -1)
  left:i32 right:i32(the lane beside it that goes the same way, -1)  from which to which metre it lies there: 4 * f32  flags:u8(1: it ends, get over before that)  stretches:u8 0:u16
  points * (x y z: f32)   next * (lane:u32)   stretches * (from to: f32)(the middle line is dashed: overtaking allowed)
The lanes lie where road_sheet.py paints them. Also written: paint.pkl, what paint.py needs to know."""
import pickle, struct, math, collections
import numpy as np
from scipy.spatial import cKDTree as KD
from common import *
OFF = 50.; LIFT = {'street': .0, 'arterial': .030, 'state': .045, 'interstate': .0, 'ramp': -.012}
R = pickle.load(open('roads5.pkl', 'rb')); PL = pickle.load(open('plates.pkl', 'rb')); LIGHTS, STOPS = pickle.load(open('signals.pkl', 'rb')); PT = KD(np.array([p for p, *_ in PL]))
arclen = lambda p: np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
DIRT = lambda r: r['name'][:3] == 'FR-'
SPEED = {'interstate': 65, 'state': 50, 'arterial': 35, 'street': 25, 'ramp': 35}; SIDE = {'state': (1.8,), 'arterial': (1.65, 4.75), 'street': (1.9,)}; HW = 1.85; TAPER = 115.      # inner lane first
for r in R: r['s'] = arclen(r['xz'])
sig = {(k, v, d): (o, 2+ph) for k, v, d, o, ph in LIGHTS}; stp = {(k, v, d): (o, 1) for k, v, d, o in STOPS}
def heading(r, s, d=6.): a, b = max(0, s-d), min(r['s'][-1], s+d); v = np.array([np.interp(b, r['s'], r['xz'][:, i])-np.interp(a, r['s'], r['xz'][:, i]) for i in (0, 1)]); return v/np.linalg.norm(v)
INT = [k for k, r in enumerate(R) if r['cls'] == 'interstate']; IP = np.vstack([R[k]['xz'] for k in INT]); IK = np.concatenate([np.full(len(R[k]['xz']), k) for k in INT]); IS = np.concatenate([R[k]['s'] for k in INT]); IY = np.concatenate([R[k]['y'] for k in INT]); IT = KD(IP)
def on_highway(p, y, reach=14.):
    """(road, s) of the carriageway a ramp end lies in"""
    best = None
    for i in IT.query_ball_point(p, reach+14):
        k = IK[i]; r = R[k]; t = heading(r, IS[i]); s = float(np.clip(IS[i]+(p-IP[i])@t, 0, r['s'][-1])); q = np.array([np.interp(s, r['s'], r['xz'][:, j]) for j in (0, 1)]); d = np.linalg.norm(p-q)
        if d < reach and abs(np.interp(s, r['s'], r['y'])-y) < 3 and (best is None or d < best[0]): best = (d, k, s)
    return best
# where every road is cut: junctions, and on interstates the places where ramps leave and join
cuts = [dict() for _ in R]                                      # s -> node
def node_of(p): d, i = PT.query(p); return int(i) if d < 9 else -1
flip = {}
for k, r in enumerate(R):
    L = r['s'][-1]; jn = np.flatnonzero(r['jn']).tolist() if r['jn'] is not None else []
    for v in sorted({0, len(r['xz'])-1, *jn}): cuts[k][float(r['s'][v])] = node_of(r['xz'][v])
NEXTID = len(PL); links = collections.defaultdict(list)          # node -> interstate places that belong to it
for k, r in enumerate(R):
    if r['cls'] != 'ramp': continue
    for e in (0, -1):
        s = float(r['s'][e]); h = on_highway(r['xz'][e], r['y'][e]) if not (cuts[k][s] >= 0 and any(R[k2]['cls'] not in ('ramp', 'interstate') and np.abs(R[k2]['xz']-r['xz'][e]).max(1).min() < 4 for k2 in range(0))) else None
        if h is None: continue
        near = [n for n in PT.query_ball_point(r['xz'][e], 10.)]
        # ends of interstates meet their own end ramps nose to nose
        d, k2, s2 = h; t = heading(R[k2], s2)*-1; q = heading(r, s, 14.)                   # traffic runs against the points of a carriageway
        if q@t < 0: flip[k] = True
        n = NEXTID; NEXTID += 1; cuts[k][s] = n; s2 = float(np.clip(s2, 0, R[k2]['s'][-1]))
        old = [a for a in cuts[k2] if abs(a-s2) < 6]
        if old: n = cuts[k2][old[0]] if cuts[k2][old[0]] >= len(PL) else n; cuts[k2][old[0]] = n; cuts[k][s] = n
        else: cuts[k2][s2] = n
# carriageways that end where a loop or ramp takes over are tied by the same rule (the ramp starts inside them)
lanes = []; into = collections.defaultdict(list); outof = collections.defaultdict(list)
def lane(k, a, b, back, na, nb):
    r = R[k]; c = r['cls']; L = b-a; za = zb = 0.; ctl = 0
    if c not in ('interstate',):
        def clear(s, n, d):
            v = int(np.argmin(np.abs(r['s']-s))); q = sig.get((k, v, d)) or stp.get((k, v, d))
            if n < 0: return 0., 0
            if q: return q[0]+5.4, q[1]
            if n >= len(PL): return 0., 0
            return 9., (4 if c == 'ramp' else 0)
        za, ca = clear(a, na, 1); zb, cb = clear(b, nb, -1); ctl = ca if back else cb
        if za+zb > L-6: f = max(0., (L-6)/(za+zb)); za *= f; zb *= f
        if L < 8: return
    s = np.unique(np.r_[a+za, b-zb, r['s'][(r['s'] > a+za+3) & (r['s'] < b-zb-3)]]); s = s[np.r_[True, np.diff(s) > 2.]] if len(s) > 2 else s
    P = np.c_[np.interp(s, r['s'], r['xz'][:, 0]), np.interp(s, r['s'], r['xz'][:, 1])]; t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]+1e-9; nr = np.c_[-t[:, 1], t[:, 0]]; Y = np.interp(s, r['s'], r['y']); K = np.interp(s, r['s'], r['bank'])
    k_w = r['width']/13. if r.get('median') else 1.                    # the four lanes by the ocean are wider
    if DIRT(r): k_w = 1.5/1.8                          # a forest road is narrower
    for off in (tuple((o if not back else -o)*k_w for o in SIDE[c]) if c in SIDE else (0.,) if c == 'ramp' else (-HW, HW)):
        if c == 'interstate':
            # next to the end that goes on as a ramp there is one lane, in the middle
            e0, e1 = r['one'][0] and a < 20, r['one'][1] and b > r['s'][-1]-20
            if off > 0 and (e0 or e1):
                k_ = (s > (a+TAPER+6 if e0 else -1)) & (s < (b-TAPER-6 if e1 else 1e9))
                if k_.sum() < 2 or np.ptp(s[k_]) < 60: continue
                s_, P_, nr_, Y_, K_ = s[k_], P[k_], nr[k_], Y[k_], K[k_]
            else: s_, P_, nr_, Y_, K_ = s, P, nr, Y, K
            f_ = np.ones(len(s_))
            for on_, d_ in ((e0, s_-a), (e1, b-s_)):
                if on_: q_ = np.clip((d_-5)/(TAPER-5), 0, 1); f_ = np.minimum(f_, q_*q_*(3-2*q_))
            o_ = (off*f_)[:, None]; q = P_+nr_*o_; y = Y_+K_*o_[:, 0]+.05+LIFT[c]+OFF; o = np.c_[q[:, 0], y, q[:, 1]][::-1]; i = len(lanes); z = r['zone'] or 0
            ends = off > 0 and e0; starts = off > 0 and e1                      # they drive against the points
            lanes.append(dict(c=c, sp=65, ctl=0, z=int(z), P=o, node=-1 if ends else na, k=k, off=off, back=True, seg=(k, a, True), ends=ends)); 
            if not starts: outof[nb].append(i)
            if not ends: into[na].append(i)
            continue
        q = P+nr*off; y = Y+K*off+.05+LIFT[c]+OFF; o = np.c_[q[:, 0], y, q[:, 1]]; o = o[::-1] if back else o
        i = len(lanes); z = r['zone'] or 0; sp = SPEED[c]; sp = 30 if DIRT(r) else 50 if r.get('median') else 45 if c == 'arterial' and z >= 3 else 35 if c == 'street' and z == 4 else 30 if c == 'ramp' and 'loop' in r['name'] else 45 if c == 'ramp' and 'fly' in r['name'] or 'wye' in r['name'] else sp
        lanes.append(dict(c=c, sp=sp, ctl=ctl, z=int(z), P=o, node=(na if back else nb), k=k, off=off, back=back, seg=(k, a, back), ends=False, node0=(nb if back else na))); outof[nb if back else na].append(i); into[na if back else nb].append(i)
for k, r in enumerate(R):
    q = sorted(cuts[k].items())
    for (a, na), (b, nb) in zip(q[:-1], q[1:]):
        if b-a < 5: continue
        if r['cls'] == 'interstate':
            if not (b-a < 26 and (a < .1 or b > r['s'][-1]-.1)): lane(k, a, b, True, na, nb)              # the last few metres of a bridge that goes on as a ramp
        elif r['cls'] == 'ramp': lane(k, a, b, flip.get(k, False), na, nb)
        else: lane(k, a, b, False, na, nb); lane(k, a, b, True, na, nb)
dir_ = lambda P, e: (lambda v: v/(np.linalg.norm(v)+1e-9))((P[1]-P[0] if e == 0 else P[-1]-P[-2])[[0, 2]])
dead = 0; nx = 0
for n, L in into.items():
    for i in L:
        a = lanes[i]; d = dir_(a['P'], -1); c = []
        if n >= 0:
            for j in outof[n]:
                b = lanes[j]
                if b['k'] == a['k'] and b['back'] != a['back']: continue                           # no turning round
                if a['c'] == b['c'] == 'interstate' and a['off'] != b['off']: continue
                v = b['P'][0]-a['P'][-1]; e = dir_(b['P'], 0)
                if d@e < (.3 if 'interstate' in (a['c'], b['c']) else -.75) or np.hypot(v[0], v[2]) > 75: continue
                c.append(j)
            if a['c'] not in ('interstate', 'ramp') and c:                       # left from the inner lane, right from the outer one, and into the like
                def turn(j): e = dir_(lanes[j]['P'], 0); si = d[0]*e[1]-d[1]*e[0]; return 0 if d@e > .72 else 1 if si > 0 else -1
                inner = lambda q: abs(q['off']) < 3; two = lambda q: q['c'] == 'arterial'; T_ = {j: turn(j) for j in c}; sides = set(T_.values())
                def fits(j):
                    b, t = lanes[j], T_[j]
                    if two(a) and t == -1 and not inner(a) and sides != {-1}: return False
                    if two(a) and t == 1 and inner(a) and sides != {1}: return False
                    if two(b): return inner(b) == (t == -1 if not two(a) else inner(a) if t == 0 or len(sides) == 1 else t == -1) if not (t == 0 and not two(a)) else True
                    return True
                q = [j for j in c if fits(j)]
                if not q: q = [j for j in c if not two(lanes[j]) or inner(lanes[j]) == inner(a)]
                c = q or c
            if any(lanes[j]['c'] == 'interstate' for j in c) or a['c'] == 'ramp':        # on and off the highway by its right lane
                q = [j for j in c if not (a['c'] == 'interstate' and lanes[j]['c'] == 'ramp' and a['off'] > 0) and not (a['c'] == 'ramp' and lanes[j]['c'] == 'interstate' and lanes[j]['off'] > 0)]; c = q or c
        if not c and a['c'] not in ('interstate', 'ramp'): c = [j for j in outof[n] if lanes[j]['k'] == a['k'] and lanes[j]['back'] != a['back']]          # a dead end: round and back
        a['next'] = c; dead += not c; nx += len(c)
# ---- a ramp along the highway is a lane beside it: cut there, quicker, and whoever is in it has to get over (or has just left)
def arc(P): return np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
def split(P, at): s = arc(P); k = int(np.searchsorted(s, at)); q = P[k-1]+(P[k]-P[k-1])*(at-s[k-1])/max(s[k]-s[k-1], 1e-6); return np.vstack([P[:k], q]), np.vstack([q, P[k:]])
def beside(A, B, most=8.2):
    """For every point of A: how far it lies from B, how far along B, and whether that is really beside it"""
    a, b = A[:, [0, 2]], B[:, [0, 2]]; sb = arc(B); best = np.full(len(a), 1e9); at = np.zeros(len(a)); dirb = np.zeros((len(a), 2)); inside = np.zeros(len(a), bool); yb = np.zeros(len(a))
    for k in range(len(b)-1):
        v = b[k+1]-b[k]; n = v@v
        if n < 1e-6: continue
        t = ((a-b[k])@v)/n; u = np.clip(t, 0, 1); q = b[k]+u[:, None]*v; d = np.linalg.norm(a-q, axis=1); m = d < best; best[m] = d[m]; at[m] = sb[k]+u[m]*(sb[k+1]-sb[k]); dirb[m] = v/np.sqrt(n); inside[m] = ((t[m] > -.02) | (k > 0)) & ((t[m] < 1.02) | (k < len(b)-2)); yb[m] = B[k, 1]+u[m]*(B[k+1, 1]-B[k, 1])
    ta = np.gradient(a, axis=0); ta /= np.linalg.norm(ta, axis=1)[:, None]+1e-9; return best, at, (best < most) & inside & ((ta*dirb).sum(1) > .97) & (np.abs(A[:, 1]-yb) < 1.4)
def fine(P, step=5.): s = arc(P); q = np.linspace(0, s[-1], max(2, int(s[-1]/step)+1)); return q, np.c_[[np.interp(q, s, P[:, i]) for i in range(3)]].T
for a in lanes: a.setdefault('next', []); a.update(left=-1, right=-1, lr=[0., 0., 0., 0.], over=[])
AUX = []; new = 0
for i in range(len(lanes)):
    a = lanes[i]
    if a['c'] != 'ramp': continue
    q, F = fine(a['P']); L = q[-1]
    # joining: the lane of the highway that comes to the same place
    for j in [j for j in into[a['node']] if a['next'] and lanes[j]['c'] == 'interstate' and lanes[j]['off'] < 0 and set(a['next']) & set(lanes[j]['next'])] if a['node'] >= 0 else []:
        d, at, ok = beside(F, lanes[j]['P']); k = len(ok)
        while k > 0 and ok[k-1]: k -= 1
        if k >= len(ok) or L-q[k] < 70: continue
        m = dict(a, lr=[0.]*4, over=[]); mine = i
        if q[k] > 25: P1, P2 = split(a['P'], q[k]); a.update(P=P1, node=200000+new, ctl=0, next=[len(lanes)]); m['P'] = P2; mine = len(lanes); lanes.append(m); new += 1
        else: m = a
        L2 = arc(m['P'])[-1]; m.update(sp=60, left=j, ends=True, ctl=4); m['lr'][:2] = [0., L2]; AUX.append((mine, j)); break
    else:
        for j in [j for e in into[a['node0']] if lanes[e]['c'] == 'interstate' and i in lanes[e]['next'] for j in lanes[e]['next'] if lanes[j]['c'] == 'interstate' and lanes[j]['off'] < 0]:
            d, at, ok = beside(F, lanes[j]['P']); k = 0
            while k < len(ok) and ok[k]: k += 1
            if k < 1 or q[k-1] < 70: continue
            if L-q[k-1] > 25: P1, P2 = split(a['P'], q[k-1]); m = dict(a, P=P2, lr=[0.]*4, over=[], left=-1); a.update(P=P1, node=200000+new, ctl=0, next=[len(lanes)]); lanes.append(m); new += 1
            a['sp'] = 60; AUX.append((i, j)); break
print(len(AUX), 'lanes beside a highway to get on or off, %.0f m on average' % np.mean([arc(lanes[i]['P'])[-1] for i, _ in AUX]))
# ---- neighbours
segs = collections.defaultdict(list)
for i, a in enumerate(lanes):
    if a['c'] in ('interstate', 'arterial'): segs[a['seg']].append(i)
for S in segs.values():
    if len(S) != 2: continue
    for i, j in (S, S[::-1]):
        a, b = lanes[i], lanes[j]; q, F = fine(a['P']); d, at, ok = beside(F, b['P'], 4.6); ok = np.flatnonzero(ok)
        if len(ok) < 3: continue
        lo, hi = float(q[ok[0]]), float(q[ok[-1]])
        # the smaller |off| is the left lane of a street; on a carriageway they drive against the points, so the right lane has the negative one
        left = (abs(b['off']) < abs(a['off'])) if a['c'] == 'arterial' else b['off'] > a['off']; a['left' if left else 'right'] = j; a['lr'][0 if left else 2] = lo; a['lr'][1 if left else 3] = hi
print(sum(a['ends'] for a in lanes), 'lanes that end,', sum(a['left'] >= 0 or a['right'] >= 0 for a in lanes), 'with one beside them')
# ---- where the middle line of a country road is dashed: straight enough, and no junction near
def stretches(P):
    q, F = fine(P, 10.); t = np.gradient(F[:, [0, 2]], axis=0); h = np.unwrap(np.arctan2(t[:, 1], t[:, 0])); g = np.gradient(F[:, 1], q); n = len(q); ok = np.zeros(n, bool)
    for k in range(n): a, b = max(0, k-8), min(n-1, k+18); ok[k] = np.ptp(h[a:b+1]) < .22 and np.ptp(g[a:b+1]) < .045 and 70 < q[k] < q[-1]-70
    o = []
    for run in np.split(np.flatnonzero(ok), np.flatnonzero(np.diff(np.flatnonzero(ok)) > 1)+1) if ok.any() else []:
        if q[run[-1]]-q[run[0]] > 150: o.append((float(q[run[0]]), float(q[run[-1]])))
    return o
for a in lanes:
    if a['c'] == 'state': a['over'] = stretches(a['P'])[:200]
for i, a in enumerate(lanes):
    if not a['next'] and not a['ends']: print('   leads nowhere:', R[a['k']]['name'], a['c'], a['P'][-1].round().tolist())
b = bytearray(struct.pack('<4sII', b'RITR', 2, len(lanes))); C = {'interstate': 0, 'state': 1, 'arterial': 2, 'street': 3, 'ramp': 4}
for a in lanes: b += struct.pack('<BBBBHHi', C[a['c']], a['sp'], a['ctl'], a['z'], len(a['P']), len(a['next']), a['node'])+struct.pack('<iiffffBBH', a['left'], a['right'], *a['lr'], int(a['ends']), len(a['over']), 0)+a['P'].astype('<f4').tobytes()+np.array(a['next'], '<u4').tobytes()+np.array(a['over'], '<f4').tobytes()
open('out/rigit_traffic.bin', 'wb').write(b); tot = sum(np.linalg.norm(np.diff(a['P'], axis=0), axis=1).sum() for a in lanes)
print('traffic: %d lanes, %.0f km, %d ways on, %d lanes lead nowhere (%s), %.1f MB' % (len(lanes), tot/1000, nx, dead, dict(collections.Counter(a['c'] for a in lanes if not a['next'])), len(b)/1e6))
pickle.dump(lanes, open('lanes.pkl', 'wb'))
pickle.dump(dict(flip=dict(flip), aux=[(lanes[i]['k'], lanes[i]['P'], lanes[j]['k']) for i, j in AUX], over=[(a['k'], a['P'], a['over']) for a in lanes if a['c'] == 'state']), open('paint.pkl', 'wb'))
