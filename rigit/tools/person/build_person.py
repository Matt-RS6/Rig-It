"""The people of Rig It: one skeleton and a wardrobe of low-poly pieces that all hang on it. Original, made from numbers.

    python3 build_person.py            -> ../../person/*.mesh, .skeleton, .material

Metres; x forward, y up, z to the person's right. The figure stands with its arms a little away from the body.
The engine (gfx/Person.cpp) poses the bones itself, so there are no animations in here.
"""
import math, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '../../person/'); os.makedirs(OUT, exist_ok=True)
V = lambda *a: np.array(a, float)

# ---------------------------------------------------------------- skeleton
AD = V(0, -math.cos(math.radians(30)), math.sin(math.radians(30)))       # direction of the right arm
SH = V(0, 1.415, .172); UP, FO = .285, .255
B = {'root': (None, V(0, .965, 0)), 'spine': ('root', V(0, 1.07, 0)), 'chest': ('spine', V(0, 1.24, 0)), 'neck': ('chest', V(-.005, 1.485, 0)), 'head': ('neck', V(.012, 1.575, 0))}
for s, g in (('R', 1), ('L', -1)):
    m = V(1, 1, g); el = SH+AD*UP; wr = el+AD*FO
    B['clav_'+s] = ('chest', V(0, 1.425, .055)*m); B['uarm_'+s] = ('clav_'+s, SH*m); B['farm_'+s] = ('uarm_'+s, el*m); B['hand_'+s] = ('farm_'+s, wr*m)
    B['fina_'+s] = ('hand_'+s, (wr+AD*.088)*m); B['finb_'+s] = ('fina_'+s, (wr+AD*.128)*m); B['thum_'+s] = ('hand_'+s, (wr+AD*.03+V(.034, 0, 0))*m)
    B['thig_'+s] = ('root', V(0, .925, .092)*m); B['shin_'+s] = ('thig_'+s, V(.004, .50, .096)*m); B['foot_'+s] = ('shin_'+s, V(-.012, .088, .098)*m); B['toes_'+s] = ('foot_'+s, V(.112, .028, .102)*m)
BN = list(B); BI = {n: i for i, n in enumerate(BN)}
def write_skeleton():
    x = ['<skeleton><bones>']+[f'<bone id="{i}" name="{n}"><position x="{p[0]:.5f}" y="{p[1]:.5f}" z="{p[2]:.5f}"/><rotation angle="0"><axis x="1" y="0" z="0"/></rotation></bone>' for i, n in enumerate(BN) for p in [B[n][1]-(B[B[n][0]][1] if B[n][0] else 0)]]
    x += ['</bones><bonehierarchy>']+[f'<boneparent bone="{n}" parent="{B[n][0]}"/>' for n in BN if B[n][0]]+['</bonehierarchy></skeleton>']
    convert('rigit_person.skeleton', '\n'.join(x))
def convert(name, text, out=None):
    p = os.path.join(out or OUT, name); open(p+'.xml', 'w').write(text); subprocess.run(['OgreXMLConverter', '-q', '-log', '/tmp/ogx.log', p+'.xml', p], check=True); os.remove(p+'.xml')

ss = lambda a, b, x: (lambda t: t*t*(3-2*t))(min(1., max(0., (x-a)/(b-a))))
def chain(d, joints, wide):
    """Weights along a limb: joints = [(bone, where it begins)...]"""
    w = {joints[0][0]: 1.}
    for (n, at), h in zip(joints[1:], wide):
        k = ss(at-h, at+h, d)
        if k > 0: w = {b: q*(1-k) for b, q in w.items()}; w[n] = w.get(n, 0)+k
    return {b: q for b, q in w.items() if q > .004}
def w_torso(p): return chain(p[1], [('root', 0), ('spine', 1.05), ('chest', 1.21), ('neck', 1.505), ('head', 1.575)], [.05, .06, .02, .025])
def w_body(p):
    """Torso with shoulders that follow the arm a little"""
    w = w_torso(p); k = ss(.105, .185, abs(p[2]))*ss(1.30, 1.41, p[1])*.62
    if k > .01: s = 'R' if p[2] > 0 else 'L'; w = {b: q*(1-k) for b, q in w.items()}; w['uarm_'+s] = w.get('uarm_'+s, 0)+k
    return w
def w_arm(p, s='R'): d = float((p-SH) @ AD); return chain(d, [('clav_'+s, -9), ('uarm_'+s, -.035), ('farm_'+s, UP), ('hand_'+s, UP+FO)], [.03, .05, .022])
def w_leg(p, s='R'):
    w = chain(-p[1], [('root', -9), ('thig_'+s, -.915), ('shin_'+s, -.50), ('foot_'+s, -.088)], [.055, .055, .03]); return w
only = lambda n: (lambda p: {n: 1.})
SWAP = lambda n: n[:-1]+('L' if n[-1] == 'R' else 'R') if n[-2:] in ('_R', '_L') else n

class Piece:
    def __init__(s): s.q = []                                             # (material, points, weights)
    def face(s, mat, pts, wf): s.q.append((mat, [np.asarray(p, float) for p in pts], [wf(np.asarray(p, float)) for p in pts]))
    def mirror(s, start=0):
        for m, P, w in list(s.q[start:]): s.q.append((m, [p*V(1, 1, -1) for p in P][::-1], [{SWAP(b): k for b, k in q.items()} for q in w][::-1]))
        return s
    def both(s, f): n = len(s.q); f(); s.mirror(n); return s
    def loft(s, mat, rings, wf, close0=False, close1=False, mats=None, auto=False):
        """rings: lists of points going from x to z, the next ring above the last. auto: works out the direction itself"""
        first = len(s.q)
        for k, (a, b) in enumerate(zip(rings, rings[1:])):
            n = len(a)
            for i in range(n):
                j = (i+1) % n; m = mat if mats is None else mats(k, i) or mat
                if m != '-': s.face(m, [a[i], a[j], b[j], b[i]], wf)
        for ring, on, rev in ((rings[0], close0, True), (rings[-1], close1, False)):
            if on: c = sum(ring)/len(ring); n = len(ring); [s.face(mat, [ring[(i+1) % n], ring[i], c] if rev else [ring[i], ring[(i+1) % n], c], wf) for i in range(n)]
        if auto:
            r = rings[0]; c = sum(r)/len(r); nn = sum(np.cross(r[i]-c, r[(i+1) % len(r)]-c) for i in range(len(r)))
            if nn @ (sum(rings[-1])/len(rings[-1])-c) > 0: s.q[first:] = [(m, P[::-1], w[::-1]) for m, P, w in s.q[first:]]
    def out(s, mat, pts, wf, c):
        """A face that looks away from c"""
        P = [np.asarray(q, float) for q in pts]; n = -np.cross(P[1]-P[0], P[2]-P[0]); s.face(mat, P if n @ (sum(P)/len(P)-c) > 0 else P[::-1], wf)
    def box(s, mat, lo, hi, wf, taper=None, at=None):
        """Box from lo to hi; at = (origin, x, y, z axes) puts it somewhere else"""
        P = [V(x, y, z) for y in (lo[1], hi[1]) for x, z in ((lo[0], lo[2]), (hi[0], lo[2]), (hi[0], hi[2]), (lo[0], hi[2]))]
        if taper is not None: c = (np.array(lo)+np.array(hi))/2; P = P[:4]+[V(c[0]+(p[0]-c[0])*taper[0], p[1], c[2]+(p[2]-c[2])*taper[1]) for p in P[4:]]
        if at is not None: P = [at[0]+at[1]*p[0]+at[2]*p[1]+at[3]*p[2] for p in P]
        for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)): s.out(mat, [P[i] for i in f], wf, sum(P)/8)
    def write(s, name):
        by = {}
        for q in s.q: by.setdefault(q[0], []).append(q)
        x = ['<mesh><submeshes>']
        for mat, L in by.items():
            vs = []; fs = []; bw = []
            for _, P, w in L:
                n = np.cross(P[1]-P[0], P[2]-P[0]); l = np.linalg.norm(n)
                if l < 1e-10 and len(P) > 3: n = np.cross(P[2]-P[0], P[3]-P[0]); l = np.linalg.norm(n)
                if l < 1e-10: continue
                n = -n/l; k = len(vs)                                      # faces are listed clockwise seen from outside, see fix()
                for p, q in zip(P, w): vs.append((p, n)); bw += [(len(vs)-1, b, v) for b, v in q.items()]
                fs += [(k, k+2, k+1)]+([(k, k+3, k+2)] if len(P) > 3 else [])
            x.append(f'<submesh material="rigit_ps_{mat}" usesharedvertices="false" use32bitindexes="false" operationtype="triangle_list"><faces count="{len(fs)}">'); x += [f'<face v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in fs]
            x.append(f'</faces><geometry vertexcount="{len(vs)}"><vertexbuffer positions="true" normals="true">')
            x += [f'<vertex><position x="{p[0]:.5f}" y="{p[1]:.5f}" z="{p[2]:.5f}"/><normal x="{n[0]:.4f}" y="{n[1]:.4f}" z="{n[2]:.4f}"/></vertex>' for p, n in vs]
            x.append('</vertexbuffer></geometry><boneassignments>'); x += [f'<vertexboneassignment vertexindex="{i}" boneindex="{BI[b]}" weight="{v:.4f}"/>' for i, b, v in bw]; x.append('</boneassignments></submesh>')
        x.append('</submeshes><skeletonlink name="rigit_person.skeleton"/></mesh>'); convert(name+'.mesh', '\n'.join(x)); return sum(len(q[1])-2 for q in s.q)

def oval(c, u, v, ru, rv, n=12, e=2.5, turn=.5):
    """Points round a rounded box: u and v are its axes"""
    o = []
    for i in range(n): t = 2*math.pi*(i+turn)/n; a, b = math.cos(t), math.sin(t); k = (abs(a)**e+abs(b)**e)**(-1/e); o.append(np.asarray(c)+u*(a*k*ru)+v*(b*k*rv))
    return o
X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)

