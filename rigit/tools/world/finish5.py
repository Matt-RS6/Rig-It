"""Heights for the new road net, the ground carved to it, and the files the game and the other tools read.
python3 finish5.py  (after net5.py)  ->  roads.json roads.tobj exits.json height_roads.npy roadmask.npy tunnels.json junctions.json"""
import pickle, time
exec(open('roads.py').read().split('# ---- interstates')[0])
from scipy.spatial import cKDTree as KD
import scipy.sparse as sp, scipy.sparse.linalg as spl
from shapely.geometry import LineString
T0 = time.time(); arclen = lambda p: np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
RD, LINE, SYSR, _, _, RAMPS, TERM, ENDS, EXITS = pickle.load(open('stage3.pkl', 'rb'))
CLASS['state'].update(width=8.0); CLASS['arterial'].update(width=13.0); CLASS['street'].update(width=8.6)
GM = {'state': .095, 'arterial': .075, 'street': .11}; LAM = {'state': 70., 'arterial': 50., 'street': 36.}

# points: a little level piece on either side of every crossing
for r in RD:
    s = arclen(r['xz']); jn = s[r['jn']]; st = 14 if r['cls'] == 'state' else 20; G = LineString(r['xz']); q = [s[0], s[-1]]+jn.tolist()
    half = 9.0
    for t in jn: q += [t-half, t+half]
    q = np.array(sorted(x for x in q if 0 <= x <= s[-1])); keep = [q[0]]; isj = lambda x: np.abs(jn-x).min() < 1e-6 if len(jn) else False
    for x in q[1:]:
        if x-keep[-1] < 4.5:
            if isj(x) and not isj(keep[-1]): keep[-1] = x
            elif isj(x): keep.append(x)
            continue
        n = max(1, int(round((x-keep[-1])/st))); keep += list(np.linspace(keep[-1], x, n+1)[1:])
    keep = np.array(sorted(set(keep))); 
    # curves come from a smooth line through the points, not the straight bits between them
    if r['cls'] != 'street' or r['zone'] >= 3: 
        from scipy.interpolate import CubicSpline
        u, i = np.unique(np.round(s, 3), return_index=True); f = CubicSpline(u, r['xz'][i]) if len(u) > 3 else None
        P = f(keep) if f is not None else np.array([G.interpolate(x).coords[0] for x in keep])
        L = np.array([G.interpolate(x).coords[0] for x in keep]); bad = np.linalg.norm(P-L, axis=1) > 3; P[bad] = L[bad]
        for t in np.flatnonzero([isj(x) for x in keep]): P[t] = L[t]
    else: P = np.array([G.interpolate(x).coords[0] for x in keep])
    r['xz'] = P; r['jn'] = np.array([isj(x) for x in keep]); r['s'] = arclen(P)
