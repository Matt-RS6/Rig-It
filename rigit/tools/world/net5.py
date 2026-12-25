"""The road network, second version: every road is part of one connected net.
Interstates stay where they were, their junctions come from interchange.py. Everything else is new: each town is a street lattice, bent a little
with distance, where every line ends at another road; state routes run from town to town through the exits; heights come from
one big fit, so crossings are level and there are no kinks.  python3 net5.py  ->  net5.pkl (then finish5.py)"""
import sys, os, json, pickle, time, collections
from roadlib import *; from roadlib import _KD
from scipy.spatial import cKDTree as KD
from shapely.geometry import LineString, Point, MultiLineString
from shapely.strtree import STRtree
T0 = time.time()
def unit(v): return v/(np.linalg.norm(v)+1e-12)
def arclen(p): return np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]

# ------------------------------------------------------------------ interstates and interchanges as built
OLDJ = json.load(open('old_roads.json')); bl = []; cur = None
for l in open('old_roads.tobj'):
    s = l.strip()
    if s.startswith('begin'): cur = []
    elif s.startswith('end'): bl.append(cur); cur = None
    elif cur is not None and s.count(',') == 9: q = s.split(','); cur.append((float(q[0]), float(q[1])-.05, float(q[2]), q[9].strip()))
HW = {}; SYSRAMPS = []; OLDSR7 = None
for r, b in zip(OLDJ, bl):
    P = np.array([q[:3] for q in b]); t = np.array([q[3] for q in b])
    d = dict(name=r['name'], cls=r['cls'], xz=P[:, [0, 2]], y=P[:, 1], bridge=t == 'bridge', tunnel=t == 'both')
    if r['cls'] == 'interstate': HW.setdefault(r['name'], []).append(d)
    elif r['name'].startswith(('cloverleaf', 'trumpet')): SYSRAMPS.append(d)
    elif r['name'] == 'SR-7': OLDSR7 = d
sysp = np.vstack([r['xz'] for r in SYSRAMPS])
LINE = {}
for n, (a, b) in HW.items():
    c = (a['xz']+b['xz'][::-1])/2; y = (a['y']+b['y'][::-1])/2; br = a['bridge'] & b['bridge'][::-1]; tu = a['tunnel'] | b['tunnel'][::-1]
    # take the kinks out: where it turns tighter than 280 m, and no interchange or tunnel is near
    for _ in range(60):
        v1 = np.diff(c, axis=0); h = np.unwrap(np.arctan2(v1[:, 1], v1[:, 0])); k = np.r_[0, np.abs(np.diff(h)), 0]/25
        w = np.convolve((k > 1/300).astype(float), np.ones(25)/6, 'same').clip(0, 1); w *= ~tu; w[:3] = w[-3:] = 0
        if w.max() < .1: break
        m = c.copy(); m[1:-1] = (c[:-2]+2*c[1:-1]+c[2:])/4; c = c*(1-w[:, None])+m*w[:, None]
    # in Ashburn it runs in a cutting, so the avenues pass over it at street level
    if n == 'I-95':
        s = arclen(c); u, v = c[:, 0]/W, c[:, 1]/W; dip = np.zeros(len(c))
        for v0, v1_ in ((.458, .4935), (.529, .566), (.603, .652)): dip = np.maximum(dip, np.clip(np.minimum(v-v0, v1_-v)*W/230, 0, 1))
        dip = dip*dip*(3-2*dip); y = y-6.3*dip
    LINE[n] = (c, y, br, tu)
for n in LINE:                                        # one flowing height line each: gentle where it is free, unchanged at the interchanges and in tunnels
    c, y, br, tu = LINE[n]; free = np.ones(len(c)); free[tu] = 0; free = np.minimum(free, np.convolve(free, np.ones(9)/9, 'same')); q = y.copy()
    for _ in range(70): z = q.copy(); z[1:-1] = (q[:-2]+2*q[1:-1]+q[2:])/4; q = q+(z-q)*free
    LINE[n] = (c, q, br, tu); s_ = arclen(c); print('  %s steepest %.1f%%, sharpest change %.1f%% (was %.1f%%)' % (n, 100*np.abs(np.diff(q)/np.diff(s_)).max(), 100*np.abs(np.diff(np.diff(q)/np.diff(s_))).max(), 100*np.abs(np.diff(np.diff(y)/np.diff(s_))).max()))
import interchange; SYSRAMPS = interchange.build(LINE); sysp = np.vstack([r['xz'] for r in SYSRAMPS]); ST = KD(sysp)
if 'junctions' in sys.argv: pickle.dump((LINE, SYSRAMPS), open('junctions.pkl', 'wb')); sys.exit()
CENTER.clear(); CENTER.update({n: (v[0], v[1]) for n, v in LINE.items()})
HWT = {n: KD(v[0]) for n, v in LINE.items()}; ALLH = np.vstack([v[0] for v in LINE.values()]); HT = KD(ALLH)
JX = [np.array(p)*W for p in JCT.values()]