# ---------------------------------------------------------------- shapes of the body: (height, middle x, half depth, half width)
TYPES = {'m': dict(sh=1., wa=1., hi=1., li=1., bust=0., jaw=1.), 'f': dict(sh=.95, wa=.84, hi=1.03, li=.87, bust=.030, jaw=.90)}
def torso(t, y):
    T = TYPES[t]; K = [(.80, -.006, .108, .152*T['hi']), (.90, -.010, .116, .166*T['hi']), (.98, -.006, .106, .156*(T['hi']+T['wa'])/2), (1.08, 0, .094*(.5+T['wa']/2), .144*T['wa']), (1.19, .004, .104, .158*(T['wa']+T['sh'])/2), (1.30, .006+T['bust']*.5, .116+T['bust']*.62, .172*T['sh']),
        (1.385, 0, .104, .180*T['sh']), (1.435, -.006, .086, .164*T['sh']), (1.468, -.008, .070, .112*T['sh']), (1.497, -.004, .058, .062), (1.53, 0, .053, .053)]
    k = [q[0] for q in K]; return tuple(np.interp(y, k, [q[i] for q in K]) for i in (1, 2, 3))
def ring(t, y, off=0., n=12, e=2.6, fx=0.): cx, d, w = torso(t, y); return oval(V(cx+fx, y, 0), X, Z, d+off, w+off, n, e)
def armring(t, d, off, n=8, e=2.3, flat=1.):
    r = np.interp(d, [-.06, .0, .06, .17, .25, UP, .36, .47, UP+FO], [.030, .053, .058, .052, .044, .041, .044, .036, .029])*TYPES[t]['li']**1.1+off
    c = SH*V(1, 1, 1)+AD*d; s = np.cross(AD, X); return oval(c, X, s, r*1.02, r*flat, n, e)
def legring(t, y, off, n=8, e=2.4):
    f = [.088, .28, .36, .46, .50, .56, .70, .84, .93, .99]; li = TYPES[t]['li']**.5
    r = np.interp(y, f, [.043, .053, .058, .052, .054, .058, .073, .084, .084, .070])*li+off; cx = np.interp(y, f, [-.014, -.016, -.014, 0, .004, .004, .004, 0, -.002, -.004]); cz = np.interp(y, [.09, .50, .93, .99], [.098, .096, .086, .080]); return oval(V(cx, y, cz), X, Z, r*1.08, r, n, e)

HEAD = [(1.556, .047, .026, .024), (1.574, .036, .054, .044), (1.606, .022, .080, .060), (1.645, .012, .094, .070), (1.690, .006, .100, .0755), (1.735, .002, .102, .077), (1.772, -.004, .092, .070), (1.795, -.008, .066, .049), (1.806, -.010, .028, .020)]
def head_at(y, jaw=1.):
    k = [h[0] for h in HEAD]; j = 1-(1-jaw)*ss(1.67, 1.58, y) if y < 1.67 else 1
    return np.interp(y, k, [h[1] for h in HEAD]), np.interp(y, k, [h[2] for h in HEAD]), np.interp(y, k, [h[3] for h in HEAD])*j
def headring(y, off=0., n=12, jaw=1.): cx, d, w = head_at(y, jaw); return oval(V(cx, y, 0), X, Z, d+off, w+off, n, 2.35)
def head_x(y, z, jaw=1.):
    cx, d, w = head_at(y, jaw); k = min(1, abs(z)/w)**2.35; return cx+d*(1-k)**(1/2.35)
H = only('head')

# ---------------------------------------------------------------- pieces
def hand(p, off=0., mat='skin'):
    """Right hand, hanging: thumb forward, palm to the thigh"""
    w = SH+AD*(UP+FO); n = np.cross(AD, X); at = (w, X, AD, n); h = only('hand_R')      # x across the palm, y along the hand, z out of the back of it
    r = lambda d, a, b: oval(w+AD*d, X, n, a+off, b+off, 8, 3.2)
    p.loft(mat, [r(-.012, .029, .025), r(.018, .036, .021), r(.055, .043, .018), r(.090, .042, .015)], lambda q: w_arm(q) if (q-w) @ AD < 0 else h(q), close1=True, auto=True)
    for i, x in enumerate((.031, .0105, -.0105, -.031)):
        L = (.074, .083, .078, .062)[i]; a = .0092+off*.8; b = .0086+off*.8
        ra = lambda d, k=1.: oval(w+AD*d+X*x, X, n, a*k, b*k, 6, 3.)
        p.loft(mat, [ra(.082), ra(.128)], only('fina_R'), auto=True); p.loft(mat, [ra(.126), ra(.088+L*.8, .97), ra(.088+L, .72)], only('finb_R'), close1=True, auto=True)
    d = (AD*.80+X*.56-n*.20); d /= np.linalg.norm(d); u = np.cross(d, n); u /= np.linalg.norm(u); v = np.cross(d, u); c = w+AD*.022+X*.028
    p.loft(mat, [oval(c+d*q, u, v, k+off*.8, k*.9+off*.8, 6, 2.6) for q, k in ((0, .013), (.034, .0125), (.062, .0105), (.074, .006))], only('thum_R'), close1=True, auto=True)
def body(t):
    p = Piece(); jaw = TYPES[t]['jaw']
    p.loft('skin', [headring(h[0], jaw=jaw) for h in HEAD], H, True, True)
    p.loft('skin', [oval(V(-.006, 1.44, 0), X, Z, .054, .054*jaw), oval(V(-.002, 1.50, 0), X, Z, .053, .053*jaw), oval(V(.008, 1.56, 0), X, Z, .054, .054*jaw), oval(V(.012, 1.615, 0), X, Z, .056, .054*jaw)], w_torso)
    fx = head_x(1.66, 0); nb, nt, nl, nw = V(head_x(1.697, 0)-.002, 1.699, 0), V(fx+.022, 1.655, 0), V(head_x(1.640, 0)-.002, 1.640, 0), .0145
    for g in (1, -1):
        s = V(head_x(1.652, .017)-.004, 1.647, nw*g); p.out('skin', [nb, nt, s], H, V(0, 1.665, -.02*g)); p.out('skin', [nt, nl, s], H, V(0, 1.70, -.02*g))
        ex = head_x(1.686, .031, jaw); q = lambda y0, y1, z0, z1, m, o, sl=0.: p.face(m, [V(head_x(y, abs(z), jaw)+o, y+(sl if abs(z) > .03 else 0), z) for y, z in ((y0, z0*g), (y0, z1*g), (y1, z1*g), (y1, z0*g))][::g], H)
        q(1.6805, 1.6935, .0185, .0435, 'white', .0025); q(1.6800, 1.6938, .0255, .0365, 'eye', .0036); q(1.6935, 1.6965, .0175, .0445, 'lash', .0040)
        cx, d, w = head_at(1.67); p.box('skin', V(cx-.020, 1.642, w*g-(.004 if g > 0 else .012)), V(cx+.010, 1.700, w*g+(.012 if g > 0 else .004)), H, (1.1, 1.))
    m = lambda y0, y1, z: p.face('lip', [V(head_x(y, abs(c))+.0022, y, c) for y, c in ((y0, -z), (y0, z), (y1, z), (y1, -z))][::1], H); m(1.6135, 1.6205, .0235); m(1.6060, 1.6135, .0165)
    def limb():
        p.loft('skin', [armring(t, d, 0) for d in (-.03, .06, .17, .25, UP, .33, .38, .47, UP+FO)], w_arm, auto=True); hand(p)
        p.loft('skin', [legring(t, y, 0) for y in (.075, .18, .30, .38, .46, .50, .54, .66, .80)], w_leg)
    p.both(limb); p.loft('skin', [ring(t, y, -.012) for y in (1.36, 1.42, 1.455, 1.48, 1.50)], w_body)
    return p
def brows(): 
    p = Piece()
    for g in (1, -1): p.face('c1', [V(head_x(y, abs(z))+.0045, y+(-.002 if abs(z) > .03 else 0), z*g) for y, z in ((1.7065, .0145), (1.7065, .0465), (1.7135, .0455), (1.7145, .0145))][::g], H)
    return p

def top(t, off, sleeve, hem, collar=1.487, open_=None, cuff=.006, mats=None, body_mat='c1', sl_mat='c1', neck=0., n=12, wt=None, more=()):
    """Something worn over the chest. sleeve: how far down the arm; hem: how low it hangs"""
    p = Piece(); ys = [hem, *more]+[y for y in (.98, 1.08, 1.19, 1.30, 1.385, 1.435, 1.468) if y > hem+.03 and y < collar-.012]+[collar]
    p.loft(body_mat, [ring(t, hem+.002, off-.012, n)]+[ring(t, y, off+(.004 if y == hem else 0)-(.004 if y > 1.45 else 0)+(neck if y == collar else 0), n) for y in ys]+[ring(t, collar-.004, off*.2, n)], wt or w_body, mats=mats)
    if sleeve > 0: sleeves(p, t, sl_mat, off, sleeve, cuff)
    return p
def sleeves(p, t, mat, off, sleeve, cuff=.006):
    ds = [-.055, -.01]+[d for d in (.06, .17, .24, UP, .33, .40, .48) if d < sleeve-.02]+[sleeve]
    p.both(lambda: p.loft(mat, [armring(t, d, off*.75+.004+(cuff if d == sleeve else 0)) for d in ds]+[armring(t, sleeve-.004, off*.75-.006)], w_arm, close0=True, auto=True))
