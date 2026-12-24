"""The lanes for the traffic: which way they go, how fast, what stands at their end and where they lead.   python3 traffic.py  ->  out/rigit_traffic.bin
Read by source/main/gameplay/Traffic.cpp. All little endian:
  'RITR' version:u32 lanes:u32, then per lane:
  class:u8 speed:u8(mph) control:u8(0 nothing, 1 stop sign, 2 light a, 3 light b, 4 give way) zone:u8  points:u16 next:u16  node:i32(junction at its end, -1)
  points * (x y z: f32)   next * (lane:u32)"""
import pickle, struct, math, collections
import numpy as np
from scipy.spatial import cKDTree as KD
from common import *
OFF = 50.; LIFT = {'street': .0, 'arterial': .030, 'state': .045, 'interstate': .0, 'ramp': -.012}
R = pickle.load(open('roads5.pkl', 'rb')); PL = pickle.load(open('plates.pkl', 'rb')); LIGHTS, STOPS = pickle.load(open('signals.pkl', 'rb')); PT = KD(np.array([p for p, *_ in PL]))
arclen = lambda p: np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
SPEED = {'interstate': 65, 'state': 50, 'arterial': 35, 'street': 25, 'ramp': 35}; SIDE = {'state': 2.0, 'arterial': 4.6, 'street': 2.1}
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
    for off in ((SIDE[c] if not back else -SIDE[c],) if c in SIDE else (0.,) if c == 'ramp' else (-1.9, 1.9)):
        q = P+nr*off; y = Y+K*off+.05+LIFT[c]+OFF; o = np.c_[q[:, 0], y, q[:, 1]]; o = o[::-1] if back else o
        i = len(lanes); z = r['zone'] or 0; sp = SPEED[c]; sp = 45 if c == 'arterial' and z >= 3 else 35 if c == 'street' and z == 4 else 30 if c == 'ramp' and 'loop' in r['name'] else 45 if c == 'ramp' and 'fly' in r['name'] or 'wye' in r['name'] else sp
        lanes.append(dict(c=c, sp=sp, ctl=ctl, z=int(z), P=o, node=(na if back else nb), k=k, off=off, back=back)); outof[nb if back else na].append(i); into[na if back else nb].append(i)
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
            if any(lanes[j]['c'] == 'interstate' for j in c) or a['c'] == 'ramp':        # on and off the highway by its right lane
                q = [j for j in c if not (a['c'] == 'interstate' and lanes[j]['c'] == 'ramp' and a['off'] > 0) and not (a['c'] == 'ramp' and lanes[j]['c'] == 'interstate' and lanes[j]['off'] > 0)]; c = q or c
        if not c and a['c'] not in ('interstate', 'ramp'): c = [j for j in outof[n] if lanes[j]['k'] == a['k'] and lanes[j]['back'] != a['back']]          # a dead end: round and back
        a['next'] = c; dead += not c; nx += len(c)
# two lanes that go on as one: the left one ends well before that and moves over, giving way (it used to end beside the other, and two cars stood there for good)
def cut(P, back):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; at = s[-1]-back; k = int(np.searchsorted(s, at)); q = P[k-1]+(P[k]-P[k-1])*(at-s[k-1])/max(s[k]-s[k-1], 1e-6); return np.vstack([P[:k], q]), np.vstack([q, P[k:]])
drops = 0
for i in range(len(lanes)):
    a = lanes[i]
    if a['c'] != 'interstate' or a['off'] >= 0 or len(a['next']) != 1 or lanes[a['next'][0]]['c'] != 'ramp': continue
    for j in into[a['node']]:
        b = lanes[j]; L = np.linalg.norm(np.diff(a['P'], axis=0), axis=1).sum()
        if b is a or b['c'] != 'interstate' or b['k'] != a['k'] or b['back'] != a['back'] or b['off'] <= 0 or b['next'] != a['next'] or L < 90: continue
        w = min(130., L*.4); m = dict(a); a1, m['P'] = cut(a['P'], w); node = 100000+drops; a.update(P=a1, node=node, ctl=0, next=[len(lanes)]); b.update(P=cut(b['P'], w+min(70., L*.25))[0], node=node, ctl=4, next=[len(lanes)]); lanes.append(m); drops += 1; break
print(drops, 'places where a highway lane ends')
for i, a in enumerate(lanes):
    if not a['next']: print('   leads nowhere:', R[a['k']]['name'], a['c'], a['P'][-1].round().tolist())
b = bytearray(struct.pack('<4sII', b'RITR', 1, len(lanes))); C = {'interstate': 0, 'state': 1, 'arterial': 2, 'street': 3, 'ramp': 4}
for a in lanes: b += struct.pack('<BBBBHHi', C[a['c']], a['sp'], a['ctl'], a['z'], len(a['P']), len(a['next']), a['node'])+a['P'].astype('<f4').tobytes()+np.array(a['next'], '<u4').tobytes()
open('out/rigit_traffic.bin', 'wb').write(b); tot = sum(np.linalg.norm(np.diff(a['P'], axis=0), axis=1).sum() for a in lanes)
print('traffic: %d lanes, %.0f km, %d ways on, %d lanes lead nowhere (%s), %.1f MB' % (len(lanes), tot/1000, nx, dead, dict(collections.Counter(a['c'] for a in lanes if not a['next'])), len(b)/1e6))
pickle.dump(lanes, open('lanes.pkl', 'wb'))
