"""Street furniture (lamps, crossings, sidewalks, signs, signals) and the export of everything city5.py placed."""
import pickle, json, time, sys, glob, os, struct
from common import *
from scipy.spatial import cKDTree as KD
import arch, sheets5, ogremesh, layout, guide
unit = lambda v: v/(np.linalg.norm(v)+1e-9)
from arch import C
T0 = time.time(); OUT = 'out/'; OFF = 50.; px = W/(N-1); rng = np.random.default_rng(5); TILE = 1024.
tiles, WARM, BEAC, ALLB, count, SG = pickle.load(open('city5.pkl', 'rb')); ROADS = pickle.load(open('roads5.pkl', 'rb')); H = np.load('height_roads.npy').astype(np.float64); SITES = json.load(open('sites.json')); ST = json.load(open('stations.json')); EXITS = json.load(open('exits.json'))
MATS = list(sheets5.MAT); MIDX = {m: i for i, m in enumerate(MATS)}; arclen = lambda p: np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
def hs(p): q = np.clip(np.atleast_2d(p)/px, 0, N-1.001); i = q[:, 0].astype(int); j = q[:, 1].astype(int); a = q[:, 0]-i; b = q[:, 1]-j; return H[j, i]*(1-a)*(1-b)+H[j, i+1]*a*(1-b)+H[j+1, i]*(1-a)*b+H[j+1, i+1]*a*b
raw = {}                                             # tile -> list of (material, 4 world points, uv)
def add(m, P, uv, big=False): c = P[0]; raw.setdefault((int(c[0]//TILE), int(c[2]//TILE), big), []).append((MIDX[m], P, uv))
def kit(b, O, ex, ez, y0):                           # a small thing from the building kit
    for m, P, uv in b.q+b.d: add(m, [(O[0]+p[0]*ex[0]+p[2]*ez[0], y0+p[1], O[1]+p[0]*ex[1]+p[2]*ez[1]) for p in P], uv)
LIFT = {'street': .0, 'arterial': .030, 'state': .045}
for cx_, cz_, y_, dx_, dz_, R_ in json.load(open('ends.json')):          # where a road ends: a round of asphalt, three posts with a reflector
    ring = [(cx_+R_*math.cos(a), y_+.012, cz_+R_*math.sin(a)) for a in np.arange(25)*math.pi/12]; c_ = (cx_, y_+.012, cz_)
    for i in range(0, 24, 2): q = [c_, ring[i], ring[i+1], ring[i+2]]; q = q[::-1] if (q[1][2]-q[0][2])*(q[2][0]-q[0][0])-(q[1][0]-q[0][0])*(q[2][2]-q[0][2]) < 0 else q; add('asphalt', q, [((p[0]-cx_)/8, (p[2]-cz_)/8) for p in q])
    for a in (-.5, 0, .5):
        px_, pz_ = cx_+(R_+.5)*(dx_*math.cos(a)-dz_*math.sin(a)), cz_+(R_+.5)*(dz_*math.cos(a)+dx_*math.sin(a))
        for m_, h0, h1, w_ in (('trims', -.3, .95, .06), ('trimr', .95, 1.2, .07)):
            C4 = [(px_-w_, pz_-w_), (px_+w_, pz_-w_), (px_+w_, pz_+w_), (px_-w_, pz_+w_)]
            for i in range(4): a0, a1 = C4[i], C4[(i+1) % 4]; add(m_, [(a1[0], y_+h0, a1[1]), (a0[0], y_+h0, a0[1]), (a0[0], y_+h1, a0[1]), (a1[0], y_+h1, a1[1])], [(0, 0), (.1, 0), (.1, .4), (0, .4)])
            add(m_, [(q_[0], y_+h1, q_[1]) for q_ in C4[::-1]], [(0, 0), (.1, 0), (.1, .1), (0, .1)])
# ------------------------------------------------------------------ night: pools of light, drawn over the ground
POOL = []
def pool(P, y_of, r, ex):
    n = 4; ez = np.array([-ex[1], ex[0]]); g = np.linspace(-1, 1, n+1); V = np.array([P+ex*a*r+ez*b*r for b in g for a in g]); Y = y_of(V)+.24; POOL.append((V, Y, np.array([(a*.5+.5, b*.5+.5) for b in g for a in g])))
RP = np.vstack([r['xz'] for r in ROADS]); RY = np.concatenate([r['y'] for r in ROADS]); RT = KD(RP); RHW = np.concatenate([np.full(len(r['xz']), r['width']/2+1.5) for r in ROADS]); RB = np.concatenate([r['bank'] for r in ROADS])
def side_(p): t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]+1e-9; return np.c_[-t[:, 1], t[:, 0]]
RN = np.vstack([side_(r['xz']) for r in ROADS]); PLATES = pickle.load(open('plates.pkl', 'rb')); PT = KD(np.array([q[0] for q in PLATES]))      # the tilted plane of every junction, planes.py
SEGS = None
def surface(V):
    """The height a wheel would stand on: land, or the road where there is one."""
    y = hs(V); d, k = RT.query(V, 3)
    for c in range(3): m = d[:, c] < np.maximum(RHW[k[:, c]], 11); y = np.where(m, np.maximum(y, RY[k[:, c]]+RB[k[:, c]]*((V-RP[k[:, c]])*RN[k[:, c]]).sum(1)-.02), y)
    return y
LAMP = arch.B(); LAMP.prism('metal', 0, 0, -.5, 7.2, .10, .06, 4); LAMP.box('metal', -.05, .05, 7.0, 7.1, -2.1, 0); LAMP.box('metal', -.16, .16, 6.92, 7.08, -2.6, -1.9); L_ = C(4, 4); LAMP.quad('parts', ((-.14, 6.9, -2.55), (.14, 6.9, -2.55), (.14, 6.9, -1.95), (-.14, 6.9, -1.95)), ((L_[0], L_[1]), (L_[2], L_[1]), (L_[2], L_[3]), (L_[0], L_[3])))
LOTL = arch.B(); LOTL.prism('metal', 0, 0, -.5, 6.2, .10, .07, 4); LOTL.box('metal', -.9, .9, 6.1, 6.24, -.16, .16); [LOTL.quad('parts', ((s_*.6-.26, 6.08, -.14), (s_*.6+.26, 6.08, -.14), (s_*.6+.26, 6.08, .14), (s_*.6-.26, 6.08, .14)), ((L_[0], L_[1]), (L_[2], L_[1]), (L_[2], L_[3]), (L_[0], L_[3]))) for s_ in (-1, 1)]
DARK = arch.B(); DARK.prism('metalr', 0, 0, -.5, 7.2, .10, .06, 4); DARK.box('metalr', -.05, .05, 7.0, 7.1, -2.1, 0); DARK.box('metalr', -.16, .16, 6.92, 7.08, -2.6, -1.9)
LR = np.random.default_rng(404); nd = nj = 0; JUNK = [arch.B() for _ in range(4)]
for x_, z_, r_, h_ in ((0, 0, .34, .5), (.55, .15, .30, .42), (.2, .5, .28, .36)): JUNK[0].prism('roofd', x_, z_, -.05, h_*.6, r_*.8, r_, 6); JUNK[0].prism('roofd', x_, z_, h_*.6, h_, r_, .07, 6)          # bags
JUNK[1].box('deck', -.35, .35, -.05, .42, -.25, .25, detail=True); JUNK[1].box('deck', .42, .85, -.05, .3, -.2, .3, detail=True); JUNK[1].box('deck', -.2, .25, .42, .72, -.2, .15, detail=True)               # boxes
for k_ in range(2): JUNK[2].prism('roofd', 0, k_*.12, -.02+k_*.2, .18+k_*.2, .33, .33, 9, cap=True)                                                                                                         # tires
JUNK[3].box('sideB', -1., 1., -.02, .2, -.5, .5, detail=True); JUNK[3].prism('roofd', 1.3, .2, -.05, .3, .26, .3, 6); JUNK[3].prism('roofd', 1.3, .2, .3, .5, .3, .06, 6)                                    # a mattress
TAKEN = KD(np.array([[(b[0]+b[1])/2, (b[2]+b[3])/2] for b in ALLB])); nl = 0
J = []                                               # every junction: roads and directions
for k, r in enumerate(ROADS):
    if r['jn'] is None: continue
    n = len(r['xz'])
    for i in range(n):
        if r['jn'][i] or i in (0, n-1): J.append((k, i))
JP = np.array([ROADS[k]['xz'][i] for k, i in J]); 
for r in ROADS:
    if r['cls'] not in ('street', 'arterial') or r['zone'] > 3 or (r['cls'] == 'street' and r['zone'] == 3): continue
    metro = r['town'] == 'Ashburn'; gap = 44. if r['cls'] == 'arterial' else 52. if r['zone'] == 1 else 74.; s = arclen(r['xz']); e = r['width']/2+r['bwidth']+.55; side = 1
    for q in np.arange(gap*.4, s[-1]-6, gap):
        k = int(np.clip(np.searchsorted(s, q), 1, len(s)-1)); a, b = r['xz'][k-1], r['xz'][k]; f = (q-s[k-1])/max(s[k]-s[k-1], 1e-6); t = (b-a)/max(np.linalg.norm(b-a), 1e-6); nn = np.array([-t[1], t[0]])*side; p = a+(b-a)*f; y = r['y'][k-1]+(r['y'][k]-r['y'][k-1])*f; side = -side if r['cls'] == 'arterial' or r['zone'] == 1 else side
        O = p+nn*e; y += (r['bank'][k-1]+(r['bank'][k]-r['bank'][k-1])*f)*e*(nn@np.array([-t[1], t[0]]))
        if (RT.query(O, 6)[0] < e-.4).any() or r['bridge'][k]: continue
        bad_ = layout.hood(O[0]/W, O[1]/W)[1] if metro else 0.; dead = LR.random() < bad_*.42*(bad_ > .4)        # nobody fixes the lamps down there
        kit(DARK if dead else LAMP, O, np.array([nn[1], -nn[0]]), nn, y); nl += 1
        if dead: nd += 1
        else: pool(p+nn*(e-2.4), surface, 9.5, t)
        for q_ in range(3 if bad_ > .5 else 0):                    # and nobody picks up the trash
            if LR.random() < bad_*.5: P_ = O+t*LR.uniform(4, gap-4)+nn*LR.uniform(.1, .7); a_ = LR.uniform(0, 6.28); kit(JUNK[LR.integers(len(JUNK))], P_, np.array([math.cos(a_), math.sin(a_)]), np.array([-math.sin(a_), math.cos(a_)]), y+.02); nj += 1
for O, y, ex, kind in WARM: kit(LOTL, O, ex, np.array([-ex[1], ex[0]]), y-.1); pool(O, surface, 10., ex); nl += 1
print(nl, 'lamps,', nd, 'of them dark,', nj, 'heaps of trash, %.0f s' % (time.time()-T0))
# ------------------------------------------------------------------ junctions: bare asphalt in the middle, crossings, stop signs, signals
par = list(range(len(J)))
def f_(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
for a, b in KD(JP).query_pairs(9.6): 
    if J[a][0] != J[b][0] or abs(J[a][1]-J[b][1]) < 2: par[f_(a)] = f_(b)
groups = {}
for i in range(len(J)): groups.setdefault(f_(i), []).append(i)
STOP = arch.B(); STOP.prism('metal', 0, 0, -.4, 2.9, .035, .035, 3); STOP.pic(C(0, 4), 'f', 0, 0, 2.15, .75, .75, e=.04); STOP.quad('metal', ((-.37, 2.15, -.02), (.37, 2.15, -.02), (.37, 2.9, -.02), (-.37, 2.9, -.02)), ((0, 0), (1, 0), (1, 1), (0, 1)))
SIG = arch.B(); SIG.prism('metal', 0, 0, -.5, 6.0, .13, .09, 5); SIG.box('metal', -.06, 6.4, 5.7, 5.84, -.06, .06); [SIG.box('metal', x-.21, x+.21, 4.75, 5.8, -.14, .10) for x in (3.4, 6.1)]
LENS = {}
for m_ in ('siga', 'sigb'): LENS[m_] = arch.B(); [LENS[m_].pic((0., 0., 1., 1.), 'f', -.15, x, 4.75, .42, 1.05, m_, .0) for x in (3.4, 6.1)]; LENS[m_].pic((0., 0., 1., 1.), 'f', -.16, 0, 2.6, .36, .9, m_, .0)
ZEB, PLA = C(1, 4, 2), C(3, 4); nj = 0; nz = 0; ns = 0; nst = 0; LIGHTS = []; STOPS = []      # (road, point, which way the arm leaves, how far the stop line is, phase): the traffic reads them
for g in groups.values():
    ap = []
    for i in g:                                      # the arms of the junction
        k, v = J[i]; r = ROADS[k]; p = r['xz']; n = len(p); s = r.setdefault('s', arclen(p))
        for d in (-1, 1):
            if 0 <= v+d < n:
                q = v+d
                while 0 < q < n-1 and abs(s[q]-s[v]) < 6: q += d
                u = p[q]-p[v]; l = np.linalg.norm(u)
                if l > 2.5: ap.append((k, v, d, u/l, r))
    if len(ap) < 3 or any(a[4]['zone'] > 3 and a[4]['cls'] != 'state' for a in ap): continue
    if all(a[4]['zone'] > 3 for a in ap): continue
    if any(a[4]['bridge'][a[1]] for a in ap): continue
    c = np.mean([JP[i] for i in g], 0); pl = PLATES[PT.query(c)[1]]; flat_ = np.linalg.norm(pl[0]-c) < 9; y_ = max(ROADS[J[i][0]]['y'][J[i][1]] for i in g)+.05; lie = (lambda P: pl[1]+(P-pl[0])@pl[2]+.05) if flat_ else (lambda P: y_)          # the height of its surface anywhere in it
    main = max(ap, key=lambda a: a[4]['width']); u = main[3]; w = np.array([-u[1], u[0]]); hw = main[4]['width']/2; cr = [a for a in ap if abs(a[3]@u) < .82]        # down to 35 degrees: the diagonal avenues
    if not cr: continue
    ho = max((a[4]['width']/2+hw*abs(a[3]@u))/math.sqrt(1-(a[3]@u)**2) if abs(a[3]@u) > .2 else a[4]['width']/2 for a in cr); nj += 1
    sides = [any(a[3]@w > .5 for a in cr), any(a[3]@w < -.5 for a in cr)]; al = [any(a[3]@u > .5 for a in ap), any(a[3]@u < -.5 for a in ap)]
    x1, x0 = ho+.9, -ho-.9; z1, z0 = (hw+(.9 if sides[0] else 0)), -(hw+(.9 if sides[1] else 0)); Q = [c+u*x0+w*z0, c+u*x1+w*z0, c+u*x1+w*z1, c+u*x0+w*z1]; Y = [lie(q)+.075 for q in Q]
    add('parts', [(Q[i][0], Y[i], Q[i][1]) for i in (0, 3, 2, 1)], [(PLA[0], PLA[1]), (PLA[0], PLA[3]), (PLA[2], PLA[3]), (PLA[2], PLA[1])], True)
    big = sum(a[4]['cls'] in ('arterial', 'state') for a in ap); signal = big >= 3 and all(a[4]['zone'] <= 3 or a[4]['cls'] == 'state' for a in ap)       # lights where big roads cross, stop signs everywhere else
    allway = big == 0 and (any(a[4]['zone'] == 1 for a in ap) or int(c[0]//200+c[1]//200) % 3 == 0)
    for k, v, d, dr, r in ap:
        o = 0.
        for a_ in ap:                                # past the edge of every road that crosses this arm
            sn, cs = abs(a_[3][0]*dr[1]-a_[3][1]*dr[0]), abs(a_[3]@dr)
            if sn > .28: o = max(o, (a_[4]['width']/2+r['width']/2*cs)/sn)
        o = min(o, 24.)+1.0; h2 = r['width']/2-.35; sd = np.array([-dr[1], dr[0]]); s = r['s']; s0 = abs(o); 
        if abs(s[-1 if d > 0 else 0]-s[v]) < o+7: continue
        yy = lambda t, e=0.: float(np.interp(s[v]+d*t, s, r['y'])+np.interp(s[v]+d*t, s, r['bank'])*e*d)+.05+.075; a, b = c+dr*o, c+dr*(o+4.6)
        # stripes nearest the junction, the stop line for those who arrive: they keep to the right, that is the left side seen from the middle
        E = [a-sd*h2, a+sd*h2, b+sd*h2, b-sd*h2]; add('parts', [(E[0][0], yy(o, -h2), E[0][1]), (E[1][0], yy(o, h2), E[1][1]), (E[2][0], yy(o+4.6, h2), E[2][1]), (E[3][0], yy(o+4.6, -h2), E[3][1])], [(ZEB[2], ZEB[1]), (ZEB[0], ZEB[1]), (ZEB[0], ZEB[3]), (ZEB[2], ZEB[3])], True); nz += 1
        # seen from an arriving car: right-hand side
        rt = -sd; corner = c+dr*(o+5.2)+rt*(r['width']/2+r['bwidth']+.9)*1.; face = dr
        if signal:
            if r['cls'] == 'street': kit(STOP, corner, sd, -dr, float(surface(corner[None])[0])); continue
            far = c-dr*(o+1.2)+rt*(r['width']/2+r['bwidth']+.6)
            if (RT.query(far, 3)[0] < r['width']/2-.5).any(): far = corner-dr*.4
            yf = float(surface(far[None])[0]); kit(SIG, far, sd, -dr, yf); kit(LENS['siga' if abs(dr@u) > .7 else 'sigb'], far, sd, -dr, yf); ns += 1; LIGHTS.append((k, v, d, float(o), 0 if abs(dr@u) > .7 else 1))
        elif allway or (r['cls'] == 'street' and (big > 0 or abs(dr@u) < .7)): kit(STOP, corner, sd, -dr, float(surface(corner[None])[0])); nst += 1; STOPS.append((k, v, d, float(o)))
pickle.dump((LIGHTS, STOPS), open('signals.pkl', 'wb')); print(nj, 'junctions,', nz, 'crossings,', ns, 'signals,', nst, 'stop signs, %.0f s' % (time.time()-T0))
# ------------------------------------------------------------------ sidewalks in the middle of towns
nw = 0
CUT = KD(JP)
import lots
DRIVES = {}                                          # (road, side) -> where driveways cross the sidewalk
for k, r in enumerate(ROADS): r['k'] = k
for st in ST:
    O, ex, ez = lots.frame(st); r = ROADS[st['road']]; p = r['xz']; s = arclen(p); i = int(np.clip(np.searchsorted(s, st['at']), 1, len(s)-1)); t = (p[i]-p[i-1])/np.linalg.norm(p[i]-p[i-1]); sd = 1 if ez@np.array([-t[1], t[0]]) > 0 else -1; g = 1 if ex@t > 0 else -1
    DRIVES.setdefault((st['road'], sd), []).extend(sorted((st['at']+g*a, st['at']+g*b)) for a, b in lots.STATION['drives'])
for l in json.load(open('homes.json')): DRIVES.setdefault((l['road'], l['side']), []).extend(l['drives'])
nd = 0
for k_, sd, at, O, ex, ez, y0, dv in pickle.load(open('drives.pkl', 'rb')):        # from the road over the shoulder up to the lots and garages of the town (city5.py)
    r = ROADS[k_]; p = r['xz']; s = arclen(p); i = int(np.clip(np.searchsorted(s, at), 1, len(s)-1)); g = 1 if ex@(p[i]-p[i-1]) > 0 else -1; front = -(r['bwidth']+(2.6 if r['zone'] <= 2 else 1.8))-.35
    for x0, x1, z, y, mat in dv:
        a = (O+ex*x0+ez*front, O+ex*x1+ez*front); h = lots.along(r, at, np.array(a))+.05+LIFT[r['cls']]-.012; b = arch.B(); b.quad(mat, ((x1, h[1]-y0, front), (x0, h[0]-y0, front), (x0, y, z), (x1, y, z)), ((x1/8, front/8), (x0/8, front/8), (x0/8, z/8), (x1/8, z/8)), True)
        # solid: down into the ground on both sides, and at the end by the road
        lo = lambda v: v-1.1
        b.quad('found', ((x0, lo(h[0]-y0), front), (x0, lo(y), z), (x0, y, z), (x0, h[0]-y0, front)), ((0, 0), (1, 0), (1, .4), (0, .4))); b.quad('found', ((x1, lo(y), z), (x1, lo(h[1]-y0), front), (x1, h[1]-y0, front), (x1, y, z)), ((0, 0), (1, 0), (1, .4), (0, .4)))
        kit(b, O, ex, ez, y0); nd += 1; DRIVES.setdefault((k_, sd), []).append(sorted((at+g*x0, at+g*x1)))
print(nd, 'driveways')
def gaps(f0, f1, s0, L, cuts):
    o = [(f0, f1)]
    for a, b in cuts: a, b = (a-.2-s0)/L, (b+.2-s0)/L; o = [q for u, v in o for q in (((u, v),) if b <= u or a >= v else ((u, a), (b, v)))]
    return [q for q in o if q[1] > q[0]]
# every road, a point per metre: where a sidewalk would lie on another road there is none
_a, _w, _k, _h = [], [], [], []
for k, r in enumerate(ROADS):
    s = arclen(r['xz'])
    if s[-1] < 1: continue
    q = np.linspace(0, s[-1], int(s[-1])+2); _a.append(np.stack([np.interp(q, s, r['xz'][:, 0]), np.interp(q, s, r['xz'][:, 1])], 1)); _w.append(np.full(len(q), r['width']/2+.35)); _k.append(np.full(len(q), k)); _h.append(np.interp(q, s, r['y']))
RALL, RW_, RK_, RH_ = np.vstack(_a), np.concatenate(_w), np.concatenate(_k), np.concatenate(_h); RALLK = RK_; RALLT = KD(RALL); ncut = 0
def crossed(k, s0, L, a0, a1, b0, b1, y):
    """The stretches [m along road k] where the strip a0-a1, b0-b1 lies on the asphalt of another road."""
    f = (np.arange(max(2, int(L/.7)+1))+.5)/max(2, int(L/.7)+1); Q = np.vstack([a0+(a1-a0)*f[:, None], (a0+b0)/2+((a1+b1)/2-(a0+b0)/2)*f[:, None], b0+(b1-b0)*f[:, None]]); d, i = RALLT.query(Q, 40, distance_upper_bound=9.); ok = np.isfinite(d); i = np.where(ok, i, 0)
    hit = (ok & (d < RW_[i]) & (RK_[i] != k) & (abs(RH_[i]-y) < 2.5)).any(1).reshape(3, -1).any(0); h = .5/len(f)
    return [(s0+(u-h)*L, s0+(u+h)*L) for u in f[hit]]
for r in ROADS:
    if r['cls'] not in ('street', 'arterial') or r['zone'] > 2 or (r['zone'] == 2 and r['cls'] == 'street'): continue
    p = r['xz']; s = arclen(p); 
    if len(p) < 3: continue
    t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]+1e-9; nn = np.stack([-t[:, 1], t[:, 0]], 1); e0 = r['width']/2+r['bwidth']+.15; e1 = e0+2.3
    near = CUT.query(p)[0]
    for sd in (1, -1):
        for i in range(len(p)-1):
            if r['bridge'][i] or r['bridge'][i+1] or s[i+1]-s[i] < 2: continue
            f0, f1 = 0., 1.; L = s[i+1]-s[i]
            if near[i] < 1.5: f0 = min(.9, 8.8/L)
            if near[i+1] < 1.5: f1 = max(.1, 1-8.8/L)
            X_ = crossed(r['k'], s[i], L, p[i]+nn[i]*sd*e0, p[i+1]+nn[i+1]*sd*e0, p[i]+nn[i]*sd*e1, p[i+1]+nn[i+1]*sd*e1, (r['y'][i]+r['y'][i+1])/2); ncut += bool(X_)
            for f0, f1 in gaps(f0, f1, s[i], L, list(DRIVES.get((r['k'], sd), ()))+X_):
                if (f1-f0)*L < 1.: continue
                a0, a1 = p[i]+nn[i]*sd*e0, p[i+1]+nn[i+1]*sd*e0; b0, b1 = p[i]+nn[i]*sd*e1, p[i+1]+nn[i+1]*sd*e1; y0, y1 = r['y'][i]+r['bank'][i]*sd*(e0+1)+.20, r['y'][i+1]+r['bank'][i+1]*sd*(e0+1)+.20; lp = lambda A, B, f: A+(B-A)*f
                A0, A1, B0, B1 = lp(a0, a1, f0), lp(a0, a1, f1), lp(b0, b1, f0), lp(b0, b1, f1); Y0, Y1 = lp(y0, y1, f0), lp(y0, y1, f1); P = [(A0[0], Y0, A0[1]), (A1[0], Y1, A1[1]), (B1[0], Y1, B1[1]), (B0[0], Y0, B0[1])]; K = [(A0[0], Y0-.35, A0[1]), (A1[0], Y1-.35, A1[1]), (A1[0], Y1, A1[1]), (A0[0], Y0, A0[1])]; uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
                # the gutter: level with the asphalt right up to the curb, where the shoulder used to fall away
                w_ = r['width']/2-.06; g0, g1 = p[i]+nn[i]*sd*w_, p[i+1]+nn[i+1]*sd*w_; G0, G1 = lp(g0, g1, f0), lp(g0, g1, f1); q0, q1 = (r['y'][j]+r['bank'][j]*sd*w_+.05+LIFT[r['cls']]+.012 for j in (i, i+1)); Q0, Q1 = lp(q0, q1, f0), lp(q0, q1, f1); GP = [(G0[0], Q0, G0[1]), (G1[0], Q1, G1[1]), (A1[0], Q1, A1[1]), (A0[0], Q0, A0[1])]; add('walk', GP[::-1] if sd > 0 else GP, uv, True)
                add('walk', P[::-1] if sd > 0 else P, uv, True); add('found', K if sd < 0 else [K[1], K[0], K[3], K[2]], uv); nw += 1
print(ncut, 'cut at other roads,', nw, 'pieces of sidewalk, %.0f s' % (time.time()-T0))
# where people walk: along the middle of each sidewalk, over the crossings, round the corners -> out/rigit_walks.bin (read by source/main/gameplay/People.cpp)
#   'RITW' version:u32 walks:u32, then per walk: points:u16 links:u16, points * (x y z: f32, on_the_road: u32), links * (s:f32 walk:u32 s_there:f32)
def walkways():
    WK = []; BYJ = {}; ONE = [min(q) for q in CUT.query_ball_point(JP, 3.)]
    for r in ROADS:
        if r['cls'] not in ('street', 'arterial') or r['zone'] > 2 or (r['zone'] == 2 and r['cls'] == 'street') or len(r['xz']) < 3: continue
        p = r['xz']; s = arclen(p); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]+1e-9; nn = np.stack([-t[:, 1], t[:, 0]], 1); e = r['width']/2+r['bwidth']+1.3; dj, ij = CUT.query(p)
        for sd in (1, -1):
            P = []; MINE = set()
            for i in range(len(p)):
                q = p[i]+nn[i]*sd*e; y = r['y'][i]+r['bank'][i]*sd*e
                if dj[i] < 1.5:                              # a crossing: down from the kerb, over, and up again
                    for f, on in ((-8.9, 0), (-8.3, 1), (8.3, 1), (8.9, 0)):
                        x = s[i]+f
                        if 0 < x < s[-1]: P.append((*(np.array([np.interp(x, s, p[:, 0]), np.interp(x, s, p[:, 1])])+nn[i]*sd*e), np.interp(x, s, r['y'])+(0. if on else .21), on)); MINE.add(ONE[int(ij[i])])
                elif min((abs(s[i]-s[j]) for j in range(max(0, i-3), min(len(p), i+4)) if dj[j] < 1.5), default=99) > 9.2: P.append((*q, y+.21, 0))
            if len(P) > 2: [BYJ.setdefault(q, set()).add(len(WK)) for q in MINE]; WK.append(np.array(P))
    LK = [[] for _ in WK]; nl = 0; SW = [arclen(P[:, :2]) for P in WK]; WT = [KD((P[:-1, :2]+P[1:, :2])/2) for P in WK]
    for J, W in BYJ.items():
        W = sorted(w for w in W if w < len(WK)); c = JP[J]; near_ = {w: np.array(sorted(WT[w].query_ball_point(c, 24)), int) for w in W}
        for ai, a in enumerate(W):
            for b in W[ai+1:]:
                ka, kb = near_[a], near_[b]
                if len(ka) == 0 or len(kb) == 0: continue
                A, B = WK[a], WK[b]; a0 = A[ka][:, None, :2]; b0 = B[kb][None, :, :2]; u = A[ka+1][:, None, :2]-a0; v = B[kb+1][None, :, :2]-b0; w = b0-a0; d = u[..., 0]*v[..., 1]-u[..., 1]*v[..., 0]; d = np.where(abs(d) < 1e-6, np.nan, d)
                f, g = (w[..., 0]*v[..., 1]-w[..., 1]*v[..., 0])/d, (w[..., 0]*u[..., 1]-w[..., 1]*u[..., 0])/d; ok = np.argwhere((f >= 0) & (f <= 1) & (g >= 0) & (g <= 1))
                if len(ok): m, n = ok[0]; i, j = ka[m], kb[n]; sa_ = SW[a][i]+f[m, n]*(SW[a][i+1]-SW[a][i]); sb_ = SW[b][j]+g[m, n]*(SW[b][j+1]-SW[b][j]); LK[a].append((sa_, b, sb_)); LK[b].append((sb_, a, sa_)); nl += 1
    with open('out/rigit_walks.bin', 'wb') as f:
        f.write(b'RITW'+struct.pack('<II', 1, len(WK)))
        for P, l in zip(WK, LK):
            f.write(struct.pack('<HH', len(P), len(l)))
            for x, z, y, on in P: f.write(struct.pack('<fffI', x, y+50., z, int(on)))
            for q in l: f.write(struct.pack('<fIf', *q))
    print(len(WK), 'walks, %.0f km,' % (sum(arclen(P[:, :2])[-1] for P in WK)/1000), nl, 'corners, %.0f s' % (time.time()-T0))
walkways()
# ------------------------------------------------------------------ signs along the way
SPOTS = []
def roadsign(cell, r, q, side, w, h, y=1.9, out=2.2, facing=1, posts=2, clear=7):
    """Facing 1: read by those who drive the way the points run."""
    s = arclen(r['xz']); k = int(np.clip(np.searchsorted(s, q), 1, len(s)-1)); a, b = r['xz'][k-1], r['xz'][k]; t = (b-a)/max(np.linalg.norm(b-a), 1e-6)*facing; rt = np.array([-t[1], t[0]])*side; O = (a+b)/2+rt*(r['width']/2+r['bwidth']+out+w/2)
    if r['bridge'][k]: return False
    if (RT.query(O, 4)[0] < w/2+2.5).any() or TAKEN.query(O)[0] < clear: return False
    if callable(cell): cell = cell()
    B_ = arch.B(); [B_.box('metal', x-.07, x+.07, -1.2, y+h*.9, 0, .12) for x in ((-w*.36, w*.36) if posts == 2 else (0,))]; B_.pic(cell, 'f', 0, 0, y, w, h, 'signs', .03); B_.quad('metal', ((-w/2, y, .13), (w/2, y, .13), (w/2, y+h, .13), (-w/2, y+h, .13)), ((0, 0), (1, 0), (1, 1), (0, 1)))
    kit(B_, O, np.array([t[1], -t[0]]), t, float(hs(O)[0])); SPOTS.append((w, h, float(O[0]), float(O[1]), float(t[0]), float(t[1]))); return True
cen = {t: np.array(CITIES[t][:2])*W for t in CITIES}; nsg = 0
for r in ROADS:
    if r['cls'] == 'state':
        L = arclen(r['xz'])[-1]
        for q in np.arange(140, L-100, 1900): c_ = guide.c_route(r['name']); nsg += roadsign(c_, r, q, 1, .75, .75, 2.0, 1.6, 1, 1); nsg += roadsign(c_, r, L-q, 1, .75, .75, 2.0, 1.6, -1, 1)
        for e, fc in ((0, -1), (-1, 1)):             # arriving at a town
            p = r['xz'][e]; t = min(cen, key=lambda t: np.linalg.norm(cen[t]-p)/CITIES[t][3]); 
            if np.linalg.norm(cen[t]-p) < CITIES[t][3]*W*2.6:
                for q in (110, 150, 200, 260):
                    if L > 500 and roadsign(SG['town '+t], r, q if e == 0 else L-q, 1, 4.6, 1.15, 1.5, 2.0, fc): nsg += 1; break
        for q in np.arange(700, L-500, 2300):        # boards
            for k in range(6):
                if roadsign(SG['bb%d' % rng.integers(6)], r, q+k*60, 1, 11, 2.75, 3.2, 7, 1 if rng.random() < .5 else -1): nsg += 1; break
for r in ROADS:
    if r['cls'] != 'interstate': continue
    s = arclen(r['xz']); L = s[-1]                   # one carriageway; traffic runs against the points
    for q in np.arange(1500, L-900, 2700):
        if not r['bridge'][min(np.searchsorted(s, q), len(s)-1)]: nsg += roadsign(SG['bb%d' % rng.integers(6)], r, q, 1, 14, 3.5, 4.5, 14, -1)
# ---- the way onto and off the interstates: exits by the mile they are at, arrows to the ramps, route numbers, mile markers (guide.py)
NM = pickle.load(open('names.pkl', 'rb')); LINE_ = pickle.load(open('stage3.pkl', 'rb'))[1]; MI = guide.miles(LINE_); WAYS = guide.find(ROADS, guide.flips(ROADS), LINE_); GO = {'I-95': dict(NORTH='Northshore', SOUTH='Southport'), 'I-75': dict(NORTH='Millbrook', SOUTH='Fairhaven'), 'I-195': dict(EAST='Ashburn', WEST='Cape Ironwood'), 'I-80': dict(EAST='Ashburn', WEST='Westfield')}
SAY = [((10440., 20190.), 'Elk Ridge / Stony Pass'), ((15940., 24040.), 'Sunfield  to 21'), ((20890., 17990.), 'Calder Falls'), ((20467., 17704.), 'Calder Falls'), ((14960., 26450.), 'Fairhaven')]      # the exits of late5.py serve these
town_at0 = lambda p: next((t for q, t in SAY if np.linalg.norm(np.array(q)-p) < 900.), None) or town_near(p)
town_near = lambda p: min(cen, key=lambda t: np.linalg.norm(cen[t]-p)/W-CITIES[t][3]); n0_ = nsg; OFF_ = [x for x in WAYS if x.fromi and not (x.toi and ROADS[x.b]['name'] == ROADS[x.a]['name'])]; EXNO = {}
for name in ('I-95', 'I-75', 'I-195', 'I-80'):
    L_ = sorted([x for x in OFF_ if ROADS[x.a]['name'] == name], key=lambda x: guide.mile_at(MI, name, x.start)); groups = []
    for x in L_:                                         # everything that leaves for the same road within a mile and a half is one exit
        x.mile = guide.mile_at(MI, name, x.start); g = next((g for g in groups if ROADS[g[0].b]['name'] == ROADS[x.b]['name'] and abs(g[0].mile-x.mile) < 1.3), None); g.append(x) if g else groups.append([x])
    last = 0; sm = sorted(groups, key=lambda g: np.mean([x.mile for x in g]))
    for g in sm:
        no = max(1, round(float(np.mean([x.mile for x in g])))); no = max(no, last+1) if no <= last else no; last = no
        for x in g: x.no = str(no)
        words = sorted({x.word for x in g}) if g[0].toi else []
        if len(words) > 1:                               # one interchange, two directions: A and B
            for x in g: x.no += 'AB'[words.index(x.word)]
        EXNO[(name, no)] = np.mean([x.start for x in g], 0)
for x in OFF_:
    r = ROADS[x.a]; L = arclen(r['xz'])[-1]; b = ROADS[x.b]
    if x.toi: text, sh = x.word+'  '+GO[b['name']][x.word], b['name']
    elif b['cls'] == 'state' or b['name'] == 'CR-15': text, sh = ('Downtown' if b['name'] == 'CR-15' else town_at0(x.start)), b['name']
    else: text, sh = (NM['name'][x.b] if b['town'] == 'Ashburn' else town_at0(x.start)), None
    for q in (800, 760, 840, 720, 600, 420, 380):
        if x.sa+q < L-25 and roadsign(guide.c_exit(x.no, text, '1/2 MILE' if q > 700 else '1/4 MILE', sh), r, x.sa+q, 1, 7.2, 1.8, 3.2, 2.2, -1): nsg += 1; break
    nsg += any(roadsign(guide.c_gore(x.no), r, x.sa+q, 1, 2.8, .84, 2.4, 1.8, -1) for q in (30, 45, 60, 80))
for x in WAYS:                                           # from the street: which ramp goes where, from both sides
    if x.fromi or not x.toi: continue
    r = ROADS[x.a]; L = arclen(r['xz'])[-1]; s = arclen(r['xz']); k = int(np.clip(np.searchsorted(s, x.sa), 1, len(s)-1)); t = unit(r['xz'][k]-r['xz'][k-1])
    for f in (1, -1):
        rt = np.array([-t[1], t[0]])*f; how = 'r' if x.d0@rt > 0 else 'l'; how = 'e' if how == 'r' and x.d0@(t*f) > .80 else how; c_ = guide.c_way(ROADS[x.b]['name'], x.word, how)
        for q in (70, 85, 55, 100, 120, 40, 140):
            if 6 < x.sa-f*q < L-6 and roadsign(c_, r, x.sa-f*q, 1, 3.4, .85, 2.2, .35 if r['cls'] == 'arterial' else 1.4, f, 2, 0. if r['cls'] == 'arterial' else 7): nsg += 1; break
# Highway 1 where it becomes 25, and the avenues that lead from the ocean to a ramp
RAMPST = {}
for x in WAYS:
    if not x.fromi and x.toi and ROADS[x.a]['town'] == 'Ashburn' and NM['one'][x.a] >= 0: RAMPST.setdefault(NM['one'][x.a], set()).add(ROADS[x.b]['name'])
for r in ROADS:
    if r['name'] != 'SR-1': continue
    s = arclen(r['xz']); L = s[-1]
    for e, f in ((0, -1), (-1, 1)):
        if len(_e0 := [q for q in ROADS if q['name'] == 'I-95 end' and min(np.linalg.norm(q['xz'][0]-r['xz'][e]), np.linalg.norm(q['xz'][-1]-r['xz'][e])) < 30]) and L > 300:
            w_ = 'SOUTH' if r['xz'][e][1] < .4*W else 'NORTH'; nsg += sum(any(roadsign(guide.c_way('I-95', w_, 'u'), r, (L-q if e else q), 1, 4.4, 1.1, 2.2, 1.6, f) for q in Q) for Q in ((160, 190, 220), (640, 700, 560)))
    if r['town'] != 'Ashburn' or r['jn'] is None: continue
    for i in np.flatnonzero(r['jn']):
        for k2 in {int(j) for j in RALLK[RALLT.query_ball_point(r['xz'][i], 14.)]}:
            for to in RAMPST.get(NM['one'][k2], ()):
                X2 = ROADS[k2]['xz']; m = X2.mean(0)-r['xz'][i]; k_ = min(max(i, 1), len(s)-1); t = unit(r['xz'][k_]-r['xz'][k_-1])
                for f in (1, -1):
                    how = 'r' if m@(np.array([-t[1], t[0]])*f) > 0 else 'l'
                    for q in (90, 110, 75, 130):
                        if 5 < s[i]-f*q < L-5 and roadsign(guide.c_way(to, 'TO', how), r, s[i]-f*q, 1, 3.4, .85, 2.2, .35, f, 2, 0.): nsg += 1; break
for r in ROADS:                                          # the number of the road you are on, and the miles
    if r['cls'] != 'interstate': continue
    s = arclen(r['xz']); L = s[-1]; c_ = guide.c_route(r['name'])
    for q in np.arange(L-450, 300, -2600): nsg += roadsign(c_, r, q, 1, 1.25, 1.25, 2.2, 1.8, -1, 1)
    m = np.array([guide.mile_at(MI, r['name'], p) for p in r['xz']])
    for n in range(1, int(m.max())+1):
        for i in np.flatnonzero((m[:-1]-n)*(m[1:]-n) <= 0)[:1]: nsg += roadsign(guide.c_mile(n), r, float(s[i]), 1, .55, .82, 1.1, 1.4, -1, 1)
    if r['name'] == 'I-75' and r['xz'][:, 1].mean() < .5*W and L > 3000:
        c_ = guide.c_text('gorge', 'THE GORGE EXPRESS', 'CALDER GORGE  -  SCENIC NEXT 9 MILES'); nsg += any(roadsign(c_, r, L-q, 1, 7.2, 1.8, 3.0, 2.4, -1) for q in (1500, 1600, 1700, 1800, 1900))
        north = r['xz'][-1][1] > r['xz'][0][1]; c_ = guide.c_text('no exit '+str(north), 'NEXT EXIT  %d MILES' % round((L-(900 if north else 700))/1609.344), 'MILLBROOK' if north else 'CALDER FALLS'); nsg += any(roadsign(c_, r, L-q, 1, 7.2, 1.8, 3.0, 2.4, -1) for q in ((950, 1000, 1050, 1100, 1200) if north else (300, 350, 400, 250, 500)))
        GORGE_MI = round(L/1609.344)
# the last way off before the gorge, where 15 runs with 125
for r in ROADS:
    if r['cls'] == 'interstate' and r['name'] == 'I-195' and r['xz'][0][0] > r['xz'][-1][0]:
        s = arclen(r['xz']); q0 = float(np.interp(-19480., -r['xz'][:, 0], s)); c_ = guide.c_text('last exit', 'LAST EXIT FOR %d MILES' % GORGE_MI, 'CALDER FALLS:  STAY ON 125 EAST'); nsg += any(roadsign(c_, r, q0+q, 1, 7.2, 1.8, 3.0, 2.4, -1) for q in (60, 90, 120, 30, 160, 200))
# ---- where you are going: the next town, both ways, behind every ramp that joins and every two miles
STOPSAT = {n: sorted([(float(np.mean([x.mile for x in OFF_ if ROADS[x.a]['name'] == n and x.no.rstrip('AB') == str(no)])), town_at0(v).split('  ')[0].split(' / ')[0]) for (n2, no), v in EXNO.items() if n2 == n and not any(x.toi for x in OFF_ if ROADS[x.a]['name'] == n and x.no.rstrip('AB') == str(no))]) for n in GO}; nnext = 0
for r in ROADS:
    if r['cls'] != 'interstate' or arclen(r['xz'])[-1] < 1200: continue
    s = arclen(r['xz']); L = s[-1]; n = r['name']; on_ = [x for x in WAYS if x.toi and ROADS[x.b] is r]; P_ = [float(s[int(np.argmin(np.linalg.norm(r['xz']-e, axis=1)))]) for e in {tuple(np.round(q['xz'][e_])) for q in ROADS if q['cls'] == 'ramp' for e_ in (0, -1) if np.linalg.norm(r['xz']-q['xz'][e_], axis=1).min() < 12.}]; want = [p-260 for p in P_]+list(np.arange(L-600, 500, -3200.)); had = []
    for q in sorted(want, reverse=True):
        if not 250 < q < L-150 or any(abs(q-h) < 1300 for h in had): continue
        for dq in (0, -40, -80, 40, -130, -180, -240):
            i = int(np.clip(np.searchsorted(s, q+dq), 2, len(s)-2)); d = -unit(r['xz'][i+1]-r['xz'][i-1]); word = guide.heading(n, d); up = word in ('NORTH', 'EAST'); m = guide.mile_at(MI, n, r['xz'][i]); T_ = [(a, t) for a, t in STOPSAT[n] if (a-m if up else m-a) > .3]; end = (float(MI[n][1].max()) if up else 0., GO[n].get(word))
            if end[1] is None: break
            a, t = (min(T_) if up else max(T_)) if T_ else end
            if roadsign(lambda: guide.c_next(n, word, t, max(1, round(abs(a-m)))), r, q+dq, 1, 6.4, 1.6, 2.6, 2.2, -1): nsg += 1; nnext += 1; had.append(q+dq); break
print(nnext, 'signs to the next town;', STOPSAT)
for r in ROADS:                                          # from Cape Ironwood onto 125
    if r['name'] == 'Cape Ironwood avenue' and np.linalg.norm(r['xz'][0]-np.array([5377., 19619.])) < 6: nsg += sum(any(roadsign(guide.c_way('I-195', 'EAST', 'u'), r, q, 1, 3.4, .85, 2.2, .35, -1, 2, 0.) for q in Q) for Q in ((30, 40, 50, 60), (130, 145, 115, 160)))
# ---- at every corner in Ashburn the names of both streets, on two corners across from each other
ncs = 0
for c_, da, db, ka, kb in guide.crossings(ROADS, NM['one']):
    ra, rb = ROADS[ka], ROADS[kb]
    for sg in (1, -1):
        for g_ in (1.0, 1.7):
            O = c_+da*sg*(rb['width']/2+rb['bwidth']+g_)+db*sg*(ra['width']/2+ra['bwidth']+g_)/max(.6, abs(da[0]*db[1]-da[1]*db[0])); d, i = RALLT.query(O, 12, distance_upper_bound=9.); ok = np.isfinite(d)
            if not (d[ok] < RW_[i[ok]]+.25).any(): break
        else: continue
        y_ = float(hs(O)[0]); yr_ = float(RH_[RALLT.query(O)[1]]); y_ = max(y_, yr_-.2) if abs(y_-yr_) < 1.5 else y_
        for n_, (d_, k_) in enumerate(((da, ka), (db, kb))):
            c2 = guide.c_name(NM['short'][k_]); w_ = min(1.15, .55+.042*len(NM['short'][k_])); d_ = d_ if abs(d_[0]) > .7 and d_[0] > 0 or abs(d_[0]) <= .7 and d_[1] > 0 else -d_; B_ = arch.B(); h_ = 2.72+.24*n_
            if n_ == 0: B_.box('metal', -.03, .03, -.4, 3.22, -.03, .03)
            for face in 'fb': B_.pic(c2, face, 0, 0, h_, w_, .22, 'signs', .035)
            kit(B_, O, d_, np.array([-d_[1], d_[0]]), y_)
        ncs += 1
# ---- every tower people live in has its own name over the door
import housenames; SRCB_, CEL_, _ = pickle.load(open('rooms_src.pkl', 'rb')); TW_ = housenames.of(SRCB_, CEL_)[0]; TK_ = sorted(TW_); TT_ = KD(np.array([SRCB_[n][1] for n in TK_])); old_ = [tuple(CEL_['off '+n]) for n in housenames.LIVE_IN]; nht = set()
for (i_, j_), t_ in tiles.items():
    for L_ in (t_['q'], t_['d']):
        for a_ in range(len(L_)):
            m_, P_, U_ = L_[a_]; k_ = np.flatnonzero(m_ == MIDX['signs'])
            if not len(k_): continue
            uc = U_[k_].mean(1); hit = [(k, c) for k, u in zip(k_, uc) for c in old_ if c[0] < u[0] < c[2] and c[1] < u[1] < c[3]]
            if hit: L_[a_] = (m_, P_, U_) = (m_.copy(), P_, U_.copy())
            for k, c in hit:
                q = P_[k].mean(0); n = TK_[int(TT_.query([q[0]+(i_+.5)*TILE, q[2]+(j_+.5)*TILE])[1])]; w = guide.c_house(TW_[n]); nht.add(n); e_ = SRCB_[n][3]; SPOTS.append((0, n, float(q[0]+(i_+.5)*TILE), float(q[2]+(j_+.5)*TILE), float(e_[0]), float(e_[1]))); U_[k, :, 0] = w[0]+(U_[k, :, 0]-c[0])/(c[2]-c[0])*(w[2]-w[0]); U_[k, :, 1] = w[1]+(U_[k, :, 1]-c[1])/(c[3]-c[1])*(w[3]-w[1]); m_[k] = MIDX['names']
pickle.dump(SPOTS, open('signs_at.pkl', 'wb')); print(len(nht), 'of', len(TW_), 'apartment towers with their name outside')
print(nsg-n0_, 'signs on the way to and along the interstates,', ncs, 'corner signs; exits:', {k[0]+' '+str(k[1]): town_at0(v) for k, v in EXNO.items()}); guide.G.save(OUT); guide.N.save(OUT); json.dump([[guide.number(k[0]), k[1], float(v[0]), float(v[1])] for k, v in EXNO.items()], open('exit_numbers.json', 'w'))
for r in ROADS:                                      # the left lane ends where the carriageway goes on as a ramp
    if r['cls'] == 'interstate' and r['one'][0]:
        for q in (190, 420): nsg += roadsign(SG['lane left'], r, q, 1, 5.2, 1.3, 2.6, 2.0, -1)
_ends = np.array([r['xz'][e] for r in ROADS if r['name'].endswith(' end') for e in (0, -1)])
for r in ROADS:                                      # and where the highway is over: say so half a mile ahead
    if r['cls'] == 'interstate' and arclen(r['xz'])[-1] > 1500 and np.linalg.norm(_ends-r['xz'][0], axis=1).min() < 30 and not (r['name'] == 'I-195' and r['xz'][0][0] < .2*W): nsg += any(roadsign(SG['hwy ends'], r, q, 1, 6.4, 1.6, 2.8, 2.2, -1) for q in (800, 760, 840, 700))
_c = np.array(CASCADES); _in = lambda p: np.hypot((p[:, 0]/W-_c[0])/_c[2], (p[:, 1]/W-_c[1])/_c[3]) < .97
for r in ROADS:                                      # where a road goes into Cascades State Forest
    if r['cls'] == 'ramp' or arclen(r['xz'])[-1] < 160 or r['cls'] == 'street' and r['zone'] < 4: continue
    m = _in(r['xz']); s = arclen(r['xz'])
    for i in np.flatnonzero(m[1:] != m[:-1]): 
        fc = 1 if m[i+1] else -1
        if fc == 1 and r['cls'] == 'interstate': continue           # they drive against the points there
        nsg += bool(roadsign(SG['cascades'], r, float(np.clip(s[i], 20, s[-1]-20)), 1, 5.0, 1.25, 1.1, 2.4, fc))
def hung(cell, r, q, w, h, y):
    """Over the lanes, from the roof of a tunnel; read by the traffic, which runs against the points"""
    s = arclen(r['xz']); k = int(np.clip(np.searchsorted(s, q), 1, len(s)-1)); a, b = r['xz'][k-1], r['xz'][k]; t = -unit(b-a) if 'unit' in globals() else -(b-a)/np.linalg.norm(b-a); f = (q-s[k-1])/(s[k]-s[k-1]); O = a+(b-a)*f
    B_ = arch.B(); [B_.box('metal', x-.05, x+.05, y+h, y+h+1.1, .02, .10) for x in (-w*.36, w*.36)]; B_.pic(cell, 'f', 0, 0, y, w, h, 'signs', .03); B_.quad('metal', ((-w/2, y, .13), (w/2, y, .13), (w/2, y+h, .13), (-w/2, y+h, .13)), ((0, 0), (1, 0), (1, 1), (0, 1))); kit(B_, O, np.array([t[1], -t[0]]), t, float(r['y'][k-1]+(r['y'][k]-r['y'][k-1])*f)); return 1
for r in ROADS:                                      # I-195 comes out of the mountain, high over the coast, and is over: say so in time, inside the tunnel
    if r['cls'] == 'interstate' and r['name'] == 'I-195' and r['xz'][0][0] < .2*W: nsg += hung(SG['hwy ends'], r, 920, 6.4, 1.6, 5.1)+hung(SG['hwy curve'], r, 640, 5.6, 1.4, 5.2)
print(nsg, 'signs, %.0f s' % (time.time()-T0))
# ------------------------------------------------------------------ gas stations: one mesh, placed by the scripts' coordinates
tobj = ['', '// buildings (generated by city5.py and street5.py)']
def arrays(L):
    m = np.concatenate([q[0] for q in L]); P = np.concatenate([q[1] for q in L]); U = np.concatenate([q[2] for q in L]); return m, P, U
def export(name, m, P, U):
    """quads -> mesh, one part per sheet; numbers rounded so the files pack small"""
    P = np.round(P*64)/64; U = np.round(U*1024)/1024; e1, e2 = P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]; n = np.cross(e1, e2); bad = np.linalg.norm(n, axis=1) < 1e-4; n[bad] = np.cross(P[bad, 2]-P[bad, 0], P[bad, 3]-P[bad, 0]); n /= np.linalg.norm(n, axis=1)[:, None]+1e-9; n = np.round(n*64)/64
    sheet = np.array([sorted({v[0] for v in sheets5.MAT.values()}).index(sheets5.MAT[MATS[i]][0]) for i in range(len(MATS))])[m]; names = sorted({v[0] for v in sheets5.MAT.values()}); col = np.array([sheets5.MAT[k][1] for k in MATS])[m]; subs = []
    for s in np.unique(sheet):
        k = np.flatnonzero(sheet == s); q = len(k); i = np.arange(q)*4; T = np.stack([i, i+1, i+2, i, i+2, i+3], 1).reshape(-1, 3); subs.append(('rigit_b_'+names[s], P[k].reshape(-1, 3), np.repeat(n[k], 4, 0), np.repeat(col[k], 4, 0), U[k].reshape(-1, 2), T))
    ogremesh.write(OUT+name, subs)
def of_kit(b): L = b.q+b.d; return np.array([MIDX[q[0]] for q in L], np.uint8), np.array([q[1] for q in L], np.float32), np.array([q[2] for q in L], np.float32)
def boxes(L): 
    o = []
    for b in L: o += ['beginbox', 'boxcoords %.2f, %.2f, %.2f, %.2f, %.2f, %.2f' % tuple(b[:6])]+(['rotate %.4f, %.4f, %.4f' % b[7]] if len(b) > 7 else ['rotate 0, %.2f, 0' % b[6]] if len(b) > 6 and abs(b[6]) > .05 else [])+['stdfriction concrete', 'endbox']
    return o
g, _ = arch.gas(rng, SG['civ gas']); export('rigit_gas_station.mesh', *of_kit(g)); open(OUT+'rigit_gas_station.odef', 'w').write('\n'.join(['rigit_gas_station.mesh', '1, 1, 1', 'standard']+boxes(g.c)+['end'])+'\n')
for i, st in enumerate(ST):                           # the lot of each one fits its own bit of street, so it has its own mesh, the same one for the wheels
    fr = lots.frame(st); r = ROADS[st['road']]; O, ex, ez = fr; front = -st['D']+r['width']/2-.35; ey = lambda x: float(lots.along(r, st['at'], O+ex*x+ez*front)[0])+.05+LIFT[r['cls']]-.012
    Q, side = lots.surface(fr, lots.STATION, st['y'], ey, front); loc = lambda q: [(v[0], v[1]-st['y'], v[2]) for v in q]; m = np.array([MIDX['asphalt']]*len(Q)+[MIDX['found']]*len(side), np.uint8); P = np.array([loc(q[::-1]) for q in Q]+[loc(q) for q in side], np.float32); U = np.array([[(v[0]/8, v[2]/8) for v in q[::-1]] for q in Q]+[[(0, 0), (1, 0), (1, .3), (0, .3)]]*len(side), np.float32)
    n = f'rigit_gas_lot_{i}'; export(n+'.mesh', m, P, U); open(OUT+n+'.odef', 'w').write(f'{n}.mesh\n1, 1, 1\nstandard\nbeginmesh\nmesh {n}.mesh\nstdfriction asphalt\nendmesh\nend\n')
    for o_, nm in (('rigit_gas_station', f'station_{i}'), (n, '')): tobj.append(f"{st['x']:.2f}, {st['y']+OFF:.3f}, {st['z']:.2f}, 0, {st['yaw']:.2f}, 0, {o_} {nm}".rstrip())
    pool(O-ez*3, surface, 14, ex)
# ------------------------------------------------------------------ tiles
for (i, j, big), L in raw.items():
    c = np.array([(i+.5)*TILE, 0, (j+.5)*TILE]); t = tiles.setdefault((i, j), dict(q=[], d=[], c=[])); P = np.array([q[1] for q in L], np.float32)-c.astype(np.float32); t['q' if big else 'd'].append((np.array([q[0] for q in L], np.uint8), P, np.array([q[2] for q in L], np.float32)))
# what lies flat a little above the land carries feet and tires: sidewalks and lots -> out/rigit_ground.bin, read by source/main/terrain/Terrain.cpp
#   'RITG' count:u32 of_those_for_tires_too:u32, then per piece four corners (x y z: f32); the rest are porches, for feet only
def paved_ground():
    out = []
    for flat, least in ((('walk', 'asphalt'), .5), (('deck',), 3.)): out.append(paved_of([MIDX[k] for k in flat], least))
    P = np.concatenate(out); [open(f, 'wb').write(b'RITG'+np.uint32([len(P), len(out[0])]).tobytes()+P.astype('<f4').tobytes()) for f in (OUT+'rigit_ground.bin', 'ground_city.bin')]; print(len(out[0]), 'pieces of paved ground,', len(out[1]), 'porches')
def paved_of(flat, least):
    o = []
    for (i, j), t in tiles.items():
        L = t['q']+t['d']; c = np.array([(i+.5)*TILE, 0, (j+.5)*TILE])
        if not L: continue
        m = np.concatenate([q[0] for q in L]); P = np.concatenate([q[1] for q in L]).astype(np.float64)+c; n = np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]); n2 = np.cross(P[:, 2]-P[:, 0], P[:, 3]-P[:, 0]); n = np.where((np.linalg.norm(n, axis=1) > np.linalg.norm(n2, axis=1))[:, None], n, n2); A = np.linalg.norm(n, axis=1)
        ok = np.isin(m, flat) & (abs(n[:, 1]) > .9*A) & (A > least); P = P[ok]; h = P[:, :, 1]-hs(P[:, :, [0, 2]].reshape(-1, 2)).reshape(-1, 4); P = P[(h.max(1) > .02) & (h.min(1) < .75) & (h.mean(1) < 1.)]; o.append(P)
    P = np.concatenate(o); P[:, :, 1] += OFF; return np.unique(P.reshape(-1, 12).astype(np.float32), axis=0)
