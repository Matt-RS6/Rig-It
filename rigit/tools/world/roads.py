"""Builds the road network: dense 3D polylines with heights, bridges, carved terrain, and the .tobj road section."""
import numpy as np, math, json, subprocess, cv2
from common import *
H0 = np.load('height.npy'); px = W/(N-1)

def hsample(xz):
    p = xz/px; i = np.clip(p[:,0], 0, N-1.001); j = np.clip(p[:,1], 0, N-1.001)
    i0 = i.astype(int); j0 = j.astype(int); fi = i-i0; fj = j-j0
    return (H0[j0,i0]*(1-fi)*(1-fj)+H0[j0,i0+1]*fi*(1-fj)+H0[j0+1,i0]*(1-fi)*fj+H0[j0+1,i0+1]*fi*fj)

def resample(xz, step):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xz, axis=0), axis=1))]
    n = max(2, int(d[-1]/step)+1); t = np.linspace(0, d[-1], n)
    return np.stack([np.interp(t, d, xz[:,0]), np.interp(t, d, xz[:,1])], 1)

def offset(xz, off):
    t = np.gradient(xz, axis=0); t /= np.linalg.norm(t, axis=1)[:,None]+1e-9
    n = np.stack([-t[:,1], t[:,0]], 1)
    return xz + n*off

CLASS = {   # lane width set, carriageway width, shoulder, smoothing (m), max grade, bridge clearance
    'interstate': dict(width=8.0, bwidth=1.6, smooth=260, grade=0.06, clear=8.0, blend=28),
    'state':      dict(width=7.4, bwidth=1.2, smooth=140, grade=0.10, clear=6.0, blend=18),
    'arterial':   dict(width=11., bwidth=1.0, smooth=90,  grade=0.08, clear=6.0, blend=10),
    'street':     dict(width=7.4, bwidth=0.8, smooth=60,  grade=0.10, clear=5.0, blend=6),
}

def profile(xz, cls, step):
    c = CLASS[cls]; g = hsample(xz); water = g < 0.5
    k = max(1, int(c['smooth']/step))
    y = cv2.GaussianBlur(np.maximum(g, 0.6).astype(np.float32).reshape(-1,1), (1, 0), sigmaX=1, sigmaY=k, borderType=cv2.BORDER_REPLICATE).ravel() if len(g) > 3 else np.maximum(g, .6)
    # bridges: clearance over water, ramped at the max grade
    req = np.where(water, c['clear'], -1e9).astype(np.float64)
    dg = c['grade']*step
    for i in range(1, len(req)): req[i] = max(req[i], req[i-1]-dg)
    for i in range(len(req)-2, -1, -1): req[i] = max(req[i], req[i+1]-dg)
    y = np.maximum(y, req)
    # never dig more than a few metres below or float far above the ground (except bridges)
    y = np.where(water, y, np.clip(y, g-6, g+6))
    # grade limit
    for _ in range(3):
        for i in range(1, len(y)): y[i] = np.clip(y[i], y[i-1]-dg, y[i-1]+dg)
        for i in range(len(y)-2, -1, -1): y[i] = np.clip(y[i], y[i+1]-dg, y[i+1]+dg)
    bridge = (y - g > 2.5) | water
    return y, bridge

def split_on_water(xz, max_bridge):
    """Cut a polyline where it would need a bridge longer than max_bridge metres (lakes, ocean)."""
    g = hsample(xz); w = g < 0.5; parts = []; cur = []; run = []
    for i in range(len(xz)):
        if w[i]: run.append(i); continue
        if run:
            if len(run)*STEP_OF[id(xz)] > max_bridge: 
                if len(cur) > 2: parts.append(xz[cur])
                cur = []
            else: cur += run
            run = []
        cur.append(i)
    if len(cur) > 2: parts.append(xz[cur])
    return parts


CLASS['ramp'] = dict(width=5.6, bwidth=1.0, smooth=0, grade=0.07, clear=6.0, blend=14)

