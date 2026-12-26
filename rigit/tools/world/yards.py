"""The six junk yards on the finished map, on the lots yard_site.py found.  yards.py WORLDDIR
A sheet metal fence with an open gate; behind it the stacked shells of the traffic cars, which also hide the back, where rigit_junk.as puts the real wrecks once you are inside.
Writes rigit_yard_<k>.mesh/.odef, rigit_yard.material/.png, the lines in rigit_world.tobj and scripts/rigit_yards.as, and takes trees and gardens out of the lots. Can be run again."""
import sys, os, re, json, math, struct, random, subprocess, numpy as np, cv2, xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); RIG = os.path.join(HERE, '..', '..'); MAP = os.path.join(RIG, 'content', 'world')+'/'; WORK = sys.argv[1]; W, N, OFF = 32768., 4097, 50.; PX = W/(N-1); DEEP, HALF, GATE, TALL = 45., 14.5, 3.6, 3.0
sys.path.insert(0, os.path.join(RIG, 'tools')); from build_places import Mesh, odef, sign
NAME = {'Maple Bend': 'Bend Auto Salvage', 'Copper Fork': 'Copper Fork Wrecking', 'Sunfield': 'Sunfield U-Pull', 'Dunmore': 'Dunmore Scrap & Iron', 'Pinecrest': 'Pine Hollow Parts', 'Millbrook': 'Millbrook Salvage'}
H = np.load(WORK+'/height_roads.npy', mmap_mode='r'); Y = json.load(open(WORK+'/yards.json'))
def hs(x, z): x, z = x/PX, z/PX; i, j = int(x), int(z); u, v = x-i, z-j; return float(H[j, i]*(1-u)*(1-v)+H[j, i+1]*u*(1-v)+H[j+1, i]*(1-u)*v+H[j+1, i+1]*u*v)
# ---- one small picture with every colour in it, so a whole yard is two batches
PAINT = [(142, 60, 46), (96, 110, 122), (166, 158, 138), (62, 84, 74), (120, 88, 58), (58, 66, 96), (176, 146, 74), (112, 112, 110), (88, 44, 40), (138, 150, 152)]; rest = cv2.imread(os.path.join(RIG, 'items', 'rigit_cars.png'))[..., ::-1]; rh, rw = rest.shape[:2]
COL = PAINT+[tuple(int(c) for c in rest[int((j+.5)/4*rh), int((i+.5)/4*rw)]) for j in range(4) for i in range(4)]; base = len(PAINT); FLAT = dict(wood=(112, 84, 56), dark=(44, 44, 46), steel=(122, 126, 128), roof=(98, 58, 44), wall=(150, 146, 128), glass=(52, 66, 76)); names = list(FLAT); COL += [FLAT[k] for k in names]
im = np.zeros((64, 64, 3), np.uint8)
for k, c in enumerate(COL): im[k//8*8:k//8*8+8, k % 8*8:k % 8*8+8] = c
cv2.imwrite(MAP+'rigit_yard.png', im[..., ::-1]); uv = lambda k: ((k % 8+.5)/8, (k//8+.5)/8)
rnd = np.random.default_rng(5); w = 512; x = np.arange(w); rib = .80+.20*np.sin(2*np.pi*x/32); sheet = np.zeros((256, w, 3))
for k, c in enumerate(((132, 128, 118), (120, 74, 50), (104, 116, 108), (138, 96, 66))): sheet[:, k*128:(k+1)*128] = c
n = cv2.resize(rnd.normal(0, 1, (8, 64)), (w, 256), interpolation=cv2.INTER_CUBIC)[..., None]; low = np.linspace(0, 1, 256)[:, None, None]**3; rust = np.clip(.25*n+.55*low+.05, 0, .75); sheet = (sheet*(1-rust)+np.array((104, 58, 34))*rust)*rib[None, :, None]; sheet[:, ::128] *= .55; cv2.imwrite(MAP+'rigit_yard_fence.png', np.clip(sheet, 0, 255).astype(np.uint8)[..., ::-1])
sign(MAP+'rigit_yard_sign.png', ['SALVAGE YARD', 'PULL IT, PAY IT'], (214, 160, 34), (28, 26, 22), (512, 128))
mat = lambda n, p, more='': f'material {n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient 1 1 1\n      diffuse 1 1 1\n{more}      texture_unit\n      {{\n        texture {p}\n{"        filtering none" if p == "rigit_yard.png" else ""}\n      }}\n    }}\n  }}\n}}\n'
open(MAP+'rigit_yard.material', 'w').write('// tools/world/yards.py\n'+mat('rigit_yard', 'rigit_yard.png')+mat('rigit_yard_fence', 'rigit_yard_fence.png', '      cull_hardware none\n      cull_software none\n')+mat('rigit_yard_sign', 'rigit_yard_sign.png'))
def hull(n):
    f = '/tmp/hull_%s.xml' % n; subprocess.run(['OgreXMLConverter', '-q', '-log', '/tmp/ogx.log', os.path.join(RIG, 'items', f'rigit_car_{n}_b.mesh'), f], check=True, stdout=subprocess.DEVNULL); o = []
    for s in ET.parse(f).getroot().find('submeshes'):
        V = s.find('geometry').findall('.//vertex'); p = np.array([[float(v.find('position').get(a)) for a in 'xyz'] for v in V]); q = np.array([[float(v.find('normal').get(a)) for a in 'xyz'] for v in V]); t = [(float(v.find('texcoord').get('u')), float(v.find('texcoord').get('v'))) for v in V]
        o.append(('paint' in s.get('material'), p, q, t, [(int(a.get('v1')), int(a.get('v2')), int(a.get('v3'))) for a in s.find('faces')]))
    lo = min(p[:, 1].min() for _, p, *_ in o); return [(c, p-np.array((0, lo, 0)), q, t, F) for c, p, q, t, F in o], max(p[:, 1].max() for _, p, *_ in o)-lo
HULL = [hull(n) for n in ('sedan', 'hatch', 'wagon', 'coupe', 'van', 'suv', 'pickup')]
out = []; tobj = [l for l in open(MAP+'rigit_world.tobj').read().rstrip('\n').split('\n') if 'rigit_yard_' not in l]; g = open(MAP+'rigit_gardens.bin', 'rb').read(); G = np.frombuffer(g[8:], dtype=[('x', '<f4'), ('z', '<f4'), ('s', '<f4'), ('k', '<u4')]).copy(); gone = np.zeros(len(G), bool)
for k, y in enumerate(Y):
    R = random.Random(100+k); O = np.array((y['x'], y['z'])); n = np.array(y['n']); r = np.array((-n[1], n[0])); at = lambda a, b: O+n*a+r*b; gr = lambda a, b: hs(*at(a, b))-y['y']; m = Mesh(); C = []
    def box(mt, x0, x1, y0, y1, z0, z1, hit=False):
        t = Mesh(); t.box('q', x0, x1, y0, y1, z0, z1); vs, fs = t.sub['q']; V, F = m.sub.setdefault('rigit_yard', ([], [])); o = len(V); V += [(p, q, uv(base+16+names.index(mt))) for p, q, _ in vs]; F += [tuple(i+o for i in f) for f in fs]
        if hit: C.append((x0, x1, y0, y1, z0, z1))
    def fence(a0, b0, a1, b1):
        """one stretch; every sheet stands on its own bit of ground"""
        L = math.hypot(a1-a0, b1-b0); c = max(1, round(L/2.4)); V, F = m.sub.setdefault('rigit_yard_fence', ([], []))
        for i in range(c):
            p, q = [(a0+(a1-a0)*t/c, b0+(b1-b0)*t/c) for t in (i, i+1)]; h = [gr(*p), gr(*q), gr((p[0]+q[0])/2, (p[1]+q[1])/2)]; lo, hi = min(h)-.3, max(h)+TALL+R.uniform(-.06, .06); nm = (1., 0, 0) if a0 == a1 else (0, 0, 1.); u = R.randrange(4)/4; o = len(V)
            V += [((p[0], lo, p[1]), nm, (u, 1)), ((q[0], lo, q[1]), nm, (u+.5, 1)), ((q[0], hi, q[1]), nm, (u+.5, 0)), ((p[0], hi, p[1]), nm, (u, 0))]; F += [(o, o+1, o+2), (o, o+2, o+3)]; C.append((min(p[0], q[0])-.08, max(p[0], q[0])+.08, lo, hi, min(p[1], q[1])-.08, max(p[1], q[1])+.08)); box('dark', p[0]-.05, p[0]+.05, lo, hi+.05, p[1]-.05, p[1]+.05)
    fence(0, -HALF, 0, -GATE); fence(0, GATE, 0, HALF); fence(0, -HALF, DEEP, -HALF); fence(0, HALF, DEEP, HALF); fence(DEEP, -HALF, DEEP, HALF)
    for s in (-1, 1): g0 = gr(0, s*GATE); box('steel', -.12, .12, g0-.3, 5.6, s*GATE-.12, s*GATE+.12, True); g1 = gr(1.8, s*(GATE+.1)); V, F = m.sub['rigit_yard_fence']; o = len(V); z = s*(GATE+.14); V += [((.15, g1+.15, z), (0, 0, 1.), (0, 1)), ((3.5, g1+.15, z), (0, 0, 1.), (.5, 1)), ((3.5, g1+2.7, z), (0, 0, 1.), (.5, 0)), ((.15, g1+2.7, z), (0, 0, 1.), (0, 0))]; F += [(o, o+1, o+2), (o, o+2, o+3)]; C.append((.15, 3.5, g1, g1+2.7, z-.06, z+.06))
    box('steel', -.10, .10, 4.55, 4.70, -GATE, GATE); box('dark', -.06, .06, 4.70, 5.95, -2.5, 2.5)
    for x0, sg in ((-.075, -1), (.075, 1)):
        m.quad('rigit_yard_sign', *[(x0, yy, zz) for yy, zz in ((4.74, -2.45*sg*-1), (4.74, 2.45*sg*-1), (5.91, 2.45*sg*-1), (5.91, -2.45*sg*-1))][::-1 if sg < 0 else 1][::-1])
        vs = m.sub['rigit_yard_sign'][0]; vs[-4:] = [(t, n, (.5-sg*t[2]/4.9, (5.91-t[1])/1.17)) for t, n, _ in vs[-4:]]
    b = gr(4.5, 8.4); box('wall', 2.6, 6.2, b-.3, b+2.5, 6.8, 10.2, True); box('roof', 2.3, 6.5, b+2.5, b+2.62, 6.4, 10.5); box('glass', 3.2, 4.4, b+1.05, b+1.95, 6.77, 6.80); box('dark', 4.95, 5.85, b, b+2.05, 6.77, 6.80); box('wood', 3.0, 4.6, b+.92, b+.98, 6.35, 6.8, True)
    def stack(cx, cz, high, turn=0):
        y0 = min(gr(cx+a, cz+c_) for a in (-2, 0, 2) for c_ in (-.8, .8))-.03; top = y0; V, F = m.sub.setdefault('rigit_yard', ([], []))
        for h_ in range(high):
            H_, tall = R.choice(HULL); sy = R.uniform(.38, .46); a = math.radians(turn+R.uniform(-4, 4)+(180 if R.random() < .5 else 0)); ca, sa = math.cos(a), math.sin(a); dx, dz = R.uniform(-.12, .12), R.uniform(-.06, .06); col = uv(R.randrange(len(PAINT)))
            for pnt, P, Q, T, FF in H_:
                o = len(V)
                for p, q, t in zip(P, Q, T): V.append(((cx+dx+p[0]*ca+p[2]*sa, top+p[1]*sy, cz+dz-p[0]*sa+p[2]*ca), (q[0]*ca+q[2]*sa, q[1], -q[0]*sa+q[2]*ca), col if pnt else uv(base+int(t[1]*4)*4+int(t[0]*4)))); 
                F += [tuple(i+o for i in f) for f in FF]
            top += tall*sy*.93
        hx, hz = (2.25, .92) if turn % 180 == 0 else (.92, 2.25); C.append((cx-hx, cx+hx, y0-.3, top, cz-hz, cz+hz))
    for z in (-13.2, -11.1, -9.0): stack(4.4, z, R.randint(3, 4))
    for z in (6.6, 8.7, 10.8, 12.9): stack(11.6, z, R.randint(3, 5))
    for i in range(10): stack(17.9+R.uniform(-.15, .15), -5.3+2.05*i, R.randint(5, 6))
    for q in (30.5, 36.0, 41.3): stack(q, -13.2, R.randint(1, 3))
    nm = f'rigit_yard_{k}'
    V, F = m.sub.pop('rigit_yard'); parts = []                       # no part over 65,000 corners
    cur = {}; pv, pf = [], []
    for f in F:
        if len(pv) > 64000: parts.append((pv, pf)); cur, pv, pf = {}, [], []
        f_ = []
        for i in f:
            if i not in cur: cur[i] = len(pv); pv.append(V[i])
            f_.append(cur[i])
        pf.append(tuple(f_))
    parts.append((pv, pf)); xml = []
    for i, p in enumerate(parts): m.sub['rigit_yard'+' '*i] = p
    m.write(MAP+nm+'.mesh') if len(parts) == 1 else sys.exit('too many corners'); odef(MAP+nm+'.odef', nm+'.mesh', C)
    tobj.append(f"{O[0]:.2f}, {y['y']+OFF:.3f}, {O[1]:.2f}, 0, {y['yaw']:.3f}, 0, {nm} {nm}")
    P = np.stack([G['x'], G['z']], -1)-O; a, c = P@n, P@r; gone |= (a > -14) & (a < DEEP+3) & (abs(c) < HALF+3); print(nm, y['town'], len(pv), 'corners', len(pf), 'triangles', len(C), 'boxes')
    for f in [q for q in os.listdir(MAP) if q.startswith('rigit_forest_') and q.endswith('.png')]:
        im = cv2.imread(MAP+f, cv2.IMREAD_UNCHANGED); s = im.shape[0]/W; jj, ii = np.mgrid[int((O[1]-60)*s):int((O[1]+60)*s)+1, int((O[0]-60)*s):int((O[0]+60)*s)+1]; q = np.stack([(ii+.5)/s-O[0], (jj+.5)/s-O[1]], -1); e = .75/s; hit = (q@n > -8-e) & (q@n < DEEP+e) & (abs(q@r) < HALF+e)
        if (im[jj, ii][hit] > 0).any(): sub = im[jj, ii]; sub[hit] = 0; im[jj, ii] = sub; cv2.imwrite(MAP+f, im); print('  cleared', f)
G = G[~gone]; open(MAP+'rigit_gardens.bin', 'wb').write(g[:4]+struct.pack('<I', len(G))+G.tobytes()); print(int(gone.sum()), 'garden trees gone'); open(MAP+'rigit_world.tobj', 'w').write('\n'.join(tobj)+'\n')
V3 = lambda y: 'vector3(%.2f, %.2f, %.2f)' % (y['x'], y['y']+OFF, y['z']); L = lambda f: '{'+', '.join(f(y) for y in Y)+'}'
open(os.path.join(RIG, 'scripts', 'rigit_yards.as'), 'w').write('// Written by tools/world/yards.py: the junk yards, from the middle of the gate; the way in is yawV(YARD_YAW, 1, 0)\nconst array<vector3> YARD_POS = '+L(V3)+';\nconst array<float> YARD_YAW = '+L(lambda y: '%.3ff' % y['yaw'])+';\nconst array<string> YARD_TOWN = '+L(lambda y: '"%s"' % y['town'])+', YARD_NAME = '+L(lambda y: '"%s"' % NAME[y['town']])+f";\nconst float YARD_DEEP = {DEEP}f, YARD_HALF = {HALF}f;\n")
