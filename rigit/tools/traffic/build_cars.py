"""The cars in the traffic: low poly, dark windows, nothing inside. Original, made from numbers.   python3 build_cars.py  ->  ../../items/rigit_car_*.mesh, rigit_cars.material, .png
Metres; x forward, y up, z to the right; stands on y = 0. Two parts: "paint" (one plain colour, chosen by the game) and the rest, coloured from a small palette."""
import math, os, re, subprocess
import numpy as np
from PIL import Image
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../items/'); V = lambda *a: np.array(a, float)
PAL = {'tire': (24, 24, 26), 'glass': (34, 42, 50), 'chrome': (176, 180, 184), 'head': (236, 234, 220), 'tail': (176, 24, 20), 'trim': (34, 35, 37), 'grey': (112, 115, 118), 'amber': (226, 132, 26), 'white': (226, 226, 220), 'hub': (142, 146, 150), 'plate': (214, 214, 200), 'under': (18, 18, 19)}
GLOW = {'head': (255, 250, 228), 'tail': (225, 22, 14), 'amber': (0, 0, 0)}; KEY = list(PAL)
class M:
    def __init__(s): s.t = {'paint': [], 'rest': []}; s.w = []; s.tail = []; s.amber = []; s.bar = []
    def tri(s, m, a, b, c):
        n = np.cross(V(*b)-a, V(*c)-a); l = np.linalg.norm(n)
        if l > 1e-9: s.t['paint' if m == 'paint' else 'rest'].append((m, (a, b, c), n/l))
    def poly(s, m, P, out=None):                       # a flat face, turned towards `out` (a direction)
        P = [np.array(p, float) for p in P]
        if out is not None and np.cross(P[1]-P[0], P[2]-P[0])@out < 0: P = P[::-1]
        for i in range(1, len(P)-1): s.tri(m, P[0], P[i], P[i+1])
    def box(s, m, a, b):
        a, b = np.minimum(a, b), np.maximum(a, b)
        for k in range(3):
            u, v = [(1, 2), (0, 2), (0, 1)][k]
            for e, sg in ((a, -1), (b, 1)):
                q = []
                for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)): p = np.zeros(3); p[k] = e[k]; p[u] = (a, b)[i][u]; p[v] = (a, b)[j][v]; q.append(p)
                d = np.zeros(3); d[k] = sg; s.poly(m, q, d)
    def write(s, name):
        """rigit_car_<name>: all of it, for cars far away. _b: without the wheels; _f: the front wheel on the right, around its hub; _r: the rear axle with both wheels.
        _stop, _left, _right: what lights up, a finger's width in front of the lamps. And where the wheels are, for source/main/gameplay/Traffic.cpp"""
        import copy; full = copy.deepcopy(s)
        for w in s.w: real_wheel(full, *w)
        full.save('car_'+name); s.save('car_'+name+'_b'); xs = sorted({w[0] for w in s.w}); xr, xf = xs[0], xs[-1]; f = next(w for w in s.w if w[0] == xf and w[1] > 0); q = next(w for w in s.w if w[0] == xr and w[1] > 0)
        a = M(); real_wheel(a, 0, f[3]/2, f[2], f[3], 0); a.save('car_'+name+'_f'); a = M(); [real_wheel(a, 0, k*q[1], q[2], q[3], 0) for k in (-1, 1)]; a.save('car_'+name+'_r')
        CARS.append('    { "%s", %.3ff, %.3ff, %.3ff, %.3ff, %.3ff },' % (name, xf, xr, f[1]-f[3]/2, f[2], q[2]))
        def lit(m_, L): a = M(); [a.box(m_, p-V(.012, .012, .012), q+V(.012, .012, .012)) for p, q in L]; return a
        lit('tail', s.tail).save('car_'+name+'_stop', 'rigit_car_stop'); [lit('amber', [(np.minimum(p, q), np.maximum(p, q)) for p, q in s.amber if (p[2]+q[2])*k > 0]).save('car_'+name+n, 'rigit_car_blink') for k, n in ((-1, '_left'), (1, '_right'))]
        if s.bar: [lit('head', [sorted_box(p, q) for c, p, q in s.bar if c == n]).save('car_'+name+'_'+n, 'rigit_car_'+n) for n in ('red', 'blue')]
    def save(s, name, material=None):
        x = ['<mesh><submeshes>']
        for part, T in s.t.items():
            if not T: continue
            idx = {}; F = []
            for m, P, n in T:
                k = KEY.index(m) if m != 'paint' else 0; uv = ((k % 4+.5)/4, (k//4+.5)/4); f = []
                for p in P: q = tuple(np.round([*p, *n, *uv], 5)); f.append(idx.setdefault(q, len(idx)))
                F.append(f)
            x.append(f'<submesh material="{material or ("rigit_car_paint_0" if part == "paint" else "rigit_car_rest")}" usesharedvertices="false" use32bitindexes="false" operationtype="triangle_list"><faces count="{len(F)}">'+''.join('<face v1="%d" v2="%d" v3="%d"/>' % tuple(f) for f in F)+f'</faces><geometry vertexcount="{len(idx)}"><vertexbuffer positions="true" normals="true" texture_coord_dimensions_0="float2" texture_coords="1">')
            x += ['<vertex><position x="%g" y="%g" z="%g"/><normal x="%g" y="%g" z="%g"/><texcoord u="%g" v="%g"/></vertex>' % q for q in idx]; x.append('</vertexbuffer></geometry></submesh>')
        x.append('</submeshes></mesh>'); p = OUT+f'rigit_{name}.mesh'; open(p+'.xml', 'w').write(''.join(x)); subprocess.run(['OgreXMLConverter', '-q', '-log', '/tmp/ogx.log', p+'.xml', p], check=True, stdout=subprocess.DEVNULL); os.remove(p+'.xml'); print(name, sum(len(t) for t in s.t.values()), 'triangles')

def body(m, side, w, c=.07, mat='paint', bottom='under'):
    """side: outline seen from the right, nose first, clockwise from the lower front corner. Rounded off along its upper edges"""
    P = np.array(side, float); mid = P.mean(0); lo = P[:, 1].min(); rings = []
    for z, k in ((-w/2, 1), (-w/2+c, 0), (w/2-c, 0), (w/2, 1)):
        q = P.copy()
        if k: q[:, 0] += np.sign(mid[0]-q[:, 0])*np.minimum(c*.7, abs(mid[0]-q[:, 0])); q[:, 1] -= np.where(q[:, 1] > lo+.25, c*.6, 0)
        rings.append(np.c_[q, np.full(len(q), z)])
    n = len(P); cen = V(mid[0], mid[1], 0)
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i+1) % n; q = [a[i], a[j], b[j], b[i]]; f = np.mean(q, 0); o = f-cen; o[2] *= .4; e = P[j]-P[i]; out = V(e[1], -e[0], 0); out = out if out[:2]@(f[:2]-mid) > 0 else -out; m.poly(bottom if abs(out[1]) > abs(out[0]) and out[1] < 0 else mat, q, out)
    m.poly(mat, rings[0], V(0, 0, -1)); m.poly(mat, rings[-1], V(0, 0, 1))
def house(m, x0, x1, t0, t1, y0, y1, w0, w1, roof='paint', posts=(), solid=(), pw=.07):
    """The upper part: x0 foot of the windshield, x1 foot of the rear window, t0, t1 the roof's ends. Windows all round, posts in body colour"""
    a = lambda s: [V(x0, y0, s*w0/2), V(x1, y0, s*w0/2), V(t1, y1, s*w1/2), V(t0, y1, s*w1/2)]
    L, R = a(-1), a(1); mm = lambda k: 'paint' if k in solid else 'glass'; lerp = lambda p, q, t: p+(q-p)*t
    m.poly(mm('side'), L, V(0, 0, -1)); m.poly(mm('side'), R, V(0, 0, 1)); m.poly('glass', [L[0], R[0], R[3], L[3]], V(1, .5, 0)); m.poly(mm('back'), [L[1], R[1], R[2], L[2]], V(-1, .5, 0)); m.poly(roof, [L[3], R[3], R[2], L[2]], V(0, 1, 0))
    for q, s in ((L, -1), (R, 1)):
        o = V(0, .004, s*.008)
        def strip(p0, p1, dx): m.poly('paint', [p0+o, p0+V(dx, 0, 0)+o, p1+V(dx, 0, 0)+o, p1+o], V(0, 0, s))
        strip(q[0], q[3], -pw); strip(q[1], q[2], pw)
        for t in posts: strip(lerp(q[0], q[1], t), lerp(q[3], q[2], t), pw)
        m.poly('paint', [q[3]+o, q[2]+o, q[2]+o-V(0, .06, -s*.01), q[3]+o-V(0, .06, -s*.01)], V(0, 0, s))
    for k, (i, j, sg) in enumerate(((0, 3, 1), (1, 2, -1))):          # the corners seen from ahead and behind
        for z, q in ((-1, L), (1, R)): d = V(sg*.008, .004, 0); m.poly('paint', [q[i]+d, q[i]+d-V(0, 0, z*pw), q[j]+d-V(0, 0, z*pw), q[j]+d], V(sg, .3, 0))
CARS = []
def wheel(m, x, z, r, w): m.w.append((x, z, r, w))
def real_wheel(m, x, z, r, w, y=None):
    s = 1 if z > 0 else -1; n = 10; a = [2*math.pi*(i+.5)/n for i in range(n)]; o, i_ = z, z-s*w; y = r if y is None else y; ring = lambda q, R: [V(x+R*math.cos(t), y+R*math.sin(t), q) for t in a]
    A, B = ring(o, r), ring(i_, r); m.poly('tire', A, V(0, 0, s)); m.poly('hub', ring(o+s*.006, r*.58), V(0, 0, s)); m.poly('trim', ring(o+s*.010, r*.20), V(0, 0, s))
    for k in range(5): t = 2*math.pi*k/5; c_, s_ = math.cos(t), math.sin(t); m.poly('trim', [V(x+c_*u*r-s_*v*r, y+s_*u*r+c_*v*r, o+s*.009) for u, v in ((.30, -.055), (.49, -.085), (.49, .085), (.30, .055))], V(0, 0, s))      # slots: you see it turn
    for k in range(n): j = (k+1) % n; m.poly('tire', [A[k], A[j], B[j], B[k]], V(math.cos(a[k]), math.sin(a[k]), 0))
def sorted_box(a, b): return np.minimum(a, b), np.maximum(a, b)
def arch(m, x, z, r):
    s = 1 if z > 0 else -1; P = [V(x+r*math.cos(t), max(.24, r*.96+r*math.sin(t)), z+s*.004) for t in np.linspace(-.25, math.pi+.25, 9)]; m.poly('under', P, V(0, 0, s))
def lamps(m, xf, xr, w, yf, yr, hf=.15, hr=.16, wf=.36, wr=.30, grill=True, plate=True):
    for s in (-1, 1):
        q = w/2-.07; m.tail.append(sorted_box(V(xr+.05, yr-hr/2, s*(q-wr*.32)), V(xr-.012, yr+hr/2, s*(q-wr)))); m.amber.append(sorted_box(V(xr+.05, yr-hr/2, s*q), V(xr-.012, yr+hr/2, s*(q-wr*.30)))); m.amber.append(sorted_box(V(xf-.05, yf-hf/2, s*(w/2-.03)), V(xf+.004, yf+hf/2, s*(w/2-.10))))
        m.box('head', V(xf-.05, yf-hf/2, s*(w/2-.10)), V(xf+.012, yf+hf/2, s*(w/2-.10-wf))); m.box('amber', V(xf-.05, yf-hf/2, s*(w/2-.03)), V(xf+.004, yf+hf/2, s*(w/2-.10))); m.box('tail', V(xr+.05, yr-hr/2, s*(w/2-.07)), V(xr-.012, yr+hr/2, s*(w/2-.07-wr)))
    if grill: m.box('trim', V(xf-.05, yf-hf*.55, -(w/2-.50)), V(xf+.008, yf+hf*.55, w/2-.50)); m.box('chrome', V(xf-.05, yf-.012, -(w/2-.52)), V(xf+.014, yf+.012, w/2-.52))
    if plate: m.box('plate', V(xr+.02, yr-.09, -.16), V(xr-.014, yr+.05, .16))
def bumper(m, xf, xr, w, y=.42, h=.16, mat='trim'):
    m.box(mat, V(xf-.12, y-h/2, -w/2+.02), V(xf+.07, y+h/2, w/2-.02)); m.box(mat, V(xr+.12, y-h/2, -w/2+.02), V(xr-.07, y+h/2, w/2-.02))
def lines(m, w, xs, y0, y1, z=None):                                  # door gaps and handles
    for s in (-1, 1):
        for x in xs: m.poly('under', [V(x-.006, y0, s*(w/2+.003)), V(x+.006, y0, s*(w/2+.003)), V(x+.006, y1, s*(w/2+.003)), V(x-.006, y1, s*(w/2+.003))], V(0, 0, s))
        for x in xs[1:]: m.box('trim', V(x+.06, y1-.09, s*(w/2-.01)), V(x+.20, y1-.055, s*(w/2+.022)))
def mirrors(m, x, y, w): [m.box('paint', V(x-.05, y, s*(w/2-.03)), V(x+.05, y+.13, s*(w/2+.17))) for s in (-1, 1)]
def car(name, L, W, side, top, wb, r=.31, ww=.21, belt=.92, posts=(.5,), doors=(), yf=.66, yr=.74, solid=(), extra=None, bump='trim', mir=True):
    m = M(); body(m, side, W); xf, xr = max(p[0] for p in side), min(p[0] for p in side)
    if top: house(m, *top, posts=posts, solid=solid)
    for x in wb:
        for s in (-1, 1): arch(m, x, s*W/2, r+.065); wheel(m, x, s*(W/2+.012), r, ww)
    lamps(m, xf, xr, W, yf, yr); bumper(m, xf, xr, W, mat=bump)
    if doors: lines(m, W, doors, .34, belt-.03)
    if mir and top: mirrors(m, top[0]-.14, belt, W)
    if extra: extra(m)
    m.write(name)

car('sedan', 4.7, 1.80, [(2.28, .26), (2.33, .55), (2.28, .76), (.98, .90), (.80, .93), (-1.28, .95), (-2.24, .92), (-2.32, .60), (-2.26, .26)], (.92, -1.52, .22, -.98, .92, 1.42, 1.66, 1.26), (1.40, -1.32), doors=(1.02, .02, -.92), posts=(.46,))
car('hatch', 4.0, 1.70, [(1.92, .26), (1.97, .54), (1.90, .75), (.92, .90), (.76, .93), (-1.70, .95), (-1.94, .62), (-1.90, .26)], (.88, -1.80, .20, -1.36, .92, 1.43, 1.58, 1.24), (1.22, -1.22), r=.29, doors=(.90, -.28), posts=(.48,), yr=.80)
car('wagon', 4.75, 1.80, [(2.30, .26), (2.35, .55), (2.30, .76), (1.00, .90), (.82, .93), (-2.24, .95), (-2.36, .60), (-2.30, .26)], (.94, -2.28, .24, -2.02, .92, 1.46, 1.66, 1.30), (1.42, -1.30), doors=(1.04, .04, -.90), posts=(.32, .66), yr=.80)
car('suv', 4.75, 1.90, [(2.28, .36), (2.35, .66), (2.32, .98), (1.10, 1.08), (.92, 1.10), (-2.30, 1.10), (-2.36, .70), (-2.32, .36)], (1.00, -2.30, .46, -2.16, 1.08, 1.76, 1.76, 1.56), (1.40, -1.36), r=.37, ww=.25, belt=1.08, doors=(1.10, .08, -.90), posts=(.32, .66), yf=.84, yr=.98, extra=lambda m: [m.box('trim', V(-1.9, 1.76, s*.62), V(.2, 1.80, s*.66)) for s in (-1, 1)])
def bed(m):
    m.poly('trim', [V(-.72, 1.085, -.76), V(-2.52, 1.085, -.76), V(-2.52, 1.085, .76), V(-.72, 1.085, .76)], V(0, 1, 0))
car('pickup', 5.4, 1.94, [(2.62, .38), (2.70, .68), (2.66, 1.00), (1.42, 1.08), (1.26, 1.10), (-.60, 1.10), (-2.62, 1.08), (-2.68, .70), (-2.66, .38)], (1.30, -.62, .80, -.44, 1.08, 1.74, 1.76, 1.54), (1.72, -1.62), r=.38, ww=.26, belt=1.08, doors=(1.36, .18), posts=(.94,), yf=.86, yr=.90, extra=bed, bump='chrome')
car('van', 5.1, 1.96, [(2.46, .34), (2.54, .64), (2.50, .98), (2.02, 1.12), (-2.46, 1.14), (-2.52, .70), (-2.50, .34)], (1.98, -2.50, 1.30, -2.46, 1.10, 2.02, 1.88, 1.72), (1.66, -1.52), r=.34, ww=.22, belt=1.10, doors=(1.92, .92, -.42), posts=(.24, .52), yf=.82, yr=1.00)
def cargo(m): m.box('white', V(1.15, .95, -1.16), V(-3.55, 3.05, 1.16)); m.box('under', V(1.2, .58, -.5), V(-3.5, .95, .5)); [m.box('trim', V(-3.56, 1.05, s*.02), V(-3.575, 2.95, s*.05)) for s in (-1, 1)]; [(m.box('tail', V(-3.55, .80, s*.7), V(-3.58, .92, s*1.05)), m.tail.append(sorted_box(V(-3.55, .80, s*.7), V(-3.58, .92, s*.92))), m.amber.append(sorted_box(V(-3.55, .80, s*.94), V(-3.58, .92, s*1.05)))) for s in (-1, 1)]
def boxtruck():
    m = M(); body(m, [(3.42, .46), (3.50, .85), (3.46, 1.18), (2.72, 1.34), (1.30, 1.36), (1.26, .46)], 2.10); house(m, 2.78, 1.32, 2.30, 1.34, 1.34, 2.16, 1.96, 1.78, solid=('back',), posts=())
    for x in (2.62, -2.25):
        for s in (-1, 1): wheel(m, x, s*1.10, .45, .28 if x > 0 else .50)
        if x > 0: [arch(m, x, s*1.05, .54) for s in (-1, 1)]
    lamps(m, 3.50, 1.4, 2.10, .92, .8, plate=False); m.tail.clear(); m.amber[:] = [q for q in m.amber if q[0][0] > 2]; cargo(m); m.box('chrome', V(3.40, .44, -1.02), V(3.60, .66, 1.02)); mirrors(m, 2.6, 1.42, 2.10); m.write('boxtruck')
boxtruck()
def bus():
    m = M(); w = 2.50; body(m, [(5.30, .34), (5.42, .80), (5.40, 1.35), (-5.36, 1.35), (-5.42, .80), (-5.36, .34)], w, .05); house(m, 5.38, -5.38, 5.22, -5.32, 1.33, 2.72, 2.48, 2.40, posts=[k/9 for k in range(1, 9)], pw=.09); body(m, [(5.24, 2.70), (5.20, 3.02), (-5.30, 3.02), (-5.34, 2.70)], 2.44, .10, 'white', 'white')
    for x in (3.55, -2.75):
        for s in (-1, 1): arch(m, x, s*w/2, .58); wheel(m, x, s*(w/2+.012), .49, .30)
    lamps(m, 5.42, -5.42, w, .72, .95, grill=False); m.box('amber', V(5.18, 2.76, -.8), V(5.262, 2.94, .8)); lines(m, w, (4.55, 3.0), .42, 1.30); m.write('bus')
bus()
def tow():
    m = M(); w = 1.98; body(m, [(2.92, .38), (3.00, .68), (2.96, 1.00), (1.72, 1.08), (1.56, 1.10), (-.30, 1.10), (-.34, .38)], w); house(m, 1.60, -.32, 1.10, -.14, 1.08, 1.76, 1.78, 1.56, posts=(.94,))
    m.box('white', V(-.42, .62, -.99), V(-2.90, 1.04, .99)); m.box('under', V(-.5, .42, -.45), V(-2.8, .62, .45)); m.box('trim', V(-.50, 1.04, -.93), V(-2.84, 1.06, .93)); m.box('trim', V(-.46, 1.04, -.9), V(-.56, 1.55, .9))
    for s_ in (-1, 1):                                                  # the boom: two legs from the deck to the tail, a crossbar and the hook
        m.poly('grey', [V(-.9, 1.06, s_*.62), V(-1.06, 1.06, s_*.62), V(-3.05, 1.86, s_*.10), V(-2.95, 1.94, s_*.10)], V(0, 0, s_)); m.poly('grey', [V(-.9, 1.06, s_*.56), V(-1.06, 1.06, s_*.56), V(-3.05, 1.86, s_*.04), V(-2.95, 1.94, s_*.04)], V(0, 0, -s_)); m.poly('grey', [V(-.9, 1.06, s_*.62), V(-.9, 1.06, s_*.56), V(-2.95, 1.94, s_*.04), V(-2.95, 1.94, s_*.10)], V(.4, 1, 0))
        m.box('trim', V(-2.0, 1.06, s_*.30), V(-2.08, 1.52, s_*.38))
    m.box('trim', V(-2.93, 1.84, -.12), V(-3.07, 1.96, .12)); m.box('trim', V(-3.0, .95, -.012), V(-3.02, 1.86, .012)); m.box('chrome', V(-2.96, .82, -.05), V(-3.06, .95, .05)); m.box('amber', V(.72, 1.765, -.62), V(.52, 1.87, .62))
    for x in (2.02, -1.72):
        for s_ in (-1, 1): arch(m, x, s_*w/2, .45); wheel(m, x, s_*(w/2+.012), .385, .27 if x > 0 else .40)
    lamps(m, 3.00, -2.90, w, .86, .86, plate=False); bumper(m, 3.00, -2.92, w, mat='chrome'); lines(m, w, (1.66, .48), .34, 1.05); mirrors(m, 1.46, 1.08, w); m.write('tow')
tow()
# ---- those with sirens. bar: (red or blue, two corners): the lamps that take turns
def lightbar(m, x, y, w=1.16, deep=.26):
    m.box('trim', V(x-deep/2-.02, y, -w/2-.02), V(x+deep/2+.02, y+.05, w/2+.02)); n = 6
    for k in range(n): a, b = -w/2+w*k/n+.01, -w/2+w*(k+1)/n-.01; c = 'red' if k < n/2 else 'blue'; m.box('tail' if c == 'red' else 'glass', V(x-deep/2, y+.05, a), V(x+deep/2, y+.16, b)); m.bar.append((c, V(x-deep/2, y+.05, a), V(x+deep/2, y+.16, b)))
def police(m):
    lightbar(m, .02, 1.425); m.box('trim', V(2.30, .34, -.42), V(2.46, .78, .42)); m.box('trim', V(1.02, .93, -.80), V(1.10, .99, -.88))
    for s_ in (-1, 1):                                                  # white doors on a black car, a star on the front one
        z = s_*(.90+.004); m.poly('white', [V(1.00, .30, z), V(-.92, .30, z), V(-.92, .905, z), V(1.00, .905, z)], V(0, 0, s_)); m.poly('white', [V(.42, 1.425, -.60), V(-.96, 1.43, -.60), V(-.96, 1.43, .60), V(.42, 1.425, .60)], V(0, 1, 0)) if s_ > 0 else None
        P = [V(.52+(.17 if k % 2 == 0 else .072)*math.sin(math.pi*k/5), .62+(.17 if k % 2 == 0 else .072)*math.cos(math.pi*k/5), z+s_*.004) for k in range(10)]; [m.poly('amber', [V(.52, .62, z+s_*.004), P[k], P[(k+1) % 10]], V(0, 0, s_)) for k in range(10)]
        m.poly('grey', [V(-.10, .56, z+s_*.003), V(-.82, .56, z+s_*.003), V(-.82, .68, z+s_*.003), V(-.10, .68, z+s_*.003)], V(0, 0, s_))
car('police', 4.7, 1.80, [(2.28, .26), (2.33, .55), (2.28, .76), (.98, .90), (.80, .93), (-1.28, .95), (-2.24, .92), (-2.32, .60), (-2.26, .26)], (.92, -1.52, .22, -.98, .92, 1.42, 1.66, 1.26), (1.40, -1.32), doors=(1.02, .02, -.92), posts=(.46,), extra=police)
def ambulance():
    m = M(); w = 2.0; body(m, [(2.86, .36), (2.94, .68), (2.88, 1.02), (2.40, 1.14), (.92, 1.16), (.90, .36)], w); house(m, 2.36, .92, 1.80, .94, 1.14, 1.98, 1.86, 1.70, solid=('back',), posts=()); m.box('white', V(.92, .62, -1.10), V(-2.90, 2.62, 1.10)); m.box('under', V(.9, .40, -.6), V(-2.8, .64, .6))
    for s_ in (-1, 1):
        z = s_*1.104; m.poly('tail', [V(.92, 1.10, z), V(-2.90, 1.10, z), V(-2.90, 1.34, z), V(.92, 1.34, z)], V(0, 0, s_)); m.poly('glass', [V(.4, 1.62, z), V(-.6, 1.62, z), V(-.6, 2.12, z), V(.4, 2.12, z)], V(0, 0, s_))
        for a, b, c, d in ((-1.30, -2.10, 1.86, 2.10), (-1.58, -1.82, 1.58, 2.38)): m.poly('tail', [V(a, c, z+s_*.002), V(b, c, z+s_*.002), V(b, d, z+s_*.002), V(a, d, z+s_*.002)], V(0, 0, s_))
        m.poly('glass', [V(-2.905, 1.5, s_*.12), V(-2.905, 1.5, s_*.86), V(-2.905, 2.2, s_*.86), V(-2.905, 2.2, s_*.12)], V(-1, 0, 0)); m.bar += [('red' if s_ < 0 else 'blue', V(-2.90, 2.38, s_*.62), V(-2.93, 2.54, s_*1.02))]
    lightbar(m, .74, 2.62, 1.7, .30); lightbar(m, -2.66, 2.62, 1.7, .22)
    for x in (1.86, -1.72):
        for s_ in (-1, 1): arch(m, x, s_*w/2, .44) if x > 0 else arch(m, x, s_*1.10, .46); wheel(m, x, s_*(w/2+.012 if x > 0 else 1.112), .37, .25 if x > 0 else .42)
    lamps(m, 2.94, -2.90, w, .84, .84, plate=False); bumper(m, 2.94, -2.92, w, mat='chrome'); mirrors(m, 2.2, 1.16, w); m.write('ambulance')
ambulance()
def firetruck():
    m = M(); w = 2.44; body(m, [(4.30, .42), (4.40, .90), (4.38, 1.42), (1.90, 1.46), (1.86, .42)], w, .05); house(m, 4.34, 1.88, 4.16, 1.92, 1.42, 2.72, 2.42, 2.34, solid=('back',), posts=(.5,), pw=.10); m.box('paint', V(1.86, .62, -1.22), V(-4.30, 2.46, 1.22)); m.box('under', V(1.8, .40, -.6), V(-4.2, .64, .6)); m.box('chrome', V(4.36, .40, -1.18), V(4.66, .72, 1.18))
    for s_ in (-1, 1):
        z = s_*1.224; m.poly('white', [V(4.0, .98, z+s_*.004), V(-4.30, .98, z+s_*.004), V(-4.30, 1.14, z+s_*.004), V(4.0, 1.14, z+s_*.004)], V(0, 0, s_))
        for k in range(4): a = 1.62-k*1.46; m.poly('chrome', [V(a, 1.26, z), V(a-1.30, 1.26, z), V(a-1.30, 2.30, z), V(a, 2.30, z)], V(0, 0, s_)) if k != 1 or s_ < 0 else [m.box('grey', V(a-.2*i-.1, 1.4, z-s_*.05), V(a-.2*i-.2, 2.1, z+s_*.03)) for i in range(5)]
        m.box('grey', V(1.2, 2.62, s_*.72), V(-4.35, 2.72, s_*.66))
    [m.box('grey', V(1.0-.42*k, 2.64, -.68), V(.94-.42*k, 2.70, .68)) for k in range(13)]; lightbar(m, 3.4, 2.72, 1.9, .34); m.bar += [('red' if q < 0 else 'blue', V(-4.30, 2.20, q*.7), V(-4.34, 2.38, q*1.1)) for q in (-1, 1)]
    for x in (3.10, -2.55):
        for s_ in (-1, 1): arch(m, x, s_*w/2, .60); wheel(m, x, s_*(w/2+.012), .51, .30 if x > 0 else .52)
    lamps(m, 4.40, -4.30, w, .92, .90, plate=False); mirrors(m, 4.2, 1.6, w); m.write('firetruck')
firetruck()
def fast(m):                                                          # two stripes, a wing, a scoop
    for s_ in (-1, 1):
        z0, z1 = s_*.10, s_*.30; P = lambda pts: [m.poly('white', [V(a[0], a[1]+.006, z0), V(b[0], b[1]+.006, z0), V(b[0], b[1]+.006, z1), V(a[0], a[1]+.006, z1)], V(0, 1, 0)) for a, b in zip(pts, pts[1:])]
        P([(2.22, .705), (.72, .858), (.56, .884)]); P([(-.22, 1.31), (-1.03, 1.31)]); P([(-1.80, .930), (-2.14, .921)])
        m.box('paint', V(-2.12, .92, s_*.62), V(-2.02, 1.09, s_*.66))
    m.box('paint', V(-2.24, 1.09, -.80), V(-1.96, 1.125, .80)); m.box('trim', V(1.05, .83, -.09), V(1.55, .885, .09))
car('coupe', 4.6, 1.86, [(2.22, .24), (2.30, .50), (2.24, .70), (.72, .85), (.52, .88), (-1.55, .93), (-2.16, .92), (-2.26, .60), (-2.20, .26)], (.62, -1.80, -.20, -1.05, .89, 1.31, 1.66, 1.20), (1.38, -1.30), r=.33, ww=.26, belt=.89, doors=(.66, -.66), posts=(.60,), yf=.60, extra=fast)
pal, glo = Image.new('RGB', (64, 64)), Image.new('RGB', (64, 64))
for k, n in enumerate(KEY): pal.paste(PAL[n], (k % 4*16, k//4*16, k % 4*16+16, k//4*16+16)); glo.paste(GLOW.get(n, (0, 0, 0)), (k % 4*16, k//4*16, k % 4*16+16, k//4*16+16))
pal.save(OUT+'rigit_cars.png'); glo.save(OUT+'rigit_cars_n.png')
COL = [(.80, .80, .78), (.10, .10, .11), (.45, .46, .48), (.68, .69, .71), (.45, .06, .06), (.07, .14, .34), (.09, .24, .15), (.52, .44, .30), (.30, .16, .08), (.22, .36, .50), (.86, .62, .08), (.62, .24, .08), (.34, .05, .10), (.16, .19, .22)]
T = ['// Written by rigit/tools/traffic/build_cars.py']+[f'material rigit_car_paint_{i}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient {r} {g} {b}\n      diffuse {r} {g} {b}\n      specular 0.25 0.25 0.25 1 30\n    }}\n  }}\n}}' for i, (r, g, b) in enumerate(COL)]
T.append('material rigit_car_rest\n{\n  technique\n  {\n    pass\n    {\n      texture_unit\n      {\n        texture rigit_cars.png\n        filtering none\n      }\n    }\n    pass glow\n    {\n      ambient 0 0 0\n      diffuse 0 0 0\n      emissive 0 0 0\n      scene_blend add\n      depth_write off\n      depth_func equal\n      fog_override true none\n      texture_unit\n      {\n        texture rigit_cars_n.png\n        filtering none\n      }\n    }\n  }\n}')
for n, c in (('stop', '1 .10 .05'), ('blink', '1 .52 .06'), ('red', '1 .06 .05'), ('blue', '.10 .26 1')): T.append(f'material rigit_car_{n}\n{{\n  receive_shadows off\n  technique\n  {{\n    pass\n    {{\n      ambient 0 0 0\n      diffuse 0 0 0\n      emissive {c}\n      fog_override false\n    }}\n  }}\n}}')
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../source/main/gameplay/TrafficModels.inl'), 'w').write('// Written by rigit/tools/traffic/build_cars.py: name, front axle, rear axle, middle of the front wheel from the middle of the car, wheel radius front and rear\n'+'\n'.join(CARS)+'\n')
open(OUT+'rigit_cars.material', 'w').write('\n'.join(T)+'\n')
# parked ones are drawn many at once (source/main/gameplay/Parked.cpp): one sheet, the palette above, the 14 paints below it
from PIL import Image
sheet = Image.new('RGB', (64, 128)); sheet.paste(Image.open(OUT+'rigit_cars.png').convert('RGB'), (0, 0)); px = sheet.load(); paints = [tuple(float(v) for v in m) for m in re.findall(r'material rigit_car_paint_\d+\n{\n  technique\n  {\n    pass\n    {\n      ambient (\S+) (\S+) (\S+)', '\n'.join(T))]
for k, c in enumerate(paints[:16]):
    for y in range(16):
        for x in range(16): px[k % 4*16+x, 64+k//4*16+y] = tuple(int(255*v) for v in c)
sheet.save(OUT+'rigit_parked.png'); open(OUT+'rigit_parked.material', 'w').write('// Written by rigit/tools/traffic/build_cars.py\nmaterial rigit_parked\n{\n  technique\n  {\n    pass\n    {\n      specular 0.2 0.2 0.2 1 30\n      texture_unit\n      {\n        texture rigit_parked.png\n        filtering none\n      }\n    }\n  }\n}\n')