def wiggle(xz, amp, wl, seed, keep=()):
    """Bend a line a little: sums of slow waves sideways, faded out near fixed points (junctions)."""
    if amp <= 0 or len(xz) < 4: return xz
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xz, axis=0), axis=1))]
    g = np.random.default_rng(seed); off = np.zeros(len(xz))
    for k in range(3):
        L = wl*(0.55+0.9*g.random()); off += amp*(0.6**k)*np.sin(2*math.pi*s/L + g.random()*6.28)
    off *= np.clip(s/400, 0, 1)*np.clip((s[-1]-s)/400, 0, 1)          # ends stay put
    for p in keep:
        d = np.linalg.norm(xz-np.array(p), axis=1); off *= np.clip((d-300)/700, 0, 1)
    return offset(xz, off[:, None])

def apply_req(xz, y, g, reqs, grade):
    """Raise a profile to meet required heights (overpasses), ramping at the given grade."""
    if not reqs: return y, np.zeros(len(y), bool)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xz, axis=0), axis=1))]; held = np.zeros(len(y), bool)
    for (px_, pz_, yreq, span) in reqs:
        d = np.hypot(xz[:,0]-px_, xz[:,1]-pz_); i = int(np.argmin(d))
        if d[i] > 40: continue
        ds = np.abs(s - s[i]); need = np.where(ds < span, yreq, yreq - grade*(ds-span))
        y = np.maximum(y, need); held |= need > g + 0.5
    return y, held

ROADS = []; STEP_OF = {}; CENTER = {}
def add(name, xz, cls, step, divided=False, closed=False, max_bridge=700, reqs=(), fixed=None):
    xz = resample(xz, step); STEP_OF[id(xz)] = step
    parts = [xz] if fixed is not None else split_on_water(xz, max_bridge)
    for part in parts:
        STEP_OF[id(part)] = step
        c = CLASS[cls]
        if fixed is not None:
            y = np.interp(np.linspace(0, 1, len(part)), np.linspace(0, 1, len(fixed)), fixed); g = hsample(part)
            br = (y - g > 2.5) | (g < 0.5)
        else:
            y, br = profile(part, cls, step)
            y, held = apply_req(part, y, hsample(part), reqs, c['grade']*0.7)
            br = br | ((y - hsample(part)) > 2.5)
        if divided: CENTER[name] = (part, y)
        lines = [offset(part, -(3+c['width']/2)), offset(part, 3+c['width']/2)[::-1]] if divided else [part]
        ys = [y, y[::-1]] if divided else [y]; brs = [br, br[::-1]] if divided else [br]
        for L, yy, bb in zip(lines, ys, brs):
            ROADS.append(dict(name=name, cls=cls, xz=L, y=yy, bridge=bb, width=c['width'], bwidth=c['bwidth'],
                              carve_hw=(6+c['width']+2*c['bwidth'])/2+1 if divided else c['width']/2+c['bwidth']+1, blend=c['blend'], divided=divided))

# ---- interstates (with gentle, imperfect curves) ----
def centerline(name):
    pts = INTERSTATES[name]
    if name == 'I-75':
        south = spline([p for p in pts if p[1] >= 0.46], 30)
        gorge = offset(resample(spline(GORGE[::-1], 20), 20), 105)
        gorge = gorge[gorge[:,1] >= CITIES['Millbrook'][1]*W]
        return resample(np.vstack([south, gorge]), 25)
    return resample(spline(pts, 30), 25)

def nearest_on(line, p):
    d = np.linalg.norm(line-p, axis=1); i = int(np.argmin(d)); return i, d[i]

def crossing(a, b):
    """Closest approach of two polylines (point, index in a, index in b)."""
    best = (1e18, 0, 0)
    for i in range(0, len(a), 2):
        j, d = nearest_on(b, a[i])
        if d < best[0]: best = (d, i, j)
    _, i, j = best; return (a[i]+b[j])/2, i, j

