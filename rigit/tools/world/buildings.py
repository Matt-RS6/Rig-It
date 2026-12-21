"""City buildings: batched meshes per 1 km tile, box collisions, facade textures and materials."""
import numpy as np, cv2, math, os, subprocess
from PIL import Image
from common import *
H = np.load('height_roads.npy'); RM = np.load('roadmask.npy'); MK = np.load('masks.npy'); px = W/(N-1)
OUT = 'out/'; OFF = 50.0
rng = np.random.default_rng(7)
import glob as _g
for _f in _g.glob(OUT+'rigit_bld_*_*.*'): os.remove(_f)   # tiles from earlier layouts
water = (H < 0.6)
road_d = cv2.distanceTransform((RM == 0).astype(np.uint8), cv2.DIST_L2, 5)*px      # metres to nearest road surface
water_d = cv2.distanceTransform((~water).astype(np.uint8), cv2.DIST_L2, 5)*px

def at(a, x, z): return a[np.clip(int(z/px+.5), 0, N-1), np.clip(int(x/px+.5), 0, N-1)]
def ground(x0, x1, z0, z1):
    i0, i1 = int(x0/px), int(x1/px)+2; j0, j1 = int(z0/px), int(z1/px)+2
    p = H[j0:j1, i0:i1]; return p.min(), p.max()

B = []   # (x0, x1, z0, z1, ybase, ytop, style)
import json
STATIONS = json.load(open('stations.json')); SITES = json.load(open('sites.json'))
def try_place(x, z, w, d, hgt, style, clear):
    if any(math.hypot(x-st['x'], z-st['z']) < 55 for st in STATIONS) or any(math.hypot(x-st['x'], z-st['z']) < 58 for st in SITES): return False
    if at(road_d, x, z) < max(w, d)/2 + clear or at(water_d, x, z) < max(w, d)/2 + 8: return False
    lo, hi = ground(x-w/2, x+w/2, z-d/2, z+d/2)
    if hi-lo > 3.5 or lo < 0.8: return False
    B.append((x-w/2, x+w/2, z-d/2, z+d/2, lo-0.6, hi+hgt, style)); return True

def zone(cx, cy, R, spacing, kind_fn, jitter=0.3):
    c = np.array([cx, cy])*W; n = int(R*W/spacing)
    for i in range(-n, n+1):
        for j in range(-n, n+1):
            x = c[0]+i*spacing+rng.uniform(-jitter, jitter)*spacing; z = c[1]+j*spacing+rng.uniform(-jitter, jitter)*spacing
            r = math.hypot(x-c[0], z-c[1])/(R*W)
            if r > 1: continue
            k = kind_fn(x/W, z/W, r)
            if k: try_place(x, z, *k)

# Harbor City
du = ((DOWNTOWN[0]+DOWNTOWN[1])/2, (DOWNTOWN[2]+DOWNTOWN[3])/2)
def harbor(u, v, r):
    dd = math.hypot(u-du[0], v-du[1])/0.03
    if dd < 1.0:  return (rng.uniform(26, 44), rng.uniform(26, 44), rng.uniform(60, 240)*(1.2-dd*0.7), 'office', 6)
    if dd < 2.2:  return (rng.uniform(22, 36), rng.uniform(22, 36), rng.uniform(14, 45), rng.choice(['brick', 'office']), 5)
    if rng.random() < 0.15: return (rng.uniform(30, 60), rng.uniform(30, 60), rng.uniform(8, 14), 'warehouse', 6)
    return (rng.uniform(10, 15), rng.uniform(10, 15), rng.uniform(6, 9), 'house', 7)