def front(p, t, mat, y0, y1, z, off, w=w_body, x0=None, steps=3, bow=.0):
    """A flat strip up the front (z: middle and half width)"""
    F = []
    for i in range(steps+1): y = y0+(y1-y0)*i/steps; R = ring(t, y, off, 48); f = lambda zz: max((q[0] for q in R if abs(q[2]-zz) < .012), default=0.); F.append([V(f(z[0]-z[1])+.0012, y, z[0]-z[1]), V(f(z[0]+z[1])+.0012, y, z[0]+z[1])])
    for a, b in zip(F, F[1:]): p.face(mat, [a[0], a[1], b[1], b[0]], w)
def bandring(p, t, mat, y0, y1, off, n=12): p.loft(mat, [ring(t, y0, off, n), ring(t, y1, off, n)], w_body)
def tee(t): return top(t, .014, .175, .885)
def tank(t): return top(t, .011, 0, .90, 1.462, neck=.004)
def longsleeve(t): p = top(t, .014, .515, .885, cuff=.002); return p
def flannel(t):
    p = top(t, .019, .515, .865, 1.497, mats=lambda k, i: 'c2' if k in (2, 4, 6) else None, neck=.006); front(p, t, 'c2', .87, 1.46, (0, .013), .0240, steps=12)
    p.loft('c1', [ring(t, 1.492, .026, fx=-.004), ring(t, 1.530, .012, fx=-.006), ring(t, 1.485, .012)], w_body)
    for y in (.95, 1.06, 1.17, 1.28, 1.39): front(p, t, 'white', y-.005, y+.005, (0, .005), .0262, steps=1)
    front(p, t, 'c1', 1.27, 1.35, (.075, .032), .0258, steps=2)
    p.both(lambda: [p.loft('c2', [armring(t, d, .0195), armring(t, d+.03, .0195)], w_arm, auto=True) for d in (.09, .20, .36, .455)]); return p
def workshirt(t):
    p = top(t, .017, .19, .875, 1.497, neck=.006); front(p, t, 'c1', .88, 1.46, (0, .013), .0220, steps=12); p.loft('c1', [ring(t, 1.485, .012), ring(t, 1.528, .012, fx=-.006), ring(t, 1.492, .025, fx=-.004)], w_body)
    for y in (.95, 1.06, 1.17, 1.28, 1.39): front(p, t, 'dark', y-.005, y+.005, (0, .005), .0242, steps=1)
    front(p, t, 'c2', 1.325, 1.355, (.078, .034), .0235, steps=1); front(p, t, 'c1', 1.27, 1.35, (-.075, .032), .0235, steps=2); return p
def hoodie(t):
    p = top(t, .026, .525, .875, 1.492, cuff=-.004, neck=.010); bandring(p, t, 'c2', .868, .915, .0285); p.both(lambda: p.loft('c2', [armring(t, .488, .021), armring(t, .53, .021)], w_arm, auto=True))
    front(p, t, 'c1', .935, 1.07, (0, .085), .036, steps=2); [front(p, t, 'white', 1.33, 1.44, (z, .003), .030, steps=2) for z in (.022, -.022)]
    p.loft('c1', [ring(t, 1.470, .030), oval(V(-.030, 1.508, 0), X, Z, .095, .098, 12, 2.4), oval(V(-.058, 1.500, 0), X, Z, .098, .092, 12, 2.4), oval(V(-.070, 1.455, 0), X, Z, .080, .080, 12, 2.4), oval(V(-.060, 1.405, 0), X, Z, .055, .055, 12, 2.4)], w_torso); return p
def jacket(t):
    p = top(t, .030, .520, .86, 1.497, cuff=.002, neck=.012); bandring(p, t, 'c2', .853, .895, .032); p.both(lambda: p.loft('c2', [armring(t, .492, .0265), armring(t, .524, .0265)], w_arm, auto=True))
    p.loft('c2', [ring(t, 1.500, .034, fx=-.005), ring(t, 1.545, .014, fx=-.008), ring(t, 1.484, .020)], w_body); front(p, t, 'metal', .86, 1.47, (0, .006), 0.0340, steps=12)
    [front(p, t, 'c2', .96, 1.06, (z, .006), .0315, steps=1) for z in (.10, -.10)]; front(p, t, 'c2', 1.31, 1.34, (.08, .034), .0318, steps=1); return p
def denim(t):
    p = top(t, .025, .515, .93, 1.497, cuff=.002, neck=.012, mats=lambda k, i: None); bandring(p, t, 'c1', .925, .965, .029); p.loft('c1', [ring(t, 1.494, .036, fx=-.004), ring(t, 1.538, .014, fx=-.008), ring(t, 1.484, .018)], w_body)
    front(p, t, 'c2', .93, 1.46, (0, .003), .0265, steps=6); [front(p, t, 'c2', 1.24, 1.33, (z, .034), .0268, steps=1) for z in (.08, -.08)]; [front(p, t, 'c1', 1.245, 1.325, (z, .030), .0282, steps=1) for z in (.08, -.08)]; [front(p, t, 'metal', y-.005, y+.005, (.008, .005), .0275, steps=1) for y in (.97, 1.08, 1.19, 1.30, 1.41)]; return p
def hivis(t):
    p = top(t, .030, 0, .87, 1.462, neck=.004); q = tee(t); p.q += [(('white' if m == 'c1' else m), P, w) for m, P, w in q.q]
    for y in (.96, 1.10): bandring(p, t, 'reflect', y, y+.048, .0325)
    for z in (.095, -.095): front(p, t, 'reflect', 1.15, 1.43, (z, .022), .033, steps=4)
    front(p, t, 'metal', .87, 1.44, (0, .006), 0.0340, steps=12); return p
def coverall(t):
    p = top(t, .022, .515, .90, 1.497, neck=.008); p.loft('c1', [ring(t, 1.494, .030, fx=-.004), ring(t, 1.532, .012, fx=-.006), ring(t, 1.485, .014)], w_body); front(p, t, 'metal', .93, 1.47, (0, .005), 0.0260, steps=12)
    front(p, t, 'c2', 1.33, 1.36, (.078, .034), .0238, steps=1); q = pants(t, .020, .115, 'c1'); p.q += q.q; bandring(p, t, 'c1', .945, .985, .026); return p

def side_x(t, y, z, off, back=False, hem=.98):
    """How far forward (or back) something reaches that is worn that far off the body, z to the side. Flat between the same heights as in top()"""
    K = list(hem) if isinstance(hem, tuple) else [hem]; K += [k for k in (.98, 1.08, 1.19, 1.30, 1.385, 1.435, 1.468) if k > K[0]+.03]; g = 1 if back else -1
    if y not in K and K[0] < y < K[-1]: i = next(i for i, k in enumerate(K) if k > y); q = (y-K[i-1])/(K[i]-K[i-1]); return side_x(t, K[i-1], z, off, back, hem)*(1-q)+side_x(t, K[i], z, off, back, hem)*q
    R = ring(t, y, off); x = [a[0]+(b[0]-a[0])*(z-a[2])/(b[2]-a[2]) for a, b in zip(R, R[1:]+R[:1]) if abs(b[2]-a[2]) > 1e-9 and min(a[2], b[2]) <= z <= max(a[2], b[2])]; return -g*max(-g*v for v in x) if x else torso(t, y)[0]
def panel(p, t, mat, y0, y1, z0, z1, off, nz=1, back=False, w=w_body, top=1., hem=.98):
    """Like front(), but it follows the curve of the body in every direction. top: how much narrower it is up there"""
    z0, z1 = min(z0, z1), max(z0, z1); Y_ = [y0]+[k for k in (hem if isinstance(hem, tuple) else ())+(.98, 1.08, 1.19, 1.30, 1.385, 1.435) if y0+.004 < k < y1-.004]+[y1]; Z_ = [[(z0+z1)/2+(z1-z0)*(j/nz-.5)*(1+(top-1)*(y-y0)/(y1-y0)) for j in range(nz+1)] for y in Y_]
    G = [[V(side_x(t, y, z, off, back, hem), y, z) for z in r] for y, r in zip(Y_, Z_)]
    for a, b in zip(G, G[1:]):
        for j in range(nz): q = [a[j], a[j+1], b[j+1], b[j]]; p.face(mat, q[::-1] if back else q, w)
def strap(p, t, mat, F, K, half, off, w=w_body):
    """Over the shoulder: F up the front, K up the back, each a list of (height, z)"""
    y = 1.468; m = [(V(side_x(t, h, z, off), h, z), V(1, 0, 0)) for h, z in F]+[(V(torso(t, y)[0]+.030, 1.452+off, (F[-1][1]+K[-1][1])/2+.004), Y), (V(torso(t, y)[0]-.035, 1.452+off, (F[-1][1]+K[-1][1])/2), Y)]+[(V(side_x(t, h, z, off, True), h, z), V(-1, 0, 0)) for h, z in K[::-1]]
    for (a, n), (b, _) in zip(m, m[1:]): d = np.cross(b-a, V(0, 0, 1)); s_ = V(0, 0, half); q = [a-s_, a+s_, b+s_, b-s_]; c = sum(q)/4-(n+_)*.05; p.out(mat, q, w, c)
def skirt(p):
    """Torso, but what hangs below the hips goes with the thighs, like the pants do"""
    w = w_body(p); k = ss(.97, .86, p[1])*(1-.5*ss(.02, -.10, p[0])); r = ss(-.05, .05, p[2])
    if k > .01: w = {b: q*(1-k) for b, q in w.items()}; w.update({b: k*q for b, q in (('thig_R', r), ('thig_L', 1-r)) if q > .004})
    return w