CL = {n: centerline(n) for n in INTERSTATES}
JUNCTIONS = []
for kind, thru, other in INTERCHANGES:
    p, i, j = crossing(CL[thru], CL[other]); JUNCTIONS.append((kind, thru, other, p))
for n in CL:
    keep = [p for k, t, o, p in JUNCTIONS if n in (t, o)]
    if n != 'I-75': CL[n] = wiggle(CL[n], 70, 3200, hash(n) % 999, keep)
    else:
        sv = CL[n][:,1] >= 0.46*W; CL[n] = np.vstack([wiggle(CL[n][sv], 60, 3000, 75, keep), CL[n][~sv]])
# through roads first, then roads that bridge over them / end at them
order = [n for n in CL if all(n != o for _, t, o, _ in JUNCTIONS)] + [o for _, t, o, _ in JUNCTIONS if o in CL]
seen = set()
for n in order:
    if n in seen: continue
    seen.add(n); reqs = []
    for kind, thru, other, p in JUNCTIONS:
        if other == n and thru in CENTER:
            line, yy = CENTER[thru]; k, _ = nearest_on(line, p)
            span = 60 if kind == 'cloverleaf' else 0
            reqs.append((p[0], p[1], yy[k]+7.5, span))
    if n == 'I-195' or n == 'I-80' or n == 'I-75':
        # roads that END at a trumpet stop short of the through road; the ramps finish the job
        for kind, thru, other, p in JUNCTIONS:
            if kind == 'trumpet' and other == n:
                L = CL[n]; d = np.linalg.norm(L-p, axis=1); end_near_start = d[0] < d[-1]
                cut = d > 187
                if end_near_start:
                    first = np.argmax(cut); CL[n] = L[first:]
                else:
                    last = len(cut)-np.argmax(cut[::-1]); CL[n] = L[:last]
    add(n, CL[n], 'interstate', 25, divided=True, reqs=reqs)

# ---- interchange ramps ----
def arc(c, r, a0, a1, n=48):
    t = np.linspace(a0, a1, n); return np.stack([c[0]+r*np.cos(t), c[1]+r*np.sin(t)], 1)
def ang(v): return math.atan2(v[1], v[0])
def cross2(p, q): return p[0]*q[1]-p[1]*q[0]
def unit(v): return v/np.linalg.norm(v)
def height_at(name, p):
    line, yy = CENTER[name]; k, d = nearest_on(line, p); return yy[k]
