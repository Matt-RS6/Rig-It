"""More warehouses to own, on the finished map.   python3 warehouse_site.py WORLDDIR [-n]      -n: only say where
Finds open ground beside a road near each town of WANT, levels it in rigit_world.raw, lays a yard from the two roll doors to the road (rigit_store_way_<k>) and writes
scripts/rigit_lots_more.as. The building itself (rigit_home_warehouse) is put up by the scripts, like the one on the test level. What stands already stays: new towns go to
the end of WANT. Lot frame as in rigit_home_kinds.as: +x out of the doors to the road, the front wall at x = 0. Runs after shops.py."""
import sys, os, re, json, math, struct, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); RIG = os.path.join(HERE, '..', '..'); MAP = os.path.join(RIG, 'content', 'world')+'/'; WORK = sys.argv[1]; W, N, OFF = 32768., 4097, 50.; PX = W/(N-1)
sys.path.insert(0, os.path.join(RIG, 'tools')); from build_places import Mesh
WANT = [('Pinecrest', 1.05), ('Millbrook', 1.10), ('Elk Ridge', .95), ('Fairhaven', 1.10), ('Seabright', 1.05), ('Gull Bay', .95), ('Sandhaven', .90), ('Cedar Point', .95), ('Cape Ironwood', .85), ('Calder Falls', .90), ('Sunfield', .80), ('Copper Fork', .80), ('Whitecap', 1.05), ('Pelican Point', .95)]
FRONT, DEEP, WIDE = 16., 27., 11.5                 # from the edge of the road to the doors; how far back it goes, half its width, with a little room
TOP = float(re.search(r'WorldSizeY=(\d+)', open(MAP+'rigit_world.otc').read()).group(1)); raw = np.fromfile(MAP+'rigit_world.raw', '<u2').reshape(N, N); H = raw.astype(float)/65535*TOP-OFF
RM = np.load(WORK+'/roadmask.npy') > 0; B = np.load(WORK+'/buildings.npy'); J = lambda f: json.load(open(os.path.join(WORK, f))); ROADS, SITES, STATIONS = J('roads.json'), J('sites.json'), J('stations.json'); KEEP = WORK+'/warehouses.json'
trees = np.zeros((2048, 2048), np.uint8)
for k in ('birch', 'oak', 'pine', 'spruce'): trees = np.maximum(trees, cv2.imread(f'{MAP}rigit_forest_{k}_near.png', 0))
T = []
for l in open(MAP+'rigit_world.tobj'):
    p = l.split(',')
    if len(p) >= 7 and re.match(r'\s*[\d.]+$', p[0]) and 'rigit_' in p[6] and not re.search(r'rigit_(bld|det|glow|tunnel|store_)', p[6]): T.append((float(p[0]), float(p[2])))
for f in os.listdir(os.path.join(RIG, 'scripts')):
    if f.endswith('.as') and f != 'rigit_lots_more.as': T += [(float(a), float(b)) for a, b in re.findall(r'vector3\(\s*([\d.]+)f?,\s*[-\d.]+f?,\s*([\d.]+)f?\)', open(os.path.join(RIG, 'scripts', f)).read()) if float(a) > 600 and float(b) > 600]
