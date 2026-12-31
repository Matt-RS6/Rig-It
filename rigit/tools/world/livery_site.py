"""Puts the livery shops on the finished map: Redfield near the garage, Ashburn twice, and the bigger towns.
Run after pack.py (it changes the packed files, so it can also be run by itself on a map that is already there):

    python3 livery_site.py [work folder]          work folder: roads.json, roadmask.npy, buildings.npy, sites.json, stations.json

Picks flat, open ground beside a street, levels a pad to the road in rigit_world.raw, adds the building to
rigit_world.tobj and writes where it is to scripts/rigit_livery_places.as. A shop that stands on the map already stays where it is:
only towns without one get one. After a pack.py, which makes a map without any, all of them are put back where they were."""
import os, sys, re, json, math, shutil, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); RIG = os.path.join(HERE, '..', '..'); MAP = os.path.join(RIG, 'content', 'world')
WORK = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('RIGIT_WORLD', '/home/claude/world11')
W, N = 32768.0, 4097; PX = W/(N-1); FRONT = 25.0                # middle of the shop to the middle of the road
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
    if len(p) == 7 and p[0].strip().replace('.', '').isdigit() and not re.search(r'rigit_(bld|det|glow|livery|tunnel)', p[6]): things.append((float(p[0]), float(p[2])))
# and what only the scripts and the parked cars know of: showrooms, lots, camps, start and finish lines, parking places
for f in os.listdir(os.path.join(RIG, 'scripts')):
    if f.endswith('.as') and f != 'rigit_livery_places.as': things += [(float(a), float(b)) for a, b in re.findall(r'vector3\(\s*([\d.]+)f?,\s*[-\d.]+f?,\s*([\d.]+)f?\)', open(os.path.join(RIG, 'scripts', f)).read()) if float(a) > 600 and float(b) > 600]
things = np.array(things); q = open(os.path.join(MAP, 'rigit_parked.bin'), 'rb').read(); q = np.frombuffer(q, np.dtype([('p', '<f4', 3), ('a', 'u1'), ('k', 'u1'), ('b', '<u2')]), offset=8); PARKED = np.stack([q['p'][:, 0], q['p'][:, 2]], -1)

AVOID = ((7680, 23000, 230), (9319, 26311, 150))                 # the lawn of the Capitol, a park in Dunmore
OLD = ((21036.28, 20816.02), (26370.30, 16400.50))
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
                jj, kk = np.mgrid[j-3:j+4, k-3:k+4]; q = np.stack([kk*PX-p[0], jj*PX-p[1]], -1); back = q@n
                if (RM[jj, kk] & (back > -13)).any(): continue                         # another road behind or beside it
                if np.hypot(np.maximum(np.maximum(B[:, 0]-p[0], p[0]-B[:, 1]), 0), np.maximum(np.maximum(B[:, 2]-p[1], p[1]-B[:, 3]), 0)).min() < 17: continue
                if np.hypot(PARKED[:, 0]-p[0], PARKED[:, 1]-p[1]).min() < 24: continue
                if np.hypot(things[:, 0]-p[0], things[:, 1]-p[1]).min() < 45 or any(math.hypot(p[0]-s['x'], p[1]-s['z']) < 60 for s in SITES+STATIONS+taken): continue
                m = trees[int((p[1]-22)/16):int((p[1]+22)/16)+1, int((p[0]-22)/16):int((p[0]+22)/16)+1].max(); win = H[jj, kk]; yr = H[int(xz[i][1]/PX+.5), int(xz[i][0]/PX+.5)]
                if min(win.min(), yr) < 52: continue                                   # the sea is at 50
                y2, y1 = H[int(xz[i+2][1]/PX+.5), int(xz[i+2][0]/PX+.5)], H[int(xz[i-2][1]/PX+.5), int(xz[i-2][0]/PX+.5)]
                cost = np.ptp(win)+abs(win.mean()-yr)*1.5+abs(y2-y1)*2.5+m/12.+d[i]/far*3+(0 if r['cls'] != 'state' else 1)
                if min(math.hypot(p[0]-a, p[1]-b) for a, b in OLD) < 12: cost -= 100          # where it always was, when that still works
                if best is None or cost < best[0]: best = (cost, p, -n, yr, r['name'], float(np.ptp(win)), int(m), float(d[i]))
    return best