def chore(t):
    """Canvas work jacket: boxy, big pockets, a collar of corduroy"""
    h = (.850, .915); p = top(t, .031, .518, h[0], 1.497, cuff=.004, neck=.012, wt=skirt, more=h[1:]); p.loft('c2', [ring(t, 1.484, .034, fx=-.004), ring(t, 1.492, .046, fx=-.004), ring(t, 1.535, .026, fx=-.010), ring(t, 1.538, .012, fx=-.010), ring(t, 1.484, .016)], w_body)
    p.both(lambda: p.loft('c2', [armring(t, .468, .0275), armring(t, .522, .0315)], w_arm, auto=True)); panel(p, t, 'c1', .854, 1.47, -.018, .018, .0345, w=skirt, hem=h); [panel(p, t, 'metal', y-.006, y+.006, -.006, .006, .0370, w=skirt, hem=h) for y in (.94, 1.05, 1.16, 1.27, 1.38)]
    for g in (1, -1): panel(p, t, 'c2', .876, 1.035, .036*g, .138*g, .0340, 3, w=skirt, hem=h); panel(p, t, 'c1', .882, 1.002, .042*g, .132*g, .0365, 3, w=skirt, hem=h)
    panel(p, t, 'c2', 1.255, 1.365, -.038, -.112, .0335, 2, hem=h); panel(p, t, 'c1', 1.261, 1.338, -.043, -.107, .0355, 2, hem=h); return p
def rain(t):
    """Long, with a storm flap and the hood down the back"""
    h = (.775, .845, .915); p = top(t, .036, .524, h[0], 1.497, cuff=.008, neck=.016, wt=skirt, more=h[1:])
    p.loft('c1', [ring(t, 1.484, .034), ring(t, 1.500, .040, fx=-.004), ring(t, 1.552, .024, fx=-.006), ring(t, 1.552, .014, fx=-.006), ring(t, 1.490, .018)], w_body)
    panel(p, t, 'c2', .783, 1.47, -.028, .028, .0395, w=skirt, hem=h); [panel(p, t, 'metal', y-.006, y+.006, -.021, -.009, .0420, w=skirt, hem=h) for y in (.86, .98, 1.10, 1.22, 1.34, 1.45)]
    for g in (1, -1): panel(p, t, 'c2', .965, 1.002, .045*g, .142*g, .0390, 3, w=skirt, hem=h)
    bandring(p, t, 'reflect', 1.225, 1.250, .0385); p.both(lambda: p.loft('reflect', [armring(t, .195, .0335), armring(t, .220, .0335)], w_arm, auto=True))
    p.loft('c1', [ring(t, 1.462, .040), oval(V(-.036, 1.515, 0), X, Z, .104, .112, 12, 2.4), oval(V(-.072, 1.512, 0), X, Z, .104, .108, 12, 2.4), oval(V(-.088, 1.455, 0), X, Z, .088, .096, 12, 2.4), oval(V(-.082, 1.375, 0), X, Z, .060, .066, 12, 2.4), oval(V(-.070, 1.335, 0), X, Z, .030, .030, 12, 2.4)], w_torso); return p
def overalls(t):
    """A T-shirt (c1), tucked in, and the bib (c2) of whatever pants he has on"""
    p = top(t, .014, .175, .975); p.loft('c2', [ring(t, .925, .012), ring(t, .930, .0285), ring(t, .98, .0285), ring(t, 1.035, .0225), ring(t, 1.036, .012)], w_body)
    panel(p, t, 'c2', 1.03, 1.325, -.105, .105, .0215, 4, top=.86); panel(p, t, 'c2', 1.03, 1.215, -.110, .110, .0215, 4, True, top=.42)
    p.both(lambda: strap(p, t, 'c2', [(1.318, .076), (1.36, .080), (1.40, .084), (1.435, .088)], [(1.20, .034), (1.27, .050), (1.34, .066), (1.41, .082)], .0165, .0230))
    for g in (1, -1): panel(p, t, 'metal', 1.292, 1.332, .060*g, .094*g, .0265)
    panel(p, t, 'c2', 1.165, 1.270, -.052, .052, .0250, 2); panel(p, t, 'metal', 1.257, 1.263, -.050, .050, .0270, 2); return p
def puffer(t):
    """Quilted vest (c1) over long sleeves (c2)"""
    p = Piece(); n = 7; y0, y1 = .872, 1.462; R = [ring(t, y0+.004, .012)]                            # one tube above the other
    for i in range(n): a = y0+(y1-y0)*i/n; h = (y1-y0)/n; R += [ring(t, a, .023), ring(t, a+h*.5, .048-.010*ss(1.36, 1.46, a+h/2))]
    p.loft('c1', R+[ring(t, y1, .024), ring(t, 1.492, .024)], skirt); p.loft('c1', [ring(t, 1.478, .028), ring(t, 1.496, .040, fx=-.003), ring(t, 1.532, .034, fx=-.006), ring(t, 1.552, .018, fx=-.008), ring(t, 1.488, .010)], w_body); panel(p, t, 'c2', .876, 1.46, -.007, .007, .0480, w=skirt, hem=(.876, .915))
    sleeves(p, t, 'c2', .014, .515, .002)
    p.both(lambda: p.loft('c1', [armring(t, -.050, .006), armring(t, -.038, .026), armring(t, -.004, .032), armring(t, .034, .026), armring(t, .035, .012)], w_arm, auto=True)); return p
def visjacket(t):
    """The one road crews wear: dark where it gets dirty, stripes round the arms too"""
    h = (.850, .915); p = top(t, .032, .520, h[0], 1.497, cuff=.002, neck=.012, mats=lambda k, i: 'c2' if k < 3 else None, wt=skirt, more=h[1:]); p.loft('c1', [ring(t, 1.484, .032), ring(t, 1.500, .036, fx=-.005), ring(t, 1.545, .018, fx=-.008), ring(t, 1.545, .010, fx=-.008), ring(t, 1.484, .018)], w_body)
    for y in (1.030, 1.165): bandring(p, t, 'reflect', y, y+.050, .0345)
    for g in (1, -1): [panel(p, t, 'reflect', 1.215, 1.440, .074*g, .120*g, .0345, back=k) for k in (False, True)]
    p.both(lambda: [p.loft(m, [armring(t, d0, .0300), armring(t, d1, .0300+k)], w_arm, auto=True) for m, d0, d1, k in (('reflect', .125, .170, 0), ('reflect', .325, .370, 0), ('c2', .430, .521, .002))]); panel(p, t, 'c2', .854, 1.47, -.011, .011, .0365, w=skirt, hem=h); return p
def varsity(t):
    """Wool body (c1), leather sleeves (c2), knit at the hem, the cuffs and the neck"""
    h = .900; p = top(t, .027, .515, h, 1.492, cuff=.002, neck=.010, sl_mat='c2'); [bandring(p, t, m, y, y+k, .030+o) for m, y, k, o in (('c1', .888, .052, 0), ('c2', .903, .008, .0015), ('c2', .917, .008, .0015))]
    p.both(lambda: [p.loft(m, [armring(t, a, o), armring(t, b, o)], w_arm, auto=True) for m, a, b, o in (('c1', .474, .518, .0265), ('c2', .489, .496, .0280), ('c2', .501, .508, .0280))])
    p.loft('c1', [ring(t, 1.474, .029), ring(t, 1.500, .026, fx=-.003), ring(t, 1.516, .012, fx=-.004), ring(t, 1.480, .010)], w_body); p.loft('c2', [ring(t, 1.486, .0298, fx=-.002), ring(t, 1.495, .0288, fx=-.003)], w_body); panel(p, t, 'c2', .942, 1.47, -.003, .003, .0295, hem=h); [panel(p, t, 'c2', y-.007, y+.007, .004, .018, .0300, hem=h) for y in (1.00, 1.10, 1.20, 1.30, 1.40)]
    for y0, y1, z0, z1 in ((1.270, 1.370, .050, .068), (1.352, 1.370, .068, .092), (1.312, 1.330, .068, .092), (1.330, 1.352, .088, .104), (1.270, 1.312, .086, .104)): panel(p, t, 'c2', y0, y1, -z0, -z1, .0300, hem=h)      # an R
    return p

def pants(t, off, cuff, mat='c1', cargo=False, belt=True, turn=False):
    p = Piece(); p.loft(mat, [ring(t, .835, off-.012), ring(t, .87, off), ring(t, .93, off), ring(t, .975, off), ring(t, .992, off-.001), ring(t, .985, off-.02)], only('root'))
    ys = [cuff]+[y for y in (.18, .28, .38, .455, .50, .545, .64, .75, .85) if y > cuff+.03]+[.925]
    def leg():
        p.loft(mat, [legring(t, cuff+.004, off-.010)]+[legring(t, y, off+(.017*ss(.42, .16, y))) for y in ys], w_leg)
        if turn: p.loft('c2', [legring(t, cuff-.002, off+.027), legring(t, cuff+.045, off+.026), legring(t, cuff+.041, off)], w_leg)
        if cargo: p.box(mat, V(-.050, .56, .150*TYPES[t]['li']**.5+off*.4), V(.055, .71, .176*TYPES[t]['li']**.5+off*.4), w_leg); p.box('c2', V(-.053, .69, .152*TYPES[t]['li']**.5+off*.4), V(.058, .715, .180*TYPES[t]['li']**.5+off*.4), w_leg)
    p.both(leg)
    # the seat closes the gap between the legs
    p.box(mat, V(-.085, .83, -.045), V(.080, .90, .045), only('root'), None)
    if belt: p.loft('dark', [ring(t, .951, off-.004), ring(t, .952, off+.004), ring(t, .984, off+.004), ring(t, .985, off-.006)], only('root')); front(p, t, 'metal', .953, .983, (0, .021), off+.006, only('root'), steps=1)
    [front(p, t, 'c2', .885, .945, (z, .0025), off, only('root'), steps=1) for z in (.075, -.075)]
    return p