q = open(MAP+'rigit_parked.bin', 'rb').read(); q = np.frombuffer(q, np.dtype([('p', '<f4', 3), ('a', 'u1'), ('k', 'u1'), ('b', '<u2')]), offset=8); T += [(a, b) for a, b in q['p'][:, [0, 2]]]
for x, z, r in ((7680, 23000, 230), (9319, 26311, 150), (14653, 19195, 260)): T += [(x+r*k*math.cos(a), z+r*k*math.sin(a)) for k in np.arange(0, 1.01, .1) for a in np.linspace(0, 6.28, 25)]
T = np.array(T+[(s['x'], s['z']) for s in SITES+STATIONS])
def hs(P): a = np.asarray(P, float)/PX; i = a.astype(int); f = a-i; x, z = i[..., 0], i[..., 1]; u, v = f[..., 0], f[..., 1]; return H[z, x]*(1-u)*(1-v)+H[z, x+1]*u*(1-v)+H[z+1, x]*(1-u)*v+H[z+1, x+1]*u*v
gx, gz = np.meshgrid(np.arange(6, FRONT+DEEP+3, 3.), np.arange(-WIDE-2, WIDE+2.1, 3.))
def pick(c, near, far, taken):
    best = None; T_ = np.vstack([T, *[[(q['x'], q['z'])] for q in taken]])
    for r in ROADS:
        if r['cls'] not in ('street', 'arterial', 'state') or 'exit' in r['name']: continue
        xz = np.array(r['xz'], float); d = np.hypot(*(xz-c).T)
        for i in np.flatnonzero((d > near) & (d < far)):
            if i < 3 or i > len(xz)-4: continue
            t = xz[i+2]-xz[i-2]; t /= np.linalg.norm(t); a, b = xz[i]-xz[i-3], xz[i+3]-xz[i]
            if a.dot(b)/np.linalg.norm(a)/np.linalg.norm(b) < .996: continue
            for side in (1, -1):
                n = np.array([-t[1], t[0]])*side; o = xz[i]+n*4.6; rt = np.array([-n[1], n[0]]); P = o+gx[..., None]*n+gz[..., None]*rt
                if P.min() < 700 or P.max() > W-700: continue
                h = hs(P); k = (P/PX+.5).astype(int); yr = float(hs(xz[i]))
                if min(h.min(), yr) < 2. or np.ptp(h) > 3.2 or abs(h.mean()-yr) > 1.6: continue
                if RM[k[..., 1], k[..., 0]][gx > 10].any(): continue
                m = o+n*(FRONT+DEEP/2); bx = np.maximum(np.maximum(B[:, 0]-m[0], m[0]-B[:, 1]), 0); bz = np.maximum(np.maximum(B[:, 2]-m[1], m[1]-B[:, 3]), 0)
                if np.hypot(bx, bz).min() < 23 or np.hypot(*(T_-m).T).min() < 46: continue
                tr = int(trees[(P[..., 1]/16).astype(int), (P[..., 0]/16).astype(int)].max()); g = abs(float(hs(xz[i+2]))-float(hs(xz[i-2]))); cost = np.ptp(h)*1.2+abs(h.mean()-yr)*1.5+g*3+tr/70.+d[i]/700+(.4 if r['cls'] == 'state' else 0)
                if best is None or cost < best[0]: best = (cost, o+n*FRONT, -n, yr, r['name'], float(np.ptp(h)), tr, float(d[i]))
    return best
out = json.load(open(KEEP)) if os.path.exists(KEEP) else []
for n, (town, k) in enumerate(WANT):
    if n < len(out): continue
    s = next(s for s in SITES if s['town'] == town); b = None
    for far in (900, 1500, 2300): b = b or pick(np.array([s['x'], s['z']]), 80, far, out)
    if not b: print('no place in', town); continue
    cost, c, dr, yr, name, pt, tr, d = b; out.append(dict(town=town, x=float(c[0]), z=float(c[1]), y=yr+.05, road=yr, yaw=math.degrees(math.atan2(-dr[1], dr[0])), n=[float(v) for v in dr], cost=k, new=True)); print('%-14s %.0f %.0f  %s, %.0f m off, relief %.2f, trees %d' % (town, *c, name, d, pt, tr))