import json as _j
CORE = _j.load(open('roadinfo.json'))['core']
def in_core(x, z): return CORE[0]*W <= x <= CORE[1]*W and CORE[2]*W <= z <= CORE[3]*W
def harbor_dense(u, v, r):
    # packed lots: 4-6 m gaps between buildings read as alleys
    dd = math.hypot(u-du[0], v-du[1])/0.03
    if dd < 1.0:  return (rng.uniform(19, 22), rng.uniform(19, 22), rng.uniform(70, 260)*(1.2-dd*0.7), 'office', 3.0)
    if dd < 2.4:  return (rng.uniform(17, 21), rng.uniform(17, 21), rng.uniform(18, 60), rng.choice(['brick', 'office', 'brick']), 3.0)
    return (rng.uniform(14, 19), rng.uniform(14, 19), rng.uniform(10, 22), 'brick', 3.0)
def harbor_metro(u, v, r):
    if in_core(u*W, v*W): return None
    if rng.random() < 0.12: return (rng.uniform(30, 55), rng.uniform(30, 55), rng.uniform(8, 14), 'warehouse', 4)
    if rng.random() < 0.35: return (rng.uniform(12, 16), rng.uniform(16, 22), rng.uniform(9, 13), 'brick', 3.5)   # three-flats
    return (rng.uniform(9, 12), rng.uniform(11, 15), rng.uniform(6, 8.5), 'house', 3.5)
c0 = ((CORE[0]+CORE[1])/2, (CORE[2]+CORE[3])/2)
zone(c0[0], c0[1], 0.075, 24, lambda u, v, r: harbor_dense(u, v, r) if in_core(u*W, v*W) else None, jitter=0.05)
zone(CITIES['Harbor City'][0], CITIES['Harbor City'][1], CITIES['Harbor City'][3]*1.0, 26, harbor_metro, jitter=0.12)
# Westfield
def capital(u, v, r):
    if r < 0.12: return None
    if r < 0.30: return (rng.uniform(24, 40), rng.uniform(24, 40), rng.uniform(15, 32), rng.choice(['brick', 'office']), 6)
    if r < 0.55: return (rng.uniform(16, 26), rng.uniform(16, 26), rng.uniform(8, 18), 'brick', 6)
    return (rng.uniform(10, 14), rng.uniform(10, 14), rng.uniform(6, 8), 'house', 7)
zone(CAPITOL[0], CAPITOL[1], CITIES['Westfield'][3]*0.8, 36, capital)
# towns
for name, (cu, cv, kind, r) in CITIES.items():
    if kind != 'town': continue
    zone(cu, cv, r*1.0, 30, lambda u, v, rr: (rng.uniform(16, 26), rng.uniform(14, 22), rng.uniform(7, 11), 'brick', 5) if rr < 0.25
         else (rng.uniform(9, 13), rng.uniform(9, 13), rng.uniform(5.5, 7.5), 'house', 6))
# suburbs: houses along the streets, thinning out with distance; farmsteads along the farm roads
RJ = _j.load(open('roads.json'))
for rd in RJ:
    nm = rd['name']
    if not (nm.endswith(' suburbs') or nm.endswith(' farm roads')): continue
    city = nm.rsplit(' ', 1 if nm.endswith('suburbs') else 2)[0]
    cu, cv, kind, r = CITIES[city]; f_u, f_s, f_r = FADE[kind]
    xz = np.array(rd['xz']); seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xz, axis=0), axis=1))]
    farm = nm.endswith('farm roads'); step = 300 if farm else 26
    for s_ in np.arange(15, seg[-1]-15, step):
        k = np.searchsorted(seg, s_); k = min(max(k, 1), len(xz)-1)
        p = xz[k-1] + (xz[k]-xz[k-1])*((s_-seg[k-1])/max(seg[k]-seg[k-1], 1e-3))
        t = (xz[k]-xz[k-1]); t = t/np.linalg.norm(t); n = np.array([-t[1], t[0]])
        dist = math.hypot(p[0]-cu*W, p[1]-cv*W)/(r*W)
        for side in (1, -1):
            if farm:
                if rng.random() > 0.4: continue
                q = p + n*side*45
                try_place(q[0], q[1], rng.uniform(10, 13), rng.uniform(9, 12), rng.uniform(6, 8), 'house', 4)
                q2 = q + t*30 + n*side*12
                try_place(q2[0], q2[1], rng.uniform(16, 22), rng.uniform(11, 15), rng.uniform(7, 10), 'warehouse', 4)
            else:
                dens = np.clip(1.1 - 0.75*(dist-f_u)/(f_s-f_u), 0.25, 1.0)
                if rng.random() > dens: continue
                q = p + n*side*rng.uniform(16, 19)
                try_place(q[0], q[1], rng.uniform(9, 12), rng.uniform(10, 14), rng.uniform(5.5, 8), 'house', 4)