paved_ground()
far, near = [], []; size = 0
for (i, j), t in tiles.items():
    x, z = (i+.5)*TILE, (j+.5)*TILE
    if t['q']:
        n = f'rigit_bld_{i}_{j}'; export(n+'.mesh', *arrays(t['q'])); size += os.path.getsize(OUT+n+'.mesh'); open(OUT+n+'.odef', 'w').write('\n'.join([n+'.mesh', '1, 1, 1', 'standard']+boxes(t['c'])+['end'])+'\n'); far.append(f'{x}, {OFF}, {z}, 0, 0, 0, {n}')
    if t['d']:                                       # what is small is only drawn nearby: quarter tiles
        m, P, U = arrays(t['d']); c = P.mean(1); 
        for a in (0, 1):
            for b in (0, 1):
                k = ((c[:, 0] > 0) == bool(a)) & ((c[:, 2] > 0) == bool(b))
                if not k.any(): continue
                o = np.array([(a-.5)*TILE/2, 0, (b-.5)*TILE/2], np.float32); n = f'rigit_det_{i}_{j}_{a}{b}'; export(n+'.mesh', m[k], P[k]-o, U[k]); size += os.path.getsize(OUT+n+'.mesh'); open(OUT+n+'.odef', 'w').write('\n'.join([n+'.mesh', '1, 1, 1', 'standard', 'end'])+'\n'); near.append(f'{x+o[0]}, {OFF}, {z+o[2]}, 0, 0, 0, {n}')