if '-n' in sys.argv: sys.exit()
keep = cv2.dilate(RM.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
tobj = [l for l in open(MAP+'rigit_world.tobj').read().rstrip('\n').split('\n') if 'rigit_store_way' not in l]; g = open(MAP+'rigit_gardens.bin', 'rb').read(); G = np.frombuffer(g[8:], dtype=[('x', '<f4'), ('z', '<f4'), ('s', '<f4'), ('k', '<u4')]).copy(); gone = np.zeros(len(G), bool)
for k, s in enumerate(out):
    C = np.array((s['x'], s['z'])); n = np.array(s['n']); r = np.array((-n[1], n[0]))
    if s.pop('new', False):                        # level ground under building and yard, running out into the land around it
        i0, i1, j0, j1 = int((C[0]-75)/PX), int((C[0]+75)/PX)+2, int((C[1]-75)/PX), int((C[1]+75)/PX)+2; jj, ii = np.mgrid[j0:j1, i0:i1]; q = np.stack([ii*PX, jj*PX], -1)-C; a, b = q@n, q@r
        d = np.hypot(np.maximum(np.maximum(-DEEP-5-a, a-FRONT+3), 0), np.maximum(np.abs(b)-WIDE-4, 0)); w = np.clip(1-d/24., 0, 1); w = w*w*(3-2*w); h = H[j0:j1, i0:i1]; H[j0:j1, i0:i1] = np.where(keep[j0:j1, i0:i1], h, h*(1-w)+(s['y']-.09)*w)
    m = Mesh(); X = np.r_[np.linspace(-.3, 6., 3), np.linspace(7.5, FRONT+1.4, 8)]; Z = np.linspace(-9.2, 9.2, 9); P = [[None]*len(Z) for _ in X]
    for i, x in enumerate(X):
        t = min(1., max(0., (x-6.)/(FRONT-6.2))); t = t*t*(3-2*t)
        for j, z in enumerate(Z): land = float(hs(C+n*x+r*z))-s['y']; line = .02*(1-t)+(s['road']-s['y']+.015)*t; P[i][j] = (float(x), float(max(line, land+.03) if x < FRONT-.5 else line-(x-FRONT+.5)*.02), float(z))
    for i in range(len(X)-1):
        for j in range(len(Z)-1): m.quad('rigit_pl_asphalt', P[i][j], P[i][j+1], P[i+1][j+1], P[i+1][j])
        for j, o in ((0, 1), (len(Z)-1, -1)): a, b = P[i][j], P[i+1][j]; q = [(a[0], a[1]-1., a[2]), (b[0], b[1]-1., b[2]), b, a]; m.quad('rigit_pl_asphalt', *(q[::-1] if o > 0 else q))
    nm = f'rigit_store_way_{k}'; m.write(MAP+nm+'.mesh'); open(MAP+nm+'.odef', 'w').write(f'{nm}.mesh\n1, 1, 1\nstandard\nbeginmesh\nmesh {nm}.mesh\nstdfriction asphalt\nendmesh\nend\n'); tobj.append(f"{C[0]:.2f}, {s['y']+OFF:.2f}, {C[1]:.2f}, 0, {s['yaw']:.2f}, 0, {nm} {nm}")
    Q = np.stack([G['x'], G['z']], -1)-C; a, c = Q@n, Q@r; gone |= (a > -DEEP-3) & (a < FRONT+2) & (abs(c) < WIDE+2)
    for f in [q for q in os.listdir(MAP) if q.startswith('rigit_forest_') and q.endswith('.png')]:
        im = cv2.imread(MAP+f, cv2.IMREAD_UNCHANGED); sc = im.shape[0]/W; jj, ii = np.mgrid[int((C[1]-50)*sc):int((C[1]+50)*sc)+1, int((C[0]-50)*sc):int((C[0]+50)*sc)+1]; q = np.stack([(ii+.5)/sc-C[0], (jj+.5)/sc-C[1]], -1); e = .75/sc; hit = (q@n > -DEEP-3-e) & (q@n < FRONT+e) & (abs(q@r) < WIDE+2+e)
        if (im[jj, ii][hit] > 0).any(): sub = im[jj, ii]; sub[hit] = 0; im[jj, ii] = sub; cv2.imwrite(MAP+f, im)
np.clip((H+OFF)/TOP*65535, 0, 65535).round().astype('<u2').tofile(MAP+'rigit_world.raw'); json.dump(out, open(KEEP, 'w')); G = G[~gone]; open(MAP+'rigit_gardens.bin', 'wb').write(g[:4]+struct.pack('<I', len(G))+G.tobytes()); open(MAP+'rigit_world.tobj', 'w').write('\n'.join(tobj)+'\n'); print(int(gone.sum()), 'garden trees gone')
f = lambda q: '{'+', '.join(q)+'}'
open(os.path.join(RIG, 'scripts', 'rigit_lots_more.as'), 'w').write('// Written by tools/world/warehouse_site.py: more warehouses for sale. They come behind the places of rigit_lots.as, so nothing that is saved changes its number\nconst array<vector3> STORE_AT = '+f('vector3(%.2f, %.2f, %.2f)' % (s['x'], s['y']+OFF, s['z']) for s in out)+';\nconst array<float> STORE_YAW = '+f('%.2ff' % s['yaw'] for s in out)+', STORE_COST = '+f('%.2ff' % s['cost'] for s in out)+';\nconst array<string> STORE_TOWN = '+f('"%s"' % s['town'] for s in out)+';\n')