RAMPS = 0
for kind, thru, other, p in JUNCTIONS:
    lt, yt = CENTER[thru]; k, _ = nearest_on(lt, p); C = lt[k]; a = unit(lt[min(k+2, len(lt)-1)]-lt[max(k-2, 0)])
    yC = yt[k]
    if kind == 'cloverleaf':
        lo, yo = CENTER[other]; ko, _ = nearest_on(lo, p); b = unit(lo[min(ko+2, len(lo)-1)]-lo[max(ko-2, 0)])
        if cross2(a, b) < 0: b = -b
        r = 55.0
        for sa in (1, -1):
            for sb in (1, -1):
                Q = C + sa*a*(7+r) + sb*b*(7+r)
                tA = Q - sb*b*r; tB = Q - sa*a*r                     # touch points on each road's carriageway
                a0 = ang(tA-Q); a1 = ang(tB-Q)
                # go the long way round (270 degrees)
                d = (a1-a0) % (2*math.pi); d = d-2*math.pi if d < math.pi else d
                loop = arc(Q, r, a0, a0+d)
                yB = height_at(other, tB)
                add('cloverleaf loop', loop, 'ramp', 6, fixed=np.linspace(yC, yB, len(loop))); RAMPS += 1
                # outer ramp from one road to the other, round the outside of the loop
                pA = C + sa*a*200 + sb*b*7; pB = C + sb*b*200 + sa*a*7; ctl = C + sa*a*150 + sb*b*150
                t = np.linspace(0, 1, 60)[:, None]; bez = (1-t)**2*pA + 2*(1-t)*t*ctl + t**2*pB
                add('cloverleaf ramp', bez, 'ramp', 8, fixed=np.linspace(height_at(thru, pA), height_at(other, pB), 60)); RAMPS += 1
    else:   # trumpet: the ending road arrives from one side of the through road
        lo, yo = CENTER[other]; e0, e1 = lo[0], lo[-1]
        P0 = e0 if np.linalg.norm(e0-C) < np.linalg.norm(e1-C) else e1
        yP0 = yo[0] if P0 is e0 else yo[-1]
        side = unit(P0-C); aa = -side                               # direction of travel towards the through road
        m = a if cross2(side, a) > 0 else -a
        Rr = np.linalg.norm(P0-C)-7
        # right-hand curve onto the near carriageway
        Q = P0 + m*Rr; t0 = ang(P0-Q); t1 = ang(C+side*7-Q + (P0-C)*0)  # end point: on the near carriageway
        end = C + side*7 + m*Rr
        curve = arc(Q, Rr, ang(P0-Q), ang(end-Q), 60)
        add('trumpet ramp', np.vstack([curve, end + m*np.linspace(10, 160, 16)[:, None]]), 'ramp', 8, fixed=np.linspace(yP0, height_at(thru, end), 76)); RAMPS += 1
        # straight on over the through road, then a 270-degree loop down onto the far carriageway
        r = 60.0; far = C - side*(7+r)
        bridge = np.stack([np.linspace(P0[0], far[0], 30), np.linspace(P0[1], far[1], 30)], 1)
        Qf = far - m*r
        loop = arc(Qf, r, ang(far-Qf), ang(far-Qf)+1.5*math.pi*(-1 if cross2(far-Qf, aa) < 0 else 1), 60)
        tail = loop[-1] + unit(loop[-1]-loop[-2])*np.linspace(10, 160, 16)[:, None]
        path = np.vstack([bridge, loop, tail])
        ys = np.r_[np.linspace(yP0, yC+7.5, 30), np.linspace(yC+7.5, height_at(thru, loop[-1]), 60), np.full(16, height_at(thru, tail[-1]))]
        add('trumpet loop', path, 'ramp', 8, fixed=ys); RAMPS += 1
print(RAMPS, 'interchange ramps')

# ---- state routes (curvier) ----
for name, pts in STATE_ROUTES.items():
    if pts: add(name, wiggle(spline(pts, 25), 45, 900, hash(name) % 999), 'state', 25)
# SR-7: switchbacks up Mount Rigby from Pinecrest: long curving legs and tight hairpins
def switchbacks(start_u, end_dm, grade=0.07, leg=2100.0):
    c = np.array(PEAK)*W; p = np.array(start_u)*W; pts = [p.copy()]; sign = 1; g = np.random.default_rng(7)
    while True:
        rvec = p-c; r = np.linalg.norm(rvec); dm = r/(0.30*W)
        if r - end_dm*0.30*W < 5: break
        slope = max(PEAK_H*1.12/(0.145*W)*math.exp(-(r/(0.145*W))**1.12)*(r/(0.145*W))**0.12, 0.03)
        L = leg*(0.75+0.5*g.random())
        dr = min(L*grade/slope, r-end_dm*0.30*W)
        a0 = math.atan2(rvec[1], rvec[0]); dang = sign*math.sqrt(max(L**2-dr**2, 1))/r
        bow = 90*(0.5+g.random())*g.choice([-1, 1])
        for t in np.linspace(0, 1, 50)[1:]:
            rr = r-dr*t + bow*math.sin(t*math.pi); aa = a0+dang*t
            pts.append(c+rr*np.array([math.cos(aa), math.sin(aa)]))
        # hairpin: half circle turning back
        hp = pts[-1]; out = unit(hp-c); tang = unit(pts[-1]-pts[-2])
        for t in np.linspace(0, math.pi, 12)[1:]:
            pts.append(hp + tang*14*math.sin(t) - out*14*(1-math.cos(t)))
        p = pts[-1].copy(); sign = -sign
    return np.array(pts)