def jeans(t): return pants(t, .012, .075)
def rolled(t): return pants(t, .012, .115, turn=True)
def work(t): return pants(t, .018, .070, cargo=True)
def shorts(t): return pants(t, .020, .50, belt=False)
def sweats(t):
    p = pants(t, .021, .115, belt=False); p.both(lambda: p.loft('c2', [legring(t, .085, .012), legring(t, .128, .016)], w_leg)); [front(p, t, 'white', .90, .965, (z, .003), .0225, only('root'), steps=1) for z in (.014, -.014)]; return p
flare = lambda y: .017*ss(.42, .16, y)
def carpenter(t):
    """Double knees, a loop for the hammer, a pocket for the ruler"""
    o = .021; p = pants(t, o, .072, belt=True); L = TYPES[t]['li']**.5
    def more():
        R = [legring(t, y, o+.0045+flare(y)) for y in (.36, .38, .455, .50, .545, .60)]; [p.face('c2', [a[i], a[(i+1) % 8], b[(i+1) % 8], b[i]], w_leg) for a, b in zip(R, R[1:]) for i in (6, 7, 0)]
        p.box('c2', V(-.045, .600, .148*L+o*.55), V(-.005, .745, .168*L+o*.55), w_leg)
    p.both(more); p.box('c2', V(.008, .69, -.176*L-o*.6), V(.030, .80, -.150*L-o*.5), w_leg_l); return p
def vispants(t):
    o = .022; p = pants(t, o, .080, belt=False); p.loft('c2', [ring(t, .905, o+.001), ring(t, .955, o+.0035), ring(t, .994, o+.002), ring(t, .994, o-.010)], only('root'))
    p.both(lambda: [p.loft(m, [legring(t, y, o+.004+flare(y)), legring(t, y+h, o+.004+flare(y+h))], w_leg) for m, y, h in (('c2', .082, .075), ('reflect', .195, .048), ('reflect', .300, .048))]); return p
def track(t):
    """White stripes down the sides"""
    o = .019; p = pants(t, o, .085, belt=False)
    def stripes():
        R = [legring(t, y, o+.0035+flare(y)) for y in (.087, .18, .28, .38, .455, .50, .545, .64, .75, .85, .90)]
        for a, b in zip(R, R[1:]): m = lambda r, k: r[1]+(r[2]-r[1])*k; [p.face('c2', [m(a, k), m(a, k+.36), m(b, k+.36), m(b, k)], w_leg) for k in (.06, .58)]
    p.both(stripes); [front(p, t, 'c2', .905, .965, (z, .003), .0205, only('root'), steps=1) for z in (.014, -.014)]; return p
w_leg_l = lambda p: {SWAP(b): k for b, k in w_leg(p*V(1, 1, -1)).items()}

def shoe(kind):
    p = Piece(); top_ = {'boots': .205, 'sneakers': .098, 'western': .30, 'loafers': .085, 'rubber': .355}[kind]; tall = kind in ('boots', 'western', 'rubber'); up = 'c1'
    def wf(q): k = ss(.075, .125, q[0]); return {'foot_R': 1-k, 'toes_R': k} if q[1] < .11 else chain(-q[1], [('shin_R', -9), ('foot_R', -.115)], [.03])
    # soles and uppers: outlines from heel to toe
    nose = {'boots': .188, 'sneakers': .186, 'western': .205, 'loafers': .184, 'rubber': .190}[kind]; pt = 1.5 if kind == 'western' else 2.2
    def outline(y, g, f=0.):
        o = []
        for i in range(14):
            a = 2*math.pi*(i+.5)/14; ca, sa = math.cos(a), math.sin(a); x = (nose+f)*ca if ca > 0 else (.085+f)*ca; wd = (.047+f+g) if ca > 0 else (.037+f+g); e = pt if ca > 0 else 2.6; k = abs(sa)**(2/e)*(1 if sa > 0 else -1); o.append(V(-.004+x*(1 if ca < 0 else abs(ca)**(2/e-1) if abs(ca) > 1e-6 else 1), y, .100+wd*k))
        return o
    heel = .030 if kind != 'sneakers' else .026
    p.loft('sole' if kind != 'sneakers' else 'white', [outline(0, 0, .003), outline(heel*.95, 0, .005)], wf, close0=True)
    if tall: p.loft('sole', [outline(heel*.95, 0, .005), outline(heel, 0, -.002)], wf)
    a = outline(heel*.95, 0, .002); b = [V(q[0]*.97, .058 if q[0] > .05 else .068, .100+(q[2]-.100)*.93) for q in outline(0, 0, 0)]; c = [V(min(q[0]*.80, .105), .088 if q[0] > .02 else .092, .099+(q[2]-.100)*.80) for q in outline(0, 0, 0)]
    r = lambda y, o: [legring('m', y, o, 14)[i] for i in range(14)]
    if kind == 'rubber':                                                  # wide enough to go over the pants
        k = r(.080, .040); p.loft(up, [a, b, [q if q[0] > .075 else v for q, v in zip(c, k)], r(.120, .041), r(.18, .040), r(.28, .035), r(top_, .031)], wf); p.loft('c2', [r(top_, .031), r(top_+.002, .034), r(top_+.016, .034), r(top_+.017, .025), r(top_-.03, .006)], wf); return p.mirror()
    p.loft(up, [a, b, c, r(.105, .013)], wf); p.loft(up, [r(.105, .013)]+([r(.15, .013), r(top_, .018)] if tall else [r(max(top_, .108), .012)]), wf); e = max(top_, .108); p.loft('c2', [r(e, .018 if tall else .012), r(e+.012, .018 if tall else .010), r(e+.010, .002)], wf)
    if kind in ('boots', 'sneakers'):
        for y, x in ((.093, .075), (.082, .098), (.071, .121)): p.box('c2', V(x-.006, y-.002, .078), V(x+.006, y+.010, .122), wf)
        if kind == 'sneakers': p.box('c2', V(-.02, .034, .053), V(.05, .062, .057), wf); p.box('c2', V(-.02, .034, .143), V(.05, .062, .147), wf)
    if kind == 'loafers': p.box('c2', V(.070, .078, .068), V(.092, .090, .132), wf)
    return p.mirror()

# ---------------------------------------------------------------- head: hair, beards, hats, glasses
def scalp(p, mat, thick, bottom, wf=H, n=16, levels=6, lift=0., topy=None):
    """A shell over the skull: thick(angle, y), bottom(angle) = where it ends. Angle 0 is the face, pi the back"""
    R = []
    for l in range(levels+1):
        row = []
        for i in range(n):
            a = 2*math.pi*(i+.5)/n; f = a if a <= math.pi else 2*math.pi-a; yb = bottom(f); k = l/levels; y = yb+(1.8055-yb)*math.sin(k*math.pi/2)**.9
            cx, d, w = head_at(max(1.606, y)); q = thick(f, y); ca, sa = math.cos(a), math.sin(a); e = 2.35; s = (abs(ca)**e+abs(sa)**e)**(-1/e); row.append(V(cx+ca*s*(d+q), y+q*k**2*1.1+lift*k**2, sa*s*(w+q)))
        R.append(row)
    inner = [V(head_at(max(1.606, q[1]))[0]+(q[0]-head_at(max(1.606, q[1]))[0])*.88, q[1]+.002, q[2]*.88) for q in R[0]]; p.loft(mat, [inner]+R, wf, close1=True)
hl = lambda f, front, side, back: front+(side-front)*ss(.75, 1.25, f) if f < 1.6 else side+(back-side)*ss(1.6, 2.4, f)
flat = lambda hat, q: (lambda f, y: min(q(f, y), .006 if y > 1.70 else 1) if hat else q(f, y))
def hair(kind, hat=False):
    p = Piece(); L = lambda q: flat(hat, q)
    if kind == 'buzz': scalp(p, 'c1', L(lambda f, y: .005), lambda f: hl(f, 1.752, 1.672, 1.625))
    if kind == 'short': scalp(p, 'c1', L(lambda f, y: .010+.012*ss(1.70, 1.80, y)), lambda f: hl(f, 1.752, 1.668, 1.612))
    if kind == 'parted':
        scalp(p, 'c1', L(lambda f, y: .011+.020*ss(1.68, 1.79, y)), lambda f: hl(f, 1.750, 1.664, 1.602))
        if not hat: p.box('c1', V(.045, 1.752, -.052), V(.118, 1.800, .058), H, (.6, .8))
    if kind == 'slick': scalp(p, 'c1', L(lambda f, y: .008+.018*ss(2.0, 3.0, f)*ss(1.60, 1.68, y)), lambda f: hl(f, 1.757, 1.672, 1.560))
    if kind == 'mullet': scalp(p, 'c1', L(lambda f, y: .011+.012*ss(1.70, 1.80, y)+.012*ss(2.0, 2.8, f)), lambda f: hl(f, 1.752, 1.665, 1.500))
    if kind == 'long': scalp(p, 'c1', L(lambda f, y: .014+.012*ss(1.70, 1.80, y)+.008*ss(1.70, 1.55, y)), lambda f: hl(f, 1.756, 1.545, 1.475), levels=8)
    if kind == 'bob': scalp(p, 'c1', L(lambda f, y: .015+.012*ss(1.70, 1.80, y)+.012*ss(1.68, 1.60, y)), lambda f: hl(f, 1.742, 1.578, 1.565), levels=7)
    if kind in ('ponytail', 'bun'):
        scalp(p, 'c1', L(lambda f, y: .008+.006*ss(1.70, 1.80, y)), lambda f: hl(f, 1.757, 1.675, 1.625))
        if kind == 'ponytail': p.loft('c1', [oval(V(*c), V(.8, .6, 0), Z, r, r, 6, 2.2) for c, r in (((-.098, 1.735, 0), .016), ((-.130, 1.735, 0), .026), ((-.150, 1.690, 0), .030), ((-.150, 1.60, 0), .027), ((-.138, 1.50, 0), .010))], H, True, True, auto=True); p.loft('c2', [oval(V(-.108, 1.735, 0), Y, Z, .020, .020, 6), oval(V(-.118, 1.735, 0), Y, Z, .021, .021, 6)], H, True, True, auto=True)
        else: p.loft('c1', [oval(V(-.085-d, 1.765, 0), Y, Z, r, r, 8, 2.1) for d, r in ((0, .024), (.018, .037), (.045, .037), (.062, .018))], H, True, True, auto=True)
    if kind == 'curly': g = np.random.default_rng(4); N = g.uniform(-.006, .010, 400); scalp(p, 'c1', L(lambda f, y: .030+.022*ss(1.68, 1.79, y)+N[int(f*37+y*911) % 400]), lambda f: hl(f, 1.748, 1.655, 1.585))
    if kind == 'afro': scalp(p, 'c1', L(lambda f, y: .055+.02*ss(1.68, 1.78, y)), lambda f: hl(f, 1.752, 1.640, 1.595))
    if kind == 'mohawk':
        scalp(p, 'c1', L(lambda f, y: .003), lambda f: hl(f, 1.752, 1.672, 1.625))
        if not hat: K = [(.092, 1.752, .03), (.075, 1.787, .055), (.03, 1.806, .075), (-.03, 1.806, .078), (-.080, 1.780, .065), (-.103, 1.73, .045), (-.100, 1.665, .02)]; [p.loft('c1', [[V(a[0]*q, a[1]-.012, -.013), V(a[0]*q, a[1]-.012, .013), V(a[0]*(1+a[2]*3*(k*.5)), a[1]+a[2]*k, .004), V(a[0]*(1+a[2]*3*(k*.5)), a[1]+a[2]*k, -.004)] for a, q, k in ((K[i], 1, 1), (K[i+1], 1, 1))], H, i == 0, i == len(K)-2, auto=True) for i in range(len(K)-1)]
    return p
