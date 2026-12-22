"""Takes the loop and the hairpin out of I-95 between Northshore and Harbor City without touching the rest of the map.
roads.py picks different curves every time it runs, so this edits its results instead: roads.json, roads.tobj, exits.json,
height_roads.npy and roadmask.npy. Only roads near the change get new heights, everything else keeps its exact lines.
Run once in the world work folder after roads.py, stations.py, sites.py and tunnels.py; then textures, buildings, forests, pack."""
import os, shutil, subprocess, json
for f in ('roads.json', 'roads.tobj', 'exits.json', 'height_roads.npy', 'roadmask.npy'):
    if not os.path.exists('base_'+f): shutil.copy(f, 'base_'+f)
exec(open('roads.py').read().split('# ---- interstates')[0])                 # its tools: profile, overpass_reqs, add ...
from scipy.spatial import cKDTree as KD

# ------------------------------------------------------------------ the network as it was built
names = json.load(open('base_roads.json')); blocks = []; cur = None; txt = []
for l in open('base_roads.tobj'):
    s = l.strip()
    if s.startswith('begin_proc'): cur = []; raw = [l.rstrip('\n')]
    elif s.startswith('end_proc'): raw.append(l.rstrip('\n')); blocks.append((np.array([[float(v) for v in q[:3]] for q in cur]), [q[9].strip() for q in cur], raw)); cur = None
    elif cur is not None:
        raw.append(l.rstrip('\n'))
        if s.count(',') == 9: cur.append(s.split(','))
def shrink(b): return b & np.r_[b[1:], True] & np.r_[True, b[:-1]]
OLD = []
for n, (P, T, raw) in zip(names, blocks):
    c = CLASS[n['cls']]; T = np.array(T)
    OLD.append(dict(name=n['name'], cls=n['cls'], divided=n['divided'], xz=P[:, [0, 2]], y=P[:, 1]-.05, bridge=shrink(T == 'bridge'), tunnel=T == 'both', width=c['width'], bwidth=c['bwidth'], blend=c['blend'],
                    carve_hw=(6+c['width']+2*c['bwidth'])/2+1 if n['divided'] else c['width']/2+c['bwidth']+1, text=raw))
i95 = [r for r in OLD if r['name'] == 'I-95']; A, B = i95[0], i95[1]
C = (A['xz']+B['xz'][::-1])/2; Y = (A['y']+B['y'][::-1])/2; Br = A['bridge'] | B['bridge'][::-1]

# ------------------------------------------------------------------ the new line: straight on past the loop, straight down into Harbor City
I0, I1, J1 = 172, 772, 806                          # leave the old line, meet it again, heights agree again
ctl = np.vstack([C[[140, 158, I0]], [(27050, 11700), (27072, 12300), (27110, 13100), (27155, 14000), (27195, 14850)], C[[I1, 786, 800]]])
s_ = spline(ctl/W, 25); a = np.argmin(np.linalg.norm(s_-C[I0], axis=1)); b = np.argmin(np.linalg.norm(s_-C[I1], axis=1))
new = resample(np.vstack([C[I0:I0+1], s_[a+1:b], C[I1:I1+1]]), 25); line = np.vstack([C[:I0], new, C[I1+1:]]); n0, n1 = I0, I0+len(new)-1; m1 = n1+(J1-I1)
sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]; gl = hsample(line)
lo, hi = n0-60, m1+60; STEP_OF[id(line)] = 25; yy, _ = profile(line[lo:hi], 'interstate', 25); y = np.r_[Y[:n0], np.zeros(n1+1-n0), Y[I1+1:]]; y[lo:hi] = yy
g = .065                                             # nowhere steeper than this; the ends keep their old height
ex = int(np.argmin(np.linalg.norm(line-[27068, 12085], axis=1))); ye = min(gl[ex]-14, Y[I0-1]+g*(sl[ex]-sl[n0-1]))
ds = sl-sl[ex]; hold = np.where(ds < 0, ye-.01*ds, ye-.05*np.minimum(ds, 520)); rng_ = (np.arange(len(y)) >= n0) & (np.arange(len(y)) < m1); out_ = g*np.maximum(np.abs(ds)-520, 0)
y = np.where(rng_, np.clip(y, hold-out_, np.where(np.abs(ds) <= 520, hold, 1e9)), y)      # level through the exit, the ramps need it
for i in range(len(y)):
    if n0 <= i < m1: y[i] = np.clip(y[i], Y[I0-1]-g*(sl[i]-sl[n0-1]), Y[I0-1]+g*(sl[i]-sl[n0-1])); y[i] = np.clip(y[i], Y[J1]-g*(sl[m1]-sl[i]), Y[J1]+g*(sl[m1]-sl[i]))
