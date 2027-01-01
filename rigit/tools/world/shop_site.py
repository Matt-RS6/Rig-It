"""Where the shops stand that you can buy (the garage with the two-post lift, build_places.py): level ground beside a road near a town, nothing on it.
shop_site.py WORLDDIR Town,Town,... -> shops.json. Lot frame: x from the edge of the road into the lot, z to the right of somebody walking in; the front of the building is at x = 15."""
import sys, os, re, json, math, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); MAP = os.path.join(HERE, '..', '..', 'content', 'world'); WORK = sys.argv[1]; W, N = 32768., 4097; PX = W/(N-1); EDGE = 4.6
H = np.fromfile(os.path.join(MAP, 'rigit_world.raw'), '<u2').reshape(N, N)/65535.*float(re.search(r'WorldSizeY=(\d+)', open(os.path.join(MAP, 'rigit_world.otc')).read()).group(1))-50.; RM = np.load(WORK+'/roadmask.npy') > 0; B = np.load(WORK+'/buildings.npy'); J = lambda f: json.load(open(os.path.join(WORK, f))); ROADS, SITES = J('roads.json'), J('sites.json')
trees = np.zeros((2048, 2048), np.uint8)
for k in ('birch', 'oak', 'pine', 'spruce'): trees = np.maximum(trees, cv2.imread(f'{MAP}/rigit_forest_{k}_near.png', 0))
T = []
for l in open(os.path.join(MAP, 'rigit_world.tobj')):
    p = l.split(',')
    if len(p) >= 7 and re.match(r'\s*[\d.]+$', p[0]) and 'rigit_' in p[6] and not re.search(r'rigit_(bld|det|glow|tunnel|yard|shop_)', p[6]): T.append((float(p[0]), float(p[2])))
s = open(os.path.join(HERE, '..', '..', 'scripts', 'rigit_lots.as')).read(); T += [(float(a), float(b)) for a, b in re.findall(r'vector3\(([\d.]+)f?, [-\d.]+f?, ([\d.]+)f?\)', s)]; T = np.array(T); YD = np.array([(y['x']+y['n'][0]*22, y['z']+y['n'][1]*22) for y in J('yards.json')])
def hs(P): a = P/PX; i = a.astype(int); f = a-i; x, z = i[..., 0], i[..., 1]; u, v = f[..., 0], f[..., 1]; return H[z, x]*(1-u)*(1-v)+H[z, x+1]*u*(1-v)+H[z+1, x]*(1-u)*v+H[z+1, x+1]*u*v
gx, gz = np.meshgrid(np.arange(5, 36.1, 2.), np.arange(-10, 10.1, 2.))
def pick(c, near, far):
    best = None
    for r in ROADS:
        if r['cls'] not in ('street', 'arterial', 'state') or 'exit' in r['name']: continue
        xz = np.array(r['xz'], float); d = np.hypot(*(xz-c).T)
        for i in np.flatnonzero((d > near) & (d < far)):
            if i < 3 or i > len(xz)-4: continue
            t = xz[i+2]-xz[i-2]; t /= np.linalg.norm(t); a, b = xz[i]-xz[i-3], xz[i+3]-xz[i]
            if a.dot(b)/np.linalg.norm(a)/np.linalg.norm(b) < .995: continue
            for side in (1, -1):
                n = np.array([-t[1], t[0]])*side; o = xz[i]+n*EDGE; rt = np.array([-n[1], n[0]]); P = o+gx[..., None]*n+gz[..., None]*rt
                if P.min() < 600 or P.max() > W-600: continue
                h = hs(P); q = (P/PX+.5).astype(int)
                if h.min() < 1.5 or np.ptp(h) > .75: continue
                if RM[q[..., 1], q[..., 0]][gx > 9].any(): continue
                m = o+n*20; bx = np.maximum(np.maximum(B[:, 0]-m[0], m[0]-B[:, 1]), 0); bz = np.maximum(np.maximum(B[:, 2]-m[1], m[1]-B[:, 3]), 0)
                if np.hypot(bx, bz).min() < 22 or np.hypot(*(T-m).T).min() < 42 or np.hypot(*(YD-m).T).min() < 60: continue
                yr = float(hs(xz[i])); up = float(h.max())+.05-yr
                if not -.35 < up < .75: continue
                tr = int(trees[(P[..., 1]/16).astype(int), (P[..., 0]/16).astype(int)].max()); cost = np.ptp(h)*4+abs(up)*3+tr/80.+d[i]/900
                if best is None or cost < best[0]: best = (cost, o, n, float(h.max())+.05, yr, r['name'], float(np.ptp(h)), tr, float(d[i]))
    return best
for f in os.listdir(os.path.join(HERE, '..', '..', 'scripts')):        # and what only the scripts know of: dealers, camps, racing
    if f.endswith('.as') and f != 'rigit_shops_at.as': T = np.vstack([T, *[(float(a), float(b)) for a, b in re.findall(r'vector3\(\s*([\d.]+)f?,\s*[-\d.]+f?,\s*([\d.]+)f?\)', open(os.path.join(HERE, '..', '..', 'scripts', f)).read()) if float(a) > 600 and float(b) > 600]])
AVOID = ((7680, 23000, 230), (9319, 26311, 150), (14653, 19195, 260)); T = np.vstack([T, *[(x+r*math.cos(a)*k, z+r*math.sin(a)*k) for x, z, r in AVOID for k in np.arange(0, 1.01, .1) for a in np.linspace(0, 6.28, 25)]])      # the lawn of the Capitol, a park in Dunmore, below a ramp in Pinecrest
out = J('shops.json') if os.path.exists(WORK+'/shops.json') and '-more' in sys.argv else []          # -more: the ones that stand stay, the new towns come behind them
for q in out: T = np.vstack([T, (q['x'], q['z'])])
for town in sys.argv[2].split(','):
    s = next(s for s in SITES if s['town'] == town); b = None
    for far in (900, 1600, 2600, 3600): b = b or pick(np.array([s['x'], s['z']]), 60, far)
    if not b: print('no place in', town); continue
    cost, o, n, y, yr, name, pt, tr, d = b; c = o+n*24; out.append(dict(town=town, x=float(c[0]), z=float(c[1]), y=y, road=yr, yaw=math.degrees(math.atan2(n[1], -n[0])), n=[float(q) for q in n])); print('%-12s %.0f %.0f  %s, %.0f m off, uneven %.2f, floor %+.2f over the road, trees %d' % (town, *c, name, d, pt, y-yr, tr))
json.dump(out, open(WORK+'/shops.json', 'w'))
