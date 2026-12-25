"""Forests: original low-poly tree meshes and density maps for the engine's paged forest system."""
import numpy as np, cv2, math, os, subprocess
from PIL import Image
from common import *
OUT = 'out/'
H = np.load('height_roads.npy'); RM = np.load('roadmask.npy'); px = W/(N-1)

# ---------- meshes ----------
PAL = {'bark': (104, 76, 54), 'pine': (46, 80, 48), 'spruce': (36, 66, 50), 'leaf': (86, 120, 52), 'leaf2': (110, 136, 58), 'birch': (206, 202, 190), 'leaf3': (134, 152, 66), 'bush': (78, 104, 50)}
names = list(PAL); pal = Image.new('RGB', (128, 16))
for i, n in enumerate(names): pal.paste(PAL[n], (i*12, 0, i*12+12, 16))
uv = {n: ((i*12+6)/128, 0.5) for i, n in enumerate(names)}

class M:
    def __init__(s): s.v = []; s.f = []
    def tri(s, a, b, c, col):
        n = np.cross(np.subtract(b, a), np.subtract(c, a)); n = n/(np.linalg.norm(n)+1e-9); k = len(s.v)
        for p in (a, b, c): s.v.append((*p, *n, *uv[col]))
        s.f.append((k, k+1, k+2))
    def cone(s, y0, y1, r, sides, col, rot=0):
        for i in range(sides):
            a0, a1 = rot+2*math.pi*i/sides, rot+2*math.pi*(i+1)/sides
            p0 = (r*math.cos(a0), y0, r*math.sin(a0)); p1 = (r*math.cos(a1), y0, r*math.sin(a1))
            s.tri(p0, (0, y1, 0), p1, col); s.tri(p1, (0, y0, 0), p0, col)
    def prism(s, y0, y1, r0, r1, sides, col, caps=False):
        for i in range(sides):
            a0, a1 = 2*math.pi*i/sides, 2*math.pi*(i+1)/sides
            b0 = (r0*math.cos(a0), y0, r0*math.sin(a0)); b1 = (r0*math.cos(a1), y0, r0*math.sin(a1))
            t0 = (r1*math.cos(a0), y1, r1*math.sin(a0)); t1 = (r1*math.cos(a1), y1, r1*math.sin(a1))
            s.tri(b0, t0, t1, col); s.tri(b0, t1, b1, col)
    def blob(s, cy, r, col, seed):
        g = np.random.default_rng(seed); t = (1+5**.5)/2
        V = [(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)]
        F = [(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
        V = [np.array(p)/np.linalg.norm(p)*r*g.uniform(0.82, 1.12)*np.array([1, 0.85, 1]) + np.array([0, cy, 0]) for p in V]
        for a, b, c in F: s.tri(V[a], V[c], V[b], col)
    def write(s, name, mat):
        x = [f'<mesh><submeshes><submesh material="{mat}" usesharedvertices="false" use32bitindexes="false" operationtype="triangle_list"><faces count="{len(s.f)}">']
        x += [f'<face v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in s.f]
        x.append(f'</faces><geometry vertexcount="{len(s.v)}"><vertexbuffer positions="true" normals="true" texture_coords="1" texture_coord_dimensions_0="2">')
        x += [f'<vertex><position x="{a:.3f}" y="{b:.3f}" z="{c:.3f}"/><normal x="{d:.3f}" y="{e:.3f}" z="{f:.3f}"/><texcoord u="{u:.3f}" v="{w:.3f}"/></vertex>' for a, b, c, d, e, f, u, w in s.v]
        x.append('</vertexbuffer></geometry></submesh></submeshes></mesh>')
        p = OUT+name; open(p+'.xml', 'w').write(''.join(x))
        subprocess.run(['OgreXMLConverter', '-q', '-log', '/tmp/ogx.log', p+'.xml', p], check=True); os.remove(p+'.xml')

import runpy; runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'trees.py'), run_name='__main__')      # the trees themselves
col = M(); col.prism(0, 3.0, 0.45, 0.45, 4, 'bark')          # trunk-only collision, 4 sides
col.write('rigit_tree_coll.mesh', 'rigit_leaf')

# ---------- where forests grow ----------
B = 2048; hb = cv2.resize(H, (B, B), interpolation=cv2.INTER_AREA); bpx = W/B
gy, gx = np.gradient(hb, bpx); slope = np.hypot(gx, gy)
v, u = (np.mgrid[0:B, 0:B]/(B-1)).astype(np.float32)
def big(seed, cells):
    z = np.random.default_rng(seed).standard_normal((cells, cells)).astype(np.float32); return cv2.resize(z, (B, B), interpolation=cv2.INTER_CUBIC)
patch = S(-0.35, 0.35, big(51, 60)*0.7 + big(52, 220)*0.3)               # clearings and stands
ok = (hb > 6) & (slope < 0.85)
road = (cv2.resize((RM > 0).astype(np.float32), (B, B), interpolation=cv2.INTER_AREA) > 0).astype(np.uint8)
road_d = cv2.distanceTransform((road == 0).astype(np.uint8), cv2.DIST_L2, 5)*bpx
water_d = cv2.distanceTransform((hb > 0.8).astype(np.uint8), cv2.DIST_L2, 5)*bpx
_b = np.load('buildings.npy'); town = np.zeros((B, B), np.float32)              # nothing grows on houses; woods come right up to the last garden
for x0, x1, z0, z1, *_ in _b: cv2.rectangle(town, (int(x0/bpx), int(z0/bpx)), (int(x1/bpx), int(z1/bpx)), 1.0, -1)
town = np.maximum((cv2.dilate(town, np.ones((3, 3), np.uint8)) > 0).astype(np.float32), S(.10, .30, cv2.GaussianBlur(town, (0, 0), 9)))
clear = S(12, 28, road_d)*S(6, 20, water_d)*(1-town)
import json as _js
for _s in (_js.load(open('venues.json')) if os.path.exists('venues.json') else []):          # and nothing on the drag strip or in the middle of a camp
    _x, _z = u*W-_s['x'], v*W-_s['z']; _a, _b = _x*_s['ex'][0]+_z*_s['ex'][1], _x*_s['ez'][0]+_z*_s['ez'][1]; clear *= S(3, 16, np.hypot(np.maximum(np.abs(_a)-_s['w']/2, 0), np.maximum(np.maximum(-_b-14, _b-_s['d']), 0)))
for _s in _js.load(open('sites.json')): clear *= S(46, 70, np.hypot(u*W-_s['x'], v*W-_s['z']))
for _s in _js.load(open('homes.json')): clear *= S(20 if _s['kind'] != 'warehouse' else 30, 34 if _s['kind'] != 'warehouse' else 46, np.hypot(u*W-_s['x'], v*W-_s['z']))
for _b in _js.load(open('tunnels.json')):                                      # no trunks through the first stretch of a tunnel
    _p = np.array(_b['xz'], float)
    for _q in (*_p[:4], *_p[-4:]): clear *= S(11, 17, np.hypot(u*W-_q[0], v*W-_q[1]))
dm = np.hypot(u-PEAK[0], v-PEAK[1])/MOUNTAIN_R
mountain_forest = S(0.95, 0.75, dm)*S(1750, 1500, hb)*S(0.25, 0.32, dm)    # the volcano's forested skirt
copses = S(.75, 1.15, big(61, 260)*.8+big(62, 90)*.5)*.85      # little woods between the fields
hill_forest = np.maximum(patch*S(30, 120, hb), copses*S(3, 12, hb))
base = np.clip(np.maximum(mountain_forest*(0.75+0.25*patch), hill_forest), 0, 1)*ok*clear
_c = CASCADES; _q = np.hypot((u-_c[0])/_c[2], (v-_c[1])/_c[3])+.10*big(81, 40); casc = S(1.12, .88, _q)          # Cascades State Forest: dense, tall and dark, with a clearing here and there
base = np.maximum(base, casc*(hb > 4)*(slope < 1.0)*S(6, 16, road_d)*S(5, 14, water_d)*(1-town)*(.80+.2*patch)*(1-.85*S(1.15, 1.5, big(82, 150))))
conifer = np.maximum(S(450, 900, hb+big(53, 80)*120), casc*.92)
# the wild north: evergreens over the whole mountain and the hills behind the gorge, up to a ragged tree line; the steepest rock stays bare, brush goes on above the trees
north = S(.58, .47, v); steep = S(1.50, 1.05, slope+.10*big(83, 500)); line_ = hb+big(84, 70)*110+big(85, 400)*50; stand = S(-1.05, -.15, big(86, 75)*.7+big(87, 260)*.45); quiet = S(6, 16, road_d)*S(6, 20, water_d)*(1-town)
wild = north*steep*(hb > 5)*quiet*S(12, 28, road_d); wood_n = wild*S(1950, 1500, line_)*stand*(.64+.24*patch); base = np.maximum(base, wood_n); conifer = np.maximum(conifer, north*S(120, 420, hb+big(53, 80)*90)*.95); brush_n = wild*S(2650, 2100, line_)*(.20+.45*S(-.3, .8, big(88, 330)))
lone = S(1.25, 1.9, big(89, 900))*ok*clear*S(60, 160, road_d)*(1-np.clip(base*2, 0, 1))      # a tree by itself in a field
# farm country: hedges and rows of trees between the lots, bushes at the edge of the woods
lot, edge, h_ = parcels(B); farm = S(420, 300, hb)*S(4, 9, hb)*S(.16, .09, slope)*clear*(1-np.clip(base*3, 0, 1)); rim = S(20, 8, edge)
rowk = h_(lot, lot//7, 3); hedge = farm*rim*(rowk < .5); trees_ = farm*rim*((rowk > .35) & (rowk < .7))
soft = cv2.GaussianBlur(base.astype(np.float32), (0, 0), 2.2); fringe = np.clip(soft*2.2, 0, 1)*(1-np.clip(base*1.6, 0, 1))*ok*clear
verge = S(60, 24, road_d)*S(9, 14, road_d)*S(-.1, .5, big(77, 300))*ok*(1-town)*(water_d > 20)*S(700, 500, hb)
mix = S(-.2, .5, big(71, 120))
layers = {'spruce': base*conifer*0.55, 'pine': base*(0.35+0.3*conifer)*0.6, 'oak': np.maximum.reduce([base*(1-conifer)*(.62-.2*mix), trees_*.42, lone*.30]), 'birch': np.maximum(base*(1-.7*conifer)*(.10+.42*mix), verge*.05), 'bush': np.maximum.reduce([hedge*1.0, fringe*.75, verge*.60, base*(.24-.08*north), brush_n*(1-.8*np.clip(base*1.4, 0, 1)), lone*.35])}
np.save('woods.npy', cv2.GaussianBlur(np.clip(layers['spruce']+layers['pine']+layers['oak']+layers['birch'], 0, 1).astype(np.float32), (0, 0), 1.5))     # for the colour of the ground
tobj = ['', '// forests (generated by forests.py)']
HD = 0.55                                 # trees per 10x10 m cell at full density (~5500 per km2)
_drop = cv2.GaussianBlur(np.clip((slope-.62)/.4, 0, 1), (0, 0), 1.5); _low = hb < cv2.GaussianBlur(hb, (0, 0), 5)-2.       # rocks: on the steep, and lying where they came to rest under it
rocks = np.clip(np.clip(_drop, 0, 1)*(slope < 1.5)*.75+cv2.GaussianBlur(np.clip(_drop, 0, 1), (0, 0), 4)*_low*1.3+S(900, 1700, hb)*.16*S(-.2, .6, big(91, 260))+S(-.1, .9, big(92, 420))*S(26, 7, water_d)*S(60, 160, hb)*.35, 0, 1)*S(9, 13, road_d)*S(3, 8, water_d)*(1-town)*(hb > 3)
near = (road_d < 34).astype(np.float32)   # only trees close to roads get collisions, to keep the game fast
total = 0; coll = 0
for name, d in layers.items():
    d = np.clip(d, 0, 1)
    for part, mask, cm in ((('near', near, 'rigit_tree_coll.mesh'), ('far', 1-near, '')) if name != 'bush' else (('all', np.ones_like(near), ''),)):
        dd = d*mask
        Image.fromarray((dd*255).astype(np.uint8), 'L').convert('RGB').save(OUT+f'rigit_forest_{name}_{part}.png')
        n = float(dd.sum()*bpx*bpx/100*(HD if name != 'bush' else 1.1)); print('  %-7s %-5s %8.0f' % (name, part, n)); total += n; coll += n if cm else 0
        tobj.append(f'trees 0, 360, 0.7, 1.4, {HD if name != 'bush' else 1.1}, 120, 1600, rigit_tree_{name}.mesh none rigit_forest_{name}_{part}.png -10 {cm}'.rstrip())
for part, mask, cm in (('near', near, 'rigit_tree_rock_coll.mesh'), ('far', 1-near, '')):
    dd = rocks*mask; Image.fromarray((dd*255).astype(np.uint8), 'L').convert('RGB').save(OUT+f'rigit_forest_rock_{part}.png'); print('  rocks   %-5s %8.0f' % (part, float(dd.sum()*bpx*bpx/100*.42))); tobj.append(f'trees 0, 360, 0.55, 2.3, 0.42, 120, 1600, rigit_tree_rock.mesh none rigit_forest_rock_{part}.png -10 {cm}'.rstrip())
print('approx trees %.0f, with collisions %.0f' % (total, coll))
# trees in gardens, parks and yards, placed with the houses: x z scale species, see terrain/Forest.cpp
import pickle as _pk, struct as _st
_sp = ['oak', 'oak_2', 'oak_3', 'birch', 'spruce', 'spruce_2', 'bush_2']; _ht = [11., 13.5, 10.5, 12., 15., 12., 2.2]; _rg = np.random.default_rng(5); _g = _pk.load(open('gardens.pkl', 'rb')) if os.path.exists('gardens.pkl') else []
with open(OUT+'rigit_gardens.bin', 'wb') as _f:
    _f.write(b'RITG'+_st.pack('<I', len(_g)))
    for _x, _z, _h, _k in _g: _s = int(_rg.choice([4, 5]) if _k == 'leafP' else _rg.choice([0, 1, 2, 3], p=[.34, .22, .26, .18])); _f.write(_st.pack('<fffI', _x, _z, float(np.clip(_h*1.12/_ht[_s], .36, 1.3)), _s))
open('forests.tobj', 'w').write('\n'.join(tobj)+'\n')