y[:n0] = Y[:n0]; y[m1:] = Y[J1:]
k = np.exp(-np.linspace(-2, 2, 17)**2); k /= k.sum(); ys = np.convolve(np.pad(y, 8, 'edge'), k, 'valid'); w_ = np.clip(np.minimum(np.arange(len(y))-n0, m1-np.arange(len(y)))/8, 0, 1); y = y*(1-w_)+ys*w_
br = np.r_[Br[:n0], np.zeros(n1+1-n0, bool), Br[I1+1:]]; z = np.arange(len(y)); br[(z >= n0) & (z < m1)] = ((y-gl > 10) | (gl < .5))[(z >= n0) & (z < m1)]; br = br | np.r_[br[1:], False] | np.r_[False, br[:-1]]
print('I-95: %.1f km instead of %.1f; new part up to %.1f%% grade, %.0f m of viaduct, deepest cut %.0f m, highest %.0f m over the land' % (sl[-1]/1000, np.linalg.norm(np.diff(C, axis=0), axis=1).sum()/1000,
      100*np.abs(np.diff(y)/np.diff(sl))[n0:m1].max(), 25*br[n0:m1].sum(), (gl-y)[n0:m1].max(), (y-gl)[n0:m1].max()))

# ------------------------------------------------------------------ what has to go or change
gone = C[I0:J1]; EX = json.load(open('base_exits.json')); drop = [e for e in EX if e['road'] == 'I-95' and np.linalg.norm(gone-[e['x'], e['z']], axis=1).min() < 30]
print('exits on the old part:', [(e['town'], round(e['x']), round(e['z'])) for e in drop])
CENTER.clear()
for nm in ('I-195', 'I-80', 'I-75'):
    q = [r for r in OLD if r['name'] == nm]; CENTER[nm] = ((q[0]['xz']+q[1]['xz'][::-1])/2, (q[0]['y']+q[1]['y'][::-1])/2)
CENTER['I-95'] = (line, y)
both = KD(np.vstack([gone, line[n0:m1]])); nt = KD(line[n0:m1]); tl = np.gradient(line[n0:m1], axis=0); tl /= np.linalg.norm(tl, axis=1)[:, None]
keep, redo = [], []
for r in OLD:
    if r['name'] == 'I-95': continue
    d, _ = both.query(r['xz'])
    if r['cls'] == 'ramp':
        if r['name'] == 'I-95 exit ramp' and any(min(np.linalg.norm(r['xz'][k]-[e['x'], e['z']]) for k in (0, -1)) < 160 for e in drop): continue
    elif 'exit' in r['name'] and any(np.linalg.norm(r['xz']-[e['x'], e['z']], axis=1).min() < 40 for e in drop): print('  removed', r['name']); continue
    elif r['cls'] in ('street', 'arterial', 'state') and d.min() < 520:
        # streets that would lie under the new lanes, running the same way, end where it begins
        t = np.gradient(r['xz'], axis=0); t /= np.linalg.norm(t, axis=1)[:, None]+1e-9; dn, kn = nt.query(r['xz']); under = (dn < 34) & (np.abs((t*tl[kn]).sum(1)) > .8)
        idx = np.flatnonzero(~under)
        for run in (np.split(idx, np.flatnonzero(np.diff(idx) > 1)+1) if len(idx) else []):
            if len(run) >= 4: redo.append(dict(r, xz=r['xz'][run], text=None, was=r['y'][run], wasbr=r['bridge'][run]))
        if under.any(): print('  %s: %d m under the new road taken out' % (r['name'], 20*under.sum()))
        continue
    keep.append(r)