def beard(kind):
    p = Piece()
    def jawshell(th, y0, y1, amax, drop=0.):
        n = 12; ys = [y0, 1.574, 1.600, y1]; R = []
        for y in ys:
            row = []
            for i in range(n+1):
                a = -amax+2*amax*i/n; f = abs(a)/amax; yy = y+(0 if y != y1 else ss(.55, 1., f)*.060-ss(.30, .0, f)*.0); cx, d, w = head_at(max(yy, 1.556)); e = 2.35; ca, sa = math.cos(a), math.sin(a); s = (abs(ca)**e+abs(sa)**e)**(-1/e); q = th*(1-.75*ss(.75, 1, f))+(drop*.3 if y == y0 else 0); row.append(V(cx+ca*s*(d+q), yy-(drop if y == y0 else 0)*(1-f), sa*s*(w+q)))
            R.append(row)
        for a, b in zip(R, R[1:]): [p.face('c1', [a[i], a[i+1], b[i+1], b[i]], H) for i in range(n)]
        for i in range(n): p.face('c1', [R[-1][i], R[-1][i+1], R[-1][i+1]*V(.94, 1, .94), R[-1][i]*V(.94, 1, .94)], H); p.face('c1', [R[0][i]*V(.6, 1, .6), R[0][i+1]*V(.6, 1, .6), R[0][i+1], R[0][i]], H)
    def tash(h=.010, w=.032): [p.face('c1', [V(head_x(y, abs(z))+.0085, y-(.007 if abs(z) > .02 else 0), z) for y, z in ((1.6235, z0), (1.6235, z1), (1.6235+h, z1), (1.6235+h, z0))], H) for z0, z1 in ((-w, -.0), (.0, w))]; p.face('c1', [V(head_x(1.6335, abs(z))+q, 1.6335-(.007 if abs(z) > .02 else 0), z) for z, q in ((-w, .0085), (w, .0085), (w, 0), (-w, 0))], H)
    if kind == 'stubble': jawshell(.0025, 1.556, 1.603, 1.75); tash(.008, .026)
    if kind == 'full': jawshell(.013, 1.552, 1.603, 1.80, .012); tash()
    if kind == 'long': jawshell(.018, 1.548, 1.603, 1.80, .070); tash(.012, .036)
    if kind == 'goatee': jawshell(.011, 1.552, 1.601, .62, .012); tash(.010, .026)
    if kind == 'tash': tash(.012, .037)
    if kind == 'handlebar': tash(.012, .040); [p.face('c1', [V(head_x(y, abs(z))+.0085, y, z) for y, z in ((1.578, .040*g), (1.578, .048*g), (1.626, .045*g), (1.626, .034*g))][::g], H) for g in (1, -1)]
    return p
def hat(kind):
    p = Piece()
    if kind in ('bucket', 'trapper', 'muffs'): return dict(bucket=bucket, trapper=trapper, muffs=muffs)[kind]()
    if kind in ('cap', 'trucker', 'capback'):
        g = -1 if kind == 'capback' else 1; rim = 1.738; scalp(p, 'c1', lambda f, y: .013+.004*ss(1.76, 1.80, y), lambda f: rim, levels=5, n=16, lift=.010)
        if kind == 'trucker': q = [k for k in range(len(p.q)) if np.mean([v[0] for v in p.q[k][1]]) > .045 and np.mean([v[1] for v in p.q[k][1]]) < 1.80]; p.q = [('c2' if k in q else m, P, w) for k, (m, P, w) in enumerate(p.q)]
        n = 9; I = []; O_ = []
        for i in range(n): a = -1.25+2.5*i/(n-1); cx, d, w = head_at(rim); I.append(V(cx+g*(d+.012)*math.cos(a)**.8 if math.cos(a) > 0 else cx, rim+.004, (w+.012)*math.sin(a))); O_.append(V(cx+g*(d+.012+.075*math.cos(a)**.55), rim-.004-.012*abs(math.sin(a))**2, (w+.008)*math.sin(a)))
        for i in range(n-1):
            f = [I[i], I[i+1], O_[i+1], O_[i]][::-g]; dn = [q-V(0, .006, 0) for q in f][::-1]; mm = 'c2' if kind == 'cap' else 'c1'; p.out(mm, f, H, V(0, 0, 0)); p.out(mm, dn, H, V(0, 9, 0)); p.out(mm, [O_[i]-V(0, .006, 0), O_[i], O_[i+1], O_[i+1]-V(0, .006, 0)], H, V(0, 1.74, 0))
        p.box('c2', V(-.014, 1.829, -.006), V(-.002, 1.835, .006), H)
        if kind != 'capback': p.face('white' if kind == 'cap' else 'c1', [V(q[0], q[1], q[2]) for q in (V(.1195, 1.753, -.020), V(.1195, 1.753, .020), V(.1105, 1.785, .017), V(.1105, 1.785, -.017))], H)
    if kind == 'beanie': scalp(p, 'c1', lambda f, y: .015+.006*ss(1.76, 1.80, y), lambda f: hl(f, 1.728, 1.700, 1.668), levels=6, lift=.022); scalp2 = Piece(); scalp(scalp2, 'c2', lambda f, y: .022, lambda f: hl(f, 1.722, 1.694, 1.662), levels=8); p.q += [q for q in scalp2.q if max(v[1] for v in q[1]) < 1.756]
    if kind == 'hardhat':
        scalp(p, 'c1', lambda f, y: .026+.006*ss(1.76, 1.80, y), lambda f: 1.742, levels=6, lift=.018); cx, d, w = head_at(1.742); p.loft('c1', [oval(V(cx, 1.744, 0), X, Z, d+.020, w+.020, 16), oval(V(cx+.012, 1.737, 0), X, Z, d+.052, w+.038, 16), oval(V(cx+.012, 1.742, 0), X, Z, d+.050, w+.036, 16), oval(V(cx, 1.752, 0), X, Z, d+.026, w+.026, 16)], H)
        K = [(.124, 1.765), (.105, 1.812), (.060, 1.842), (-.010, 1.856), (-.078, 1.842), (-.118, 1.808), (-.132, 1.765)]; [p.loft('c1', [[V(a[0], a[1]-.02, -.014), V(a[0], a[1]-.02, .014), V(a[0], a[1], .010), V(a[0], a[1], -.010)] for a in (K[i], K[i+1])], H, auto=True) for i in range(6)]; p.box('c2', V(.108, 1.765, -.022), V(.135, 1.79, .022), H)
    if kind == 'western':
        cx, d, w = head_at(1.738); R = lambda y, a, b, dx=0: oval(V(cx+dx, y, 0), X, Z, d+a, w+b, 16, 2.3); p.loft('c1', [R(1.738, .006, .006), R(1.752, .012, .012), R(1.80, .008, .008), R(1.86, -.006, -.004)], H); T_ = R(1.86, -.006, -.004); c = V(cx, 1.838, 0); n = 16; [p.out('c1', [T_[i], T_[(i+1) % n], c], H, V(cx, 1.5, 0)) for i in range(n)]
        p.loft('c2', [R(1.750, .014, .014), R(1.775, .013, .013)], H); a = R(1.742, .010, .010); b = [V(q[0]*1.0, 1.736+.055*abs(q[2]/(w+.075))**2.2-.018*max(0, q[0]/(d+.08))**2, q[2]) for q in R(0, .075, .062)]; dn = lambda r: [q-V(0, .005, 0) for q in r]; p.loft('c1', [dn(a), dn(b), b, a], H)
    if kind == 'bandana': scalp(p, 'c1', lambda f, y: .009, lambda f: hl(f, 1.735, 1.712, 1.690), levels=5); p.box('c2', V(-.135, 1.690, -.012), V(-.100, 1.712, .012), H); [p.face('c1', q, H) for g in (1, -1) for a in [[V(-.118, 1.70, .004*g), V(-.150, 1.62, .030*g), V(-.135, 1.60, .012*g)]] for q in (a, a[::-1])]
    return p