add('SR-7', switchbacks(CITIES['Pinecrest'][:2], 0.30), 'state', 12)

# SR-1: coast highway round the island, a fixed distance inland
dc = np.load('coastdist.npy'); m = cv2.GaussianBlur((dc > COAST_ROAD_INSET_M).astype(np.float32), (0,0), 25) > 0.5
cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
c = max(cs, key=len)[:,0,:].astype(np.float64)*px
k = 60; cp = np.vstack([c[-k:], c, c[:k]]); cp = cv2.GaussianBlur(cp.reshape(-1,1,2), (1,0), sigmaX=1, sigmaY=12, borderType=cv2.BORDER_REPLICATE).reshape(-1,2); c = cp[k:-k]
ring = np.vstack([c, c[:1]])
g = hsample(ring); low = g < 160
idx = np.flatnonzero(low); runs = np.split(idx, np.flatnonzero(np.diff(idx) > 1)+1)
for rr in runs:
    if len(rr) > 20: add('SR-1', ring[rr], 'state', 25, max_bridge=400)

# ---- city grids (streets slightly imperfect) ----
def grid(name, cu, cv, r_u, spacing, cls, box=None, skip_center=0.0, jitter=2.5):
    c = np.array([cu, cv])*W; R = r_u*W; n = int(R/spacing)+1; g = np.random.default_rng(hash(name) % 9999)
    for axis in (0, 1):
        for k in range(-n, n+1):
            o = k*spacing + g.normal(0, jitter)
            t = np.linspace(-R, R, int(2*R/20)+1); tilt = g.normal(0, 0.006)
            p = np.stack([c[0]+o+t*tilt, c[1]+t], 1) if axis == 0 else np.stack([c[0]+t, c[1]+o+t*tilt], 1)
            if box is not None:
                keep = (p[:,0] >= box[0]*W)&(p[:,0] <= box[1]*W)&(p[:,1] >= box[2]*W)&(p[:,1] <= box[3]*W)
            else:
                keep = np.hypot(p[:,0]-c[0], p[:,1]-c[1]) <= R
            if skip_center: keep &= np.hypot(p[:,0]-c[0], p[:,1]-c[1]) > skip_center
            idx = np.flatnonzero(keep)
            if len(idx) < 3: continue
            for rr in np.split(idx, np.flatnonzero(np.diff(idx) > 1)+1):
                if len(rr) >= 3: add(name, p[rr], cls, 20, max_bridge=260)

hu, hv = 0.86, 0.515
HC_CORE = (0.80, 0.90, 0.455, 0.585)
grid('Harbor City arterials', CITIES['Harbor City'][0], CITIES['Harbor City'][1], CITIES['Harbor City'][3]*1.8, 800, 'arterial')
grid('Harbor City streets', CITIES['Harbor City'][0], CITIES['Harbor City'][1], CITIES['Harbor City'][3], 200, 'street', jitter=3)
grid('Harbor City core', hu, hv, 0.06, 100, 'street', box=HC_CORE, jitter=1.5)
add('Capitol Circle', circle(CAPITOL, 0.0045, 20), 'arterial', 20)
for a_ in range(8):
    ang_ = a_*math.pi/4 + math.pi/8; r0, r1 = 0.0045*W, 0.055*W
    p_ = np.array([[CAPITOL[0]*W+r*math.cos(ang_), CAPITOL[1]*W+r*math.sin(ang_)] for r in np.linspace(r0, r1, 300)])
    add('Westfield avenue', wiggle(p_, 12, 900, a_), 'arterial', 20)
grid('Westfield streets', CAPITOL[0], CAPITOL[1], 0.034, 300, 'street', skip_center=0.006*W)
for name, (cu, cv, kind, r) in CITIES.items():
    if kind == 'town': grid(name, cu, cv, r, 160, 'street', jitter=4)