print(len(keep), 'roads kept as they are,', len(redo), 'nearby ones refitted')
# heights for the nearby ones: the same rules as in roads.py
G = cv2.GaussianBlur(np.maximum(H0, .6).astype(np.float32), (0, 0), 10); H0s = H0; 
for r in redo:
    step = np.median(np.linalg.norm(np.diff(r['xz'], axis=0), axis=1)); yy, bb = profile(r['xz'], r['cls'], step); g0 = hsample(r['xz']); yy, held = apply_req(r['xz'], yy, g0, overpass_reqs(r['xz']), CLASS[r['cls']]['grade']*.7); bb = bb | (held & (yy-g0 > 2.5))
    if r['cls'] != 'state':
        H0 = G; gs = hsample(r['xz']); H0 = H0s; yg = np.maximum(np.clip(gs, g0-2.5, g0+2.5), .6)
        if bb.any(): q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(r['xz'], axis=0), axis=1))]; near = np.abs(q[:, None]-q[bb][None]).min(1) < 250; yg = np.where(near, np.maximum(yg, yy), yg)
        yy = yg
    far = np.clip((both.query(r['xz'])[0]-520)/320, 0, 1); far = far*0 if (np.abs(r['was']-yy)[far > 0] > 2.5).any() else far; yy = far*r['was']+(1-far)*yy; bb = np.where(far >= 1, r['wasbr'], bb); r['far'] = far      # away from the change nothing moves
    r['y'], r['bridge'], r['tunnel'] = yy.astype(float), bb, np.zeros(len(yy), bool)
ROADS = keep+redo