print(len(B), 'buildings')

# ---- facade textures (original, procedural) ----
def tex(name, f):
    a = np.zeros((256, 256, 3), np.float32); f(a); Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(OUT+f'rigit_bld_{name}.png')
def office(a):     # 4 m floors, 2 m mullion spacing: texture covers 8 m x 8 m (4 x 2 cells)
    a[:] = (70, 92, 110); y, x = np.mgrid[0:256, 0:256]
    a[(x % 64 < 4) | (y % 128 < 10)] = (170, 172, 175); a[(y % 128 > 118)] = (150, 152, 155)
    a += np.random.default_rng(1).normal(0, 4, a.shape)
def brick(a):
    a[:] = (138, 74, 58); y, x = np.mgrid[0:256, 0:256]
    a[(y % 16 < 2) | (((x + (y//16 % 2)*16) % 32) < 2)] = (170, 160, 150)
    win = ((x % 128 > 40) & (x % 128 < 88) & (y % 128 > 40) & (y % 128 < 100)); a[win] = (60, 74, 86); a[win & (y % 128 < 44)] = (200, 200, 200)
def house(a):
    a[:] = (214, 206, 184); y, x = np.mgrid[0:256, 0:256]; a[y % 16 < 2] = (180, 172, 152)
    win = ((x % 128 > 44) & (x % 128 < 84) & (y > 90) & (y < 160)); a[win] = (70, 84, 96)
def warehouse(a):
    a[:] = (160, 165, 168); y, x = np.mgrid[0:256, 0:256]; a[x % 16 < 3] = (130, 134, 138)
def roof(a):
    a[:] = (82, 82, 84); a += np.random.default_rng(2).normal(0, 9, a.shape)
for n, f in dict(office=office, brick=brick, house=house, warehouse=warehouse, roof=roof).items(): tex(n, f)
TILE = dict(office=8.0, brick=8.0, house=8.0, warehouse=8.0)
STYLES = ['office', 'brick', 'house', 'warehouse']
mat = []
for n in STYLES + ['roof', 'dome']:
    t = 'rigit_bld_roof.png' if n == 'dome' else f'rigit_bld_{n}.png'
    col = '0.85 0.82 0.70' if n == 'dome' else '1 1 1'
    mat.append(f"material rigit_bld_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient {col}\n      diffuse {col}\n      texture_unit\n      {{\n        texture {t}\n        tex_address_mode wrap\n        filtering trilinear\n      }}\n    }}\n  }}\n}}\n")
open(OUT+'rigit_buildings.material', 'w').write('\n'.join(mat))

# ---- meshes per 1 km tile ----
def box_geom(b):
    x0, x1, z0, z1, y0, y1, st = b; V = {st: [], 'roof': []}
    walls = [((x0, z1), (x1, z1), (0, 0, 1)), ((x1, z1), (x1, z0), (1, 0, 0)), ((x1, z0), (x0, z0), (0, 0, -1)), ((x0, z0), (x0, z1), (-1, 0, 0))]
    t = TILE[st]; L = []
    for (ax, az), (bx, bz), n in walls:
        w = math.hypot(bx-ax, bz-az)
        quad = [((ax, y0, az), (0, (y1-y0)/t)), ((bx, y0, bz), (w/t, (y1-y0)/t)), ((bx, y1, bz), (w/t, 0)), ((ax, y1, az), (0, 0))]
        V[st].append((quad, n))
    V['roof'].append(([((x0, y1, z1), (0, 0)), ((x1, y1, z1), (1, 0)), ((x1, y1, z0), (1, 1)), ((x0, y1, z0), (0, 1))], (0, 1, 0)))
    return V

def write_mesh(name, quads_by_mat):
    x = ['<mesh><submeshes>']
    for m, quads in quads_by_mat.items():
        if not quads: continue
        vs = []; fs = []
        for quad, n in quads:
            b = len(vs)
            for (p, uv) in quad: vs.append((*p, *n, *uv))
            fs += [(b, b+1, b+2), (b, b+2, b+3)]
        x.append(f'<submesh material="rigit_bld_{m}" usesharedvertices="false" use32bitindexes="{"true" if len(vs) > 65000 else "false"}" operationtype="triangle_list"><faces count="{len(fs)}">')
        x += [f'<face v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in fs]
        x.append(f'</faces><geometry vertexcount="{len(vs)}"><vertexbuffer positions="true" normals="true" texture_coords="1" texture_coord_dimensions_0="2">')
        x += [f'<vertex><position x="{a:.2f}" y="{b:.2f}" z="{c:.2f}"/><normal x="{d}" y="{e}" z="{f}"/><texcoord u="{u:.3f}" v="{v:.3f}"/></vertex>' for a, b, c, d, e, f, u, v in vs]
        x.append('</vertexbuffer></geometry></submesh>')
    x.append('</submeshes></mesh>'); p = OUT+name; open(p+'.xml', 'w').write(''.join(x))
    subprocess.run(['OgreXMLConverter', '-q', '-log', '/tmp/ogx.log', p+'.xml', p], check=True); os.remove(p+'.xml')

def dome(cx, cz, y0):
    """The capitol: a wide base block, a drum and a stepped dome."""
    Q = {'brick': [], 'roof': [], 'dome': []}
    for b in [(cx-70, cx+70, cz-35, cz+35, y0, y0+24, 'brick'), (cx-22, cx+22, cz-22, cz+22, y0+24, y0+40, 'brick')]:
        for k, q in box_geom(b).items(): Q[k] += q
    segs = 24; rings = [(22, 40), (21, 46), (18, 52), (13, 57), (7, 60), (0.5, 61.5)]
    for (r0, h0), (r1, h1) in zip(rings, rings[1:]):
        for s in range(segs):
            a0, a1 = 2*math.pi*s/segs, 2*math.pi*(s+1)/segs
            P = lambda r, a, hh: (cx+r*math.cos(a), y0+hh, cz+r*math.sin(a))
            n = (math.cos((a0+a1)/2), 0.6, math.sin((a0+a1)/2))
            Q['dome'].append(([(P(r0, a0, h0), (0, 1)), (P(r0, a1, h0), (1, 1)), (P(r1, a1, h1), (1, 0)), (P(r1, a0, h1), (0, 0))], n))
    return Q

np.save("buildings.npy", np.array([b[:6] for b in B], np.float32))
tiles = {}
for b in B: tiles.setdefault((int((b[0]+b[1])/2//1024), int((b[2]+b[3])/2//1024)), []).append(b)
cx, cz = CAPITOL[0]*W, CAPITOL[1]*W; cy, _ = ground(cx-70, cx+70, cz-35, cz+35)
tobj = ['', '// buildings (generated by buildings.py)']
for (ti, tj), bl in tiles.items():
    Q = {s: [] for s in STYLES+['roof']}
    for b in bl:
        for k, q in box_geom(b).items(): Q[k] += q
    name = f'rigit_bld_{ti}_{tj}'
    write_mesh(name+'.mesh', Q)
    od = [name+'.mesh', '1, 1, 1', 'standard']
    for x0, x1, z0, z1, y0, y1, st in bl:
        od += ['beginbox', f'boxcoords {x0:.2f}, {x1:.2f}, {y0:.2f}, {y1:.2f}, {z0:.2f}, {z1:.2f}', 'stdfriction concrete', 'endbox']
    od.append('end'); open(OUT+name+'.odef', 'w').write('\n'.join(od)+'\n')
    tobj.append(f'0, {OFF}, 0, 0, 0, 0, {name}')
# capitol
Q = dome(cx, cz, cy-0.5); write_mesh('rigit_capitol.mesh', Q)
open(OUT+'rigit_capitol.odef', 'w').write('\n'.join(['rigit_capitol.mesh', '1, 1, 1', 'standard',
    'beginbox', f'boxcoords {cx-70:.2f}, {cx+70:.2f}, {cy-0.5:.2f}, {cy+24:.2f}, {cz-35:.2f}, {cz+35:.2f}', 'stdfriction concrete', 'endbox', 'end'])+'\n')
tobj.append(f'0, {OFF}, 0, 0, 0, 0, rigit_capitol')

# gas station: built in local coords, road at local z = -24, shop behind the canopy
S_BOXES = [(-9, 9, 6, 18, 0, 4.5, 'brick'),            # shop
           (-11, 11, -9, 3, 5.2, 5.8, 'warehouse'),     # canopy
           (-8.3, -7.7, -6.3, -5.7, 0, 5.2, 'warehouse'), (7.7, 8.3, -6.3, -5.7, 0, 5.2, 'warehouse'),
           (-8.3, -7.7, -0.3, 0.3, 0, 5.2, 'warehouse'), (7.7, 8.3, -0.3, 0.3, 0, 5.2, 'warehouse'),
           (-4.4, -3.6, -3.25, -2.75, 0, 1.7, 'office'), (3.6, 4.4, -3.25, -2.75, 0, 1.7, 'office')]   # pumps
Q = {s: [] for s in STYLES+['roof']}
for x0, x1, z0, z1, y0, y1, st in S_BOXES:
    for k, q in box_geom((x0, x1, z0, z1, y0-0.3, y1, st)).items(): Q[k] += q
write_mesh('rigit_gas_station.mesh', Q)
od = ['rigit_gas_station.mesh', '1, 1, 1', 'standard']
for x0, x1, z0, z1, y0, y1, st in S_BOXES:
    if y0 > 1: continue                       # drive under the canopy
    od += ['beginbox', f'boxcoords {x0}, {x1}, {y0-0.3}, {y1}, {z0}, {z1}', 'stdfriction concrete', 'endbox']
open(OUT+'rigit_gas_station.odef', 'w').write('\n'.join(od+['end'])+'\n')
for i, st in enumerate(STATIONS):
    yaw = math.degrees(math.atan2(-st['dirz'], st['dirx'])) + (0 if st['side'] > 0 else 180)
    tobj.append(f"{st['x']:.2f}, {st['y']+OFF:.2f}, {st['z']:.2f}, 0, {yaw:.1f}, 0, rigit_gas_station station_{i}")
    # two gas cans on the forecourt
    for k in (-1, 1):
        a = math.radians(yaw); lx, lz = 6.0*k, 2.0
        gx = st['x'] + lx*math.cos(a) + lz*math.sin(a); gz = st['z'] - lx*math.sin(a) + lz*math.cos(a)
        tobj.append(f"{gx:.2f}, {st['y']+OFF+0.4:.2f}, {gz:.2f}, 0, {yaw:.1f}, 0, load rigit_gascan.load")
# ---- the garage, depots and the farm ----
import sys; sys.path.insert(0, '/home/claude/rig-it/rigit/tools'); import build_places; build_places.build(OUT)
for st in SITES:
    o = {'garage': 'rigit_garage', 'depot': 'rigit_depot', 'farm': 'rigit_farm'}[st['kind']]
    tobj.append(f"{st['x']:.2f}, {st['y']+OFF:.2f}, {st['z']:.2f}, 0, {st['yaw']:.2f}, 0, {o} {o}_{st['town'].replace(' ', '_')}")
    if st['kind'] == 'garage': tobj.append(f"{st['x']:.2f}, {st['y']+OFF+0.02:.2f}, {st['z']:.2f}, 0, {st['yaw']:.2f}, 0, truck rigit_lift.truck")
open('objects.tobj', 'w').write('\n'.join(tobj)+'\n')
print(len(tiles), 'tiles')