n0 = np.r_[0, np.cumsum([len(r['xz']) for r in RD])]; ALL = np.vstack([r['xz'] for r in RD]); J = np.concatenate([r['jn'] for r in RD]); rid = np.concatenate([np.full(len(r['xz']), k) for k, r in enumerate(RD)])
END = np.zeros(len(ALL), bool); END[n0[:-1]] = END[n0[1:]-1] = True
# one unknown per crossing: points of different roads that are the same place
idx = np.arange(len(ALL)); jj = np.flatnonzero(J | END); T = KD(ALL[jj]); par = np.arange(len(ALL))
def f(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
for a, b in T.query_pairs(9.5): 
    a, b = jj[a], jj[b]
    if rid[a] != rid[b]: par[f(a)] = f(b)
# ends that stop at a road between two of its points take their height from the closest one
solo = np.array([k for k in jj if END[k]]); grp = np.array([f(k) for k in range(len(ALL))]); cnt = np.bincount(grp, minlength=len(ALL)); TA = KD(ALL)
for k in solo:
    if cnt[grp[k]] > 1: continue
    for q in TA.query(ALL[k], 12, distance_upper_bound=26)[1]:
        if q < len(ALL) and rid[q] != rid[k]: par[f(k)] = f(q); break
grp = np.array([f(k) for k in range(len(ALL))]); u, var = np.unique(grp, return_inverse=True); NV = len(u); print(len(ALL), 'points,', NV, 'heights to find, %.0f s' % (time.time()-T0))
cls = np.array([r['cls'] for r in RD])[rid]
ground = hsample(ALL); Gs = cv2.GaussianBlur(np.maximum(H0, .6).astype(np.float32), (0, 0), 2.0); H_, H0 = H0, Gs; gsm = hsample(ALL); H0 = H_
wet = ground < .8
# over (or under) the interstates
need = np.full(len(ALL), -1e9); cap = np.full(len(ALL), 1e9); over = np.zeros(len(ALL), bool)
for n, (c, y, br, tu) in LINE.items():
    d, k = KD(c).query(ALL); 
    for run in np.split(np.flatnonzero(d < 26), np.flatnonzero(np.diff(np.flatnonzero(d < 26)) > 1)+1):
        if not len(run): continue
        for a in np.split(run, np.flatnonzero(np.diff(rid[run]) != 0)+1):
            m = a[np.argmin(d[a])]; 
            if d[m] > 14 or tu[k[m]]: continue
            gl = ground[m]
            if y[k[m]] > gl+8.5: cap[a] = y[k[m]]-6.2
            else: need[a] = np.maximum(need[a], y[k[m]]+7.2); over[a] = True
# the ends of interstates
fix = {}
for n, Tp, h in TERM:
    c, y, *_ = LINE[n]; e = y[0] if np.linalg.norm(c[0]-Tp) < np.linalg.norm(c[-1]-Tp) else y[-1]; q = TA.query(Tp)[1]; fix[int(q)] = float(e)
seg = np.array([(a+i, a+i+1) for a, b in zip(n0[:-1], n0[1:]) for i in range(b-a-1)]); ds = np.maximum(np.linalg.norm(ALL[seg[:, 1]]-ALL[seg[:, 0]], axis=1), .5)
tri = np.array([(a+i, a+i+1, a+i+2) for a, b in zip(n0[:-1], n0[1:]) for i in range(b-a-2)]); lam = np.vectorize(LAM.get)(cls).astype(float); gmax = np.vectorize(GM.get)(cls).astype(float)
wl = np.zeros(len(ALL)); np.add.at(wl, seg[:, 0], ds/2); np.add.at(wl, seg[:, 1], ds/2)
rank = np.vectorize({'state': 3, 'arterial': 2, 'street': 1}.get)(cls)
# level pieces at the crossings: the lesser road gives way more
jseg = J[seg[:, 0]] | J[seg[:, 1]]; g_rank = np.zeros(len(ALL)); np.maximum.at(g_rank, grp, rank); top = g_rank[grp]; jr = np.where(J[seg[:, 0]], top[seg[:, 0]]-rank[seg[:, 0]], top[seg[:, 1]]-rank[seg[:, 1]]); LF = np.where(jseg, np.where(jr > 0, 75., 42.), 0)
rows = []
def eq(cols, vals, rhs, w): rows.append((cols, vals, rhs, w))
def assemble(extra):
    R_, C_, V_, B_ = [], [], [], []; k = 0
    for cols, vals, rhs, w in rows+extra:
        m = len(rhs); sw = np.sqrt(w)
        for q in range(cols.shape[1]): R_.append(np.arange(k, k+m)); C_.append(var[cols[:, q]]); V_.append(vals[:, q]*sw)
        B_.append(rhs*sw); k += m
    A = sp.csr_matrix((np.concatenate(V_), (np.concatenate(R_), np.concatenate(C_))), shape=(k, NV)); return A, np.concatenate(B_)
one = np.arange(len(ALL))[:, None]
eq(one, np.ones((len(ALL), 1)), gsm, np.where(wet | over, 0, wl)+1e-6)
d1, d2 = np.linalg.norm(ALL[tri[:, 1]]-ALL[tri[:, 0]], axis=1).clip(.5), np.linalg.norm(ALL[tri[:, 2]]-ALL[tri[:, 1]], axis=1).clip(.5); dm = (d1+d2)/2
eq(tri, np.stack([1/d1/dm, -(1/d1+1/d2)/dm, 1/d2/dm], 1), np.zeros(len(tri)), lam[tri[:, 1]]**4*dm)
sv = np.stack([-1/ds, 1/ds], 1); eq(seg, sv, np.zeros(len(seg)), LF**2*ds)
for k, v in fix.items(): eq(np.array([[k]]), np.ones((1, 1)), np.array([v]), np.array([1e5]))
y = gsm.copy()
for it in range(14):
    ex = []; g = (y[seg[:, 1]]-y[seg[:, 0]])/ds; gm = gmax[seg[:, 0]]; m = np.abs(g) > gm*.97
    if m.any(): ex.append((seg[m], sv[m], np.sign(g[m])*gm[m], (130.*(1+it/3))**2*ds[m]))
    clear = np.where(wet, 5.5, -1e9); lo = np.maximum(need, clear); lo = np.maximum(lo, .9); m = (y < lo+.05); 
    if m.any(): ex.append((one[m], np.ones((m.sum(), 1)), lo[m]+.1, np.full(m.sum(), 4000.)))
    m = y > cap-.05
    if m.any(): ex.append((one[m], np.ones((m.sum(), 1)), cap[m]-.1, np.full(m.sum(), 4000.)))
    A, b = assemble(ex); x = spl.spsolve((A.T@A).tocsc(), A.T@b); y = x[var]
g = np.abs(y[seg[:, 1]]-y[seg[:, 0]])/ds
print('heights fitted, %.0f s' % (time.time()-T0))
for c in ('state', 'arterial', 'street'): m = cls[seg[:, 0]] == c; print('  %-8s steepest %.1f%%, 99%% %.1f%%, 95%% %.1f%%; cut 99%% %.1f m, fill 99%% %.1f m' % (c, 100*g[m].max(), 100*np.percentile(g[m], 99), 100*np.percentile(g[m], 95), np.percentile((ground-y)[(cls == c) & ~wet], 99), np.percentile((y-ground)[(cls == c) & ~wet & ~over], 99)))
kink = np.abs((y[tri[:, 2]]-y[tri[:, 1]])/d2-(y[tri[:, 1]]-y[tri[:, 0]])/d1); print('  change of grade from piece to piece: 99%% %.2f%%, worst %.2f%%' % (100*np.percentile(kink, 99), 100*kink.max()))

# ------------------------------------------------------------------ all roads together
ROADS = []
def put(name, cls_, xz, y, bridge, tunnel, zone=5, town='', jn=None, divided=False):
    c = CLASS[cls_]; ROADS.append(dict(name=name, cls=cls_, xz=xz, y=y, bridge=bridge, tunnel=tunnel, width=c['width'], bwidth=c['bwidth'], blend=c['blend'], divided=divided, zone=zone, town=town, jn=jn, carve_hw=(6+c['width']+2*c['bwidth'])/2+1 if divided else c['width']/2+c['bwidth']+1.2))
grow = lambda b: b | np.r_[b[1:], False] | np.r_[False, b[:-1]]
for n, (c, yy, br, tu) in LINE.items():
    w = CLASS['interstate']['width']; o = 3+w/2
    for off, rev in ((-o, 1), (o, -1)): put(n, 'interstate', offset(c, off)[::rev], yy[::rev].copy(), br[::rev].copy(), tu[::rev].copy(), divided=True)
for k, r in enumerate(RD):
    a, b = n0[k], n0[k+1]; yy = y[a:b]; gg = ground[a:b]; br = wet[a:b] | (over[a:b] & (yy-gg > 2.5)) | (yy-gg > 9.5); put(r['name'], r['cls'], r['xz'], yy.copy(), grow(br), np.zeros(b-a, bool), r['zone'], r['town'], r['jn'])
def yline(n, p): c, yy, *_ = LINE[n]; G = LineString(c); s = arclen(c); from shapely.geometry import Point as Pt; return np.interp([G.project(Pt(q)) for q in p], s, yy)
HA = np.vstack([v[0] for v in LINE.values()]); HY = np.concatenate([v[1] for v in LINE.values()]); HK = KD(HA); HI = np.concatenate([np.full(len(v[0]), i) for i, v in enumerate(LINE.values())])
def smooth_ramp(p, y0):
    """The old interchange ramps had steps in their height: fit a flowing one that starts and ends level with the roads it joins."""
    n = len(p); d = np.linalg.norm(np.diff(p, axis=0), axis=1).clip(.5); D2 = np.zeros((n-2, n)); 
    for i in range(n-2): D2[i, i:i+3] = 1/d[i], -(1/d[i]+1/d[i+1]), 1/d[i+1]
    w = np.full(n, .02); t = cv2.GaussianBlur(y0.astype(np.float32).reshape(-1, 1), (1, 0), sigmaX=1, sigmaY=5, borderType=cv2.BORDER_REPLICATE).ravel().astype(float); lo = np.full(n, -1e9)
    hd, hk = HK.query(p, 2); s = arclen(p)
    for e, k in ((0, slice(0, 4)), (-1, slice(-4, None))):
        q = p[e]; dd = np.linalg.norm(HA-q, axis=1); i = np.argmin(dd+np.abs(HY-y0[e])*2); 
        if dd[i] < 40: t[k] = HY[i]; w[k] = 60.
    for i in range(n):                                 # over a highway: stay up
        for dq, kq in zip(HK.query(p[i], 6)[0], HK.query(p[i], 6)[1]):
            if dq < 13 and min(s[i], s[-1]-s[i]) > 60 and y0[i] > HY[kq]+3.2: lo[i] = max(lo[i], HY[kq]+6.4)
    y = t.copy()
    for _ in range(12):
        m = y < lo; A = np.vstack([D2*55**2/8, np.diag(np.sqrt(w)), np.diag(np.where(m, 20., 0))]); b = np.r_[np.zeros(n-2), np.sqrt(w)*t, np.where(m, 20.*(lo+.05), 0)]; y = np.linalg.lstsq(A, b, rcond=None)[0]
    return y
for r in SYSR:
    y0 = r['y'].copy(); r['y'] = smooth_ramp(r['xz'], y0); d = np.linalg.norm(np.diff(r['xz'], axis=0), axis=1).clip(.5); gg = hsample(r['xz']); hd = HK.query(r['xz'])
    print('  %-15s steepest %.1f%% (was %.0f%%), moved up to %.1f m' % (r['name'], 100*np.abs(np.diff(r['y'])/d).max(), 100*np.abs(np.diff(y0)/d).max(), np.abs(r['y']-y0).max()))
    put(r['name'], 'ramp', r['xz'], r['y'], grow((gg < .5) | (r['y']-gg > 10) | ((hd[0] < 15) & (r['y']-HY[hd[1]] > 4))), np.zeros(len(r['xz']), bool))
for r in RAMPS:
    s = arclen(r['xz']); i0 = int(np.argmin(np.abs(s-100))); yT = y[TA.query(r['pT'])[1]]; yy = yline(r['hw'], r['xz']); y0 = yy[i0]; L_ = s[-1]-s[i0]; q = np.clip(s-s[i0], 0, None)
    m0 = (yy[i0]-yy[max(i0-6, 0)])/max(s[i0]-s[max(i0-6, 0)], 1); m1 = m0+(yT-y0-m0*L_)/(L_-55); e = y0+m0*q+(m1-m0)*np.where(q < 110, q*q/220, q-55); r['y'] = np.where(s < s[i0], yy, e); gg = hsample(r['xz']); put(r['name'], 'ramp', r['xz'], r['y'], grow((gg < .5) | (r['y']-gg > 10)), np.zeros(len(s), bool))
for r in ENDS:
    n = r['name'].split()[0]; s = arclen(r['xz']); yT = y[TA.query(TERM[r['term']][1])[1]]; e = r['y0']+(yT-r['y0'])*s/s[-1]; put(n+' end', 'ramp', r['xz'], e, grow(hsample(r['xz']) < .5), np.zeros(len(s), bool))
print(len(ROADS), 'roads, %.0f km, %d points; steepest exit ramp %.1f%%' % (sum(arclen(r['xz'])[-1] for r in ROADS)/1000, sum(len(r['xz']) for r in ROADS), 100*max(np.abs(np.gradient(r['y'])/8).max() for r in RAMPS)))

# ------------------------------------------------------------------ the ground
order = {'street': 0, 'arterial': 1, 'state': 2, 'interstate': 3, 'ramp': 4}; segs = []
for r in sorted(ROADS, key=lambda r: order[r['cls']]):
    p, yy, br, tu = r['xz'], r['y'], r['bridge'], r['tunnel']
    for i in range(len(p)-1): segs.append([p[i, 0], p[i, 1], yy[i]-.02, p[i+1, 0], p[i+1, 1], yy[i+1]-.02, r['carve_hw'], r['blend'], 2.0 if (tu[i] or tu[i+1]) else float(br[i] or br[i+1])])
np.array(segs, np.float32).tofile('segs.f32'); H0.astype(np.float32).tofile('hcarve.f32'); subprocess.run(['./carve', str(N), str(W), 'hcarve.f32', 'segs.f32', str(len(segs)), 'roadmask.u8'], check=True)
HF = np.fromfile('hcarve.f32', np.float32).reshape(N, N); np.save('height_roads.npy', HF); np.save('roadmask.npy', np.fromfile('roadmask.u8', np.uint8).reshape(N, N))

# ------------------------------------------------------------------ files. Roads that cross lie a finger's width apart, so nothing flickers: the bigger one on top
LIFT = {'street': .0, 'arterial': .030, 'state': .045, 'interstate': .0, 'ramp': .015}; out = ['// Rig It world roads, generated by net5.py and finish5.py', '']
for r in ROADS:
    p, yy = r['xz'], r['y']; gf = HF[np.clip((p[:, 1]/px+.5).astype(int), 0, N-1), np.clip((p[:, 0]/px+.5).astype(int), 0, N-1)]; br = (r['bridge'] | (yy-gf > 3.0)) & ~r['tunnel']; br = br | np.r_[br[1:], False] | np.r_[False, br[:-1]]
    a_ = np.zeros_like(p); a_[1:-1] = p[2:]-p[:-2]; a_[0] = p[1]-p[0]; a_[-1] = p[-1]-p[-2]; east = abs(p[-1, 0]-p[0, 0]) > abs(p[-1, 1]-p[0, 1]); li = LIFT[r['cls']]+(.012 if east else 0)
    out += ['begin_procedural_roads', '  smoothing_num_splits 0', '  collision_enabled true']
    for i in range(len(p)):
        yaw = math.degrees(math.atan2(-a_[i, 1], a_[i, 0])); tail = '0.6, 0.9' if False else None
        if r['tunnel'][i]: out.append('  %.2f, %.2f, %.2f, 0, %.2f, 0, %.1f, %.1f, %.2f, both' % (p[i, 0], yy[i]+.05, p[i, 1], yaw, r['width'], .6, .9))
        else: out.append('  %.2f, %.3f, %.2f, 0, %.2f, 0, %.1f, %.1f, %.2f, %s' % (p[i, 0], yy[i]+.05+li, p[i, 1], yaw, r['width'], r['bwidth'], .6, 'bridge' if br[i] else 'flat'))
    out.append('end_procedural_roads')
open('roads.tobj', 'w').write('\n'.join(out)+'\n')
json.dump([dict(name=r['name'], cls=r['cls'], xz=np.round(r['xz'], 1).tolist(), divided=r['divided'], zone=int(r['zone']), town=r['town']) for r in ROADS], open('roads.json', 'w')); json.dump(EXITS, open('exits.json', 'w'))
pickle.dump([{k: r[k] for k in ('name', 'cls', 'xz', 'y', 'width', 'bwidth', 'zone', 'town', 'bridge', 'jn')} for r in ROADS], open('roads5.pkl', 'wb'))
bores = []
for r in ROADS:
    i = np.flatnonzero(r['tunnel'])
    for run in np.split(i, np.flatnonzero(np.diff(i) > 1)+1) if len(i) else []: a, b = max(run[0]-1, 0), min(run[-1]+1, len(r['xz'])-1); bores.append(dict(name=r['name'], width=r['width'], xz=np.round(r['xz'][a:b+1], 2).tolist(), y=np.round(r['y'][a:b+1], 3).tolist()))
json.dump(bores, open('tunnels.json', 'w')); print(len(bores), 'tunnel bores; done in %.0f s' % (time.time()-T0))
