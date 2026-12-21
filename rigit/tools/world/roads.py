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

ROADS = []; STEP_OF = {}
def add(name, xz, cls, step, divided=False, closed=False, max_bridge=700):
    xz = resample(xz, step); STEP_OF[id(xz)] = step
    for part in split_on_water(xz, max_bridge):
        STEP_OF[id(part)] = step
        y, br = profile(part, cls, step)
        c = CLASS[cls]
        lines = [offset(part, -(3+c['width']/2)), offset(part, 3+c['width']/2)[::-1]] if divided else [part]
        ys = [y, y[::-1]] if divided else [y]; brs = [br, br[::-1]] if divided else [br]
        for L, yy, bb in zip(lines, ys, brs):
            ROADS.append(dict(name=name, cls=cls, xz=L, y=yy, bridge=bb, width=c['width'], bwidth=c['bwidth'],
                              carve_hw=(6+c['width']+2*c['bwidth'])/2+1 if divided else c['width']/2+c['bwidth']+1, blend=c['blend'], divided=divided))

# ---- interstates ----
for name, pts in INTERSTATES.items():
    if name == 'I-75':
        # south part as drawn, then along the gorge floor 75 m east of the river, up to Millbrook
        south = spline([p for p in pts if p[1] >= 0.46], 30)
        gorge = offset(resample(spline(GORGE[::-1], 20), 20), 105)
        gorge = gorge[gorge[:,1] >= CITIES['Millbrook'][1]*W]
        add(name, resample(np.vstack([south, gorge]), 25), 'interstate', 25, divided=True)
    else:
        add(name, spline(pts, 30), 'interstate', 25, divided=True)
add(BELTWAY[0], circle(BELTWAY[1], BELTWAY[2], 30), 'interstate', 25, divided=True)
# ---- state routes and Lakeshore Drive ----
for name, pts in STATE_ROUTES.items():
    if pts: add(name, spline(pts, 25), 'state', 25)
# SR-7: switchbacks up Mount Rigby from Pinecrest, ending at a lookout high on the cone
def switchbacks(start_u, end_dm, grade=0.085, leg=650.0):
    c = np.array(PEAK)*W; p = np.array(start_u)*W; pts = [p.copy()]; sign = 1
    while True:
        rvec = p-c; r = np.linalg.norm(rvec); dm = r/(MOUNTAIN_R*W)
        if r - end_dm*MOUNTAIN_R*W < 5: break
        slope = max(PEAK_H*1.75*max(1-dm, 0.02)**0.75/(MOUNTAIN_R*W), 0.03)
        dr = min(leg*grade/slope, r-end_dm*MOUNTAIN_R*W)
        ang = math.atan2(rvec[1], rvec[0]); dang = sign*math.sqrt(max(leg**2-dr**2, 1))/r
        for t in np.linspace(0, 1, 30)[1:]:
            rr = r-dr*t; aa = ang+dang*t; pts.append(c+rr*np.array([math.cos(aa), math.sin(aa)]))
        p = pts[-1].copy(); sign = -sign
        # hairpin: a tight turn on the spot
    return np.array(pts)
sb = switchbacks(CITIES['Pinecrest'][:2], 0.22)
add('SR-7', sb, 'state', 20)

# SR-1: coast highway round the island, a fixed distance inland
dc = np.load('coastdist.npy'); m = cv2.GaussianBlur((dc > COAST_ROAD_INSET_M).astype(np.float32), (0,0), 25) > 0.5
cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
c = max(cs, key=len)[:,0,:].astype(np.float64)*px
k = 60; cp = np.vstack([c[-k:], c, c[:k]]); cp = cv2.GaussianBlur(cp.reshape(-1,1,2), (1,0), sigmaX=1, sigmaY=12, borderType=cv2.BORDER_REPLICATE).reshape(-1,2); c = cp[k:-k]
ring = np.vstack([c, c[:1]])
g = hsample(ring); low = g < 160                       # the coast road stops where the mountains meet the sea
idx = np.flatnonzero(low); runs = np.split(idx, np.flatnonzero(np.diff(idx) > 1)+1)
for rr in runs:
    if len(rr) > 20: add('SR-1', ring[rr], 'state', 25, max_bridge=400)

# ---- city grids ----
def grid(name, cu, cv, r_u, spacing, cls, shape='circle', box=None, skip_center=0.0):
    c = np.array([cu, cv])*W; R = r_u*W; n = int(R/spacing)+1
    for axis in (0, 1):
        for k in range(-n, n+1):
            o = k*spacing
            t = np.linspace(-R, R, int(2*R/20)+1)
            p = np.stack([c[0]+o+0*t, c[1]+t], 1) if axis == 0 else np.stack([c[0]+t, c[1]+o+0*t], 1)
            if box is not None:
                keep = (p[:,0] >= box[0]*W)&(p[:,0] <= box[1]*W)&(p[:,1] >= box[2]*W)&(p[:,1] <= box[3]*W)
            else:
                keep = np.hypot(p[:,0]-c[0], p[:,1]-c[1]) <= R*(1.0 if shape=='circle' else 1.0)
            if skip_center: keep &= np.hypot(p[:,0]-c[0], p[:,1]-c[1]) > skip_center
            # contiguous runs
            idx = np.flatnonzero(keep)
            if len(idx) < 3: continue
            runs = np.split(idx, np.flatnonzero(np.diff(idx) > 1)+1)
            for rr in runs:
                if len(rr) >= 3: add(name, p[rr], cls, 20, max_bridge=260)

# Harbor City: arterial grid across the metro, tight downtown streets
hu, hv = 0.86, 0.515
grid('Harbor City arterials', hu, hv, 0.14, 800, 'arterial', box=(0.74, 0.93, 0.41, 0.63))
grid('Harbor City streets', hu, hv, 0.06, 200, 'street', box=DOWNTOWN)
grid('Harbor City near north/south', hu, hv, 0.09, 400, 'street', box=(0.80, 0.93, 0.45, 0.59))
# Westfield (capital): ring around the capitol, avenues radiating out, grid and suburbs
add('Capitol Circle', circle(CAPITOL, 0.0045, 20), 'arterial', 20)
for a in range(8):
    ang = a*math.pi/4 + math.pi/8; r0, r1 = 0.0045*W, 0.06*W
    p = np.array([[CAPITOL[0]*W+r*math.cos(ang), CAPITOL[1]*W+r*math.sin(ang)] for r in np.linspace(r0, r1, 300)])
    add('Westfield avenue', p, 'arterial', 20)
grid('Westfield streets', CAPITOL[0], CAPITOL[1], 0.034, 400, 'street', skip_center=0.006*W)
grid('Westfield suburbs', CAPITOL[0], CAPITOL[1], 0.066, 800, 'arterial', skip_center=0.036*W)
# towns
for name, (cu, cv, kind, r) in CITIES.items():
    if kind == 'town': grid(name, cu, cv, r, 200, 'street')

print(len(ROADS), 'roads,', sum(len(r['xz']) for r in ROADS), 'points,', '%.0f km' % (sum(np.linalg.norm(np.diff(r['xz'],axis=0),axis=1).sum() for r in ROADS)/1000))

# ---- carve the terrain ----
segs = []
order = {'street':0, 'arterial':1, 'state':2, 'interstate':3}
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
