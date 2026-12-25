"""Fills the land with buildings along the new roads: what stands where follows from the kind of road and the place.
Needs roads5.pkl, height_roads.npy, sites.json, stations.json. Writes building tiles, street furniture, objects.tobj, buildings.npy."""
import pickle, json, time, glob, sys, subprocess
from common import *
import os
import arch, arch_old, sheets5
from arch import C
T0 = time.time(); OUT = 'out/'; OFF = 50.0; rng = np.random.default_rng(2024); px = W/(N-1)
for f in glob.glob(OUT+'rigit_bld_*')+glob.glob(OUT+'rigit_det_*')+glob.glob(OUT+'rigit_capitol*')+glob.glob(OUT+'rigit_gas_station*'): os.remove(f)
ROADS = pickle.load(open('roads5.pkl', 'rb')); H = np.load('height_roads.npy').astype(np.float64); RM = np.load('keepmask.npy'); SITES = json.load(open('sites.json')); ST = json.load(open('stations.json')); EXITS = json.load(open('exits.json'))
arclen = lambda p: np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
def hs(p, H=None):
    H = globals()['H'] if H is None else H; q = np.clip(np.atleast_2d(p)/px, 0, N-1.001); i = q[:, 0].astype(int); j = q[:, 1].astype(int); a = q[:, 0]-i; b = q[:, 1]-j; return H[j, i]*(1-a)*(1-b)+H[j, i+1]*a*(1-b)+H[j+1, i]*(1-a)*b+H[j+1, i+1]*a*b
# ------------------------------------------------------------------ what is taken, on a 2 m grid
Q = 2.0; M = int(W/Q); occ = np.zeros((M, M), np.uint8)
wet = cv2.resize((np.load('height_roads.npy') < 1.6).astype(np.uint8), (M, M), interpolation=cv2.INTER_NEAREST); occ[cv2.dilate(wet, np.ones((9, 9), np.uint8)) > 0] = 1
for r in ROADS:
    half = {'interstate': 4+3.5+9, 'ramp': 2.8+1+4, 'state': r['width']/2+r['bwidth']+1.2, 'arterial': r['width']/2+r['bwidth']+1.6, 'street': r['width']/2+r['bwidth']+1.4}[r['cls']]; cv2.polylines(occ, [np.round(r['xz']/Q*16).astype(np.int32).reshape(-1, 1, 2)], False, 1, max(1, int(round(2*half/Q))), cv2.LINE_8, 4)
for r in ROADS:
    if not r['median']: continue
    p = r['xz']; t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n_ = np.c_[-t[:, 1], t[:, 0]]; n_ = n_ if np.mean(hs(p+n_*90)) < np.mean(hs(p-n_*90)) else -n_
    for a in range(len(p)-1): cv2.fillConvexPoly(occ, np.round(np.array([p[a], p[a+1], p[a+1]+n_[a+1]*260, p[a]+n_[a]*260])/Q*16).astype(np.int32), 1, cv2.LINE_8, 4)
for s in SITES: cv2.circle(occ, (int(s['x']/Q), int(s['z']/Q)), int((52 if s['kind'] != 'garage' else 56)/Q), 1, -1)
import lots
for s in ST: O, ex, ez = lots.frame(s); cv2.fillConvexPoly(occ, np.round(np.array([O+ex*a+ez*b for a, b in ((-22, -20), (22, -20), (22, 24), (-22, 24))])/Q*16).astype(np.int32), 1, cv2.LINE_8, 4)
VEN = json.load(open('venues.json')) if os.path.exists('venues.json') else []
for s in VEN: O, ex, ez = np.array([s['x'], s['z']]), np.array(s['ex']), np.array(s['ez']); cv2.fillConvexPoly(occ, np.round(np.array([O+ex*a+ez*b for a, b in ((-s['w']/2-6, -12), (s['w']/2+6, -12), (s['w']/2+6, s['d']+8), (-s['w']/2-6, s['d']+8))])/Q*16).astype(np.int32), 1, cv2.LINE_8, 4)
def poly(O, ex, ez, x0, x1, z0, z1): return np.array([O+ex*x0+ez*z0, O+ex*x1+ez*z0, O+ex*x1+ez*z1, O+ex*x0+ez*z1])
def roi(P):
    lo = np.floor(P.min(0)/Q).astype(int)-1; hi = np.ceil(P.max(0)/Q).astype(int)+2
    if (lo < 2).any() or (hi > M-3).any(): return None
    m = np.zeros((hi[1]-lo[1], hi[0]-lo[0]), np.uint8); cv2.fillConvexPoly(m, np.round((P/Q-lo)*16).astype(np.int32), 1, cv2.LINE_8, 4); return lo, hi, m
def free(P):
    c = P.mean(0); e0, e1 = P[1]-P[0], P[3]-P[0]; l0, l1 = np.linalg.norm(e0), np.linalg.norm(e1); a, b = min(1.3, l0*.2)*e0/l0, min(1.6, l1*.2)*e1/l1; r = roi(np.array([P[0]+a+b, P[1]-a+b, P[2]-a-b, P[3]+a-b])); 
    if r is None: return False
    lo, hi, m = r; return not (occ[lo[1]:hi[1], lo[0]:hi[0]] & m).any()
TK = np.zeros((N, N), bool); GUARD = [False]                    # samples of the land that somebody's building already stands on
def take(P):
    lo, hi, m = roi(P); occ[lo[1]:hi[1], lo[0]:hi[0]] |= m
    c = P.mean(0); k = np.maximum(np.linalg.norm(P-c, axis=1), 1.)[:, None]; g = np.round((c+(P-c)*(k+px*.8)/k)/px).astype(np.int32); a, b = g.min(0)-1, g.max(0)+2; t = np.zeros((b[1]-a[1], b[0]-a[0]), np.uint8); cv2.fillPoly(t, [g-a], 1); TK[a[1]:b[1], a[0]:b[0]] |= t > 0