# ------------------------------------------------------------------ a new exit where the first of the dropped ones was
def bez(p0, c, p2, n): t = np.linspace(0, 1, n)[:, None]; return (1-t)**2*p0+2*(1-t)*t*c+t**2*p2
EXN = [e for e in EX if e not in drop]; made = []
def make_exit(at, town):
    i = int(np.argmin(np.linalg.norm(line-at, axis=1))); best = None
    for r in ROADS:                                  # the nearest road that crosses here
        if r['cls'] not in ('arterial', 'state', 'street') or len(r['xz']) < 12: continue
        d, kk = KD(line).query(r['xz']); m = int(np.argmin(d))
        if d[m] < 14 and abs(sl[kk[m]]-sl[i]) < 700 and 5 < m < len(r['xz'])-6:
            sc = abs(sl[kk[m]]-sl[i])+(0 if r['cls'] != 'street' else 250)
            if best is None or sc < best[0]: best = (sc, kk[m], r)
    if best is None: print('  no crossing road near', at); return
    _, i, cross = best; Cx = line[i]; a_ = line[i+2]-line[i-2]; a_ /= np.linalg.norm(a_); nrm = np.array([-a_[1], a_[0]]); T = np.gradient(line, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; NL = np.stack([-T[:, 1], T[:, 0]], 1)
    def on(ds, off): k = int(np.searchsorted(sl, sl[i]+ds)); return line[k]+NL[k]*off, y[k]
    for sg in (-1, 1):
        for eps in (-1, 1):
            kT = np.argmin(np.linalg.norm(cross['xz']-(Cx+sg*nrm*55+eps*a_*8), axis=1)); pT, yT = cross['xz'][kT], cross['y'][kT]
            tp = [on(eps*q, sg*(9.0+3.5*(480-q)/100)) for q in np.linspace(480, 380, 6)]; p0, y0 = on(eps*380, sg*12.5); pc, _ = on(eps*130, sg*32); cv = bez(p0, pc, pT, 40)
            path = np.vstack([np.array([q for q, _ in tp]), cv[1:]]); fx = np.r_[[q for _, q in tp], np.linspace(y0, yT, len(cv)-1)]; arc_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; fx[6:] = y0+(yT-y0)*(arc_[6:]-arc_[5])/(arc_[-1]-arc_[5]); path = resample(path, 8); yy = np.interp(np.linspace(0, arc_[-1], len(path)), arc_, fx); g0 = hsample(path)
            bb = (yy-g0 > 10) | (g0 < .5); c = CLASS['ramp']; made.append(dict(name='I-95 exit ramp', cls='ramp', divided=False, xz=path, y=yy, bridge=bb, tunnel=np.zeros(len(path), bool), width=c['width'], bwidth=c['bwidth'], blend=c['blend'], carve_hw=c['width']/2+c['bwidth']+1, text=None))
            print('    ramp %.0f m, %.1f%%' % (8*len(path), 100*np.abs(np.gradient(yy)/8).max()))
    EXN.append(dict(road='I-95', x=float(Cx[0]), z=float(Cx[1]), town=town, connectors=[])); print('  exit on', cross['name'], 'at', Cx.round())
make_exit(np.array([27068, 12085]), 'Harbor City')
if made:                                             # side streets give way to the ramps
    rt = KD(np.vstack([r['xz'][:-6] for r in made])); out = []
    for r in ROADS:
        if r['cls'] != 'street' or 'was' not in r or rt.query(r['xz'])[0].min() > 20: out.append(r); continue
        ok = rt.query(r['xz'])[0] > 20; idx = np.flatnonzero(ok); print('  %s: %d points cut for a ramp' % (r['name'], (~ok).sum()))
        for run in (np.split(idx, np.flatnonzero(np.diff(idx) > 1)+1) if len(idx) else []):
            if len(run) >= 4: out.append({k: (v[run] if isinstance(v, np.ndarray) else v) for k, v in r.items()})
    ROADS = out
ROADS += made
c = CLASS['interstate']; HWY = []
for off, rev in ((-(3+c['width']/2), 1), (3+c['width']/2, -1)):
    p = offset(line, off)[::rev]; HWY.append(dict(name='I-95', cls='interstate', divided=True, xz=p, y=y[::rev].copy(), bridge=br[::rev].copy(), tunnel=np.zeros(len(p), bool), width=c['width'], bwidth=c['bwidth'], blend=c['blend'], carve_hw=(6+c['width']+2*c['bwidth'])/2+1, text=None))
ROADS = HWY+ROADS

# ------------------------------------------------------------------ junctions: refitted roads meet their neighbours at one height
allp = np.concatenate([r['xz'] for r in ROADS]); rid = np.concatenate([np.full(len(r['xz']), k) for k, r in enumerate(ROADS)]); st = np.r_[0, np.cumsum([len(r['xz']) for r in ROADS])]; free = np.concatenate([r['far'] < 1 if 'was' in r else np.zeros(len(r['xz']), bool) for r in ROADS]); brg = np.concatenate([r['bridge'] | r['tunnel'] for r in ROADS])
pairs = KD(allp).query_pairs(22.0, output_type='ndarray'); pairs = pairs[(rid[pairs[:, 0]] != rid[pairs[:, 1]]) & ~brg[pairs[:, 0]] & ~brg[pairs[:, 1]] & (free[pairs[:, 0]] | free[pairs[:, 1]])]
Yv = np.concatenate([r['y'] for r in ROADS]); pairs = pairs[np.abs(Yv[pairs[:, 0]]-Yv[pairs[:, 1]]) < 8]; wt = np.where(free, 1., 400.)*np.concatenate([np.full(len(r['xz']), {'street': 1., 'arterial': 3., 'state': 10.}.get(r['cls'], 200.)) for r in ROADS])
for it in range(12):
    acc = Yv*wt; cnt = wt.copy(); np.add.at(acc, pairs[:, 0], Yv[pairs[:, 1]]*wt[pairs[:, 1]]); np.add.at(cnt, pairs[:, 0], wt[pairs[:, 1]]); np.add.at(acc, pairs[:, 1], Yv[pairs[:, 0]]*wt[pairs[:, 0]]); np.add.at(cnt, pairs[:, 1], wt[pairs[:, 0]]); Yn = np.where(free, acc/cnt, Yv)
    for k, r in enumerate(ROADS):
        if 'was' not in r: continue
        q = Yn[st[k]:st[k+1]].copy(); dg = CLASS[r['cls']]['grade']*1.2*np.r_[np.linalg.norm(np.diff(r['xz'], axis=0), axis=1), 1]
        for i in range(1, len(q)): q[i] = np.clip(q[i], q[i-1]-dg[i-1], q[i-1]+dg[i-1])
        for i in range(len(q)-2, -1, -1): q[i] = np.clip(q[i], q[i+1]-dg[i], q[i+1]+dg[i])
        Yn[st[k]:st[k+1]] = np.where(r['bridge'] | (r['far'] >= 1), r['y'], q)
    Yv = Yn
for k, r in enumerate(ROADS):
    if 'was' in r: r['y'] = Yv[st[k]:st[k+1]]
out = []; lost = 0                                    # hillside streets too steep to follow the ground just end there
for r in ROADS:
    if 'was' not in r or r['cls'] != 'street': out.append(r); continue
    ok = (np.abs(r['y']-hsample(r['xz'])) < 4.5) | r['bridge']; lost += int((~ok).sum()); idx = np.flatnonzero(ok)
    for run in (np.split(idx, np.flatnonzero(np.diff(idx) > 1)+1) if len(idx) else []):
        if len(run) >= 4: out.append({k: (v[run] if isinstance(v, np.ndarray) else v) for k, v in r.items()})
print('hillside street points dropped:', lost)
dz = np.abs(Yv[pairs[:, 0]]-Yv[pairs[:, 1]]); print('junctions before that: %d contacts, 99%% within %.2f m, worst %.2f m' % (len(dz), np.percentile(dz, 99), dz.max()))
for q in np.argsort(-dz)[:400:40]: a_, b_ = pairs[q]; print('   %.1f m: %s / %s at %s' % (dz[q], ROADS[rid[a_]]['name'], ROADS[rid[b_]]['name'], allp[a_].round()))

ROADS = out
# ------------------------------------------------------------------ the ground: carve the old and the new network, take over only the difference
def carve(R, tag):
    order = {'street': 0, 'arterial': 1, 'state': 2, 'interstate': 3, 'ramp': 4}; S_ = []
    for r in sorted(R, key=lambda r: order[r['cls']]):
        p, yy, bb, tu = r['xz'], r['y'], r['bridge'], r['tunnel']
        for i in range(len(p)-1): S_.append([p[i, 0], p[i, 1], yy[i], p[i+1, 0], p[i+1, 1], yy[i+1], r['carve_hw'], r['blend'], 2.0 if (tu[i] or tu[i+1]) else float(bb[i] or bb[i+1])])
    np.array(S_, np.float32).tofile('segs.f32'); H0.astype(np.float32).tofile(tag+'.f32'); subprocess.run(['./carve', str(N), str(W), tag+'.f32', 'segs.f32', str(len(S_)), tag+'.u8'], check=True)
    h, m = np.fromfile(tag+'.f32', np.float32).reshape(N, N), np.fromfile(tag+'.u8', np.uint8).reshape(N, N); os.remove(tag+'.f32'); os.remove(tag+'.u8'); return h, m
hO, mO = carve(OLD, 'cv_old'); hN, mN = carve(ROADS, 'cv_new'); HB, MB = np.load('base_height_roads.npy'), np.load('base_roadmask.npy')
print('check: carving the old network again differs from the built map by %.3f m (99.9%%) near the change' % np.percentile(np.abs(hO-HB)[1100:2050, 2950:3500], 99.9))
dif = np.abs(hN-hO) > .02; HF = np.where(dif, hN, HB).astype(np.float32); MF = np.where(mN != mO, mN, MB).astype(np.uint8); ji = np.argwhere(dif); print('ground changed in x %.0f..%.0f z %.0f..%.0f' % (ji[:, 1].min()*8, ji[:, 1].max()*8, ji[:, 0].min()*8, ji[:, 0].max()*8))
for f in ('stations.json', 'sites.json'):
    for s in json.load(open(f)):
        j, i = int(s['z']/8+.5), int(s['x']/8+.5)
        if dif[j-5:j+6, i-5:i+6].any(): print('  !! ground changed under', s.get('kind', 'gas station'), s['town'], round(s['x']), round(s['z']), 'by %.2f m' % np.abs(hN-hO)[j-5:j+6, i-5:i+6].max())
np.save('height_roads.npy', HF); np.save('roadmask.npy', MF)

# ------------------------------------------------------------------ files
def block(r):
    if r.get('text'): return r['text']
    p, yy = r['xz'], r['y']; gf = HF[np.clip((p[:, 1]/8+.5).astype(int), 0, N-1), np.clip((p[:, 0]/8+.5).astype(int), 0, N-1)]; bb = (r['bridge'] | (yy-gf > 3.0)) & ~r['tunnel']; bb = bb | np.r_[bb[1:], False] | np.r_[False, bb[:-1]]; o = ['begin_procedural_roads', '  smoothing_num_splits 0', '  collision_enabled true']
    for i in range(len(p)):
        a_ = p[min(i+1, len(p)-1)]-p[max(i-1, 0)]; o.append('  %.2f, %.2f, %.2f, 0, %.2f, 0, %.1f, %.1f, %.2f, %s' % (p[i, 0], yy[i]+.05, p[i, 1], math.degrees(math.atan2(-a_[1], a_[0])), r['width'], r['bwidth'], .6, 'bridge' if bb[i] else 'flat'))
    return o+['end_procedural_roads']
open('roads.tobj', 'w').write('\n'.join(['// Rig It world roads, generated by roads.py', '']+[l for r in ROADS for l in block(r)])+'\n')
json.dump([dict(name=r['name'], cls=r['cls'], xz=np.round(r['xz'], 1).tolist(), divided=r['divided']) for r in ROADS], open('roads.json', 'w')); json.dump(EXN, open('exits.json', 'w'))