def bucket():
    p = Piece(); cx, d, w = head_at(1.738); R = lambda y, a, b: oval(V(cx, y, 0), X, Z, d+a, w+b, 16, 2.3); p.loft('c1', [R(1.738, .010, .010), R(1.780, .016, .016), R(1.820, .008, .008), R(1.829, -.006, -.006)], H, close1=True)
    p.loft('c2', [R(1.746, .0145, .0145), R(1.766, .0170, .0170)], H); p.loft('c1', [R(1.744, .008, .008), R(1.704, .046, .046), R(1.708, .049, .049), R(1.750, .0135, .0135)], H); return p
def trapper():
    """Fur over the ears"""
    p = Piece(); scalp(p, 'c1', lambda f, y: .018+.006*ss(1.76, 1.80, y), lambda f: hl(f, 1.735, 1.700, 1.690), levels=5, lift=.016); cx, d, w = head_at(1.70)
    p.loft('c2', [[V(head_x(1.74, abs(z))+a-.10*abs(z)-b, y, z*c) for a, L in ((.012, (-.058, -.030, 0, .030, .058)), (.036, (.058, .030, 0, -.030, -.058))) for z in L] for y, b, c in ((1.738, 0, 1.), (1.768, .001, 1.06), (1.796, .010, .92))], H, True, True, auto=True)
    p.both(lambda: p.loft('c2', [oval(V(x, y, z), X, Z, a, b, 8, 2.8) for y, x, z, a, b in ((1.758, -.004, w+.012, .058, .013), (1.70, -.006, w+.019, .056, .017), (1.64, .000, w+.017, .046, .016), (1.592, .012, w+.006, .030, .012))], H, True, True, auto=True))
    p.loft('c2', [oval(V(x, y, 0), X, Z, a, b, 10, 2.8) for y, x, a, b in ((1.755, -.118, .018, .064), (1.68, -.128, .022, .066), (1.612, -.120, .014, .054))], H, True, True, auto=True); return p
def muffs():
    """Ear defenders"""
    p = Piece(); cx, d, w = head_at(1.67); A = [-1.42+2.84*i/10 for i in range(11)]
    p.loft('dark', [[V(x, 1.716+(.112+k)*math.cos(a), (w+.026+k)*math.sin(a)) for x, k in ((-.020, 0), (.012, 0), (.012, .007), (-.020, .007))] for a in A], H, True, True, auto=True)
    p.both(lambda: [p.loft(m, [oval(V(-.004, 1.672, z), Y, X, a, b, 10, 2.5) for z, a, b in L], H, True, True, auto=True) for m, L in (('dark', ((w+.004, .036, .029), (w+.018, .038, .031))), ('c1', ((w+.016, .043, .034), (w+.034, .040, .032), (w+.043, .026, .020))))]); return p
def goggles():
    p = Piece(); y, h, wz = 1.686, .026, .064; q = [V(0, y+b, a) for a, b in ((-.020, -h), (-.050, -h*.96), (-wz, -h*.4), (-wz, h*.5), (-.052, h), (.052, h), (wz, h*.5), (wz, -h*.4), (.050, -h*.96), (.020, -h), (0, -h*.45))]
    at = lambda k, dx, by=0.: [V(head_x(1.69, abs(v[2])*by if by else min(abs(v[2]), .070))+dx, y+(v[1]-y)*k, v[2]*k) for v in q]; a, b, c = at(1., .001), at(1.02, .026, .72), at(.86, .027, .72)
    p.loft('c1', [a, b, c], H, auto=True); m = sum(c)/len(c)+V(.004, 0, 0); [p.out('glass', [c[i], c[(i+1) % len(c)], m], H, V(0, y, 0)) for i in range(len(c))]
    n = 12; S = [headring(yy, .0105, 16) for yy in (y-.011, y+.011)]; [p.out('dark', [S[0][i], S[0][(i+1) % 16], S[1][(i+1) % 16], S[1][i]], H, V(0, y, 0)) for i in range(16) if (S[0][i][0]+S[0][(i+1) % 16][0])/2 < .070]; return p
def dustmask():
    """Safety glasses and a dust mask"""
    p = glasses('safety'); p.q = [('clear' if m == 'glass' else m, P, w) for m, P, w in p.q]; K = [(math.cos(a), math.sin(a)) for a in [2*math.pi*(i+.5)/10 for i in range(10)]]; yc = 1.622
    R = [[V(head_x(yc+s*h, abs(c)*w)*(1 if k < 2 else 0)+(x if k < 2 else 0)+(xx if k == 2 else 0), yc+s*h+dy, c*w) for c, s in K] for k, (w, h, x, dy, xx) in enumerate(((.050, .040, .003, 0, 0), (.044, .035, .016, 0, 0), (.020, .017, 0, .002, head_x(1.62, 0)+.034)))]
    p.loft('white', R, H, False, True, auto=True); p.box('metal', V(head_x(1.657, 0)+.012, 1.652, -.014), V(head_x(1.657, 0)+.020, 1.656, .014), H)
    for yy in (1.612, 1.640): S = [headring(max(yy, 1.606)+k, .004, 16) for k in (0, .005)]; [p.out('white', [S[0][i], S[0][(i+1) % 16], S[1][(i+1) % 16], S[1][i]], H, V(0, yy, 0)) for i in range(16) if S[0][i][0] < .070]
    return p
def glasses(kind):
    if kind in ('goggles', 'dustmask'): return goggles() if kind == 'goggles' else dustmask()
    p = Piece(); lens = 'glass' if kind != 'reading' else 'clear'; y, h, z0, z1 = {'shades': (1.686, .017, .008, .053), 'reading': (1.683, .015, .012, .049), 'safety': (1.686, .023, .0, .062), 'aviator': (1.680, .021, .009, .055)}[kind]
    for g in (1, -1):
        x = lambda z: head_x(1.69, abs(z)*.8)+.014+(.004 if kind == 'safety' else 0); q = [V(x(z), yy, z*g) for yy, z in ((y-h, z0+(.008 if kind == 'aviator' else 0)), (y-h, z1-(.006 if kind == 'aviator' else 0)), (y+h, z1), (y+h, z0))][::g]
        p.face(lens, q, H); p.face(lens, q[::-1], H); f = .0028; e = lambda a, b: p.box('c1', V(min(a[0], b[0])-f, min(a[1], b[1])-f*.6, min(a[2], b[2])-f*.6), V(max(a[0], b[0])+f*.6, max(a[1], b[1])+f*.6, max(a[2], b[2])+f*.6), H)
        A = [V(x(z), yy, z*g) for yy, z in ((y-h, z0), (y-h, z1), (y+h, z1), (y+h, z0))]; e(A[2], A[3]); 
        if kind in ('shades', 'reading'): e(A[0], A[1]); e(A[1], A[2]); e(A[3], A[0])
        a, b = V(x(z1), y+h*.5, z1*g), V(-.012, 1.692, .0835*g); n = np.array([0, 1, 0]); p.loft('c1', [[c+V(0, .003, .0012*g), c+V(0, .003, -.0012*g), c+V(0, -.003, -.0012*g), c+V(0, -.003, .0012*g)][::g] for c in (b, V(a[0]-.012, a[1], .0790*g), a)], H, auto=True)
    p.box('c1', V(head_x(1.69, 0)+.009, y+h*.25, -.013), V(head_x(1.69, 0)+.014, y+h*.25+.004, .013), H); return p
def gloves(): p = Piece(); hand(p, .0035, 'c1'); n = len(p.q); p.loft('c2', [armring('m', d, o) for d, o in ((UP+FO-.045, .013), (UP+FO+.004, .010))], w_arm, auto=True); return p.mirror()
def gloves_weld():
    """Leather up to the middle of the forearm, over the sleeve"""
    p = Piece(); hand(p, .0050, 'c1'); p.loft('c2', [armring('m', d, o) for d, o in ((UP+FO+.006, .012), (UP+FO-.030, .024), (UP+FO-.125, .040), (UP+FO-.126, .034), (UP+FO-.060, .022))], w_arm, auto=True); return p.mirror()
