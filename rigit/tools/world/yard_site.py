"""Where the six junk yards stand: a lot of 29 by 45 m beside a road near its town, level, open, nothing built on it.  yard_site.py WORLDDIR -> yards.json
Local frame: x from the gate into the yard, z to the right of somebody walking in."""
import sys, os, re, json, math, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); MAP = os.path.join(HERE, '..', '..', 'content', 'world'); WORK = sys.argv[1]; W, N = 32768., 4097; PX = W/(N-1); DEEP, HALF, FRONT = 45., 14.5, 15.
H = np.load(WORK+'/height_roads.npy', mmap_mode='r'); RM = np.load(WORK+'/roadmask.npy') > 0; B = np.load(WORK+'/buildings.npy'); J = lambda f: json.load(open(os.path.join(WORK, f))); ROADS, SITES = J('roads.json'), J('sites.json')
trees = np.zeros((2048, 2048), np.uint8)
for k in ('birch', 'oak', 'pine', 'spruce'): trees = np.maximum(trees, cv2.imread(f'{MAP}/rigit_forest_{k}_near.png', 0))
T = []                                                    # everything else that stands somewhere
for f in ('rigit_world.tobj',):
    for l in open(os.path.join(MAP, f)):
        p = l.split(',')
        if len(p) >= 7 and re.match(r'\s*[\d.]+$', p[0]) and 'rigit_' in p[6] and not re.search(r'rigit_(bld|det|glow|tunnel|yard)', p[6]): T.append((float(p[0]), float(p[2])))
s = open(os.path.join(HERE, '..', '..', 'scripts', 'rigit_lots.as')).read(); T += [(float(a), float(b)) for a, b in re.findall(r'vector3\(([\d.]+)f?, [-\d.]+f?, ([\d.]+)f?\)', s)]; T = np.array(T); print(len(T), 'things')
def hs(P): a = P/PX; i = a.astype(int); f = a-i; x, z = i[..., 0], i[..., 1]; u, v = f[..., 0], f[..., 1]; return H[z, x]*(1-u)*(1-v)+H[z, x+1]*u*(1-v)+H[z+1, x]*(1-u)*v+H[z+1, x+1]*u*v
gx, gz = np.meshgrid(np.arange(-2, DEEP+3, 3.), np.arange(-HALF-2, HALF+2.1, 3.))
SEG = [(np.array(r['xz'], float), r) for r in ROADS]
def near_seg(a, b): return
def pick(c, near, far):
    best = None
    for xz, r in SEG:
        if r['cls'] not in ('street', 'arterial', 'state') or 'exit' in r['name']: continue
        d = np.hypot(*(xz-c).T)
        for i in np.flatnonzero((d > near) & (d < far)):
            if i < 3 or i > len(xz)-4: continue
            t = xz[i+2]-xz[i-2]; t /= np.linalg.norm(t); a, b = xz[i]-xz[i-3], xz[i+3]-xz[i]
            if a.dot(b)/np.linalg.norm(a)/np.linalg.norm(b) < .99: continue
            for side in (1, -1):
                n = np.array([-t[1], t[0]])*side; o = xz[i]+n*FRONT; rt = np.array([-n[1], n[0]]); P = o+gx[..., None]*n+gz[..., None]*rt
                if P.min() < 600 or P.max() > W-600: continue
                h = hs(P); q = (P/PX+.5).astype(int)
                if h.min() < 1.5 or np.ptp(h) > 3.2: continue
                if RM[q[..., 1], q[..., 0]][gx > 0].any(): continue
                m = o+n*DEEP/2; bx = np.maximum(np.maximum(B[:, 0]-m[0], m[0]-B[:, 1]), 0); bz = np.maximum(np.maximum(B[:, 2]-m[1], m[1]-B[:, 3]), 0)
                if np.hypot(bx, bz).min() < 30: continue
                if np.hypot(T[:, 0]-m[0], T[:, 1]-m[1]).min() < 46: continue
                A = np.c_[gx.ravel(), gz.ravel(), np.ones(gx.size)]; pl, *_ = np.linalg.lstsq(A, h.ravel(), rcond=None); rough = np.abs(A@pl-h.ravel()).max(); tr = trees[(P[..., 1]/16).astype(int), (P[..., 0]/16).astype(int)].max(); yr = float(hs(xz[i])); slope = math.hypot(pl[0], pl[1])
                cost = slope*60+rough*3+abs(float(hs(o))-yr)*2.5+tr/60.+d[i]/far*2
                if best is None or cost < best[0]: best = (cost, o, n, float(hs(o)), r['name'], slope, rough, int(tr), float(d[i]), yr)
    return best
out = []
for town in sys.argv[2].split(','):
    s = next(s for s in SITES if s['town'] == town); c = np.array([s['x'], s['z']]); b = pick(c, 90, 900) or pick(c, 90, 2200)
    if not b: print('no place in', town); continue
    cost, o, n, y, name, sl, ro, tr, d, yr = b; out.append(dict(town=town, x=float(o[0]), z=float(o[1]), y=y, yaw=math.degrees(math.atan2(-n[1], n[0])), n=[float(q) for q in n])); print('%-14s %.0f %.0f  %s, %.0f m off, slope %.3f, rough %.2f, trees %d, gate %.2f road %.2f, cost %.1f' % (town, *o, name, d, sl, ro, tr, y, yr, cost))
json.dump(out, open(WORK+'/yards.json', 'w'))
