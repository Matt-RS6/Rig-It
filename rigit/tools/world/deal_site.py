"""Puts the dealers' buildings (../build_dealers.py) on the finished map, in every bigger town. Works like livery_site.py and runs after it:

    python3 deal_site.py [work folder] [-n]          -n: only say where they would go

Picks flat, open ground beside a street, levels it to the road in rigit_world.raw, adds the building to rigit_world.tobj and writes where it is
to scripts/rigit_deal_places.as. One that stands already stays where it is: new ones go to the end of WANT."""
import os, sys, re, json, math, shutil, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); RIG = os.path.join(HERE, '..', '..'); MAP = os.path.join(RIG, 'content', 'world')
WORK = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('RIGIT_WORLD', '/home/claude/world11')
W, N = 32768.0, 4097; PX = W/(N-1); FRONT = 31.0                # middle of the shop to the middle of the road
otc = open(os.path.join(MAP, 'rigit_world.otc')).read(); TOP = float(re.search(r'WorldSizeY=(\d+)', otc).group(1))
raw = np.fromfile(os.path.join(MAP, 'rigit_world.raw'), '<u2').reshape(N, N); H = raw.astype(np.float64)/65535*TOP
RM = np.load(os.path.join(WORK, 'roadmask.npy')) > 0; J = lambda f: json.load(open(os.path.join(WORK, f)))
ROADS, SITES, STATIONS = J('roads.json'), J('sites.json'), J('stations.json'); B = np.load(os.path.join(WORK, 'buildings.npy'))
trees = np.zeros((2048, 2048), np.uint8)
for k in ('birch', 'oak', 'pine', 'spruce'): trees = np.maximum(trees, cv2.imread(os.path.join(MAP, f'rigit_forest_{k}_near.png'), 0))
trees = np.maximum(trees, cv2.imread(os.path.join(MAP, 'rigit_forest_bush_all.png'), 0)//2)
tobj = open(os.path.join(MAP, 'rigit_world.tobj')).read().split('\n'); things = []
for l in tobj:
    p = l.split(',')
    if len(p) == 7 and p[0].strip().replace('.', '').isdigit() and not re.search(r'rigit_(bld|det|glow|deal|tunnel)', p[6]): things.append((float(p[0]), float(p[2])))
# and what only the scripts and the parked cars know of: showrooms, lots, camps, start and finish lines, parking places
for f in os.listdir(os.path.join(RIG, 'scripts')):
    if f.endswith('.as') and f != 'rigit_deal_places.as': things += [(float(a), float(b)) for a, b in re.findall(r'vector3\(\s*([\d.]+)f?,\s*[-\d.]+f?,\s*([\d.]+)f?\)', open(os.path.join(RIG, 'scripts', f)).read()) if float(a) > 600 and float(b) > 600]
things = np.array(things); q = open(os.path.join(MAP, 'rigit_parked.bin'), 'rb').read(); q = np.frombuffer(q, np.dtype([('p', '<f4', 3), ('a', 'u1'), ('k', 'u1'), ('b', '<u2')]), offset=8); PARKED = np.stack([q['p'][:, 0], q['p'][:, 2]], -1)

AVOID = ((7680, 23000, 230), (9319, 26311, 150), (14653, 19195, 260))      # the lawn of the Capitol, a park in Dunmore, below a ramp in Pinecrest
def pick(c, near, far, taken):
    """Best place along a street between `near` and `far` metres from c"""
    best = None
    for r in ROADS:
        if r['cls'] not in ('street', 'arterial', 'state') or 'exit' in r['name']: continue
        xz = np.array(r['xz']); d = np.hypot(*(xz-c).T)
        for i in np.flatnonzero((d > near) & (d < far)):
            if i < 3 or i > len(xz)-4: continue
            t = xz[i+2]-xz[i-2]; t = t/np.linalg.norm(t); a, b = xz[i]-xz[i-3], xz[i+3]-xz[i]
            if a.dot(b)/np.linalg.norm(a)/np.linalg.norm(b) < .995: continue           # not in a bend
            for side in (1, -1):
                n = np.array([-t[1], t[0]])*side; p = xz[i]+n*FRONT; j, k = int(p[1]/PX+.5), int(p[0]/PX+.5)
                if min(j, k) < 10 or max(j, k) > N-10: continue
                if any(math.hypot(p[0]-a, p[1]-c_) < q for a, c_, q in AVOID): continue
                jj, kk = np.mgrid[j-4:j+5, k-4:k+5]; q = np.stack([kk*PX-p[0], jj*PX-p[1]], -1); back, along = q@n, np.abs(q@t); in_ = (back < 12) & (back > -26) & (along < 18)
                if (RM[jj, kk] & (back > -19) & (back < 14) & (along < 21)).any() or in_.sum() < 6: continue                         # another road behind or beside it
                if np.hypot(np.maximum(np.maximum(B[:, 0]-p[0], p[0]-B[:, 1]), 0), np.maximum(np.maximum(B[:, 2]-p[1], p[1]-B[:, 3]), 0)).min() < 27: continue
                if np.hypot(PARKED[:, 0]-p[0], PARKED[:, 1]-p[1]).min() < 34: continue
                if np.hypot(things[:, 0]-p[0], things[:, 1]-p[1]).min() < 52 or any(math.hypot(p[0]-s['x'], p[1]-s['z']) < 80 for s in SITES+STATIONS+taken): continue
                m = trees[int((p[1]-26)/16):int((p[1]+26)/16)+1, int((p[0]-26)/16):int((p[0]+26)/16)+1].max(); win = H[jj, kk][in_]; yr = H[int(xz[i][1]/PX+.5), int(xz[i][0]/PX+.5)]
                if min(win.min(), yr) < 52: continue                                   # the sea is at 50
                y2, y1 = H[int(xz[i+2][1]/PX+.5), int(xz[i+2][0]/PX+.5)], H[int(xz[i-2][1]/PX+.5), int(xz[i-2][0]/PX+.5)]
                cost = np.ptp(win)+abs(win.mean()-yr)*1.5+abs(y2-y1)*2.5+m/12.+d[i]/far*3+(0 if r['cls'] != 'state' else 1)
                if best is None or cost < best[0]: best = (cost, p, -n, yr, r['name'], float(np.ptp(win)), int(m), float(d[i]))
    return best
PLACES = os.path.join(RIG, 'scripts', 'rigit_deal_places.as'); o = open(PLACES).read() if os.path.exists(PLACES) else ''; had = re.findall(r'"([^"]+)"', o.split('DEAL_TOWN')[1]) if 'DEAL_TOWN' in o else []
at_ = [tuple(map(float, q)) for q in re.findall(r'vector3\(([\d.]+), ([\d.]+), ([\d.]+)\)', o)]; yaw_ = [float(q) for q in re.findall(r'(-?[\d.]+)f', o.split('DEAL_YAW')[1].split('}')[0])] if had else []; stands = '\n'.join(tobj).count(', rigit_deal_') > 0
out = [dict(town=t, x=a[0], y=a[1]-.02, z=a[2], yaw=y, there=stands) for t, a, y in zip(had, at_, yaw_)]
S, M, U = 0, 1, 2                                                # Solide, Morizaki, used
WANT = [('Ashburn', 60, 2600, S), ('Ashburn', 60, 3400, M), ('Ashburn', 60, 3400, U), ('Westfield', 60, 1700, S), ('Westfield', 60, 1700, U), ('Northshore', 60, 1300, M), ('Northshore', 60, 1300, U), ('Fairhaven', 60, 1300, S), ('Fairhaven', 60, 1300, U), ('Southport', 60, 1300, M), ('Southport', 60, 1300, U),
        ('Redfield', 60, 1100, U), ('Redfield', 60, 1100, S), ('Pinecrest', 60, 1200, S), ('Millbrook', 60, 1200, U), ('Elk Ridge', 60, 1200, U), ('Dunmore', 60, 1300, M), ('Dunmore', 60, 1300, U)]
for n, (town, near, far, kind) in enumerate(WANT):
    if n < len(out): assert out[n]['town'] == town, out[n]; continue
    s = next(s for s in SITES if s['town'] == town); b = pick(np.array([s['x'], s['z']]), near, far, out)
    if not b: print('no place in '+town); continue
    _, p, dr, yr, name, rough, m, d = b; yaw = math.degrees(math.atan2(-dr[1], dr[0])); out.append(dict(town=town, x=float(p[0]), z=float(p[1]), y=float(yr)+.03, yaw=yaw, there=False)); print(f'{town}: {p[0]:.0f},{p[1]:.0f} y {yr:.1f} yaw {yaw:.0f} on {name}, {d:.0f} m from its site, {rough:.1f} m of relief, woods {m}, cost {b[0]:.1f}')
if '-n' in sys.argv: sys.exit()
keep = cv2.dilate(RM.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
for s in out:
    if s['there']: continue
    j0, j1, i0, i1 = int((s['z']-62)/PX), int((s['z']+62)/PX)+2, int((s['x']-62)/PX), int((s['x']+62)/PX)+2; c, d = math.cos(math.radians(s['yaw'])), math.sin(math.radians(s['yaw']))
    jj, ii = np.mgrid[j0:j1, i0:i1]; X, Z = ii*PX-s['x'], jj*PX-s['z']; lx, lz = X*c-Z*d, X*d+Z*c                     # +x is out of the door
    far = np.hypot(np.maximum(np.abs(lx-7.)-20., 0), np.maximum(np.abs(lz)-18., 0)); w = np.clip(1-far/24., 0, 1); w = w*w*(3-2*w); h = H[j0:j1, i0:i1]; H[j0:j1, i0:i1] = np.where(keep[j0:j1, i0:i1], h, h*(1-w)+(s['y']-.04)*w)
np.clip(H/TOP*65535, 0, 65535).round().astype('<u2').tofile(os.path.join(MAP, 'rigit_world.raw'))
L = [l for l in tobj if ', rigit_deal_' not in l]; at = next(i for i, l in enumerate(L) if l.endswith('rigit_farm_Halvorsen_Farm'))+1; used = [n for n, w in enumerate(WANT) if w[3] == U]; mesh = lambda n: 'rigit_deal_'+('s' if WANT[n][3] == S else 'm' if WANT[n][3] == M else 'u%d' % (used.index(n) % 4))
L[at:at] = ['%.2f, %.2f, %.2f, 0, %.2f, 0, %s rigit_deal_%d' % (s['x'], s['y'], s['z'], s['yaw'], mesh(n), n) for n, s in enumerate(out)]
open(os.path.join(MAP, 'rigit_world.tobj'), 'w').write('\n'.join(L))
f = lambda k, v: k+' = {'+', '.join(v)+'};'
open(PLACES, 'w').write('// Generated by rigit/tools/world/deal_site.py: the dealers of Calder County, middle of the building; local +x is out of the door.\n'
    +f('const array<vector3> DEAL_POS', ('vector3(%.2f, %.2f, %.2f)' % (s['x'], s['y']+.02, s['z']) for s in out))+'\n'+f('const array<float> DEAL_YAW', ('%.2ff' % s['yaw'] for s in out))+'\n'+f('const array<string> DEAL_TOWN', ('"%s"' % s['town'] for s in out))+'\n'+f('const array<int> DEAL_KIND', (str(WANT[n][3]) for n in range(len(out))))+'      // 0 Solide, 1 Morizaki, 2 used\n')