# pools of light, by tile
PT = {}
for V, Y, U in POOL: PT.setdefault((int(V[12][0]//TILE), int(V[12][1]//TILE)), []).append((V, Y, U))
tri = np.array([t for b in range(4) for a in range(4) for t in ((b*5+a, b*5+a+5, b*5+a+1), (b*5+a+1, b*5+a+5, b*5+a+6))])
for (i, j), L in PT.items():
    c = np.array([(i+.5)*TILE, (j+.5)*TILE]); P = np.concatenate([np.stack([V[:, 0]-c[0], Y, V[:, 1]-c[1]], 1) for V, Y, U in L]); U = np.concatenate([q[2] for q in L]); T = np.concatenate([tri+25*k for k in range(len(L))]); n = f'rigit_glow_{i}_{j}'; ogremesh.write(OUT+n+'.mesh', [('rigit_lamp_pool', np.round(P*64)/64, np.tile([0., 1, 0], (len(P), 1)), None, U, T)]); size += os.path.getsize(OUT+n+'.mesh'); open(OUT+n+'.odef', 'w').write(n+'.mesh\n1, 1, 1\nstandard\nend\n'); near.append(f'{c[0]}, {OFF}, {c[1]}, 0, 0, 0, {n}')
print('%d tiles, %.0f MB of meshes, %.0f s' % (len(tiles), size/1e6, time.time()-T0))
tobj += far+['set_default_rendering_distance 850']+near+['set_default_rendering_distance 0']
sys.path.insert(0, RIGIT+'/rigit/tools'); import build_places; build_places.build(OUT)
for st in SITES:
    o = {'garage': 'rigit_garage', 'depot': 'rigit_depot', 'farm': 'rigit_farm'}[st['kind']]; tobj.append(f"{st['x']:.2f}, {st['y']+OFF:.2f}, {st['z']:.2f}, 0, {st['yaw']:.2f}, 0, {o} {o}_{st['town'].replace(' ', '_')}")
    if st['kind'] == 'garage': tobj.append(f"{st['x']:.2f}, {st['y']+OFF+0.02:.2f}, {st['z']:.2f}, 0, {st['yaw']:.2f}, 0, truck rigit_lift.truck")
import build_homes; build_homes.build(OUT); LOTS = json.load(open('homes.json')); v3 = lambda l: 'vector3(%.2f, %.2f, %.2f)' % (l['x'], l['y']+OFF, l['z'])
tobj.append('set_default_rendering_distance 850')
for i, l in enumerate(LOTS): tobj.append(f"{l['x']:.2f}, {l['y']+OFF:.2f}, {l['z']:.2f}, 0, {l['yaw']:.2f}, 0, rigit_home_{l['kind']} rigit_lot_{i}")
tobj.append('set_default_rendering_distance 0')
POL = [c for c in json.load(open('civic.json')) if c[1] == 'police']      # where people in handcuffs are brought: the road in front of every police station
POL = ['array<string> POLICE_TOWN = {'+', '.join('"%s"' % c[0] for c in POL)+'};', 'array<vector3> POLICE_AT = {'+', '.join('vector3(%.2f, %.2f, %.2f)' % (c[2]-c[4]*4, c[6]+OFF, c[3]-c[5]*4) for c in POL)+'};']
HOS = [c for c in json.load(open('civic.json')) if c[1] in ('hospital', 'clinic')]; POL += ['array<string> HOSPITAL_TOWN = {'+', '.join('"%s"' % c[0] for c in HOS)+'};', 'array<vector3> HOSPITAL_AT = {'+', '.join('vector3(%.2f, %.2f, %.2f)' % (c[2]-c[4]*2, c[6]+OFF, c[3]-c[5]*2) for c in HOS)+'};']      # and where you wake up after a bad crash
PK_ = []                                                  # one numbered space for whoever lives there, at every building that has them: ground floor, not the first one
for tag, sp in pickle.load(open('parking.pkl', 'rb')):
    low = min(q[1] for q in sp); g = [q for q in sp if q[1] < low+.5]; q = g[len(g)//2]; PK_.append((q[0], q[1]+OFF, q[2], math.sin(math.radians(q[3])), math.cos(math.radians(q[3])), q[4]))
POL += ['array<vector3> SPACE_AT = {'+', '.join('vector3(%.2f, %.2f, %.2f)' % q[:3] for q in PK_)+'}, SPACE_DIR = {'+', '.join('vector3(%.3f, 0, %.3f)' % q[3:5] for q in PK_)+'};', 'array<int> SPACE_NO = {'+', '.join(str(q[5]) for q in PK_)+'};']
K = list(build_homes.HOMES); open('rigit_lots.as', 'w').write('\n'.join(['// Generated by the world tools (city5.py, street5.py): the places for sale. Kinds: rigit_home_kinds.as', '', 'array<int> LOT_KIND = {'+', '.join(str(K.index(l['kind'])) for l in LOTS)+'};', 'array<vector3> LOT_AT = {'+', '.join(v3(l) for l in LOTS)+'};', 'array<float> LOT_YAW = {'+', '.join('%.2ff' % l['yaw'] for l in LOTS)+'}, LOT_COST = {'+', '.join('%.3ff' % l['f'] for l in LOTS)+'};', 'array<string> LOT_TOWN = {'+', '.join('"%s"' % l['town'] for l in LOTS)+'};', *POL, '']))
open('objects.tobj', 'w').write('\n'.join(tobj)+'\n'); np.save('buildings.npy', np.array(ALLB, np.float32))