def gloves_thin(): p = Piece(); hand(p, .0018, 'c1'); p.loft('c1', [armring('m', d, o) for d, o in ((UP+FO-.034, .0060), (UP+FO+.004, .0050))], w_arm, auto=True); return p.mirror()
def watch(): p = Piece(); L = [armring('m', d, .0045) for d in (UP+FO-.030, UP+FO-.012)]; p.loft('c1', L, w_arm, auto=True); c = SH+AD*(UP+FO-.021); n = np.cross(AD, X); p.box('c2', V(-.014, -.014, .030), V(.014, .014, .040), only('farm_R'), at=(c, X, AD, n)); q = Piece(); q.q = p.q; q.mirror(); q.q = q.q[len(q.q)//2:]; return q
def toolbelt(t):
    p = Piece(); p.loft('c1', [ring(t, .924, .016), ring(t, .925, .030), ring(t, .975, .030), ring(t, .976, .016)], only('root')); front(p, t, 'metal', .928, .972, (0, .024), .032, only('root'), steps=1); w = torso(t, .93)[2]
    for g in (1, -1): p.box('c2', V(-.06, .80, (w+.022)*g-(.0 if g > 0 else .05)), V(.07, .935, (w+.022)*g+(.05 if g > 0 else .0)), only('root'))
    p.box('metal', V(.0, .90, w+.035), V(.02, .99, w+.05), only('root')); p.box('c1', V(-.03, .90, -w-.055), V(-.005, 1.0, -w-.035), only('root')); return p
def backpack(t):
    p = Piece(); d = torso(t, 1.25)[1]; p.loft('c1', [oval(V(-d-.095, y, 0), X, Z, a, b, 12, 3.) for y, a, b in ((1.02, .060, .125), (1.06, .078, .140), (1.30, .078, .140), (1.40, .062, .115), (1.42, .030, .08))], only('chest'), True, True); p.box('c2', V(-d-.200, 1.06, -.095), V(-d-.165, 1.22, .095), only('chest'))
    for z in (.105, -.105): front(p, t, 'c2', 1.14, 1.43, (z, .018), .040, steps=4)
    return p
def straps(p, t, half): p.both(lambda: strap(p, t, 'c2', [(1.09, .118), (1.19, .108), (1.30, .102), (1.385, .098), (1.435, .092)], [(1.28, .088), (1.385, .088), (1.435, .088)], half, .041))
def hip_bag(t):
    """On the belt, in the small of the back"""
    p = Piece(); o = .042; w = only('root'); p.loft('dark', [ring(t, .948, o-.006), ring(t, .949, o), ring(t, .976, o), ring(t, .977, o-.006)], w); front(p, t, 'metal', .950, .975, (0, .020), o+.002, w, steps=1); b = side_x(t, .97, 0, o, True)
    p.loft('c1', [oval(V(b-x, y, 0), X, Z, a, c, 12, 3.) for y, x, a, c in ((.905, .030, .026, .100), (.925, .038, .042, .128), (.985, .040, .044, .134), (1.020, .032, .034, .124), (1.030, .024, .018, .100))], w, True, True); p.box('c2', V(b-.098, .918, -.075), V(b-.076, .976, .075), w); p.box('dark', V(b-.0835, .992, -.095), V(b-.070, .998, .095), w); return p
def tool_pack(t):
    """Stiff, a hard bottom, and what he needs most sticks out at the top"""
    p = Piece(); b = -torso(t, 1.25)[1]-.022; w = only('chest'); B_ = lambda m, x0, x1, y0, y1, z0, z1, tp=None: p.box(m, V(b-x1, y0, z0), V(b-x0, y1, z1), w, tp); B_('dark', 0, .165, 1.00, 1.055, -.148, .148); B_('c1', .002, .150, 1.055, 1.345, -.142, .142); B_('c2', .150, .185, 1.065, 1.205, -.120, .120); B_('c1', .150, .172, 1.215, 1.325, -.110, .110)
    p.both(lambda: B_('c2', .030, .125, 1.07, 1.20, .142, .172)); [B_('c2', .150, .1885, 1.065, 1.215, z-.005, z+.005) for z in (-.055, 0, .055)]; B_('dark', .010, .030, 1.345, 1.385, -.05, .05, (1, .7))
    B_('wood', .100, .122, 1.345, 1.455, .070, .092); B_('metal', .078, .146, 1.440, 1.472, .066, .096); B_('metal', .106, .114, 1.345, 1.420, -.030, -.010); B_('metal', .106, .114, 1.415, 1.455, -.042, .002); B_('yellow', .060, .130, 1.345, 1.440, -.106, -.090); B_('red', .098, .120, 1.345, 1.405, .022, .044)
    straps(p, t, .022); return p
def frame_pack(t):
    """Tubes, a big bag on them, a bedroll below and a mat on top"""
    p = Piece(); b = -torso(t, 1.25)[1]-.024; w = only('chest'); rod = lambda P, r, m='metal': p.loft(m, [oval(V(b-x, y, z), *U_, r, r, 5, 2.) for x, y, z, U_ in P], w, True, True, auto=True)
    for z in (.128, -.128): rod([(.012, .905, z, (X, Z)), (.012, 1.565, z, (X, Z))], .0085)
    for y in (.93, 1.545): rod([(.012, y, -.128, (X, Y)), (.012, y, .128, (X, Y))], .0085)
    p.loft('c1', [oval(V(b-.115, y, 0), X, Z, a, c, 12, 3.2) for y, a, c in ((1.055, .082, .142), (1.075, .092, .155), (1.40, .094, .158), (1.47, .082, .146), (1.488, .050, .105))], w, True, True)
    p.box('c2', V(b-.245, 1.10, -.110), V(b-.200, 1.29, .110), w); p.both(lambda: p.box('c2', V(b-.160, 1.09, .152), V(b-.060, 1.27, .195), w)); p.loft('c2', [oval(V(b-.112, y, 0), X, Z, a, c, 12, 3.2) for y, a, c in ((1.425, .098, .160), (1.478, .086, .150), (1.494, .054, .109))], w, False, True)
    for y, r, m, x in ((.985, .066, 'c2', .085), (1.540, .044, 'yellow', .100)): p.loft(m, [oval(V(b-x, y, z), X, Y, r*k, r*k, 8, 2.) for z, k in ((-.205, .86), (-.195, 1), (.195, 1), (.205, .86))], w, True, True, auto=True); [p.loft('dark', [oval(V(b-x, y, z+g), X, Y, r+.003, r+.003, 8, 2.) for g in (-.008, .008)], w, True, True, auto=True) for z in (.105, -.105)]
    p.loft('dark', [ring(t, .940, .036), ring(t, .941, .042), ring(t, .985, .042), ring(t, .986, .036)], only('root')); front(p, t, 'metal', .945, .980, (0, .020), .044, only('root'), steps=1)
    straps(p, t, .025); return p

TOPS = {'tee': tee, 'tank': tank, 'long': longsleeve, 'flannel': flannel, 'work': workshirt, 'hoodie': hoodie, 'jacket': jacket, 'denim': denim, 'hivis': hivis, 'coverall': coverall,
    'chore': chore, 'rain': rain, 'overalls': overalls, 'puffer': puffer, 'visjacket': visjacket, 'varsity': varsity}
LEGS = {'jeans': jeans, 'rolled': rolled, 'work': work, 'shorts': shorts, 'sweats': sweats, 'carpenter': carpenter, 'vis': vispants, 'track': track}
SHOES = ('boots', 'sneakers', 'western', 'loafers', 'rubber'); HAIR = ('buzz', 'short', 'parted', 'slick', 'mullet', 'long', 'bob', 'ponytail', 'bun', 'curly', 'afro', 'mohawk')
PACKS = {'hip': hip_bag, 'tool': tool_pack, 'frame': frame_pack}; BEARDS = ('stubble', 'full', 'long', 'goatee', 'tash', 'handlebar'); HATS = ('cap', 'trucker', 'capback', 'beanie', 'hardhat', 'western', 'bandana', 'bucket', 'trapper', 'muffs'); GLASS = ('shades', 'reading', 'safety', 'aviator', 'goggles', 'dustmask')

def materials():
    m = ['// The people. c1 and c2 are the colours of a piece, skin is the skin; the engine makes a copy with the right colour for everybody (gfx/Person.cpp)']
    for n, c in dict(c1=(.5, .5, .5), c2=(.3, .3, .3), skin=(.78, .58, .46), lip=(.60, .36, .31), white=(.90, .90, .88), eye=(.10, .08, .07), lash=(.12, .09, .08), dark=(.09, .08, .08), sole=(.12, .11, .10), metal=(.62, .63, .65), reflect=(.82, .84, .80), glass=(.03, .035, .045), red=(.70, .10, .08), yellow=(.86, .72, .22), wood=(.55, .38, .22), spraycan=(.75, .76, .78)).items():
        m.append(f'material rigit_ps_{n}\n{{\n  technique\n  {{\n    pass\n    {{\n      ambient {c[0]} {c[1]} {c[2]}\n      diffuse {c[0]} {c[1]} {c[2]}\n    }}\n  }}\n}}')
    m.append('material rigit_ps_clear\n{\n  technique\n  {\n    pass\n    {\n      ambient .8 .85 .9 .25\n      diffuse .8 .85 .9 .25\n      scene_blend alpha_blend\n      depth_write off\n    }\n  }\n}')
    open(OUT+'rigit_person.material', 'w').write('\n'.join(m)+'\n')

if __name__ == '__main__':
    import glob; [os.remove(f) for f in glob.glob(OUT+'rigit_p*')+glob.glob(OUT+'rigit_t*')]; write_skeleton(); materials(); total = {}
    for t in TYPES:
        total['body_'+t] = body(t).write('rigit_ps_body_'+t)
        for n, f in TOPS.items(): total['top_'+n+'_'+t] = f(t).write(f'rigit_ps_top_{n}_{t}')
        for n, f in LEGS.items(): total['leg_'+n+'_'+t] = f(t).write(f'rigit_ps_leg_{n}_{t}')
        total['belt_'+t] = toolbelt(t).write('rigit_ps_belt_'+t); total['pack_'+t] = backpack(t).write('rigit_ps_pack_'+t)
        for n, f in PACKS.items(): total['pack_'+n+'_'+t] = f(t).write(f'rigit_ps_pack_{n}_{t}')
    brows().write('rigit_ps_brows'); gloves().write('rigit_ps_gloves'); total['gloves_weld'] = gloves_weld().write('rigit_ps_gloves_weld'); total['gloves_thin'] = gloves_thin().write('rigit_ps_gloves_thin'); watch().write('rigit_ps_watch')
    for n in SHOES: total['shoe_'+n] = shoe(n).write('rigit_ps_shoe_'+n)
    for n in HAIR: total['hair_'+n] = hair(n).write('rigit_ps_hair_'+n); hair(n, True).write('rigit_ps_hair_'+n+'_h')
    for n in BEARDS: beard(n).write('rigit_ps_beard_'+n)
    for n in HATS: total['hat_'+n] = hat(n).write('rigit_ps_hat_'+n)
    for n in GLASS: total['eyes_'+n] = glasses(n).write('rigit_ps_eyes_'+n)
    print(total)
    subprocess.run([sys.executable, os.path.join(HERE, 'build_tools.py')], check=True); subprocess.run([sys.executable, os.path.join(HERE, 'build_cockpit.py')], check=True)
