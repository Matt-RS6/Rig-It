"""The Kumo's body, panel by panel. parts = build() -> {mesh name: [Blender objects]}; the same names as in the game."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'truck')]
import model as T
from model import Soup, V, PA, PB, CH, BK, ST, FR, RB, LM, RD, AM, IN as INT, AL, WH, GL
from shape import *

parts = T.parts; SIDES = ((-1, 'L'), (1, 'R')); SKIN = .010
TRIM = 'lamp_ring'; T.MATS.update(lamp_ring=(.30,.31,.32), shine=(.50,.52,.54), lens=(.92,.94,.96), seam=(.008,.008,.009)); LN, SM = 'lens', 'seam'; GAP = .0022            # clear plastic over the lamps, and the dark line between two panels
T.GLYPH.update({'K': [(0,1),(0,0)], 'M': [(0,0),(0,1),(.38,.35),(.76,1),(.76,0)], 'O': [(.14,0),(0,.16),(0,.84),(.14,1),(.52,1),(.66,.84),(.66,.16),(.52,0),(.14,0)]})
_to = Soup.to
def to(s, part, solid=0, face_dir=None, smooth=False):
    o = _to(s, part, solid, face_dir, False)
    if smooth:
        T.bpy.context.view_layer.update(); me = T.bpy.data.meshes.new_from_object(o.evaluated_get(T.bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me
        for p in me.polygons: p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(34))
    return o
Soup.to = to
def grid(s, rows, m, skip=()):
    """Quads between lines of points; m: a material, or a function of (row, column)"""
    v = [p for r in rows for p in r]; n = len(rows[0]); f, q = [], []
    for i in range(len(rows)-1):
        for j in range(n-1):
            k = m(i, j) if callable(m) else m
            if k is None: continue
            a = [i*n+j, i*n+j+1, (i+1)*n+j+1, (i+1)*n+j]; u = []
            for t in a:
                if not any((V(v[t])-V(v[w])).length < 2e-5 for w in u): u.append(t)
            if len(u) > 2: f.append(tuple(u)); q.append(k)
    base = len(s.v); s.v += [V(p) for p in v]; s.f += [tuple(t+base for t in x) for x in f]; s.m += q; return s
def mir(rows, sd): return rows if sd > 0 else [[(x, -y, z) for x, y, z in r] for r in rows]
def heights(c, lo, hi, L=(.36, .48, .60, .70)):
    """The rows of one upright line: the same everywhere, cut off at lo and hi"""
    Z = [SILL, .25, .30, *L]; top = [lerp(L[-1], c.h, t) for t in (.35, .58, .76, .90, 1)]; return [min(max(z, lo), hi) for z in Z+top]
def wall(X, lo, hi=None, m=PA, more=0.):
    C = [Col(x=x) for x in X]; return [[c.at(z, more) for z in heights(c, lo(c.X), hi(c.X) if hi else 9)] for c in C]
def cap(rows): return rows
def xs(a, b, step=.10, *extra):
    X = sorted({a, b, *[e for e in extra if a < e < b]}); out = [X[0]]
    for p, q in zip(X, X[1:]): out += frange(p, q, max(1, math.ceil((q-p)/step-.01)))[1:]
    return out
def near(cx, r=AR+.045): return [cx+t for t in (-r, -r+.012, -r+.035, -.33, -.29, -.24, -.18, -.12, -.06, 0, .06, .12, .18, .24, .29, .33, r-.035, r-.012, r)]
RING = (.44, .42, .4041, .4035, .401, .395, .385, .37, .35, .33, .29, .24, .20)
def lipped(s, X, f, sd, d, m):
    """The edge of a wheel arch, turned in"""
    P = [Col(x=x).at(f(x)) for x in X]; grid(s, mir([[p for p in P], [(x, y-d, z) for x, y, z in P]], sd), m)
def top_front(c): I = c.inn; return (c.X+c.nx*I, c.sd*(c.Y+c.ny*I), hood_z(c.X+c.nx*I, c.Y+c.ny*I))

# ---------------------------------------------------------------- hood, fenders, nose, front bumper
XL = -.50                                    # on the side: lamps in front of it, fender behind
YH = .50                                     # the corner of the hood at the nose
def hood_edge():
    """The line between hood and fender, from the nose to the glass"""
    a = Col(y=YH); p = top_front(a); X = frange(p[0], .64, 12); f0 = p[1]-hood_y(p[0]); return [(x, hood_y(x)+f0*max(0, 1-(x-p[0])/.5), None) for x in X]
EDGE = [(x, y, hood_z(x, y)) for x, y, _ in hood_edge()]
def edge_at(x):
    for (a, b, _), (c, d, _) in zip(EDGE, EDGE[1:]):
        if x <= c: y = lerp(b, d, max(0, (x-a)/(c-a))); return (x, y, hood_z(x, y))
    return EDGE[-1]
def hood_part():
    F = [-1, -.86, -.62, -.31, 0, .31, .62, .86, 1]; rows = []
    for i in range(13):
        r = []
        for f in F:
            c = Col(y=f*YH); a = top_front(c); xb = cowl_x(f*.69)-.055; t = i/12; x = lerp(a[0], xb, t); y = f*(edge_at(x)[1]-GAP)
            crease = .010*math.exp(-((abs(f)-.72)/.16)**2)*min(1, 4*t); r.append((x, y, hood_z(x, y)+(crease if abs(f) < 1 else 0)))
        rows.append(r)
    s = Soup(); grid(s, rows, PA); s.to('hood', solid=SKIN, face_dir=(0,0,1), smooth=True)
    s = Soup(); [s.beam((-.70, y, .725), (.52, y*1.12, .915), .05, .022, m=PB) for y in (-.36, .36)]; s.beam((-.68,-.40,.722), (-.68,.40,.722), .05, .02, m=PB); s.beam((.50,-.52,.915), (.50,.52,.915), .05, .02, m=PB); s.to('hood')
def fender(sd, n):
    f = arch(0); lo = lambda x: max(f(x), BUMP_F) if x < -.243 else f(x); s = Soup(); X = xs(XL, D0-GAP, .09, *near(0), -.243)
    grid(s, mir(wall(X, lo), sd), PA)
    rows = []                                # the top, from the shoulder to the hood
    for x in X: a = Col(x=x).at(Col(x=x).h); b = edge_at(x); m_ = [(a[k]+b[k])/2 for k in range(3)]; rows.append([a, (m_[0], m_[1], m_[2]+.006), b])
    C = [Col(y=y) for y in (YH, .60, .68)]+[Col(x=x) for x in (-.72, -.64, -.57, XL)]; C = [c for c in C if c.X <= XL+1e-6]; C.sort(key=lambda c: c.X); e0 = EDGE[0][0]; front = []
    for i, c in enumerate(C): a = top_front(c); b = edge_at(lerp(e0, XL, i/(len(C)-1))) if i else EDGE[0]; front.append([a, tuple((a[k]+b[k])/2+(.004 if k == 2 and 0 < i else 0) for k in range(3)), b])
    grid(s, mir(rows, sd), PA); grid(s, mir(front, sd), PA); lipped(s, near(0), f, sd, .03, PA); s.to('fender_'+n, solid=.004, face_dir=(0,sd,.3), smooth=True)
    s = Soup(); P = [skin(x, .815, sd) for x in (.30, .37)]; s.beam(P[0], P[1], .012, .030, m=AM); s.to('fender_'+n)
def band(C, za, zb, n, more=lambda t: 0.):
    return [[c.at(lerp(za, zb(c) if callable(zb) else zb, t), more(t)) for t in frange(0, 1, n)] for c in C]
def top_z(c): return c.h
def nose():
    # what is between the lamps: the frame of the grille, painted
    s = Soup(); Y = [-.335, -.30, -.15, 0, .15, .30, .335]; C = [Col(y=y) for y in Y]; rows = band(C, BUMP_F, top_z, 5); g = lambda i, j: PA if i in (0, 5) or j in (0, 4) else None; grid(s, rows, g); s.to('nose', solid=.012, face_dir=(-1,0,.3))
    s = Soup(); C = [Col(y=y) for y in (-.30, -.15, 0, .15, .30)]; grid(s, band(C, BUMP_F+.005, lambda c: c.h-.008, 2, lambda t: .035), BK)
    for k in (.30, .50, .70):                # three bars, and a chrome frame
        P = [c.at(lerp(BUMP_F, c.h, k), .012) for c in C]; [s.beam(a, b, .020, .007, m=BK if k != .5 else BK) for a, b in zip(P, P[1:])]
    s.to('nose')
    s = Soup()
    for k in (.20, .80):
        P = [c.at(lerp(BUMP_F, c.h, k), -.003) for c in [Col(y=y) for y in (-.305, -.15, 0, .15, .305)]]; s.tube(P, .0065, 6, CH)
    for y in (-.305, .305): c = Col(y=y); s.tube([c.at(lerp(BUMP_F, c.h, k), -.003) for k in (.20, .50, .80)], .0065, 6, CH)
    emblem(s, Col(y=0).at(lerp(BUMP_F, Col(y=0).h, .50), -.004), (-1,0,.25), .030); s.to('nose', smooth=True)
    for sd, n in SIDES:
        ys = [.335, .37, .42, .47, .52, .57, .62, .66, .70, .73]; C = [Col(y=y) for y in ys]; C += [Col(x=x) for x in (-.70, -.655, -.61, -.555, XL) if plan(x) > .735]; C.sort(key=lambda c: (c.X, c.Y)); z0, z1 = BUMP_F+.004, lambda c: c.h-.003
        bulge = lambda t: -.004*math.sin(math.pi*t); s = Soup(); grid(s, mir(band(C, z0, z1, 8, bulge), sd), LN); s.to('nose', smooth=True, face_dir=(-1,sd*.5,0))
        deep = lambda t: .012+.040*math.sin(math.pi*min(1, max(0, t)))**.5; s = Soup(); rows = band(C, z0, z1, 6, deep); k = len(C)-1; side_ = [i for i, c in enumerate(C) if c.X > -.70]; first = max(k-2, side_[0]) if side_ else k-2
        grid(s, mir(rows, sd), lambda i, j: AM if i >= first else 'shine'); s.to('nose', smooth=True, face_dir=(-1,sd*.5,0))
        s = Soup(); [grid(s, mir([[c.at(lerp(z0, z1(c), t), d) for d in (0, .030, .064)] for t in frange(0, 1, 4)], sd), 'shine') for c in (C[0],)]; grid(s, mir([[c.at(z0, d) for d in (-.001, .02)] for c in C], sd), SM); grid(s, mir([[c.at(z1(c), d) for d in (.0, .02)] for c in C], sd), SM); s.to('nose')
        for y, r_ in ((.430, .030), (.535, .030)): c = Col(y=y); p = V(c.at((BUMP_F+c.h)/2, .046)); s = Soup(); s.tube([(p.x, sd*p.y, p.z), (p.x-.012, sd*p.y, p.z)], [r_, r_*.96], 24, TRIM); s.tube([(p.x-.0125, sd*p.y, p.z), (p.x-.018, sd*p.y, p.z)], [r_*.84, r_*.55], 24, LM); s.to('nose', smooth=True)
def around(front, x0, step=.085):
    if not front: return around_back(x0, step)
    """The upright lines of a bumper, from one wheel arch round to the other"""
    e = -.62 if front else 3.42; side = xs(e, x0, step) if front else xs(x0, e, step)
    ys = [0, .12, .24, .34, .44, .54, .63, .70, .75]; A = [Col(y=y, front=front) for y in ys]; m = max(c.Y for c in A)
    B = [Col(x=x) for x in side if plan(x) > m+.012]; B.sort(key=lambda c: c.X if front else -c.X); half = A+B; L = []
    for c in reversed(half[1:]): d = Col(x=c.X); d.X, d.Y, d.nx, d.ny, d.h, d.k, d.sd = c.X, c.Y, c.nx, c.ny, c.h, c.k, -1; L.append(d)
    return L+half
def around_back(x0, step):
    A = [Col(y=y, front=False) for y in (0, .15, .30, .45, .57, .67, .74, .785, .815)]; B = [Col(x=x) for x in xs(x0, 3.73, step, 3.62, 3.67)][::-1]; half = A+B; L = []
    for c in reversed(half[1:]): d = Col(x=c.X); d.__dict__.update(c.__dict__); d.sd = -1; L.append(d)
    return L+half
def bumper(front):
    part = 'bumper_front' if front else 'bumper_rear'; zt = BUMP_F if front else BUMP_R; cx = 0 if front else WB; f = arch(cx); dx = math.sqrt(AR*AR-((zt if front else bump_r(2.87))-R)**2); C = around(front, cx-dx if front else cx+dx)
    more = near(cx); X = [x for x in more if (x < cx-dx if front else x > cx+dx)]
    top = (lambda c: zt) if front else (lambda c: bump_r(c.X)); Z = lambda c: [SILL, .235, .275, .345, .375, .43, .475, .53, top(c)-.018, top(c)]; rows = []; line = (lambda c: .452) if front else (lambda c: .452+top(c)-.630)
    def puff(z): return -.016*math.sin(math.pi*max(0, min(1, (z-.36)/(zt-.36))))-.004        # it stands out a little, like a bumper
    def fade(c): return min(1, max(0, (abs(c.X-cx)-dx)/.10))
    H = lambda c: [max(z, f(c.X)) for z in Z(c)]
    hole = (lambda i, j: abs((C[i].sd*C[i].Y+C[i+1].sd*C[i+1].Y)/2) < .44 and j in (2,) ) if front else (lambda i, j: False)
    s = Soup(); rows = [[c.at(z, puff(z)*fade(c)) for z in H(c)] for c in C]; grid(s, rows, lambda i, j: None if hole(i, j) else BK if j == 0 else PA); s.to(part, solid=.012, face_dir=(-1 if front else 1,0,0), smooth=True)
    s = Soup(); P = [c.at(line(c), puff(.45)*fade(c)-.004) for c in C if f(c.X) < .43]                # the rubbing strip
    n = [(0,0,1)]; grid(s, [[(p[0], p[1], p[2]-.016), (p[0], p[1], p[2]+.016)] for p in P], BK); s.to(part, solid=.006, face_dir=(-1 if front else 1,0,0))
    s = Soup(); grid(s, [[c.at(top(c), d) for d in (puff(zt)*fade(c), .07)] for c in C], BK)
    if front:
        D = [c for c in C if c.Y < .47 and c.X < -.7]; grid(s, [[c.at(z, .05) for z in (.265, .355)] for c in D], BK); [s.beam(a.at(z, .02), b.at(z, .02), .02, .008, m=BK) for z in (.31,) for a, b in zip(D, D[1:])]
        for sd in (-1, 1): c = Col(y=sd*.555); p = V(c.at(.31, -.024)); s.tube([p, p+V((.05, 0, 0))], .034, 12, LM); s.tube([p+V((.006,0,0)), p+V((.06, 0, 0))], .044, 12, BK)
        c = Col(y=0); p = c.at(.50, -.028); s.box((p[0]-.004, -.155, .445), (p[0]+.02, .155, .55), BK)
    s.to(part)

# ---------------------------------------------------------------- doors
RL = .404                                    # the line of the rear door round the wheel arch
def seams(sd):
    """The dark behind the lines between the panels"""
    s = Soup(); D = .011
    for x in (D0, D1): grid(s, mir([[(p[0], p[1]-D, p[2]) for p in (Col(x=q).at(z) for z in heights(Col(x=q), DOOR_LO, 9))] for q in (x-.02, x+.02)], sd), SM)
    X = xs(D0, D2, .10, *[WB-t for t in RING]); grid(s, mir([[(p[0], p[1]-D, p[2]) for p in (Col(x=x).at(min(max(ring(x)+d*(1 if abs(x-(WB-RL)) > .07 else .30), .2), Col(x=x).h)) for d in (-.02, .02))] for x in X], sd), SM)
    grid(s, mir([[(D2+d, Col(x=D2+d).at(z)[1]-D, z) for z in (.66, .75, .85, .93, belt(D2))] for d in (-.02, .02)], sd), SM); s.to('shell')
def ring(x): d = abs(x-WB); return DOOR_LO if d >= RL else max(DOOR_LO, R+math.sqrt(RL*RL-d*d))
def G(x, z, sd, out=0.): return (x, sd*(side_y(x, z)+out), z)
def window(s, L0, L1, R0, R1, sd, frame=.034, glass=GL, m=BK, nu=3, more=0.):
    """Glass and its frame between two slanted lines, given by x on the belt line and at the roof"""
    U = [0, None]+[None]*0; V_ = [0, .06, .5, .92, 1]; rows = []; w = lambda v: lerp(R0, R1, v)-lerp(L0, L1, v)
    for u in range(nu+3):
        r = []
        for v in V_:
            a, b = lerp(L0, L1, v), lerp(R0, R1, v); fr = min(frame, (b-a)*.45); X = [a, *frange(a+fr, b-fr, nu), b]; x = X[u]; r.append(G(x, lerp(belt(x)+.010, rail(x)-.006, v), sd, more))
        rows.append(r)
    edge = Soup(); grid(edge, rows, lambda i, j: m if i in (0, nu+1) or j in (0, 3) else None); g = Soup(); grid(g, [[(x, y-sd*.006, z) for x, y, z in r] for r in rows], lambda i, j: glass if 0 < i < nu+1 and 0 < j < 3 else None); return edge, g
WIN = dict(F=(.655, 1.318, D1-.004, D1+.006), R=(D1+.004, D1+.014, 2.500, 2.330))
def door(row, sd, n):
    part = f'door_{row}{n}'; F = row == 'F'; lo = (lambda x: DOOR_LO+GAP*1.5) if F else (lambda x: ring(x)+GAP*1.5); X = xs(D0+GAP, D1-GAP, .13) if F else xs(D1+GAP, D2-GAP, .11, *[WB-t for t in RING])
    s = Soup(); W = wall(X, lo); grid(s, mir(W, sd), PA); s.to(part, solid=.008, face_dir=(0,sd,0), smooth=True)
    s = Soup(); inner = [[(x, y-.052, z) for x, y, z in r] for r in W]; grid(s, mir(inner, sd), PB)                                    # its inner side, and the edges all round
    for a, b in ((W[0], inner[0]), (W[-1], inner[-1])): grid(s, mir([a, b], sd), PB)
    grid(s, mir([[r[0] for r in W], [r[0] for r in inner]], sd), PB); grid(s, mir([[r[-1] for r in W], [r[-1] for r in inner]], sd), BK); s.to(part)
    a, b, c, d = WIN[row]; e, g = window(s, a, b, c, d, sd); e.to(part, solid=.022, face_dir=(0,sd,0)); g.to(part, face_dir=(0,sd,0))
    s = Soup(); hx = (X[-1]-.17, X[-1]-.045); P = [skin(x, .835, sd) for x in hx]; o = sd*.020                                          # handle, moulding along the side, chrome along the glass
    s.box((hx[0]-.008, P[0][1]-sd*.012, .808), (hx[1]+.008, P[0][1]+sd*.002, .862), BK); s.beam((hx[0], P[0][1]+o*.6, .842), (hx[1], P[1][1]+o*.6, .842), .016, .022, m=PA)
    Q = [skin(x, .475, sd) for x in X if lo(x) < .44]; grid(s, [[(x, y+sd*k, z+h) for k, h in ((0, -.024), (.010, -.020), (.012, .016), (0, .022))] for x, y, z in Q], PA)
    P = [G(x, belt(x)+.006, sd, .010) for x in X]; [s.beam(p, q, .010, .014, m=BK) for p, q in zip(P, P[1:])]; s.to(part)
    if F:
        s = Soup(); p = V(skin(.76, belt(.76), sd)); q = p+V((.02, sd*.075, .055)); s.beam(p+V((0,-sd*.02,.02)), q, .05, .03, m=BK); c = q+V((.0, sd*.055, .025))
        o = []                               # the mirror: a rounded box, its glass to the back
        for x, k in ((-.055, .62), (-.020, .95), (.040, 1.0)): o.append([(c.x+x, c.y+sd*k*.098*math.copysign(abs(math.cos(t))**.6, math.cos(t)), c.z+k*.066*math.copysign(abs(math.sin(t))**.6, math.sin(t))) for t in (2*math.pi*i/16 for i in range(16))])
        n_ = 16; s.add(sum(o, []), [(r*n_+i, r*n_+(i+1)%n_, (r+1)*n_+(i+1)%n_, (r+1)*n_+i) for r in range(2) for i in range(n_)]+[tuple(range(n_))], PA)
        s.add([(x, c.y+(y-c.y)*.93, c.z+(z-c.z)*.9) for x, y, z in o[2]], [tuple(range(n_))], CH); s.add(o[2]+[(x, c.y+(y-c.y)*.93, c.z+(z-c.z)*.9) for x, y, z in o[2]], [(i, (i+1)%n_, n_+(i+1)%n_, n_+i) for i in range(n_)], BK); s.to('mirror_'+n, smooth=True)

# ---------------------------------------------------------------- the back: trunk lid, lamps, and what never comes off
XR_ = 3.715                                   # the rear lamps begin here on the side
YD = .640                                    # half the trunk lid
LZ0, LZ1 = .735, .935                        # lamps
def top_rear(c): I = c.inn; return (c.X+c.nx*I, c.sd*(c.Y+c.ny*I), deck_z(c.X+c.nx*I, c.Y+c.ny*I))
def deck_edge(x):
    a = top_rear(Col(y=YD, front=False)); t = max(0, min(1, (a[0]-x)/.30)); y = lerp(a[1], deck_y(min(x, 3.55)), t); return (x, y, deck_z(x, y))
def trunk():
    F = [-1, -.8, -.45, 0, .45, .8, 1]; s = Soup(); rows = []
    for i in range(8):
        r = []
        for f in F: b = top_rear(Col(y=f*YD, front=False)); x = lerp(back_x(f*.62)+.035, b[0], i/7); y = f*deck_edge(x)[1]; r.append((x, y, deck_z(x, y)+(.008*(i/7)**3 if abs(f) < 1 else 0)))
        rows.append(r)
    C = [Col(y=f*YD, front=False) for f in F]
    for t in (.90, .76, .55, .30, 0): rows.append([c.at(lerp(bump_r(c.X)+.006, c.h, t)) for c in C])
    grid(s, rows, PA); s.to('trunk', solid=SKIN, face_dir=(.6,0,1), smooth=True)
    for sd in (-1, 1):                       # the inner half of the lamps, and the recess for the plate between them
        s = Soup(); D = [Col(y=sd*y, front=False) for y in (.325, .42, .52, YD-.004)]; L = [[c.at(z, -.004) for z in (LZ0, LZ0+.062, LZ0+.114, LZ1)] for c in D]; grid(s, L, lambda i, j: (LM if i < 2 else AM) if j == 1 else RD); s.to('trunk', solid=.014, face_dir=(1,0,0), smooth=True)
    s = Soup(); D = [Col(y=y, front=False) for y in (-.325, -.17, 0, .17, .325)]; grid(s, [[c.at(z, -.003) for z in (LZ0, LZ1-.03)] for c in D], BK); grid(s, [[c.at(z, -.016) for z in (LZ1-.032, LZ1)] for c in D], CH); s.to('trunk', solid=.006, face_dir=(1,0,0))
    c = Col(y=0, front=False); p = c.at(.82, -.012); s = Soup(); s.box((p[0], -.152, .750), (p[0]+.006, .152, .890), LM); emblem(s, c.at(.985, -.004), (1,0,.35), .028)
    q = Col(y=.47, front=False).at(.985, -.001); word(s, 'KUMO', q, (-.10,1,0), (1,0,.2), .030); s.to('trunk')
STROKE = dict(K=[((0,0),(0,1)), ((0,.42),(.56,1)), ((.16,.56),(.60,0))], U=[((0,1),(0,.14)), ((0,.14),(.12,0)), ((.12,0),(.46,0)), ((.46,0),(.58,.14)), ((.58,.14),(.58,1))], M=[((0,0),(0,1)), ((0,1),(.37,.30)), ((.37,.30),(.74,1)), ((.74,1),(.74,0))],
    O=[((.12,0),(0,.14)), ((0,.14),(0,.86)), ((0,.86),(.12,1)), ((.12,1),(.50,1)), ((.50,1),(.62,.86)), ((.62,.86),(.62,.14)), ((.62,.14),(.50,0)), ((.50,0),(.12,0))])
def word(s, text, at, u, n, h, m=CH, w=.17, gap=.32):
    """Raised letters, centred on `at`"""
    u, n, at = V(u).normalized(), V(n).normalized(), V(at); v = n.cross(u); v = v if v.z > 0 else -v; L = [max(max(a[0], b[0]) for a, b in STROKE[c]) for c in text]; x = -(sum(L)+gap*(len(text)-1))/2
    for c, l in zip(text, L):
        for a, b in STROKE[c]: p, q = (at+u*((x+t[0])*h)+v*((t[1]-.5)*h)+n*.002 for t in (a, b)); e = (q-p).normalized()*(w*h*.42); s.beam(p-e, q+e, w*h, .005, up=tuple(n), m=m)
        x += l+gap
    return s
def emblem(s, at, n, r):
    """Morizaki: a cloud in a ring"""
    n = V(n).normalized(); u = V((0,1,0)); w = n.cross(u).normalized(); w = w if w.z > 0 else -w; at = V(at); k = 18; ring_ = [at+u*(math.cos(t)*r*1.35)+w*(math.sin(t)*r) for t in (2*math.pi*i/k for i in range(k))]
    s.tube(ring_+ring_[:2], r*.13, 6, CH, cap=False); P = []
    for cx, cz, q in ((-.55,-.20,.38), (.02,.12,.48), (.58,-.18,.36)): P.append((cx, cz, q))
    for cx, cz, q in P: c = at+u*(cx*r*1.15)+w*(cz*r); s.tube([c-n*.002, c+n*.004], [q*r, q*r*.86], 12, CH)
    s.beam(at+u*(-r*.75)-w*(r*.42), at+u*(r*.78)-w*(r*.42), .006, r*.36, up=tuple(w), m=CH)
def quarter(s, sd):
    f = arch(WB); hi = lambda x: ring(x) if x < D2-1e-6 else 9; X = xs(WB-RL-.0001, XR_, .09, D2, 3.04, 3.62, 3.67, *near(WB), *[WB-t for t in RING]); lo = lambda x: max(f(x), bump_r(x)) if x > WB+math.sqrt(AR*AR-(bump_r(2.87)-R)**2) else f(x)
    grid(s, mir(wall([x for x in X if x <= D2+1e-6], lo, hi), sd), PA); B = wall([x for x in X if x >= D2-1e-6], lo); grid(s, mir(B, sd), PA); lipped(s, near(WB), f, sd, .03, PA)
    # the corner: over, under and beside the lamp
    C = [Col(x=XR_)]+[Col(y=y, front=False) for y in (.815, .785, .745, .695, YD)]; C.sort(key=lambda c: c.X)
    grid(s, mir([[c.at(z) for z in (bump_r(c.X), LZ0)] for c in C], sd), PA); grid(s, mir([[c.at(lerp(LZ1, c.h, t)) for t in frange(0, 1, 4)] for c in C], sd), PA); cx = C[0]
    # the top, from the shoulder to the trunk lid
    rows = []
    for x in xs(3.04, C[-1].X+C[-1].nx*IN, .08): 
        c = min(C+[Col(x=q) for q in X if q > 2.95], key=lambda c: abs(c.X+c.nx*IN-x)); b = deck_edge(x); rows.append((x, b))
    side = [top_rear(Col(x=x)) for x in X if x >= 3.03]+[top_rear(c) for c in C[1:]]; e1 = side[-1][0]; n = len(side); grid(s, mir([[a, deck_edge(lerp(side[0][0], e1, (a[0]-side[0][0])/(e1-side[0][0])))] for a in side], sd), PA); return C
def lamp_rear(sd):
    C = [Col(x=XR_)]+[Col(y=y, front=False) for y in (.815, .785, .745, .695, YD)]; C.sort(key=lambda c: c.X); s = Soup()
    grid(s, mir([[c.at(z, .002) for z in (LZ0, LZ0+.062, LZ0+.114, LZ1)] for c in C], sd), lambda i, j: AM if j == 1 and i >= 2 else RD); s.to('shell', solid=.012, face_dir=(.5,sd,0), smooth=True)

# ---------------------------------------------------------------- glass and roof
YB, YT = .742, .562                          # half the windshield at the bottom and at the top
def ry(x): return side_y(x, rail(x))
def roof_p(x, f): e = ry(x); return (x, f*e, rail(x)+(roof(x)-rail(x))*(1-abs(f)**2.3))
def head_x(f): return 1.243+.075*f*f
def tail_x(f): return 2.668-.083*f*f
FR_ = [-1, -.88, -.60, -.30, 0, .30, .60, .88, 1]
def screen(f, v, back=False):
    if back: a = (back_x(f*.66), f*.660, deck_z(back_x(f*.66), f*.62)+.006); b = roof_p(tail_x(f), f)
    else: a = (cowl_x(f*YB), f*YB, hood_z(cowl_x(f*YB), f*.69)+.002); b = roof_p(head_x(f), f)
    k = .020*4*v*(1-v)*(1-.5*f*f); return tuple(lerp(a[i], b[i], v)+k*((.45 if back else -.5), 0, .85)[i] for i in range(3))
def shell():
    s = Soup(); rows = [[roof_p(lerp(head_x(f), tail_x(f), t), f) for f in FR_] for t in frange(0, 1, 9)]; grid(s, rows, PA); s.to('shell', solid=.012, face_dir=(0,0,1), smooth=True)
    for back in (0, 1):
        s = Soup(); W_ = [0, .05, .35, .68, .95, 1]; U_ = [-1, -.955, -.6, -.3, 0, .3, .6, .955, 1]; rows = [[screen(f, v, back) for f in U_] for v in W_]; grid(s, rows, lambda i, j: BK if i in (0, 4) or j in (0, 7) else GL); s.to('shell', face_dir=(1 if back else -1,0,.6), smooth=True)
    for sd, n in SIDES:
        s = Soup(); X = xs(D0, WB-RL-.0001, .15); grid(s, mir([[Col(x=x).at(z) for z in (SILL, .25, DOOR_LO)] for x in X], sd), PA); quarter(s, sd)
        A = [(lerp(WIN['F'][0]-.004, WIN['F'][1]-.004, v), v) for v in frange(0, 1, 6)]; rows = []                                         # the pillar beside the windshield
        for x, v in A: z = lerp(belt(x)+.004, rail(x), v); p = G(x, z, 1, .0); q = screen(1, v); rows.append([p, tuple((p[i]+q[i])/2+(.004, .008, .004)[i]*(1 if i else -1) for i in range(3)), q])
        grid(s, mir(rows, sd), PA)
        top = [G(x, rail(x), 1) for x in frange(WIN['F'][1]-.004, C_HI, 8)]; grid(s, mir([[(x, y, z-.006), (x, y, z)] for x, y, z in top], sd), PA)              # over the doors
        rows = []                                                                                                                         # and the wide one behind the little window
        for v in frange(0, 1, 6):
            a = lerp(2.783, 2.486, v); q = screen(1, v, True); r = [G(a, lerp(belt(a)+.004, rail(a), v), 1)]; b = lerp(C_LO, C_HI, v); m_ = G(b, lerp(belt(b)+.004, rail(b), v), 1); r += [m_, tuple((m_[i]+q[i])/2+(.006,.010,.004)[i] for i in range(3)), q]; rows.append(r)
        grid(s, mir(rows, sd), PA)
        P = [Col(x=x).at(Col(x=x).h) for x in xs(D0, .64, .07)]; grid(s, mir([[p, edge_at(p[0])] for p in P], sd), PA)                          # beside the hood, up to the pillar
        P = [Col(x=x) for x in xs(2.52, 3.04, .1)]; grid(s, mir([[c.at(c.h), G(c.X, belt(c.X)+.006, 1) if c.X < C_LO else tuple(lerp(G(C_LO, belt(C_LO)+.006, 1)[i], deck_edge(3.04)[i], (c.X-C_LO)/(3.04-C_LO)) for i in range(3))] for c in P], sd), PA)
        s.to('shell', solid=.005, face_dir=(0,sd,.2), smooth=True); lamp_rear(sd); seams(sd)
        e, g = window(s, 2.508, 2.338, 2.790, 2.492, sd, frame=.026, nu=2); e.to('shell', solid=.014, face_dir=(0,sd,0)); g.to('shell', face_dir=(0,sd,0))
        s = Soup(); grid(s, mir([[G(D1+x+v*.01, lerp(belt(D1), rail(D1), v), 1, -.026) for x in (-.045, .045)] for v in (0, .5, 1)], sd), BK); grid(s, mir([[(D1+x, Col(x=D1).at(z)[1]-.062, z) for x in (-.06, .06)] for z in (DOOR_LO, .5, .7, belt(D1))], sd), PB); s.to('shell', solid=.02, face_dir=(0,sd,0))
    s = Soup(); F = [-1, -.6, -.3, 0, .3, .6, 1]; grid(s, [[(cowl_x(f*.69)-.055+d, f*.69, hood_z(cowl_x(f*.69)-.055+d, f*.69)-(.012 if d < .04 else .002)) for f in F] for d in (0, .03, .06)], BK)
    for y0, y1 in ((-.02, -.62), (.52, -.04)):                                                                                             # wipers
        a, b = V(screen(y0/YB, .015)), V(screen(y1/YB, .10)); s.beam(a+V((-.02,0,.012)), b+V((-.012,0,.012)), .008, .010, m=BK); s.beam(b+(a-b)*.55+V((-.014,0,.020)), a+V((-.02,0,.014)), .012, .008, m=BK)
    s.to('shell'); structure()
def structure():
    """What the panels hang on: floor, aprons, firewall, trunk"""
    s = Soup(); f = .24; w = .70
    s.box((.47,-w,f), (2.02,w,f+.02), PB); s.box((2.02,-w,f), (2.08,w,.42), PB); s.box((2.02,-w,.40), (2.47,w,.42), PB); s.box((2.47,-.62,.40), (2.52,.62,.90), PB); s.box((2.52,-.50,.36), (3.74,.50,.38), PB); s.box((.47,-.15,f), (2.04,.15,.40), PB)                    # floor, seat pan, trunk
    s.box((.43,-.72,f), (.49,.72,.90), PB); s.box((3.72,-.62,.36), (3.76,.62,.66), PB); s.box((2.47,-.60,.90), (2.98,.60,.925), INT); s.box((-.70,-.56,.60), (-.62,.56,.645), PB); s.box((-.70,-.52,.24), (-.63,.52,.30), PB)
    for sd in (-1, 1):
        s.box((-.70, sd*.52, .24), (-.62, sd*.60, .645), PB); s.box((-.62, sd*.56, .58), (.45, sd*.60, .72), PB); s.box((-.62, sd*.42, .26), (.47, sd*.50, .36), PB); s.box((.48, sd*.70, .22), (2.30, sd*.77, .34), PB)
        P = [(-.40,.40), (-.36,.60), (-.22,.72), (0,.77), (.22,.72), (.36,.60), (.42,.36)]; s.add([(x, sd*y, z) for y in (.60, .845) for x, z in P], [(i, i+1, 7+i+1, 7+i) for i in range(6)]+[(0,1,2,4,5,6)], BK)
        s.tube([(0, sd*.60, .55), (0, sd*.56, .80)], [.13, .11], 12, PB); P = [(WB+x, z) for x, z in P]; s.add([(x, sd*y, z) for y in (.52, .845) for x, z in P], [(i, i+1, 7+i+1, 7+i) for i in range(6)]+[tuple(range(7))], BK)
        s.box((2.52, sd*.50, .36), (3.74, sd*.54, .90), PB)
    s.to('shell')

# ---------------------------------------------------------------- wheels
def wheel(sd=1):
    """205/65 R15 with a cover, seven spokes. Outside towards +y"""
    s = Soup(); prof = [(-.095,.205), (-.103,.235), (-.100,.290), (-.080,.316), (-.040,R), (.040,R), (.080,.316), (.100,.290), (.103,.235), (.095,.205)]; n = 28
    v = [(r*math.cos(t), y, r*math.sin(t)) for y, r in prof for t in (2*math.pi*i/n for i in range(n))]; s.add(v, [(k*n+i, k*n+(i+1)%n, (k+1)*n+(i+1)%n, (k+1)*n+i) for k in range(len(prof)-1) for i in range(n)], RB); s.to('wheel', smooth=True)
    s = Soup(); prof = [(.098,.206), (.090,.196), (.060,.188), (-.095,.195)]; v = [(r*math.cos(t), y, r*math.sin(t)) for y, r in prof for t in (2*math.pi*i/n for i in range(n))]; s.add(v, [(k*n+i, k*n+(i+1)%n, (k+1)*n+(i+1)%n, (k+1)*n+i) for k in range(3) for i in range(n)], WH); s.tube([(0,.045,0),(0,.050,0)], .19, n, BK)
    for k in range(7):
        a = 2*math.pi*k/7; c, d = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a))); P = [(.045, .034, .088), (.11, .030, .092), (.190, .048, .084)]; q = []
        for r, w, y in P: q += [c*r-d*w+V((0,y-.022,0)), c*r-d*w*.72+V((0,y,0)), c*r+d*w*.72+V((0,y,0)), c*r+d*w+V((0,y-.022,0))]
        s.add(q, [(i*4+j, i*4+j+1, i*4+j+5, i*4+j+4) for i in range(2) for j in range(3)], WH)
    s.tube([(0,.070,0),(0,.094,0)], [.052,.046], 14, WH); s.tube([(0,.094,0),(0,.097,0)], [.030,.026], 12, CH); s.to('wheel', smooth=True)

def build():
    hood_part(); nose(); bumper(True); bumper(False); trunk(); shell(); wheel()
    for sd, n in SIDES: fender(sd, n); door('F', sd, n); door('R', sd, n)
    return parts