PLACES = os.path.join(RIG, 'scripts', 'rigit_livery_places.as'); o = open(PLACES).read() if os.path.exists(PLACES) else ''; had = re.findall(r'"([^"]+)"', o.split('LV_TOWN')[1]) if 'LV_TOWN' in o else []
at_ = [tuple(map(float, q)) for q in re.findall(r'vector3\(([\d.]+), ([\d.]+), ([\d.]+)\)', o)]; yaw_ = [float(q) for q in re.findall(r'(-?[\d.]+)f', o.split('LV_YAW')[1].split('}')[0])] if had else []; stands = '\n'.join(tobj).count(', rigit_livery_shop ') > 0
out = [dict(town=t, x=a[0], y=a[1]-.02, z=a[2], yaw=y, there=stands) for t, a, y in zip(had, at_, yaw_)]
WANT = [('Redfield', 60, 900), ('Ashburn', 60, 1500), ('Westfield', 60, 1500), ('Pinecrest', 60, 1100), ('Millbrook', 60, 1100), ('Northshore', 60, 1100), ('Elk Ridge', 60, 1100), ('Dunmore', 60, 1100), ('Fairhaven', 60, 1100), ('Southport', 60, 1100), ('Ashburn', 1700, 3600)]      # the second one in Ashburn is for the other side of downtown
for n, (town, near, far) in enumerate(WANT):
    if n < len(out): assert out[n]['town'] == town, out[n]; continue
    s = next(s for s in SITES if s['town'] == town); b = pick(np.array([s['x'], s['z']]), near, far, out)
    if not b: print('no place in '+town); continue
    _, p, dr, yr, name, rough, m, d = b; yaw = math.degrees(math.atan2(-dr[1], dr[0])); out.append(dict(town=town, x=float(p[0]), z=float(p[1]), y=float(yr)+.03, yaw=yaw, there=False)); print(f'{town}: {p[0]:.0f},{p[1]:.0f} y {yr:.1f} yaw {yaw:.0f} on {name}, {d:.0f} m from its site, {rough:.1f} m of relief, woods {m}, cost {b[0]:.1f}')
if '-n' in sys.argv: sys.exit()
keep = cv2.dilate(RM.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
for s in out:
    if s['there']: continue
    r0, r1 = 23, 50; j0, j1, i0, i1 = int((s['z']-r1)/PX), int((s['z']+r1)/PX)+2, int((s['x']-r1)/PX), int((s['x']+r1)/PX)+2
    jj, ii = np.mgrid[j0:j1, i0:i1]; w = np.clip((r1-np.hypot(ii*PX-s['x'], jj*PX-s['z']))/(r1-r0), 0, 1); w = w*w*(3-2*w); h = H[j0:j1, i0:i1]
    H[j0:j1, i0:i1] = np.where(keep[j0:j1, i0:i1], h, h*(1-w)+(s['y']-.04)*w)
np.clip(H/TOP*65535, 0, 65535).round().astype('<u2').tofile(os.path.join(MAP, 'rigit_world.raw'))
L = [l for l in tobj if 'rigit_livery_shop' not in l]; at = next(i for i, l in enumerate(L) if l.endswith('rigit_farm_Halvorsen_Farm'))+1
L[at:at] = ['%.2f, %.2f, %.2f, 0, %.2f, 0, rigit_livery_shop rigit_livery_shop_%s%s' % (s['x'], s['y'], s['z'], s['yaw'], s['town'].replace(' ', '_'), '' if s['town'] not in [q['town'] for q in out[:n]] else '_2') for n, s in enumerate(out)]
open(os.path.join(MAP, 'rigit_world.tobj'), 'w').write('\n'.join(L))
f = lambda k, v: k+' = {'+', '.join(v)+'};'
open(os.path.join(RIG, 'scripts', 'rigit_livery_places.as'), 'w').write('// Generated by rigit/tools/world/livery_site.py: the livery shops of Calder County, middle of the bay; local +x is out of the door.\n'
    +f('array<vector3> LV_SHOP', ('vector3(%.2f, %.2f, %.2f)' % (s['x'], s['y']+.02, s['z']) for s in out))+'\n'+f('array<float> LV_YAW', ('%.2ff' % s['yaw'] for s in out))+'\n'+f('array<string> LV_TOWN', ('"%s"' % s['town'] for s in out))+'\n')