# Highway 1 along the ocean of Ashburn: the line of the shore, a street's depth inland, straight over the mouth of the river
def shoreline(inland=118.):
    """The line that far from the water all the way round the island, clockwise as seen on the map: the flat strip behind the beach, some five metres up"""
    sea = (H0 < .9).astype(np.uint8); n_, lab, st_, _ = cv2.connectedComponentsWithStats(sea); sea = lab == (1+np.argmax(st_[1:, 4])); k = int(420/px); el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*k+1, 2*k+1))
    d = cv2.distanceTransform(cv2.morphologyEx((~sea).astype(np.uint8), cv2.MORPH_CLOSE, el), cv2.DIST_L2, 5)*px; c = max(cv2.findContours((d > inland).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=len)[:, 0].astype(float)*px
    q = resample(np.vstack([c, c[:1]]), 20.)[:-1]; a = q-q.mean(0); b = np.roll(q, -1, 0)-q.mean(0); q = q if (a[:, 0]*b[:, 1]-a[:, 1]*b[:, 0]).sum() > 0 else q[::-1]
    for _ in range(160): q = (np.roll(q, 1, 0)+2*q+np.roll(q, -1, 0))/4
    return q
RING = shoreline()
def ring(a, b):                                      # from the place nearest to a clockwise to the one nearest to b
    i, j = (int(np.argmin(np.linalg.norm(RING-np.array(q), axis=1))) for q in (a, b)); return RING[i:j+1] if i <= j else np.vstack([RING[i:], RING[:j+1]])
SHORE = ring((.93*W, .405*W), (.88*W, .672*W)); SHT = KD(SHORE); print('Highway 1 along the ocean: from', (SHORE[0]/W).round(4), 'to', (SHORE[-1]/W).round(4), 'land %.0f to %.0f m' % (hsample(SHORE).min(), hsample(SHORE).max()))
def tangent(q, p, d=3): i = int(np.clip(np.argmin(np.linalg.norm(q-np.array(p), axis=1)), d, len(q)-d-1)); return i, q[i], unit(q[i+d]-q[i-d])
RN = ring((.5500*W, .1180*W), SHORE[0])              # Highway 1 on the north shore
def carry_on(n, start, T, ht, k):
    """The interstate goes on from its end to 170 m before T, coming in along ht. k: how wide the bend swings"""
    c, y, br, tu = (v if not start else v[::-1] for v in LINE[n]); p, h = c[-1], unit(c[-1]-c[-5]); E = np.array(T)-ht*170; L_ = np.linalg.norm(E-p); u = np.linspace(0, 1, 80)[:, None]; q = resample((1-u)**3*p+3*(1-u)**2*u*(p+h*L_*k)+3*(1-u)*u*u*(E-ht*L_*k)+u**3*E, 20.)
    line = np.vstack([c, q[1:]]); s = arclen(line); n0 = max(0, len(c)-(60 if start else 30)); g = hsample(line); t = np.r_[y, np.maximum(g[len(c):], 4.8)]; w = np.full(len(line), .003); w[n0:n0+4] = 60.; w[n0+4:len(c)] = .003; w[-3:] = .5; z = np.r_[y[:n0], interchange.grade_fit(s[n0:], t[n0:], w[n0:], .052, 90., [])]; m = len(line)-len(c)
    print('  %s goes on %.0f m to Highway 1: steepest %.1f%%, bend %.0f m, fill %.0f, cut %.0f m' % (n, s[-1]-s[len(c)-1], 100*np.abs(np.diff(z)/np.diff(s))[n0:].max(), interchange.radius(q[::2]).min(), (z-g)[len(c):].max(), (g-z)[len(c):].max()))
    v = (line, z, np.r_[br, (z-g > 10)[len(c):]], np.r_[tu, np.zeros(m, bool)]); LINE[n] = tuple(a[::-1] for a in v) if start else v; CENTER[n] = LINE[n][:2]; HWT[n] = KD(LINE[n][0])
_, T1N, t1n = tangent(RN, (.7020*W, .1540*W)); t1n = -t1n                                     # north: Highway 1 comes from the west there; seen from 95 it goes on westwards
_n1 = np.array([-t1n[1], t1n[0]]); _n1 = _n1 if _n1[1] > 0 else -_n1; TN = T1N+_n1*46-t1n*150; carry_on('I-95', True, TN, unit(t1n-_n1*.10), .38)
_c, _y, _b, _t = LINE['I-95']; _s = arclen(_c); _k = int(np.argmin(np.linalg.norm(_c-np.array([26640., 22920.]), axis=1))); _j = int(np.searchsorted(_s, _s[_k]+700)); LINE['I-95'] = tuple(v[:_j] for v in (_c, _y, _b, _t)); CENTER['I-95'] = LINE['I-95'][:2]; HWT['I-95'] = KD(LINE['I-95'][0])
ALLH = np.vstack([v[0] for v in LINE.values()]); HT = KD(ALLH)
END195 = LINE['I-195'][0][0]+unit(LINE['I-195'][0][0]-LINE['I-195'][0][4])*150.

# where an exit may go: straight, level, on the ground, away from other interchanges
OKX = {}; OK2 = {}
for n, (c, y, br, tu) in LINE.items():
    s = arclen(c); g = hsample(c); dil = lambda m, k: np.convolve(m.astype(float), np.ones(2*k+1), 'same') > 0
    bad = (s < 560) | (s > s[-1]-560) | dil(tu, 24) | dil(g < 1, 21) | dil((y-g > 5) | (y-g < -9), 7) | dil(np.abs(np.gradient(y)/np.gradient(s)) > .05, 6)
    for p in JX: bad |= np.linalg.norm(c-p, axis=1) < 1050
    h = np.unwrap(np.arctan2(np.gradient(c[:, 1]), np.gradient(c[:, 0]))); k = 12; turn = np.abs(np.r_[h[k:], np.full(k, h[-1])]-np.r_[np.full(k, h[0]), h[:-k]]); soft = (s < 540) | (s > s[-1]-540) | dil(tu, 21) | dil(g < 1, 14) | dil((y-g > 7) | (y-g < -9), 5) | dil(np.abs(np.gradient(y)/np.gradient(s)) > .046, 5) | (turn > math.radians(36))
    for p in JX: soft |= np.linalg.norm(c-p, axis=1) < 950
    OK2[n] = ~soft; bad |= turn > math.radians(24)
    OKX[n] = ~bad
    print(n, 'exit spots: %.0f%%' % (100*(~bad).mean()))

# ------------------------------------------------------------------ towns: lattices
RD = []          # dict(name, cls, xz, town, zone) ; zone 1 core 2 urban 3 suburb 4 farm
g_ = np.random.default_rng(77)
def noise2(seed, wl):
    n = int(W/wl)+4; z = np.random.default_rng(seed).standard_normal((2, n, n)).astype(np.float32)
    def f(p):
        q = np.clip(p, 0, W)/wl+1; i = q[:, 0].astype(int); j = q[:, 1].astype(int); a = q[:, 0]-i; b = q[:, 1]-j; a = a*a*(3-2*a); b = b*b*(3-2*b)
        return np.stack([z[k][j, i]*(1-a)*(1-b)+z[k][j, i+1]*a*(1-b)+z[k][j+1, i]*(1-a)*b+z[k][j+1, i+1]*a*b for k in (0, 1)], 1)
    return f
WARP1, WARP2, WARP3, WARP4 = noise2(5, 2300.), noise2(6, 800.), noise2(11, 1700.), noise2(12, 520.)
# town: angle, block along main street, block across, avenue every n blocks (a, b), radii (core, urban, suburb, farm) in metres
R_ = lambda n: CITIES[n][3]*W
TOWN = {'Ashburn': (0, 200, 100, 4, 8, (0, 1.0, 1.75, 2.35)), 'Westfield': (0, 150, 150, 4, 4, (.25, .62, 1.25, 2.0)),
        'Pinecrest': (.35, 130, 110, 3, 4, (.35, 1., 1.7, 3.2)), 'Millbrook': (.0, 130, 110, 3, 4, (.35, .9, 1.5, 2.2)), 'Northshore': (.45, 130, 110, 3, 4, (.35, 1., 1.8, 2.8)),
        'Elk Ridge': (-.1, 130, 110, 3, 4, (.35, 1., 1.8, 2.8)), 'Dunmore': (.55, 130, 110, 3, 4, (.35, 1., 1.8, 3.4)), 'Fairhaven': (.1, 130, 110, 3, 4, (.35, 1.05, 1.9, 3.2)),
        'Southport': (-.55, 130, 110, 3, 4, (.35, 1., 1.8, 2.9)), 'Redfield': (.03, 140, 115, 3, 4, (.35, 1.05, 2.0, 4.4)), 'Seabright': (.15, 130, 110, 3, 4, (.35, 1., 1.8, 3.0)),
        'Gull Bay': (.05, 130, 110, 3, 4, (.35, 1., 1.7, 2.6)), 'Sandhaven': (-.1, 130, 110, 3, 4, (.35, 1., 1.7, 2.6)), 'Cedar Point': (-.3, 130, 110, 3, 4, (.35, 1., 1.8, 3.0)),
        **{t: (a, 122, 100, 3, 3, (.42, .95, 1.45, 2.4)) for t, a in (('Timber Gap', 0), ('Bear Hollow', 0), ('Fern Hollow', 0), ('Stony Pass', 0), ('Copper Fork', .25), ('Sweetwater', -.15), ('Alder Creek', .12), ('Maple Bend', -.4), ('Whitecap', 1.05), ('Haldane', .32), ('Calder Falls', -.3), ('Cape Ironwood', 1.35), ('Pelican Point', .95), ('Sunfield', .05))}}
# in metres along the two directions of the grid, from the middle of town
DIAGONAL = {'Ashburn': [(-200, -400, -4600, -4800), (-400, -200, -5200, -2600), (-200, 600, -3800, 4200), (-600, 1000, -5000, 3200), (600, -300, 2000, -3100), (600, 600, 1190, 1780)],
            'Westfield': [(75, 75, 1500, 1500), (-75, 75, -1500, 1500), (75, -75, 1500, -1500), (-75, -75, -1500, -1500)]}
CORE = (0.795, 0.905, 0.445, 0.60)
FIXED = KD(np.array([[q['x'], q['z']] for q in json.load(open(os.path.join(os.path.dirname(os.path.realpath(__file__)), 'sites_fixed.json')))]))
def lattice(name):
    th, dx, dz, ax, az, rad = TOWN[name]; cu, cv = CITIES[name][:2]; c = np.array([cu, cv])*W; Rr = R_(name); ex, ez = np.array([math.cos(th), math.sin(th)]), np.array([-math.sin(th), math.cos(th)])
    metro = name == 'Ashburn'; cap = name == 'Westfield'; wob = np.random.default_rng(sum(map(ord, 'Harbor City' if metro else name))); ph = wob.uniform(0, 6.28, 3)
    def level(p):
        d = p-c; r = np.hypot(*d.T)/Rr; a = np.arctan2(d[:, 1], d[:, 0]); r = r/(1+(.05 if metro else .13)*np.sin(2*a+ph[0])+.07*np.sin(3*a+ph[1])+.05*np.sin(5*a+ph[2]))
        if metro:
            L = np.where(r < rad[1], 2, np.where(r < rad[2], 3, np.where(r < rad[3], 4, 0))); u, v = p[:, 0]/W, p[:, 1]/W
            return np.where((u > CORE[0]) & (u < CORE[1]) & (v > CORE[2]) & (v < CORE[3]), 1, L)
        return np.where(r < rad[0], 1, np.where(r < rad[1], 2, np.where(r < rad[2], 3, np.where(r < rad[3], 4, 0))))
    def at(a, b):                                    # lattice coordinates -> metres, bending more the further out
        p = c+np.outer(a, ex)+np.outer(b, ez); r = np.hypot(*(p-c).T)/Rr; k = np.clip((r-(1.0 if metro else .7))/(1.2 if metro else 1.4), 0, 1)
        w1 = WARP1(p)*(170 if metro else 120)*k[:, None]**1.3+WARP2(p)*(34*np.clip((r-.8)/.6, 0, 1))[:, None]
        calm = np.clip((FIXED.query(p)[0]-170)/330, 0, 1)[:, None]                                     # the streets the garage and the depots stand on don't move
        return p+w1+calm*(WARP3(p)*36+WARP4(p)*11 if metro else WARP3(p)*13+WARP4(p)*7)             # nobody laid these streets out with a ruler
    # every n-th line stays when the net gets wider
    step = {1: (1, 1), 2: (1, 2) if metro else (1, 1), 3: (2, 4) if metro else (3, 2), 4: (8, 16) if metro else (6, 8)}
    if cap: step = {1: (1, 1), 2: (1, 1), 3: (2, 2), 4: (8, 8)}
    Rm = Rr*rad[3]*1.25
    def lay(p, lv, ave, every, main=False):                # what is left of a line once water, cliffs, the park and the interstates had their say
        inside = (p.min(1) > 300) & (p.max(1) < W-300); p = np.clip(p, 1, W-2); g = hsample(p); s = 20.; gs = cv2.GaussianBlur(g.astype(np.float32).reshape(-1, 1), (1, 0), sigmaX=1, sigmaY=2.2, borderType=cv2.BORDER_REPLICATE).ravel()
        slope = np.abs(np.gradient(gs))/s; keep = inside & (lv > 0) & every(lv)
        wet = g < .9; land = ~wet
        # avenues bridge the river, side streets stop at it
        mb = 420 if ave else 0
        for run in np.split(np.flatnonzero(wet), np.flatnonzero(np.diff(np.flatnonzero(wet)) > 1)+1) if wet.any() else []:
            if len(run)*s <= mb and run[0] > 3 and run[-1] < len(p)-4: land[run] = True
        sl = np.convolve(slope, np.ones(4)/4, 'same'); hill = name in ('Northshore', 'Millbrook'); over = np.convolve((wet & land).astype(float), np.ones(9), 'same') > 0      # a bridge takes its banks with it
        keep &= land & ((sl < ((.22 if hill else .17) if ave else (.19 if hill else .125))) | (over & ave))
        if cap: keep &= np.hypot(*(p-c).T) > 225 if not main else np.hypot(*(p-c).T) > 140      # the capitol's park
        dh = HT.query(p)[0]                       # side streets end before the interstate; avenues cross it
        keep &= ST.query(p)[0] > 34               # and nothing runs through a junction
        if metro: ds_ = SHT.query(p)[0]; keep &= np.linalg.norm(p-END195, axis=1) > 230
        if not ave: keep &= dh > 62; keep = keep & (ds_ > 62) if metro else keep      # and no side street onto the highway by the ocean
        else:
            if metro: tn_ = np.gradient(p, axis=0); tn_ /= np.linalg.norm(tn_, axis=1)[:, None]; ts_ = np.gradient(SHORE, axis=0); ts_ /= np.linalg.norm(ts_, axis=1)[:, None]; keep &= ~((ds_ < 110) & (np.abs((tn_*ts_[SHT.query(p)[1]]).sum(1)) > .80))
            # an avenue that runs along the interstate instead of across it gives way
            tn = np.gradient(p, axis=0); tn /= np.linalg.norm(tn, axis=1)[:, None]
            for nm, (hc, *_r) in LINE.items():
                d_, kk = HWT[nm].query(p); th_ = np.gradient(hc, axis=0); th_ /= np.linalg.norm(th_, axis=1)[:, None]; keep &= ~((d_ < 75) & (np.abs((tn*th_[kk]).sum(1)) > .72))
        lv = np.where(keep, lv, 0); zone = np.where(lv == 0, 0, np.where(lv <= 2, 2, lv)); zone = np.where(lv == 1, 1, zone)
        ch = np.flatnonzero(np.diff(zone) != 0)+1
        for a0, a1 in zip(np.r_[0, ch], np.r_[ch, len(zone)]):
            z = zone[a0]; 
            if z == 0: continue
            a1 = min(a1+1, len(zone)) if a1 < len(zone) and zone[a1] > 0 else a1          # share the point where the zone changes
            if a1-a0 < 3: continue
            cls = 'arterial' if ave and z < 4 else 'street'; q = p[a0:a1]
            RD.append(dict(name=f'{name} '+('avenue' if cls == 'arterial' else {1: 'streets', 2: 'streets', 3: 'suburbs', 4: 'farm roads'}[z]), cls=cls, xz=q, town=name, zone=int(z)))
    for axis in (0, 1):                              # axis 0: lines across (a fixed), axis 1: along the main street
        d0, d1 = (dx, dz) if axis == 0 else (dz, dx); n = int(Rm/d0)+1; av = ax if axis == 0 else az
        for k in range(-n, n+1):
            t = np.arange(-Rm, Rm+1, 20.); a = np.full(len(t), k*d0*1.); p = at(a, t) if axis == 0 else at(t, a); lv = level(p); ave = k % av == 0
            if metro and axis == 0 and k == 7: ave = (p[:, 1] > .548*W) & (p[:, 1] < .638*W)                         # one more avenue, for the last exit of I-195
            if isinstance(ave, np.ndarray): a_ = np.flatnonzero(ave); lay(p[a_[0]:a_[-1]+1], lv[a_[0]:a_[-1]+1], True, lambda q: np.ones(len(q), bool)); lv = np.where(ave, 0, lv); ave = False
            lay(p, lv, ave, lambda q: np.array([k % step[max(1, v)][axis] == 0 for v in q]), k == 0)
    # avenues that cut across the grid, from crossing to crossing, the way old roads out of town do
    for a0, b0, a1, b1 in DIAGONAL.get(name, ()):
        n_ = int(max(abs(a1-a0), abs(b1-b0))/10); u = np.linspace(0, 1, n_+1); p = at(a0+(a1-a0)*u, b0+(b1-b0)*u); q = resample(p, 20.); lv = level(q); lay(q, np.where(lv > 3, 0, lv), True, lambda v: np.ones(len(v), bool))
# ---- towns that follow the land. Streets run along the slope (or along the main street where it is level), others climb between them, aslant where it is steep
Gm = cv2.GaussianBlur(H0.astype(np.float32), (0, 0), 7.0); GY_, GX_ = np.gradient(Gm, px)
DEADEND = []; BEND = noise2(21, 560.)                             # on level ground nothing says which way a street should go: it wanders
def organic(name, main):
    """main: the road that comes through (points), the backbone of the town"""
    c = np.array(CITIES[name][:2])*W; Rr = R_(name)*(.72 if name == 'Northshore' else 1.); rad = (.42, .95, 1.45); g_ = np.random.default_rng(sum(map(ord, name))*7); ph = g_.uniform(0, 6.28, 3); Rm = Rr*rad[2]*1.12; ml = resample(main, 10.) if main is not None else None; MT = KD(ml) if ml is not None else None
    mt = np.gradient(ml, axis=0) if ml is not None else None; mt = mt/np.linalg.norm(mt, axis=1)[:, None] if ml is not None else None
    def level(p):
        d = p-c; a = np.arctan2(d[..., 1], d[..., 0]); r = np.hypot(d[..., 0], d[..., 1])/Rr/(1+.16*np.sin(2*a+ph[0])+.10*np.sin(3*a+ph[1])+.06*np.sin(5*a+ph[2])); return np.where(r < rad[0], 1, np.where(r < rad[1], 2, np.where(r < rad[2], 3, 0)))
    def grad(p): i, j = np.clip((p/px).round().astype(int), 0, N-1); return np.array([GX_[j, i], GY_[j, i]])
    def along(p):                                    # the way a street along the slope takes
        g = grad(p); m = np.linalg.norm(g); a = np.array([-g[1], g[0]])/(m+1e-9); w = np.clip((m-.02)/.05, 0, 1); T = w*np.array([a[0]**2-a[1]**2, 2*a[0]*a[1]])
        if MT is not None: d, k = MT.query(p); t = mt[k]; q = (1.15-w)*math.exp(-(d/420.)**2)+.15; T = T+q*np.array([t[0]**2-t[1]**2, 2*t[0]*t[1]])
        h = .5*math.atan2(T[1], T[0])+.42*(1-w)*float(BEND(p[None])[0, 0]); return np.array([math.cos(h), math.sin(h)])
    def across(p):
        a = along(p); n = np.array([-a[1], a[0]]); g = grad(p); up = abs(g@n)
        if up > .115: f = .115/up; n = n*f+a*math.sqrt(1-f*f)*(1 if (int(p[0]//260)+int(p[1]//260)) % 2 else -1)
        return unit(n)
    def ok(p, sl):
        if p.min() < 200 or p.max() > W-200 or level(p) == 0: return False
        g = hsample(p[None])[0]; return g > 1.6 and HT.query(p)[0] > 62 and ST.query(p)[0] > 40
    fam = {0: [], 1: []}                             # points of the streets along and across
    def far(p, k, d): return not fam[k] or KD(np.array(fam[k])).query(p)[0] > d
    def trace(p0, k, sep, minlen):
        f = along if k == 0 else across; arms = []; F = KD(np.array(fam[k])) if fam[k] else None
        for sg in (1, -1):
            p = p0.copy(); d0 = f(p)*sg; o = []
            for _ in range(140):
                d = f(p); d = d if d@d0 > 0 else -d; m = p+d*5; d = f(m); d = d if d@d0 > 0 else -d; d = unit(d0*.55+d*.45); q = p+d*10
                if not ok(q, 0) or abs(hsample(q[None])[0]-hsample(p[None])[0]) > 1.75 or d@(f(p0)*sg) < -.2 or (F is not None and F.query(q)[0] < sep*.64): break
                p = q; d0 = d; o.append(p)
            arms.append(o)
        P = np.array(arms[1][::-1]+[p0]+arms[0])
        return P if len(P)*10 > minlen else None
    lines = []
    if ml is not None: fam[0] += [q for q in ml if np.linalg.norm(q-c) < Rm*1.3]
    seeds = np.array([c+[x, z] for x in np.arange(-Rm, Rm+1, 34.) for z in np.arange(-Rm, Rm+1, 34.)]); seeds = seeds[np.argsort(np.linalg.norm(seeds-c, axis=1)+g_.uniform(0, 60, len(seeds)))]
    for k, sep, ml_ in ((0, 96., 150.), (1, 132., 170.)):
        for p in seeds:
            if not ok(p, 0): continue
            sp_ = sep*(1. if level(p) < 3 else 1.45)
            if not far(p, k, sp_): continue
            P = trace(p, k, sp_, ml_)
            if P is not None: fam[k] += list(P); lines.append((k, P))
    # an end that nearly reaches the next street goes on to it; what still hangs loose after that is a dead end with houses along it
    LS = [LineString(P) for _, P in lines]+([LineString(ml)] if ml is not None else []); TL = STRtree(LS); done = []
    for i, (k, P) in enumerate(lines):
        for e in (0, 1):
            q = P if e else P[::-1]; p = q[-1]
            if any(j != i and LS[j].distance(Point(p)) < 8 for j in TL.query(Point(p).buffer(9))): continue
            h = unit(p-q[max(0, len(q)-4)]); best = None
            for a in (0, -15, 15, -30, 30, -48, 48):
                c_, s_ = math.cos(math.radians(a)), math.sin(math.radians(a)); d = np.array([h[0]*c_-h[1]*s_, h[0]*s_+h[1]*c_]); ray = LineString([p+d*2, p+d*165])
                for j in TL.query(ray):
                    x = LS[j].intersection(ray) if j != i else None
                    if x is None or x.is_empty: continue
                    c0 = np.array(getattr(x, 'geoms', [x])[0].coords[0]); D = np.linalg.norm(c0-p); m = np.linspace(p, c0, 6); g = hsample(m)
                    if np.abs(np.diff(g)).max()/(D/5+1e-6) < .19 and g.min() > 1.5 and HT.query(m)[0].min() > 50 and (best is None or D*(1+abs(a)/50) < best[0]): best = (D*(1+abs(a)/50), c0+d*3)
            if best is not None: q = np.vstack([q, resample(np.vstack([p, best[1]]), 10.)[1:]]); P = q if e else q[::-1]
            elif len(P) > 9: DEADEND.append(p)
        done.append((k, P))
    lines = done
    # the longest across, and the first along, are the avenues
    AV = set(); A0 = [i for i, (k, P) in enumerate(lines) if k == 0]; A1 = [i for i, (k, P) in enumerate(lines) if k == 1]; near = lambda i: np.linalg.norm(lines[i][1]-c, axis=1).min()
    if A1: AV.add(min(A1, key=lambda i: near(i)-len(lines[i][1])*2.2)); 
    if A0 and ml is None: AV.add(min(A0, key=lambda i: near(i)-len(lines[i][1])*1.5))
    elif A0: AV.add(min(A0, key=lambda i: near(i)-len(lines[i][1])*1.5))
    for i, (k, P) in enumerate(lines):
        q = P.copy(); 
        for _ in range(3): q[1:-1] = (q[:-2]+2*q[1:-1]+q[2:])/4
        q = resample(q, 20.); z = level(q); z = np.where(z == 0, 3, z); ave = i in AV; ch = np.flatnonzero(np.diff(z) != 0)+1
        for a0, a1 in zip(np.r_[0, ch], np.r_[ch, len(z)]):
            a1 = min(a1+1, len(z)) if a1 < len(z) else a1
            if a1-a0 >= 2: RD.append(dict(name=f'{name} '+('avenue' if ave else {1: 'streets', 2: 'streets', 3: 'suburbs'}[int(z[a0])]), cls='arterial' if ave else 'street', xz=q[a0:a1], town=name, zone=int(z[a0])))
    print('  %s: %d streets along, %d across, %.1f km' % (name, len(A0), len(A1), sum(arclen(P)[-1] for _, P in lines)/1000))
# the main street of each: about where the highway will come through
SPINE = {'Whitecap': [(.8500, .3300), (.8520, .3420), (.8475, .3530), (.8510, .3640)], 'Northshore': [(.7985, .236), (.8045, .258), (.8105, .285)], 'Haldane': [(.6190, .1545), (.6270, .1600), (.6370, .1655), (.6480, .1640)], 'Pelican Point': [(.6640, .8250), (.6590, .8320), (.6560, .8390), (.6480, .8455)],
         'Calder Falls': [(.6040, .5090), (.6125, .5110), (.6180, .5190)], 'Cape Ironwood': [(.1610, .6030), (.1672, .6150), (.1720, .6280)], 'Timber Gap': [(.6880, .2800), (.6800, .2880), (.6740, .2980)], 'Bear Hollow': [(.6190, .2320), (.6120, .2270), (.6050, .2200)],
         'Fern Hollow': [(.7630, .2850), (.7640, .2960), (.7640, .3080)], 'Stony Pass': [(.2320, .5520), (.2390, .5480), (.2470, .5450)]}
for n in ORGANIC:                                      # by the sea the main street runs along the shore
    if n not in SPINE: c_ = np.array(CITIES[n][:2])*W; i_ = int(np.argmin(np.linalg.norm(RING-c_, axis=1))); k_ = int(R_(n)*1.05/20); q_ = np.take(RING, range(i_-k_, i_+k_+1), axis=0, mode='wrap'); SPINE[n] = [tuple(v) for v in (q_+(c_-RING[i_]))[::12]/W]
    m = spline(SPINE[n], 12.); RD.append(dict(name=f'{n} avenue', cls='arterial', xz=resample(m, 20.), town=n, zone=2)); organic(n, m)
for n in TOWN:
    if n not in ORGANIC: lattice(n)
# Westfield: the circle round the capitol
_c = np.array(CAPITOL)*W; _t = np.linspace(0, 2*math.pi, 61); RD.append(dict(name='Capitol Circle', cls='arterial', xz=np.stack([_c[0]+150*np.cos(_t), _c[1]+150*np.sin(_t)], 1), town='Westfield', zone=1))
# where the four lanes begin and end: at the first and the last avenue of the city that come down to the ocean
_av = MultiLineString([r['xz'] for r in RD if r['town'] == 'Ashburn' and r['cls'] == 'arterial']); _x = _av.intersection(LineString(SHORE)); _x = sorted(LineString(SHORE).project(q) for q in getattr(_x, 'geoms', [_x])); _s = arclen(SHORE); print('  avenues at the ocean:', [round(float(np.interp(q, _s, SHORE[:, 1])/W), 4) for q in _x])
SH_N, SH_Z = (np.array([np.interp(q, _s, SHORE[:, 0]), np.interp(q, _s, SHORE[:, 1])]) for q in (_x[0], _x[-1])); SHORE = np.vstack([[SH_N], SHORE[(_s > _x[0]+4) & (_s < _x[-1]-4)], [SH_Z]])
RD.append(dict(name='SR-1', cls='arterial', xz=SHORE, town='Ashburn', zone=2, keep=True, median=True))
print(len(RD), 'lattice lines %.0f s' % (time.time()-T0))

# ------------------------------------------------------------------ cutting lines at each other, pruning loose ends
def clean(RD, keepends=(), protect=()):
    """Splits all at-grade roads at their crossings and takes away what hangs loose. Returns the lines, with a point at every crossing."""
    L = [LineString(r['xz']) for r in RD]; T = STRtree(L); cuts = [set() for _ in RD]; nodes = []; nid = {}
    def node(p):
        k = (int(round(p[0]/3)), int(round(p[1]/3)))
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                if (k[0]+a, k[1]+b) in nid: return nid[(k[0]+a, k[1]+b)]
        nid[k] = len(nodes); nodes.append(p); return nid[k]
    at = [dict() for _ in RD]                        # distance along -> node
    def put(i, p):
        s = L[i].project(Point(p))
        for t, n in at[i].items():
            if abs(t-s) < 7: return n
        n = node(p); at[i][s] = n; return n
    for i, a in enumerate(L):
        for j in T.query(a):
            if j <= i: continue
            x = a.intersection(L[j])
            for q in getattr(x, 'geoms', [x]):
                if q.is_empty: continue
                c_ = np.array(q.coords)[len(q.coords)//2]; ni = put(i, c_); nj = put(j, c_)
                if ni != nj: LINKS.append((ni, nj)); 
    for i, r in enumerate(RD):                        # ends: on another road (within its width) or loose
        for e, s in ((r['xz'][0], 0.), (r['xz'][-1], L[i].length)):
            if any(abs(t-s) < 14 for t in at[i]): continue
            q = Point(e); b = None
            for j in T.query(q.buffer(26)):
                if j != i and L[j].distance(q) < 26 and (b is None or L[j].distance(q) < L[b].distance(q)): b = j
            n = node(e); at[i][s] = n
            if b is not None:
                pr = L[b].interpolate(L[b].project(q)); nb = put(b, (pr.x, pr.y)); LINKS.append((n, nb))
    par = list(range(len(nodes)))
    def f(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for a, b in LINKS: par[f(a)] = f(b)
    LINKS.clear()
    E = []                                           # road, s0, s1, a, b
    for i in range(len(RD)):
        k = sorted(at[i].items())
        for (s0, a), (s1, b) in zip(k, k[1:]): E.append([i, s0, s1, f(a), f(b), True])
    NT = KD(np.array(nodes)); anchor = {f(int(k)) for p in keepends for d, k in [NT.query(p)] if d < 12.}
    inc = {}
    for k, e in enumerate(E):
        for n in (e[3], e[4]): inc.setdefault(n, set()).add(k)
    def loose(n): return len([k for k in inc[n] if E[k][5]]) <= 1 and n not in anchor
    todo = [k for k in range(len(E))]
    while todo:
        k = todo.pop(); e = E[k]
        if not e[5] or RD[e[0]].get('keep'): continue
        if (loose(e[3]) or loose(e[4])) and not (e[3] == e[4]):
            e[5] = False
            for n in (e[3], e[4]): todo += [q for q in inc[n] if E[q][5]]
    return L, E, at, nodes, f
LINKS = []
def rebuild(RD, L, E, nodes, minlen=30):
    out = []
    for i, r in enumerate(RD):
        es = [e for e in E if False]
    by = {}
    for e in E:
        if e[5]: by.setdefault(e[0], []).append(e)
    for i, es in by.items():
        es.sort(key=lambda e: e[1]); run = [es[0]]; runs = []
        for e in es[1:]:
            if abs(e[1]-run[-1][2]) < 1e-6: run.append(e)
            else: runs.append(run); run = [e]
        runs.append(run); s = arclen(RD[i]['xz'])
        for run in runs:
            s0, s1 = run[0][1], run[-1][2]
            if s1-s0 < minlen: continue
            ks = sorted(set([run[0][1]]+[e[2] for e in run])); pts = []; 
            m = [q for q in s if s0 < q < s1 and min(abs(q-t) for t in ks) > 6]
            ss = sorted(ks+m); P = np.array([L[i].interpolate(q).coords[0] for q in ss]); J = np.array([q in ks for q in ss])
            out.append(dict(RD[i], xz=P, jn=J))
    return out
def components(RD, L, E):
    par = {}
    def f(x):
        par.setdefault(x, x)
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    ln = {}
    for e in E:
        if e[5]: par[f(e[3])] = f(e[4])
    for e in E:
        if e[5]: ln[f(e[3])] = ln.get(f(e[3]), 0)+e[2]-e[1]
    return f, ln
L, E, at, nodes, f = clean(RD, keepends=DEADEND); RD = rebuild(RD, L, E, nodes)
print(len(RD), 'after pruning, %.0f km, %.0f s' % (sum(arclen(r['xz'])[-1] for r in RD)/1000, time.time()-T0))
# a few suburb blocks run together, so it isn't a chessboard: some street pieces go, never so that a loose end stays
def thin(RD, share):
    L, E, at, nodes, f = clean(RD); deg = {}
    for e in E:
        if e[5]:
            for n in (e[3], e[4]): deg[n] = deg.get(n, 0)+1
    for e in [E[k] for k in np.random.default_rng(31).permutation(len(E))]:
        r = RD[e[0]]
        if e[5] and r['cls'] == 'street' and r['zone'] == 3 and deg[e[3]] >= 3 and deg[e[4]] >= 3 and np.random.default_rng(int(e[1]*7+e[0])).random() < share: e[5] = False; deg[e[3]] -= 1; deg[e[4]] -= 1
    return rebuild(RD, L, E, nodes)
RD = thin(RD, .30)

# ------------------------------------------------------------------ state routes: from town to town, over the interstates at exits
def xpt(iname, u, v):
    if iname[-1] == '=': iname = iname[:-1]; c = LINE[iname][0]; i = int(np.argmin(np.linalg.norm(c-np.array([u, v])*W, axis=1))); t = unit(c[i+2]-c[i-2]); return i, c[i], np.array([-t[1], t[0]])      # exactly there
    """The best place for an exit near a point: where it is and the direction across."""
    c = LINE[iname.strip('!')][0]; ok = np.flatnonzero(OKX[iname]) if iname[-1] != '!' else np.arange(3, len(c)-3); i = ok[np.argmin(np.linalg.norm(c[ok]-np.array([u, v])*W, axis=1))]; t = unit(c[min(i+2, len(c)-1)]-c[i-2]); return i, c[i], np.array([-t[1], t[0]])
_c = LINE['I-95'][0]; H95 = unit(_c[-1]-_c[-5]); H95 = unit(H95+np.array([-.55, .0])); T95 = _c[-1]+unit(_c[-1]-_c[-5])*85+H95*85.                 # south end of 95: it bends towards Southport and is Highway 1 from there on
LEGS = [  # route, from, to, points on the way, 'climb' for a mountain road; ('to', x, z, dx, dz) starts at a place, in a direction; ('I-80', u, v) crosses that interstate at an exit near there, ('I-75!', u, v) without one
    # ends: a town, a town's avenue nearest to a point, or '@' a road already there nearest to a point
    # Highway 1: along the ocean as far as Southport it is drawn above, from there on from town to town
    ('SR-1', ('to', *T95, *H95), 'Southport', []), ('SR-1', ('to', *SHORE[-1], *unit(SHORE[-1]-SHORE[-6])), ('@SR-1', *((T95+H95*230)/W)), [(.838, .700), tuple((T95+H95*150+np.array([H95[1], -H95[0]])*np.sign(-H95[0])*150)/W)]),
    ('CR-37', 'Northshore', ('@SR-1', .7870, .2160), []),
    # 16: from Highway 1 beside the end of 95 right across the blocks to downtown, a street like any other once it is in town
    ('CR-15', ('@SR-1', .8230, .7015), ('Ashburn', .8590, .6010), [(.8375, .6660), (.8440, .6420)], 'line'),
    ('CR-35', 'Northshore', ('@SR-1', .8370, .2960), []), ('CR-36', ('Ashburn', .905, .425), 'Whitecap', []), ('CR-36', ('Whitecap', .8530, .3310), ('@SR-1', .8270, .2740), []), ('CR-38', ('Haldane', .6342, .1587), ('@SR-1', .6000, .1420), []),
    ('SR-9', ('Westfield', .215, .745), ('@SR-9', .2120, .7560), []),  ('SR-9', ('Millbrook', .525, .125), ('@SR-9', .5120, .1210), []),
    ('SR-1', 'Cedar Point', 'Pelican Point', []), ('SR-1', 'Pelican Point', 'Southport', [(.695, .795)]), ('SR-1', 'Sandhaven', 'Cedar Point', []), ('SR-1', 'Gull Bay', 'Sandhaven', []), ('SR-1', 'Seabright', 'Gull Bay', []), ('SR-1', 'Dunmore', 'Seabright', []),
    # into the mountains
    ('SR-12', ('Whitecap', .836, .343), 'Fern Hollow', [('I-95=', .8230, .3350)]), ('SR-12', 'Fern Hollow', 'Timber Gap', [], 'climb'), ('SR-12', 'Timber Gap', 'Bear Hollow', [], 'climb'),
    ('CR-30', 'Northshore', 'Fern Hollow', [('I-95=', .7945, .2600)]), ('CR-31', ('Ashburn', .8835, .405), ('Ashburn', .745, .418), [('I-95=', .8265, .3885), (.790, .3735)]), ('CR-32', 'Fern Hollow', ('@CR-31', .770, .380), []),

    ('CR-39', 'Haldane', 'Bear Hollow', [], 'face'),
    ('SR-8', 'Cape Ironwood', 'Stony Pass', [], 'climb'), ('SR-8', 'Stony Pass', 'Elk Ridge', [], 'climb'),
    ('SR-48', 'Westfield', 'Copper Fork', []), ('SR-48', 'Copper Fork', 'Sweetwater', []), ('SR-48', 'Sweetwater', 'Alder Creek', []), ('SR-48', 'Alder Creek', 'Redfield', [('I-75', .574, .648)]),
    ('SR-14', 'Copper Fork', 'Elk Ridge', []),
    ('SR-16', 'Elk Ridge', ('Pinecrest', .455, .560), [(.38, .575)]),
    ('SR-21', ('Pinecrest', .49, .56), 'Calder Falls', [(.545, .540)]), ('SR-21', 'Calder Falls', ('Ashburn', .72, .47), [('I-75N!', .6235, .5395), (.665, .505)]),
    ('SR-30', 'Westfield', 'Dunmore', []),
    ('SR-33', 'Seabright', 'Sunfield', [('I-80', .400, .801)]), ('SR-33', 'Sunfield', 'Sweetwater', []), ('SR-33', 'Sweetwater', 'Pinecrest', []),
    ('SR-44', 'Alder Creek', 'Pinecrest', [(.520, .610)]),
    ('SR-52', 'Fairhaven', 'Gull Bay', []), ('CR-17', ('Redfield', .605, .66), ('Fairhaven', .518, .828), [(.572, .715), ('I-80', .553, .806)]),
    ('SR-56', 'Maple Bend', ('Redfield', .62, .685), []), ('SR-56', 'Maple Bend', ('@CR-17', .568, .735), []),
    ('SR-58', 'Sandhaven', ('Redfield', .65, .69), [('I-80', .607, .789)]),
    ('SR-60', 'Southport', 'Redfield', []),
    ('SR-40', 'Redfield', 'Ashburn', [('I-195', .700, .584)]), ('SR-19', 'Cape Ironwood', 'Westfield', []),
    # county roads: neighbours have more than one way to each other
    ('CR-2', ('Westfield', .215, .745), ('Dunmore', .275, .795), []), ('CR-3', ('Westfield', .285, .72), ('Dunmore', .32, .795), []), ('CR-4', ('Dunmore', .30, .835), ('Seabright', .36, .885), []),
    ('CR-5', ('Seabright', .405, .875), ('Gull Bay', .452, .885), []), ('CR-6', ('Fairhaven', .475, .85), ('Gull Bay', .455, .88), []), ('CR-7', ('Fairhaven', .53, .845), ('Sandhaven', .55, .885), []),
    ('CR-8', ('Seabright', .39, .855), ('Fairhaven', .46, .825), []), ('CR-9', ('Sandhaven', .575, .905), ('Cedar Point', .615, .90), []), ('CR-10', ('Gull Bay', .49, .905), ('Sandhaven', .54, .915), []),
    ('CR-11', ('Pelican Point', .66, .823), ('Southport', .72, .76), []), ('CR-12', ('Redfield', .665, .68), ('Southport', .72, .70), []), ('CR-14', ('Redfield', .67, .625), ('Ashburn', .72, .615), []),
    ('CR-16', ('Elk Ridge', .27, .625), ('Westfield', .245, .68), []), 
    ('CR-18', ('Copper Fork', .32, .68), ('Sunfield', .41, .755), [(.37, .728)]), ('CR-19', ('Sunfield', .43, .757), ('Alder Creek', .492, .677), []), ('CR-20', ('Maple Bend', .60, .73), ('Southport', .72, .745), []), ('CR-21', ('Alder Creek', .50, .677), ('Fairhaven', .497, .812), [(.492, .745)]),
    # forest roads: gravel, one car and a bit wide, over the shoulders of Mount Utica and Haldane Ridge
    ('FR-2', ('@SR-9', .1130, .4700), ('@SR-8', .1950, .5700), [], 'climb'), ('FR-6', 'Stony Pass', ('Pinecrest', .455, .560), [(.330, .530)], 'climb'),
    ('FR-8', ('@FR-6', .400, .535), 'Calder Falls', [(.500, .490)], 'climb'),
    ('FR-12', 'Bear Hollow', ('Millbrook', .545, .145), [], 'climb'), ('FR-14', 'Timber Gap', ('@SR-21', .6600, .4950), [(.640, .360)], 'climb'),
    ('FR-16', ('Pinecrest', .455, .600), ('Copper Fork', .325, .665), [(.390, .625)], 'climb'), ('FR-18', ('@CR-21', .4870, .7300), ('Sunfield', .435, .760), []), ('FR-20', ('@SR-58', .5980, .8400), ('Cedar Point', .620, .885), []), ('FR-22', ('@CR-20', .6600, .7450), ('@SR-58', .6150, .8000), [(.655, .785)]),
    ('CR-34', 'Bear Hollow', ('@SR-21', .7120, .4700), [], 'climb'),          # round the foot of the range
]
from route import PRESET
PRESET['route'] = dict(PRESET['connector'], blur=90, smax=.095, turn_w=.9, slope_w=1.2, side_w=.7, viaduct_max=450, kmax=30); PRESET['steep'] = dict(PRESET['route'], smax=.13)
M32 = int(W/32); yy, xx = np.mgrid[0:M32, 0:M32]*32.; cellp = np.stack([xx.ravel(), yy.ravel()], 1)
COSTN = _n = None
from route import _noise, PRESET
import hashlib
def seed_(t): return int(hashlib.md5(t.encode()).hexdigest()[:6], 16)
base = _noise(9, M32); dH = HT.query(cellp)[0].reshape(M32, M32); base = base+1.6*np.clip(1-dH/110, 0, 1)
tz = np.zeros((M32, M32), np.float32)
for r in RD:
    if r['zone'] <= 3:
        i, j = (r['xz'][:, 0]/32).astype(int), (r['xz'][:, 1]/32).astype(int); tz[j, i] = 1
tz = cv2.dilate(tz, np.ones((9, 9))); base = base+.9*cv2.GaussianBlur(tz, (0, 0), 2)
used = np.zeros((M32, M32), np.float32)
# keep out of the junctions, and off the sea and its edge: a road along the coast runs along it, not through it
dJ = ST.query(cellp)[0].reshape(M32, M32); base = base+3.5*np.clip(1-dJ/120, 0, 1); hc = hsample(cellp).reshape(M32, M32); _n_, _lab, _st, _ = cv2.connectedComponentsWithStats((hc < .9).astype(np.uint8)); SEA = _lab == (1+np.argmax(_st[1:, 4]))
dSea = cv2.distanceTransform((~SEA).astype(np.uint8), cv2.DIST_L2, 5)*32.; base = base+np.where(SEA, 9., 1.2*np.clip(1-dSea/110, 0, 1)); GOOD = cellp[((dSea > 130) & (hc > 2.5) & (dH > 90) & (dJ > 130)).ravel()]; GT = KD(GOOD)
def ashore(p): i, j = np.clip((p/32).astype(int), 0, M32-1); return p if dSea[j, i] > 100 and hc[j, i] > 1.5 else GOOD[GT.query(p)[1]]
def gate(town, toward):
    best = None
    for r in RD:
        if r['town'] != town or r['cls'] != 'arterial': continue
        for p in r['xz'][r['jn']]:
            d = np.linalg.norm(p-toward)+(0 if r['cls'] == 'arterial' else 25)+(1500 if HT.query(p)[0] < 110 else 0)
            if best is None or d < best[0]: best = (d, p)
    return best[1]
STATE = []; RAMPX = []                               # RAMPX: exits wanted, (interstate, index)
RD = [r for r in RD if not r.get('median')]; STATE.append(dict(name='SR-1', cls='arterial', xz=SHORE, town='Ashburn', zone=2, keep=True, median=True))
_q = ring((.5500*W, .1180*W), SH_N); _i, _p, _d = tangent(_q, TN); _j0 = max(4, int(np.argmin(np.abs(arclen(_q)-(arclen(_q)[_i]-330))))); _hT = unit(TN-LINE['I-95'][0][0]); _a, _ha = _q[_j0], unit(_q[_j0]-_q[_j0+3]); _u = np.linspace(0, 1, 40)[:, None]; _L = np.linalg.norm(_a-TN)
_w = (1-_u)**3*_a+3*(1-_u)**2*_u*(_a-_ha*_L*.36)+3*(1-_u)*_u*_u*(TN+_hT*_L*.36)+_u**3*TN; STATE.append(dict(name='SR-1', cls='state', xz=resample(np.vstack([_q[:_j0], _w]), 20.), town='', zone=5, keep=True, anchor=TN))
_K = resample(_w, 5.); _K = _K[max(0, len(_K)-19)]; _j1 = int(np.argmin(np.abs(arclen(_q)-(arclen(_q)[_i]+150)))); _b, _hb = _q[_j1], unit(_q[_j1]-_q[_j1+3]); _m = _K-TN; _nk = np.array([-_hT[1], _hT[0]]); _nk = _nk if (_b-_K)@_nk > 0 else -_nk; _L = np.linalg.norm(_b-_K)
_v = (1-_u)**3*_K+3*(1-_u)**2*_u*(_K+_nk*_L*.45)+3*(1-_u)*_u*_u*(_b+_hb*_L*.40)+_u**3*_b; STATE.append(dict(name='SR-1', cls='state', xz=resample(np.vstack([_v, _q[_j1+1:-1], [SH_N]]), 20.), town='', zone=5, keep=True))
_q = ring((.2120*W, .7560*W), (.5130*W, .1100*W)); STATE.append(dict(name='SR-9', cls='state', xz=resample(_q, 20.), town='', zone=5, keep=True))       # round the back of Mount Utica, between the cliffs and the sea
g32 = hsample(cellp).reshape(M32, M32); bump = np.abs(g32-cv2.GaussianBlur(g32.astype(np.float32), (0, 0), 5)); MX = _noise(5, M32)*.6+np.clip(bump-25, 0, 160)/60.                          # mountain roads: along the shoulders, not across the ravines
PRESET['climb'] = dict(PRESET['mountain'], blur=80, smax=.13, turn=6, turn_w=.10, slope_w=.8, side_w=1.4, kmax=26); PRESET['climb2'] = dict(PRESET['climb'], blur=100, smax=.145); PRESET['face'] = dict(PRESET['climb'], blur=90, smax=.13, side_w=.25, slope_w=.3, turn=8, turn_w=.05)      # face: straight up the steep side in hairpins
for name, a, b, via, *how in LEGS:
    pts = []
    for q in via:
        if len(q) == 3:
            i, c, n = xpt(*q); pts.append(('x', c, n, q[0], i))
        else: pts.append(('p', ashore(np.array(q)*W), None, None, None))
    def mid(t): return np.array(t[1:3]) if t[0] in ('to', '=') else np.array(CITIES[t][:2] if isinstance(t, str) else t[1:])*W
    def end(t, toward):
        if isinstance(t, str): return gate(t, toward)
        if t[0] == 'to': return np.array(t[1:3])
        if t[0] == '=': return np.array(t[1:3])
        if t[0][0] == '@': q = np.vstack([r['xz'] for r in STATE if r['name'] == t[0][1:]]); return q[np.argmin(np.linalg.norm(q-mid(t), axis=1))]
        return gate(t[0], mid(t))
    A, B = end(a, pts[0][1] if pts else mid(b)), end(b, pts[-1][1] if pts else mid(a))
    chain = [A]+[q[1] for q in pts]+[B]; keepx = []
    for k_, q in enumerate(pts):                       # an exit in the chain only when the way really has to change sides
        if q[0] == 'x' and np.sign((chain[k_]-q[1])@q[2]) == np.sign((chain[k_+2]-q[1])@q[2]): print('   ', name, a, b, 'stays on one side of', q[3]); keepx.append(False)
        else: keepx.append(True)
    pts = [q for q, k_ in zip(pts, keepx) if k_]; lead = np.array(a[3:5]) if a[0] == 'to' else None; wp = [A if lead is None else A+lead*130.]; here = A
    for q in pts:
        k, c, n = q[:3]
        if k == 'x':                                   # straight across, 230 m either side
            if q[3][-1] != '!': RAMPX.append((q[3].strip('='), q[4]))
            if (c-here)@n < 0: n = -n
            wp += [c-n*float(np.clip((c-here)@n-70, 90, 230)), c+n*230]; here = c
        else: wp.append(c); here = c
    wp.append(B); xc = [q[1] for q in pts if q[0] == 'x']
    X = base+used
    for c in xc: X = X-1.6*np.clip(1-dH/110, 0, 1)*(np.hypot(xx-c[0], yy-c[1]) < 330)
    for e in (A, B): X = X-.9*np.clip(1-np.hypot(xx-e[0], yy-e[1])/250, 0, 1)
    if how: X = X+MX
    X = np.clip(X, 0, None); line = None
    for pr in () if how == ['line'] else (('climb', 'climb2') if how == ['climb'] else ('face', 'climb2') if how else ('route', 'steep')):
        try:
            cells, fails = pf_route(f'{name} {a}-{b}', wp, pr, 1, extra=X)
            if not fails: line, kinds = smooth_path(cells, 20); break
        except RuntimeError as e: print('   ', e)
    if how == ['line']: line = spline(np.array([A]+[q[1] for q in pts]+[B])/W, 20.); pr = 'route'
    if line is None: print('  !!', name, a, b, 'no way found'); continue
    if lead is not None: line = np.vstack([[A+lead*q for q in (0, 20, 40, 60, 80, 100)], line[1:]])
    line[0], line[-1] = A, B
    # exactly straight over the interstate
    for q in pts:
        k, c, n = q[:3]
        if k == 'x':
            d = np.linalg.norm(line-c, axis=1); i = int(np.argmin(d)); s = arclen(line); w_ = np.clip((330-np.abs(s-s[i]))/110, 0, 1); w_ = w_*w_*(3-2*w_); nn = n if (line[min(i+5, len(line)-1)]-line[max(i-5, 0)])@n > 0 else -n
            line = line*(1-w_[:, None])+(c+np.outer(s-s[i], nn))*w_[:, None]
    # flowing curves
    q = line.copy()
    for _ in range(14): q[1:-1] = (q[:-2]+2*q[1:-1]+q[2:])/4
    line = resample(q, 20); STATE.append(dict(name=name, cls='arterial', xz=line, town='Ashburn', zone=2, keep=True) if how == ['line'] else dict(name=name, cls='state', xz=line, town='', zone=5, keep=True, gm=max(.095, PRESET[pr]['smax']+.005))); 
    i, j = (line[:, 0]/32).astype(int), (line[:, 1]/32).astype(int); m = np.zeros((M32, M32), np.float32); m[j, i] = 1; used = np.maximum(used, .55*cv2.GaussianBlur(cv2.dilate(m, np.ones((7, 7))), (0, 0), 2))
print(len(STATE), 'state legs, %.0f km, %.0f s' % (sum(arclen(r['xz'])[-1] for r in STATE)/1000, time.time()-T0))
# SR-7: up the shoulder of Mount Utica from Pinecrest, to a place to turn round high over the island
VIEW = np.array([.4320, .4560])*W; A = gate('Pinecrest', VIEW); MX = MX+.55*np.clip(base-_noise(9, M32), 0, None); cells, fails = pf_route('SR-7 Pinecrest', [A, VIEW], 'climb', 1, extra=MX); print('SR-7 fails', fails)
line, _ = smooth_path(cells, 14); q = line.copy()
for _ in range(5): q[1:-1] = (q[:-2]+2*q[1:-1]+q[2:])/4
line = q; line[0] = A; top = line[-1]; t = unit(line[-1]-line[-4]); nn = np.array([-t[1], t[0]]); an = np.linspace(0, 2*math.pi*.97, 26); loop = top+t*20*np.sin(an)[:, None]+nn*20*(1-np.cos(an))[:, None]
STATE.append(dict(name='SR-7', cls='state', xz=resample(np.vstack([line, loop[1:]]), 14), town='', zone=5, keep=True)); print('  SR-7: %.1f km, from %.0f to %.0f m' % (arclen(line)[-1]/1000, hsample(A[None])[0], hsample(top[None])[0]))

# ------------------------------------------------------------------ where an interstate ends the two halves join and go on as a state road
TERM = []; ENDS = []
for n, start in (('I-95', True), ('I-95', False), ('I-75N', False), ('I-80', True), ('I-195', False), ('I-195', True)):
    c, y, br, tu = LINE[n]
    if n == 'I-195' and not start:                                  # out of the mountain high over the coast: end it where the land has its height, turn along the slope
        g = hsample(c); j = len(c)-1
        while j > len(c)-60 and (y[j]-g[j] > 1.5) and not tu[j-1]: j -= 1
        c, y, br, tu = (v[:j+1] for v in LINE[n]); LINE[n] = (c, y, br, tu); CENTER[n] = (c, y); HWT[n] = KD(c); print('  I-195 ends at', (c[-1]/W).round(4), 'height %.0f, land %.0f' % (y[-1], g[j]))
    p, q = (c[0], c[4]) if start else (c[-1], c[-5]); h = unit(p-q); nn = np.array([-h[1], h[0]]); T = p+h*(150 if n == 'I-195' and start else 170); h1 = h
    if n == 'I-95' and not start: T, h1 = T95, H95
    if n == 'I-195' and not start:
        # the level way south, step by step along the slope
        q_ = p+h*30; way = [q_]; d_ = h
        for _ in range(16):
            e = 12.; gr = np.array([hsample((way[-1]+[e, 0])[None])[0]-hsample((way[-1]-[e, 0])[None])[0], hsample((way[-1]+[0, e])[None])[0]-hsample((way[-1]-[0, e])[None])[0]]); lv = unit(np.array([-gr[1], gr[0]])); lv = lv if lv[1] > 0 else -lv
            lv = unit(lv+unit(gr)*np.clip((y[-1]-hsample(way[-1][None])[0])/25, -1, 1)); d_ = unit(d_*.72+lv*.28); way.append(way[-1]+d_*14)
        T = way[-1]; h1 = d_
    for sg in (1, -1):
        t = np.linspace(0, 1, 24)[:, None]; e = p+nn*7*sg; n1 = np.array([-h1[1], h1[0]]); ENDS.append(dict(name=n+' end', cls='ramp', xz=(1-t)**3*e+3*(1-t)**2*t*(e+h*70)+3*(1-t)*t**2*(T+n1*1.9*sg-h1*70)+t**3*(T+n1*1.9*sg), y0=float(y[0] if start else y[-1]), term=len(TERM)))
    h = h1; TERM.append((n, T, h))
    if n == 'I-95': continue                            # it goes on as Highway 1, at both ends
    if n == 'I-195' and start:                          # to the ocean: a few more metres to Highway 1, square onto it
        q_ = SHORE[int(np.argmin(np.linalg.norm(SHORE-(T+h*90), axis=1)))]; print('  end of I-195 at the ocean, %.0f m to Highway 1' % np.linalg.norm(q_-T)); m_ = T+h*np.linalg.norm(q_-T)*.4; u_ = np.linspace(0, 1, 9)[:, None]
        STATE.append(dict(name='Ashburn avenue', cls='arterial', xz=resample((1-u_)**2*T+2*(1-u_)*u_*m_+u_**2*q_, 18.), town='Ashburn', zone=2, keep=True, anchor=T)); continue
    # on to the nearest avenue or state road ahead
    best = None
    for r in RD+STATE:
        if r['cls'] == 'street' and r.get('zone', 4) != 4: continue
        if n == 'I-195' and r['town'] != 'Cape Ironwood': continue
        for k in range(0, len(r['xz']), 2):
            v = r['xz'][k]-T; d = np.linalg.norm(v)
            if d < 40: continue
            cost = d*(1.6-.6*(v@h)/d)*(1 if r['cls'] != 'street' else 1.3)
            if best is None or cost < best[0]: best = (cost, r['xz'][k], r['name'])
    B = best[1]; d = np.linalg.norm(B-T)
    print('  end of', n, '-> %.0f m to' % d, best[2])
    if d < 700: ctl = np.vstack([[T-h*60], [T], [T+h*min(120, d*.35)], [B]]); line = spline(np.vstack([[T], [T+h*min(100, d*.3)], [B]])/W, 15)
    else:
        X = np.clip(base+used-1.6*np.clip(1-dH/110, 0, 1)*(np.hypot(xx-T[0], yy-T[1]) < 600), 0, None); cells, fails = pf_route(n+' end', [T+h*100, B], 'steep', 1, extra=X); line, _ = smooth_path(cells, 20); line = np.vstack([[T], [T+h*50], line]); 
        for _ in range(6): line[1:-1] = (line[:-2]+2*line[1:-1]+line[2:])/4
    line = resample(line, 18); line[0] = T; line[-1] = B
    STATE.append(dict(name={'I-95': 'SR-95', 'I-75': 'SR-75', 'I-75N': 'SR-75', 'I-80': 'SR-80', 'I-195': 'SR-19'}[n], cls='state', xz=line, town='', zone=5, keep=True, anchor=T))

# ------------------------------------------------------------------ what runs along a state road, right beside it, gives way
sp = np.vstack([r['xz'] for r in STATE]); st = np.vstack([np.gradient(r['xz'], axis=0) for r in STATE]); st /= np.linalg.norm(st, axis=1)[:, None]+1e-9; S5 = KD(sp); SE = KD(np.vstack([[r['xz'][0], r['xz'][-1]] for r in STATE])); out = []
def split_keep(r, ok, n=3):
    idx = np.flatnonzero(ok); o = []
    for run in np.split(idx, np.flatnonzero(np.diff(idx) > 1)+1) if len(idx) else []:
        if len(run) >= n: o.append({k: (v[run] if isinstance(v, np.ndarray) and len(v) == len(ok) else v) for k, v in r.items()})
    return o
for r in RD:
    d, k = S5.query(r['xz']); t = np.gradient(r['xz'], axis=0); t /= np.linalg.norm(t, axis=1)[:, None]+1e-9; out += split_keep(r, ~((d < 38) & (np.abs((t*st[k]).sum(1)) > .80) & (SE.query(r['xz'])[0] > 75)))
RD = out+STATE
pickle.dump((RD, LINE, SYSRAMPS, OLDSR7, OKX, RAMPX, TERM, ENDS), open('stage2.pkl', 'wb'))
print('stage 2 done, %.0f s' % (time.time()-T0))

# ------------------------------------------------------------------ exits
def cut_clean(RD):
    L, E, at, nodes, f = clean(RD, keepends=[T for _, T, _ in TERM]+DEADEND); return rebuild(RD, L, E, nodes, minlen=18)
RD = cut_clean(RD)
def crossings():
    o = []
    for n, (c, y, br, tu) in LINE.items():
        G = LineString(c); s = arclen(c)
        for k, r in enumerate(RD):
            if r['cls'] not in ('arterial', 'state') and r['zone'] != 4: continue
            q = LineString(r['xz'])
            if not q.intersects(G): continue
            x = q.intersection(G)
            for p in getattr(x, 'geoms', [x]):
                sp_ = G.project(p); i = int(np.clip(np.searchsorted(s, sp_), 2, len(c)-3)); t = unit(c[i+2]-c[i-2]); j = int(np.argmin(np.linalg.norm(r['xz']-[p.x, p.y], axis=1))); d = unit(r['xz'][min(j+2, len(r['xz'])-1)]-r['xz'][max(j-2, 0)])
                o.append(dict(hw=n, i=i, s=sp_, p=np.array([p.x, p.y]), road=k, skew=abs(t@d), ok=bool(OK2[n][i]), tun=bool(tu[max(0, i-3):i+4].any())))
    return o
XS = crossings(); chosen = []; HALF = {}
for hw_, u_, v_, half in (('I-195', .8594, .5875, 1), ('I-195', .8778, .5871, 1), ('I-95', .8310, .4640, 0)):          # the two on the way to the ocean serve I-95 only: a half each (1: the side of the later points of the line)
    i_ = int(np.argmin(np.linalg.norm(LINE[hw_][0]-np.array([u_, v_])*W, axis=1))); RAMPX.append((hw_, i_)); HALF[(hw_, i_)] = half
def town_of(p): return min(CITIES, key=lambda t: np.linalg.norm(np.array(CITIES[t][:2])*W-p)/(CITIES[t][3]*W))
def far(x, gap): return all(q['hw'] != x['hw'] or abs(q['s']-x['s']) > gap for q in chosen)
for n, i in RAMPX:                                   # where a state road was led across
    s = arclen(LINE[n][0])[i]; c = [x for x in XS if x['hw'] == n and abs(x['s']-s) < 260 and x['skew'] < .6]
    if c: x = min(c, key=lambda x: abs(x['s']-s)+(0 if RD[x['road']]['cls'] == 'state' or (n, i) in HALF else 300)); x['half'] = HALF.get((n, i), 0); (chosen.append(x) if far(x, 560 if x['half'] else 900) else print('  too close to another exit:', n, i))
    else: print('  no crossing found for the exit on', n, i)
for x in sorted([x for x in XS if x['ok'] and not x['tun'] and x['skew'] < .55 and RD[x['road']]['cls'] != 'street'], key=lambda x: (RD[x['road']]['cls'] != 'state', x['skew'])):
    t = town_of(x['p']); gap = 1350 if t == 'Ashburn' else 2300
    if far(x, gap): chosen.append(x)
print(len(chosen), 'exits:', ', '.join('%s %s' % (x['hw'], town_of(x['p'])) for x in sorted(chosen, key=lambda x: (x['hw'], x['s']))))
def bez(p0, c, p2, n): t = np.linspace(0, 1, n)[:, None]; return (1-t)**2*p0+2*(1-t)*t*c+t**2*p2
RAMPS = []; EXITS = []
for x in chosen:
    line, yl, *_ = LINE[x['hw']]; sl = arclen(line); tl = np.gradient(line, axis=0); tl /= np.linalg.norm(tl, axis=1)[:, None]; nl = np.stack([-tl[:, 1], tl[:, 0]], 1); C = x['p']; cr = RD[x['road']]; G = LineString(cr['xz']); sc = G.project(Point(C)); a_ = tl[x['i']]; nrm = nl[x['i']]
    def on(ds, off): s_ = np.clip(x['s']+ds, 0, sl[-1]); return np.array([np.interp(s_, sl, line[:, 0]+nl[:, 0]*off), np.interp(s_, sl, line[:, 1]+nl[:, 1]*off)])
    for sg in (-1, 1):
        # where the ramps meet the crossing road: 64 m from the middle
        cand = [q for q in (sc-66, sc+66) if 0 < q < G.length]; cand = [q for q in cand if (np.array(G.interpolate(q).coords[0])-C)@nrm*sg > 0]
        if not cand: print('    a side without room at', x['hw'], C.round()); continue
        pT = np.array(G.interpolate(cand[0]).coords[0])
        for eps in ((-1, 1) if not x.get('half') else (x['half'],)):
            top_ = max(hsample(C[None])[0], np.interp(x['s'], sl, yl)+7.3); top_ = hsample(C[None])[0] if np.interp(x['s'], sl, yl) > hsample(C[None])[0]+8.5 else top_; lo_, tap = (290, 120) if x.get('half') else (380, 230); far_ = lo_
            for _ in range(3): far_ = float(np.clip(abs(top_-np.interp(x['s']+eps*far_, sl, yl))/.052+70, lo_, 620 if lo_ == 380 else 330))
            tp = np.array([on(eps*q, sg*(9.0+4.6*(lambda t: t*t*(3-2*t))(min(1., (far_+tap-q)/75.)))) for q in np.linspace(far_+tap, far_, 24)]); path = np.vstack([tp, bez(on(eps*far_, sg*13.6), on(eps*far_*.32, sg*34), pT, 50)[1:]]); RAMPS.append(dict(name=x['hw']+' exit ramp', cls='ramp', xz=resample(path, 8), hw=x['hw'], ds=eps, x=C, pT=pT, town='', zone=5))
    EXITS.append(dict(road=x['hw'], x=float(C[0]), z=float(C[1]), town=town_of(C), connectors=[]))
# streets in the way of a ramp stop short of it; what is left hanging goes
rp = KD(np.vstack([r['xz'] for r in RAMPS])); rT = KD(np.array([r['pT'] for r in RAMPS])); out = []
for r in RD:
    if r['cls'] != 'street': out.append(r); continue
    q = resample(r['xz'], 6); d = rp.query(r['xz'])[0]
    out += split_keep(r, d > 24) if (rp.query(q)[0] < 22).any() else [r]
for r in out: r.pop('jn', None)
RD = cut_clean(out)
# one net: drop bits of street that hang on nothing
L, E, at, nodes, f = clean(RD, keepends=[T for _, T, _ in TERM]+DEADEND); cf, ln = components(RD, L, E); main = max(ln, key=ln.get); lost = {}
for e in E:
    if e[5] and cf(e[3]) != main: e[5] = False; lost[RD[e[0]]['name']] = lost.get(RD[e[0]]['name'], 0)+e[2]-e[1]
print('not joined to the rest, taken out:', {k: round(v) for k, v in lost.items()}); RD = rebuild(RD, L, E, nodes, minlen=18)
# ------------------------------------------------------------------ no road ends in the middle of nowhere
# a loose end goes on to the next road ahead if there is one near; if not, an avenue is taken back to its last crossing and a side street gets a turning place
def loose(RD):
    P = np.vstack([r['xz'] for r in RD]+[r['xz'] for r in RAMPS]+[r['xz'] for r in ENDS]); O_ = np.concatenate([np.full(len(r['xz']), k) for k, r in enumerate(RD+RAMPS+ENDS)]); T = KD(P); G = [LineString(r['xz']) for r in RD]; TR = STRtree(G); out = []
    for k, r in enumerate(RD):
        for e in (0, -1):
            p = r['xz'][e]; L_ = arclen(r['xz'])[-1]
            if any(O_[i] != k for i in T.query_ball_point(p, 12.)) or any(G[j].distance(Point(p)) < 9 for j in TR.query(Point(p).buffer(9)) if j != k): continue
            if any(np.linalg.norm(p-t[1]) < 30 for t in TERM): continue
            if np.linalg.norm(p-top) < 90: continue                       # the place to turn round up on the mountain
            out.append((k, e))
    return out, G, TR
def mend(RD):
    ends, G, TR = loose(RD); cut = {}; n_on = n_back = n_turn = 0; new = [dict(r, xz=r['xz'].copy(), jn=r['jn'].copy()) for r in RD]
    for k, e in ends:
        r = RD[k]; q = r['xz'] if e else r['xz'][::-1]; j = r['jn'] if e else r['jn'][::-1]; p = q[-1]; h = unit(p-q[max(0, len(q)-3)]); best = None
        for a in (0, -12, 12, -25, 25, -40, 40):
            c_, s_ = math.cos(math.radians(a)), math.sin(math.radians(a)); d = np.array([h[0]*c_-h[1]*s_, h[0]*s_+h[1]*c_]); ray = LineString([p+d*2, p+d*230])
            for i in TR.query(ray):
                if i == k or (RD[i].get('median') and r['cls'] == 'street'): continue
                x = G[i].intersection(ray)
                if x.is_empty: continue
                for g in getattr(x, 'geoms', [x]):
                    c = np.array(g.coords[0]); D = np.linalg.norm(c-p); cost = D*(1+abs(a)/60)
                    if best is None or cost < best[0]: best = (cost, c, D)
        ok = False
        if best is not None:
            m = np.linspace(p, best[1], max(3, int(best[2]/8)+1)); g = hsample(m); ok = HT.query(m)[0].min() > 45 and ST.query(m)[0].min() > 24 and g.min() > 1. and np.abs(np.gradient(g)/(best[2]/(len(m)-1))).max() < .17
        if ok:
            m = np.linspace(p, best[1], max(2, int(best[2]/16)+1))[1:]; q2 = np.vstack([q, m]); j2 = np.r_[j, np.zeros(len(m)-1, bool), True]; n_on += 1
        else:
            s = arclen(q); at_ = np.flatnonzero(j[:-1]); back = s[-1]-s[at_[-1]] if len(at_) else 1e9
            if back < 1e8 and (r['cls'] != 'street' or back < 95): q2, j2 = q[:at_[-1]+1], j[:at_[-1]+1]; n_back += 1
            elif back > 1e8 and (r['cls'] != 'street' or s[-1] < 95): cut[k] = True; continue
            else: new[k].setdefault('turn', []).append(p); n_turn += 1; continue
        if len(q2) < 2: cut[k] = True; continue
        RD[k] = dict(RD[k], xz=q2 if e else q2[::-1], jn=j2 if e else j2[::-1]); new[k].update(xz=RD[k]['xz'], jn=RD[k]['jn'])
    print('loose ends: %d carried on to the next road, %d taken back, %d with a turning place, %d roads gone' % (n_on, n_back, n_turn, len(cut))); return [r for k, r in enumerate(new) if k not in cut]
def square(RD):
    """A road that slides into another at a small angle would lie on it for a hundred metres: bend its end so that it comes in squarely"""
    G = [LineString(r['xz']) for r in RD]; TR = STRtree(G); n = 0
    for k, r in enumerate(RD):
        for e in (0, -1):
            q = RD[k]['xz'] if e else RD[k]['xz'][::-1]; j = RD[k]['jn'] if e else RD[k]['jn'][::-1]; p = q[-1]; s = arclen(q)
            if s[-1] < 140 or r['cls'] not in ('street', 'state'): continue
            for o in TR.query(Point(p).buffer(6)):
                if o == k or G[o].distance(Point(p)) > 6: continue
                u = G[o].project(Point(p)); L_ = G[o].length
                if u < 15 or u > L_-15: continue                      # end to end is no slide
                f = lambda v: np.array(G[o].interpolate(min(max(v, 0), L_)).coords[0]); t = unit(f(u+8)-f(u-8)); i = int(np.searchsorted(s, s[-1]-45)); h = unit(p-q[i])
                if abs(t[0]*h[1]-t[1]*h[0]) > .62: continue
                d = np.array([G[o].distance(Point(x)) for x in q]); far_ = np.flatnonzero(d > 44)
                if not len(far_) or s[-1]-s[far_[-1]] > 330 or far_[-1] < 2: continue
                m = int(far_[-1]); 
                if j[m+1:-1].any(): continue
                Q = q[m]; uq = G[o].project(Point(Q)); sg = np.sign(u-uq) if abs(u-uq) > 1 else 1; T = f(uq+sg*24); tt = unit(f(uq+sg*24+6)-f(uq+sg*24-6)); nn = np.array([-tt[1], tt[0]]); nn = nn if (Q-T)@nn > 0 else -nn; hq = unit(q[m]-q[m-1]); D = np.linalg.norm(T-Q)
                w = np.linspace(0, 1, max(5, int(D/7)))[:, None]; c = (1-w)**3*Q+3*(1-w)**2*w*(Q+hq*D*.4)+3*(1-w)*w*w*(T+nn*D*.5)+w**3*T; q2 = np.vstack([q[:m], c]); j2 = np.r_[j[:m+1], np.zeros(len(c)-1, bool)]; j2[-1] = True; RD[k] = dict(RD[k], xz=q2 if e else q2[::-1], jn=j2 if e else j2[::-1]); n += 1; break
    print(n, 'roads bent to come in squarely'); return RD
EK = KD(np.vstack([r['xz'] for r in ENDS])); TK = KD(np.array([t[1] for t in TERM]))
def box(a, n): a = np.asarray(a, float); return np.convolve(a, np.ones(n), 'same') if len(a) >= n else np.full(len(a), a.sum())
def doubles(RD):
    """Two lattices sometimes put streets on top of each other: the smaller one gives way there"""
    rank = {'street': 0, 'arterial': 1, 'state': 2}; Q = [resample(r['xz'], 5) for r in RD]; P = np.vstack(Q); O_ = np.concatenate([np.full(len(q), k) for k, q in enumerate(Q)]); H_ = np.vstack([np.gradient(q, axis=0) for q in Q]); H_ /= np.linalg.norm(H_, axis=1)[:, None]+1e-9; T = KD(P); out = []; n = 0; n0_ = np.r_[0, np.cumsum([len(q) for q in Q])]
    for k, r in enumerate(RD):
        bad = np.zeros(len(Q[k]), bool)
        if r['cls'] != 'state':
            for i, nb in enumerate(T.query_ball_point(Q[k], 8. if r['cls'] == 'street' else 11.)): bad[i] = any(O_[b] != k and abs(H_[b]@H_[n0_[k]+i]) > .86 and (3 if RD[O_[b]].get('keep') else rank[RD[O_[b]]['cls']], -O_[b]) > (3 if r.get('keep') else rank[r['cls']], -k) for b in nb)
        if r['cls'] == 'street': bad |= box((EK.query(Q[k])[0] < 15) & (TK.query(Q[k])[0] > 26), 7) > 0          # nor across the end of an interstate
        run = np.flatnonzero(box(bad, 6) >= 5)
        if not len(run): out.append(r); continue
        s = arclen(r['xz']); s5 = arclen(Q[k]); js = np.unique(np.r_[0, np.flatnonzero(r['jn']), len(s)-1]); keep = np.ones(len(js)-1, bool)
        for a in range(len(js)-1): keep[a] = not ((s5[run] > s[js[a]]+1) & (s5[run] < s[js[a+1]]-1)).any()
        n += int((~keep).sum()); a = 0
        while a < len(keep):
            if not keep[a]: a += 1; continue
            b = a
            while b < len(keep) and keep[b]: b += 1
            out.append(dict(r, xz=r['xz'][js[a]:js[b]+1], jn=r['jn'][js[a]:js[b]+1])); a = b
    print(n, 'pieces that lay on another road, gone'); return out
RD = doubles(square(RD))
for _ in range(4):
    for r in RD: r.pop('turn', None)
    RD = square(mend(RD))
RD = doubles(RD); RD = mend(RD)
def thread(RD, route='SR-1'):
    """Where a leg of Highway 1 comes to a town and the next one leaves it, the shortest way between them becomes the highway: one road from end to end"""
    P = []; O_ = []
    for k, r in enumerate(RD):
        for v in np.flatnonzero(r['jn'] | (np.arange(len(r['xz'])) == 0) | (np.arange(len(r['xz'])) == len(r['xz'])-1)): P.append(r['xz'][v]); O_.append((k, int(v)))
    P = np.array(P); par = list(range(len(P)))
    def f(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for a, b in KD(P).query_pairs(9.5): par[f(a)] = f(b)
    TA = KD(np.vstack([r['xz'] for r in RD])); own = np.concatenate([np.full(len(r['xz']), k) for k, r in enumerate(RD)]); of = collections.defaultdict(list)
    for i, (k, v) in enumerate(O_): of[k].append((v, i))
    G = collections.defaultdict(list)
    for k, L in of.items():
        L.sort(); s = arclen(RD[k]['xz']); w = {'state': 1., 'arterial': 1., 'street': 1.7}[RD[k]['cls']]*(5. if RD[k]['cls'] == 'state' and RD[k]['name'] != route else 1.)
        for (v0, i0), (v1, i1) in zip(L, L[1:]): G[f(i0)].append((f(i1), (s[v1]-s[v0])*w, k, v0, v1)); G[f(i1)].append((f(i0), (s[v1]-s[v0])*w, k, v0, v1))
    one = [k for k, r in enumerate(RD) if r['name'] == route]; comp = {}                  # the pieces there are, and which hang together
    def root(x):
        while comp.setdefault(x, x) != x: x = comp[x]
        return x
    for k in one:
        L = [f(i) for _, i in of[k]]
        for a in L[1:]: comp[root(a)] = root(L[0])
    import heapq; mark = collections.defaultdict(set)
    while True:
        sets = collections.defaultdict(set)
        for x in list(comp): sets[root(x)].add(x)
        if len(sets) < 2: break
        best = None
        for q, S in sets.items():                    # the shortest way from any piece to another
            D = {x: (0., None) for x in S}; H = [(0., x) for x in S]; heapq.heapify(H)
            while H:
                d, x = heapq.heappop(H)
                if d > D[x][0] or (best and d >= best[0]) or d > 60000: continue
                if x in comp and root(x) != q: best = (d, x, dict(D)); break
                for y, w, k, a, b in G[x]:
                    if y not in D or d+w < D[y][0]: D[y] = (d+w, (x, k, a, b)); heapq.heappush(H, (d+w, y))
        if best is None: print('  Highway 1 stays in', len(sets), 'pieces', [[(np.vstack([RD[k]['xz'][v] for k in one for v, i in of[k] if f(i) in S])[w]).round().tolist() for w in (0, -1)] for S in sets.values()]); break
        d, x, D = best; a = x
        while D[x][1]: y, k, v0, v1 = D[x][1]; mark[k].add((v0, v1)); comp[root(y)] = root(a); x = y
        comp[root(x)] = root(a)
    out = []; L_ = 0.
    for k, r in enumerate(RD):
        if k not in mark: out.append(r); continue
        vs = [v for v, _ in sorted(of[k])]; runs = []
        for a, b in zip(vs, vs[1:]):
            m = (a, b) in mark[k]
            if runs and runs[-1][2] == m: runs[-1][1] = b
            else: runs.append([a, b, m])
        for a, b, m in runs:
            q = dict(r, xz=r['xz'][a:b+1], jn=r['jn'][a:b+1].copy()); q['jn'][0] |= a > 0; q['jn'][-1] |= b < len(r['xz'])-1
            if m: q['name'] = route; q['cls'] = 'state' if r['cls'] == 'state' else 'arterial'; L_ += arclen(q['xz'])[-1]
            out.append(q)
    print('Highway 1 through the towns: %.1f km of their streets carry its number, %.1f km in all' % (L_/1000, sum(arclen(r['xz'])[-1] for r in out if r['name'] == route)/1000)); return out
RD = thread(RD)
# and 16 along the avenue it comes to, as far as the middle of downtown
_d = np.array([.8600, .5400])*W; _k = min((k for k, r in enumerate(RD) if r['town'] == 'Ashburn' and r['cls'] == 'arterial' and not r.get('median') and abs(r['xz'][-1, 1]-r['xz'][0, 1]) > 2*abs(r['xz'][-1, 0]-r['xz'][0, 0])), key=lambda k: np.linalg.norm(RD[k]['xz']-_d, axis=1).min()); _r = RD[_k]; _j = np.flatnonzero(_r['jn']); _i = int(np.argmin(np.linalg.norm(_r['xz'][_j]-_d, axis=1))); _i = min(_i, len(_j)-2); _a, _b = _j[_i], _j[_i+1]; _o = []
for a_, b_, m_ in ((0, _a, False), (_a, _b, True), (_b, len(_r['xz'])-1, False)):
    if b_ > a_: _q = dict(_r, xz=_r['xz'][a_:b_+1], jn=_r['jn'][a_:b_+1].copy()); _o.append(dict(_q, name='CR-15') if m_ else _q)
RD = thread(RD[:_k]+_o+RD[_k+1:], 'CR-15')
# a few streets that nothing leads to: away with them
_V = np.vstack([r['xz'] for r in RD]); _O = np.concatenate([np.full(len(r['xz']), k) for k, r in enumerate(RD)]); _M = np.concatenate([r['jn'] | (np.arange(len(r['xz'])) == 0) | (np.arange(len(r['xz'])) == len(r['xz'])-1) for r in RD]); _p = list(range(len(RD)))
def _root(x):
    while _p[x] != x: _p[x] = _p[_p[x]]; x = _p[x]
    return x
_i = np.flatnonzero(_M)
for a, b in KD(_V[_i]).query_pairs(11.5): _p[_root(_O[_i[a]])] = _root(_O[_i[b]])
_n = collections.Counter(_root(k) for k in range(len(RD))); _big = _n.most_common(1)[0][0]; _x = [k for k in range(len(RD)) if _root(k) != _big]; print('not connected:', [(RD[k]['name'], RD[k]['cls'], RD[k]['xz'][0].round().tolist()) for k in _x]); RD = [r for k, r in enumerate(RD) if _root(k) == _big or r['cls'] != 'street']
pickle.dump((RD, LINE, SYSRAMPS, OLDSR7, OKX, RAMPS, TERM, ENDS, EXITS), open('stage3.pkl', 'wb'))
print('stage 3: %d roads %.0f km, %.0f s' % (len(RD), sum(arclen(r['xz'])[-1] for r in RD)/1000, time.time()-T0))