# ------------------------------------------------------------------ signs
DJ = sheets5.DJ; S = sheets5.Signs(); RS = sheets5.Signs(sheets5.RoadCell); W_ = (246, 244, 236)
SHOPN = [('DINER', (150, 34, 30)), ('HARDWARE', (36, 70, 52)), ('PAWN', (196, 146, 36)), ('BAKERY', (120, 74, 44)), ('BOOKS', (44, 60, 100)), ('PHARMACY', (30, 96, 72)), ('LAUNDROMAT', (40, 96, 150)), ('BARBER', (150, 40, 44)), ('CAFE', (86, 56, 38)), ('RECORDS', (40, 38, 44)), ('TV REPAIR', (62, 66, 74)), ('SHOES', (110, 44, 60)), ('FLOWERS', (120, 60, 110)), ('PIZZA', (178, 46, 34)), ('DONUTS', (212, 108, 120)), ('GROCERY', (44, 104, 48)), ('LIQUOR', (90, 32, 80)), ('TAILOR', (52, 52, 66)), ('CAMERAS', (34, 34, 38)), ('TOYS', (222, 120, 34)), ('OPTICIAN', (34, 84, 110)), ('BUTCHER', (140, 36, 36)), ('FURNITURE', (104, 78, 46)), ('MUSIC', (60, 40, 92)), ('SPORTS', (30, 78, 130)), ('TAVERN', (66, 44, 28))]
shopc = [S.add('shop '+n, n, c, W_ if sum(c) < 420 else (30, 26, 22), border=tuple(int(v*.6) for v in c)) for n, c in SHOPN]
rough_c = [S.add('shop '+n, n, c, W_ if sum(c) < 420 else (30, 26, 22), border=tuple(int(v*.6) for v in c)) for n, c in (('LIQUOR', (120, 24, 30)), ('BAIL BONDS', (226, 188, 40)), ('CHECKS CASHED', (30, 84, 50)), ('USED TIRES', (44, 46, 50)))]+[shopc[2], shopc[6]]; HOOD = [0.]
INDC = [S.add('ind '+n, n, c, W_) for n, c in (('CALDER FREIGHT', (36, 62, 96)), ('HARBOR COLD STORAGE', (60, 110, 140)), ('MERRIN LUMBER', (92, 66, 38)), ('RIGBY STEEL', (74, 78, 84)), ('TOOL AND DIE', (130, 50, 36)), ('SELF STORAGE', (206, 108, 30)))]
OFFC = [S.add('off '+n, n, (32, 34, 38), (222, 206, 160)) for n in ('CALDER BUILDING', 'HARBOR TRUST', 'MERIDIAN HOUSE', 'COMMERCE CENTER', 'LAKE STREET TOWER', 'NORTHSHORE LIFE')]
CIV = {k: S.add('civ '+k, t, bg, fg, border=fg) for k, t, bg, fg in (('police', 'POLICE', (24, 42, 84), W_), ('post', 'POST OFFICE', (30, 56, 104), W_), ('fire', 'FIRE DEPT', (160, 30, 26), W_), ('hall', 'TOWN HALL', (206, 198, 180), (52, 46, 38)), ('library', 'LIBRARY', (206, 198, 180), (52, 46, 38)), ('bank', 'SAVINGS BANK', (206, 198, 180), (52, 46, 38)), ('clinic', 'CLINIC', W_, (30, 90, 120)), ('hospital', 'HOSPITAL', W_, (196, 30, 34)), ('school', 'PUBLIC SCHOOL', (206, 198, 180), (52, 46, 38)), ('market', 'FOOD BARN', (190, 38, 32), (250, 226, 120)), ('diner', 'BLUE PLATE DINER', (30, 60, 120), W_), ('motel', 'MOTEL  VACANCY', (24, 84, 80), (250, 214, 110)), ('gas', 'GAS  1.35', (178, 34, 30), W_))}
GREEN = (18, 92, 62); POP = {'Ashburn': '1,480,000', 'Westfield': '212,000'}
TOWNS = {t: RS.add('town '+t, t.upper(), GREEN, W_, DJ, .35, 'POP. '+POP.get(t, '{:,}'.format(2100+(sum(map(ord, t))*37) % 9000)), W_) for t in CITIES}
WT = {t: RS.add('water '+t, t.upper(), (223, 226, 224), (40, 62, 90), sheets5.ANT, .5, small=True) for t in CITIES if CITIES[t][2] == 'town'}
SR = sorted({r['name'] for r in ROADS if r['cls'] == 'state' and r['name'][:3] in ('SR-', 'CR-', 'FR-')}, key=lambda n: int(n[3:])); SHLD = {n: RS.add('sr '+n, 'HIGHWAY 1' if n == 'SR-1' else ('FOREST ROAD ' if n[0] == 'F' else 'COUNTY ROAD ' if n[0] == 'C' and n != 'CR-15' else 'STATE ROUTE ')+str(number(n)), (238, 236, 228), (20, 20, 22), DJ, .3, border=(20, 20, 22), small=True) for n in SR}
EXS = {t: RS.add('exit '+t, 'EXIT  '+t.upper(), GREEN, W_, DJ, .5, border=W_, arrow=True) for t in sorted({e['town'] for e in EXITS})}
BB = [S.add('bb%d' % i, t, bg, fg, sub=sub, lit=.8) for i, (t, sub, bg, fg) in enumerate((('REDFIELD GARAGE', 'IF IT ROLLS, WE CAN FIX IT', (236, 176, 44), (30, 30, 34)), ('SOLIDE U1500', 'BUILT LIKE IT SAYS', (168, 38, 30), W_), ('BLUE PLATE DINER', 'PIE. COFFEE. MORE PIE.', (32, 64, 122), W_), ('CALDER COUNTY FAIR', 'HOGS, RIDES, FUNNEL CAKE', (60, 112, 60), W_), ('MOUNT UTICA', 'IT IS PROBABLY EXTINCT', (70, 90, 120), W_), ('FOOD BARN', 'WE SELL FOOD. IN A BARN.', (190, 38, 32), (250, 226, 120))))]
WARN = (246, 190, 30); [RS.add(k, t, WARN, (24, 24, 26), sub=sub, border=(24, 24, 26)) for k, t, sub in (('hwy ends', 'FREEWAY ENDS', '1/2 MILE'), ('lane left', 'LEFT LANE ENDS', 'MERGE RIGHT'), ('hwy curve', 'SHARP CURVE', '35 MPH'), ('chev left', '<  <  <', None))]
RS.add('cascades', 'CASCADES', (92, 58, 34), (240, 222, 176), DJ, .3, sub='STATE FOREST', border=(240, 222, 176))
sg = lambda: rough_c[rng.integers(len(rough_c))] if HOOD[0] > .5 and rng.random() < .5 else shopc[rng.integers(len(shopc))]; si = lambda: INDC[rng.integers(len(INDC))]; so = lambda: OFFC[rng.integers(len(OFFC))]
# ------------------------------------------------------------------ putting one down
TILE = 1024.; tiles = {}; ALLB = []; count = {}; PADS = []; WARM = []; GARD = []; PAVED = []; ROOMS = []; PARK = []; DRV = []; AT = [None]
MIDX = {m: i for i, m in enumerate(sheets5.MAT)}
def emit(b, O, ex, ez, y0, tag=''):
    key = (int(O[0]//TILE), int(O[1]//TILE)); t = tiles.setdefault(key, dict(q=[], d=[], c=[])); c = np.array([(key[0]+.5)*TILE, (key[1]+.5)*TILE])
    for L, src in ((t['q'], b.q), (t['d'], b.d)):
        if not src: continue
        P = np.array([q[1] for q in src], np.float32); G = np.empty_like(P); G[..., 0] = O[0]-c[0]+P[..., 0]*ex[0]+P[..., 2]*ez[0]; G[..., 1] = y0+P[..., 1]; G[..., 2] = O[1]-c[1]+P[..., 0]*ex[1]+P[..., 2]*ez[1]; L.append((np.array([MIDX[q[0]] for q in src], np.uint8), G, np.array([q[2] for q in src], np.float32)))
    for src in (b.q, b.d):                                          # what is paved, so that no grass grows on it (terrain/Forest.cpp)
        for q in src:
            if q[0] in ('walk', 'asphalt', 'roof', 'found') and len(q[1]) == 4 and max(a[1] for a in q[1]) < .4 and max(a[1] for a in q[1])-min(a[1] for a in q[1]) < .2: PAVED.append([c_ for a in q[1] for c_ in (O[0]+a[0]*ex[0]+a[2]*ez[0], O[1]+a[0]*ex[1]+a[2]*ez[1])])
    GARD.extend((O[0]+x*ex[0]+z*ez[0], O[1]+x*ex[1]+z*ez[1], h, k) for x, z, h, k in getattr(b, 'trees', ()))
    ROOMS.append((tag, tuple(map(float, O)), tuple(map(float, ex)), tuple(map(float, ez)), float(y0), b.p, [tuple(map(float, c)) for c in b.c]))
    yaw = math.degrees(math.atan2(-ex[1], ex[0]))
    for x0, x1, a, h, z0, z1 in b.c:
        m = O+ex*(x0+x1)/2+ez*(z0+z1)/2-c; t['c'].append((m[0]-(x1-x0)/2, m[0]+(x1-x0)/2, y0+a, y0+h, m[1]-(z1-z0)/2, m[1]+(z1-z0)/2, yaw)); P = poly(O, ex, ez, x0, x1, z0, z1)
        if h > 2.5 and (x1-x0) > 3: ALLB.append((P.min(0)[0], P.max(0)[0], P.min(0)[1], P.max(0)[1], y0, y0+h))
    for x0, x1, z0, z1, ya, yb, th in b.tilt:                       # a ramp: a slab turned round two axes. The engine turns first round z, then y, then x
        L = math.hypot(z1-z0, yb-ya); s_, c_ = (yb-ya)/L, (z1-z0)/L; m = O+ex*(x0+x1)/2+ez*((z0+z1)/2+s_*th/2)-c; y = y0+(ya+yb)/2-c_*th/2; w_ = math.radians(yaw); M = np.array([[math.cos(w_), 0, math.sin(w_)], [0, 1, 0], [-math.sin(w_), 0, math.cos(w_)]])@np.array([[1, 0, 0], [0, c_, s_], [0, -s_, c_]])
        ry = math.asin(max(-1., min(1., M[0, 2]))); rx, rz = (math.atan2(-M[1, 2], M[2, 2]), math.atan2(-M[0, 1], M[0, 0])) if abs(M[0, 2]) < .99999 else (math.atan2(M[2, 1], M[1, 1]), 0.)
        t['c'].append((m[0]-(x1-x0)/2, m[0]+(x1-x0)/2, y-th/2, y+th/2, m[1]-L/2, m[1]+L/2, 0., (math.degrees(rx), math.degrees(ry), math.degrees(rz))))
    if b.drives and AT[0]: DRV.append((*AT[0], O, ex, ez, float(y0), b.drives))
    if b.spaces: PARK.append((tag, [(O[0]+x*ex[0]+z*ez[0], y0+y, O[1]+x*ex[1]+z*ez[1], math.degrees(math.atan2(ex[0]*math.sin(math.radians(q))+ez[0]*math.cos(math.radians(q)), ex[1]*math.sin(math.radians(q))+ez[1]*math.cos(math.radians(q)))), n_) for x, y, z, q, n_ in b.spaces]))
    count[tag] = count.get(tag, 0)+1
from scipy.spatial import cKDTree as _KD
def road_samples():
    """Points every 3 m along both edges and the middle of every road, with the height the land may have there. Tunnels are left out."""
    A, Y = [], []
    for r in ROADS:
        p = np.asarray(r['xz'], float); sd_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        if len(p) < 2 or sd_[-1] < 1: continue
        q = np.linspace(0, sd_[-1], int(sd_[-1]/3)+2); c = np.stack([np.interp(q, sd_, p[:, k]) for k in (0, 1)], 1); t = np.gradient(c, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1), 1e-6)[:, None]; n_ = np.c_[-t[:, 1], t[:, 0]]
        y = np.interp(q, sd_, r['y']); bk = np.interp(q, sd_, r['bank'])
        for e in (-1., 0., 1.): o = e*(r['width']/2+.4); A.append(c+n_*o); Y.append(y+bk*o)
    A, Y = np.vstack(A), np.concatenate(Y); ok = hs(A)-Y < .3; return A[ok], Y[ok]-.05
SMP, SMY = road_samples(); SMT = _KD(SMP)
def under_roads(c, r):
    """Whatever was levelled next to a road, the land stays below it."""
    k = np.array(SMT.query_ball_point(c, r), int)
    if not len(k): return
    q = np.clip(SMP[k]/px, 0, N-1.001); i = q[:, 0].astype(int); j = q[:, 1].astype(int); a = q[:, 0]-i; b = q[:, 1]-j; IX = np.stack([i, i+1, i, i+1]); JX = np.stack([j, j, j+1, j+1]); WX = np.stack([(1-a)*(1-b), a*(1-b), (1-a)*b, a*b]); W2 = (WX**2).sum(0)
    for _ in range(12):
        d = (H[JX, IX]*WX).sum(0)-SMY[k]; m = d > .005
        if not m.any(): return
        np.minimum.at(H, (JX[:, m], IX[:, m]), H[JX[:, m], IX[:, m]]-WX[:, m]*d[m]/W2[m])
def pad(P, y, blend=22.):
    """Level the land under a lot, roads stay as they are."""
    c = P.mean(0); r = np.linalg.norm(P-c, axis=1).max()+blend+8; i0, i1 = int((c[0]-r)/px), int((c[0]+r)/px)+2; j0, j1 = int((c[1]-r)/px), int((c[1]+r)/px)+2; jj, ii = np.mgrid[j0:j1, i0:i1]; X = np.stack([ii*px, jj*px], -1).astype(float)
    e0, e1 = P[1]-P[0], P[3]-P[0]; l0, l1 = np.linalg.norm(e0), np.linalg.norm(e1); a = (X-P[0])@(e0/l0); b = (X-P[0])@(e1/l1); d = np.hypot(np.maximum(np.maximum(-a, a-l0), 0), np.maximum(np.maximum(-b, b-l1), 0)); w = np.clip((blend+6-d)/blend, 0, 1); w = w*w*(3-2*w); keep = RM[j0:j1, i0:i1] > 0; keep = keep | (TK[j0:j1, i0:i1] & (d > 1.)) if GUARD[0] else keep; blk = H[j0:j1, i0:i1]; H[j0:j1, i0:i1] = np.where(keep, blk, blk*(1-w)+(y-.06)*w); under_roads(c, r)
def place(b, ext, O, ex, ez, yr, tag, level=False, tol=2.0, most=7.):
    """b: building, O: middle of the front edge, yr: road height there."""
    w, d = ext; P = poly(O, ex, ez, -w/2, w/2, 0, d)
    if not free(P): return False
    g = hs(np.vstack([P, P.mean(0)[None], (P[0]+P[1])[None]/2, (P[2]+P[3])[None]/2]))
    if g.min() < 1.2: return False
    if level:
        if np.ptp(g) > most or abs(g.mean()-yr) > 4.5: return False
        y0 = yr-.02; pad(P, y0)
    else:
        if b.c: q = np.array([(c[0], c[1], c[4], c[5]) for c in b.c]); g = hs(np.vstack([poly(O, ex, ez, a[0], a[1], a[2], a[3]) for a in q]))
        if np.ptp(g) > tol+.9: return False
        y0 = max(g.max()-.25, yr-1.2 if tol < 1.5 else -99); 
        if b.drives and AT[0]:                            # the road's height at the driveway itself: on a slope that is not the height in front of the middle of the house
            import lots; r_ = ROADS[AT[0][0]]; x_ = [(q[0]+q[1])/2 for q in b.drives]; yr = float(np.mean(lots.along(r_, AT[0][2], np.array([O+ex*v-ez*(r_['bwidth']+2.4) for v in x_]))))+.05
        if b.drives and abs(y0-yr) > .30:                # whoever has a driveway stands about as high as the road, or the car would have to climb a wall
            y1 = float(np.clip(y0, yr-.30, yr+.30))
            if np.abs(g-y1).max() > 4.2: return False
            was, GUARD[0] = GUARD[0], True; pad(P, y1, 13.); GUARD[0] = was; y0 = y1
        elif y0-g.min() > 2.3: return False
    take(P); emit(b, O, ex, ez, y0, tag)
    if tag == 'park': GREEN.append(P.tolist())
    for x, z in b.lamps: WARM.append((O+ex*x+ez*z, y0+.1, ex, 'lot'))
    if hasattr(b, 'beacon'): BEAC.append((O+ex*b.beacon[0]+ez*b.beacon[2], y0+b.beacon[1]))
    return True
BEAC = []; GREEN = [[[float(cen_[0]+139*math.cos(a)), float(cen_[1]+139*math.sin(a))] for a in np.arange(40)*math.pi/20] for cen_ in [np.array(CAPITOL)*W]]          # lawns, not pavement (textures.py)
# a road that ends in the open gets a place to turn round (street5.py paves it)
from scipy.spatial import cKDTree as _KD
_P = np.vstack([r['xz'] for r in ROADS]); _I = np.concatenate([np.full(len(r['xz']), k) for k, r in enumerate(ROADS)]); _T = _KD(_P); ENDS = []
for k, r in enumerate(ROADS):
    if r['cls'] in ('interstate', 'ramp') or len(r['xz']) < 3: continue
    for e, b in ((0, 1), (-1, -2)):
        p = r['xz'][e]
        if any(_I[j] != k for j in _T.query_ball_point(p, 9.)) or r['bridge'][e]: continue
        d = p-r['xz'][b]; d = d/np.linalg.norm(d); R_ = r['width']/2+5.5; c = p-d*2.; y = float(r['y'][e])
        if hs(np.array([c+R_*np.array([math.cos(a), math.sin(a)]) for a in np.arange(8)*math.pi/4])).min() < 1.0 or _T.query(c+d*R_)[0] < 4.: continue
        n = np.array([-d[1], d[0]]); pad(np.array([c-d*R_-n*R_, c-d*R_+n*R_, c+d*R_+n*R_, c+d*R_-n*R_]), y, 14.); cv2.circle(occ, (int(c[0]/Q), int(c[1]/Q)), int((R_+3)/Q), 1, -1); ENDS.append((float(c[0]), float(c[1]), y, float(d[0]), float(d[1]), R_))
json.dump(ENDS, open('ends.json', 'w')); print(len(ENDS), 'places to turn round')
# ------------------------------------------------------------------ frontages
class Front:
    def __init__(s, r):
        s.r = r; s.p = r['xz']; s.s = arclen(s.p); s.y = r['y']; s.br = r['bridge']; s.edge = r['width']/2+r['bwidth']+(2.6 if r['zone'] <= 2 else 1.8)
    def at(s, q, side):
        k = int(np.clip(np.searchsorted(s.s, q), 1, len(s.s)-1)); f = (q-s.s[k-1])/max(s.s[k]-s.s[k-1], 1e-6); a, b = s.p[k-1], s.p[k]; m = a+(b-a)*f; t = (b-a)/max(np.linalg.norm(b-a), 1e-6); n = np.array([-t[1], t[0]])*side; return m+n*s.edge, np.array([n[1], -n[0]]), n, s.y[k-1]+(s.y[k]-s.y[k-1])*f, s.br[max(0, k-1):k+1].any(), abs(s.y[k]-s.y[k-1])/max(s.s[k]-s.s[k-1], 1.)
FR = [Front(r) for r in ROADS if r['cls'] in ('street', 'arterial', 'state') and len(r['xz']) > 2]
DU = np.array([(DOWNTOWN[0]+DOWNTOWN[1])/2, (DOWNTOWN[2]+DOWNTOWN[3])/2])*W
cen = {t: np.array(CITIES[t][:2])*W for t in CITIES}; rad = {t: CITIES[t][3]*W for t in CITIES}
def spots(town, r0, r1, classes=('arterial', 'street'), step=14., zones=(1, 2)):
    o = []
    for f in FR:
        if f.r['town'] != town or f.r['cls'] not in classes or f.r['zone'] not in zones: continue
        for q in np.arange(10., f.s[-1]-10, step):
            m = np.linalg.norm(np.array([np.interp(q, f.s, f.p[:, 0]), np.interp(q, f.s, f.p[:, 1])])-(cen[town] if town != 'Ashburn' else cen[town]))/rad[town]
            if r0 <= m <= r1: o.append((f, q, m))
    return [o[i] for i in rng.permutation(len(o))]
MISS = []
CIVLOG = []
def civic(town, kind, make, w, d, r0=0., r1=1., n=1, zones=(1, 2), classes=('arterial', 'street'), gap=0.):
    got = []
    for f, q, m in spots(town, r0, r1, classes, zones=zones):
        if len(got) >= n: break
        side = 1 if rng.random() < .5 else -1; O, ex, ez, yr, br, sl = f.at(q, side)
        if br or sl > .035 or any(np.linalg.norm(O-g) < gap for g in got): continue
        P = poly(O, ex, ez, -w/2, w/2, 0, d)
        if not free(P): continue
        b, ext = make(); 
        if place(b, (w, d), O, ex, ez, yr, kind, level=True): got.append(O); CIVLOG.append((town, kind, float(O[0]), float(O[1]), float(ez[0]), float(ez[1]), float(yr)))
    if len(got) < n: MISS.append('%s %d/%d %s' % (town, len(got), n, kind))
    return got
A_ = arch
# the capitol keeps its park in the middle of Westfield
cx = cen['Westfield']; ycap = float(np.max(hs(cx+np.array([[a, b] for a in (-60, 0, 60) for b in (-30, 0, 30)])))); pad(np.array([cx+[-85, -60], cx+[85, -60], cx+[85, 60], cx+[-85, 60]]), ycap, 40)
b = arch_old.capitol(rng); emit(b, cx, np.array([1., 0]), np.array([0., 1.]), ycap+.2, 'capitol'); cv2.circle(occ, (int(cx[0]/Q), int(cx[1]/Q)), int(142/Q), 1, -1); [WARM.append((cx+np.array([x, z]), ycap+.3, np.array([1., 0]), 'lot')) for x, z in b.lamps]
# the parks before it, two on either side of the avenue to the north and to the south
_np = 0
for sx in (-1, 1):
    for sz in (-1, 1):
        best = None
        for x0 in (11., 14., 18., 22., 26., 30.):
            for x1 in np.arange(306., 88., -6.):
                for z0 in (160., 165., 171., 178.):
                    for z1 in np.arange(296., z0+58, -6.):
                        if best and (x1-x0)*(z1-z0) <= best[0]: break
                        P_ = np.array([cx+[sx*x0, sz*z0], cx+[sx*x1, sz*z0], cx+[sx*x1, sz*z1], cx+[sx*x0, sz*z1]])
                        if free(P_ if sx*sz > 0 else P_[[1, 0, 3, 2]]): best = ((x1-x0)*(z1-z0), x0, x1, z0, z1); break
        if not best: print('  no room for a park at the capitol', sx, sz); continue
        _, x0, x1, z0, z1 = best; n_ = max(1, int(round((z1-z0)/62))); m_ = max(1, int(round((x1-x0)/64)))
        for q_, w_ in ((a_, b_) for a_ in range(n_) for b_ in range(m_)):
            xa, xb = x0+(x1-x0)*w_/m_, x0+(x1-x0)*(w_+1)/m_-.4; za, zb = z0+(z1-z0)*q_/n_, z0+(z1-z0)*(q_+1)/n_-.4; O_ = cx+np.array([sx*(xa+xb)/2, sz*za]); ez_ = np.array([0., float(sz)]); ex_ = np.array([float(sz), 0.]); yr_ = float(hs(cx+np.array([sx*(xa+xb)/2, sz*(za+zb)/2]))[0]); b, ext = arch_old.mallpark(rng, xb-xa, zb-za, _np); ok_ = place(b, (xb-xa, zb-za), O_, ex_, ez_, yr_+.05, 'park', level=True, most=9.); _np += 1; print('  park at the capitol %.0f x %.0f: %s' % (xb-xa, zb-za, ok_))

for n_, t_, w_, d_, dome_ in (('court', 'SUPREME COURT', 64, 50, False), ('museum', 'STATE MUSEUM', 70, 54, True), ('statelib', 'STATE LIBRARY', 58, 48, False), ('treasury', 'STATE TREASURY', 54, 46, False), ('opera', 'GRAND OPERA', 56, 52, True)):
    c_ = S.add('old '+n_, t_, (206, 198, 180), (52, 46, 38)); civic('Westfield', 'state house', lambda: arch_old.statehouse(rng, w_, d_, c_, dome_), w_, d_, .06, .34, 1, gap=60.)
for t in CITIES:
    k = CITIES[t][2]; metro, cap = k == 'metro', k == 'capital'; big = 5 if metro else 2 if cap else 1; r = .62 if not metro else .95
    if metro or cap: civic(t, 'hospital', lambda: A_.hospital(rng, 96, 58, CIV['hospital']), 96, 58, .05, r, 3 if metro else 1, gap=1500)
    else: civic(t, 'clinic', lambda: A_.civic(rng, 40, 28, CIV['clinic'], 'clinic'), 40, 28, 0, .9)
    civic(t, 'police', lambda: A_.civic(rng, 40, 28, CIV['police'], 'police'), 40, 28, 0, r, big, gap=1200); civic(t, 'post office', lambda: A_.civic(rng, 40, 28, CIV['post'], 'post'), 40, 28, 0, r, big, gap=1000); civic(t, 'fire station', lambda: A_.civic(rng, 32, 28, CIV['fire'], 'fire'), 32, 28, 0, .9, big, gap=1400)
    civic(t, 'town hall', lambda: A_.civic(rng, 34, 28, CIV['hall'], 'hall'), 34, 28, 0, .45); civic(t, 'library', lambda: A_.civic(rng, 32, 28, CIV['library'], 'library'), 32, 28, 0, .7, 2 if metro else 1, gap=900); civic(t, 'bank', lambda: A_.civic(rng, 28, 28, CIV['bank'], 'bank'), 28, 28, 0, .6, 4 if metro else 1, gap=500)
    civic(t, 'school', lambda: A_.school(rng, 82, 62, CIV['school']), 82, 62, .2, 1.05, 7 if metro else 3 if cap else 1, zones=(1, 2, 3), gap=1100); civic(t, 'church', lambda: A_.church(rng, 28, 36), 28, 36, .1, 1.1, 9 if metro else 4 if cap else 1+(rng.random() < .5), zones=(1, 2, 3), classes=('street', 'arterial'), gap=600)
    civic(t, 'park', lambda: A_.park(rng, 78, 60), 78, 60, .1, .95, 14 if metro else 4 if cap else 1, gap=600); civic(t, 'market', lambda: A_.market(rng, 70, 66, CIV['market']), 70, 66, .35, 1.7, 7 if metro else 3 if cap else 1, zones=(2, 3), classes=('arterial',), gap=1300)
    civic(t, 'diner', lambda: A_.diner(rng, 30, 22, CIV['diner']), 30, 22, .1, 1.7, 6 if metro else 2 if cap else 1, zones=(1, 2, 3), classes=('arterial',), gap=800); civic(t, 'motel', lambda: A_.motel(rng, 58, 32, CIV['motel']), 58, 32, .5, 1.9, 5 if metro else 2 if cap else 1, zones=(2, 3), classes=('arterial',), gap=900)
    if k == 'town': civic(t, 'water tower', lambda: A_.watertower(rng, WT[t]), 16, 22, .3, 1.7, zones=(2, 3))
# places the player can buy: the shells stand here, scripts/rigit_homes.as does the rest. Frame of tools/build_homes.py: +x to the road
sys.path.insert(0, RIGIT+'/rigit/tools'); import build_homes; os.makedirs('/tmp/homes5', exist_ok=True); KINDS = build_homes.build('/tmp/homes5'); LOTS = []; hr = np.random.default_rng(77); GCEN = np.array([SITES[0]['x'], SITES[0]['z']])
for _k, _r in enumerate(ROADS): _r['k'] = _k
FR_edge = lambda k: ROADS[k]['bwidth']+(2.6 if ROADS[k]['zone'] <= 2 else 1.8)          # from the front of the lots to the asphalt
def clear_of_crossings(f, q, side, drives):               # no crossing, stop line or sign in the driveway
    jn = f.r['jn'] if f.r['jn'] is not None else []; c = [f.s[i] for i in range(len(f.s)) if i in (0, len(f.s)-1) or (i < len(jn) and jn[i])]
    return all(min(q+side*a, q+side*b) > x+25 or max(q+side*a, q+side*b) < x-25 for a, b in drives for x in c)
def lot(town, kind, r0, r1, classes, zones, near=None, step=17.):
    h = KINDS[kind]; D, half = h['size']; depth = D-h['box'][0]+3; best = None
    for f in FR:
        if f.r['town'] != town or f.r['cls'] not in classes or f.r['zone'] not in zones: continue
        for q in np.arange(12.+half, f.s[-1]-12-half, step):
            m = np.linalg.norm(np.array([np.interp(q, f.s, f.p[:, 0]), np.interp(q, f.s, f.p[:, 1])])-cen[town])/rad[town]
            if not r0 <= m <= r1: continue
            for side in (1, -1):
                O, ex, ez, yr, br, sl = f.at(q, side)
                if br or sl > .03 or any(np.linalg.norm(O-np.array([l['x'], l['z']])) < 210 for l in LOTS): continue
                P = poly(O, ex, ez, -half, half, 0, depth)
                if not free(P): continue
                g = hs(np.vstack([P, P.mean(0)[None]]))
                if g.min() < 1.5 or np.ptp(g) > 4 or abs(g.mean()-yr) > 2.5: continue
                cost = np.ptp(g)+abs(g.mean()-yr)+sl*40+hr.random()*3+(np.linalg.norm(O-near)/120 if near is not None else 0)
                if (best is None or cost < best[0]) and clear_of_crossings(f, q, side, h.get('drives', [])): best = (cost, P, O, ex, ez, yr, f.r['k'], q, side)
    if best is None: MISS.append(f'{town} {kind}'); return
    _, P, O, ex, ez, yr, road, at_, side = best; y0 = yr-.02; pad(P, y0); take(P); o = O+ez*(D+build_homes.OUT-(FR_edge(road)+.05)); e = -ez; yaw = math.degrees(math.atan2(-e[1], e[0])); ew = np.array([-e[1], e[0]]); b = h['box']; q = np.array([o+e*u+ew*v for u in b[:2] for v in b[2:]]); ALLB.append((q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max(), y0, y0+5))
    LOTS.append(dict(kind=kind, town=town, x=float(o[0]), z=float(o[1]), y=float(y0), yaw=yaw, half=half, D=D, depth=depth, road=road, side=side, drives=[sorted((float(at_+side*a), float(at_+side*b_))) for a, b_ in h.get('drives', [])], paved=[[list(map(float, o+e*u+ew*v)) for u, v in ((0, a), (D+2, a), (D+2, b_), (0, b_))] for a, b_ in h.get('drives', [])], f=round({'Ashburn': 1.7, 'Westfield': 1.35, 'Redfield': .9}.get(town, 1.)*(.94+.12*hr.random()), 3)))
S_, A2 = ('street',), ('street', 'arterial')
lot('Redfield', 'cottage', 0, 2.5, S_, (1, 2, 3), GCEN); lot('Redfield', 'garage', 0, 2.5, A2, (1, 2, 3), GCEN); lot('Redfield', 'house', 0, 2.5, S_, (2, 3), GCEN); lot('Redfield', 'warehouse', 0, 3, A2, (2, 3), GCEN)
for t in CITIES:
    k = CITIES[t][2]; n = 3 if k == 'metro' else 2 if k == 'capital' else 1
    if t == 'Redfield': continue
    for i in range(n): lot(t, 'cottage', .2, 1.8, S_, (2, 3)); lot(t, 'garage', .1, 1.6, A2, (1, 2, 3))
    if n > 1 or t in ('Fairhaven', 'Seabright', 'Northshore', 'Elk Ridge', 'Millbrook'): [lot(t, 'house', .3, 2., S_, (2, 3)) for i in range(n)]
    if n > 1 or t in ('Southport', 'Northshore', 'Dunmore'): [lot(t, 'warehouse', .3, 2.2, A2, (2, 3)) for i in range(max(1, n-1))]
for t in CITIES:
    k = CITIES[t][2]; n = 4 if k == 'metro' else 2 if k == 'capital' else 1
    for i in range(n): lot(t, 'supply', .02, 1.2, A2, (1, 2, 3))
    if n > 1 or t in ('Northshore', 'Southport', 'Seabright', 'Fairhaven', 'Millbrook'): [lot(t, 'outfit', .02, 1.1, A2, (1, 2)) for i in range(max(1, n-1))]
    if n > 1 or t in ('Northshore', 'Southport', 'Dunmore', 'Millbrook'): [lot(t, 'flats', .05, 1.3, A2, (1, 2, 3)) for i in range(n)]
lot('Redfield', 'flats', 0, 3, A2, (1, 2, 3), GCEN)
# walk-in places with something to do (tools/build_shops.py): after all the others, so those stay where they were
for t in CITIES:
    k = CITIES[t][2]; n = 3 if k == 'metro' else 2 if k == 'capital' else 1; c = GCEN if t == 'Redfield' else None; q = (0, 3.) if t == 'Redfield' else (.02, 1.6)
    if n > 1 or t in ('Redfield', 'Northshore', 'Southport', 'Dunmore', 'Millbrook'): [lot(t, 'barn', *q, A2, (1, 2, 3), c) for i in range(max(1, n-1))]
    [lot(t, 'diner', *q, A2, (1, 2, 3), c) for i in range(n)]
    if n > 1 or t in ('Redfield', 'Pinecrest', 'Northshore', 'Elk Ridge', 'Fairhaven', 'Millbrook', 'Southport'): [lot(t, 'sheriff', *q, A2, (1, 2, 3), c) for i in range(max(1, n-1))]
json.dump(GREEN, open('greens.json', 'w')); json.dump(LOTS, open('homes.json', 'w'), indent=1); print(len(LOTS), 'places for sale, %.0f s' % (time.time()-T0))
print('not found:', '; '.join(MISS)); print('civic done, %.0f s' % (time.time()-T0), count)
# ------------------------------------------------------------------ all the rest, street by street
IND = [(np.array([.795, .640])*W, 1500), (np.array([.765, .478])*W, 900), (np.array([.872, .598])*W, 700), (np.array([.262, .742])*W, 900), (np.array([.735, .722])*W, 380), (np.array([.86, .47])*W, 0)]
def industrial(p): return any(np.linalg.norm(p-c) < r for c, r in IND if r)
PKS = [S.add('park deck', 'PARKING', (28, 78, 150), W_, sub='RESIDENTS.  CLEARANCE 9 FT'), S.add('park up', 'LEVELS 2 AND UP', (240, 190, 40), (28, 28, 32)), S.add('park lot', 'RESIDENT PARKING', (28, 78, 150), W_, sub='NUMBERED SPACES. WE DO COUNT.')]
def row(u, z, t):
    """Now and then a row of townhomes where flats or houses would be."""
    return rng.random() < ({1: .10, 2: .13, 3: .05} if t in ('Ashburn', 'Westfield') else {1: 0., 2: .05, 3: .02}).get(z, 0)
def tries(k, w, d, z, t):
    """What to put down, best first: apartments want their parking, a garage in the big city, else a lot, else none."""
    L = [(k, w, d)]
    if k in ('flats', 'house') and z <= 3 and row(k, z, t): n = int(rng.integers(3, 6)); L = [('town', n*arch.TOWN_W+.4, 22.8), ('town', 3*arch.TOWN_W+.4, 22.8)]+L
    if k == 'apart':
        big = rng.random() < {'Ashburn': .30, 'Westfield': .2}.get(t, 0.); L = [('apartL', rng.uniform(22, 27)+arch.LOT_W, 24), ('apartL', 20+arch.LOT_W, 24)]+L
        if big: L = [('apartG', rng.uniform(26, 33)+arch.DECK_W+1, arch.DECK_D+2.4), ('apartG', 24+arch.DECK_W+1, arch.DECK_D+2.4)]+L
    if k not in ('house', 'flats', 'farm', 'cabin'): L.append(('shops', 13., 18.) if z <= 2 else ('house', 13., 25))
    elif k == 'house' and w > 15: L.append(('house', 13.2, 22.))
    return L
def choose(f, p):
    """Kind of building, its frontage and depth, for a spot on a frontage."""
    r = f.r; t, z, a = r['town'], r['zone'], r['cls'] == 'arterial'; u = rng.random()
    if z == 5: return None
    if z == 4: return ('farm', 62, 66) if u < .55 else ('cabin', 22, 26)
    if t == 'Ashburn':
        dd = np.linalg.norm(p-DU)/(.03*W)
        if hood(*(p/W))[1] > .6 and rng.random() < .10: return ('empty', rng.uniform(14, 26), 20)             # an empty lot
        if z <= 2 and industrial(p): return ('warehouse', rng.uniform(38, 58), rng.uniform(38, 46)) if u < .62 else ('factory', 66, 56) if u < .84 else ('tanks', 60, 48)
        if z == 1:
            if dd < .62: return ('tower', rng.uniform(28, 40), rng.uniform(30, 36))
            if dd < 1.15: return ('tower', rng.uniform(26, 34), 32) if u < .4 else ('mid', rng.uniform(18, 28), rng.uniform(22, 30))
            if dd < 2.1: return ('mid', rng.uniform(16, 26), rng.uniform(20, 28)) if u < .5 else ('shops', rng.uniform(13, 21), 18) if a or u < .72 else ('apart', rng.uniform(24, 34), 24)
            return ('shops', rng.uniform(13, 21), 18) if a and u < .75 else ('apart', rng.uniform(24, 36), 24) if u < .22 else ('flats', rng.uniform(10.5, 12.5), 24)
        if z == 2: return (('strip', 46, 42) if u < .16 else ('shops', rng.uniform(13, 21), 18) if u < .62 else ('apart', 30, 24)) if a else ('flats', rng.uniform(10.5, 12.5), 24) if u < .62 else ('house', rng.uniform(13, 16.5), 24)
        return (('strip', 52, 42) if u < .3 else ('house', rng.uniform(15, 20), 26) if u < .8 else ('warehouse', 44, 42)) if a else ('house', rng.uniform(15, 21), 26)
    if t == 'Westfield':
        m = np.linalg.norm(p-cen[t])/rad[t]
        if m < .27 or (m < .42 and z <= 2 and u < .45): return ('beaux', rng.uniform(18, 33), rng.uniform(20, 25))             # the old quarter round the capitol
        if industrial(p) and z >= 2: return ('warehouse', rng.uniform(38, 56), 42) if u < .7 else ('factory', 66, 56)
        if z == 1: return ('mid', rng.uniform(18, 28), rng.uniform(22, 28)) if u < .55 else ('shops', rng.uniform(13, 21), 18)
        if z == 2: return (('shops', rng.uniform(13, 21), 18) if u < .5 else ('strip', 46, 42) if u < .66 else ('apart', 30, 24)) if a else ('flats', 12, 24) if u < .25 else ('apart', 30, 24) if u < .34 else ('house', rng.uniform(13.5, 18), 25)
        return (('strip', 52, 42) if u < .28 else ('house', 18, 26)) if a else ('house', rng.uniform(15, 21), 26)
    if t in ('Timber Gap', 'Bear Hollow', 'Fern Hollow', 'Stony Pass'): return ('shops', rng.uniform(12, 17), 17) if z == 1 and (a or u < .35) else ('cabin', rng.uniform(18, 24), 24) if u < .8 else ('house', rng.uniform(15, 20), 25)      # up in the mountains they build with logs
    if z == 1: return ('shops', rng.uniform(12, 19), 17) if a or u < .55 else ('house', rng.uniform(13, 17), 24) if u < .86 else ('apart', 26, 24)
    if z == 2: return (('strip', 40, 42) if u < .12 else ('shops', rng.uniform(12, 18), 17) if u < .3 else ('warehouse', 40, 40) if u < .36 else ('house', rng.uniform(14, 19), 25)) if a else ('house', rng.uniform(14, 20), 25)
    return ('house', rng.uniform(16, 24), 27) if u < .93 or not a else ('warehouse', 42, 40)
def build(k, w, d, p):
    HOOD[0] = hood(*(p/W))[1] if .69 < p[0]/W < .93 and .38 < p[1]/W < .67 else 0.
    if k == 'tower':
        dd = np.linalg.norm(p-DU)/(.03*W); return arch.tower(rng, w, d, float(np.clip(rng.lognormal(math.log(150), .42)*(1.15-.62*dd), 45, 285)), so)
    if k == 'mid': return arch.midrise(rng, w, d, sg)
    if k == 'beaux': return arch_old.beaux(rng, w, d, sg)
    if k == 'shops': return arch.shops(rng, w, d, sg)
    if k == 'flats': return arch.flats(rng, w, d)
    if k == 'apart': return arch.apartments(rng, w, d)
    if k == 'apartL': return arch.apart_lot(rng, w, d, PKS[2])
    if k == 'apartG': return arch.apart_deck(rng, w, d, PKS)
    if k == 'town': return arch.townhomes(rng, int(w/arch.TOWN_W))
    if k == 'house': return arch.house(rng, w, d)
    if k == 'strip': return arch.strip(rng, w, d, sg)
    if k == 'warehouse': return arch.warehouse(rng, w, d, si)
    if k == 'factory': return arch.factory(rng, w, d, si)
    if k == 'tanks': return arch.tanks(rng, w, d)
    if k == 'farm': return arch.farmstead(rng, w, d)
    if k == 'cabin': return arch.cabin(rng, w, d)
LEVEL = {'strip', 'warehouse', 'factory', 'tanks', 'tower', 'apartL', 'apartG', 'town'}; TIGHT = {'shops', 'mid', 'flats', 'tower', 'beaux'}
order = sorted(range(len(FR)), key=lambda i: ({'arterial': 0, 'state': 2, 'street': 1}[FR[i].r['cls']], FR[i].r['zone'], i))
GUARD[0] = True; RID = {id(r): i for i, r in enumerate(ROADS)}
for i in order:
    f = FR[i]; r = f.r; z = r['zone']
    if z == 5: continue
    for side in (1, -1):
        q = 6.; miss = 0
        while q < f.s[-1]-6:
            p = np.array([np.interp(q, f.s, f.p[:, 0]), np.interp(q, f.s, f.p[:, 1])])
            if z == 4:
                q += rng.uniform(120, 420)
                if q > f.s[-1]-40: break
                p = np.array([np.interp(q, f.s, f.p[:, 0]), np.interp(q, f.s, f.p[:, 1])])
            c = choose(f, p)
            if c is None: break
            if c[0] == 'empty': q += c[1]; continue
            k, w, d = c; g = .15 if k in ('shops', 'flats', 'mid', 'beaux') else 2.5 if k in ('tower', 'apart') else 1.; ok = False
            if k in ('flats', 'house') and rng.random() < {1: .02, 2: .05, 3: .14}.get(z, 0): q += w; continue        # an empty lot now and then
            for kk, ww, dd in tries(k, w, d, z, r['town']):
                O, ex, ez, yr, br, sl = f.at(q+ww/2, side)
                if q+ww > f.s[-1]-4 or br or sl > (.045 if kk in LEVEL else .13): continue
                if not free(poly(O, ex, ez, -ww/2, ww/2, 0, dd)): continue
                b, ext = build(kk, ww, dd, O); AT[0] = (RID[id(r)], side, q+ww/2)
                if place(b, (ww, max(dd, ext[1]) if kk in LEVEL else ext[1]), O, ex, ez, yr, 'apart' if kk in ('apartL', 'apartG') else kk, level=kk in LEVEL, tol=1.3 if kk in TIGHT else 2.0): q += ww+g; ok = True; break
            if not ok: q += 5.
AT[0] = None
# the wall between the two halves of the ocean highway: open where a road joins
nw_ = 0
for r in ROADS:
    if not r['median']: continue
    s_ = arclen(r['xz']); cut = s_[np.asarray(r['jn'], bool) | (np.arange(len(s_)) == 0) | (np.arange(len(s_)) == len(s_)-1)]; q = 0.
    f_ = lambda q: (np.array([np.interp(q, s_, r['xz'][:, 0]), np.interp(q, s_, r['xz'][:, 1])]), float(np.interp(q, s_, r['y']))+.05)
    while q < s_[-1]-8:
        e = q+8.
        if min(abs(cut-q).min(), abs(cut-e).min(), abs(cut-(q+e)/2).min()) < 15.5: q += 2.; continue
        (a, ya), (c, yc) = f_(q), f_(e); L_ = float(np.linalg.norm(c-a)); ex = (c-a)/L_; ez = np.array([-ex[1], ex[0]]); b = arch.B(); g = lambda x: (yc-ya)*x/L_; X0, X1 = -.03, L_+.03
        for z0, z1, h0, h1 in ((-.32, -.20, -.4, .28), (-.20, -.11, .28, .86)):
            for sg_ in (1, -1): P = ((X1, g(X1)+h0, sg_*z0), (X0, g(X0)+h0, sg_*z0), (X0, g(X0)+h1, sg_*z1), (X1, g(X1)+h1, sg_*z1)); b.quad('stoneb', P if sg_ > 0 else (P[1], P[0], P[3], P[2]), ((L_/4, 0), (0, 0), (0, -(h1-h0)/4), (L_/4, -(h1-h0)/4)))
        b.quad('trims', ((X1, g(X1)+.86, -.11), (X0, g(X0)+.86, -.11), (X0, g(X0)+.86, .11), (X1, g(X1)+.86, .11)), ((2, 0), (0, 0), (0, .1), (2, .1)))
        for x_, k_ in ((X0, 'l'), (X1, 'r')): b.quad('stoneb', ((x_, g(x_)-.4, -.32), (x_, g(x_)-.4, .32), (x_, g(x_)+.86, .11), (x_, g(x_)+.86, -.11)) if k_ == 'l' else ((x_, g(x_)-.4, .32), (x_, g(x_)-.4, -.32), (x_, g(x_)+.86, -.11), (x_, g(x_)+.86, .11)), ((0, 0), (.2, 0), (.2, -.3), (0, -.3)))
        b.solid(X0, X1, min(0, g(L_))-.4, max(0, g(L_))+.84, -.28, .28); b.h = 0.; emit(b, a, ex, ez, ya, 'barrier'); nw_ += 1; q = e
print(nw_, 'pieces of the wall in the middle of the ocean highway'); print('buildings done, %.0f s' % (time.time()-T0), count)
# along the state roads: a farm or a cabin here and there, boards near towns
for f in FR:
    if f.r['cls'] != 'state': continue
    q = 90.
    while q < f.s[-1]-90:
        side = 1 if rng.random() < .5 else -1; O, ex, ez, yr, br, sl = f.at(q, side)
        if not br and sl < .07: high = yr > 430; k = ('cabin', 24, 28) if high or rng.random() < .3 else ('farm', 62, 66); b, ext = build(*k, O); place(b, (k[1], k[2]), O+ez*(6 if k[0] == 'cabin' else 3), ex, ez, yr, k[0], tol=2.2)
        q += rng.uniform(260, 760)
pickle.dump(DRV, open('drives.pkl', 'wb')); pickle.dump(PARK, open('parking.pkl', 'wb')); print(sum(len(q[1]) for q in PARK), 'numbered spaces at', len(PARK), 'buildings'); np.save('height_roads.npy', H.astype(np.float32)); json.dump(CIVLOG, open('civic.json', 'w')); pickle.dump((ROOMS, {k: tuple(v) for k, v in S.cells.items()}, {k: getattr(arch, k) for k in ('WIN', 'WINW', 'WINB', 'WINSH', 'DOOR', 'DOORG', 'GAR', 'DOCK', 'GLASSD', 'BARN', 'SHOP', 'VENT')}), open('rooms_src.pkl', 'wb'))      # -> tools/interiors
PAVED += [[c_ for a in q for c_ in a] for l in LOTS for q in l['paved']]; 
for b_ in json.load(open('tunnels.json')) if os.path.exists('tunnels.json') else []:                 # the hill is cut away in the mouths of the tunnels: nothing grows there
    p_ = np.array(b_['xz'], float); w_ = b_['width']/2+4.4
    for e_, g_ in ((p_[0], p_[2]), (p_[-1], p_[-3])): d_ = (g_-e_)/np.linalg.norm(g_-e_); n_ = np.array([-d_[1], d_[0]]); PAVED.append([float(v) for q in (e_-d_*2+n_*w_, e_+d_*42+n_*w_, e_+d_*42-n_*w_, e_-d_*2-n_*w_) for v in q])
pv = np.array(PAVED, np.float32); [open(f_, 'wb').write(b'RITP'+np.uint32(len(pv)).tobytes()+pv.tobytes()) for f_ in (OUT+'rigit_paved.bin', 'paved_city.bin')]; print(len(pv), 'paved patches')
pickle.dump(GARD, open('gardens.pkl', 'wb')); print(len(GARD), 'garden trees'); pickle.dump((tiles, WARM, BEAC, ALLB, count, {**S.cells, **RS.cells}), open('city5.pkl', 'wb')); S.save(); RS.save(); print(RS.n, 'road signs;', S.n, 'of 128 places on the sign sheet used'); sheets5.materials()
print('done, %.0f s' % (time.time()-T0), sum(count.values()), 'buildings,', sum(len(q[0]) for t in tiles.values() for q in t['q']), 'quads,', sum(len(q[0]) for t in tiles.values() for q in t['d']), 'detail quads,', sum(len(t['c']) for t in tiles.values()), 'boxes,', S.n, 'signs')