# suburbs and farm roads round every place: the grid loosens and bends as it goes out
for name, (cu, cv, kind, r) in CITIES.items():
    f_u, f_s, f_r = FADE[kind]; c = np.array([cu, cv])*W
    g = np.random.default_rng(abs(hash(name)) % 9999)
    for spacing, r0, r1, label, amp in ((560 if kind == 'metro' else 420, f_u, f_s, 'suburbs', 18), (2400, f_s, f_r, 'farm roads', 60)):
        R0, R1 = r0*r*W, r1*r*W; n = int(R1/spacing)+1
        for axis in (0, 1):
            for k in range(-n, n+1):
                o = k*spacing + g.normal(0, spacing*0.08); t = np.linspace(-R1, R1, int(2*R1/20)+1)
                p_ = np.stack([c[0]+o+0*t, c[1]+t], 1) if axis == 0 else np.stack([c[0]+t, c[1]+o+0*t], 1)
                d = np.hypot(p_[:,0]-c[0], p_[:,1]-c[1]); keep = (d > R0*0.97) & (d <= R1)
                idx = np.flatnonzero(keep)
                for rr in np.split(idx, np.flatnonzero(np.diff(idx) > 1)+1) if len(idx) else []:
                    if len(rr) < 6: continue
                    seg = p_[rr]
                    if label == 'suburbs' and g.random() < 0.25: seg = seg[:len(seg)//2]      # some dead ends
                    add(f'{name} {label}', wiggle(seg, amp, 700 if label == 'suburbs' else 2200, int(g.integers(1e6))), 'street', 20, max_bridge=120)

print(len(ROADS), 'roads,', sum(len(r['xz']) for r in ROADS), 'points,', '%.0f km' % (sum(np.linalg.norm(np.diff(r['xz'],axis=0),axis=1).sum() for r in ROADS)/1000))
json.dump({'junctions': [(k, t, o, list(map(float, p))) for k, t, o, p in JUNCTIONS], 'core': HC_CORE}, open('roadinfo.json', 'w'))

# ---- carve the terrain ----
segs = []
order = {'street':0, 'arterial':1, 'state':2, 'interstate':3, 'ramp':4}
for r in sorted(ROADS, key=lambda r: order[r['cls']]):
    xz, y, br = r['xz'], r['y'], r['bridge']
    for i in range(len(xz)-1):
        segs.append([xz[i,0], xz[i,1], y[i], xz[i+1,0], xz[i+1,1], y[i+1], r['carve_hw'], r['blend'], float(br[i] or br[i+1])])
np.array(segs, np.float32).tofile('segs.f32'); H0.astype(np.float32).tofile('hcarve.f32')
subprocess.run(['./carve', str(N), str(W), 'hcarve.f32', 'segs.f32', str(len(segs)), 'roadmask.u8'], check=True)
np.save('height_roads.npy', np.fromfile('hcarve.f32', np.float32).reshape(N, N))
np.save('roadmask.npy', np.fromfile('roadmask.u8', np.uint8).reshape(N, N))

# ---- .tobj procedural roads ----
out = ['// Rig It world roads, generated by roads.py', '']
for r in ROADS:
    xz, y, br = r['xz'], r['y'], r['bridge']
    out += ['begin_procedural_roads', '  smoothing_num_splits 0', '  collision_enabled true']
    for i in range(len(xz)):
        a = xz[min(i+1, len(xz)-1)] - xz[max(i-1, 0)]
        yaw = math.degrees(math.atan2(-a[1], a[0]))
        t = 'bridge' if br[i] else 'flat'
        out.append('  %.2f, %.2f, %.2f, 0, %.2f, 0, %.1f, %.1f, %.2f, %s' % (xz[i,0], y[i]+0.05, xz[i,1], yaw, r['width'], r['bwidth'], 0.15, t))
    out.append('end_procedural_roads')
open('roads.tobj', 'w').write('\n'.join(out)+'\n')
json.dump([dict(name=r['name'], cls=r['cls'], xz=r['xz'].round(1).tolist(), divided=r['divided']) for r in ROADS], open('roads.json', 'w'))
